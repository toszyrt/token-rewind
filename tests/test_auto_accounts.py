"""Exercise the regular CLI in a temporary profile, with all account clients mocked."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from harnesses.claude_code import account as claude
from harnesses.codex import account as codex
from harnesses.codex.fixtures import legacy
from harnesses.copilot import account as copilot
from harnesses.cursor import account as cursor
from harnesses.opencode import account as opencode
from token_rewind.catalog import Catalog
from token_rewind.cli import main


class AutomaticAccountsTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.home)}, clear=True))
        self.enterContext(patch.object(Path, "home", return_value=self.home))
        self.enterContext(patch.object(Path, "cwd", return_value=self.home))
        self.enterContext(patch("token_rewind.collect._present", return_value=False))
        clock = self.enterContext(patch("token_rewind.cli.datetime"))
        clock.now.return_value = datetime(2025, 6, 1).astimezone()
        self.ready, self.fetch = {}, {}
        for key, module in Catalog.discover().accounts().items():
            self.ready[key] = self.enterContext(
                patch(f"{module}.auto_available", create=True, return_value=False)
            )
            self.fetch[key] = self.enterContext(patch(f"{module}.fetch", return_value={}))
        self.ready["codex"].return_value = True
        self.fetch["codex"].return_value = {"2025-02-01": 20, "2025-04-03": 999}
        path = self.home / ".codex/sessions/demo.jsonl"
        path.parent.mkdir(parents=True)
        stamp = datetime(2025, 4, 3, 12).astimezone().isoformat()
        path.write_text(legacy(stamp, 10, 10, 0), encoding="utf-8")
        self.summary = self.home / "wrapped/wrapped-2025.json"
        self.console = self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(self.console))

    def test_no_flags_uses_available_account_and_preserves_local_day(self):
        main([])
        self.ready["codex"].assert_called_once_with(detected=True)
        self.fetch["codex"].assert_called_once()
        self.fetch["copilot"].assert_not_called()
        report = json.loads(self.summary.read_text(encoding="utf-8"))
        self.assertEqual(report["daily_tokens"], {"2025-02-01": 20, "2025-04-03": 10})
        self.assertEqual(report["tokens"], 30)
        self.assertTrue((self.summary.parent / "wrapped-2025-shell-pixel.png").is_file())

    def test_redraw_distinguishes_saved_account_data_from_live_lookup(self):
        main(["--lang", "en", "--summary-only"])
        self.assertIn("Account lookup", self.console.getvalue())
        self.console.seek(0)
        self.console.truncate()
        main(
            ["--lang", "en", "--from-summary", str(self.summary.with_name("wrapped-2025-en.json"))]
        )
        self.fetch["codex"].assert_called_once()
        self.assertIn("Saved account data", self.console.getvalue())
        self.assertNotIn("Account lookup", self.console.getvalue())

    def test_unconfigured_scan_reports_local_only(self):
        self.ready["codex"].return_value = False
        main(["--summary-only"])
        self.assertIn("未发现可自动查询的来源", self.console.getvalue())
        for fetch in self.fetch.values():
            fetch.assert_not_called()

    def test_only_limits_automatic_sources(self):
        self.ready["cursor"].return_value = True
        main(["--only", "codex", "--summary-only"])
        self.fetch["codex"].assert_called_once()
        self.ready["cursor"].assert_not_called()
        self.fetch["cursor"].assert_not_called()

    def test_explicit_selection_overrides_automatic_accounts(self):
        main(["--account", "copilot", "--summary-only"])
        self.fetch["copilot"].assert_called_once()
        self.fetch["codex"].assert_not_called()
        self.assertTrue((self.summary.parent / "combined" / self.summary.name).is_file())

    def test_offline_profiles_history_and_non_scan_commands_never_query(self):
        history = self.home / "daily.csv"
        history.write_text("date,tokens\n2025-05-01,44\n", encoding="utf-8")
        main(["--offline", "--summary-only"])
        main(["--from-summary", str(self.summary)])
        main(["--home", str(self.home), "--summary-only"])
        main(["--history", "antigravity", str(history), "--summary-only"])
        main(["--list"])
        main(["--prices", "gpt-5.2"])
        for key in self.fetch:
            self.ready[key].assert_not_called()
            self.fetch[key].assert_not_called()

    def test_offline_rejects_explicit_accounts(self):
        with self.assertRaises(SystemExit) as error:
            main(["--offline", "--account", "codex"])
        self.assertEqual(error.exception.code, 2)
        self.fetch["codex"].assert_not_called()

    def test_failure_leaves_other_accounts_and_local_usage_intact(self):
        self.fetch["codex"].side_effect = RuntimeError("private-test-value")
        self.ready["cursor"].return_value = True
        self.fetch["cursor"].return_value = {"2025-02-01": 45}
        main(["--summary-only"])
        raw = self.summary.read_text(encoding="utf-8")
        details = self.summary.with_suffix(".md").read_text(encoding="utf-8")
        self.assertNotIn("private-test-value", raw + details + self.console.getvalue())
        report = json.loads(raw)
        accounts = {s["id"]: s["account"] for s in report["sources"] if "account" in s}
        self.assertEqual(accounts["codex"]["error"], "unavailable")
        self.assertEqual(accounts["cursor"]["added"], {"2025-02-01": 45})
        self.assertEqual(report["tokens"], 55)


class AccountAvailabilityTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        for adapter in (codex, copilot, claude, cursor, opencode):
            self.enterContext(patch.object(adapter, "fetch", side_effect=AssertionError))

    def test_cli_requirements(self):
        binaries = {"codex": "/mock/codex", "gh": "/mock/gh"}
        with patch("shutil.which", side_effect=binaries.get):
            self.assertTrue(codex.auto_available(detected=False))
            self.assertFalse(copilot.auto_available(detected=False))
            self.assertTrue(copilot.auto_available(detected=True))
            binaries.clear()
            self.assertFalse(codex.auto_available(detected=True))
            self.assertFalse(copilot.auto_available(detected=True))

    def test_service_key_and_user_id_are_both_required(self):
        for adapter, key, user in (
            (claude, "ANTHROPIC_ADMIN_KEY", "TOKEN_REWIND_CLAUDE_ACTOR_ID"),
            (cursor, "TOKEN_REWIND_CURSOR_KEY", "TOKEN_REWIND_CURSOR_USER_ID"),
            (opencode, "TOKEN_REWIND_OPENCODE_KEY", "TOKEN_REWIND_OPENCODE_USER_ID"),
        ):
            with self.subTest(adapter=adapter.__name__), patch.dict(os.environ, {}):
                self.assertFalse(adapter.auto_available(detected=True))
                os.environ[key] = "test-only"
                self.assertFalse(adapter.auto_available(detected=True))
                os.environ[user] = "user_example"
                self.assertTrue(adapter.auto_available(detected=False))
                del os.environ[key]
                self.assertFalse(adapter.auto_available(detected=True))
