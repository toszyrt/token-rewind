import json

from harnesses.copilot import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit

STAMP = "2026-04-12T11:12:13Z"


def row(event, stamp=STAMP, **data):
    return json.dumps(dict(type=event, timestamp=stamp, data=data)) + "\n"


class CopilotTests(AdapterTestCase):
    def setUp(self):
        super().setUp()
        self.events = self.home / ".copilot/session-state/aa/events.jsonl"
        self.chat = self.home / ".config/Code/User/workspaceStorage/aa/chatSessions/w.jsonl"

    def test_empty_profile_and_empty_chats(self):
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.detected)
        self.events.parent.mkdir(parents=True)
        self.events.write_text(row("session.start"))
        self.chat.parent.mkdir(parents=True)
        self.chat.write_text(
            json.dumps({"kind": 0, "v": {"responderUsername": "GitHub Copilot", "requests": []}})
        )
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertFalse(self.sink.rows)

    def test_no_recount(self):
        self.events.parent.mkdir(parents=True)
        call = row(
            "assistant.usage",
            apiCallId="a",
            model="foo",
            inputTokens=50,
            cacheReadTokens=20,
            outputTokens=5,
            reasoningTokens=3,
        )
        snapshot = row(
            "session.shutdown",
            modelMetrics={"foo": {"usage": {"inputTokens": 80, "outputTokens": 10}}},
        )
        self.events.write_text(call * 2 + "malformed line\n" + snapshot * 2)
        adapter.scan(self.home, self.sink)
        self.assertEqual(
            self.sink.rows,
            [Event("aa", STAMP, 55, "foo"), Event("aa", STAMP, 35, "foo", active=False)],
        )
        self.assertEqual(self.sink.skipped, 1)
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(30, 20, 5), None])

    def test_cli_cache_details_required_for_pricing(self):
        self.events.parent.mkdir(parents=True)
        items = [
            dict(cacheReadTokens=10, cacheWriteTokens=3, reasoningTokens=1),
            dict(cacheReadTokens=20, cacheWriteTokens=1),
            dict(cacheReadTokens=0, cacheDetailsReported=False),
            dict(cacheReadTokens=False),
            {},
        ]
        self.events.write_text(
            "".join(
                row("assistant.usage", apiCallId=str(i), inputTokens=20, outputTokens=4, **data)
                for i, data in enumerate(items)
            )
        )
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [24] * 5)
        self.assertEqual(
            [r.split for r in self.sink.rows], [TokenSplit(7, 10, 4, 3), None, None, None, None]
        )

    def test_ambiguous_day(self):
        self.events.parent.mkdir(parents=True)
        self.events.write_text(
            row("user.message")
            + row(
                "session.shutdown",
                "2026-04-13T00:00:01Z",
                modelMetrics={"foo": {"usage": {"inputTokens": 80, "outputTokens": 10}}},
            )
        )
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [None])
        self.assertTrue(self.sink.notes)

    def test_chat_patches(self):
        self.chat.parent.mkdir(parents=True)
        patches = [
            {"kind": 0, "v": {"sessionId": "s", "requests": []}},
            {
                "kind": 2,
                "k": ["requests"],
                "v": [
                    {"timestamp": 1800000000000, "modelId": "copilot/foo"},
                    {"timestamp": 1800000000000, "modelId": "other/bar"},
                ],
            },
            {
                "kind": 1,
                "k": ["requests", 0, "modelTotals"],
                "v": [{"model": "foo", "inputTokens": 20, "cachedTokens": 4, "outputTokens": 6}],
            },
        ]
        self.chat.write_text("\n".join(map(json.dumps, patches)))
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertEqual(self.sink.rows, [Event("s", 1800000000, 26, "foo")])
        self.assertIsNone(self.sink.rows[0].split)
