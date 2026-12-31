"""Estimate the API equivalent as each usage record arrives. Never retain individual calls."""

from collections import Counter
from datetime import datetime
from decimal import Decimal, DecimalException

from .contracts import CostEstimate, Report, TokenSplit
from .i18n import text
from .pricing import exchange_rate, load_prices
from .tiers import eligible_rates


class CostLedger:
    """Keep source currencies separate until display. Prices are per million tokens."""

    def __init__(self):
        self.low, self.high = Counter(), Counter()
        self.priced_tokens = 0
        self._prices = None

    def add(self, model: str, when: datetime, total: int, usage: TokenSplit) -> None:
        parts = (usage.uncached, usage.cached, usage.output, usage.cache_write)
        if any(type(n) is not int or n < 0 for n in parts) or sum(parts) != total:
            return
        if self._prices is None:
            self._prices = load_prices()
        options = self._prices.get(model)
        if not options:
            return
        rates = eligible_rates(options, usage, when)
        if not rates:
            return
        # A missing cache price leaves those tokens unpriced, even if another tier lists one.
        hits = usage.cached if all(r.cached_input is not None for r in rates) else 0
        count = usage.uncached + hits + usage.output
        if not count:
            return
        charges = [
            usage.uncached * rate.input
            + hits * (rate.cached_input or 0)
            + usage.output * rate.output
            for rate in rates
        ]
        currency = rates[0].currency
        self.priced_tokens += count
        self.low[currency] += min(charges)
        self.high[currency] += max(charges)


def combine(ledgers: list[CostLedger]) -> CostEstimate:
    def amounts(side):
        result = Counter()
        for ledger in ledgers:
            result.update(getattr(ledger, side))
        return {k: format(v / 1_000_000, "f") for k, v in sorted(result.items())}

    return dict(
        priced_tokens=sum(item.priced_tokens for item in ledgers),
        low=amounts("low"),
        high=amounts("high"),
    )


def _local_amounts(cost: CostEstimate, target: str) -> tuple[Decimal, Decimal] | None:
    low, high = Decimal(0), Decimal(0)
    if not cost["low"] or cost["low"].keys() != cost["high"].keys():
        return None
    for currency in cost["low"]:
        if currency not in ("USD", "CNY"):
            return None
        a, b = Decimal(cost["low"][currency]), Decimal(cost["high"][currency])
        if not a.is_finite() or not b.is_finite() or not 0 <= a <= b:
            return None
        if currency != target:
            fx = exchange_rate()
            if not fx:
                return None
            factor = fx[0] if target == "CNY" else 1 / fx[0]
            a, b = a * factor, b * factor
        low += a
        high += b
    return low, high


def cost_range(report: Report, currency: str) -> tuple[Decimal, Decimal] | None:
    """Return a validated range without rounding or parsing localized price strings."""
    if currency not in ("USD", "CNY"):
        raise ValueError("Unsupported currency")
    total, cost = report["tokens"], report.get("cost")
    if not total or not cost:
        return None
    try:
        counted = cost["priced_tokens"]
        if type(counted) is not int or not 0 < counted <= total:
            return None
        return _local_amounts(cost, currency)
    except (KeyError, TypeError, ValueError, AttributeError, DecimalException):
        return None


def cost_label(report: Report) -> tuple[str, str] | None:
    """Return a localized amount and the share priced for programmatic checks."""
    pair = cost_range(report, text("CNY", "USD"))
    if pair is None:
        return None
    total, counted = report["tokens"], report["cost"]["priced_tokens"]

    def money(n):
        symbol = text("¥", "$")
        return f"<{symbol}0.01" if 0 < n < Decimal("0.01") else f"{symbol}{n:,.2f}"

    a, b = map(money, pair)
    amount = a if a == b else f"{a}–{b}"
    # Rounding a partial scan up to 100% would hide a gap.
    if counted == total:
        coverage = "100%"
    elif counted * 10000 < total:
        coverage = "<0.01%"
    else:
        coverage = f"{counted * 10000 // total / 100:g}%"
    return amount, coverage
