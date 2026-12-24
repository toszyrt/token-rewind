"""Run independent source readers, isolate failures, and merge aggregates."""

import shutil
from datetime import datetime, tzinfo
from pathlib import Path

from .accounts import supplement
from .catalog import Catalog
from .contracts import Report
from .metrics import Sink, summarize


def _present(home: Path, commands=(), markers=()) -> bool:
    if any((home / key).exists() for key in markers):
        return True
    # Fixtures and offline copies cannot inherit installations from the host.
    if home != Path.home().resolve():
        return False
    return any(shutil.which(name) for name in commands) or any(
        (Path("/") / key).exists() for key in markers if key.startswith("Applications/")
    )


def collect(
    home: Path,
    year: int,
    tz: tzinfo | None,
    now: datetime,
    only: list[str] | None = None,
    *,
    catalog: Catalog | None = None,
    accounts: tuple[str, ...] | None = None,
    histories: dict[str, Path] | None = None,
) -> Report:
    """None auto-selects providers on the current profile. An empty tuple forces offline."""
    catalog = catalog or Catalog.discover()
    histories = histories or {}
    automatic = accounts is None and not histories and home == Path.home().resolve()
    providers = catalog.accounts() if automatic or accounts else {}
    requested = set(providers if automatic else accounts or ()) | set(histories)
    sinks = []
    for key in catalog.harnesses:
        if only and key not in only:
            continue
        try:
            adapter = catalog.harness(key)
            sink = Sink(key, adapter.NAME, year, tz, now)
            adapter.scan(home, sink)
            if not sink.detected and _present(
                home, getattr(adapter, "COMMANDS", ()), getattr(adapter, "MARKERS", ())
            ):
                sink.found()
                sink.note("发现程序或配置，未发现支持格式的本地会话目录。")
        except Exception as exc:
            # Discard partial output. Exception messages may contain file names or prompts.
            sink = Sink(key, key, year, tz, now)
            sink.failed = True
            sink.skip(f"适配器失败（{type(exc).__name__}），该来源未计入")
        sinks.append(sink)

    # An account can have a usable history even before a local reader is installed.
    probes = catalog.detection_only()
    for key, spec in probes.items():
        if only and key not in only:
            continue
        present = _present(home, spec["commands"], spec["markers"])
        if present or key in requested or only:
            sink = Sink(key, spec["name"], year, tz, now)
            if present:
                sink.found()
                sink.probe_only = True
            sinks.append(sink)
    included = []
    for sink in sinks:
        if sink.id in requested:
            supplement(sink, providers, now, histories.get(sink.id), automatic=automatic)
        if sink.id in probes and sink.account is None:
            if sink.probe_only:
                sink.note("仅发现程序或目录，暂无计量适配器。")
            elif not only:
                continue
        included.append(sink)
    zone = str(tz) if tz else "系统当地时间 " + now.strftime("%z")
    return summarize(included, year, now, zone)
