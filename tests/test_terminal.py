"""Tests for the ANSI terminal card, insights, and --template all CLI support."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.catalog import ROOT
from token_rewind.cli import main
from token_rewind.i18n import language
from token_rewind.insights import cache_hit_ratio, safe_model_label, token_equivalence
from token_rewind.terminal import _width, render_terminal

HAN = r"[\u4e00-\u9fff]"


class TerminalAndMultiTemplateTests(unittest.TestCase):
    def setUp(self):
        self.example = json.loads((ROOT / "examples/report.json").read_text(encoding="utf-8"))

    def test_terminal_card_bilingual_and_redacts_unknown_models(self):
        report = dict(self.example, models={"my-secret-deployment": 418416337})
        zh_plain = render_terminal(report, color=False)
        self.assertIn("418,416,337", zh_plain)
        self.assertIn("模型 1", zh_plain)
        self.assertNotIn("my-secret-deployment", zh_plain)
        self.assertNotIn("\033[", zh_plain)
        self.assertEqual({_width(line) for line in zh_plain.splitlines()}, {64})

        zh_color = render_terminal(report, color=True)
        self.assertIn("\033[38;2;", zh_color)
        self.assertIn("▀", zh_color)

        with language("en"):
            en_plain = render_terminal(report, color=False)
        self.assertNotRegex(en_plain, HAN)
        self.assertEqual({_width(line) for line in en_plain.splitlines()}, {64})
        self.assertIn("Model 1", en_plain)
        self.assertIn("$655.40", en_plain)
        self.assertNotIn("my-secret-deployment", en_plain)

    def test_cli_template_all_and_terminal_flag(self):
        with TemporaryDirectory() as tmp:
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(
                    [
                        "--from-summary",
                        str(ROOT / "examples/report.json"),
                        "--template",
                        "all",
                        "--terminal",
                        "--no-sponsor",
                        "--out",
                        tmp,
                    ]
                )
            output = buf.getvalue()
            self.assertIn("418,416,337", output)
            files = sorted(p.name for p in Path(tmp).glob("*.png"))
            self.assertEqual(
                files,
                [
                    "wrapped-2026-pixel-card.png",
                    "wrapped-2026-receipt.png",
                    "wrapped-2026-shell-pixel.png",
                ],
            )

    def test_insights_helpers(self):
        self.assertAlmostEqual(cache_hit_ratio(self.example), 233852567 / 418416337)
        self.assertEqual(safe_model_label("gpt-5.2", 1), "GPT-5.2")
        self.assertEqual(safe_model_label("internal-corp", 2), "模型 2")
        self.assertIn("三体", token_equivalence(418416337))
        with language("en"):
            self.assertEqual(safe_model_label("internal-corp", 2), "Model 2")
            self.assertIn("Harry Potter", token_equivalence(418416337))
