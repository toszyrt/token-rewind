"""One member's conservative usage lower bound from Cursor's team billing API.

Only completed local days starting on or after 2026-07-19 00:00 UTC qualify.
Each item counts max(prompt, cache read, cache write) + completion.
https://cursor.com/docs/account/teams/admin-api
"""

import json
import os
import re
from base64 import b64encode
from collections import Counter, deque
from contextlib import closing
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from http.client import HTTPException, HTTPSConnection
from time import monotonic, sleep
from urllib.parse import urlencode
from uuid import UUID

from token_rewind.accounts import AccountError

DAY_BASIS = "local"
_FIRST = datetime(2026, 7, 19, tzinfo=UTC)  # Earlier Grok Bot events also say "cursor".
_MAX_BYTES = 4 * 1024 * 1024
_MAX_PAGES = 600
_METERS = (
    "prompt-text-tokens",
    "cached-prompt-text-tokens",
    "cache-write-text-tokens",
    "completion-text-tokens",
)


def auto_available(*, detected: bool) -> bool:
    return bool(os.getenv("TOKEN_REWIND_CURSOR_KEY") and os.getenv("TOKEN_REWIND_CURSOR_USER_ID"))


def _request(query, auth):
    path = "/v2/teams/billing-items?" + urlencode(query)
    with closing(HTTPSConnection("api.cursor.com", timeout=15)) as conn:
        conn.request("GET", path, headers={"Authorization": auth, "Accept": "application/json"})
        response = conn.getresponse()
        if response.status in (401, 403):
            raise AccountError("auth")
        if response.status != 200:  # No redirects or automatic retries on a shared team limit.
            raise AccountError("unavailable")
        body = response.read(_MAX_BYTES + 1)
    if len(body) > _MAX_BYTES:
        raise AccountError("invalid")
    return json.loads(body)


def _items(start, stop, member, auth):
    calls = deque(maxlen=60)
    pages = 0
    while start < stop:
        end = min(start + timedelta(days=31), stop)
        query = {
            "startTime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endTime": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "principalType": "user",
            "principalId": member,
            "product": "cursor",
            "chargeCategory": "usage",
            "pageSize": 500,
        }
        cursors = set()
        while True:
            if pages >= _MAX_PAGES:
                raise AccountError("unavailable")
            if len(calls) == 60:
                sleep(max(0, calls[0] + 60 - monotonic()))
            calls.append(monotonic())
            pages += 1
            page = _request(query, auth)
            rows, paging = page["data"], page["pagination"]
            if (
                not isinstance(rows, list)
                or len(rows) > 500
                or type(paging["hasMore"]) is not bool
                or paging["hasMore"] != ("nextCursor" in paging)
            ):
                raise AccountError("invalid")
            for item in rows:
                stamp = datetime.fromisoformat(item["eventTime"])
                principal = item["principal"]
                if (
                    principal["type"] != "user"
                    or principal["id"] != member
                    or item["product"] != "cursor"
                    or item["chargeCategory"] != "usage"
                    or stamp.utcoffset() != timedelta(0)
                    or not start <= stamp < end
                ):
                    raise AccountError("invalid")
                yield stamp, item
            if not paging["hasMore"]:
                break
            cursor = paging["nextCursor"]
            if not isinstance(cursor, str) or not 0 < len(cursor) <= 4096 or cursor in cursors:
                raise AccountError("invalid")
            cursors.add(cursor)
            query["cursor"] = cursor
        start = end


def _tokens(usage):
    counts = [usage.get(name, "0") for name in _METERS]
    if not all(re.fullmatch(r"[0-9]{1,19}", n) for n in counts):
        raise AccountError("invalid")
    prompt, read, write, output = map(int, counts)
    # The API does not say whether cache meters overlap prompt tokens.
    return max(prompt, read, write) + output


def fetch(year: int, now: datetime, tz: tzinfo | None) -> dict[str, int]:
    """Aggregate complete local days, retaining no user or billing details."""
    key = os.getenv("TOKEN_REWIND_CURSOR_KEY", "")
    member = os.getenv("TOKEN_REWIND_CURSOR_USER_ID", "")
    if (
        not re.fullmatch(r"[!-~]{1,512}", key)
        or ":" in key
        or not re.fullmatch(r"user_[A-Za-z0-9_-]{1,128}", member)
    ):
        raise AccountError("auth")
    auth = "Basic " + b64encode((key + ":").encode()).decode("ascii")
    today = now.astimezone(tz).date()
    if not _FIRST.year <= year <= today.year:
        raise AccountError("unsupported")
    first = max(date(year, 1, 1), _FIRST.astimezone(tz).date())
    if datetime.combine(first, time.min, tzinfo=tz).astimezone(UTC) < _FIRST:
        first += timedelta(days=1)
    end = min(today, date(year + 1, 1, 1))
    if first >= end:
        raise AccountError("unsupported")
    start = datetime.combine(first, time.min, tzinfo=tz).astimezone(UTC)
    stop = datetime.combine(end, time.min, tzinfo=tz).astimezone(UTC)
    totals = Counter()
    seen = set()
    try:
        for stamp, item in _items(start, stop, member, auth):
            identity = UUID(item["billingItemId"])
            if identity in seen:
                raise AccountError("invalid")
            seen.add(identity)
            tokens = _tokens(item["usage"])
            if tokens:
                totals[stamp.astimezone(tz).date().isoformat()] += tokens
    except (OSError, HTTPException):
        raise AccountError("unavailable") from None
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        raise AccountError("invalid") from None
    return dict(totals)
