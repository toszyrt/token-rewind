#!/usr/bin/env python3
"""Regenerate the offline QR matrix with qrcode (development only)."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "config",
        type=Path,
        nargs="?",
        default=Path("sponsor.json"),
        help="sponsor.json containing the destination URL",
    )
    parser.add_argument(
        "--check", action="store_true", help="verify the existing matrix without writing"
    )
    args = parser.parse_args()
    try:
        import qrcode
    except ImportError:
        parser.error("Install the development dependency with python3 -m pip install qrcode")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    url = config.get("url") if isinstance(config, dict) else None
    if not isinstance(url, str) or any(c.isspace() for c in url):
        parser.error("Expected a 'url' string without spaces in sponsor.json")
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        parser.error("Expected a public HTTPS URL")
    correction = config.get("qr_correction", "M")
    if correction not in ("L", "M", "Q", "H"):
        parser.error("Expected a QR error correction level of L, M, Q or H")
    qr = qrcode.QRCode(
        error_correction=getattr(qrcode.constants, "ERROR_CORRECT_" + correction), border=0
    )
    qr.add_data(url)
    qr.make(fit=True)
    if qr.version > 7:
        parser.error("Use a shorter URL to keep QR modules readable at phone size")
    rows = ["".join("1" if dark else "0" for dark in row) for row in qr.get_matrix()]
    target = args.config.with_name("qr.txt")
    # The renderer adds four clear modules per side at final print size.
    text = "\n".join([url, *rows]) + "\n"
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            parser.error("QR does not match sponsor.json. Regenerate it with this script.")
    else:
        target.write_text(text, encoding="utf-8")
    print(f"{target}  QR v{qr.version}-{correction}  {len(rows)} x {len(rows)}")


if __name__ == "__main__":
    main()
