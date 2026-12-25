import json

from harnesses.workbuddy import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit

STAMP = 1798165015755  # milliseconds


def snap(sid, mid, inp, out, cached=None, total=None, model="glm-5.3", stamp=STAMP):
    total = inp + out if total is None else total
    usage = dict(input_tokens=inp, output_tokens=out, total_tokens=total)
    if cached is not None:
        usage["cache_read_input_tokens"] = cached
    return dict(
        id=f"row-{mid}",
        timestamp=stamp,
        type="function_call",
        sessionId=sid,
        providerData=dict(messageId=mid, model=model),
        message=dict(usage=usage),
    )


class WorkBuddyTests(AdapterTestCase):
    def write_rows(self, relative_path, *rows):
        path = self.home / ".workbuddy/projects" / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(map(json.dumps, rows)))

    def test_deduplicate_by_instant_across_timestamp_formats(self):
        start = 1_767_225_600  # 2026-01-01 00:00 UTC
        self.write_rows(
            "demo/s.jsonl",
            snap("s", "m1", 8, 2, stamp=start * 1000),
            snap("s", "m1", 8, 2, stamp="2026-01-01T00:00:01Z"),
            snap("s", "m1", 18, 2, stamp="invalid"),
            snap("s", "m2", 9, 2, stamp="2026-01-01T08:00:00+08:00"),
            snap("s", "m2", 9, 2, stamp="2026-01-01T00:00:02Z"),
            snap("s", "m3", 10, 2, stamp=start + 3),
            snap("s", "m3", 20, 2, stamp="2026-01-01T00:00:04"),
        )

        adapter.scan(self.home, self.sink)

        self.assertEqual(self.sink.skipped, 2)
        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", start + 1, 10, "glm-5.3", cached=0),
                Event("s", start + 2, 11, "glm-5.3", cached=0),
                Event("s", start + 3, 12, "glm-5.3", cached=0),
            ],
        )

    def test_only_model_responses_contribute_usage(self):
        assistant = dict(snap("s", "m1", 8, 2), type="message")
        assistant["message"]["role"] = "assistant"
        user = dict(snap("s", "m2", 9, 2), type="message")
        user["message"]["role"] = "user"
        self.write_rows(
            "demo/s.jsonl",
            assistant,
            user,
            dict(snap("s", "m3", 10, 2), type="message", role="user"),
            dict(snap("s", "m4", 11, 2), type="function_call_result"),
            dict(snap("s", "m1", 12, 2), type="reasoning"),
            dict(snap("s", "m5", 13, 2), type="message", role="assistant"),
        )

        adapter.scan(self.home, self.sink)

        self.assertCountEqual(
            self.sink.rows,
            [Event("s", STAMP / 1000, size, "glm-5.3", cached=0) for size in (10, 15)],
        )

    def test_workspace_or_file_name_alone_does_not_imply_subagent(self):
        self.write_rows("subagents/s.jsonl", snap("s", "m1", 8, 2))
        self.write_rows("demo/agent-a.jsonl", snap("agent-a", "m2", 9, 2))

        adapter.scan(self.home, self.sink)

        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", STAMP / 1000, 10, "glm-5.3", cached=0),
                Event("agent-a", STAMP / 1000, 11, "glm-5.3", cached=0),
            ],
        )

    def test_snapshots_missing_cache_and_bad_lines(self):
        folder = self.home / ".workbuddy/projects/demo"
        folder.mkdir(parents=True)
        user = dict(type="message", role="user", timestamp=STAMP, sessionId="s", content=[])
        assistant = snap("s", "m2", 10, 5, model="minimax-m4")
        assistant["type"] = "message"
        records = [
            user,
            snap("s", "m1", 100, 20, cached=40),
            snap("s", "m1", 120, 30, cached=90),
            assistant,
        ]
        text = "\n".join(map(json.dumps, records)) + '\n{"message":{"usage":\n'
        (folder / "s.jsonl").write_text(text)

        adapter.scan(self.home, self.sink)

        self.assertTrue(self.sink.detected)
        self.assertEqual(self.sink.skipped, 1)
        self.assertCountEqual(
            self.sink.rows,
            [
                Event("s", STAMP / 1000, 150, "glm-5.3", cached=90),
                Event("s", STAMP / 1000, 15, "minimax-m4", cached=0),
            ],
        )
        self.assertCountEqual(
            [r.split for r in self.sink.rows],
            [TokenSplit(30, 90, 30), TokenSplit(10, 0, 5)],
        )

    def test_conflicting_total_keeps_usage_only(self):
        folder = self.home / ".workbuddy/projects/demo"
        folder.mkdir(parents=True)
        row = snap("s", "m", 8, 2, total=999)
        (folder / "s.jsonl").write_text(json.dumps(row))

        adapter.scan(self.home, self.sink)

        self.assertEqual(self.sink.rows, [Event("s", STAMP / 1000, 10, "glm-5.3", cached=0)])
        self.assertEqual(self.sink.rows[0].split, None)

    def test_subagent_logs_are_children(self):
        parent = "5e8b18b9-b50c-4b57-be60-eb8ffe1dc413"
        folder = self.home / ".workbuddy/projects/demo" / parent / "subagents"
        folder.mkdir(parents=True)
        row = snap("child-sid", "m", 25, 5, cached=20, model="kimi-k3")
        (folder / "agent-a.jsonl").write_text(json.dumps(row))

        adapter.scan(self.home, self.sink)

        self.assertEqual(
            self.sink.rows,
            [Event(f"{parent}/agent-a", STAMP / 1000, 30, "kimi-k3", child=True, cached=20)],
        )
        self.assertEqual(self.sink.rows[0].split, TokenSplit(5, 20, 5))

    def test_malformed_usage_counts_activity_without_tokens(self):
        folder = self.home / ".workbuddy/projects/demo"
        folder.mkdir(parents=True)
        row = snap("s", "m", 8, 2)
        row["message"]["usage"] = dict(input_tokens="8", output_tokens=2, total_tokens=10)
        (folder / "s.jsonl").write_text(json.dumps(row))

        adapter.scan(self.home, self.sink)

        self.assertEqual(self.sink.rows, [Event("s", STAMP / 1000, None, "glm-5.3")])
        self.assertEqual(self.sink.rows[0].split, None)

    def test_missing_total_keeps_usage_split(self):
        folder = self.home / ".workbuddy/projects/demo"
        folder.mkdir(parents=True)
        row = snap("s", "m", 10, 4, cached=6)
        del row["message"]["usage"]["total_tokens"]
        (folder / "s.jsonl").write_text(json.dumps(row))

        adapter.scan(self.home, self.sink)

        self.assertEqual(self.sink.rows, [Event("s", STAMP / 1000, 14, "glm-5.3", cached=6)])
        self.assertEqual(self.sink.rows[0].split, TokenSplit(4, 6, 4))

    def test_missing_directory_stays_undetected(self):
        adapter.scan(self.home, self.sink)
        self.assertFalse(self.sink.detected)
        self.assertEqual(self.sink.rows, [])
