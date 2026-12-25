"""WorkBuddy local session transcripts. One usage snapshot per recorded model response."""

import json
from datetime import datetime, timezone
from pathlib import Path

from harnesses._shared.usage import request_split
from token_rewind.contracts import EventSink

ID = "workbuddy"
MARKERS = (".workbuddy/projects",)
NAME = "WorkBuddy"


def _usage(usage):
    if not isinstance(usage, dict):
        return None, None, None
    inp, out = usage.get("input_tokens"), usage.get("output_tokens")
    if type(inp) is not int or type(out) is not int or inp < 0 or out < 0:
        return None, None, None
    # input_tokens already includes cache reads; total_tokens is input plus output.
    total = inp + out
    cached = usage.get("cache_read_input_tokens", 0)
    if type(cached) is not int or not 0 <= cached <= inp:
        return total, None, None
    split = request_split(total, inp, cached, out, 0, inclusive=True)
    if split is not None and usage.get("total_tokens", total) != total:
        split = None
    return total, cached, split


def _stamp(value) -> float | None:
    """Compare only valid instants so a bad copy cannot displace a usable snapshot."""
    try:
        if type(value) in (int, float):
            seconds = value / 1000 if value > 10**11 else value
            return datetime.fromtimestamp(seconds, timezone.utc).timestamp()
        if isinstance(value, str):
            dt = datetime.fromisoformat(value)
            if dt.tzinfo is not None:
                return dt.astimezone(timezone.utc).timestamp()
    except (ValueError, OverflowError, OSError):
        return None
    return None


def scan(home: Path, sink: EventSink) -> None:
    root = home / ".workbuddy/projects"
    if not root.is_dir():
        return
    sink.found()
    sink.note("按模型响应的消息 ID 去重，input_tokens 含缓存读取。")
    unique = {}
    for path in sorted(root.rglob("*.jsonl")):
        if path.is_symlink() or not path.is_file():
            continue
        parts = path.relative_to(root).parts
        child = len(parts) >= 4 and parts[-2] == "subagents" and path.stem.startswith("agent-")
        try:
            with path.open("rb") as source:
                for raw in source:
                    if b'"usage"' not in raw:
                        continue
                    try:
                        row = json.loads(raw)
                    except (ValueError, RecursionError):
                        sink.skip("无法解析的 JSONL 行")
                        continue
                    if not isinstance(row, dict):
                        continue
                    if row.get("type") not in ("function_call", "message"):
                        continue
                    msg = row.get("message")
                    if not isinstance(msg, dict) or "usage" not in msg:
                        continue
                    # Some response records omit the role. Reject explicit non-assistant roles.
                    if any(obj.get("role") not in (None, "assistant") for obj in (row, msg)):
                        continue
                    data = row.get("providerData")
                    data = data if isinstance(data, dict) else {}
                    mid = data.get("messageId") or row.get("id")
                    stamp = _stamp(row.get("timestamp"))
                    if not isinstance(mid, str) or not mid or stamp is None:
                        sink.skip("缺少消息 ID 或时间")
                        continue
                    if child:
                        # Subagent logs live under <project>/<parent session>/subagents/.
                        sid = f"{parts[-3]}/{path.stem}"
                    else:
                        sid = row.get("sessionId")
                        if not isinstance(sid, str) or not sid:
                            sid = path.stem
                    total, cached, split = _usage(msg.get("usage"))
                    model = data.get("model")
                    # Rewinds can keep old copies. Keep one, most complete snapshot.
                    priority = (total if total is not None else -1, not child, stamp)
                    if mid not in unique or priority > unique[mid][0]:
                        unique[mid] = priority, sid, stamp, total, model, child, cached, split
        except OSError:
            sink.skip("无法读取的会话文件")
    for _, sid, stamp, total, model, child, cached, split in unique.values():
        sink.emit(
            sid,
            stamp,
            total,
            model if isinstance(model, str) else None,
            child=child,
            cached=cached,
            split=split,
        )
