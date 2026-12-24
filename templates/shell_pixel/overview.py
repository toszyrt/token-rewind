"""Totals, session mix, model ranking and personal records."""

import re

from token_rewind.accounts import has_history
from token_rewind.cost import cost_label
from token_rewind.i18n import english, text

from .canvas import score
from .style import (
    BG,
    BOLT,
    CHIP,
    COLORS,
    CUP,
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


def _tile(canvas, x, width, edge, fill):
    # Independent stepped tiles leave a dark gutter below the illustration.
    for inset, color in ((0, edge), (4, fill)):
        left = x + inset
        top = 536 + inset
        w = width - inset * 2
        h = 130 - inset * 2
        canvas.rect(left + 8, top, w - 16, h, color)
        canvas.rect(left, top + 8, w, h - 16, color)


def _caption(canvas, center, label, icon):
    half = (canvas.text_width(label, 3) + 48) // 2
    canvas.sprite(center - half + 16, 564, icon, 3, dict(COLORS, o="BB693A"))
    canvas.text(center - half + 46, 564, label, 3, DIM, weight=1)


def _amount(canvas, value):
    if value is None:
        canvas.text(785, 618, text("暂无估价", "Unavailable"), 4, DIM, "center", weight=1)
        return
    width = 452
    scale = min(6, width // canvas.text_width(value))
    if scale < 4 and "–" in value:
        # Long ranges keep both bounds rather than squeezing the full range into tiny text.
        low, high = value.split("–", 1)
        for y, label in ((606, low + "–"), (638, high)):
            canvas.text(785, y, label, 3, GOLD, "center", weight=1, limit=width)
    else:
        gap = 2 if canvas.text_width(value, scale, 2) <= width else 0
        canvas.text(
            785,
            616,
            value,
            max(1, scale),
            GOLD,
            "center",
            weight=min(3, scale // 2),
            gap=gap,
            limit=width,
        )


def highlights(canvas, report, badge):
    """Pair the title and level with a separate tile for the API estimate."""
    _tile(canvas, 52, 468, "514580", "1C1B40")
    _tile(canvas, 542, 486, "685034", "241E30")
    _caption(canvas, 286, text("年度称号", "Yearly title"), CUP)
    _caption(
        canvas,
        785,
        text("本机 API 估价", "Local API est.")
        if has_history(report)
        else text("API 估价", "Est. API cost"),
        COIN,
    )
    mark = f"Lv.{badge.level}" if badge.level else ""
    gap = 18 if mark else 0
    tag_width = canvas.text_width(mark, 4) + 28 if mark else 0
    title_scale = max(1, min(5, (428 - tag_width - gap) // canvas.text_width(badge.title)))
    title_width = canvas.text_width(badge.title, title_scale)
    x = 286 - (tag_width + gap + title_width) // 2
    if mark:
        canvas.rect(x, 598, tag_width, 42, LILAC)
        canvas.rect(x + 5, 593, tag_width - 10, 52, LILAC)
        canvas.text(x + tag_width // 2, 619, mark, 4, BG, "center", weight=1)
    canvas.text(x + tag_width + gap, 619, badge.title, title_scale, INK, weight=2)
    estimate = cost_label(report)
    _amount(canvas, estimate[0] if estimate else None)


def totals(canvas, report):
    measured = report["tokens"] is not None
    title = text("累计 TOKENS", "TOTAL TOKENS") if measured else text("主会话总数", "SESSIONS")
    canvas.text(540, 695, title, 3, DIM, "center", 1, 2 if english() else 3)
    for x in (260, 695):
        canvas.rect(x, 693, 126, 4, LINE)
    for x in (390, 690):
        canvas.sprite(x, 695, STAR, 4, COLORS)
    total = report["tokens"] if measured else report["sessions"]
    number = f"{total:,}" if total < 10**14 else compact(total)
    score(canvas, 540, 755, number, 17, MINT, limit=966, shadow="167C75", height=10)
    values = [
        (report["sessions"], text("主会话", "Sessions"))
        if measured
        else (report["active_agents"], text("助手数", "Agents")),
        (report["subagents"], text("子会话", "Subagents")),
        (report["model_count"] or "--", text("模型数", "Models")),
        (report["active_days"], text("活跃天数", "Days used")),
        (report["longest_streak"], text("连续天数", "Streak")),
    ]
    if has_history(report):
        local = report["sessions"] or report["subagents"]
        values = [
            (report["sessions"] if local else "--", text("本机会话", "Sessions")),
            (report["subagents"] if local else "--", text("子会话", "Subagents")),
            (report["model_count"] or "--", text("本机模型", "Models")),
            (sum(n > 0 for n in report["daily_tokens"].values()), text("用量天数", "Days used")),
            (report["usage_streak"], text("连续天数", "Streak")),
        ]
        if not local:
            values[:3] = [
                (sum(bool(s["tokens"]) for s in report["sources"]), text("用量来源", "Sources")),
                (
                    short_date(min(d for d, n in report["daily_tokens"].items() if n)),
                    text("首次用量", "First use"),
                ),
                (compact(report["daily_average"]), text("日均用量", "Daily avg")),
            ]
    for i, (value, label) in enumerate(values):
        x = 150 + 195 * i
        if i:
            canvas.rect(x - 99, 817, 4, 94, LINE)
        score(canvas, x, 845, value, 8, INK, 166, shadow="564F69")
        canvas.text(x, 900, label, 3, DIM, "center", gap=1)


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
    usage = not sources and has_history(report)
    if usage:
        sources = sorted([s for s in report["sources"] if s["tokens"]], key=lambda s: -s["tokens"])
    canvas.sprite(103, 972, HEART, 5, COLORS)
    canvas.text(
        144,
        972,
        text("用量来源", "Sources") if usage else text("常用助手", "Agents"),
        3,
        INK,
        weight=1,
        gap=2,
    )
    if not sources:
        canvas.text(990, 972, text("没有主会话记录", "No sessions logged"), 3, DIM, "right")
        return
    field = "tokens" if usage else "sessions"
    total = report[field]
    groups = [(s["name"], s[field]) for s in sources[:3]]
    if len(sources) > 3:
        groups[-1] = (text("其他", "Others"), sum(s[field] for s in sources[2:]))
    colors = (MINT, LILAC, GOLD)
    if len(groups) <= 2 and not usage:
        labels = [f"{name} {n} ({n / total:.0%})" for name, n in groups]
    else:
        labels = [f"{name} {n / total:.0%}" for name, n in groups]
    widths = [canvas.text_width(label, 3) for label in labels]
    available = 665 - (len(groups) - 1) * 16
    x = 994
    for i in reversed(range(len(groups))):
        limit = max(1, round(available * widths[i] / sum(widths)))
        canvas.text(x, 972, labels[i], 3, colors[i], "right", 1, limit=limit)
        x -= limit + 16
    start = count = 0
    for i, (_, n) in enumerate(groups):
        count += n
        end = round(48 * count / total)
        for j in range(start, end):
            canvas.rect(86 + 19 * j, 998, 16, 12, colors[i])
        start = end


def _ranking(canvas, report):
    canvas.sprite(103, 1040, CHIP, 5, COLORS)
    models = [(name, n) for name, n in report["models"].items() if n > 0][:3]
    if not models and has_history(report):
        # Daily exports cannot support a model ranking. Show the busiest dates.
        items = [
            (date_label(d), n)
            for d, n in sorted(report["daily_tokens"].items(), key=lambda pair: (-pair[1], pair[0]))
            if n
        ][:3]
        title = text("高峰日期", "Top days")
    else:
        items = [(_model_label(name, rank), n) for rank, (name, n) in enumerate(models, 1)]
        title = (
            text(f"模型用量 TOP {len(models)}", "Top models")
            if models
            else text("模型用量", "Model usage")
        )
        if has_history(report) and models:
            title = text(f"本机模型 TOP {len(models)}", "Local models")
    canvas.text(144, 1040, title, 3, INK, weight=1, gap=1)
    canvas.text(993, 1040, "TOKENS", 3, DIM, "right", gap=1)
    if not items:
        message = text("未记录可归属模型的用量", "No usage linked to a model")
        canvas.text(540, 1128, message, 3, DIM, "center")
    for i, (name, count) in enumerate(items):
        y = 1084 + i * 44 + (3 - len(items)) * 22
        color = (GOLD, MINT, LILAC)[i]
        canvas.text(86, y, name, 3, INK, limit=416)
        filled = max(1, round(16 * count / items[0][1]))
        for j in range(16):
            canvas.rect(528 + 18 * j, y - 8, 15, 16, color if j < filled else LINE)
        canvas.text(994, y, compact(count), 3, color, "right", 1, 1, limit=160)


def favorites(canvas, report):
    panel(canvas, 934, 270)
    _session_shares(canvas, report)
    _ranking(canvas, report)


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
    if has_history(report) and not last:
        right = (text("最近用量", "Last usage"), short_date(max(report["daily_tokens"])), "")
    for x, (label, value, foot), icon, color, shade in (
        (296, left, BOLT, GOLD, "4C3552"),
        (785, right, MOON, LILAC, "493977"),
    ):
        offset = -40 if foot else 22
        # A longer English label needs more room between the icon and the date.
        icon_offset = len(label) * 9 + 31 if english() else 116
        date_offset = 170 if english() else 118
        canvas.sprite(x + offset - icon_offset, 1252, icon, 5, COLORS)
        canvas.text(x + offset, 1252, label, 3, INK, "center", weight=1, gap=0 if english() else 2)
        canvas.text(x + date_offset, 1252, foot, 3, DIM, "center", gap=1)
        score(canvas, x, 1319, value, 10, color, 434, shadow=shade, height=9)
    canvas.rect(538, 1230, 4, 125, LINE)
