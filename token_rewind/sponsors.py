"""Read checked-in campaign data. No HTML, dynamic imports, network or usage tracking."""

import json
import random
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

from .catalog import ROOT
from .contracts import Sponsor
from .i18n import english, text

DIRECTORY = ROOT / "sponsors"
COPY_FIELDS = ("name", "slogan", "action")


def discover() -> dict[str, Path]:
    if not DIRECTORY.is_dir() or DIRECTORY.is_symlink():
        return {}
    return {
        path.name: path
        for path in sorted(DIRECTORY.iterdir())
        if re.fullmatch(r"[a-z][a-z0-9_]*", path.name)
        and path.is_dir()
        and not path.is_symlink()
        and (path / "sponsor.json").is_file()
    }


def _printable(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


def _copy(data: dict) -> dict[str, str]:
    """Only translated display text can override the required original copy."""
    original = {key: data.get(key) for key in COPY_FIELDS}
    if not all(_printable(value) for value in original.values()):
        raise ValueError(text("请填写有效的赞助文案。", "Expected printable sponsor copy."))
    if not english():
        return original

    translations = data.get("translations", {})
    if not isinstance(translations, dict):
        raise ValueError("Expected a translations object in sponsor.json.")
    translated = translations.get("en", {})
    if not isinstance(translated, dict) or any(
        key not in COPY_FIELDS or not _printable(value) for key, value in translated.items()
    ):
        raise ValueError(
            "Only printable name, slogan and action fields are allowed in translations.en."
        )
    return original | translated


def read_sponsor(folder: Path, year: int) -> Sponsor | None:
    config, matrix = folder / "sponsor.json", folder / "qr.txt"
    if config.is_symlink() or matrix.is_symlink():
        raise ValueError(text("赞助素材不能是符号链接。", "Unexpected sponsor asset symlink."))
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ValueError(text("无法解析 sponsor.json。", "Invalid sponsor.json.")) from exc
    if not isinstance(data, dict):
        raise ValueError(text("赞助配置应为 JSON 对象。", "Expected a JSON object."))
    if not isinstance(data.get("enabled", True), bool):
        raise ValueError(text("enabled 必须是布尔值。", "Expected a boolean enabled flag."))
    if not data.get("enabled", True):
        return None
    copy = _copy(data)
    invalid_url = text("请提供公开的 HTTPS 链接。", "Expected a public HTTPS URL.")
    if not _printable(data.get("url")):
        raise ValueError(invalid_url)
    try:
        url = urlsplit(data["url"])
    except ValueError as exc:
        raise ValueError(invalid_url) from exc
    if url.scheme != "https" or not url.hostname or url.username is not None:
        raise ValueError(invalid_url)

    # Bind the checked-in matrix to its URL so editing only sponsor.json never reuses a stale QR.
    lines = matrix.read_text(encoding="utf-8").splitlines()
    rows = lines[1:]
    n = len(rows)
    if not lines or lines[0] != data["url"] or n not in range(21, 46, 4):
        raise ValueError(text("请重新生成二维码矩阵。", "Regenerate the QR matrix."))
    if any(len(row) != n or set(row) - {"0", "1"} for row in rows):
        raise ValueError(text("二维码矩阵无效。", "Invalid QR matrix."))
    slogan = copy["slogan"].replace("{year}", str(year)).replace("{next_year}", str(year + 1))
    return Sponsor(folder.name, copy["name"], data["url"], slogan, copy["action"], tuple(rows))


def choose(year: int, requested: str | None = None) -> Sponsor | None:
    """One uniform draw per export, independent of the user's activity."""
    eligible = []
    for key, folder in discover().items():
        if requested and key != requested:
            continue
        try:
            sponsor = read_sponsor(folder, year)
        except (OSError, ValueError, RecursionError):
            warning = text(
                f"跳过无效赞助素材 {key}，请检查 sponsor.json 和 qr.txt。",
                f"Skipping invalid sponsor {key}. Check sponsor.json and qr.txt.",
            )
            print(warning, file=sys.stderr)
            continue
        if sponsor is not None:
            eligible.append(sponsor)
    if requested and not eligible:
        raise ValueError(
            text(
                f"赞助商 {requested} 不可用。请用 --list 检查目录和配置。",
                f"Sponsor {requested} is unavailable. Use --list to check available sponsors.",
            )
        )
    return random.choice(eligible) if eligible else None
