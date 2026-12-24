import json

from harnesses.codex import adapter
from harnesses.codex.fixtures import row
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit


class CodexTests(AdapterTestCase):
    def test_inherited_total_and_new_response(self):
        logs = self.home / ".codex/sessions"
        logs.mkdir(parents=True)
        stamp = "2025-04-01T01:00:00Z"
        usage = {
            "input_tokens": 20,
            "cached_input_tokens": 15,
            "output_tokens": 7,
            "reasoning_output_tokens": 4,
        }
        info = {"total_token_usage": {"total_tokens": 5000}, "last_token_usage": usage}
        rows = [
            {"type": "session_meta", "payload": {"id": "session"}},
            {"type": "event_msg", "payload": {"type": "token_count", "info": info}},
            {
                "type": "token_usage_record",
                "payload": {"model": "model", "response_id": "r", "usage": usage},
            },
        ]
        path = logs / "session.jsonl"
        path.write_text("\n".join(json.dumps(dict(r, timestamp=stamp)) for r in rows))
        adapter.scan(self.home, self.sink)
        self.assertEqual(self.sink.rows, [Event("session", stamp, 27, "model", cached=15)])
        self.assertEqual(self.sink.rows[0].split, TokenSplit(5, 15, 7))

    def test_writes_and_inconsistent_usage(self):
        logs = self.home / ".codex/sessions"
        logs.mkdir(parents=True)
        stamp = "2025-04-01T01:00:00Z"
        base = dict(input_tokens=20, output_tokens=7, cached_input_tokens=15)
        cases = [
            (dict(total_tokens=27, cache_write_input_tokens=0), TokenSplit(5, 15, 7)),
            (dict(total_tokens=27, cache_write_input_tokens=3), TokenSplit(2, 15, 7, 3)),
            (dict(total_tokens=30, cache_write_input_tokens=3), TokenSplit(5, 15, 7, 3)),
            (dict(total_tokens=27, cache_write_input_tokens=6), None),
            (dict(cache_write_input_tokens=3), None),
            (dict(total_tokens=30), None),
            (dict(cached_input_tokens=None), None),
            (dict(cached_input_tokens=22), None),
            (dict(total_tokens=27, output_tokens=True), None),
        ]
        data = "".join(
            row("token_usage_record", stamp, response_id=str(i), usage=base | fields)
            for i, (fields, _) in enumerate(cases)
        )
        (logs / "session.jsonl").write_text(data)
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.split for r in self.sink.rows], [expected for _, expected in cases])
        self.assertEqual([r.tokens for r in self.sink.rows], [27, 27, 30, 27, 27, 30, 27, 27, 27])

    def test_legacy_only_prices_a_matching_last_response(self):
        logs = self.home / ".codex/sessions"
        logs.mkdir(parents=True)
        stamp = "2025-04-01T01:00:00Z"
        last = dict(input_tokens=100, cached_input_tokens=90, output_tokens=10)
        data = ""
        for total, cached in [(9000, 3000), (9110, 3090), (9330, 3270), (9440, 3290)]:
            info = dict(
                total_token_usage=dict(total_tokens=total, cached_input_tokens=cached),
                last_token_usage=last,
            )
            data += row("event_msg", stamp, type="token_count", info=info)
        (logs / "session.jsonl").write_text(data)
        adapter.scan(self.home, self.sink)
        split = TokenSplit(10, 90, 10)
        self.assertEqual([r.tokens for r in self.sink.rows], [110, 110, 220, 110])
        self.assertEqual([r.split for r in self.sink.rows], [split, split, None, None])
