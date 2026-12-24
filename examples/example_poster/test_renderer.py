"""Exercise the poster without reading a local usage log."""

import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.i18n import language

from .renderer import render


class PosterTests(unittest.TestCase):
    def poster(self, tokens):
        report = dict(
            year=2026, sessions=12, active_days=9, longest_streak=4, model_count=2, tokens=tokens
        )
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "poster.png"
            render(report, output)
            data = output.read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", data[16:24]), (1080, 1920))
        return data

    def test_missing_usage_is_distinct_from_zero(self):
        self.assertNotEqual(self.poster(None), self.poster(0))

    def test_large_total(self):
        self.poster(123_456_789_012_345)

    def test_english_receipt(self):
        original = self.poster(None)
        with language("en"):
            self.assertNotEqual(self.poster(None), original)
