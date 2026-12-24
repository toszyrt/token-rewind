"""Exercise Codex usage across archives, years and compressed logs."""

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from token_rewind.collect import collect
from token_rewind.markdown import markdown

from .fixtures import legacy, row

TZ = timezone(timedelta(hours=8))
NOW = datetime(2026, 1, 4, tzinfo=TZ)


class CodexUsageTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        self.logs = self.home / ".codex/sessions"
        self.logs.mkdir(parents=True)

    def run_scan(self):
        return collect(self.home, 2025, TZ, NOW, only=["codex"])

    def test_usage_and_mirrors(self):
        t = "2025-10-03T17:30:00Z"
        usage = dict(
            total_tokens=200,
            input_tokens=190,
            output_tokens=10,
            cached_input_tokens=125,
            reasoning_output_tokens=8,
        )
        data = (
            row("session_meta", t, id="private", source="cli", cwd="/secret")
            + row("turn_context", t, model="fallback")
            + row(
                "token_usage_record",
                t,
                thread_id="private",
                response_id="abc",
                usage=usage,
                model="openai/GPT-5",
            )
            + legacy(t, 50000, 200, 125)
        )
        (self.logs / "a.jsonl").write_text(data)
        archive = self.home / ".codex/archived_sessions"
        archive.mkdir()
        (archive / "copy.jsonl").write_text(data)
        child = row("session_meta", t, id="agent", thread_source="subagent") + data
        child += row("token_usage_record", t, thread_id="agent", response_id="xyz", usage=usage)
        (self.logs / "b.jsonl").write_text(child)
        (self.logs / "auto.jsonl").write_text(
            row("session_meta", t, id="auto", thread_source="guardian_review") + data
        )
        a = self.run_scan()
        self.assertEqual(
            (a["sessions"], a["subagents"], a["tokens"], a["child_tokens"]), (1, 1, 400, 200)
        )
        self.assertEqual(a["models"], {"gpt-5": 200, "fallback": 200})
        self.assertEqual(a["cached_read"], 250)
        self.assertEqual(a["peak"], {"date": "2025-10-04", "tokens": 400})
        for s in ("private", "/secret", "abc", "xyz"):
            self.assertNotIn(s, json.dumps(a) + markdown(a))

    def test_legacy_across_year_and_reset(self):
        prior, t = "2024-12-31T15:50:00Z", "2024-12-31T16:01:00Z"
        data = row("session_meta", prior, id="s") + legacy(prior, 100, 100, 40)
        data += legacy(t, 180, 80, 70) + legacy(t, 180, 80, 70)
        data += legacy("2025-01-02T01:00:00Z", 40, 40, 5)
        (self.logs / "a.jsonl").write_text(data)
        a = self.run_scan()
        self.assertEqual(a["daily_tokens"], {"2025-01-01": 80, "2025-01-02": 40})
        self.assertEqual(a["cached_read"], 35)
        self.assertEqual(a["longest_streak"], 2)
        self.assertEqual(a["streak_dates"], ["2025-01-01", "2025-01-02"])

    def test_zstd(self):
        try:
            from compression import zstd
        except ImportError:
            self.skipTest("fixture compressor requires Python 3.14+")
        data = legacy("2025-01-01T01:00:00Z", 150000, 123, 95).encode()
        (self.logs / "t.jsonl.zst").write_bytes(zstd.compress(data))
        self.assertEqual(self.run_scan()["tokens"], 123)
