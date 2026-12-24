"""A one-page receipt drawn from aggregate counts only."""

from pathlib import Path

from templates.shell_pixel.canvas import Canvas, score
from token_rewind.contracts import Report
from token_rewind.i18n import text

PAPER, INK, ACCENT = "FFFAE9", "172E32", "D94522"


def render(report: Report, output: Path) -> None:
    page = Canvas(1080, 1920, PAPER)
    page.text(540, 150, "TOKEN REWIND", 8, INK, align="center", gap=12)
    score(page, 540, 400, report["year"], 38, ACCENT)
    for x in range(96, 984, 40):
        page.rect(x, 638, 20, 8, INK)
        page.rect(x, 1648, 20, 8, INK)

    page.text(540, 758, text("年度用量 / TOKENS", "TOTAL TOKENS"), 6, INK, align="center")
    tokens = report["tokens"]
    if tokens is None:
        page.text(540, 926, text("暂无用量数据", "No usage data"), 9, ACCENT, align="center")
    else:
        score(page, 540, 926, f"{tokens:,}", 26, ACCENT, limit=900)

    rows = [
        (text("会话数", "Sessions"), report["sessions"]),
        (text("活跃天数", "Active days"), report["active_days"]),
        (text("最长连续天数", "Longest streak"), report["longest_streak"]),
        (text("模型数", "Models"), report["model_count"]),
    ]
    for index, (label, value) in enumerate(rows):
        y = 1140 + index * 130
        page.text(96, y, label, 6, INK)
        page.text(984, y, f"{value:,}", 8, INK, align="right", limit=420)

    page.text(96, 1780, "$ exit 0", 6, INK)
    page.rect(412, 1750, 36, 66, ACCENT)
    page.save(output)
