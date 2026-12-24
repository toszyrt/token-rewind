"""Cline family: read one log per task, never combine snapshots and history."""

import json
from pathlib import Path

from .usage import request_split


def _roots(home, extension):
    for base in (home / "Library/Application Support", home / ".config", home / "AppData/Roaming"):
        for editor in ("Code", "Code - Insiders", "Cursor", "VSCodium", "Windsurf"):
            yield base / editor / "User/globalStorage" / extension
    for server in (".vscode-server", ".vscode-server-insiders"):
        yield home / server / "data/User/globalStorage" / extension


def _usage(row, history, cline):
    if history:
        if row.get("role") != "assistant":
            return
        metrics = row.get("metrics")
        data = metrics.get("tokens") if isinstance(metrics, dict) else None
        if not isinstance(data, dict):
            return
        pair = [data.get("prompt"), data.get("completion")]
        cached = [data.get("cached", 0)]
    else:
        if row.get("type") != "say" or row.get("say") != "api_req_started":
            return
        raw = row.get("text")
        if not isinstance(raw, str) or not raw:
            return
        data = json.loads(raw)
        if not isinstance(data, dict) or not ("tokensIn" in data or "tokensOut" in data):
            return  # A request placeholder often precedes the real result.
        pair = [data.get("tokensIn"), data.get("tokensOut")]
        cached = [data.get("cacheWrites", 0), data.get("cacheReads", 0)]
    info = row.get("modelInfo")
    model = None
    native = False
    if cline and isinstance(info, dict):
        model = info.get("modelId")
        # Native Anthropic reports cached input separately. Other Cline providers
        # vary. Roo Code already normalizes tokensIn for both API protocols.
        native = info.get("providerId") == "anthropic"
        if native:
            pair.extend(cached)
    stamp = row.get("ts")  # Date.now() in both extensions
    if type(stamp) is not int or not 0 < stamp <= 253402300799999:
        raise ValueError
    if not all(type(n) is int and n >= 0 for n in pair):
        raise ValueError
    total = sum(pair)
    if not total:
        return
    split = None
    # History lacks a read/write breakdown. An unknown Cline provider may
    # include one or both in its input count. Avoid inferring an uncached rate.
    if history:
        if data.get("cached") == 0:
            split = request_split(total, pair[0], data["cached"], pair[1])
    elif native or not cline or (data.get("cacheReads") == data.get("cacheWrites") == 0):
        write, read = cached
        split = request_split(total, pair[0], read, pair[1], write, inclusive=not native)
    return stamp, total, model if isinstance(model, str) else None, split


def scan_tasks(home: Path, sink, extension: str, *, cline: bool):
    seen = set()
    for folder in _roots(home, extension):
        if not folder.is_dir() or folder.is_symlink():
            continue
        sink.found()
        tasks = folder / "tasks"
        if not tasks.is_dir() or tasks.is_symlink():
            continue
        for task in sorted(tasks.glob("*")):
            if not task.is_dir() or task.is_symlink() or task.name in seen:
                continue
            path = task / "ui_messages.json"
            history = cline and not path.exists()
            if history:
                path = task / "api_conversation_history.json"
            if not path.is_file() or path.is_symlink():
                continue
            try:
                rows = json.loads(path.read_bytes())
                if not isinstance(rows, list):
                    raise ValueError
            except (OSError, ValueError, RecursionError):
                sink.skip("无法读取任务日志")
                continue
            records = {}
            for row in rows:
                if not isinstance(row, dict):
                    continue
                try:
                    result = _usage(row, history, cline)
                except (ValueError, RecursionError):
                    sink.skip("请求时间或用量字段无效")
                    continue
                if result:
                    stamp, count, model, split = result
                    records[stamp] = (count, model, split)
            if records:
                seen.add(task.name)
                for stamp, (count, model, split) in records.items():
                    sink.emit(task.name, stamp / 1000, count, model, split=split)
    if seen:
        sink.note(
            "按扩展任务和事件时间去重，使用请求开始时间。"
            + (
                "原生 Anthropic 另计缓存，其余提供方只加输入与输出。缺失 UI 日志时用助手消息时间。"
                if cline
                else "输入已包含缓存，日志没有模型名称。"
            )
        )
