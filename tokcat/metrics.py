"""The adapter contract ends here. No raw event, session ID or path is serialized."""

import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from .contracts import Report, Source, Timestamp, TokenSplit
from .cost import CostLedger, combine

CUTOFF = 4


def _timestamp(value, tz):
    if type(value) in (float, int):
        value = datetime.fromtimestamp(value, timezone.utc)
    elif isinstance(value, str):
        value = datetime.fromisoformat(
            value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else "")
        )
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError("timezone required")
    return value.astimezone(tz)


def _model(value):
    if not isinstance(value, str):
        return None
    # Do not emit endpoints, deployment URLs, opaque keys or arbitrary user text.
    value = value.strip().lower()
    if value in {"unknown", "default", "auto", "none", "n/a", "synthetic", "model_unspecified"}:
        return None
    if "://" in value or value.startswith(("/", "~")) or "\\" in value:
        return None
    if "/" in value:
        value = value.rsplit("/", 1)[-1]
    if value.startswith(("sk-", "sk_", "ghp_", "eyj", "github_pat_")):
        return None
    if re.fullmatch(r"[a-z0-9][a-z0-9._:+-]{0,79}", value) and not re.search(
        r"[a-z0-9]{28}", value
    ):
        return value
    return None


def ranked(counts):
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


class Sink:
    """One per harness. Session IDs never leave this accumulator."""

    def __init__(self, source_id: str, name: str, year: int, tz=None, until=None):
        self.id, self.name = source_id, name
        self.year, self.tz, self.until = year, tz, until
        self.detected = self.failed = self.probe_only = False
        self.notes, self.skips = [], Counter()
        self.sessions, self.children, self.measured = set(), set(), set()
        self.models, self.days, self.hours = Counter(), Counter(), Counter()
        self.activity = set()
        self.utc_days = set()
        self.account = None
        self.child_tokens = self.cache = self.cache_base = 0
        self.foreground = set()
        self.ledger = CostLedger()

    def found(self):
        self.detected = True

    def note(self, msg):
        if msg not in self.notes:
            self.notes.append(msg)

    def skip(self, msg, n=1):
        self.skips[msg] += n

    def emit(
        self,
        session: str,
        timestamp: Timestamp,
        tokens: int | None = None,
        model: str | None = None,
        *,
        child: bool = False,
        active: bool = True,
        cached: int | None = None,
        split: TokenSplit | None = None,
    ) -> None:
        self.found()
        if not isinstance(session, str) or not session:
            self.skip("缺少会话标识")
            return
        try:
            dt = _timestamp(timestamp, self.tz)
        except (ValueError, TypeError, OverflowError, OSError):
            self.skip("无效时间或缺少时区")
            return
        if self.until is not None and dt > self.until:
            return
        if type(tokens) is int and tokens >= 0:
            self.utc_days.add(dt.astimezone(timezone.utc).date().isoformat())
        # Keep the first hour of Jan 1 as evidence of carryover, never as annual usage.
        if dt.year != self.year:
            if (
                active
                and not child
                and (dt.year, dt.month, dt.day, dt.hour) == (self.year + 1, 1, 1, 0)
            ):
                self.foreground.add(dt)
            return
        if tokens is not None and (type(tokens) is not int or tokens < 0):
            self.skip("用量必须是非负整数")
            tokens = None
        if not active and tokens is None:
            return
        d = dt.date().isoformat()
        (self.children if child else self.sessions).add(session)
        if active and not child:
            self.activity.add(d)
            self.foreground.add(dt)
        model = _model(model)
        if model:
            self.models[model] += tokens or 0
        if tokens is not None:
            if (
                model
                and tokens
                and isinstance(split, TokenSplit)
                and (cached is None or cached == split.cached)
            ):
                self.ledger.add(model, dt, tokens, split)
            self.measured.add((bool(child), session))
            self.days[d] += tokens
            self.hours[dt.hour] += tokens
            if child:
                self.child_tokens += tokens
            if type(cached) is int and 0 <= cached <= tokens:
                self.cache += cached
                self.cache_base += tokens

    def summary(self) -> Source:
        unknown = len(self.sessions) + len(self.children) - len(self.measured)
        added = self.account and self.account["added"]
        if added:
            status = "partial"
        elif self.probe_only:
            status = "probe"
        elif self.failed:
            status = "error"
        elif self.measured:
            status = "partial" if unknown else "measured"
        elif self.sessions or self.children:
            status = "activity"
        else:
            status = "empty" if self.detected else "absent"
        result = dict(
            id=self.id,
            name=self.name,
            status=status,
            sessions=len(self.sessions),
            subagents=len(self.children),
            unmetered_sessions=unknown,
            tokens=sum(self.days.values()) if self.days else None,
            child_tokens=self.child_tokens if self.measured else None,
            cached_read=self.cache if self.cache_base else None,
            cache_coverage=self.cache_base,
            models=ranked(self.models),
            active_days=len(self.activity),
            notes=self.notes,
            skipped=dict(self.skips),
            daily_tokens=dict(sorted(self.days.items())),
        )
        if self.account is not None:
            result["account"] = self.account
        return result


