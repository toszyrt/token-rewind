import json
import sqlite3

from harnesses.antigravity import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit

STAMP = "2026-01-03T01:35:03Z"


def event(index=1, **changes):
    row = dict(
        step_index=index,
        type="PLANNER_RESPONSE",
        created_at=STAMP,
        model="gemini-test",
        input_tokens=10,
        cache_read_tokens=80,
        output_tokens=5,
    )
    row.update(changes)
    return (json.dumps(row, ensure_ascii=False) + "\n").encode()


class AntigravityTests(AdapterTestCase):
    def setUp(self):
        super().setUp()
        self.root = self.home / ".gemini" / "antigravity"

    def logs(self, root, session="a"):
        folder = root / "brain" / session / ".system_generated" / "logs"
        folder.mkdir(parents=True)
        return folder

    def test_missing(self):
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.detected)

    def test_mirrors_and_checkpoint(self):
        for root in (self.root, self.root.with_name("antigravity-cli")):
            folder = self.logs(root)
            (folder / "transcript.jsonl").write_bytes(
                event() + event() + event(2, type="CHECKPOINT", model=None)
            )
            (folder / "transcript_full.jsonl").write_bytes(event(3))
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertEqual(
            self.sink.rows,
            [
                Event("a", STAMP, 95, "gemini-test", cached=80),
                Event("a", STAMP, 95, active=False, cached=80),
            ],
        )
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(10, 80, 5)] * 2)

    def test_split_matches_winning_step_and_preserves_inconsistent_totals(self):
        folder = self.logs(self.root)
        (folder / "transcript.jsonl").write_bytes(
            event() + event(output_tokens=8) + event(2, total_tokens=105)
        )
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [98, 95])
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(10, 80, 8), None])

    def test_broken_line_and_chunks(self):
        folder = self.logs(self.root) / "chunks" / "transcript"
        folder.mkdir(parents=True)
        data = event(content="中") + b"bad line\n" + event(2, output_tokens=-4).rstrip()
        split = data.index("中".encode()) + 1
        (folder / "00000000.jsonl").write_bytes(data[:split])
        (folder / "00000001.jsonl").write_bytes(data[split:])
        adapter.scan(self.home, self.sink)
        self.assertEqual(self.sink.skipped, 2)
        self.assertEqual([row.tokens for row in self.sink.rows], [95, None])
        self.assertIsNone(self.sink.rows[-1].split)

    def test_summary_flags_and_fallback(self):
        (self.logs(self.root) / "transcript.jsonl").write_bytes(event())
        db = sqlite3.connect(self.root / "conversation_summaries.db")
        db.execute(
            "CREATE TABLE conversation_summaries(conversation_id, last_user_input_time, non_top_level)"
        )
        db.executemany(
            "INSERT INTO conversation_summaries VALUES (?,?,?)",
            [("a", STAMP, 1), ("b", STAMP, 0), ("c", "0001-01-01T00:00:00Z", 0)],
        )
        db.commit()
        db.close()
        adapter.scan(self.home, self.sink)
        self.assertCountEqual(
            self.sink.rows,
            [Event("a", STAMP, 95, "gemini-test", child=True, cached=80), Event("b", STAMP)],
        )
