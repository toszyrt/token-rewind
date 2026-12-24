"""Language selection across CLI calls, offline exports and reference prices."""

import json
import struct
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from token_rewind.catalog import ROOT
from token_rewind.cli import main
from token_rewind.i18n import english, language
from token_rewind.pricing import load_prices, price_table

HAN = r"[\u4e00-\u9fff]"


class LanguageTests(unittest.TestCase):
    def test_same_summary_retains_both_posters(self):
        with TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            args = [
                "--from-summary",
                str(ROOT / "examples/report.json"),
                "--out",
                directory,
                "--no-sponsor",
            ]
            main([*args, "--lang", "en"])
            self.assertFalse(english())
            main(args)
            folder = Path(directory)
            self.assertEqual(len(list(folder.iterdir())), 2)
            zh = (folder / "wrapped-2026-shell-pixel.png").read_bytes()
            en = (folder / "wrapped-2026-shell-pixel-en.png").read_bytes()
            for png in [zh, en]:
                self.assertEqual(struct.unpack(">II", png[16:24]), (1080, 1920))
            self.assertNotEqual(zh, en)

    def test_english_profile_and_chinese_default(self):
        with TemporaryDirectory() as directory, redirect_stderr(StringIO()) as err:
            args = ["--home", directory, "--out", directory, "--year", "2025", "--only", "codex"]
            with redirect_stdout(StringIO()) as out:
                main(["--lang", "en", *args])
            folder = Path(directory)
            english_json = (folder / "wrapped-2025-en.json").read_text(encoding="utf-8")
            english_md = (folder / "wrapped-2025-en.md").read_text(encoding="utf-8")
            self.assertNotRegex(out.getvalue() + err.getvalue() + english_json + english_md, HAN)
            with redirect_stdout(StringIO()):
                main(args)
            zh = json.loads((folder / "wrapped-2025.json").read_text(encoding="utf-8"))
            self.assertEqual(json.loads(english_json)["models"], zh["models"])
            self.assertRegex((folder / "wrapped-2025.md").read_text(encoding="utf-8"), HAN)
            self.assertFalse(list(folder.glob("*.png")))

    def test_help_and_early_exit_restore_language(self):
        with redirect_stdout(StringIO()) as out, self.assertRaises(SystemExit) as caught:
            main(["--help", "--lang", "en"])
        self.assertEqual(caught.exception.code, 0)
        self.assertNotRegex(out.getvalue(), HAN)
        self.assertFalse(english())

    def test_language_preserves_every_source_and_tier(self):
        raw = load_prices(strict=True)
        zh = price_table()
        with language("en"):
            self.assertEqual(raw, load_prices(strict=True))
            en = price_table()
        self.assertNotRegex(en, HAN)

        def records(table, currency):
            rows = []
            for line in table.splitlines():
                if line.startswith("| `"):
                    cols = [v.strip() for v in line.split("|")]
                    self.assertIn(cols[4], (currency, currency + "†"))
                    rows.append((cols[1], cols[8].split("](")[1]))
            return rows

        self.assertEqual(records(zh, "CNY"), records(en, "USD"))
        self.assertEqual(
            len(records(en, "USD")),
            sum(len(rates) for key, rates in raw.items() if rates[0].model == key),
        )

    def test_cli_uses_english_prices_and_deduplicates_equivalent_ids(self):
        with redirect_stdout(StringIO()) as out:
            main(["--prices", "DeepSeek-Flash", "deepseek-flash", "GPT-5.2", "--lang", "en"])
        result = out.getvalue()
        self.assertNotRegex(result, HAN)
        self.assertEqual(result.count("USD† |"), len(load_prices()["deepseek-flash"]))
        self.assertEqual(result.count("| USD |"), len(load_prices()["gpt-5.2"]))

    def test_one_fx_file_for_both_directions(self):
        with (
            TemporaryDirectory() as directory,
            patch("token_rewind.pricing.DIRECTORY", Path(directory)),
        ):
            root = Path(directory)
            for key, currency in [("a", "USD"), ("b", "CNY")]:
                folder = root / key
                folder.mkdir()
                (folder / "provider.json").write_text(
                    json.dumps(
                        dict(
                            name=key,
                            currency=currency,
                            checked_on="2026-01-01",
                            source="https://example.org/rates",
                        )
                    ),
                    encoding="utf-8",
                )
                (folder / "rates.csv").write_text(
                    f"model,tier,input,cached_input,output\n{key},standard,4,0,8\n{key},long,8,,16\n",
                    encoding="utf-8",
                )
            for factor in (2, 4):
                (root / "fx.json").write_text(
                    json.dumps(
                        dict(
                            cny_per_usd=str(factor),
                            date="2026-01-01",
                            source="https://example.org/fx",
                        )
                    ),
                    encoding="utf-8",
                )
                zh = price_table()
                self.assertIn(f"| CNY† | {4 * factor} | 0 | {8 * factor} |", zh)
                self.assertIn("| CNY | 8 | — | 16 |", zh)
                self.assertEqual(zh.count("https://example.org/fx"), 1)
                with language("en"):
                    en = price_table()
                    self.assertIn(f"| USD† | {4 // factor} | 0 | {8 // factor} |", en)
                    self.assertIn("| USD | 8 | — | 16 |", en)
                    self.assertIn(f"| USD† | {8 // factor} | — | {16 // factor} |", en)
            (root / "fx.json").write_text(
                '{"cny_per_usd":"0","date":"2026-01-01","source":"https://example.org/fx"}',
                encoding="utf-8",
            )
            zh = price_table()
            self.assertIn("| USD | 4 | 0 | 8 |", zh)
            self.assertIn("汇率不可用", zh)
            self.assertNotIn("†", zh)
