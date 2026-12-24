"""Synthetic exports and a mocked HTTPS transport only."""

import os
import unittest
from datetime import datetime, timedelta, timezone
from email.message import Message
from unittest.mock import patch

from token_rewind.accounts import AccountError

from . import account

UTC = timezone.utc
NOW = datetime(2026, 1, 5, 9, tzinfo=UTC)
KEY = "TOKEN_REWIND_OPENCODE_KEY"
USER = "TOKEN_REWIND_OPENCODE_USER_ID"
HEADER = (
    "day,user_type,user_id,user_name,provider,model,requests,input_tokens,output_tokens,"
    "cache_read_tokens,cache_write_5m_tokens,cache_write_1h_tokens,cost_micro_cents,cost_usd\r\n"
)
ROW = '2026-01-04,member,user_42,"Sample, Person",example,a,10,100,20,300,40,5,0,0.00\r\n'


class OpenCodeAccountTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch.dict(os.environ, {KEY: "oc_sk_example", USER: "user_42"}, clear=True)
        )
        self.connection = self.enterContext(patch.object(account, "HTTPSConnection"))
        self.client = self.connection.return_value
        self.response = self.client.getresponse.return_value.__enter__.return_value
        self.response.status = 200
        self.response.headers = Message()
        self.response.headers["Content-Type"] = "text/csv; charset=utf-8"
        self.response.length = 0

    def export(self, body, year=2026, tz=UTC):
        self.response.read.return_value = (HEADER + body).encode()
        return account.fetch(year, NOW, tz)

    def test_fixed_endpoint_member_scope_and_all_token_categories(self):
        rows = ROW + ROW.replace("example,a", "example,b") + ROW.replace("01-04", "01-05")
        self.assertEqual(self.export(rows), {"2026-01-04": 930})
        self.connection.assert_called_once_with("opencode.ai", timeout=10)
        self.client.request.assert_called_once_with(
            "GET",
            "/console/api/v2/usage/export?range=90d&user_id=user_42",
            headers={"Authorization": "Bearer oc_sk_example", "Accept": "text/csv"},
        )
        self.response.read.assert_called_once_with(account._MAX_BYTES + 1)
        self.client.close.assert_called_once()
        self.assertEqual(self.export(""), {})

    def test_service_account_and_utc_year_boundaries(self):
        os.environ[USER] = "svcacct_demo"
        row = ROW.replace("member,user_42", "service_account,svcacct_demo")
        rows = row + row.replace("2026-01-04", "2025-12-31") + row.replace("01-04", "01-01")
        self.assertEqual(self.export(rows, 2025, UTC), {"2025-12-31": 465})
        self.assertEqual(self.export(rows, 2025, timezone(timedelta(hours=8))), {})
        self.assertEqual(
            self.export(rows, 2026, timezone(timedelta(hours=-8))), {"2026-01-04": 465}
        )
        rows = row.replace("2026-01-04", "2025-10-08") + row.replace("2026-01-04", "2025-10-07")
        self.assertEqual(self.export(rows, 2025), {"2025-10-08": 465})

    def test_reject_whole_export_on_unexpected_member_duplicate_or_bad_counts(self):
        for bad in (
            ROW,
            ROW.replace("user_42", "user_other").replace("01-04", "01-05"),
            ROW.replace("member", "service_account"),
            ROW.replace("01-04", "02-30"),
            ROW.replace(",100,", ",-1,"),
            "broken\r\n",
        ):
            with self.subTest(row=bad), self.assertRaises(AccountError) as error:
                self.export(ROW + bad)
            for fragment in ("Sample", "user_", "oc_sk"):
                self.assertNotIn(fragment, str(error.exception))

    def test_no_unscoped_requests(self):
        for setting in ({KEY: ""}, {USER: ""}, {USER: "user_42&extra=1"}, {KEY: "x\r\ny"}):
            with patch.dict(os.environ, setting), self.assertRaises(AccountError):
                self.export(ROW)
        with self.assertRaises(AccountError):
            self.export(ROW, 2024)
        self.connection.assert_not_called()

    def test_fail_closed_on_errors_redirect_timeout_and_size_limit(self):
        for status in (302, 401, 403, 429, 503):
            self.response.status = status
            with self.assertRaises(AccountError):
                self.export(ROW)
        self.assertEqual(self.client.request.call_count, 5)
        self.response.read.assert_not_called()
        self.response.status = 200
        with patch.object(account, "_MAX_BYTES", 32), self.assertRaises(AccountError):
            self.export(ROW)
        self.client.request.side_effect = TimeoutError("oc_sk_example")
        with self.assertRaises(AccountError) as error:
            self.export(ROW)
        self.assertNotIn("oc_sk_example", str(error.exception))
