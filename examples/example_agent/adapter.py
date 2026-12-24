"""Copy this folder into harnesses/ and adapt it to a local JSONL format."""

import json
from pathlib import Path

from token_rewind.contracts import EventSink

ID = "example_agent"
NAME = "Example Agent"
COMMANDS = ("example-agent",)
MARKERS = (".example",)


def scan(home: Path, sink: EventSink) -> None:
    root = home / ".example" / "usage"
    if not root.is_dir() or root.is_symlink():
        return
    sink.found()
    seen = set()
    for path in sorted(root.glob("*.jsonl")):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            with path.open("rb") as rows:
                for raw in rows:
                    try:
                        row = json.loads(raw)
                        sid, response = row["session"], row["response"]
                        if not all(isinstance(v, str) and v for v in (sid, response)):
                            raise ValueError
                        if (sid, response) in seen:
                            continue
                        # Total already includes cache reads. Never forward the prompt.
                        sink.emit(
                            sid,
                            row["time"],
                            row.get("total"),
                            row.get("model"),
                            child=bool(row.get("child")),
                            cached=row.get("cache_read"),
                        )
                        seen.add((sid, response))
                    except (KeyError, TypeError, ValueError, RecursionError):
                        sink.skip("示例记录格式无效")
        except OSError:
            sink.skip("示例文件不可读")
