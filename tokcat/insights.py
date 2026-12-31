"""Shareable, privacy-safe insights derived solely from schema 1 aggregates."""

import re

from .awards import Award
from .contracts import Report
from .i18n import english, text

_KNOWN_MODEL = re.compile(
    r"(?:gpt|o[1-9]|claude|gemini|grok|qwen|deepseek|llama|mistral|glm|"
    r"kimi|codex|sonnet|opus|haiku|mixtral|gemma|minimax|doubao|hunyuan|"
    r"ernie|command|nova|jamba|mercury|sonar|mimo)[a-z0-9.+:_-]{0,26}"
)


def safe_model_label(name: str, rank: int, *, max_len: int = 22) -> str:
    """Replace unrecognized deployment aliases with an anonymous rank label."""
    if not _KNOWN_MODEL.fullmatch(name):
        return text("模型", "Model") + f" {rank}"
    label = name.upper()
    if len(label) > max_len:
        return label[: max_len - 3] + "..."
    return label


def cache_hit_ratio(report: Report) -> float | None:
    """Return verified cache-read share when cache coverage is available."""
    cached = report.get("cached_read")
    coverage = report.get("cache_coverage") or 0
    if cached is None or coverage <= 0:
        return None
    return min(1.0, max(0.0, cached / coverage))


def token_equivalence(tokens: int | None) -> str:
    """Return a grounded, approximate reading-scale comparison for display."""
    if not tokens or tokens <= 0:
        return ""
    if tokens >= 100_000_000:
        if english():
            count = max(1, round(tokens / 1_400_000))
            return f"~{count:,}x Harry Potter"
        count = max(1, round(tokens / 1_200_000))
        return f"约 {count:,} 套《三体》全集"
    if tokens >= 1_000_000:
        if english():
            count = max(1, round(tokens / 130_000))
            return f"~{count:,} full-length novels"
        count = max(1, round(tokens / 400_000))
        return f"约 {count:,} 本《三体》"
    if tokens >= 100_000:
        if english():
            count = max(1, round(tokens / 65_000))
            return f"~{count:,}x The Great Gatsby"
        words = max(1, round(tokens * 0.65 / 10_000))
        return f"约 {words:,} 万字长篇小说"
    essays = max(1, round(tokens / 4_000))
    return text(f"约 {essays:,} 篇技术长文", f"~{essays:,} tech essays")


_TAGLINES = {
    "分身大师": ("一人成军，赛博包工头", "One dev, a whole swarm of agents"),
    "Multitasker": ("一人成军，赛博包工头", "One dev, a whole swarm of agents"),
    "夜猫子": ("凌晨四点的终端灯火通明", "Shipping code while the city sleeps"),
    "Night Owl": ("凌晨四点的终端灯火通明", "Shipping code while the city sleeps"),
    "早起鸟": ("第一缕阳光与第一个 Prompt", "First light, first prompt, first PR"),
    "Early Bird": ("第一缕阳光与第一个 Prompt", "First light, first prompt, first PR"),
    "周末玩家": ("别人在度假，你在 Vibe Coding", "Weekends are for side projects"),
    "Weekend Hero": ("别人在度假，你在 Vibe Coding", "Weekends are for side projects"),
    "模型收藏家": ("前沿模型全都要试一遍", "Connoisseur of every frontier model"),
    "Collector": ("前沿模型全都要试一遍", "Connoisseur of every frontier model"),
    "多面手": ("多款助手丝滑切换，效率拉满", "Multi-agent workflow, zero friction"),
    "All-Rounder": ("多款助手丝滑切换，效率拉满", "Multi-agent workflow, zero friction"),
    "连击高手": ("手感火热，连续输出不停歇", "Unstoppable momentum, day after day"),
    "Streak Star": ("手感火热，连续输出不停歇", "Unstoppable momentum, day after day"),
    "长跑选手": ("细水长流，全年在线稳步推进", "Steady cadence across the whole year"),
    "Marathoner": ("细水长流，全年在线稳步推进", "Steady cadence across the whole year"),
    "记录员": ("每一次对话都留下了足迹", "Every session leaves a mark"),
    "Archivist": ("每一次对话都留下了足迹", "Every session leaves a mark"),
}


def habit_tagline(badge: Award) -> str:
    pair = _TAGLINES.get(
        badge.title,
        ("探索 AI 编程的无限可能", "Charting new territory with AI"),
    )
    return text(*pair)


def habit_kind(badge: Award) -> str:
    """Return a language-independent habit key for visual emblems."""
    mapping = {
        "分身大师": "multitasker",
        "Multitasker": "multitasker",
        "夜猫子": "night_owl",
        "Night Owl": "night_owl",
        "早起鸟": "early_bird",
        "Early Bird": "early_bird",
        "周末玩家": "weekend",
        "Weekend Hero": "weekend",
        "模型收藏家": "collector",
        "Collector": "collector",
        "多面手": "all_rounder",
        "All-Rounder": "all_rounder",
        "连击高手": "streak",
        "Streak Star": "streak",
        "长跑选手": "marathoner",
        "Marathoner": "marathoner",
    }
    return mapping.get(badge.title, "explorer")
