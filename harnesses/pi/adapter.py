"""Pi Coding Agent. See pi-mono/packages/coding-agent/src/core/{session-manager,agent-session}.ts."""

import json
import os
from pathlib import Path

from harnesses._shared.usage import request_split
from token_rewind.contracts import EventSink

ID = "pi"
COMMANDS = ("pi",)
MARKERS = (".pi/agent",)
NAME = "Pi"


def _total(usage):
    if not isinstance(usage, dict):
        return None
    total = usage.get("totalTokens")
    if type(total) is int and total > 0:
        return total
    # reasoning and imageOutput are subsets of output, cacheWrite1h is part of cacheWrite.
    parts = (
        usage.get("input"),
        usage.get("output"),
        usage.get("cacheRead", 0),
        usage.get("cacheWrite", 0),
    )
    if all(type(n) is int and n >= 0 for n in parts):
        return sum(parts) or None


def _split(kind, usage, total):
    # Tool and summary entries may combine more than one call. The text price
    # table does not cover image output.
    if kind == "assistant" and total is not None and not usage.get("imageOutput"):
        return request_split(
            total,
            usage.get("input"),
            usage.get("cacheRead", 0),
            usage.get("output"),
            usage.get("cacheWrite", 0),
        )


def scan(home: Path, sink: EventSink) -> None:
    override = os.environ.get("PI_CODING_AGENT_DIR") if home == Path.home() else None
    root = (Path(override).expanduser() if override else home / ".pi/agent") / "sessions"
    if not root.is_dir():
        return
    sink.found()
    sink.note("Pi 按条目 ID 与时间合并分叉副本。含明确记录的工具、摘要与额外用量。")
    events = {}
    for path in sorted(root.rglob("*.jsonl")):
        if path.is_symlink() or not path.is_file():
            continue
        sid = None
        try:
            with path.open("rb") as source:
                for raw in source:
                    try:
                        row = json.loads(raw)
                    except (ValueError, RecursionError):
                        sink.skip("无法解析的 Pi 会话行")
                        continue
                    if not isinstance(row, dict):
                        continue
                    kind = row.get("type")
                    if kind == "session":
                        sid = row.get("id")
                        # Prefer the original session, then its oldest available descendant.
                        # parentSession points to a file. Do not follow that path.
                        started = row.get("timestamp")
                        rank = (
                            bool(row.get("parentSession")),
                            started if isinstance(started, str) else "",
                        )
                        continue
                    if not isinstance(sid, str) or not sid:
                        continue
                    if kind == "message":
                        msg = row.get("message")
                        if not isinstance(msg, dict):
                            continue
                        kind = msg.get("role")
                        if kind not in ("assistant", "user", "toolResult"):
                            continue
                    elif kind in ("usage", "compaction", "branch_summary"):
                        msg = row
                    else:
                        continue
                    usage = None if kind == "user" else msg.get("usage")
                    total = _total(usage)
                    cached = usage.get("cacheRead") if total is not None else None
                    if type(cached) is not int or not 0 <= cached <= total:
                        cached = None
                    if kind not in ("assistant", "user") and total is None:
                        continue
                    stamp = row.get("timestamp")
                    if not isinstance(stamp, str):
                        sink.skip("Pi 条目缺少时间")
                        continue
                    model = msg.get("responseModel") or msg.get("model")
                    if kind == "user" or not isinstance(model, str):
                        model = None
                    eid = row.get("id") or msg.get("responseId")
                    # Pi keeps entry IDs and timestamps intact while re-chaining parent IDs on fork.
                    key = (eid if isinstance(eid, str) else (model, total), stamp, kind)
                    if key not in events or rank < events[key][0]:
                        split = _split(kind, usage, total)
                        events[key] = rank, sid, stamp, total, model, cached, split
        except OSError:
            sink.skip("无法读取 Pi 会话文件")
    for _, sid, stamp, total, model, cached, split in events.values():
        sink.emit(sid, stamp, total, model, cached=cached, split=split)
