"""These tests continue to work when the example package moves into harnesses/."""

import json
import unittest
from datetime import timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.metrics import Sink

from . import adapter

SAMPLE = Path(__file__).with_name("sample.jsonl")


class ExampleTests(unittest.TestCase):
    def scan(self, data):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / ".example/usage"
            folder.mkdir(parents=True)
            (folder / "one.jsonl").write_text(data, encoding="utf-8")
            sink = Sink(adapter.ID, adapter.NAME, 2025, timezone.utc)
            adapter.scan(Path(tmp), sink)
            return sink.summary()

    def test_sample(self):
        self.assertEqual(adapter.ID, SAMPLE.parent.name)
        result = self.scan(SAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(result["tokens"], 40)
        self.assertEqual(result["cached_read"], 12)
        self.assertEqual(result["sessions"], 1)
        self.assertEqual(result["subagents"], 1)
        self.assertEqual(result["child_tokens"], 13)
        self.assertEqual(result["models"], {"toy": 27, "toy-mini": 13})
        self.assertNotIn("fixture", json.dumps(result))

    def test_sanitized(self):
        line = SAMPLE.read_text(encoding="utf-8").splitlines()[0]
        result = self.scan(f"{line}\n{line}\nbad\n")
        self.assertEqual(result["tokens"], 27)
        self.assertEqual(result["cached_read"], 8)
        self.assertEqual(result["sessions"], 1)
        self.assertEqual(sum(result["skipped"].values()), 1)
        self.assertNotIn("never-export", json.dumps(result))
