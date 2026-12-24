"""Optional member totals from https://opencode.ai/docs/console/api/usage-export."""

import csv
import os
import re
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta, timezone, tzinfo
from http.client import HTTPException, HTTPSConnection
from io import StringIO
from urllib.parse import urlencode

from token_rewind.accounts import AccountError

DAY_BASIS = "utc"
_MAX_BYTES = 4 * 1024 * 1024
_COUNTS = (
    "input_tokens",
    "output_tokens",
    "cache_read_tokens",
    "cache_write_5m_tokens",
    "cache_write_1h_tokens",
)
_REQUIRED = {"day", "user_type", "user_id", "provider", "model", *_COUNTS}


def auto_available(*, detected: bool) -> bool:
    return bool(
        os.getenv("TOKEN_REWIND_OPENCODE_KEY") and os.getenv("TOKEN_REWIND_OPENCODE_USER_ID")
    )


def _download(key: str, member: str) -> bytes:
    # HTTPSConnection verifies the certificate and never follows a redirect with the key.
    query = urlencode({"range": "90d", "user_id": member})
    headers = {"Authorization": "Bearer " + key, "Accept": "text/csv"}
    try:
        with closing(HTTPSConnection("opencode.ai", timeout=10)) as conn:
            conn.request("GET", "/console/api/v2/usage/export?" + query, headers=headers)
            with conn.getresponse() as response:
                if response.status in (401, 403):
                    raise AccountError("auth")
                if response.status != 200:
                    raise AccountError("unavailable")
                if response.headers.get_content_type() != "text/csv":
                    raise AccountError("invalid")
                data = response.read(_MAX_BYTES + 1)
                if len(data) > _MAX_BYTES or response.length:
                    raise AccountError("invalid")
                return data
    except (OSError, HTTPException):
        raise AccountError("unavailable") from None


def _totals(data: bytes, member: str, days: set[str]) -> dict[str, int]:
    kind = "member" if member.startswith("user_") else "service_account"
    rows = csv.DictReader(StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    fields = rows.fieldnames or []
    if not _REQUIRED.issubset(fields) or len(fields) != len(set(fields)):
        raise ValueError
    seen = set()
    totals = Counter()
    for row in rows:
        if (
            None in row
            or None in row.values()
            or row["user_id"] != member
            or row["user_type"] != kind
        ):
            raise ValueError
        day = row["day"]
        group = day, row["provider"], row["model"]
        if day != date.fromisoformat(day).isoformat() or group in seen:
            raise ValueError
        seen.add(group)
        if not all(re.fullmatch(r"[0-9]{1,20}", row[col]) for col in _COUNTS):
            raise ValueError
        if day in days:
            totals[day] += sum(int(row[col]) for col in _COUNTS)
    return dict(totals)


def fetch(year: int, now: datetime, tz: tzinfo | None) -> dict[str, int]:
    """Return completed UTC dates wholly within the local reporting year."""
    key = os.getenv("TOKEN_REWIND_OPENCODE_KEY", "")
    member = os.getenv("TOKEN_REWIND_OPENCODE_USER_ID", "")
    if not re.fullmatch(r"[!-~]{1,512}", key) or not re.fullmatch(
        r"(user|svcacct)_[A-Za-z0-9_-]{1,128}", member
    ):
        raise AccountError("auth")
    # The 90-day window includes today. No calendar-year reconstruction from partial days.
    today = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    days = set()
    for offset in range(1, 90):
        start = today - timedelta(days=offset)
        last = start + timedelta(days=1, microseconds=-1)
        if start.astimezone(tz).year == last.astimezone(tz).year == year:
            days.add(start.date().isoformat())
    if not days:
        raise AccountError("unsupported")
    data = _download(key, member)
    try:
        return _totals(data, member, days)
    except (ValueError, csv.Error):
        raise AccountError("invalid") from None
