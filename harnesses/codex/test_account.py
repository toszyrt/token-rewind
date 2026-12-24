"""Synthetic app-server stdio, without a Codex install or login."""

import io
import json
import unittest
from datetime import UTC, datetime
from unittest.mock import patch

from token_rewind.accounts import AccountError

from . import account

NOW = datetime(2026, 2, 1, tzinfo=UTC)
ROW = {"startDate": "2026-01-10", "tokens": 42}


class CodexAccountTests(unittest.TestCase):
    def setUp(self):
        self.which = self.enterContext(patch.object(account.shutil, "which", return_value="/codex"))
        self.process = self.enterContext(patch.object(account, "Popen"))
        self.timer = self.enterContext(patch.object(account, "Timer"))
        self.server = self.process.return_value.__enter__.return_value

    def request(self, **reply):
        messages = [
            {"id": 1, "result": {}},
            {"method": "notification", "params": {}},
            {"id": 9, "result": {}},
            {"id": 2, **reply},
        ]
        self.server.stdout = io.BytesIO(b"".join(json.dumps(m).encode() + b"\n" for m in messages))
        return account.fetch(2026, NOW, UTC)

    def test_initialize_and_read_daily_totals_only(self):
        response = {"dailyUsageBuckets": [ROW, ROW], "lifetimeTokens": 999999}
        self.assertEqual(self.request(result=response), {"2026-01-10": 42})
        self.assertEqual(self.process.call_args.args[0][:2], ["/codex", "app-server"])
        sent = [json.loads(c.args[0]) for c in self.server.stdin.write.call_args_list]
        self.assertEqual(
            [r["method"] for r in sent], ["initialize", "initialized", "account/usage/read"]
        )
        self.assertIn("clientInfo", sent[0]["params"])
        self.assertNotIn("id", sent[1])
        self.assertFalse(sent[2].get("params"))
        self.timer.return_value.cancel.assert_called_once()
        self.server.stdin.close.assert_called_once()

    def test_missing_buckets_never_use_lifetime_and_conflicts_reject_the_response(self):
        with self.assertRaisesRegex(AccountError, "^empty$"):
            self.request(result={"lifetimeTokens": 999999})
        for rows in ([ROW, dict(ROW, tokens=43)], [dict(ROW, tokens=-1)], [dict(ROW, tokens=True)]):
            with self.subTest(rows=rows), self.assertRaisesRegex(AccountError, "^invalid$"):
                self.request(result={"dailyUsageBuckets": rows})

    def test_rpc_errors_return_only_public_codes(self):
        for code, reason in ((-32601, "unsupported"), (401, "auth"), (500, "unavailable")):
            with self.subTest(code=code), self.assertRaisesRegex(AccountError, f"^{reason}$"):
                self.request(error={"code": code, "message": "private-sample"})

    def test_no_binary_does_not_start_a_process(self):
        self.which.return_value = None
        with self.assertRaisesRegex(AccountError, "^unavailable$"):
            account.fetch(2026, NOW, UTC)
        self.process.assert_not_called()
