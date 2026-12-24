"""End-to-end synthetic regression tests. Do not use the user's profile."""

import io
import json
import struct
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from harnesses.codex.fixtures import legacy, row
from templates.shell_pixel import renderer as shell_pixel
from templates.shell_pixel import style
from token_rewind.collect import collect
from token_rewind.metrics import Sink, summarize

UTC = timezone.utc
TZ = timezone(timedelta(hours=8))
NOW = datetime(2026, 1, 4, tzinfo=TZ)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        self.logs = self.home / ".codex/sessions"
        self.logs.mkdir(parents=True)

    def run_scan(self):
        return collect(self.home, 2025, TZ, NOW)

    def test_quiet_period_covers_all_agents(self):
        left = Sink("codex", "Codex", 2025, TZ, NOW)
        right = Sink("antigravity", "Antigravity", 2025, TZ, NOW)
        left.emit("1", "2025-02-01T03:59:00+08:00", 10, "m")
        right.emit("1", "2025-02-01T04:05:00+08:00")
        left.emit("2", "2025-02-02T02:36:00+08:00", 15, "m")
        left.emit("3", "2025-02-02T03:00:00+08:00", 90, "m", child=True)
        right.emit("3", "2025-02-02T03:59:00+08:00", 2, active=False)
        left.emit("4", "2025-02-04T04:00:00+08:00", 1)
        left.emit("5", "2025-02-05T04:00:00+08:00", 2)
        a = summarize([left, right], 2025, NOW, "+0800")
        self.assertEqual(a["latest"], dict(time="02:36", agent="Codex", date="2025-02-02"))
        self.assertEqual(a["longest_streak"], 2)
        self.assertEqual(a["favorite_agent"], "Codex")
        self.assertEqual(a["unattributed_tokens"], 5)
        self.assertEqual(sum(a["weekday_tokens"]), sum(a["hourly_tokens"]))
        self.assertEqual(sum(a["models"].values()) + a["unattributed_tokens"], a["tokens"])

    def test_absent_present_and_activity_only(self):
        (self.home / ".cursor").mkdir()
        r = self.run_scan()
        self.assertEqual(
            {s["id"]: s["status"] for s in r["sources"] if s["status"] != "absent"},
            {"codex": "empty", "cursor": "probe"},
        )
        self.assertIsNone(r["tokens"])
        self.assertIsNone(r["latest"])
        self.assertIsNone(r["peak"])
        self.assertFalse(r["first_date"])
        (self.logs / "a.jsonl").write_text(
            row("event_msg", "2025-01-01T00:00:01Z", type="task_started")
        )
        r = self.run_scan()
        self.assertEqual(r["sessions"], 1)
        self.assertIsNone(r["tokens"])
        shell_pixel.render(r, self.home / "activity.png")

    def test_filter_and_png(self):
        s = Sink("codex", "Codex", 2024, UTC, NOW)
        s.emit("s", "2024-01-01T00:00:00Z", 77, "sk-test-private")
        s.emit("s", "2024-02-29T00:00:00Z", 100, "gpt-with-many-hyphenated-words")
        s.emit("s", "2024-12-31T23:59:59Z", 500, "a-safe-alias")
        s.emit("s", "2025-01-01T00:01:00Z", 1000, "gpt-test")
        s.emit("s", "2024-02-30", 10)
        a = summarize([s], 2024, NOW, "UTC")
        self.assertNotIn("private", json.dumps(a))
        self.assertEqual(a["tokens"], 677)
        self.assertEqual(a["latest"]["time"], "00:00")
        self.assertEqual(sum(s.skips.values()), 1)
        path = self.home / "poster.png"
        shell_pixel.render(a, path)
        raw = path.read_bytes()
        self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", raw[16:24])
        self.assertEqual((width, height), (style.WIDTH, style.HEIGHT))
        self.assertEqual(width, 1080)
        self.assertGreater(height, width)

    def test_round_trip_uses_no_profile(self):
        from token_rewind.cli import main

        (self.logs / "s.jsonl").write_text(legacy("2025-02-01T00:00:00Z", 20, 20, 10))
        a, b = self.home / "out", self.home / "new"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            main(
                [
                    "--no-sponsor",
                    "--year",
                    "2025",
                    "--home",
                    str(self.home),
                    "--only",
                    "codex",
                    "--out",
                    str(a),
                ]
            )
            main(
                [
                    "--no-sponsor",
                    "--single",
                    "--from-summary",
                    str(a / "wrapped-2025.json"),
                    "--out",
                    str(b),
                ]
            )

        name = "wrapped-2025-shell-pixel.png"
        for folder in (a, b):
            self.assertEqual(list(folder.glob("*.png")), [folder / name])
        self.assertEqual((a / name).read_bytes(), (b / name).read_bytes())

    def test_existing_files_survive_rerender(self):
        from token_rewind.cli import main

        (self.logs / "s.jsonl").write_text(legacy("2025-02-01T00:00:00Z", 20, 20, 10))
        old = self.home / "wrapped-2025-shell-pixel-details.png"
        old.write_bytes(b"previous export")
        with redirect_stdout(io.StringIO()):
            main(
                [
                    "--year",
                    "2025",
                    "--only",
                    "codex",
                    "--home",
                    str(self.home),
                    "--out",
                    str(self.home),
                    "--no-sponsor",
                ]
            )
        self.assertEqual(old.read_bytes(), b"previous export")
        self.assertTrue((self.home / "wrapped-2025-shell-pixel.png").is_file())
