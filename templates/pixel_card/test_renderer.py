"""Tests for the 16:9 widescreen pixel card template."""

import struct
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from templates.shell_pixel.test_renderer import sample_report
from token_rewind.i18n import language

from . import renderer


class PixelCardTests(unittest.TestCase):
    def card(self, report):
        original = deepcopy(report)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "card.png"
            renderer.render(report, file)
            raw = file.read_bytes()
        self.assertEqual(report, original)
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", raw[16:24]), (1280, 720))
        return raw

    def test_widescreen_bilingual_and_redaction(self):
        report = sample_report()
        report["models"] = {"internal-corp-endpoint": 1000}
        report["cost"] = {"priced_tokens": 1000, "low": {"USD": "500.00"}, "high": {"USD": "500.00"}}
        labels = []
        draw_text = renderer.Canvas.text

        def capture(canvas, x, y, label, *args, **kwargs):
            labels.append(label)
            return draw_text(canvas, x, y, label, *args, **kwargs)

        zh = self.card(report)
        with language("en"), patch.object(renderer.Canvas, "text", capture):
            en = self.card(report)
        self.assertNotEqual(zh, en)
        self.assertIn("$500.00", labels)
        self.assertIn("Model 1", labels)
        self.assertNotIn("internal-corp-endpoint", "".join(labels).lower())
        self.assertTrue(all(label.isascii() for label in labels))

    def test_crown_and_habit_accessories_change_avatar_pixels(self):
        base = sample_report()
        crowned = dict(
            base,
            cost={"priced_tokens": 1000, "low": {"CNY": "50000"}, "high": {"CNY": "50000"}},
        )
        self.assertNotEqual(self.card(base), self.card(crowned))

    def test_activity_only_and_leap_year(self):
        report = dict(
            sample_report(),
            tokens=None,
            cached_read=None,
            cache_coverage=0,
            models={},
            model_count=0,
            peak=None,
            latest=None,
            hourly_tokens=None,
            weekday_tokens=None,
            daily_tokens={},
        )
        self.card(report)
