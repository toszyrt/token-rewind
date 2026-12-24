"""Render small fictitious aggregates, without scanning a home directory."""

import struct
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from token_rewind.contracts import Sponsor
from token_rewind.i18n import language

from . import renderer, rhythm


def sample_report():
    return {
        "schema": 1,
        "year": 2024,
        "tokens": 1000,
        "cached_read": 200,
        "cache_coverage": 1000,
        "sessions": 2,
        "subagents": 1,
        "child_tokens": 100,
        "active_agents": 1,
        "active_days": 2,
        "model_count": 1,
        "models": {"gpt-example": 1000},
        "sources": [{"name": "Demo", "sessions": 2}],
        "first_date": "2024-02-28",
        "last_date": "2024-02-29",
        "active_dates": ["2024-02-28", "2024-02-29"],
        "streak_dates": ["2024-02-28", "2024-02-29"],
        "longest_streak": 2,
        "daily_tokens": {"2024-02-28": 300, "2024-02-29": 700},
        "monthly_tokens": {"2024-02": 1000},
        "weekday_tokens": [0, 0, 300, 700, 0, 0, 0],
        "hourly_tokens": [0] * 10 + [1000] + [0] * 13,
        "peak": {"date": "2024-02-29", "tokens": 700},
        "latest": {"date": "2024-02-29", "time": "10:22", "agent": "Demo"},
    }


