"""Combine synthetic usage with mock accounts or temporary files, always offline."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from harnesses.codex.fixtures import row
from token_rewind.cli import main
from token_rewind.collect import collect
from token_rewind.cost import cost_label

TZ = timezone(timedelta(hours=8))
NOW = datetime(2026, 1, 5, tzinfo=TZ)


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(TemporaryDirectory()))
        self.codex = self.enterContext(patch("harnesses.codex.account.fetch"))
        self.copilot = self.enterContext(patch("harnesses.copilot.account.fetch"))
        self.csv = self.home / "daily.csv"
        self.csv.write_text("date,tokens\n2025-04-03,20\n", encoding="utf-8")

    def local_log(self):
        # This call is April 2 in UTC and April 3 in the report zone.
        path = self.home / ".codex/sessions/session.jsonl"
        path.parent.mkdir(parents=True)
        stamp = "2025-04-02T17:00:00Z"
        usage = dict(input_tokens=90, cached_input_tokens=40, output_tokens=10)
        path.write_text(
            row("session_meta", stamp, id="example")
            + row("token_usage_record", stamp, model="gpt-5.2", response_id="r", usage=usage),
            encoding="utf-8",
        )

    def scan(self, **kwargs):
        return collect(self.home, 2025, TZ, NOW, only=["codex", "copilot"], **kwargs)

    def cli(self, *options):
        output = io.StringIO()
        args = ["--home", str(self.home), "--year", "2025", "--out", str(self.home)]
        with redirect_stdout(output), redirect_stderr(output):
            main([*args, *options])
        return output.getvalue()

    def test_custom_home_is_offline_and_merges_only_missing_days_per_assistant(self):
        self.local_log()
        original = self.scan()
        self.codex.assert_not_called()
        self.copilot.assert_not_called()
        self.assertTrue(all("account" not in s for s in original["sources"]))
        self.codex.return_value = {"2025-04-02": 900, "2025-04-03": 800, "2025-04-04": 100}
        self.copilot.return_value = {"2025-04-03": 200, "2025-12-31": 500}
        report = self.scan(accounts=("codex", "copilot"))
        self.codex.assert_called_once_with(2025, NOW, TZ)
        self.assertEqual(report["daily_tokens"], {"2025-04-03": 300, "2025-04-04": 100})
        self.assertEqual(report["sources"][0]["account"]["added"], {"2025-04-04": 100})
        self.assertEqual(report["tokens"], 400)
        self.assertEqual(report["unattributed_tokens"], 300)
        self.assertEqual(report["usage_streak"], 2)
        self.assertEqual(sum(report["weekday_tokens"]), 400)
        self.assertEqual(cost_label(report)[1], "25%")
        for key in (
            "sessions",
            "subagents",
            "models",
            "favorite_agent",
            "latest",
            "hourly_tokens",
            "active_days",
            "longest_streak",
            "cost",
            "cached_read",
            "cache_coverage",
        ):
            self.assertEqual(report[key], original[key], key)

    def test_invalid_cli_combinations_fail_before_scanning(self):
        file = ["--history", "codex", str(self.csv)]
        query = ["--account", "codex"]
        with patch("token_rewind.cli._report") as run, redirect_stderr(io.StringIO()):
            for args in (
                query + file,
                file + file,
                ["--only", "copilot"] + query,
                ["--only", "copilot"] + file,
                ["--from-summary", "saved.json"] + query,
                ["--from-summary", "saved.json"] + file,
            ):
                with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                    main(args)
                self.assertEqual(error.exception.code, 2)
            run.assert_not_called()

    def test_default_outputs_keep_local_and_combined_reports_separate(self):
        self.local_log()
        args = ["--only", "codex", "--home", str(self.home), "--year", "2025", "--summary-only"]
        with patch.object(Path, "cwd", return_value=self.home), redirect_stdout(io.StringIO()):
            main(args)
            self.codex.assert_not_called()
            self.codex.return_value = {"2025-05-01": 25}
            main([*args, "--account", "codex"])
        for folder, total in (("wrapped", 100), ("wrapped/combined", 125)):
            file = self.home / folder / "wrapped-2025.json"
            self.assertEqual(json.loads(file.read_text(encoding="utf-8"))["tokens"], total)

    def test_account_failure_keeps_measurements_and_redacts_all_outputs(self):
        self.local_log()
        self.codex.side_effect = RuntimeError("private-account-secret")
        console = self.cli("--only", "codex", "--account", "codex", "--summary-only")
        raw = (self.home / "wrapped-2025.json").read_text(encoding="utf-8")
        details = (self.home / "wrapped-2025.md").read_text(encoding="utf-8")
        self.assertNotIn("private-account-secret", console + raw + details)
        source = json.loads(raw)["sources"][0]
        self.assertEqual(source["tokens"], 100)
        self.assertEqual(source["account"]["error"], "unavailable")

    def test_no_local_data_bilingual_exports_with_disjoint_account_and_file(self):
        self.codex.return_value = {"2025-04-03": 50}
        options = ["--only", "codex", "antigravity", "--account", "codex"]
        options.extend(["--history", "antigravity", str(self.csv)])
        for lang, suffix in (("zh", ""), ("en", "-en")):
            self.cli("--lang", lang, "--no-sponsor", *options)
            stem = self.home / f"wrapped-2025{suffix}"
            report = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
            self.assertEqual((report["tokens"], report["sessions"]), (70, 0))
            self.assertIsNone(report["hourly_tokens"])
            self.assertIn("70", stem.with_suffix(".md").read_text(encoding="utf-8"))
            image = self.home / f"wrapped-2025-shell-pixel{suffix}.png"
            self.assertTrue(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    def test_legacy_json_requires_one_metered_source_new_json_selects_by_id(self):
        file = self.home / "old.json"
        days = {"2025-03-01": 42}
        selected = dict(id="codex", tokens=42)
        other = dict(id="copilot", tokens=None)
        data = dict(schema=1, sources=[selected, other], daily_tokens=days)

        def read():
            file.write_text(json.dumps(data), encoding="utf-8")
            return self.scan(histories={"codex": file})

        self.assertEqual(read()["daily_tokens"], days)
        other.update(tokens=8, daily_tokens={"2025-03-01": 8})
        data["daily_tokens"] = {"2025-03-01": 50}
        self.assertIsNone(read()["tokens"])
        selected["daily_tokens"] = days
        self.assertEqual(read()["daily_tokens"], days)
        self.codex.assert_not_called()

    def test_invalid_csv_rejects_the_whole_file(self):
        for bad in ("2025-04-03,20", "2025-04-04,-1", "2025-02-29,1", "20250404,5"):
            with self.subTest(row=bad):
                self.csv.write_text(f"date,tokens\n2025-04-03,20\n{bad}\n", encoding="utf-8")
                report = self.scan(histories={"codex": self.csv})
                self.assertIsNone(report["tokens"])
                self.assertEqual(report["sources"][0]["account"]["error"], "invalid")

    def test_account_or_history_without_local_adapter(self):
        with patch("harnesses.cursor.account.fetch", return_value={"2025-10-01": 101}) as query:
            self.cli(
                "--only",
                "cursor",
                "windsurf",
                "--history",
                "windsurf",
                str(self.csv),
                "--account",
                "cursor",
                "--summary-only",
            )
            query.assert_called_once()
        r = json.loads((self.home / "wrapped-2025.json").read_text(encoding="utf-8"))
        self.assertEqual(
            {s["id"]: s["tokens"] for s in r["sources"]}, {"cursor": 101, "windsurf": 20}
        )
        self.assertEqual(r["sessions"], 0)
        self.assertIsNone(r["favorite_agent"])

    def test_cursor_usage_export_csv_aggregates_local_days(self):
        export = self.home / "cursor-usage.csv"
        export.write_text(
            "Date,Kind,Model,Max Mode,Input (w/ Cache Write),Input (w/o Cache Write),"
            "Cache Read,Output Tokens,Total Tokens,Cost\n"
            "2025-04-02T17:00:00.000Z,Included,claude-4-sonnet,No,0,100,400,50,550,0\n"
            "2025-04-03T02:00:00.000Z,Included,claude-4-sonnet,No,0,200,0,50,250,0\n"
            "2025-04-04T09:00:00Z,Errored,claude-4-sonnet,No,0,0,0,0,,0\n",
            encoding="utf-8",
        )
        report = collect(self.home, 2025, TZ, NOW, only=["cursor"], histories={"cursor": export})
        # Both 2025-04-02T17:00Z and 2025-04-03T02:00Z fall on 2025-04-03 in UTC+8.
        self.assertEqual(report["daily_tokens"], {"2025-04-03": 800})
        self.assertEqual(report["tokens"], 800)

    def test_invalid_cursor_usage_export_csv_rejects_whole_file(self):
        export = self.home / "bad-cursor.csv"
        export.write_text(
            "Date,Kind,Total Tokens\n2025-04-03T10:00:00Z,Included,100\n"
            "2025-04-04T10:00:00Z,Included,-5\n",
            encoding="utf-8",
        )
        report = collect(self.home, 2025, TZ, NOW, only=["cursor"], histories={"cursor": export})
        self.assertIsNone(report["tokens"])
        self.assertEqual(report["sources"][0]["account"]["error"], "invalid")
