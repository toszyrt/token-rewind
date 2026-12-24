"""Offline checks for public price snapshots and price-only CLI queries."""

import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from token_rewind.catalog import ROOT
from token_rewind.cli import main
from token_rewind.markdown import markdown
from token_rewind.pricing import load_prices, price_table


class PricingTests(unittest.TestCase):
    def test_published_tables_and_example(self):
        rates = load_prices(strict=True)
        sample = json.loads((ROOT / "examples/report.json").read_text(encoding="utf-8"))
        self.assertTrue(sample["models"].keys() <= rates.keys())
        text = markdown(sample)
        self.assertIn("API 参考单价", text)
        self.assertNotIn("未收录", text)
        self.assertNotIn("grok-4.7", text)
        self.assertIn("输入缓存命中", text)

    def test_reference_tiers_and_exact_aliases(self):
        rates = load_prices(strict=True)
        low, high = rates["gpt-6.3-astra"]
        self.assertEqual((low.input, low.cached_input, low.output), (8, Decimal("0.40"), 40))
        self.assertEqual((high.input, high.cached_input, high.output), (16, Decimal("0.80"), 60))
        self.assertEqual(rates["claude-opus-5-5-high"], rates["claude-opus-5-5"])
        self.assertEqual(rates["gemini-4-neon-high"], rates["gemini-4-neon"])
        self.assertIn("未收录", price_table(["gemini-4-neon-unlisted"]))
        self.assertIsNone(rates["gpt-5.5-pro"][0].cached_input)
        self.assertIn("| — |", price_table(["gpt-5.5-pro"]))

    def test_cli_never_scans_for_prices(self):
        for args in (
            ["--prices", "GPT-5.2"],
            ["--prices", "--from-summary", str(ROOT / "examples/report.json")],
            ["--prices"],
        ):
            with (
                self.subTest(args=args),
                redirect_stdout(StringIO()) as result,
                patch("token_rewind.cli.collect", side_effect=AssertionError("scanned profile")),
                patch("token_rewind.cli._poster", side_effect=AssertionError("rendered image")),
            ):
                main(args)
                self.assertIn("gpt-5.2", result.getvalue())
                if len(args) > 1:
                    self.assertNotIn("grok-4.7", result.getvalue())

    def test_contribution_is_atomic_and_invalid_rates_are_not_free(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("toy", "invalid"):
                folder = root / name
                folder.mkdir()
                (folder / "provider.json").write_text(
                    json.dumps(
                        dict(
                            name=name,
                            checked_on="2026-12-24",
                            source="https://example.com/pricing",
                            aliases={name + "-alias": name},
                        )
                    ),
                    encoding="utf-8",
                )
                (folder / "rates.csv").write_text(
                    "model,tier,input,cached_input,output\n" + name + ",standard,0.1,0,0.2\n",
                    encoding="utf-8",
                )
            self.assertEqual(
                load_prices(root, strict=True)["toy-alias"][0].cached_input, Decimal("0")
            )
            for value in ("-1", "NaN", "Infinity", ""):
                with self.subTest(value=value), redirect_stderr(StringIO()):
                    (root / "invalid/rates.csv").write_text(
                        "model,tier,input,cached_input,output\ninvalid,short,1,0.1,2\n"
                        f"invalid,long,{value},,2\n",
                        encoding="utf-8",
                    )
                    self.assertEqual(set(load_prices(root)), {"toy", "toy-alias"})
                    with self.assertRaises(ValueError):
                        load_prices(root, strict=True)
