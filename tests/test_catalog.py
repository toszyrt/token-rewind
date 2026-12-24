"""Exercise the contributor workflow in a fresh interpreter with a synthetic profile."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        # Only copy runtime code and assets. No installed adapters, reports or logs.
        for pattern in (
            "token_rewind/*.py",
            "harnesses/__init__.py",
            "templates/__init__.py",
            "templates/shell_pixel/*.py",
            "templates/shell_pixel/assets/*.bdf.gz",
        ):
            for src in ROOT.glob(pattern):
                dest = self.root / src.relative_to(ROOT)
                dest.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(src, dest)

        self.agent = self.root / "harnesses/example_agent"
        self.poster = self.root / "templates/my_style"
        shutil.copytree(ROOT / "examples/example_agent", self.agent)
        shutil.copytree(ROOT / "examples/example_poster", self.poster)
        logs = self.root / "profile/.example/usage"
        logs.mkdir(parents=True)
        shutil.copyfile(self.agent / "sample.jsonl", logs / "one.jsonl")
        self.report = self.root / "out/wrapped-2025.json"
        self.scan = (
            "--home",
            "profile",
            "--year",
            "2025",
            "--out",
            "out",
            "--only",
            "example_agent",
        )

    def cli(self, *args, expected_status=0):
        # A new interpreter per command keeps earlier imports from masking eager loading.
        run = subprocess.run(
            [sys.executable, "-E", "-S", "-B", "-X", "utf8", "-m", "token_rewind", *args],
            cwd=self.root,
            encoding="utf-8",
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(run.returncode, expected_status, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def test_copied_examples_round_trip(self):
        self.assertNotIn("--single", self.cli("--help"))
        listing = self.cli("--list").split()
        self.assertIn("example_agent", listing)
        self.assertIn("my-style", listing)
        self.cli(*self.scan, "--template", "my-style")
        report = json.loads(self.report.read_text(encoding="utf-8"))
        self.assertEqual(report["tokens"], 40)
        self.assertEqual([s["id"] for s in report["sources"]], ["example_agent"])
        self.cli("--from-summary", self.report, "--template", "my-style", "--out", "again")
        image = "wrapped-2025-my-style.png"
        original = (self.root / "out" / image).read_bytes()
        self.assertTrue(original.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual(original, (self.root / "again" / image).read_bytes())
        self.assertEqual(list((self.root / "again").glob("*.png")), [self.root / "again" / image])

    def test_incomplete_template_folders_are_ignored(self):
        for name, only_file in (("no_entry", "__init__.py"), ("no_package", "renderer.py")):
            folder = self.root / "templates" / name
            folder.mkdir()
            (folder / only_file).touch()
        listing = self.cli("--list").split()
        self.assertNotIn("no-entry", listing)
        self.assertNotIn("no-package", listing)
        self.assertIn("my-style", listing)

    def test_template_without_sponsor_support(self):
        self.cli(*self.scan, "--template", "my-style", "--no-sponsor")
        output = self.cli(
            "--from-summary",
            self.report,
            "--template",
            "my-style",
            "--sponsor",
            "one",
            "--lang",
            "en",
            expected_status=2,
        )
        self.assertIn("no sponsor placement", output)
        self.assertFalse(list((self.root / "wrapped").glob("*.png")))

    def test_lazy_imports(self):
        # Instrument both copied entry points. A positive check verifies each marker works.
        with (self.agent / "adapter.py").open("a", encoding="utf-8") as f:
            f.write('\nprint("IMPORTED_ADAPTER")\n')
        with (self.poster / "renderer.py").open("a", encoding="utf-8") as f:
            f.write('\nprint("IMPORTED_TEMPLATE")\n')

        self.assertNotIn("IMPORTED_", self.cli("--list"))
        scan = self.cli(*self.scan, "--summary-only", "--template", "my-style")
        self.assertIn("IMPORTED_ADAPTER", scan)
        self.assertNotIn("IMPORTED_TEMPLATE", scan)
        render = self.cli("--from-summary", self.report, "--template", "my-style")
        self.assertIn("IMPORTED_TEMPLATE", render)
        self.assertNotIn("IMPORTED_ADAPTER", render)

    def test_failed_adapter_discards_partial_usage_and_private_text(self):
        broken = self.root / "harnesses/broken"
        broken.mkdir()
        (broken / "__init__.py").touch()
        (broken / "adapter.py").write_text(
            """ID = "broken"
NAME = "Broken"

def scan(home, sink):
    sink.emit("partial", "2025-05-01T09:00:00Z", 900, "partial-model")
    raise ValueError("secret-prompt")
""",
            encoding="utf-8",
        )

        output = self.cli(*self.scan, "broken", "--summary-only")
        raw = self.report.read_text(encoding="utf-8")
        markdown = self.report.with_suffix(".md").read_text(encoding="utf-8")
        self.assertNotIn("secret-prompt", output + raw + markdown)
        report = json.loads(raw)
        self.assertEqual((report["sessions"], report["tokens"]), (1, 40))
        self.assertNotIn("partial-model", report["models"])
        sources = {s["id"]: s for s in report["sources"]}
        self.assertEqual(sources["example_agent"]["status"], "measured")
        self.assertEqual(sources["broken"]["status"], "error")
        self.assertIsNone(sources["broken"]["tokens"])
