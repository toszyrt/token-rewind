"""Read local Antigravity desktop and CLI transcripts without exporting their text."""

import json
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from token_rewind.contracts import EventSink, TokenSplit

ID = "antigravity"
COMMANDS = ("agy", "antigravity")
MARKERS = ("Applications/Antigravity.app",)
NAME = "Antigravity"
_COUNTERS = ("input_tokens", "cache_read_tokens", "output_tokens")
_CHILD = ("non_top_level", "parent_conversation_id", "nesting_depth", "spawner_conversation_id")


def _summaries(path, sink, children, last_input):
    """Use the mirrored summary databases only for flags and missing sessions."""
    if path.is_symlink() or not path.is_file():
        return
    try:
        # immutable keeps SQLite from creating sidecar files in the source tree.
        uri = path.absolute().as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            cols = {r[1] for r in db.execute("PRAGMA table_info(conversation_summaries)")}
            if "conversation_id" not in cols:
                return
            fields = [
                "conversation_id",
                "last_user_input_time" if "last_user_input_time" in cols else "NULL",
            ]
            fields.extend(name for name in _CHILD if name in cols)
            for sid, when, *flags in db.execute(
                "SELECT " + ",".join(fields) + " FROM conversation_summaries"
            ):
                if any(v and v != "0" for v in flags):
                    children.add(sid)
                if isinstance(when, str) and when and not when.startswith("0001-"):
                    last_input[sid] = max(last_input.get(sid, ""), when)
    except sqlite3.Error:
        sink.skip("Antigravity 摘要库不可用，继续读取活动记录")


def _files(folder):
    # A full transcript and its byte chunks are copies of the compact transcript.
    for name in ("transcript", "transcript_full"):
        path = folder / (name + ".jsonl")
        if not path.is_symlink() and path.is_file() and path.stat().st_size:
            return [path]
    for name in ("transcript", "transcript_full"):
        parts = sorted((folder / "chunks" / name).glob("*.jsonl"))
        if parts and all(not part.is_symlink() and part.is_file() for part in parts):
            return parts
    return []


def _rows(files):
    # Some chunk boundaries split JSON lines, even within a UTF-8 character.
    pending = b""
    for path in files:
        with path.open("rb") as src:
            for line in src:
                if not line.endswith(b"\n"):
                    pending += line
                    continue
                yield pending + line
                pending = b""
    if pending:
        yield pending


def _events(folder, sink):
    try:
        for line in _rows(_files(folder)):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except (ValueError, RecursionError):
                row = None
            if not isinstance(row, dict):
                sink.skip("Antigravity 记录格式错误")
                continue
            kind = row.get("type")
            has_usage = any(k in row for k in _COUNTERS)
            if not has_usage and kind not in ("USER_INPUT", "PLANNER_RESPONSE"):
                continue
            step, when = row.get("step_index"), row.get("created_at")
            if type(step) is not int or not isinstance(when, str) or not when:
                sink.skip("Antigravity 缺少步骤编号或时间")
                continue
            tokens = split = None
            if has_usage:
                counts = (
                    row.get("input_tokens"),
                    row.get("cache_read_tokens", 0),
                    row.get("output_tokens"),
                )
                if all(type(n) is int and n >= 0 for n in counts):
                    tokens = sum(counts)
                    reported = row.get("total_tokens", tokens)
                    if type(reported) is int and reported == tokens:
                        split = TokenSplit(*counts)
                else:
                    sink.skip("Antigravity 用量字段异常")
            model = row.get("model")
            yield (
                step,
                when,
                tokens,
                model if isinstance(model, str) else None,
                kind,
                row.get("cache_read_tokens"),
                split,
            )
    except OSError:
        sink.skip("Antigravity 活动记录不可读")


def scan(home: Path, sink: EventSink) -> None:
    roots = [home / ".gemini" / name for name in ("antigravity", "antigravity-cli")]
    if not any(root.is_dir() for root in roots):
        return
    sink.found()
    sink.note(
        "桌面版和 CLI 按会话与步骤去重，Token 包括输入、缓存读取和输出。有用量的 CHECKPOINT 也计入。"
    )
    folders = defaultdict(list)
    children, last_input = set(), {}
    for root in roots:
        _summaries(root / "conversation_summaries.db", sink, children, last_input)
        for folder in (root / "brain").glob("*/.system_generated/logs"):
            if not any(d.is_symlink() for d in (folder, folder.parent, folder.parents[1])):
                folders[folder.parents[1].name].append(folder)
    for sid, copies in folders.items():
        events = {}
        for folder in copies:
            for step, when, tokens, model, kind, cache, split in _events(folder, sink):
                if step not in events or (tokens or 0) > (events[step][1] or 0):
                    events[step] = (when, tokens, model, kind, cache, split)
        if events:
            last_input.pop(sid, None)
        for when, tokens, model, kind, cache, split in events.values():
            sink.emit(
                sid,
                when,
                tokens,
                model,
                child=sid in children,
                cached=cache,
                split=split,
                active=kind in ("USER_INPUT", "PLANNER_RESPONSE"),
            )
    if last_input:
        sink.note("仅有摘要的会话按最后输入时间记录，未推算用量。")
        for sid, when in last_input.items():
            sink.emit(sid, when, child=sid in children)
