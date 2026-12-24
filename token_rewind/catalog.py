"""Discover built-in packages by convention. Listing never imports a plugin or opens logs."""

import json
import re
from dataclasses import dataclass
from importlib import import_module
from pathlib import Path

from .contracts import Harness, Template

ROOT = Path(__file__).resolve().parent.parent


def _packages(folder: str, entry: str) -> dict[str, str]:
    base = ROOT / folder
    modules = {}
    if base.is_symlink() or not base.is_dir():
        return modules
    for path in sorted(base.iterdir()):
        if (
            path.is_symlink()
            or not path.is_dir()
            or not re.fullmatch(r"[a-z][a-z0-9_]*", path.name)
        ):
            continue
        files = (path / "__init__.py", path / f"{entry}.py")
        if not all(p.is_file() and not p.is_symlink() for p in files):
            continue
        key = path.name.replace("_", "-") if folder == "templates" else path.name
        modules[key] = f"{folder}.{path.name}.{entry}"
    return modules


@dataclass(frozen=True)
class Catalog:
    """CLI choices and dispatch share a single set of allowed module paths."""

    harnesses: dict[str, str]
    templates: dict[str, str]

    @classmethod
    def discover(cls):
        return cls(_packages("harnesses", "adapter"), _packages("templates", "renderer"))

    def source_ids(self) -> tuple[str, ...]:
        return tuple(self.harnesses) + tuple(self.detection_only())

    def accounts(self) -> dict[str, str]:
        """An opt-in account may be available before a local reader exists."""
        known = self.source_ids()
        return {k: v for k, v in _packages("harnesses", "account").items() if k in known}

    def detection_only(self) -> dict:
        path = ROOT / "harnesses" / "detection_only.json"
        if not path.is_file() or path.is_symlink():
            return {}
        records = json.loads(path.read_text(encoding="utf-8"))
        # A full adapter supersedes its detection-only record.
        return {k: v for k, v in records.items() if k not in self.harnesses}

    def harness(self, key: str) -> Harness:
        module = import_module(self.harnesses[key])
        if module.ID != key or not isinstance(module.NAME, str) or not module.NAME.strip():
            raise ValueError("Check the harness directory, ID and NAME")
        if not callable(getattr(module, "scan", None)):
            raise TypeError("Expected scan(home, sink)")
        return module

    def template(self, key: str) -> Template:
        module = import_module(self.templates[key])
        if not callable(getattr(module, "render", None)):
            raise TypeError("Expected render(report, output)")
        return module
