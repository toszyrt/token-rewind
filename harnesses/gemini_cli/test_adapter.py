import json

from harnesses.gemini_cli import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit

STAMP = "2026-11-01T01:20:00Z"


class GeminiCLITests(AdapterTestCase):
    def test_json_and_jsonl_migration(self):
        folder = self.home / ".gemini/tmp/project/chats"
        (self.home / ".gemini/antigravity").mkdir(parents=True)
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.detected)
        (folder / "s").mkdir(parents=True)
        msg = dict(type="gemini", id="m", model="gemini-test", timestamp=STAMP)
        counted = dict(msg, tokens=dict(input=40, output=10, cached=20, thoughts=5, total=55))
        (folder / "session-x.json").write_text(json.dumps(dict(sessionId="s", messages=[counted])))
        records = [dict(sessionId="s"), msg, counted, {"$rewindTo": "m"}, dict(msg, id="new")]
        (folder / "session-x.jsonl").write_text("\n".join(map(json.dumps, records)))
        (folder / "s/sub.jsonl").write_text(json.dumps(dict(counted, id="c")))
        adapter.scan(self.home, self.sink)
        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", STAMP, 55, "gemini-test", cached=20),
                Event("s", STAMP, model="gemini-test"),
                Event("sub", STAMP, 55, "gemini-test", child=True, cached=20),
            ],
        )
        self.assertCountEqual(
            [r.split for r in self.sink.rows],
            [TokenSplit(20, 20, 15), None, TokenSplit(20, 20, 15)],
        )

    def test_price_split_requires_consistent_counts(self):
        folder = self.home / ".gemini/tmp/project/chats"
        folder.mkdir(parents=True)
        base = dict(input=40, cached=20, output=10, thoughts=5, total=50)
        variants = [
            base,
            dict(base, total=65),
            dict(base, cached=45),
            dict(base, cached=None),
            dict(base, thoughts=-2),
            dict(base, output=True),
        ]
        rows = [
            dict(type="gemini", id=str(i), timestamp=STAMP, tokens=t)
            for i, t in enumerate(variants)
        ]
        (folder / "s.jsonl").write_text("\n".join(map(json.dumps, rows)))
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [50, 65, 50, 50, 50, 50])
        self.assertEqual(
            [r.split for r in self.sink.rows],
            [TokenSplit(20, 20, 10), None, None, None, None, None],
        )
