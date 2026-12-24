"""Capture adapter events in isolation, before time-zone or aggregation logic."""

import json
import unittest
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.contracts import TokenSplit


@dataclass(frozen=True)
class Event:
    session: str
    timestamp: str | float | datetime
    tokens: int | None = None
    model: str | None = None
    child: bool = False
    active: bool = True
    cached: int | None = None
    split: TokenSplit | None = field(default=None, compare=False)


class Recorder:
    tz = timezone.utc

    def __init__(self):
        self.detected = False
        self.rows: list[Event] = []
        self.notes: set[str] = set()
        self.skipped = 0

    def found(self):
        self.detected = True

    def note(self, msg):
        self.notes.add(msg)

    def skip(self, msg, n=1):
        self.skipped += n

    def emit(
        self,
        session,
        timestamp,
        tokens=None,
        model=None,
        *,
        child=False,
        active=True,
        cached=None,
        split=None,
    ):
        self.rows.append(Event(session, timestamp, tokens, model, child, active, cached, split))


class AdapterTestCase(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.sink = Recorder()


def editor_request(ts, provider="anthropic", **overrides):
    """Common Cline and Roo Code UI request fixture."""
    counts = dict(tokensIn=50, tokensOut=8, cacheWrites=7, cacheReads=11)
    counts.update(overrides)
    return {
        "type": "say",
        "say": "api_req_started",
        "ts": ts,
        "modelInfo": {"modelId": "example", "providerId": provider},
        "text": json.dumps(counts),
    }
