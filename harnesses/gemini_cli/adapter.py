"""Gemini CLI. Source: google-gemini/gemini-cli, core/src/services/chatRecordingService.ts."""

import json
from pathlib import Path

from token_rewind.contracts import EventSink, TokenSplit

ID = "gemini_cli"
COMMANDS = ("gemini",)
NAME = "Gemini CLI"


def _records(path, sink):
    with path.open("rb") as source:
        if path.suffix == ".json":
            data = json.load(source)
            if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
                sink.skip("不支持的会话格式")
                return
            yield data
            yield from data["messages"]
        else:
            for raw in source:
                if raw.strip():
                    try:
                        yield json.loads(raw)
                    except (ValueError, RecursionError):
                        sink.skip("无法解析的 JSONL 行")


def _split(tokens, total, cached):
    if total is None or cached is None:
        return None
    prompt, output = tokens.get("input"), tokens.get("output")
    thoughts = tokens.get("thoughts", 0)
    if not all(type(n) is int and n >= 0 for n in (prompt, output, thoughts)):
        return None
    if cached > prompt:
        return None
    # Accept either a separate thought count or an output count that includes it.
    if prompt + output + thoughts == total:
        output += thoughts
    elif prompt + output != total or thoughts > output:
        return None
    return TokenSplit(prompt - cached, cached, output)


def scan(home: Path, sink: EventSink) -> None:
    # Antigravity alone may create ~/.gemini, so require CLI-specific chat storage.
    root = home / ".gemini" / "tmp"
    dirs = sorted(d for d in root.glob("*/chats") if d.is_dir() and not d.is_symlink())
    if not dirs:
        return
    sink.found()
    sink.note("按消息 ID 合并 JSON 与 JSONL，只计 tokens.total。回退对话前已产生的用量仍计入。")
    unique = {}
    for folder in dirs:
        for path in sorted(folder.rglob("*.json*")):
            if path.suffix not in (".json", ".jsonl") or path.is_symlink() or not path.is_file():
                continue
            sid, child = path.stem, path.parent != folder
            try:
                for row in _records(path, sink):
                    if not isinstance(row, dict):
                        continue
                    if isinstance(row.get("sessionId"), str):
                        sid = row["sessionId"]
                        child = child or row.get("kind") == "subagent"
                    if row.get("type") not in ("gemini", "user"):
                        continue
                    mid, stamp = row.get("id"), row.get("timestamp")
                    if not isinstance(mid, str) or not isinstance(stamp, str):
                        sink.skip("缺少消息 ID 或时间")
                        continue
                    user = row["type"] == "user"
                    tokens = None if user else row.get("tokens")
                    # Gemini includes cached tokens in promptTokenCount and reports total separately.
                    total = tokens.get("total") if isinstance(tokens, dict) else None
                    if type(total) is not int or total <= 0:
                        total = None  # CLI stores 0 for missing totalTokenCount.
                    cached = tokens.get("cached") if total is not None else None
                    if type(cached) is not int or not 0 <= cached <= total:
                        cached = None
                    model = None if user else row.get("model")
                    # ID is stable across append-only updates and JSON -> JSONL migration.
                    if mid not in unique or total is not None:
                        unique[mid] = (
                            sid,
                            stamp,
                            total,
                            model,
                            child,
                            cached,
                            _split(tokens, total, cached),
                        )
            except (OSError, ValueError, RecursionError):
                sink.skip("无法读取的会话文件")
    for sid, stamp, total, model, child, cached, split in unique.values():
        sink.emit(
            sid,
            stamp,
            total,
            model if isinstance(model, str) else None,
            child=child,
            cached=cached,
            split=split,
        )
