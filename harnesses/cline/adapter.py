"""Cline extension. Source: github.com/cline/cline/tree/main/apps/vscode/src/core/task"""

from pathlib import Path

from harnesses._shared.cline_logs import scan_tasks
from token_rewind.contracts import EventSink

ID = "cline"
COMMANDS = ("cline",)
NAME = "Cline"


def scan(home: Path, sink: EventSink) -> None:
    scan_tasks(home, sink, "saoudrizwan.claude-dev", cline=True)
