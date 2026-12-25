"""WorkBuddy local session transcripts. One usage snapshot per recorded model response."""

import json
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
    reported = usage.get("total_tokens")
    if split is not None and reported != total:
        split = None
    return total, cached, split


def _stamp(value):
    if type(value) in (int, float) and value > 10**11:
        return value / 1000
    return value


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
        child = "subagents" in parts or path.stem.startswith("agent-")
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
                    msg = row.get("message")
                    if not isinstance(msg, dict) or "usage" not in msg:
                        continue
                    data = row.get("providerData")
                    data = data if isinstance(data, dict) else {}
                    mid = data.get("messageId") or row.get("id")
                    stamp = _stamp(row.get("timestamp"))
                    if not isinstance(mid, str) or type(stamp) not in (int, float, str):
                        sink.skip("缺少消息 ID 或时间")
                        continue
                    if child:
                        # Subagent logs live under <project>/<parent session>/subagents/.
                        parent = parts[-3] if len(parts) >= 4 else path.parent.name
                        sid = f"{parent}/{path.stem}"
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
