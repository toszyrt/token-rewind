"""Claude Code local transcripts. See code.claude.com/docs/en/agent-sdk/cost-tracking."""

import json
import os
from pathlib import Path

from token_rewind.contracts import EventSink, TokenSplit

ID = "claude_code"
COMMANDS = ("claude",)
MARKERS = (".claude",)
NAME = "Claude Code"


def _usage(usage):
    if not isinstance(usage, dict):
        return None, None, None
    # Anthropic's input excludes BOTH kinds of cache. Nested fields are breakdowns.
    parts = (
        usage.get("input_tokens"),
        usage.get("cache_read_input_tokens", 0),
        usage.get("output_tokens"),
        usage.get("cache_creation_input_tokens", 0),
    )
    if not all(type(x) is int and x >= 0 for x in parts):
        return None, None, None
    total = sum(parts)
    reported = usage.get("total_tokens", total)
    split = TokenSplit(*parts) if type(reported) is int and reported == total else None
    return total, usage.get("cache_read_input_tokens"), split


def scan(home: Path, sink: EventSink) -> None:
    custom = os.getenv("CLAUDE_CONFIG_DIR") if home == Path.home() else None
    root = (Path(custom).expanduser() if custom else home / ".claude") / "projects"
    if not root.is_dir():
        return
    sink.found()
    sink.note("按助手消息 ID 去重，含缓存读写。部分版本只保存输出占位值，实际用量可能更高。")
    unique = {}
    for path in sorted(root.rglob("*.jsonl")):
        if path.is_symlink() or not path.is_file():
            continue
        agent = path.stem.startswith("agent-") or "subagents" in path.relative_to(root).parts
        try:
            with path.open("rb") as source:
                for raw in source:
                    if b'"assistant"' not in raw and b'"user"' not in raw:
                        continue
                    try:
                        row = json.loads(raw)
                    except (ValueError, RecursionError):
                        sink.skip("无法解析的 JSONL 行")
                        continue
                    if not isinstance(row, dict) or row.get("type") not in ("assistant", "user"):
                        continue
                    user = row["type"] == "user"
                    if user and (
                        row.get("isMeta") or row.get("isCompactSummary") or "toolUseResult" in row
                    ):
                        continue
                    msg = row.get("message")
                    if not isinstance(msg, dict) or msg.get("model") == "<synthetic>":
                        continue
                    mid = (
                        row.get("uuid")
                        if user
                        else (msg.get("id") or row.get("requestId") or row.get("uuid"))
                    )
                    stamp = row.get("timestamp")
                    if not isinstance(mid, str) or not isinstance(stamp, str):
                        sink.skip("缺少消息 ID 或时间")
                        continue
                    child = agent or bool(row.get("isSidechain") or row.get("agentId"))
                    sid = row.get("sessionId") or path.stem
                    if child:
                        sid = f"{sid}/{row.get('agentId') or path.stem}"
                    model = None if user else msg.get("model")
                    usage = None if user else msg.get("usage")
                    total, cached, split = _usage(usage)
                    # Parallel tool calls can share an ID. Keep a single, most complete snapshot.
                    priority = (total if total is not None else -1, not child, stamp)
                    if mid not in unique or priority > unique[mid][0]:
                        unique[mid] = priority, sid, stamp, total, model, child, cached, split
        except OSError:
            sink.skip("无法读取的会话文件")
    for _, sid, stamp, total, model, child, cached, split in unique.values():
        if isinstance(sid, str):
            sink.emit(
                sid,
                stamp,
                total,
                model if isinstance(model, str) else None,
                child=child,
                cached=cached,
                split=split,
            )
