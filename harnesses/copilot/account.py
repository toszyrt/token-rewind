"""Read the signed-in GitHub user's Copilot AI usage for completed UTC days.

Count only tokenInput + tokenOutput, a conservative lower bound. GitHub does
not explicitly guarantee that image and cache counts exclude overlap with
those fields. Never derive tokens from AI credits, requests or charges.

https://docs.github.com/en/rest/billing/usage#get-billing-ai-credit-usage-report-for-a-user
https://docs.github.com/en/billing/reference/billing-reports
"""

import json
import re
import shutil
import subprocess
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone, tzinfo
from urllib.parse import urlencode

from token_rewind.accounts import AccountError

DAY_BASIS = "utc"
_FIRST = date(2026, 12, 1)  # Earlier reports can have credits but no token counts.


def auto_available(*, detected: bool) -> bool:
    return detected and shutil.which("gh") is not None


def _get(endpoint: str) -> dict:
    cmd = [
        "gh",
        "api",
        "--hostname",
        "github.com",
        "--method",
        "GET",
        "-H",
        "Accept: application/vnd.github+json",
        "-H",
        "X-GitHub-Api-Version: 2026-03-10",
        endpoint,
    ]
    if endpoint == "/user":
        cmd.extend(["--jq", "{login}"])
    try:
        result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=12)
    except (OSError, subprocess.TimeoutExpired):
        raise AccountError("unavailable") from None
    if result.returncode:
        # GitHub uses both 403 and 429 for throttling. gh may put the reason
        # in the JSON body on stdout or the diagnostic on stderr.
        if any(
            re.search(rb"\b(?:HTTP 429|rate[ -]limit|too many requests)\b", data, re.I)
            for data in (result.stderr, result.stdout)
        ):
            raise AccountError("unavailable")
        if result.returncode == 4 or re.search(
            rb"HTTP (401|403|404)\b|gh auth (login|refresh)\b", result.stderr
        ):
            raise AccountError("auth")
        raise AccountError("unavailable")
    try:
        body = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise AccountError("invalid") from None
    if not isinstance(body, dict):
        raise AccountError("invalid")
    return body


def _usage(login: str, **period: int) -> int:
    report = _get(f"/users/{login}/settings/billing/ai_credit/usage?{urlencode(period)}")
    items = report.get("usageItems")
    if (
        report.get("user") != login
        or report.get("timePeriod") != period
        or not isinstance(items, list)
    ):
        raise AccountError("invalid")
    total = 0
    for item in items:
        if not isinstance(item, dict):
            raise AccountError("invalid")
        if item.get("product") not in ("Copilot", "Copilot AI Credits"):
            continue
        if item.get("unitType") not in ("credits", "ai-credits"):
            continue
        for field in ("tokenInput", "tokenOutput"):
            count = item.get(field, 0)
            if type(count) is not int or not 0 <= count < 2**63:
                raise AccountError("invalid")
            total += count
    return total


def fetch(year: int, now: datetime, tz: tzinfo | None) -> dict[str, int]:
    """Use gh's existing authorization only. The caller handles local year boundaries."""
    today = now.astimezone(timezone.utc).date()
    # Only query months inside GitHub's 24-month reporting window.
    oldest_month = (today.replace(year=today.year - 2, day=1) + timedelta(days=31)).replace(day=1)
    start = max(_FIRST, oldest_month, date(year, 1, 1))
    end = min(today - timedelta(days=1), date(year, 12, 31))
    if start > end:
        raise AccountError("unsupported")
    login = _get("/user").get("login")
    if (
        not isinstance(login, str)
        or len(login) > 39
        or not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", login)
    ):
        raise AccountError("invalid")

    days = {}
    for month in range(start.month, end.month + 1):
        # Use the monthly total only to skip empty months and validate daily rows.
        remaining = _usage(login, year=year, month=month)
        if not remaining:
            continue
        last = end.day if month == end.month else monthrange(year, month)[1]
        for day in range(1, last + 1):
            count = _usage(login, year=year, month=month, day=day)
            if count > remaining:
                raise AccountError("invalid")
            if count:
                days[date(year, month, day).isoformat()] = count
                remaining -= count
        # The current month's report can include today's unfinished UTC day.
        if remaining and (year, month) != (today.year, today.month):
            raise AccountError("invalid")
    return days
