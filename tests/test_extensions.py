"""Check the public contribution contract for every bundled package."""

import unittest
from pathlib import Path

from token_rewind import sponsors
from token_rewind.catalog import ROOT, Catalog


class ExtensionTests(unittest.TestCase):
    def test_harnesses(self):
        catalog = Catalog.discover()
        for key in catalog.harnesses:
            with self.subTest(harness=key):
                self.assertEqual(key, catalog.harness(key).ID)
                self.check_folder(ROOT / "harnesses" / key, "adapter")
        for key, spec in catalog.detection_only().items():
            with self.subTest(probe=key):
                self.assertTrue(spec["name"])
                for field in ("commands", "markers"):
                    self.assertIsInstance(spec[field], list)
                    for token in spec[field]:
                        self.assertIsInstance(token, str)
                        self.assertFalse(Path(token).is_absolute())
                        self.assertNotIn("..", Path(token).parts)

    def test_templates(self):
        catalog = Catalog.discover()
        for key in catalog.templates:
            with self.subTest(template=key):
                self.assertTrue(callable(catalog.template(key).render))
                self.check_folder(ROOT / "templates" / key.replace("-", "_"), "renderer")

    def check_folder(self, folder, entry):
        for name in ("README.md", f"test_{entry}.py"):
            self.assertTrue((folder / name).is_file(), f"Missing {folder.name}/{name}")

    def test_sponsor_files(self):
        for key, path in sponsors.discover().items():
            with self.subTest(sponsor=key):
                sponsors.read_sponsor(path, 2026)  # A disabled campaign may return None.
