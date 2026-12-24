"""Synthetic Cursor billing items only. All account and network access is mocked."""

import json
from base64 import b64encode
from datetime import UTC, datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from token_rewind.accounts import AccountError

from . import account

KEY, MEMBER = "test-key", "user_demo"
NOW = datetime(2026, 7, 23, 1, tzinfo=UTC)


def row(n=1, **changes):
    return {
        "billingItemId": str(UUID(int=n)),
        "eventTime": "2026-07-20T16:00:00.001Z",
        "product": "cursor",
        "chargeCategory": "usage",
        "principal": {"type": "user", "id": MEMBER},
        "usage": {
            "prompt-text-tokens": "50",
            "cached-prompt-text-tokens": "40",
            "cache-write-text-tokens": "8",
            "completion-text-tokens": "6",
            "requests": "9",
        },
        "displayExtras": {"userEmail": "private@example.org"},
        **changes,
    }


def page(*rows, cursor=None):
    paging = {"hasMore": cursor is not None}
    if cursor is not None:
        paging["nextCursor"] = cursor
    body = json.dumps({"data": rows, "pagination": paging}).encode()
    return Mock(status=200, read=Mock(return_value=body))


class CursorAccountTests(TestCase):
    def setUp(self):
        self.env = {"TOKEN_REWIND_CURSOR_KEY": KEY, "TOKEN_REWIND_CURSOR_USER_ID": MEMBER}
        self.enterContext(patch.object(account.os, "getenv", side_effect=self.env.get))
        self.https = self.enterContext(patch.object(account, "HTTPSConnection"))
        self.conn = self.https.return_value
        self.sleep = self.enterContext(patch.object(account, "sleep"))

    def test_scoped_pagination_local_boundaries_and_conservative_tokens(self):
        cursor = "opaque&principalId=user_other"
        self.conn.getresponse.side_effect = [
            page(row(), row(2, usage={"requests": "10"}), cursor=cursor),
            page(
                row(3, eventTime="2026-07-19T16:00:00Z", usage={"cached-prompt-text-tokens": "90"})
            ),
        ]
        self.assertEqual(
            account.fetch(2026, NOW, timezone(timedelta(hours=8))),
            {"2026-07-20": 90, "2026-07-21": 56},
        )
        self.https.assert_called_with("api.cursor.com", timeout=15)
        self.assertEqual(self.conn.request.call_count, 2)
        for i, call in enumerate(self.conn.request.call_args_list):
            method, path = call.args
            self.assertEqual((method, urlsplit(path).path), ("GET", "/v2/teams/billing-items"))
            self.assertNotIn(KEY, path)
            self.assertEqual(
                call.kwargs["headers"]["Authorization"],
                "Basic " + b64encode((KEY + ":").encode()).decode(),
            )
            query = parse_qs(urlsplit(path).query)
            self.assertEqual(query.pop("cursor", None), [cursor] if i else None)
            self.assertEqual(
                query,
                dict(
                    startTime=["2026-07-19T16:00:00Z"],
                    endTime=["2026-07-22T16:00:00Z"],
                    principalType=["user"],
                    principalId=[MEMBER],
                    product=["cursor"],
                    chargeCategory=["usage"],
                    pageSize=["500"],
                ),
            )

    def test_adjacent_windows_cover_exact_local_year(self):
        self.conn.getresponse.return_value = page()
        tz = timezone(timedelta(hours=-8))
        self.assertEqual(account.fetch(2027, NOW.replace(year=2028), tz), {})
        start = datetime(2027, 1, 1, 8, tzinfo=UTC)
        for call in self.conn.request.call_args_list:
            query = parse_qs(urlsplit(call.args[1]).query)
            self.assertEqual(datetime.fromisoformat(query["startTime"][0]), start)
            end = datetime.fromisoformat(query["endTime"][0])
            self.assertLessEqual(end - start, timedelta(days=31))
            start = end
        self.assertEqual(start, datetime(2028, 1, 1, 8, tzinfo=UTC))

    def test_no_unscoped_or_ambiguous_queries(self):
        for year, now in [(2025, NOW), (2027, NOW), (2026, NOW.replace(day=19))]:
            with self.assertRaisesRegex(AccountError, "^unsupported$"):
                account.fetch(year, now, UTC)
        for key, user in [("", MEMBER), ("secret:", MEMBER), (KEY, ""), (KEY, "user_a,user_b")]:
            self.env.update(TOKEN_REWIND_CURSOR_KEY=key, TOKEN_REWIND_CURSOR_USER_ID=user)
            with self.assertRaisesRegex(AccountError, "^auth$"):
                account.fetch(2026, NOW, UTC)
        self.https.assert_not_called()

    def test_reject_entire_result_on_conflicting_or_malformed_rows(self):
        for bad in (
            row(),
            row(2, billingItemId="wrong"),
            row(2, principal={"type": "user", "id": "user_x"}),
            row(2, product="grok-bot"),
            row(2, chargeCategory="credit"),
            row(2, eventTime="2026-07-23T00:00:00Z"),
            row(2, eventTime="2026-07-20T00:00:00"),
            row(2, eventTime="2026-07-20T01:00:00+01:00"),
            row(2, usage={"prompt-text-tokens": -1}),
            row(2, usage={"cache-write-text-tokens": "1.2"}),
        ):
            self.conn.getresponse.side_effect = [page(row(), cursor="next"), page(bad)]
            with self.assertRaisesRegex(AccountError, "^invalid$"):
                account.fetch(2026, NOW, UTC)

    def test_page_limit_throttle_and_repeated_cursor(self):
        self.conn.getresponse.side_effect = [page(cursor=str(i)) for i in range(60)] + [page()]
        with patch.object(account, "monotonic", return_value=100):
            self.assertEqual(account.fetch(2026, NOW, UTC), {})
        self.sleep.assert_called_once_with(60)
        self.conn.getresponse.side_effect = [page(cursor="a"), page(cursor="a")]
        with self.assertRaisesRegex(AccountError, "^invalid$"):
            account.fetch(2026, NOW, UTC)
        self.conn.getresponse.side_effect = [page(cursor="next")]
        with (
            patch.object(account, "_MAX_PAGES", 1),
            self.assertRaisesRegex(AccountError, "^unavailable$"),
        ):
            account.fetch(2026, NOW, UTC)

    def test_no_redirects_retries_or_private_errors(self):
        for response, reason in [
            (Mock(status=302), "unavailable"),
            (Mock(status=401), "auth"),
            (Mock(status=429), "unavailable"),
            (TimeoutError(KEY), "unavailable"),
            (Mock(status=200, read=Mock(return_value=MEMBER.encode())), "invalid"),
            (
                Mock(status=200, read=Mock(return_value=b" " * account._MAX_BYTES + b"{}")),
                "invalid",
            ),
        ]:
            self.conn.reset_mock()
            self.conn.getresponse.side_effect = [response]
            with self.assertRaisesRegex(AccountError, f"^{reason}$"):
                account.fetch(2026, NOW, UTC)
            self.conn.request.assert_called_once()
            self.conn.close.assert_called_once()
