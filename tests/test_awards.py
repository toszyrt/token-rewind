"""Title, level and usage calendars are deterministic for a given set of aggregates."""

import unittest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from templates.shell_pixel.rhythm import GOLD, MINT, calendar_cells
from templates.shell_pixel.test_renderer import sample_report
from token_rewind.awards import award
from token_rewind.i18n import language
from token_rewind.markdown import _badge


def sample(n=10):
    days = {(date(2024, 1, 1) + timedelta(days=i)).isoformat(): 100 for i in range(n)}
    return dict(
        sample_report(),
        tokens=n * 100,
        active_days=n,
        daily_tokens=days,
        hourly_tokens=[0] * 12 + [100 * n] + [0] * 11,
        weekday_tokens=[100 * n, 0, 0, 0, 0, 0, 0],
        child_tokens=0,
        subagents=0,
    )


class AwardTests(unittest.TestCase):
    def test_inclusive_thresholds_language_and_unrated(self):
        r = sample()
        self.assertIsNone(award(r).level)
        for level, floor in enumerate([0, 10, 50, 100, 500, 1000, 5000, 10000, 50000, 100000], 1):
            with self.subTest(floor=floor):
                r["cost"] = dict(
                    priced_tokens=100, low={"CNY": str(floor)}, high={"CNY": str(floor)}
                )
                item = award(r)
                self.assertEqual(item.level, level)
                self.assertIn(f"Lv.{level} ", "".join(_badge(r)))
                with language("en"):
                    self.assertEqual(award(r).level, level)
                    self.assertNotEqual(award(r).title, item.title)
                # Never round the lower bound up into the next level.
                if floor:
                    r["cost"]["low"]["CNY"] = str(Decimal(floor) - Decimal("0.0001"))
                    self.assertEqual(award(r).level, level - 1)
        self.assertIsNone(award(dict(r, tokens=None)).level)

    def test_combined_currencies_use_the_same_rate_for_both_languages(self):
        r = dict(
            sample(),
            cost=dict(
                priced_tokens=20,
                low={"USD": "100", "CNY": "500"},
                high={"USD": "2000", "CNY": "500"},
            ),
        )
        for lang in ["en", "zh"]:
            with (
                language(lang),
                patch("token_rewind.cost.exchange_rate", return_value=(Decimal(5), "", "")),
            ):
                self.assertEqual(award(r).level, 6)
            with language(lang), patch("token_rewind.cost.exchange_rate", return_value=None):
                self.assertIsNone(award(r).level)

    def test_habits_from_recorded_evidence(self):
        r = sample()
        for label, changes in [
            ("分身大师", dict(subagents=10, child_tokens=350)),
            ("夜猫子", dict(hourly_tokens=[250] + [0] * 12 + [750] + [0] * 10)),
            ("早起鸟", dict(hourly_tokens=[0] * 7 + [300, 0, 700] + [0] * 14)),
            ("周末玩家", dict(weekday_tokens=[550, 0, 0, 0, 0, 0, 450])),
            ("模型收藏家", dict(models={str(i): 100 for i in range(10)})),
            ("多面手", dict(sources=[dict(sessions=1)] * 3, sessions=3)),
            ("探索者", dict()),
        ]:
            with self.subTest(label=label):
                self.assertEqual(award(dict(r, **changes)).title, label)
        self.assertEqual(award(sample(14)).title, "连击高手")
        self.assertEqual(award(dict(sample(100), usage_streak=5)).title, "长跑选手")
        self.assertEqual(award(dict(sample(2), subagents=56, child_tokens=190)).title, "探索者")

    def test_import_does_not_change_local_level_or_dilute_local_habits(self):
        r = dict(
            sample(),
            subagents=30,
            child_tokens=450,
            cost=dict(priced_tokens=20, low={"CNY": "123"}, high={"CNY": "123"}),
        )
        before = award(r)
        after = award(dict(r, tokens=10**10))
        self.assertEqual(before.level, 4)
        self.assertEqual(after.level, before.level)
        self.assertEqual(after.title, "分身大师")
        self.assertNotEqual(after.milestone, before.milestone)
        self.assertNotIn("45%", "".join(_badge(r)))

    def test_calendar_leap_year_and_golden_peak(self):
        r = sample_report()
        cells = list(calendar_cells(r))
        self.assertEqual(len(cells), 366)
        self.assertEqual([d for d, _, _, c in cells if c == GOLD], [date(2024, 2, 29)])
        self.assertEqual(len({(col, row) for _, col, row, _ in cells}), 366)
        self.assertEqual(list(calendar_cells(dict(r, year=2012)))[-1][1:3], (53, 0))
        blank = list(calendar_cells(dict(r, tokens=None)))
        self.assertEqual(sum(c == MINT for _, _, _, c in blank), 2)
        self.assertFalse(any(c == GOLD for _, _, _, c in blank))