def longest_run(days):
    length = best = 0
    prev = end = None
    for d in sorted(map(date.fromisoformat, days)):
        length = length + 1 if prev and (d - prev).days == 1 else 1
        if length > best:
            best, end = length, d
        prev = d
    return best, [(end - timedelta(days=best - 1)).isoformat(), end.isoformat()] if end else None


def _signoff(sinks, year, now):
    # Merge across assistants before checking inactivity. Compare elapsed seconds, including DST.
    times = sorted((dt.timestamp(), dt, s.name) for s in sinks for dt in s.foreground)
    until = now.timestamp()
    candidates = []
    for epoch, dt, name in reversed(times):
        if dt.year == year and until - epoch >= 3600:
            candidates.append((((dt.hour - CUTOFF) % 24, dt.minute, dt.second, epoch), dt, name))
        until = epoch
    if candidates:
        _, dt, agent = max(candidates)
        return {"date": dt.date().isoformat(), "time": dt.strftime("%H:%M"), "agent": agent}


def summarize(sinks: list[Sink], year: int, now: datetime, zone: str) -> Report:
    sources, days, hours, models, activity = [], Counter(), Counter(), Counter(), set()
    for sink in sinks:
        sources.append(sink.summary())
        days.update(sink.days)
        hours.update(sink.hours)
        models.update(sink.models)
        activity.update(sink.activity)

    # Account-only days have no session metadata, so they cannot break a local ranking tie.
    def by_sessions(source):
        local = (source["tokens"] or 0) - sum(source.get("account", {}).get("added", {}).values())
        return -source["sessions"], -local, source["name"]

    sources.sort(key=by_sessions)
    total = sum(days.values()) if days else None
    peak = min(days, key=lambda d: (-days[d], d)) if days else None
    all_dates = set(days) | activity
    model_ranking = ranked(models)
    coverage = sum(s["cache_coverage"] for s in sources)
    longest, interval = longest_run(activity)
    monthly = Counter()
    weekdays = [0] * 7
    for d, n in days.items():
        monthly[d[:7]] += n
        weekdays[date.fromisoformat(d).weekday()] += n
    return dict(
        schema=1,
        year=year,
        timezone=zone,
        as_of=now.isoformat(timespec="seconds"),
        first_date=min(all_dates, default=None),
        last_date=max(all_dates, default=None),
        tokens=total,
        cached_read=sum(s["cached_read"] or 0 for s in sources) if coverage else None,
        cache_coverage=coverage,
        unattributed_tokens=total - sum(models.values()) if days else None,
        sessions=sum(s["sessions"] for s in sources),
        subagents=sum(s["subagents"] for s in sources),
        active_days=len(activity),
        longest_streak=longest,
        usage_streak=longest_run({d for d, n in days.items() if n})[0],
        streak_dates=interval,
        monthly_tokens=dict(sorted(monthly.items())),
        weekday_tokens=weekdays if days else None,
        daily_average=round(total / len(days)) if days else None,
        child_tokens=sum(s["child_tokens"] or 0 for s in sources) if hours else None,
        active_agents=sum(s["sessions"] > 0 for s in sources),
        favorite_agent=sources[0]["name"] if sources and sources[0]["sessions"] else None,
        models=model_ranking,
        model_count=len(model_ranking),
        favorite_model=next(iter(model_ranking)) if sum(models.values()) else None,
        peak={"date": peak, "tokens": days[peak]} if peak else None,
        cutoff_hour=CUTOFF,
        quiet_minutes=60,
        latest=_signoff(sinks, year, now),
        hourly_tokens=[hours[h] for h in range(24)] if hours else None,
        daily_tokens=dict(sorted(days.items())),
        active_dates=sorted(activity),
        sources=sources,
        cost=combine([sink.ledger for sink in sinks]),
    )
