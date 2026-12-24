import json

from harnesses.pi import adapter
from tests.helpers import AdapterTestCase, Event
from token_rewind.contracts import TokenSplit


class PiTests(AdapterTestCase):
    def test_fork(self):
        root, sink = self.home, self.sink
        (root / ".openclaw/agents/demo/sessions").mkdir(parents=True)
        adapter.scan(root, sink)
        self.assertFalse(sink.detected)
        folder = root / ".pi/agent/sessions/demo"
        folder.mkdir(parents=True)
        t = "2026-12-01T12:00:00.000Z"
        parent = dict(type="session", id="original", timestamp=t)
        old = dict(
            type="message",
            id="a",
            timestamp=t,
            message=dict(
                role="assistant",
                model="alias",
                responseModel="concrete",
                usage=dict(totalTokens=100, cacheRead=80),
            ),
        )
        fork = dict(
            type="session", id="fork", timestamp="2026-12-02T12:00:00.000Z", parentSession="z.jsonl"
        )
        new = dict(
            type="message",
            id="b",
            timestamp=fork["timestamp"],
            message=dict(
                role="assistant",
                usage=dict(
                    input=10, output=8, reasoning=4, cacheRead=20, cacheWrite=3, cacheWrite1h=2
                ),
            ),
        )
        extra = dict(
            type="compaction",
            id="c",
            timestamp=fork["timestamp"],
            tokensBefore=1000,
            usage=dict(totalTokens=6),
        )
        usage = dict(
            type="usage",
            id="d",
            timestamp=fork["timestamp"],
            model="aux",
            usage=dict(totalTokens=5),
        )
        # Fork sorts first. A pure copy must not create another session.
        for filename, entries in (
            ("a", [fork, old, new, extra, usage]),
            ("b", [dict(fork, id="copy"), old]),
            ("z", [parent, old]),
        ):
            (folder / f"{filename}.jsonl").write_text("\n".join(map(json.dumps, entries)))
        adapter.scan(root, sink)
        self.assertCountEqual(
            sink.rows,
            [
                Event("original", t, 100, "concrete", cached=80),
                Event("fork", fork["timestamp"], 41, cached=20),
                Event("fork", fork["timestamp"], 6),
                Event("fork", fork["timestamp"], 5, "aux"),
            ],
        )
        self.assertEqual([r.split for r in sink.rows if r.split], [TokenSplit(10, 20, 8, 3)])

    def test_unreconciled_and_aggregated_calls_still_count(self):
        folder = self.home / ".pi/agent/sessions"
        folder.mkdir(parents=True)
        ts = "2026-12-01T12:00:00.000Z"
        usage = dict(totalTokens=20, input=10, output=5, cacheRead=4, cacheWrite=1)
        entries = [dict(type="session", id="original", timestamp=ts)]
        for i, changes in enumerate(
            [{}, dict(totalTokens=21), dict(cacheRead=True), dict(imageOutput=1)]
        ):
            msg = dict(role="assistant", model="test", usage=dict(usage, **changes))
            entries.append(dict(type="message", id=str(i), timestamp=ts, message=msg))
        entries.append(dict(type="compaction", id="c", timestamp=ts, model="test", usage=usage))
        (folder / "one.jsonl").write_text("\n".join(map(json.dumps, entries)))
        adapter.scan(self.home, self.sink)
        self.assertEqual([r.tokens for r in self.sink.rows], [20, 21, 20, 20, 20])
        self.assertEqual(
            [r.split for r in self.sink.rows], [TokenSplit(10, 4, 5, 1), None, None, None, None]
        )
