import json
import sqlite3
from datetime import datetime

from harnesses.docker_agent import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit


class DockerAgentTests(AdapterTestCase):
    def setUp(self):
        super().setUp()
        self.path = self.home / ".cagent/session.db"

    def create(self, rows):
        self.path.parent.mkdir()
        conn = sqlite3.connect(self.path)
        conn.executescript("""
            CREATE TABLE sessions(id, parent_id, created_at, input_tokens);
            INSERT INTO sessions VALUES ('root',NULL,'2026-01-01T00:00:00Z',10000),
                ('fork',NULL,'2026-01-02T00:00:00Z',10000),
                ('child','root','2026-01-01T04:30:00Z',5000);
            CREATE TABLE session_items(id INTEGER PRIMARY KEY, session_id, item_type, implicit, message_json);
        """)
        conn.executemany(
            "INSERT INTO session_items VALUES (NULL,?, 'message', 0, ?)",
            [(sid, json.dumps(msg)) for sid, msg in rows],
        )
        conn.commit()
        conn.close()

    def test_detector_no_db(self):
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.detected)
        plugin = self.home / ".docker/cli-plugins/docker-agent"
        plugin.parent.mkdir(parents=True)
        plugin.touch()
        adapter.scan(self.home, self.sink)
        self.assertTrue(self.sink.detected)
        self.assertFalse(self.sink.rows)
        self.assertFalse(self.path.exists())

    def test_count_cache_and_skip_fork(self):
        one = dict(
            role="assistant",
            created_at="2026-01-01T04:00:00Z",
            model="foo",
            usage=dict(
                input_tokens=10,
                output_tokens=5,
                cached_input_tokens=20,
                cached_write_tokens=7,
                reasoning_tokens=2,
            ),
        )
        child = dict(one, created_at="2026-01-01T05:00:00Z", message_id="x")
        self.create([("root", one), ("fork", one), ("child", child), ("child", child)])
        before = self.path.read_bytes()
        adapter.scan(self.home, self.sink)
        self.assertEqual(
            self.sink.rows,
            [
                Event(
                    "root",
                    datetime.fromisoformat("2026-01-01T04:00:00+00:00"),
                    42,
                    "foo",
                    cached=20,
                ),
                Event(
                    "child",
                    datetime.fromisoformat("2026-01-01T05:00:00+00:00"),
                    42,
                    "foo",
                    child=True,
                    cached=20,
                ),
            ],
        )
        self.assertEqual([r.split for r in self.sink.rows], [TokenSplit(10, 20, 5, 7)] * 2)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_unknown_usage_and_no_timestamp(self):
        missing = dict(
            role="assistant", usage=dict(input_tokens=90, output_tokens=0, output_unreported=True)
        )
        stamp = "2026-01-01T05:00:00Z"
        self.create(
            [
                ("root", missing),
                ("root", dict(missing, created_at=stamp)),
                ("root", dict(role="user", created_at=stamp, recall=True)),
            ]
        )
        adapter.scan(self.home, self.sink)
        self.assertEqual(self.sink.skipped, 1)
        self.assertEqual(
            self.sink.rows, [Event("root", datetime.fromisoformat("2026-01-01T05:00:00+00:00"))]
        )
        self.assertIsNone(self.sink.rows[0].split)
