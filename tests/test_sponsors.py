"""Simulate multiple independent campaigns with local assets and deterministic draws."""

import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from templates.shell_pixel import renderer
from token_rewind import sponsors
from token_rewind.catalog import ROOT
from token_rewind.cli import main
from token_rewind.i18n import language


class SponsorTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = self.root / "sponsors"
        self.directory.mkdir()
        self.enterContext(patch.object(sponsors, "DIRECTORY", self.directory))
        self.summary = ROOT / "examples/report.json"

    def campaign(self, key, **fields):
        folder = self.directory / key
        folder.mkdir()
        path = folder / "sponsor.json"
        data = dict(name=key, url="https://example.org", slogan="{year} {next_year}", action="Scan")
        # Structural fixture only. These tests don't need a live partner or a QR encoder.
        rows = ["01" * 10 + "0"] * 21
        (folder / "qr.txt").write_text("\n".join([data["url"], *rows]), encoding="utf-8")
        data.update(fields)
        path.write_text(json.dumps(data), encoding="utf-8")
        return folder

    def run_cli(self, *args):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            main(["--from-summary", str(self.summary), "--out", str(self.root), *args])

    def test_english_copy_uses_the_same_destination_and_matrix(self):
        folder = self.campaign(
            "sample",
            name="示例",
            translations={
                "en": {
                    "name": "Example",
                    "slogan": "From {year} to {next_year}",
                    "action": "New user offer",
                }
            },
        )
        with language("zh"):
            original = sponsors.read_sponsor(folder, 2030)
        with language("en"):
            translated = sponsors.read_sponsor(folder, 2030)
        self.assertEqual(original.name, "示例")
        self.assertEqual(translated.name, "Example")
        self.assertEqual(translated.slogan, "From 2030 to 2031")
        self.assertEqual(translated.action, "New user offer")
        self.assertEqual(original.url, translated.url)
        self.assertEqual(original.qr, translated.qr)

    def test_english_falls_back_per_field(self):
        self.campaign("plain")
        self.campaign("partial", translations={"en": {"name": "English name"}})
        with language("en"):
            self.assertEqual(sponsors.choose(2026, "plain").name, "plain")
            selected = sponsors.choose(2026, "partial")
        self.assertEqual(selected.name, "English name")
        self.assertEqual(selected.slogan, "2026 2027")
        self.assertEqual(selected.action, "Scan")

    def test_bad_english_copy_does_not_disable_chinese(self):
        for i, invalid in enumerate(
            (
                {"en": {"url": "https://other.example.org"}},
                {"en": {"enabled": False}},
                {"en": {"slogan": " "}},
                {"en": {"action": "Line\nbreak"}},
                {"en": []},
                None,
            )
        ):
            with self.subTest(invalid=invalid):
                folder = self.campaign(f"offer{i}", translations=invalid)
                with language("en"), self.assertRaisesRegex(ValueError, "translations"):
                    sponsors.read_sponsor(folder, 2026)
                with language("zh"):
                    self.assertEqual(sponsors.read_sponsor(folder, 2026).url, "https://example.org")

    def test_warning_and_explicit_selection_error_follow_language(self):
        self.campaign("bad", url="https://example.com")
        for code, warning, error in (
            ("zh", "跳过无效赞助素材 bad", "赞助商 bad 不可用"),
            ("en", "Skipping invalid sponsor bad", "Sponsor bad is unavailable"),
        ):
            with self.subTest(code=code), language(code), redirect_stderr(StringIO()) as log:
                with self.assertRaisesRegex(ValueError, error):
                    sponsors.choose(2026, "bad")
                self.assertIn(warning, log.getvalue())

    def test_selection_filters_disabled_invalid_and_stale_assets(self):
        self.assertIsNone(sponsors.choose(2026))
        self.campaign("off", enabled=False)
        self.campaign("stale", url="https://example.com/")
        self.campaign("bad").joinpath("qr.txt").write_text("broken\n")
        self.campaign("one")
        self.campaign("two", name="Two")
        with (
            redirect_stderr(StringIO()),
            patch.object(sponsors.random, "choice", side_effect=lambda pool: pool[-1]) as draw,
        ):
            selected = sponsors.choose(2026)
            self.assertEqual([s.id for s in draw.call_args.args[0]], ["one", "two"])
            self.assertEqual(selected.id, "two")
            self.assertIn("2026", selected.slogan)
            self.assertIn("2027", selected.slogan)
            self.assertEqual(sponsors.choose(2026, "one").id, "one")
            with self.assertRaises(ValueError):
                sponsors.choose(2026, "stale")

    def test_default_is_clean_and_explicit_sponsor_renders_once(self):
        self.campaign("one")
        self.campaign("two")
        with (
            patch.object(sponsors, "choose", wraps=sponsors.choose) as choose,
            patch.object(renderer, "render", wraps=renderer.render) as render,
        ):
            self.run_cli()
            choose.assert_not_called()
            render.assert_called_once()
            self.assertNotIn("sponsor", render.call_args.kwargs)
        with (
            patch.object(sponsors, "choose", wraps=sponsors.choose) as choose,
            patch.object(renderer, "render", wraps=renderer.render) as render,
        ):
            self.run_cli("--single", "--sponsor", "two")
            choose.assert_called_once_with(2026, "two")
            render.assert_called_once()
            self.assertEqual(render.call_args.kwargs["sponsor"].id, "two")
            self.assertEqual(
                list(self.root.glob("*.png")), [self.root / "wrapped-2026-shell-pixel.png"]
            )
        self.assertFalse(list(self.root.glob("*.json")))

    def test_default_and_no_sponsor_produce_identical_clean_poster(self):
        self.campaign("one")
        with patch.object(sponsors, "discover", side_effect=AssertionError("read disabled assets")):
            self.run_cli()
            default_bytes = (self.root / "wrapped-2026-shell-pixel.png").read_bytes()
            self.run_cli("--no-sponsor")
        poster = self.root / "wrapped-2026-shell-pixel.png"
        self.assertEqual(list(self.root.glob("*.png")), [poster])
        self.assertEqual(default_bytes, poster.read_bytes())
        self.run_cli("--sponsor", "one")
        self.assertNotEqual(default_bytes, poster.read_bytes())

    def test_empty_profile_skips_selection_and_rendering(self):
        with (
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
            patch.object(sponsors, "choose") as choose,
            patch.object(renderer, "render") as render,
        ):
            main(["--home", str(self.root), "--only", "codex", "--out", str(self.root)])
            choose.assert_not_called()
            render.assert_not_called()
        self.assertFalse(list(self.root.glob("*.png")))

    def test_summary_does_not_touch_sponsor_data(self):
        with (
            redirect_stdout(StringIO()),
            patch.object(sponsors, "discover", side_effect=AssertionError("read sponsor data")),
        ):
            main(
                [
                    "--summary-only",
                    "--home",
                    str(self.root),
                    "--out",
                    str(self.root),
                    "--year",
                    "2025",
                ]
            )
        for ext in ("json", "md"):
            contents = (self.root / f"wrapped-2025.{ext}").read_text(encoding="utf-8")
            self.assertNotIn("ucloud", contents.lower())
        self.assertFalse(list(self.root.glob("*.png")))
