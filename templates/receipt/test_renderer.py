"""Tests for the cyber thermal receipt poster template."""

import struct
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from templates.shell_pixel.test_renderer import sample_report
from token_rewind.i18n import language

from . import renderer


class ReceiptTests(unittest.TestCase):
    def poster(self, report):
        original = deepcopy(report)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "receipt.png"
            renderer.render(report, file)
            raw = file.read_bytes()
        self.assertEqual(report, original)
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", raw[16:24]), (1080, 1920))
        return raw

    def test_bilingual_and_redacts_private_model_aliases(self):
        report = sample_report()
        report["models"] = {"private-internal-model": 1000}
        report["cost"] = {"priced_tokens": 1000, "low": {"USD": "12.50"}, "high": {"USD": "12.50"}}
        labels = []
        draw_text = renderer.Canvas.text

        def capture(canvas, x, y, label, *args, **kwargs):
            labels.append(label)
            return draw_text(canvas, x, y, label, *args, **kwargs)

        zh = self.poster(report)
        with language("en"), patch.object(renderer.Canvas, "text", capture):
            en = self.poster(report)
        self.assertNotEqual(zh, en)
        self.assertIn("$12.50", labels)
        self.assertIn("01  Model 1", labels)
        self.assertNotIn("private-internal-model", "".join(labels).lower())
        self.assertTrue(all(label.isascii() for label in labels))

    def test_activity_only_and_daily_only_reports(self):
        activity = dict(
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
        self.poster(activity)
        daily_only = dict(
            sample_report(),
            sessions=0,
            subagents=0,
            models={},
            model_count=0,
            cached_read=None,
            cache_coverage=0,
            latest=None,
            hourly_tokens=None,
            sources=[
                {
                    "id": "cursor",
                    "name": "Cursor",
                    "status": "partial",
                    "sessions": 0,
                    "subagents": 0,
                    "tokens": 1000,
                    "account": {"basis": "file", "reported_days": 2, "reported_tokens": 1000, "added": {"2024-02-28": 300, "2024-02-29": 700}, "error": None},
                }
            ],
        )
        self.poster(daily_only)
