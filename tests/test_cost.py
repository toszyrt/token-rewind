"""Exercise the cost estimate from call-level metadata through both export languages."""

import json
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from token_rewind.collect import collect
from token_rewind.contracts import TokenSplit
from token_rewind.cost import cost_label
from token_rewind.i18n import language
from token_rewind.markdown import markdown
from token_rewind.metrics import Sink, summarize

NOW = datetime(2026, 12, 31, 23, tzinfo=timezone.utc)


def summary(*sinks):
    return summarize(list(sinks), NOW.year, NOW, "UTC")


class EstimateTests(unittest.TestCase):
    def setUp(self):
        self.sink = Sink("demo", "Demo", NOW.year, NOW.tzinfo, NOW)

    def test_aggregate_is_independent_of_output_language(self):
        # These two inputs together exceed the 272k threshold. Neither call does.
        for i in range(2):
            self.sink.emit(
                "main",
                NOW,
                201000,
                "gpt-6.3-astra",
                cached=150000,
                split=TokenSplit(50000, 150000, 1000),
            )
        other = Sink("demo2", "Another", NOW.year, NOW.tzinfo, NOW)
        other.emit(
            "child",
            NOW,
            1000000,
            "minimax-m4",
            child=True,
            split=TokenSplit(400000, 500000, 100000),
        )
        report = summary(self.sink, other)
        original = json.dumps(report)
        prices = report["cost"]
        self.assertEqual(prices["priced_tokens"], report["tokens"])
        self.assertEqual(prices["low"], prices["high"])
        self.assertEqual(Decimal(prices["low"]["USD"]), Decimal("1.00"))
        self.assertEqual(Decimal(prices["low"]["CNY"]), Decimal("4.15"))
        with patch("token_rewind.cost.exchange_rate", return_value=(Decimal(5), "", "")):
            self.assertEqual(cost_label(report), ("¥9.15", "100%"))
            with language("en"):
                self.assertEqual(cost_label(report), ("$1.83", "100%"))
                self.assertIn("$1.83", markdown(report))
        with patch("token_rewind.cost.exchange_rate", return_value=None):
            self.assertIsNone(cost_label(report))
        self.assertEqual(json.dumps(report), original)

    def test_long_request_within_year_and_data_gaps(self):
        self.sink.emit("a", NOW, 301000, "gpt-6.3-astra", split=TokenSplit(100000, 200000, 1000))
        self.sink.emit(
            "b",
            NOW.replace(year=2025),
            301000,
            "gpt-6.3-astra",
            split=TokenSplit(100000, 200000, 1000),
        )
        self.sink.emit("a", NOW, 1000, "unknown", split=TokenSplit(200, 400, 400))
        self.sink.emit("a", NOW, 1000, "gpt-5.2")
        self.sink.emit("a", NOW, 1000, "gpt-5.2", split=TokenSplit(200, 400, 300))
        self.sink.emit("a", NOW, 1000, "gpt-5.2", cached=800, split=TokenSplit(200, 400, 400))
        self.sink.emit("a", NOW, 1000, "gpt-5.2", split=TokenSplit(-1, 1, 1000))
        r = summary(self.sink)
        self.assertEqual(r["tokens"], 306000)
        self.assertEqual(r["cost"]["priced_tokens"], 301000)
        with language("en"):
            self.assertEqual(cost_label(r), ("$1.82", "98.36%"))

    def test_cache_writes_and_missing_cache_price_are_excluded(self):
        self.sink.emit("a", NOW, 100000, "gpt-5.5-pro", split=TokenSplit(10000, 80000, 10000))
        self.sink.emit(
            "b", NOW, 100000, "claude-opus-5-5-high", split=TokenSplit(10000, 50000, 10000, 30000)
        )
        with language("en"):
            self.assertEqual(cost_label(summary(self.sink)), ("$2.35", "45%"))

    def test_free_unknown_and_tiny_are_distinct(self):
        self.sink.emit("a", NOW, 10, "unpriced", split=TokenSplit(5, 2, 3))
        self.assertIsNone(cost_label(summary(self.sink)))
        self.sink.emit("b", NOW, 10, "glm-4.5-flash", split=TokenSplit(5, 2, 3))
        with language("en"):
            self.assertEqual(cost_label(summary(self.sink)), ("$0.00", "50%"))
            self.sink.emit("c", NOW, 5, "gpt-5.2", split=TokenSplit(5, 0, 0))
            self.assertEqual(cost_label(summary(self.sink)), ("<$0.01", "60%"))

    def test_ambiguous_tiers_show_a_range(self):
        stamp = datetime(2026, 12, 23, 2, tzinfo=timezone.utc)
        self.sink.emit(
            "d", stamp, 1000000, "deepseek-flash", split=TokenSplit(800000, 100000, 100000)
        )
        self.assertEqual(cost_label(summary(self.sink)), ("¥1.20–¥2.40", "100%"))

    def test_scan_deduplicates_and_retains_only_aggregates(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory) / ".codex/sessions"
            folder.mkdir(parents=True)
            event = {
                "timestamp": "2026-04-01T03:00:00Z",
                "type": "token_usage_record",
                "payload": {
                    "model": "gpt-6.3-astra",
                    "response_id": "hidden-response",
                    "usage": {
                        "input_tokens": 200000,
                        "cached_input_tokens": 150000,
                        "output_tokens": 1000,
                        "reasoning_output_tokens": 200,
                        "total_tokens": 201000,
                    },
                },
            }
            (folder / "private-session.jsonl").write_text(
                (json.dumps(event) + "\n") * 2, encoding="utf-8"
            )
            r = collect(Path(directory), NOW.year, NOW.tzinfo, NOW, ["codex"])
        self.assertEqual(r["tokens"], 201000)
        self.assertEqual(r["cost"]["priced_tokens"], 201000)
        with language("en"):
            self.assertEqual(cost_label(r), ("$0.50", "100%"))
        self.assertNotIn("hidden-response", json.dumps(r))
        self.assertNotIn("private-session", json.dumps(r))
        del r["cost"]
        self.assertIsNone(cost_label(r))
