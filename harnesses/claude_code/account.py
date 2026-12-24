"""Single-user Claude Code totals from Anthropic's usage analytics API.

https://platform.claude.com/docs/en/api/beta/organization/analytics/usage/list
"""

import json
import os
import re
from collections import Counter
from contextlib import closing
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode

from token_rewind.accounts import AccountError

DAY_BASIS = "local"
_HOUR = timedelta(hours=1)
_DAY = timedelta(days=1)
_MAX_BYTES = 2 * 1024 * 1024


def auto_available(*, detected: bool) -> bool:
    return bool(os.getenv("ANTHROPIC_ADMIN_KEY") and os.getenv("TOKEN_REWIND_CLAUDE_ACTOR_ID"))


def _request(query, key):
    # http.client never follows redirects. The key only goes to this fixed host.
    headers = {
        "x-api-key": key,
        "anthropic-version": "2026-10-21",
        "anthropic-beta": "analytics-usage-cost-2026-08-24",
    }
    path = "/v1/organizations/analytics/usage?" + urlencode(query, doseq=True)
    with closing(HTTPSConnection("api.anthropic.com", timeout=10)) as conn:
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        if response.status in (401, 403):
            raise AccountError("auth")
        if response.status != 200:
            raise AccountError("unavailable")
        body = response.read(_MAX_BYTES + 1)
    if len(body) > _MAX_BYTES:
        raise AccountError("invalid")
    return json.loads(body)


def _timestamp(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise AccountError("invalid")
    return stamp.astimezone(UTC)


def _midnight(day, tz):
    # Naive datetimes use the system zone with that day's DST offset.
    stamp = datetime.combine(day, time.min, tzinfo=tz).astimezone(UTC)
    if stamp.minute or stamp.second:
        raise AccountError("unsupported")
    return stamp


def _window(start, end, tz, actor, key):
    query = {
        "actor_ids[]": actor,
        "products[]": "claude_code",
        "group_by[]": ["actor", "product"],
        "starting_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ending_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "time_bucket_width": "1h",
        "limit": 1000,
    }
    totals = Counter()
    seen = set()
    refreshed = end
    # One user and one product yield at most one row per hour.
    for _ in range(8):
        page = _request(query, key)
        rows = page["data"]
        if not isinstance(rows, list) or len(rows) > 1000 or type(page["has_more"]) is not bool:
            raise AccountError("invalid")
        if page["data_refreshed_at"] is None:
            if rows or seen or page["has_more"]:
                raise AccountError("invalid")
            return {}
        refreshed = min(refreshed, _timestamp(page["data_refreshed_at"]))
        for row in rows:
            group = row["group"]
            user = group["actor"]
            stamp = _timestamp(row["starting_at"])
            tokens = row["usage"]["total_tokens"]
            if (
                user["type"] != "user_actor"
                or user["user_id"] != actor
                or group["product"] != "claude_code"
                or not start <= stamp < end
                or stamp.minute
                or stamp.second
                or stamp.microsecond
                or _timestamp(row["ending_at"]) != stamp + _HOUR
                or stamp in seen
                or type(tokens) is not int
                or tokens < 0
            ):
                raise AccountError("invalid")
            seen.add(stamp)
            totals[stamp.astimezone(tz).date()] += tokens
        if not page["has_more"]:
            # Never fill a local day with an incomplete export.
            return {
                d.isoformat(): n for d, n in totals.items() if _midnight(d + _DAY, tz) <= refreshed
            }
        cursor = page["next_page"]
        if (
            not isinstance(cursor, str)
            or not 0 < len(cursor) <= 4096
            or cursor == query.get("page")
        ):
            raise AccountError("invalid")
        query["page"] = cursor
    raise AccountError("invalid")


def fetch(year: int, now: datetime, tz: tzinfo | None) -> dict[str, int]:
    """Return complete local days only. Never consult Claude's login files."""
    key = os.getenv("ANTHROPIC_ADMIN_KEY", "")
    actor = os.getenv("TOKEN_REWIND_CLAUDE_ACTOR_ID", "")
    if not re.fullmatch(r"[!-~]{1,4096}", key) or not re.fullmatch(
        r"user_[\w-]{1,128}", actor, re.ASCII
    ):
        raise AccountError("auth")
    today = now.astimezone(tz).date()
    if year < 2026 or year > today.year:
        raise AccountError("unsupported")
    earliest = max(datetime(2026, 1, 1, tzinfo=UTC), now.astimezone(UTC) - 365 * _DAY)
    day = max(date(year, 1, 1), earliest.astimezone(tz).date())
    if _midnight(day, tz) < earliest:
        day += _DAY
    stop = min(today, date(year + 1, 1, 1))
    if day >= stop:
        raise AccountError("unsupported")
    totals = {}
    try:
        while day < stop:
            # Leave space for DST within the API's 31-day maximum.
            following = min(stop, day + 30 * _DAY)
            totals.update(_window(_midnight(day, tz), _midnight(following, tz), tz, actor, key))
            day = following
    except (OSError, HTTPException):
        raise AccountError("unavailable") from None
    except (KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise AccountError("invalid") from None
    return totals
