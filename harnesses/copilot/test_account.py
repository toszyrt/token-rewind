import json
import subprocess
from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch

from harnesses.copilot import account
from token_rewind.accounts import AccountError

NOW = datetime(2026, 12, 24, tzinfo=timezone.utc)
LOGIN = "demo-user"
ROW = {"product": "Copilot AI Credits", "unitType": "ai-credits"}


def reply(body):
    return subprocess.CompletedProcess([], 0, json.dumps(body).encode(), b"")


def report(*items, year=2026, month=12, **period):
    return reply(
        {"timePeriod": dict(year=year, month=month, **period), "user": LOGIN, "usageItems": items}
    )


class CopilotAccountTests(TestCase):
    def setUp(self):
        self.run = self.enterContext(patch.object(account.subprocess, "run"))
        self.profile = reply({"login": LOGIN})

    def test_personal_read_only_and_daily_lower_bound(self):
        self.run.side_effect = [
            self.profile,
            report(dict(ROW, tokenInput=310, tokenOutput=120)),
            report(day=1),
            report(
                dict(
                    ROW,
                    tokenInput=300,
                    tokenOutput=120,
                    tokenCacheRead=80,
                    tokenCacheWrite=20,
                    tokenImageInput=40,
                    tokenImageOutput=60,
                    grossQuantity=100,
                    netAmount=1,
                ),
                dict(ROW, product="Copilot", unitType="credits", tokenInput=10, tokenOutput=0),
                dict(ROW, product="Other", tokenInput=1000),
                dict(ROW, unitType="requests", tokenOutput=1000),
                day=2,
            ),
        ]
        self.assertEqual(account.fetch(2026, NOW.replace(day=3), None), {"2026-12-02": 430})
        prefix = f"/users/{LOGIN}/settings/billing/ai_credit/usage?year=2026&month=12"
        endpoints = []
        for call in self.run.call_args_list:
            cmd = call.args[0]
            self.assertEqual(cmd[:6], ["gh", "api", "--hostname", "github.com", "--method", "GET"])
            endpoints.extend(arg for arg in cmd if arg.startswith("/"))
            self.assertEqual(call.kwargs["stdin"], subprocess.DEVNULL)
            self.assertTrue(call.kwargs["capture_output"])
            self.assertGreater(call.kwargs["timeout"], 0)
        self.assertEqual(endpoints, ["/user", prefix, prefix + "&day=1", prefix + "&day=2"])

    def test_month_without_tokens_never_triggers_day_requests(self):
        self.run.side_effect = [
            self.profile,
            report(dict(ROW, grossQuantity=300), year=2027, month=1),
            report(year=2027, month=2),
        ]
        now = datetime(2027, 2, 24, tzinfo=timezone.utc)
        self.assertEqual(account.fetch(2027, now, None), {})
        self.assertEqual(self.run.call_count, 3)

    def test_exclude_partial_utc_day(self):
        tz = timezone(timedelta(hours=8))
        now = datetime(2026, 12, 3, 6, tzinfo=tz)
        self.run.side_effect = [self.profile, report(dict(ROW, tokenInput=20)), report(day=1)]
        self.assertEqual(account.fetch(2026, now, tz), {})
        self.assertEqual(self.run.call_count, 3)

    def test_reject_daily_excess_even_after_matching_the_month_total(self):
        for counts in [(6,), (5, 1), (3, 3)]:
            with self.subTest(counts=counts):
                self.run.side_effect = [
                    self.profile,
                    report(dict(ROW, tokenInput=5)),
                    *(report(dict(ROW, tokenInput=n), day=d) for d, n in enumerate(counts, 1)),
                ]
                with self.assertRaisesRegex(AccountError, "^invalid$"):
                    account.fetch(2026, NOW, None)

    def test_finished_month_requires_exact_reconciliation(self):
        now = datetime(2027, 1, 1, tzinfo=timezone.utc)
        for monthly in (5, 6):
            self.run.side_effect = [
                self.profile,
                report(dict(ROW, tokenInput=monthly)),
                report(dict(ROW, tokenInput=5), day=1),
                *(report(day=d) for d in range(2, 32)),
            ]
            if monthly == 5:
                self.assertEqual(account.fetch(2026, now, None), {"2026-12-01": 5})
            else:
                with self.assertRaisesRegex(AccountError, "^invalid$"):
                    account.fetch(2026, now, None)

    def test_outside_window_never_calls_gh(self):
        for year, now in [(2025, NOW), (2027, NOW), (2026, NOW.replace(year=2029))]:
            with self.assertRaisesRegex(AccountError, "^unsupported$"):
                account.fetch(year, now, None)
        self.run.assert_not_called()

    def test_reject_unsafe_login_wrong_user_period_or_invalid_tokens(self):
        for responses in (
            [reply({"login": "../other"})],
            [reply({"login": "team--invalid"})],
            [
                self.profile,
                reply(
                    {"user": "other", "timePeriod": {"year": 2026, "month": 12}, "usageItems": []}
                ),
            ],
            [self.profile, report(month=11)],
            [self.profile, report(dict(ROW, tokenInput=1)), report(dict(ROW, tokenInput=1))],
            [self.profile, report(dict(ROW, tokenOutput=-1))],
            [self.profile, report(dict(ROW, tokenInput=True))],
            [self.profile, subprocess.CompletedProcess([], 0, b"private", b"")],
        ):
            self.run.side_effect = responses
            with self.assertRaisesRegex(AccountError, "^invalid$"):
                account.fetch(2026, NOW, None)

    def test_rate_limits_are_not_auth_failures(self):
        for stdout, stderr in [
            (b"", b"gh: API rate limit exceeded for private (HTTP 403)"),
            (b'{"message":"You have exceeded a secondary rate limit."}', b"gh: HTTP 403"),
            (b"", b"gh: HTTP 429"),
        ]:
            self.run.side_effect = [
                self.profile,
                subprocess.CompletedProcess([], 1, stdout, stderr),
            ]
            with self.assertRaisesRegex(AccountError, "^unavailable$"):
                account.fetch(2026, NOW, None)

    def test_errors_do_not_expose_account_information(self):
        for reason, response in (
            ("auth", subprocess.CompletedProcess([], 4, b"", b"secret")),
            ("auth", subprocess.CompletedProcess([], 1, b"", b"Run gh auth refresh -s user")),
            ("auth", subprocess.CompletedProcess([], 1, b"", b"private (HTTP 404)")),
            ("auth", subprocess.CompletedProcess([], 1, b"", b"private (HTTP 403)")),
            ("unavailable", subprocess.CompletedProcess([], 1, b"", b"private (HTTP 503)")),
            ("unavailable", FileNotFoundError("private")),
            ("unavailable", subprocess.TimeoutExpired("private", 12)),
        ):
            self.run.side_effect = [self.profile, response]
            with self.assertRaisesRegex(AccountError, f"^{reason}$"):
                account.fetch(2026, NOW, None)
