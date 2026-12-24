"""Filter one model's price rows using evidence from a single request."""

import operator
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from functools import lru_cache

from .contracts import TokenSplit
from .pricing import Rate

_BEIJING = timezone(timedelta(hours=8))


def _possible_peak(when: datetime) -> bool:
    # No local holiday calendar. Retain both prices during potential peak hours.
    if when.utcoffset() is None:
        return True
    local = when.astimezone(_BEIJING)
    return local.weekday() < 5 and (9 <= local.hour < 12 or 14 <= local.hour < 18)


_NUMBER = r"[0-9]+(?:\.[0-9]+)?[KM]?"
_LIMIT = re.compile(rf"(?:({_NUMBER})([<>≤≥]))?(输入|输出)(?:([<>≤≥])({_NUMBER}))?")
_COMPARE = {"<": operator.lt, ">": operator.gt, "≤": operator.le, "≥": operator.ge}
_REVERSE = {"<": ">", ">": "<", "≤": "≥", "≥": "≤"}


def _tokens(value):
    factor = {"K": 1_000, "M": 1_000_000}.get(value[-1], 1)
    return Decimal(value.rstrip("KM")) * factor


@lru_cache(maxsize=512)
def _limits(tier):
    """Parse catalog labels once. Log data never enters this cache."""
    tests = []
    for part in re.split(r"[·且]", tier.replace(" ", "")):
        if not any(char in part for char in _COMPARE):
            continue  # Unknown reasoning and caching modes remain possible.
        match = _LIMIT.fullmatch(part)
        if not match:
            return None
        lower, left, field, right, upper = match.groups()
        if lower:
            tests.append((field, _COMPARE[_REVERSE[left]], _tokens(lower)))
        if upper:
            tests.append((field, _COMPARE[right], _tokens(upper)))
    return tests


def eligible_rates(rates: list[Rate], usage: TokenSplit, when: datetime) -> list[Rate]:
    """Keep all plausible rows. Return an empty list outside the published ranges."""
    counts = {"输入": usage.uncached + usage.cached + usage.cache_write, "输出": usage.output}
    matches = []
    for rate in rates:
        tier = rate.tier
        if rate.provider == "DeepSeek" and tier == "高峰" and not _possible_peak(when):
            continue
        if tier.startswith("截至") and when.date().isoformat() > tier[2:]:
            continue
        limits = _limits(tier)
        if limits is not None and all(test(counts[key], limit) for key, test, limit in limits):
            matches.append(rate)
    return matches
