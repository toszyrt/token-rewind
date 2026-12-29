"""Per-harness daily history. No local events or session IDs reach a provider."""

import csv
import json
from datetime import date, datetime, timedelta, timezone
from importlib import import_module
from pathlib import Path

from .i18n import text


class AccountError(Exception):
    """A public reason code only. Never include subprocess output, URLs or account IDs."""


def explain(reason):
    return {
        "auth": text("需要登录或缺少只读权限", "Sign-in or read permission required"),
        "invalid": text("日用量格式无效或有冲突", "Invalid or conflicting daily usage"),
        "unsupported": text(
            "该账号或日期范围没有可用的用量接口", "Unsupported account or date range"
        ),
        "unavailable": text(
            "账号接口不可用，请检查网络和客户端运行权限",
            "Account service unavailable. Check network access and client permissions.",
        ),
        "empty": text("所选年份未返回有效日用量", "No daily usage returned for this year"),
    }.get(reason, text("来源不可用", "Source unavailable"))


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise AccountError("invalid")
    return obj


def _parse_event_day(stamp: str, tz) -> str:
    value = stamp.strip()
    if len(value) == 10:
        d = date.fromisoformat(value)
        if d.isoformat() != value:
            raise AccountError("invalid")
        return value
    dt = datetime.fromisoformat(
        value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else "")
    )
    if dt.tzinfo is None:
        return dt.date().isoformat()
    return dt.astimezone(tz).date().isoformat()


def _usage_export_csv(header: list[str], rows, tz) -> dict[str, int]:
    """Read per-event usage CSV exports (such as Cursor personal dashboard CSV)."""
    cols = [col.strip().lower() for col in header]
    if len(cols) != len(set(cols)) or "date" not in cols or "total tokens" not in cols:
        raise AccountError("invalid")
    date_i = cols.index("date")
    total_i = cols.index("total tokens")
    result: dict[str, int] = {}
    for row in rows:
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != len(header):
            raise AccountError("invalid")
        day = _parse_event_day(row[date_i], tz)
        raw = row[total_i].strip()
        if not raw:
            tokens = 0
        elif raw.isascii() and raw.isdecimal():
            tokens = int(raw)
        else:
            raise AccountError("invalid")
        result[day] = result.get(day, 0) + tokens
    return result


def _history(path, key, tz=None):
    """Read one harness's dated totals. Never infer its share of a multi-source total."""
    path = Path(path).expanduser()
    if not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
        raise AccountError("invalid")
    with path.open(encoding="utf-8-sig", newline="") as f:
        if path.suffix.lower() == ".csv":
            rows = csv.reader(f, strict=True)
            header = next(rows, None)
            if header == ["date", "tokens"]:
                result = {}
                for stamp, value in rows:
                    if not value.isascii() or not value.isdecimal() or stamp in result:
                        raise AccountError("invalid")
                    result[stamp] = int(value)
                return result
            if header is not None:
                return _usage_export_csv(header, rows, tz)
            raise AccountError("invalid")
        report = json.load(f, object_pairs_hook=_unique)
    if report.get("schema") != 1:
        raise AccountError("invalid")
    sources = [s for s in report["sources"] if s.get("tokens")]
    (selected,) = [s for s in sources if s["id"] == key]
    days = selected.get("daily_tokens")
    if days is None and len(sources) == 1:
        days = report["daily_tokens"]
    if not isinstance(days, dict) or sum(days.values()) != selected["tokens"]:
        raise AccountError("invalid")
    return days


def _valid_days(raw, year, now, tz, basis):
    if not isinstance(raw, dict):
        raise AccountError("invalid")
    days = {}
    for stamp, value in raw.items():
        d = date.fromisoformat(stamp)
        if d.isoformat() != stamp or type(value) is not int or not 0 <= value < 2**63:
            raise AccountError("invalid")
        if not value or d.year != year or d > now.astimezone(tz).date():
            continue
        if basis == "utc":
            start = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
            end = start + timedelta(days=1)
            if (
                end > now
                or start.astimezone(tz).year != year
                or (end - timedelta(seconds=1)).astimezone(tz).year != year
            ):
                continue
        days[stamp] = value
    return days


def supplement(sink, providers, now, history=None, *, automatic=False):
    """Validate a whole result before merging. Prefer local metering, even on partial days."""
    basis = "file" if history is not None else "service"
    info = {"basis": basis, "reported_tokens": 0, "reported_days": 0, "added": {}, "error": None}
    try:
        if history is not None:
            raw = _history(history, sink.id, sink.tz)
        else:
            module = import_module(providers[sink.id])
            if automatic:
                # A new plugin stays manual until it declares a local readiness check.
                ready = getattr(module, "auto_available", None)
                if ready is None or ready(detected=sink.detected) is not True:
                    return
            basis = getattr(module, "DAY_BASIS", "service")
            if basis not in ("local", "utc", "service"):
                raise AccountError("invalid")
            info["basis"] = basis
            raw = module.fetch(sink.year, now, sink.tz)
        days = _valid_days(raw, sink.year, now, sink.tz, basis)
        if not days:
            raise AccountError("empty")
    except AccountError as exc:
        code = str(exc)
        info["error"] = (
            code if code in {"auth", "invalid", "unsupported", "empty"} else "unavailable"
        )
    except (TypeError, ValueError, KeyError, csv.Error, AttributeError, OverflowError):
        info["error"] = "invalid"
    except Exception:
        info["error"] = "unavailable"
    else:
        blocked = set(sink.days)
        if basis in {"utc", "service"}:
            blocked.update(sink.utc_days)
        added = {d: days[d] for d in sorted(days) if d not in blocked}
        info.update(reported_tokens=sum(days.values()), reported_days=len(days), added=added)
        sink.days.update(added)
    sink.account = info


def has_history(report):
    return any(s.get("account", {}).get("added") for s in report["sources"])


def coverage_line(source):
    info = source["account"]
    if info["error"]:
        return explain(info["error"])
    added = info["added"]
    skipped = info["reported_days"] - len(added)
    return text(
        f"补入 {len(added)} 天，共 {sum(added.values()):,} tokens，跳过 {skipped} 个重叠日期",
        f"Added {sum(added.values()):,} tokens over {len(added)} days, skipped {skipped} overlapping dates",
    )
