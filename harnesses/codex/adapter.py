"""Codex rollouts. New per-response records supersede legacy token_count snapshots."""

import json
import os
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path

from token_rewind.contracts import EventSink, TokenSplit

ID = "codex"
COMMANDS = ("codex",)
MARKERS = ("Applications/Codex.app",)
NAME = "Codex"
_EVENTS = (
    b'"session_meta"',
    b'"turn_context"',
    b'"token_usage_record"',
    b'"token_count"',
    b'"task_started"',
    b'"task_complete"',
    b'"user_message"',
)


@contextmanager
def _stream(path):
    if path.suffix != ".zst":
        with path.open("rb") as f:
            yield f
        return
    try:
        from compression import zstd  # Python >= 3.14
    except ImportError:
        try:
            import zstandard as zstd
        except ImportError:
            zstd = None
    if zstd:
        with zstd.open(path, "rb") as f:
            yield f
    else:
        binary = shutil.which("zstd")
        if not binary:
            raise ImportError
        with subprocess.Popen(
            [binary, "-dcq", "--", str(path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        ) as proc:
            try:
                yield proc.stdout
                if proc.wait():
                    raise OSError
            finally:
                proc.stdout.close()


def _usage(obj):
    if not isinstance(obj, dict):
        return None, None
    total = obj.get("total_tokens")
    if total is None:
        a, b = obj.get("input_tokens"), obj.get("output_tokens")
        if all(type(x) is int and x >= 0 for x in (a, b)):
            total = a + b
    if type(total) is not int or total < 0:
        return None, None
    cache = obj.get("cached_input_tokens")
    return total, cache if type(cache) is int and 0 <= cache <= total else None


def _split(obj, total, cache):
    """Cached input and reasoning are subsets of input and output respectively."""
    if total is None or cache is None:
        return None
    prompt, output = obj.get("input_tokens"), obj.get("output_tokens")
    writes = obj.get("cache_write_input_tokens", 0)
    if not all(type(n) is int and n >= 0 for n in (prompt, output, writes)):
        return None
    # Use an explicit total to tell whether prompt includes any cache writes.
    if writes and obj.get("total_tokens") is None:
        return None
    if total == prompt + output:
        prompt -= writes
    elif total != prompt + output + writes:
        return None
    if cache > prompt:
        return None
    return TokenSplit(prompt - cache, cache, output, writes)


def _file(path, sink, seen, legacy_seen):
    # One file can contain *another* session_meta from a parent's history.
    sid, start, child, model = None, "", False, None
    saw_usage = False
    previous, previous_cache = 0, 0
    legacy = []
    with _stream(path) as src:
        for raw in src:
            # Skip large tool results and message bodies without parsing them.
            if not raw[:256].strip() or not any(k in raw[:256] for k in _EVENTS):
                continue
            try:
                item = json.loads(raw)
            except (ValueError, RecursionError):
                sink.skip("未完成或损坏的 Codex 行")
                continue
            if not isinstance(item, dict) or not isinstance(item.get("payload"), dict):
                continue
            kind, data, when = item.get("type"), item["payload"], item.get("timestamp")
            if kind == "session_meta":
                if sid is not None:
                    continue
                sid = data.get("id") or data.get("session_id") or path.stem
                source = data.get("source")
                sub = source.get("subagent") if isinstance(source, dict) else None
                category = data.get("thread_source")
                if category == "guardian_review" or (
                    isinstance(sub, dict) and sub.get("other") == "guardian"
                ):
                    return
                child = bool(
                    sub
                    or data.get("agent_path")
                    or category in ("subagent", "agent_created_thread")
                )
                start = when if isinstance(when, str) else ""
                continue
            if kind == "turn_context":
                model = data.get("model")
                continue
            if not isinstance(when, str):
                continue
            session = sid or path.stem.removesuffix(".jsonl")
            if not isinstance(session, str) or (sid and data.get("thread_id") not in (None, sid)):
                continue
            if kind == "token_usage_record":
                usage = data.get("usage")
                total, cache = _usage(usage)
                if total is None:
                    sink.skip("无法识别的 Codex 用量")
                    continue
                saw_usage = True
                key = data.get("response_id")
                if not isinstance(key, str) or not key:
                    key = (session, when, data.get("turn_id"), total)
                if key in seen:
                    continue
                seen.add(key)
                m = data.get("model") or model
                if m != "codex-auto-review":
                    sink.emit(
                        session,
                        when,
                        total,
                        m,
                        child=child,
                        cached=cache,
                        split=_split(usage, total, cache),
                    )
            elif kind == "event_msg" and when >= start:
                if data.get("type") in ("task_started", "task_complete", "user_message"):
                    sink.emit(session, when, child=child)
                if (
                    saw_usage
                    or data.get("type") != "token_count"
                    or not isinstance(data.get("info"), dict)
                ):
                    continue
                info = data["info"]
                total, cache = _usage(info.get("total_token_usage"))
                response = info.get("last_token_usage")
                last, hit = _usage(response)
                split = _split(response, last, hit)
                if total is None:
                    delta = last
                elif total == previous:
                    continue  # Repeated status/rate-limit snapshot.
                elif not previous or total < previous:
                    # An inherited baseline can be much larger than this response.
                    delta = last if last is not None else total
                    if last is None:
                        hit = cache
                else:
                    delta = total - previous
                    hit = (
                        cache - previous_cache
                        if cache is not None and previous_cache is not None
                        else None
                    )
                if total is not None:
                    previous, previous_cache = total, cache
                if delta is not None and delta > 0:
                    # A cumulative delta can span several calls with different price tiers.
                    if last != delta or (split and hit is not None and split.cached != hit):
                        split = None
                    legacy.append((session, when, delta, model, child, hit, total, split))
    if not saw_usage:
        for session, when, delta, model, child, hit, total, split in legacy:
            key = session, when, total, delta
            if key not in legacy_seen and model != "codex-auto-review":
                legacy_seen.add(key)
                sink.emit(session, when, delta, model, child=child, cached=hit, split=split)


def scan(home: Path, sink: EventSink) -> None:
    env = os.environ.get("CODEX_HOME") if home == Path.home() else None
    root = Path(env).expanduser() if env else home / ".codex"
    dirs = [root / "sessions", root / "archived_sessions"]
    if not any(d.is_dir() for d in dirs):
        return
    sink.found()
    sink.note(
        "含归档、子代理和代理创建的线程，排除自动审批。逐响应去重，旧版日志用累计差额，缓存和推理不重复加。"
    )
    seen, legacy_seen = set(), set()
    for folder in dirs:
        for path in sorted(folder.rglob("*.jsonl*")):
            if (
                not path.name.endswith((".jsonl", ".jsonl.zst"))
                or path.is_symlink()
                or not path.is_file()
            ):
                continue
            try:
                _file(path, sink, seen, legacy_seen)
            except ImportError:
                sink.skip("缺少 zstd 解压支持，请使用 Python 3.14+、zstandard 或 zstd 命令")
            except (OSError, EOFError, TypeError, ValueError):
                sink.skip("无法完整读取的 Codex 日志")
            except Exception as exc:
                if type(exc).__name__ != "ZstdError":
                    raise
                sink.skip("损坏的压缩日志")
