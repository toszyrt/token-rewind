import json

from harnesses.cline import adapter
from tests.helpers import AdapterTestCase, Event, editor_request
from token_rewind.contracts import TokenSplit

STAMP = 1800000000000


class ClineTests(AdapterTestCase):
    def save(self, rows, task="abc", history=False):
        tasks = self.home / ".config/Code/User/globalStorage/saoudrizwan.claude-dev/tasks"
        root = tasks / task
        root.mkdir(parents=True, exist_ok=True)
        path = root / ("api_conversation_history.json" if history else "ui_messages.json")
        path.write_text(json.dumps(rows))

    def test_cline_explicit_native_and_ambiguous_providers(self):
        self.save(
            [editor_request(STAMP), editor_request(STAMP), editor_request(STAMP + 1000, "openai")]
        )
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertEqual(
            self.sink.rows,
            [
                Event("abc", 1800000000, 76, "example"),
                Event("abc", 1800000001, 58, "example"),
            ],
        )
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(50, 11, 8, 7), None])

    def test_cline_history_is_fallback_only(self):
        row = {
            "role": "assistant",
            "ts": STAMP,
            "metrics": {"tokens": {"prompt": 50, "completion": 8, "cached": 18}},
            "modelInfo": {"providerId": "anthropic", "modelId": "other"},
        }
        self.save([row], history=True)
        self.save([editor_request(STAMP)])
        self.save([row], task="xyz", history=True)
        adapter.scan(self.home, self.sink)
        self.assertEqual(
            self.sink.rows,
            [
                Event("abc", 1800000000, 76, "example"),
                Event("xyz", 1800000000, 76, "other"),
            ],
        )
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(50, 11, 8, 7), None])

    def test_last_valid_breakdown_wins(self):
        self.save(
            [
                editor_request(STAMP),
                editor_request(STAMP, cacheReads=3, cacheWrites=0),
                editor_request(STAMP + 1, "other", cacheReads=0, cacheWrites=0),
                editor_request(STAMP + 2, "other", cacheReads=7, cacheWrites=0),
            ]
        )
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [61, 58, 58])
        self.assertEqual(
            [r.split for r in self.sink.rows], [TokenSplit(50, 3, 8), TokenSplit(50, 0, 8), None]
        )

    def test_unfinished_ignored(self):
        self.save(
            [dict(editor_request(STAMP), text="{}"), dict(editor_request(STAMP), text="bad JSON")]
        )
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.rows)
        self.assertEqual(self.sink.skipped, 1)
