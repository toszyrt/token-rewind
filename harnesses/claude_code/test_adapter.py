import json

from harnesses.claude_code import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit

STAMP = "2026-11-01T01:20:00Z"


class ClaudeCodeTests(AdapterTestCase):
    def test_shared_snapshots_and_agents(self):
        folder = self.home / ".claude/projects/demo"
        agents = folder / "s/subagents"
        agents.mkdir(parents=True)
        msg = dict(
            id="m",
            model="claude-test",
            usage=dict(
                input_tokens=7,
                output_tokens=11,
                cache_creation_input_tokens=13,
                cache_read_input_tokens=17,
                cache_creation={"detail": 13},
            ),
        )
        row = dict(type="assistant", timestamp=STAMP, sessionId="s", message=msg)
        first = dict(row, message=dict(msg, usage=dict(msg["usage"], output_tokens=1)))
        synthetic = dict(row, message=dict(msg, id="fake", model="<synthetic>"))
        user = dict(type="user", timestamp=STAMP, sessionId="s", uuid="u", message={})
        (folder / "s.jsonl").write_text(
            "\n".join(map(json.dumps, (user, first, row, synthetic))) + '\n{"assistant":'
        )
        child = dict(row, message=dict(msg, id="other"))
        (agents / "agent-a.jsonl").write_text(json.dumps(row) + "\n" + json.dumps(child))
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertEqual(self.sink.skipped, 1)
        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", STAMP),
                Event("s", STAMP, 48, "claude-test", cached=17),
                Event("s/agent-a", STAMP, 48, "claude-test", child=True, cached=17),
            ],
        )
        self.assertCountEqual(
            [r.split for r in self.sink.rows],
            [None, TokenSplit(7, 17, 11, 13), TokenSplit(7, 17, 11, 13)],
        )

    def test_skip_conflicting_price_split_only(self):
        folder = self.home / ".claude/projects/demo"
        folder.mkdir(parents=True)
        records = []
        for i, total in enumerate((18, 100)):
            msg = dict(id=str(i), usage=dict(input_tokens=7, output_tokens=11, total_tokens=total))
            records.append(dict(type="assistant", timestamp=STAMP, sessionId="s", message=msg))
        (folder / "s.jsonl").write_text("\n".join(map(json.dumps, records)))
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [18, 18])
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(7, 0, 11), None])
