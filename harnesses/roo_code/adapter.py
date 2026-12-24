"""Roo Code. Source: github.com/RooCodeInc/Roo-Code/blob/main/src/shared/cost.ts"""

from pathlib import Path

from harnesses._shared.cline_logs import scan_tasks
from token_rewind.contracts import EventSink

ID = "roo_code"
NAME = "Roo Code"


def scan(home: Path, sink: EventSink) -> None:
    scan_tasks(home, sink, "rooveterinaryinc.roo-cline", cline=False)
