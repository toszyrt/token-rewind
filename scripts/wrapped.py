#!/usr/bin/env python3
"""Path-based entry point for Codex and existing shell commands."""

import sys
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from token_rewind.cli import main

    main()
