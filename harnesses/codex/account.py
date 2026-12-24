"""Read Codex's signed-in account via the public app-server stdio protocol."""

import json
import shutil
from subprocess import DEVNULL, PIPE, Popen, TimeoutExpired
from threading import Timer

from token_rewind.accounts import AccountError

DAY_BASIS = "service"


def auto_available(*, detected: bool) -> bool:
    return shutil.which("codex") is not None


def _send(server, request):
    server.stdin.write(json.dumps(request).encode() + b"\n")
    server.stdin.flush()
    if "id" not in request:
        return
    while True:
        line = server.stdout.readline(2**20)
        if not line or len(line) >= 2**20:
            raise AccountError("unavailable")
        message = json.loads(line)
        if "method" in message or message.get("id") != request["id"]:
            continue
        if "error" in message:
            error = message["error"]
            if error.get("code") == -32601:
                raise AccountError("unsupported")
            if any(
                k in str(error).lower()
                for k in ("login", "sign in", "authenticate", "401", "403", "chatgpt auth")
            ):
                raise AccountError("auth")
            raise AccountError("unavailable")
        return message["result"]


def _daily(reply):
    # Lifetime totals may include prior years. Never count them as a year's usage.
    rows = reply.get("dailyUsageBuckets")
    if rows is None:
        raise AccountError("empty")
    if not isinstance(rows, list):
        raise AccountError("invalid")
    days = {}
    for row in rows:
        day = row["startDate"]
        count = row["tokens"]
        if type(count) is not int or count < 0 or (day in days and days[day] != count):
            raise AccountError("invalid")
        days[day] = count
    return days


def fetch(year, now, tz):
    binary = shutil.which("codex")
    if not binary:
        raise AccountError("unavailable")
    # Codex owns login and transport. Do not read its auth files or start a conversation.
    with Popen(
        [binary, "app-server", "--stdio"], stdin=PIPE, stdout=PIPE, stderr=DEVNULL
    ) as server:
        deadline = Timer(25, server.kill)
        deadline.start()
        try:
            client = {"name": "token_rewind", "title": "Token Rewind", "version": "1.0.0"}
            _send(server, {"id": 1, "method": "initialize", "params": {"clientInfo": client}})
            _send(server, {"method": "initialized", "params": {}})
            return _daily(_send(server, {"id": 2, "method": "account/usage/read"}))
        finally:
            deadline.cancel()
            server.stdin.close()
            try:
                server.wait(timeout=1)
            except TimeoutExpired:
                server.kill()
                server.wait()
