"""OpenCode SQLite. See anomalyco/opencode's v1.3.0 session/index.ts and V2 schema/token-usage.ts."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from harnesses._shared.usage import request_split
from token_rewind.contracts import EventSink

ID = "opencode"
COMMANDS = ("opencode",)
MARKERS = ("Applications/OpenCode.app",)
NAME = "OpenCode"


def _total(tokens, v2):
    if not isinstance(tokens, dict):
        return None
    total = tokens.get("total")
    if type(total) is int and total > 0:
        return total
    cache = tokens.get("cache", {})
    if not isinstance(cache, dict):
        return None
    parts = [tokens.get("input"), tokens.get("output"), cache.get("read", 0), cache.get("write", 0)]
    if v2:
        parts.append(tokens.get("reasoning", 0))
    elif tokens.get("reasoning"):
        # V1 providers disagree on whether reasoning is included in output.
        return None
    if all(type(x) is int and x >= 0 for x in parts):
        return sum(parts) or None


def _split(tokens, total, v2):
    if total is None:
        return None
    cache = tokens.get("cache", {})
    reasoning = tokens.get("reasoning", 0)
    output = tokens.get("output")
    if not isinstance(cache, dict) or not all(
        type(n) is int and n >= 0 for n in (output, reasoning)
    ):
        return None
    prompt = tokens.get("input")
    read, write = cache.get("read", 0), cache.get("write", 0)
    # V1 may include reasoning in output. Only use the interpretation that
    # reconciles with the recorded total. V2 counts reasoning separately.
    if not v2 and reasoning and reasoning <= output:
        included = request_split(total, prompt, read, output, write)
        if included:
            return included
    return request_split(total, prompt, read, output + reasoning, write)


def _messages(db, v2):
    # All SQL identifiers and expressions below are constants. Never select text, parts or credentials.
    if v2:
        message, session, role, model = "session_message", "session_v2", "m.type", "$.model.id"
    else:
        message, session, role, model = (
            "message",
            "session",
            "json_extract(m.data,'$.role')",
            "$.modelID",
        )
    return db.execute(f"""
        SELECT m.id, m.session_id, s.parent_id, s.time_created, m.time_created,
               json_extract(m.data, '$.time.created'), json_extract(m.data, '$.time.completed'),
               json_extract(m.data, '{model}'), json_extract(m.data, '$.tokens'), {role}
        FROM {message} m JOIN {session} s ON s.id=m.session_id
        WHERE CASE WHEN json_valid(m.data) THEN
              {role} IN ('assistant','user') OR ({role}='compaction' AND json_type(m.data,'$.tokens')='object')
              ELSE 0 END
        ORDER BY s.time_created
    """)


def scan(home: Path, sink: EventSink) -> None:
    env = os.environ if home == Path.home() else {}
    root = Path(env.get("XDG_DATA_HOME") or home / ".local/share") / "opencode"
    path = Path(env.get("OPENCODE_DB") or root / "opencode.db").expanduser()
    if not path.is_file():
        if (root / "storage/message").is_dir():
            sink.found()
            sink.note("检测到旧版 JSON 存储，当前适配器仅支持 SQLite。")
        return
    sink.found()
    sink.note("优先使用消息总量。旧版缺少总量且推理用量非零时，不推算该条。")
    seen, originals = set(), set()
    try:
        uri = path.absolute().as_uri() + "?mode=ro"
        # SQLite can create sidecars even in read-only mode if WAL/SHM are absent.
        wal, shm = Path(str(path) + "-wal"), Path(str(path) + "-shm")
        if not (wal.is_file() and shm.is_file()):
            uri += "&immutable=1"
            if wal.is_file():
                sink.note("缺少共享内存文件，未计入尚未合并的 WAL 数据。")
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables.intersection(("message", "session_message")):
                sink.skip("无法识别的 SQLite 表结构")
            for v2, table in ((True, "session_message"), (False, "message")):
                if table not in tables:
                    continue
                try:
                    for mid, sid, parent, start, created, sent, done, model, raw, role in _messages(
                        db, v2
                    ):
                        if mid in seen:
                            continue
                        seen.add(mid)
                        stamp = done or sent or created
                        if type(stamp) not in (int, float) or not isinstance(sid, str):
                            sink.skip("缺少消息时间或会话 ID")
                            continue
                        usage = (
                            json.loads(raw)
                            if isinstance(raw, str) and raw.startswith("{")
                            else None
                        )
                        total = _total(usage, v2)
                        cache = usage.get("cache") if total is not None else None
                        cached = cache.get("read") if isinstance(cache, dict) else None
                        if type(cached) is not int or not 0 <= cached <= total:
                            cached = None
                        # OpenCode can duplicate pre-fork messages with new IDs but original timestamps.
                        signature = (sent, done, model, total)
                        if (
                            type(sent) is int
                            and type(start) is int
                            and sent < start
                            and signature in originals
                        ):
                            continue
                        originals.add(signature)
                        sink.emit(
                            sid,
                            stamp / 1000,
                            total,
                            model if isinstance(model, str) else None,
                            child=bool(parent),
                            cached=cached,
                            split=_split(usage, total, v2) if role == "assistant" else None,
                        )
                except (sqlite3.Error, ValueError, RecursionError):
                    sink.skip("消息表格式不兼容或读取中断")
    except (sqlite3.Error, OSError):
        sink.skip("无法只读打开数据库或查询表结构")
