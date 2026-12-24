"""Compose one annual poster from a schema 1 report."""

from pathlib import Path

from token_rewind.accounts import has_history
from token_rewind.awards import award
from token_rewind.contracts import Report, Sponsor

from . import overview, rhythm, sponsorship, style
from .canvas import Canvas

SUPPORTS_SPONSOR = True


def render(report: Report, output: Path, *, sponsor: Sponsor | None = None) -> None:
    canvas = Canvas(style.WIDTH, style.HEIGHT, style.BG)
    badge = award(report)
    style.header(canvas, report["year"], combined=has_history(report), milestone=badge.milestone)
    overview.highlights(canvas, report, badge)
    overview.totals(canvas, report)
    overview.favorites(canvas, report)
    overview.records(canvas, report)
    rhythm.draw(canvas, report, bottom=1738 if sponsor else 1884)
    if sponsor:
        sponsorship.footer(canvas, sponsor)
    canvas.save(output)
