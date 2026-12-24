"""Independent spending level, token milestone and activity title."""

from bisect import bisect_right
from dataclasses import dataclass

from .contracts import Report
from .cost import cost_range
from .i18n import text
from .metrics import longest_run

# Inclusive thresholds in CNY, shared by both display languages.
LEVELS_CNY = (0, 10, 50, 100, 500, 1_000, 5_000, 10_000, 50_000, 100_000)

MILESTONES = (
    (10_000_000_000, "百亿俱乐部", "10B+ Club"),
    (1_000_000_000, "十亿俱乐部", "1B+ Club"),
    (100_000_000, "亿级俱乐部", "100M+ Club"),
    (10_000_000, "千万俱乐部", "10M+ Club"),
    (1_000_000, "百万俱乐部", "1M+ Club"),
    (1, "初次启程", "First Steps"),
)


@dataclass(frozen=True)
class Award:
    level: int | None
    milestone: str
    title: str

    @property
    def label(self) -> str:
        return f"Lv.{self.level} {self.title}" if self.level else self.title


def _habit(r: Report) -> str:
    if not r["tokens"]:
        return text("记录员", "Archivist")
    days = sum(v > 0 for v in r["daily_tokens"].values())
    if days >= 7:
        # Account imports lack timing and delegation data, so use local totals here.
        hours = r["hourly_tokens"] or []
        n = sum(hours)
        if n and r["active_days"] >= 7:
            if r["subagents"] >= 10 and (r["child_tokens"] or 0) / n >= 0.35:
                return text("分身大师", "Multitasker")
            if sum(hours[:6]) / n >= 0.25:
                return text("夜猫子", "Night Owl")
            if sum(hours[5:9]) / n >= 0.30:
                return text("早起鸟", "Early Bird")
        if sum(r["weekday_tokens"][5:]) / r["tokens"] >= 0.45:
            return text("周末玩家", "Weekend Hero")
        if sum(v > 0 for v in r["models"].values()) >= 10:
            return text("模型收藏家", "Collector")
        if sum(s["sessions"] > 0 for s in r["sources"]) >= 3:
            return text("多面手", "All-Rounder")
        streak = r.get("usage_streak")
        if streak is None:
            streak = longest_run([d for d, n in r["daily_tokens"].items() if n])[0]
        if streak >= 14:
            return text("连击高手", "Streak Star")
        if days >= 100:
            return text("长跑选手", "Marathoner")
    return text("探索者", "Explorer")


def award(report: Report) -> Award:
    """Use the lower estimate only. An unpriced report has no monetary level."""
    amounts = cost_range(report, "CNY")
    level = bisect_right(LEVELS_CNY, amounts[0]) if amounts is not None else None
    total = report["tokens"] or 0
    milestone = next((text(zh, en) for n, zh, en in MILESTONES if total >= n), "")
    return Award(level, milestone, _habit(report))
