"""Language switching uses aggregate data and synthetic logs only."""

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.collect import collect
from token_rewind.diagnostics import localize_report
from token_rewind.i18n import language
from token_rewind.markdown import markdown
from token_rewind.metrics import Sink, summarize

NOW = datetime(2026, 12, 31, 23, 59, tzinfo=timezone.utc)
HAN = r"[\u4e00-\u9fff]"


class EnglishReportTests(unittest.TestCase):
    def test_localized_copy_round_trip(self):
        source = Sink("demo", "Demo", 2026, timezone.utc)
        source.note("仅发现程序或目录，暂无计量适配器。")
        source.note("Custom adapter note.")
        source.skip("适配器失败（ValueError），该来源未计入")
        source.skip("缺少会话标识", 2)
        source.emit("hidden-id", "2026-06-10T01:05:00Z", 1, "model")
        raw = summarize([source], 2026, NOW, "系统当地时间 +0000")
        before = json.dumps(raw)
        with language("en"):
            report = localize_report(raw)
            self.assertEqual(report, localize_report(report))
            self.assertNotRegex(json.dumps(report, ensure_ascii=False), HAN)
            self.assertEqual(report["timezone"], "System local time +0000")
            output = markdown(report)
        self.assertEqual(json.dumps(raw), before)
        self.assertNotIn("hidden-id", output)
        self.assertIn("Custom adapter note.", output)
        self.assertIn("Adapter failed (ValueError)", output)
        self.assertIn("Missing session ID (×2)", output)
        self.assertIn("1 main session · 0 subagent sessions", output)
        self.assertEqual(localize_report(report), raw)
        self.assertIn("年 AI 编程报告", markdown(raw))

    def test_workbuddy_note_round_trip(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".workbuddy/projects").mkdir(parents=True)
            raw = collect(root, 2026, timezone.utc, NOW, only=["workbuddy"])
        self.assertIn(
            "按模型响应的消息 ID 去重，input_tokens 含缓存读取。", raw["sources"][0]["notes"]
        )
        with language("en"):
            report = localize_report(raw)
            output = markdown(report)
        self.assertNotRegex(json.dumps(report, ensure_ascii=False), HAN)
        self.assertNotRegex(output, HAN)
        self.assertIn("input_tokens includes cache reads.", output)
        self.assertEqual(localize_report(report), raw)

    def test_example_includes_prices_and_statistics(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "report.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        with language("en"):
            report = localize_report(raw)
            self.assertEqual(report["timezone"], raw["timezone"])
            output = markdown(report)
        self.assertNotRegex(output, HAN)
        self.assertIn(f"{raw['tokens']:,} tokens", output)
        self.assertIn(f"{raw['peak']['tokens']:,} tokens", output)
        self.assertIn("## API prices", output)
        self.assertIn("## Monthly usage", output)
        self.assertIn("## Local sources", output)

    def test_invalid_log_and_probe_without_token_counts(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".cursor").mkdir()
            sessions = root / ".codex/sessions"
            sessions.mkdir(parents=True)
            (sessions / "private-name.jsonl").write_text(
                '{"type":"session_meta","id":"sensitive"\n'
            )
            with language("en"):
                report = localize_report(collect(root, 2026, timezone.utc, NOW))
                output = markdown(report)
        for data in (json.dumps(report, ensure_ascii=False), output):
            self.assertNotRegex(data, HAN)
            self.assertNotIn("sensitive", data)
            self.assertNotIn("private-name", data)
        self.assertIn("Detected only", output)
        self.assertIn("No token counts available", output)
        self.assertIn("Incomplete or invalid Codex record", output)
        self.assertNotIn("## API prices", output)