class ShellPixelTests(unittest.TestCase):
    def poster(self, report, **options):
        original = deepcopy(report)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "output.png"
            renderer.render(report, file, **options)
            raw = file.read_bytes()
        self.assertEqual(report, original)
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", raw[16:24]), (1080, 1920))
        return raw

    def test_english_labels_and_anonymous_model(self):
        report = sample_report()
        report["models"] = {"private-deployment": 1000}
        sponsor = Sponsor(
            "example",
            "Example",
            "https://example.org",
            "One more year",
            "New user offer",
            ("01" * 10 + "0",) * 21,
        )
        labels = []
        draw_text = renderer.Canvas.text

        def capture(canvas, x, y, label, *args, **kwargs):
            labels.append(label)
            return draw_text(canvas, x, y, label, *args, **kwargs)

        baseline = self.poster(report)
        with language("en"), patch.object(renderer.Canvas, "text", capture):
            self.assertNotEqual(self.poster(report), baseline)
            self.poster(report, sponsor=sponsor)
            self.poster(
                dict(report, tokens=None, models={}, hourly_tokens=None, latest=None, peak=None)
            )
        self.assertEqual(self.poster(report), baseline)
        for expected in ("Model 1", "SPONSOR", "New user", "offer", "First active", "Last active"):
            self.assertIn(expected, labels)
        self.assertNotIn("private-deployment", "".join(labels).lower())
        self.assertTrue(all(label.isascii() for label in labels))

    def test_same_poster_includes_overview_and_usage_patterns(self):
        report = sample_report()
        main = self.poster(report)
        self.assertEqual(main, self.poster(report))
        for key, value in (
            ("models", {"gpt-alternative": 1000}),
            ("daily_tokens", {"2024-02-27": 300, "2024-02-29": 700}),
            ("weekday_tokens", [300, 700, 0, 0, 0, 0, 0]),
            ("hourly_tokens", [1000] + [0] * 23),
        ):
            with self.subTest(field=key):
                self.assertNotEqual(main, self.poster(dict(report, **{key: value})))

    def test_omitted_fields_do_not_change_pixels(self):
        report = sample_report()
        updated = dict(
            report,
            monthly_tokens={f"2024-{m:02}": m * 100 for m in range(1, 13)},
            active_dates=[],
            cached_read=400,
            cache_coverage=500,
            child_tokens=800,
            daily_average=1000,
        )
        self.assertEqual(self.poster(report), self.poster(updated))

    def test_wide_labels_and_dense_months(self):
        report = sample_report()
        report.update(
            first_date="2024-09-01",
            last_date="2024-11-30",
            sources=[
                {"name": "Agent With An Especially Long Name", "sessions": 1},
                {"name": "Second Agent", "sessions": 1},
            ],
            models={"gpt-private-super-long-dash-separated": 1000},
        )
        self.poster(report)

    def test_aliases_produce_same_anonymous_pixels(self):
        report = sample_report()
        report["models"] = {"private-a": report["tokens"]}
        first = self.poster(report)
        report["models"] = {"unlisted-b": report["tokens"]}
        self.assertEqual(first, self.poster(report))

    def test_distributions_have_identical_visible_bounds(self):
        from unittest.mock import Mock

        sizes = []
        for count in [7, 24]:
            canvas = Mock()
            rhythm._distribution(
                canvas, list(range(count)), "a", "b", 62, 448, 1690, 93, weekly=count == 7
            )
            rectangles = [call.args for call in canvas.rect.call_args_list]
            left = min(r[0] for r in rectangles)
            right = max(r[0] + r[2] for r in rectangles)
            top = min(r[1] for r in rectangles)
            bottom = max(r[1] + r[3] for r in rectangles)
            sizes.append((left, right, top, bottom))
        self.assertEqual(sizes[0], sizes[1])
        self.assertEqual(sizes[0][1] - sizes[0][0], 448)

    def test_cost_watermark_and_absence_of_old_footer(self):
        r = sample_report()
        plain = self.poster(r)
        r["cost"] = dict(priced_tokens=900, low={"USD": "2.50"}, high={"USD": "2.50"})
        labels = []
        original = renderer.Canvas.text

        def record(canvas, x, y, label, *args, **kwargs):
            labels.append(label)
            return original(canvas, x, y, label, *args, **kwargs)

        with language("en"), patch.object(renderer.Canvas, "text", record):
            self.poster(r)
        self.assertIn("$2.50", labels)
        self.assertNotIn("90% priced", labels)
        self.assertIn("Lv.2", labels)
        self.assertIn("github.com/toszyrt/token-rewind", labels)
        self.assertNotIn("Local logs", "".join(labels))
        self.assertNotIn("Feb 28 - Feb 29", "".join(labels))
        self.assertNotEqual(plain, self.poster(r))
        r["cost"] = dict(priced_tokens=1000, low={"USD": "984887.51"}, high={"USD": "1748498.00"})
        self.poster(r)

    def test_independent_level_and_price_tiles(self):
        from unittest.mock import Mock

        from token_rewind.awards import award

        from .overview import highlights

        report = sample_report()
        report["cost"] = dict(priced_tokens=550, low={"CNY": "100000"}, high={"CNY": "100000"})
        labels = {}
        canvas = Mock()
        canvas.text_width = renderer.Canvas.text_width
        highlights(canvas, report, award(report))
        for call in canvas.text.call_args_list:
            x, y, label, size = call.args[:4]
            labels[label] = (x, y, size)
        self.assertIn("Lv.10", labels)
        self.assertIn("¥100,000.00", labels)
        self.assertLess(labels["Lv.10"][0], 540)
        x, y, size = labels["¥100,000.00"]
        self.assertGreater(x, 540)
        self.assertLess(abs(y - labels["Lv.10"][1]), 10)
        self.assertGreaterEqual(size, 5)
        self.assertNotIn("覆盖", "".join(labels))
        self.assertNotIn("%", "".join(labels))
        canvas.reset_mock()
        del report["cost"]
        highlights(canvas, report, award(report))
        words = [call.args[2] for call in canvas.text.call_args_list]
        self.assertIn("暂无估价", words)
        self.assertNotIn("Lv.", "".join(words))

    def test_activity_only(self):
        report = sample_report()
        report.update(
            tokens=None,
            cached_read=None,
            cache_coverage=0,
            model_count=0,
            models={},
            latest=None,
            peak=None,
            hourly_tokens=None,
            weekday_tokens=None,
            monthly_tokens={},
            daily_tokens={},
            child_tokens=None,
        )
        self.poster(report)

    def test_year_with_sparse_months(self):
        report = sample_report()
        dates = ["2012-01-01", "2012-12-31"]
        report.update(
            year=2012,
            first_date=dates[0],
            last_date=dates[1],
            active_dates=dates,
            longest_streak=1,
            streak_dates=[dates[0], dates[0]],
            latest=None,
            peak={"date": dates[1], "tokens": 700},
            daily_tokens={dates[0]: 300, dates[1]: 700},
            monthly_tokens={"2012-01": 300, "2012-12": 700},
            weekday_tokens=[700, 0, 0, 0, 0, 0, 300],
        )
        self.poster(report)
