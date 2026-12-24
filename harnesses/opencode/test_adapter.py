import json
import sqlite3
from contextlib import closing

from harnesses.opencode import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit


class OpenCodeTests(AdapterTestCase):
    def test_sqlite_versions_and_forks(self):
        folder = self.home / ".local/share/opencode"
        folder.mkdir(parents=True)
        path = folder / "opencode.db"
        start = 1780000000000
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE session(id, parent_id, time_created);
                CREATE TABLE session_v2(id, parent_id, time_created);
                CREATE TABLE message(id, session_id, time_created, data);
                CREATE TABLE session_message(id, session_id, time_created, type, data);
                INSERT INTO session VALUES('s', NULL, 1780000000000), ('fork', NULL, 1780000010000);
                INSERT INTO session_v2 VALUES('c', 's', 1780000000000);
            """)
            tokens = dict(input=4, output=5, reasoning=3, cache=dict(read=7, write=2))
            row = dict(
                role="assistant", modelID="test", time=dict(created=start, completed=start + 1000)
            )
            v1 = json.dumps(dict(row, tokens=dict(tokens, total=18)))
            db.executemany(
                "INSERT INTO message VALUES(?,?,?,?)",
                [
                    ("m", "s", start, v1),
                    ("copy", "fork", start + 11000, v1),
                    ("bad", "s", start, "{"),
                ],
            )
            v2 = json.dumps(dict(model=dict(id="test2"), tokens=tokens))
            db.execute(
                "INSERT INTO session_message VALUES(?,?,?,?,?)", ("c1", "c", start, "assistant", v2)
            )
            db.commit()
        before = path.read_bytes()
        adapter.scan(self.home, self.sink)
        self.assertEqual(before, path.read_bytes())
        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", start / 1000 + 1, 18, "test", cached=7),
                Event("c", start / 1000, 21, "test2", child=True, cached=7),
            ],
        )
        self.assertEqual(
            {r.model: r.split for r in self.sink.rows},
            {"test": TokenSplit(4, 7, 5, 2), "test2": TokenSplit(4, 7, 8, 2)},
        )

    def test_reasoning_requires_matching_total(self):
        tokens = dict(input=4, output=5, reasoning=3, cache=dict(read=7, write=2))
        self.assertEqual(adapter._split(tokens, 21, False), TokenSplit(4, 7, 8, 2))
        self.assertIsNone(adapter._split(tokens, 18, True))
        self.assertIsNone(adapter._split(tokens, 17, False))
        self.assertIsNone(adapter._split(dict(tokens, reasoning="3"), 18, False))
        self.assertIsNone(adapter._split(dict(tokens, cache=None), 12, True))
        self.assertIsNone(adapter._split({"total": 18}, 18, True))
