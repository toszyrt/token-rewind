"""Read local Copilot CLI usage events and VS Code Copilot Chat snapshots."""

import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from harnesses._shared.usage import request_split
from token_rewind.contracts import EventSink

ID = "copilot"
COMMANDS = ("copilot",)
NAME = "GitHub Copilot"


def _obj(value):
    return value if isinstance(value, dict) else {}


def _str(value):
    return value.strip() if isinstance(value, str) else ""


def _total(usage):
    """Cache and reasoning are subsets of the SDK input and output counts."""
    pair = (_obj(usage).get("inputTokens"), _obj(usage).get("outputTokens"))
    if all(type(n) is int and n >= 0 for n in pair):
        return sum(pair)


def _rows(path, sink):
    with path.open("rb") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                if isinstance(record, dict):
                    yield record
                    continue
            except (ValueError, UnicodeError, RecursionError):
                pass
            sink.skip("无法解析的 Copilot 日志行")


def _metrics(data):
    # These two breakdowns overlap. Consume only one of them.
    by_model = _obj(data.get("modelMetrics"))
    pairs = by_model.items()
    if not by_model and isinstance(data.get("providerModelMetrics"), list):
        pairs = (
            (row.get("modelId"), row.get("metrics"))
            for row in data["providerModelMetrics"]
            if isinstance(row, dict)
        )
    totals = Counter()
    for model, entry in pairs:
        n = _total(_obj(entry).get("usage"))
        if n is not None:
            totals[_str(model)] += n
    return totals


def _day(stamp, sink):
    try:
        if type(stamp) in (int, float):
            dt = datetime.fromtimestamp(stamp / 1000, timezone.utc)
        else:
            dt = datetime.fromisoformat(_str(stamp).replace("Z", "+00:00"))
        return dt.astimezone(getattr(sink, "tz", None)).date()
    except (ValueError, OverflowError, OSError):
        return None


def _cli(path, sink, session_ids):
    session = path.parent.name if path.name == "events.jsonl" else path.stem
    sums, seen = Counter(), set()
    last_time, summarized, measured, child = None, False, False, False
    days = set()
    for row in _rows(path, sink):
        event, data = row.get("type"), _obj(row.get("data"))
        stamp = row.get("occurredAt") or row.get("timestamp")
        if event == "session.start":
            session = _str(data.get("sessionId")) or session
            child = bool(data.get("detachedFromSpawningParentSessionId"))
            days.add(_day(stamp, sink))
            continue
        if session in session_ids:
            return
        if not stamp:
            continue
        if event in ("user.message", "assistant.message", "assistant.usage"):
            days.add(_day(stamp, sink))
        if event in ("user.message", "assistant.message"):
            last_time = stamp
            model = _str(data.get("model")) if event == "assistant.message" else ""
            sink.emit(session, stamp, model=model or None, child=child)
        elif event == "assistant.usage":
            count = _total(data)
            key = (
                _str(_obj(data.get("accounting")).get("usageId"))
                or _str(data.get("apiCallId"))
                or _str(row.get("id"))
            )
            if count is None or (key and key in seen):
                continue
            seen.add(key)
            model = _str(data.get("model"))
            last_time = stamp
            sums[model] += count
            # Only CLI assistant.usage represents one call. The SDK folds both
            # prompt-cache buckets into inputTokens and reasoning into outputTokens.
            split = None
            if data.get("cacheDetailsReported", True) is True:
                split = request_split(
                    count,
                    data["inputTokens"],
                    data.get("cacheReadTokens"),
                    data["outputTokens"],
                    data.get("cacheWriteTokens", 0),
                    inclusive=True,
                )
            sink.emit(session, stamp, count, model or None, child=child, split=split)
            measured = True
        elif event in ("session.shutdown", "session.usage_checkpoint"):
            # A shutdown can be followed by resumes and more cumulative snapshots.
            snapshot = _metrics(data)
            if data.get("sessionStartTime"):
                days.add(_day(data["sessionStartTime"], sink))
            days.add(_day(stamp, sink))
            if not snapshot or snapshot.total() <= sums.total():
                continue
            if len(days) > 1 or None in days:
                sink.note("Copilot CLI 跨日或日期不明的累计差额无法分摊，未计入。")
                continue
            delta = snapshot - sums
            if delta.total() != snapshot.total() - sums.total():
                delta = {"": snapshot.total() - sums.total()}
            for model, amount in delta.items():
                sink.emit(
                    session, last_time or stamp, amount, model or None, child=child, active=False
                )
            sums = snapshot
            summarized = measured = True
    if last_time or measured:
        session_ids.add(session)
    if summarized:
        sink.note("Copilot CLI 当日累计快照仅补计超出逐次用量的差额。")
    if last_time and not measured:
        sink.note("部分 Copilot CLI 会话仅有消息记录，缺少完整的输入和输出计数。")


