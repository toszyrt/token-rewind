"""Docker Agent. See docker/docker-agent pkg/session/{store,migrations}.go and pkg/chat/chat.go."""

import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from token_rewind.contracts import EventSink, TokenSplit

ID = "docker_agent"
COMMANDS = ("docker-agent", "cagent")
NAME = "Docker Agent"


def _usage(raw):
    # chat.Usage.PromptTokens() adds three disjoint buckets. Reasoning is a breakdown.
    if not isinstance(raw, str) or not raw.startswith("{"):
        return None, None, None
    u = json.loads(raw)
    if u.get("input_unreported") or u.get("output_unreported"):
        return None, None, None
    parts = (
        u.get("input_tokens"),
        u.get("cached_input_tokens", 0),
        u.get("output_tokens"),
        u.get("cached_write_tokens", 0),
    )
    if not all(type(n) is int and n >= 0 for n in parts):
        return None, None, None
    return sum(parts), u.get("cached_input_tokens"), TokenSplit(*parts)


def _time(stamp):
    if isinstance(stamp, str):
        try:
            dt = datetime.fromisoformat(
                stamp.removesuffix("Z") + ("+00:00" if stamp.endswith("Z") else "")
            )
            if dt.tzinfo and dt.year > 1:
                return dt
        except ValueError:
            pass


def _read(db, sink):
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"session_items", "sessions"} <= tables:
        sink.note("未发现 Docker Agent 逐条消息表，未使用会话累计数。")
        return
    # Select only metadata from normalized message rows, never prompts or tool output.
    rows = db.execute("""
        SELECT i.session_id, s.parent_id, s.created_at, i.implicit,
               json_extract(i.message_json,'$.message_id'), json_extract(i.message_json,'$.role'),
               json_extract(i.message_json,'$.created_at'), json_extract(i.message_json,'$.model'),
               json_extract(i.message_json,'$.usage'), json_extract(i.message_json,'$.recall')
        FROM session_items i JOIN sessions s ON i.session_id=s.id
        WHERE i.item_type='message' AND json_valid(i.message_json)
        ORDER BY s.created_at, i.id
    """)
    ids, signatures = set(), set()
    for sid, parent, start, implicit, mid, role, stamp, model, raw, recall in rows:
        if role not in ("user", "assistant") or (role == "user" and (implicit or recall)):
            continue
        time = _time(stamp)
        if not time:
            sink.skip("消息缺少带时区的时间")
            continue
        model = model if role == "assistant" and isinstance(model, str) else None
        try:
            total, cached, split = _usage(raw) if role == "assistant" else (None, None, None)
        except (ValueError, RecursionError):
            total, cached, split = None, None, None
        if role == "assistant" and total is None:
            sink.note("部分助手消息缺少完整用量，仅记录活动。")
        # A branch can clone old messages with fresh database row IDs.
        if mid:
            if mid in ids:
                continue
            ids.add(mid)
        elif role == "assistant":
            signature = (time, model, total, cached)
            created = _time(start)
            if created and time < created and signature in signatures:
                continue
            signatures.add(signature)
        sink.emit(sid, time, total, model, child=bool(parent), cached=cached, split=split)


def scan(home: Path, sink: EventSink) -> None:
    custom = os.getenv("DOCKER_AGENT_DATA_DIR") if home == Path.home() else None
    data = Path(custom).expanduser() if custom else home / ".cagent"
    path = data / "session.db"
    if not path.is_file():
        if (
            data.is_dir()
            or (home / ".config/cagent").is_dir()
            or (home / ".docker/cli-plugins/docker-agent").is_file()
        ):
            sink.found()
            sink.note("发现 Docker Agent 插件或目录，未发现会话数据库。")
        return
    sink.found()
    sink.note("只计带日期的消息，含分列的缓存读写，未计会话累计量及辅助操作。")
    try:
        uri = path.absolute().as_uri() + "?mode=ro"
        wal, shm = Path(str(path) + "-wal"), Path(str(path) + "-shm")
        if not (wal.is_file() and shm.is_file()):
            uri += "&immutable=1"
            if wal.is_file():
                sink.note("缺少共享内存文件，未计入尚未合并的 WAL 数据。")
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            _read(db, sink)
    except (sqlite3.Error, OSError):
        sink.skip("Docker Agent 数据库无法只读打开或表结构不兼容")
