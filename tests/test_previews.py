"""All README preview images must match a CLI export using the public example."""

import io
import unittest
import zlib
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from token_rewind.catalog import ROOT
from token_rewind.cli import main


def pixels(png):
    # Our encoder writes one unfiltered RGB stream. Ignore zlib-version differences.
    offset = png.index(b"IDAT")
    size = int.from_bytes(png[offset - 4 : offset], "big")
    return zlib.decompress(png[offset + 4 : offset + 4 + size])


class PreviewTests(unittest.TestCase):
    def test_readme_examples_are_current(self):
        with TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            for lang, suffix, doc in [("zh", "", "README.md"), ("en", "-en", "README.en.md")]:
                readme = (ROOT / doc).read_text(encoding="utf-8")
                main(
                    [
                        "--lang",
                        lang,
                        "--from-summary",
                        str(ROOT / "examples/report.json"),
                        "--template",
                        "all",
                        "--out",
                        temp,
                    ]
                )
                for folder, cli_id in (
                    ("shell_pixel", "shell-pixel"),
                    ("receipt", "receipt"),
                    ("pixel_card", "pixel-card"),
                ):
                    preview = f"templates/{folder}/previews/overview{suffix}.png"
                    self.assertIn(preview, readme)
                    actual = (Path(temp) / f"wrapped-2026-{cli_id}{suffix}.png").read_bytes()
                    self.assertTrue(
                        pixels(actual) == pixels((ROOT / preview).read_bytes()),
                        f"Run make previews to refresh {preview}",
                    )
