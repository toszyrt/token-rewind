"""Single-request pricing boundaries using the bundled catalog and synthetic counts."""

import unittest
from dataclasses import replace
from datetime import datetime, timezone

from token_rewind.contracts import TokenSplit
from token_rewind.pricing import load_prices
from token_rewind.tiers import eligible_rates

NOW = datetime(2026, 12, 23, tzinfo=timezone.utc)


class TierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = load_prices(strict=True)

    def test_request_input_includes_both_cache_components(self):
        rows = self.book["gpt-6.3-astra"]
        self.assertEqual(eligible_rates(rows, TokenSplit(1, 271999, 500), NOW), rows[:1])
        self.assertEqual(eligible_rates(rows, TokenSplit(1, 271999, 0, 1), NOW), rows[1:])
        for model in ("gemini-3.1-pro-preview", "grok-4.7"):
            rows = self.book[model]
            expected = rows[:1] if model.startswith("gemini") else rows[1:]
            self.assertEqual(eligible_rates(rows, TokenSplit(200000, 0, 1), NOW), expected)

    def test_glm_output_cutoff_and_bounded_input(self):
        rows = self.book["glm-4.7"]
        for inputs, output, expected in (
            (31999, 199, rows[:1]),
            (31999, 200, rows[1:2]),
            (32000, 199, rows[2:]),
            (199999, 200, rows[2:]),
            (200000, 200, []),
        ):
            with self.subTest(inputs=inputs, output=output):
                self.assertEqual(eligible_rates(rows, TokenSplit(inputs, 0, output), NOW), expected)

    def test_ambiguous_modes_retain_all_matching_rates(self):
        rows = self.book["qwen-plus"]
        for inputs, expected in (
            (128000, rows[:4]),
            (128001, rows[4:8]),
            (256000, rows[4:8]),
            (1000000, rows[8:]),
            (1000001, []),
        ):
            rates = eligible_rates(rows, TokenSplit(inputs - 1, 1, 50), NOW)
            self.assertEqual(rates, expected)

    def test_deepseek_utc_hours_with_no_holiday_calendar(self):
        rows = self.book["deepseek-flash"]
        off_peak = [row for row in rows if row.tier == "低峰"]
        for stamp, expected in (
            ("2026-12-23T01:00:00Z", rows),
            ("2026-12-23T04:00:00Z", off_peak),
            ("2026-12-23T14:00:00+08:00", rows),
            ("2026-12-23T10:00:00Z", off_peak),
            ("2026-12-26T03:00:00Z", off_peak),
            ("2026-10-01T03:00:00Z", rows),
            ("2027-01-04T03:00:00Z", rows),
            ("2027-01-04T05:00:00Z", off_peak),
        ):
            with self.subTest(stamp=stamp):
                when = datetime.fromisoformat(stamp)
                self.assertEqual(eligible_rates(rows, TokenSplit(5, 1, 1), when), expected)

    def test_expiry_and_unreadable_numeric_condition(self):
        rows = self.book["gemini-3.8-flash"]
        usage = TokenSplit(200, 0, 20)
        self.assertEqual(eligible_rates(rows, usage, NOW.replace(day=31)), rows)
        self.assertEqual(eligible_rates(rows, usage, NOW.replace(year=2027)), [])
        invalid = replace(rows[0], tier="输入≤??")
        self.assertEqual(eligible_rates([invalid], usage, NOW), [])