def _vscode(path, sink):
    """Project the VS Code patch log onto request metadata; ignore message edits."""
    if path.suffix == ".json":
        return _obj(json.loads(path.read_bytes()))
    state = {}
    for row in _rows(path, sink):
        kind, value, keys = row.get("kind"), row.get("v"), row.get("k")
        if kind == 0:
            state = _obj(value)
        elif isinstance(keys, list) and keys and keys[0] == "requests":
            if len(keys) == 1:
                if kind == 1:
                    state["requests"] = value
                elif kind == 2:
                    reqs = state.setdefault("requests", [])
                    index = row.get("i", len(reqs))
                    if type(index) is int and 0 <= index <= len(reqs):
                        reqs[index:] = value if isinstance(value, list) else []
            elif kind == 1 and len(keys) <= 3:
                reqs, i = state.get("requests", []), keys[1]
                if type(i) is int and 0 <= i < len(reqs):
                    if len(keys) == 2:
                        reqs[i] = value
                    elif isinstance(keys[2], str):
                        _obj(reqs[i])[keys[2]] = value
    return state


def _chat(state, fallback, sink, session_ids, seen):
    session = _str(state.get("sessionId")) or fallback
    if session in session_ids or not isinstance(state.get("requests"), list):
        return
    for i, req in enumerate(state["requests"]):
        if not isinstance(req, dict):
            continue
        agent = _obj(req.get("agent"))
        extension = agent.get("extensionId")
        provider = (
            _str(_obj(extension).get("value"))
            or _str(extension)
            or _str(agent.get("id"))
            or _str(state.get("responderUsername"))
        )
        selected = _str(req.get("modelId"))
        if not (
            provider.lower().startswith(("github.copilot", "github copilot", "copilot"))
            or selected.lower().startswith("copilot/")
        ):
            continue
        stamp = req.get("responseTimestamp") or req.get("timestamp")
        if type(stamp) in (float, int):
            stamp = stamp / 1000  # VS Code stores epoch milliseconds.
        if not stamp:
            continue
        key = (session, _str(req.get("requestId")) or i)
        if key in seen:
            continue
        if not seen:
            sink.found()
        seen.add(key)
        # VS Code reports multi-call modelTotals or a last call without cache reads.
        # Keep their token counts, but neither supports a per-call price calculation.
        counts = Counter()
        if isinstance(req.get("modelTotals"), list):
            for item in req["modelTotals"]:
                n = _total(item)
                if n is not None:
                    counts[_str(item.get("model"))] += n
        if counts:
            for model, n in counts.items():
                sink.emit(session, stamp, n, model or None)
        else:
            # The last call's prompt and the whole turn's output are not a pair.
            n = _total(
                {
                    "inputTokens": req.get("promptTokens"),
                    "outputTokens": req.get("lastCallCompletionTokens"),
                }
            )
            sink.emit(session, stamp, n, selected.removeprefix("copilot/") or None)
            sink.note("部分 VS Code Copilot 请求缺少整轮计数，仅纳入完整的末次调用计数。")


def scan(home: Path, sink: EventSink) -> None:
    cli = home / ".copilot" / "session-state"
    sessions, seen = set(), set()
    if cli.is_dir():
        sink.found()
        for pattern in ("*/events.jsonl", "*.jsonl"):
            for path in cli.glob(pattern):
                try:
                    _cli(path, sink, sessions)
                except OSError:
                    sink.skip("无法读取 Copilot CLI 文件")
    for base in (home / "Library/Application Support", home / ".config", home / "AppData/Roaming"):
        for code in ("Code", "Code - Insiders"):
            user = base / code / "User"
            if not user.is_dir():
                continue
            if (user / "globalStorage/github.copilot-chat").is_dir():
                sink.found()
            for folder in (
                "workspaceStorage/*/chatSessions",
                "globalStorage/emptyWindowChatSessions",
            ):
                for ext in ("jsonl", "json"):
                    for path in user.glob(f"{folder}/*.{ext}"):
                        try:
                            _chat(_vscode(path, sink), path.stem, sink, sessions, seen)
                        except (OSError, ValueError, TypeError, KeyError, RecursionError):
                            sink.skip("无法读取 VS Code 聊天记录")
