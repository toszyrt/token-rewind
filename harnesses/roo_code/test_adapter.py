import json

from harnesses.roo_code import adapter
from tests.helpers import AdapterTestCase, Event, editor_request
from token_rewind.contracts import TokenSplit


class RooCodeTests(AdapterTestCase):
    def test_roo_input_is_already_normalized(self):
        stamp = 1800000000000
        root = self.home / ".config/Code/User/globalStorage/rooveterinaryinc.roo-cline/tasks/abc"
        root.mkdir(parents=True)
        rows = [
            editor_request(stamp),
            editor_request(None),
            editor_request(stamp + 1, tokensOut=-10),
            dict(editor_request(stamp), say="deleted_api_reqs"),
        ]
        (root / "ui_messages.json").write_text(json.dumps(rows))
        adapter.scan(self.home, self.sink)
        self.assertEqual(self.sink.rows, [Event("abc", 1800000000, 58)])
        self.assertEqual(self.sink.skipped, 2)
        self.assertEqual(self.sink.rows[0].split, TokenSplit(32, 11, 8, 7))

    def test_overlapping_cache_preserves_usage_without_pricing(self):
        root = self.home / ".config/Code/User/globalStorage/rooveterinaryinc.roo-cline/tasks/abc"
        root.mkdir(parents=True)
        row = editor_request(1800000000000, cacheReads=50, cacheWrites=1)
        (root / "ui_messages.json").write_text(json.dumps([row]))
        adapter.scan(self.home, self.sink)
        self.assertEqual(self.sink.rows[0].tokens, 58)
        self.assertIsNone(self.sink.rows[0].split)
