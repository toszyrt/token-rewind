"""Totals, session mix, model ranking and personal records."""

import re

from token_rewind.cost import cost_label
from token_rewind.i18n import english, text

from .canvas import score
from .style import (
    BOLT,
    CHIP,
    COLORS,
    DIM,
    GOLD,
    HEART,
    INK,
    LILAC,
    LINE,
    MINT,
    MOON,
    STAR,
    compact,
    date_label,
    panel,
    short_date,
)

COIN = (
    "...yyyyy...",
    ".yywwwwyyy.",
    ".ywwyyyyoy.",
    "ywyyooyyyoy",
    "ywyyyooyyoy",
    "ywyyyooyyoy",
    "ywyyyooyyoy",
    "yyyyoooyyoy",
    ".yyyyyyyoy.",
    ".yoooooooy.",
    "...yyyyy...",
)


def _cost(canvas, report):
    estimate = cost_label(report)
    if not estimate:
        canvas.text(540, 740, text("API 开销  暂无估算", "API cost unavailable"), 3, DIM, "center")
        return
    value, coverage = estimate
    title = text("API 总开销估算", "Est. API cost")
    detail = "" if coverage == "100%" else text(f"覆盖 {coverage}", f"{coverage} priced")
    label_width = canvas.text_width(title, 3)
    detail_width = canvas.text_width(detail, 3) + 24 if detail else 0
    space = 940 - 86 - label_width - detail_width
    units = canvas.text_width(value)
    size = min(5, max(1, space // units))
    amount_width = min(space, units * size)
    x = (1080 - (86 + label_width + amount_width + detail_width)) // 2
    y = 742
    canvas.sprite(x + 22, y, COIN, 4, {"y": GOLD, "o": "A65D26", "w": INK})
    canvas.text(x + 60, y, title, 3, INK, weight=1)
    x += label_width + 86
    canvas.text(x, y, value, size, GOLD, weight=min(2, size // 2), limit=space)
    if detail:
        canvas.text(x + amount_width + 24, y, detail, 3, DIM)


def totals(canvas, report):
    measured = report["tokens"] is not None
    title = text("累计 TOKENS", "TOTAL TOKENS") if measured else text("主会话总数", "SESSIONS")
    canvas.text(540, 556, title, 4, DIM, "center", 1, 2 if english() else 3)
    for x in (234, 720):
        canvas.rect(x, 554, 126, 4, LINE)
    for x in (364, 716):
        canvas.sprite(x, 556, STAR, 4, COLORS)
    total = report["tokens"] if measured else report["sessions"]
    number = f"{total:,}" if total < 10**14 else compact(total)
    score(canvas, 540, 637, number, 17, MINT, limit=966, shadow="167C75", height=13)
    if measured:
        _cost(canvas, report)
    else:
        canvas.text(540, 742, text("按本机活动统计", "Based on activity records"), 3, DIM, "center")
    values = [
        (report["sessions"], text("主会话", "Sessions"))
        if measured
        else (report["active_agents"], text("助手数", "Agents")),
        (report["subagents"], text("子会话", "Subagents")),
        (report["model_count"] or "--", text("模型数", "Models")),
        (report["active_days"], text("活跃天数", "Days used")),
        (report["longest_streak"], text("连续天数", "Streak")),
    ]
    for i, (value, label) in enumerate(values):
        x = 150 + 195 * i
        if i:
            canvas.rect(x - 99, 794, 4, 102, LINE)
        score(canvas, x, 821, value, 8, INK, 166, shadow="564F69")
        canvas.text(x, 884, label, 3, DIM, "center", gap=1)


def _model_label(name, rank):
    """Use rank instead of printing unrecognized deployment aliases."""
    known = re.fullmatch(
        r"(?:gpt|o[1-9]|claude|gemini|grok|qwen|deepseek|llama|mistral|glm|"
        r"kimi|codex|sonnet|opus|haiku|mixtral|gemma)[a-z0-9.+:_-]{0,26}",
        name,
    )
    if not known:
        return text("模型", "Model") + f" {rank}"
    label = name.upper()
    return label[:19] + "..." if len(label) > 22 else label


def _session_shares(canvas, report):
    sources = [source for source in report["sources"] if source["sessions"]]
    canvas.sprite(103, 976, HEART, 5, COLORS)
    canvas.text(144, 976, text("常用助手", "Agents"), 3, INK, weight=1, gap=2)
    if not sources:
        canvas.text(990, 976, text("没有主会话记录", "No sessions logged"), 3, DIM, "right")
        return
    first, others = sources[0], sources[1:]
    fraction = first["sessions"] / report["sessions"]
    primary = f"{first['name']} {first['sessions']} ({fraction:.0%})"
    if others:
        other = others[0]["name"] if len(others) == 1 else text("其他", "Others")
        secondary = f"{other} {report['sessions'] - first['sessions']} ({1 - fraction:.0%})"
        # Allocate more of the line to whichever label is longer.
        left = max(238, min(396, round(630 * len(primary) / (len(primary) + len(secondary)))))
        canvas.text(325, 976, primary, 3, MINT, weight=1, limit=left)
        canvas.text(994, 976, secondary, 3, LILAC, "right", 1, limit=630 - left)
    else:
        canvas.text(994, 976, primary, 3, MINT, "right", 1, limit=660)
    for i in range(48):
        color = MINT if i < round(48 * fraction) else LILAC
        canvas.rect(86 + 19 * i, 1010, 16, 16, color)


def _model_ranking(canvas, report):
    canvas.sprite(103, 1071, CHIP, 5, COLORS)
    models = [(name, n) for name, n in report["models"].items() if n > 0][:3]
    title = (
        text(f"模型用量 TOP {len(models)}", "Top models")
        if models
        else text("模型用量", "Model usage")
    )
    canvas.text(144, 1071, title, 3, INK, weight=1, gap=1)
    canvas.text(993, 1071, "TOKENS", 3, DIM, "right", gap=1)
    if not models:
        message = text("未记录可归属模型的用量", "No usage linked to a model")
        canvas.text(540, 1179, message, 3, DIM, "center")
    for i, (name, count) in enumerate(models):
        y = 1125 + i * 52 + (3 - len(models)) * 26
        color = (GOLD, MINT, LILAC)[i]
        canvas.text(86, y, _model_label(name, i + 1), 4, INK, limit=414)
        filled = max(1, round(16 * count / models[0][1]))
        for j in range(16):
            canvas.rect(528 + 18 * j, y - 8, 15, 16, color if j < filled else LINE)
        canvas.text(994, y, compact(count), 4, color, "right", 1, 1, limit=160)


def favorites(canvas, report):
    panel(canvas, 928, 350)
    _session_shares(canvas, report)
    _model_ranking(canvas, report)


def records(canvas, report):
    peak, last = report["peak"], report["latest"]
    left = (
        (text("单日峰值", "Daily peak"), compact(peak["tokens"]), date_label(peak["date"]))
        if peak
        else (text("首次活跃", "First active"), short_date(report["first_date"]), "")
    )
    right = (
        (text("最晚收工", "Latest sign-off"), last["time"], date_label(last["date"]))
        if last
        else (text("最近活跃", "Last active"), short_date(report["last_date"]), "")
    )
    for x, (label, value, foot), icon, color, shade in (
        (296, left, BOLT, GOLD, "4C3552"),
        (785, right, MOON, LILAC, "493977"),
    ):
        offset = -40 if foot else 22
        # A longer English label needs more room between the icon and the date.
        icon_offset = len(label) * 9 + 31 if english() else 116
        date_offset = 170 if english() else 118
        canvas.sprite(x + offset - icon_offset, 1330, icon, 5, COLORS)
        canvas.text(x + offset, 1330, label, 3, INK, "center", weight=1, gap=0 if english() else 2)
        canvas.text(x + date_offset, 1330, foot, 3, DIM, "center", gap=1)
        score(canvas, x, 1404, value, 10, color, 434, shadow=shade, height=10)
    canvas.rect(538, 1310, 4, 135, LINE)
