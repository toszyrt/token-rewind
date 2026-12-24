import json
import os
import unittest
from datetime import UTC, datetime, timedelta, timezone
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from harnesses.claude_code import account
from token_rewind.accounts import AccountError

KEY = "dummy-key"
ACTOR = "user_abc"
NOW = datetime(2026, 1, 5, 18, tzinfo=UTC)


def row(day=2, hour=15, tokens=7, *, actor=ACTOR, product="claude_code"):
    start = datetime(2026, 1, day, hour, tzinfo=UTC)
    return {
        "starting_at": start.isoformat(),
        "ending_at": (start + timedelta(hours=1)).isoformat(),
        "group": {"actor": {"type": "user_actor", "user_id": actor}, "product": product},
        "usage": {"total_tokens": tokens, "cache_read_input_tokens": 3},
    }


def page(*rows, cursor=None, refreshed="2026-01-05T14:00:00Z"):
    payload = dict(
        data=rows, has_more=cursor is not None, next_page=cursor, data_refreshed_at=refreshed
    )
    return Mock(status=200, read=Mock(return_value=json.dumps(payload).encode()))


class ClaudeAccountTests(unittest.TestCase):
    def setUp(self):
        env = {"ANTHROPIC_ADMIN_KEY": KEY, "TOKEN_REWIND_CLAUDE_ACTOR_ID": ACTOR}
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.https = self.enterContext(patch.object(account, "HTTPSConnection"))
        self.conn = self.https.return_value

    def test_hourly_totals_scoped_on_every_page_and_only_complete_local_days(self):
        cursor = "opaque&products[]=chat"
        self.conn.getresponse.side_effect = [
            page(row(), row(2, 16), cursor=cursor),
            page(row(3, 2, 11), row(5, 12, 500)),
        ]
        totals = account.fetch(2026, NOW, timezone(timedelta(hours=8)))
        self.assertEqual(account.DAY_BASIS, "local")
        self.assertEqual(totals, {"2026-01-02": 7, "2026-01-03": 18})
        self.assertEqual(self.conn.request.call_count, 2)
        self.https.assert_called_with("api.anthropic.com", timeout=10)
        for i, call in enumerate(self.conn.request.call_args_list):
            method, path = call.args
            self.assertEqual(method, "GET")
            self.assertNotIn(KEY, path)
            self.assertEqual(call.kwargs["headers"]["x-api-key"], KEY)
            self.assertEqual(urlsplit(path).path, "/v1/organizations/analytics/usage")
            query = parse_qs(urlsplit(path).query)
            self.assertEqual(query["actor_ids[]"], [ACTOR])
            self.assertEqual(query["products[]"], ["claude_code"])
            self.assertEqual(query["group_by[]"], ["actor", "product"])
            self.assertEqual(query["time_bucket_width"], ["1h"])
            self.assertEqual(query["starting_at"], ["2026-01-01T16:00:00Z"])
            self.assertEqual(query["ending_at"], ["2026-01-05T16:00:00Z"])
            self.assertEqual(query.get("page"), [cursor] if i else None)

    def test_bounded_adjacent_windows(self):
        self.conn.getresponse.return_value = page(refreshed=None)
        now = datetime(2027, 1, 7, 5, tzinfo=UTC)
        self.assertEqual(account.fetch(2026, now, UTC), {})
        start = datetime(2026, 1, 8, tzinfo=UTC)
        for call in self.conn.request.call_args_list:
            params = parse_qs(urlsplit(call.args[1]).query)
            self.assertEqual(datetime.fromisoformat(params["starting_at"][0]), start)
            end = datetime.fromisoformat(params["ending_at"][0])
            self.assertLessEqual(end - start, timedelta(days=31))
            start = end
        self.assertEqual(start, datetime(2027, 1, 1, tzinfo=UTC))

    def test_missing_or_ambiguous_credentials_never_connect(self):
        for key, actor in [(KEY, ""), ("", ACTOR), (KEY, "apikey_X"), (KEY, "user_A,user_B")]:
            with patch.dict(
                os.environ, ANTHROPIC_ADMIN_KEY=key, TOKEN_REWIND_CLAUDE_ACTOR_ID=actor
            ):
                with self.assertRaisesRegex(AccountError, "^auth$"):
                    account.fetch(2026, NOW, UTC)
        self.https.assert_not_called()

    def test_partial_hour_zone_and_out_of_range_year_never_connect(self):
        for year, tz in [
            (2025, UTC),
            (2027, UTC),
            (2026, timezone(timedelta(hours=5, minutes=30))),
        ]:
            with self.assertRaisesRegex(AccountError, "^unsupported$"):
                account.fetch(year, NOW, tz)
        self.https.assert_not_called()

    def test_reject_entire_result_on_conflicts_or_invalid_data(self):
        for bad in [
            row(actor="user_other"),
            row(product="chat"),
            row(tokens=True),
            row(tokens=-1),
            row(6),
            row(1),
        ]:
            self.conn.getresponse.side_effect = [page(row(1), cursor="more"), page(bad)]
            with self.assertRaisesRegex(AccountError, "^invalid$"):
                account.fetch(2026, NOW, UTC)

    def test_limits_and_errors_do_not_leak_or_follow_redirects(self):
        for response, code in [
            (Mock(status=302), "unavailable"),
            (Mock(status=403), "auth"),
            (TimeoutError(KEY), "unavailable"),
            (Mock(status=200, read=Mock(return_value=KEY.encode())), "invalid"),
            (
                Mock(status=200, read=Mock(return_value=b" " * account._MAX_BYTES + b"{}")),
                "invalid",
            ),
            (page(cursor=""), "invalid"),
        ]:
            self.conn.reset_mock()
            self.conn.getresponse.side_effect = [response]
            with self.assertRaisesRegex(AccountError, f"^{code}$"):
                account.fetch(2026, NOW, UTC)
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()
