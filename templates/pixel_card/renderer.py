"""Render a 1280 x 720 widescreen 16:9 pixel card for X, GitHub READMEs, and blogs."""

from pathlib import Path

from templates.shell_pixel.canvas import Canvas, score
from templates.shell_pixel.rhythm import DAYS_EN, WEEKDAYS, calendar_cells
from templates.shell_pixel.style import (
    BG,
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
    MONTHS,
    MOON,
    MUTED,
    PANEL,
    PINK,
    STAR,
    compact,
    date_label,
    short_date,
)
from token_rewind.accounts import has_history
from token_rewind.awards import award
from token_rewind.contracts import Report
from token_rewind.cost import cost_label
from token_rewind.i18n import english, text
from token_rewind.insights import (
    cache_hit_ratio,
    habit_kind,
    habit_tagline,
    safe_model_label,
    token_equivalence,
)

WIDTH, HEIGHT = 1280, 720

CAT = (
    "..oo........oo..",
    ".oOOo......oOOo.",
    ".oOpo......opOo.",
    ".oOOooooooooOOo.",
    ".oOOOdOOOOdOOOo.",
    "oOOOdOOOOOOdOOOo",
    "oOOwwOOOOOOwwOOo",
    "oOOwbOOppOOwbOOo",
    "oOOOOOOkkOOOOOOo",
    "oOOdOOOOOOOOdOOo",
    ".oOOOOOOOOOOOOo.",
    "..oOOdOOOOdOOo..",
    "..oOOOOOOOOOOo..",
    "...oooooooooo...",
)
CAT_PALETTE = {
    "o": "4A251B",
    "O": "F49A3E",
    "d": "C96824",
    "p": PINK,
    "w": INK,
    "b": "161D3E",
    "k": "5D2E20",
}
CROWN = (
    "y...y...y",
    "yy.yyy.yy",
    "yyyyyyyyy",
    "yryyyyryy",
    "ooooooooo",
)
SUN = (
    "..y..",
    "y.y.y",
    ".yyy.",
    "y.y.y",
    "..y..",
)
MINI_PAW = (
    ".x.x.",
    "x...x",
    ".xxx.",
    ".xxx.",
)


def _box(canvas: Canvas, x: int, y: int, w: int, h: int, edge: str = LINE, fill: str = PANEL):
    canvas.rect(x + 6, y, w - 12, h, edge)
    canvas.rect(x, y + 6, w, h - 12, edge)
    canvas.rect(x + 9, y + 4, w - 18, h - 8, fill)
    canvas.rect(x + 4, y + 9, w - 8, h - 18, fill)


def _topbar(canvas: Canvas, report: Report, badge) -> None:
    canvas.rect(0, 0, WIDTH, 44, "1B2147")
    canvas.rect(0, 42, WIDTH, 3, "3C4678")
    for x, color in zip((38, 68, 98), (PINK, GOLD, MINT)):
        canvas.rect(x - 8, 16, 16, 10, color)
        canvas.rect(x - 5, 13, 10, 16, color)
    cmd = f"~/token-rewind --year {report['year']}"
    if has_history(report):
        cmd += " +history" if english() else " +历史补录"
    canvas.text(132, 22, cmd, 2, DIM, gap=1, limit=660)
    if badge.milestone:
        canvas.text(1196, 22, badge.milestone, 2, GOLD, "right", weight=1, gap=1)
    canvas.text(1248, 22, ">_", 3, MINT, "right", weight=1)


def _avatar_and_header(canvas: Canvas, report: Report, badge) -> None:
    # Stepped avatar tile with dynamic pixel cat + level/habit accessories.
    _box(canvas, 36, 60, 96, 96, "514580", "1C1B40")
    cat_y = 114 if (badge.level and badge.level >= 8) else 108
    canvas.sprite(84, cat_y, CAT, 4, CAT_PALETTE)
    if badge.level and badge.level >= 8:
        canvas.sprite(84, 77, CROWN, 3, {"y": GOLD, "r": PINK, "o": "BB693A"})
    kind = habit_kind(badge)
    if kind == "night_owl":
        canvas.sprite(116, 76, MOON, 2, COLORS)
    elif kind == "early_bird":
        canvas.sprite(116, 76, SUN, 3, {"y": GOLD})
    elif kind == "multitasker":
        canvas.sprite(52, 75, MINI_PAW, 2, {"x": MINT})
        canvas.sprite(116, 75, MINI_PAW, 2, {"x": LILAC})
    elif kind in ("streak", "marathoner"):
        canvas.sprite(116, 76, BOLT, 2, COLORS)
    else:
        canvas.sprite(115, 76, STAR, 3, COLORS)

    # Title + level badge + tagline.
    heading = (
        f"{report['year']} AI REWIND" if english() else f"{report['year']} AI 编程年报"
    )
    canvas.text(152, 86, heading, 5, INK, weight=2, gap=3, limit=760)
    x = 152
    if badge.level:
        lv = f"Lv.{badge.level}"
        pill_w = canvas.text_width(lv, 3) + 20
        canvas.rect(x, 120, pill_w, 32, LILAC)
        canvas.text(x + pill_w // 2, 136, lv, 3, BG, "center", weight=1)
        x += pill_w + 14
    title_w = canvas.text_width(badge.title, 3, 1)
    canvas.text(x, 136, badge.title, 3, GOLD, weight=1, gap=1)
    x += title_w + 14
    if x < 910:
        canvas.text(x, 136, f"| {habit_tagline(badge)}", 2, DIM, gap=0, limit=948 - x)

    # Right-side API estimate tile.
    _box(canvas, 958, 60, 286, 96, "685034", "241E30")
    cap = (
        text("本机 API 估价", "LOCAL API EST.")
        if has_history(report)
        else text("API 等值估价", "EST. API COST")
    )
    canvas.text(1101, 84, cap, 2, DIM, "center", gap=1)
    estimate = cost_label(report)
    if estimate:
        value, _ = estimate
        scale = min(4, max(2, 256 // max(1, canvas.text_width(value))))
        canvas.text(1101, 124, value, scale, GOLD, "center", weight=2, limit=256)
    else:
        canvas.text(1101, 124, text("暂无估价", "Unavailable"), 3, MUTED, "center")


def _left_column(canvas: Canvas, report: Report) -> None:
    # Panel 1: Total tokens + 4 compact KPI counters.
    _box(canvas, 36, 172, 540, 186)
    measured = report["tokens"] is not None
    label = text("累计 TOKENS", "TOTAL TOKENS") if measured else text("主会话总数", "MAIN SESSIONS")
    canvas.text(62, 196, label, 2, DIM, weight=1, gap=1)
    equiv = token_equivalence(report["tokens"]) if measured else ""
    if equiv:
        canvas.text(552, 196, equiv, 2, MINT, "right", gap=0, limit=300)

    total = report["tokens"] if measured else report["sessions"]
    number = f"{total:,}" if total < 10**14 else compact(total)
    score(canvas, 306, 246, number, 11, MINT, limit=496, shadow="167C75", height=8)

    days_used = (
        sum(n > 0 for n in report["daily_tokens"].values())
        if has_history(report)
        else report["active_days"]
    )
    streak = report.get("usage_streak") if has_history(report) else report["longest_streak"]
    ratio = cache_hit_ratio(report)
    fourth = (
        (f"{ratio:.0%}", text("缓存命中", "Cache hit"))
        if ratio is not None
        else (f"{report['subagents']:,}", text("子会话", "Subagents"))
    )
    kpis = [
        (f"{report['sessions']:,}", text("主会话", "Sessions")),
        (f"{days_used:,}", text("活跃天数", "Days")),
        (f"{streak or 0}", text("最长连击", "Streak")),
        fourth,
    ]
    canvas.rect(58, 286, 496, 2, LINE)
    for i, (val, cap) in enumerate(kpis):
        cx = 104 + i * 134
        if i:
            canvas.rect(cx - 67, 298, 2, 46, LINE)
        canvas.text(cx, 308, val, 3, INK, "center", weight=1, limit=120)
        canvas.text(cx, 338, cap, 2, DIM, "center", limit=120)

    # Panel 2: Agents mix + Top 3 models + Peak / Latest sign-off.
    _box(canvas, 36, 374, 540, 294)
    sources = [s for s in report["sources"] if s["sessions"]]
    usage_mode = not sources and has_history(report)
    if usage_mode:
        sources = sorted([s for s in report["sources"] if s["tokens"]], key=lambda s: -s["tokens"])
    canvas.sprite(66, 400, HEART, 3, COLORS)
    canvas.text(
        88,
        400,
        text("用量来源", "Sources") if usage_mode else text("常用助手", "Agents"),
        2,
        INK,
        weight=1,
        gap=1,
    )
    if sources:
        field = "tokens" if usage_mode else "sessions"
        denom = report[field] or 1
        groups = [(s["name"], s[field]) for s in sources[:3]]
        if len(sources) > 3:
            groups[-1] = (text("其他", "Others"), sum(s[field] for s in sources[2:]))
        colors = (MINT, LILAC, GOLD)
        labels = [f"{name} {n / denom:.0%}" for name, n in groups]
        if sum(canvas.text_width(s, 2) for s in labels) + 12 * (len(labels) - 1) > 365:
            # Compact long multi-word agent names so labels stay crisp at 2x scale.
            labels = [
                f"{name.split()[0]} {n / denom:.0%}" for name, n in groups
            ]
        rx = 552
        for i in reversed(range(len(labels))):
            w = canvas.text_width(labels[i], 2)
            canvas.text(rx, 400, labels[i], 2, colors[i], "right", weight=1, limit=160)
            rx -= min(160, w) + 12
        start = acc = 0
        for i, (_, n) in enumerate(groups):
            acc += n
            end = round(36 * acc / denom)
            for j in range(start, end):
                canvas.rect(58 + j * 14, 422, 11, 10, colors[i])
            start = end
    else:
        canvas.text(552, 400, text("无主会话记录", "No sessions"), 2, MUTED, "right")

    # Top 3 models (or top days when daily-only).
    canvas.sprite(66, 460, CHIP, 3, COLORS)
    models = [(name, n) for name, n in report["models"].items() if n > 0][:3]
    if not models and has_history(report):
        items = [
            (date_label(d), n)
            for d, n in sorted(report["daily_tokens"].items(), key=lambda kv: (-kv[1], kv[0]))
            if n
        ][:3]
        heading = text("高峰日期", "Top days")
    else:
        items = [(safe_model_label(name, i, max_len=19), n) for i, (name, n) in enumerate(models, 1)]
        heading = text("模型 TOP 3", "Top models") if models else text("模型用量", "Models")
    canvas.text(88, 460, heading, 2, INK, weight=1, gap=1)
    canvas.text(552, 460, "TOKENS", 2, DIM, "right", gap=1)
    if not items:
        canvas.text(306, 526, text("暂无可归属模型", "No model usage"), 2, MUTED, "center")
    else:
        for i, (name, count) in enumerate(items):
            y = 496 + i * 34
            color = (GOLD, MINT, LILAC)[i]
            canvas.text(58, y, name, 2, INK, limit=252)
            filled = max(1, round(10 * count / items[0][1]))
            for j in range(10):
                canvas.rect(322 + j * 14, y - 6, 11, 12, color if j < filled else LINE)
            canvas.text(552, y, compact(count), 2, color, "right", weight=1, limit=92)

    # Bottom micro-records: Peak day & Latest sign-off.
    canvas.rect(58, 594, 496, 2, LINE)
    peak, last = report["peak"], report["latest"]
    canvas.sprite(68, 628, BOLT, 3, COLORS)
    peak_val = (
        f"{compact(peak['tokens'])}  ({date_label(peak['date'])})"
        if peak
        else short_date(report["first_date"])
    )
    canvas.text(88, 616, text("单日峰值", "Daily peak"), 2, DIM)
    canvas.text(88, 642, peak_val, 2, GOLD, weight=1, limit=210)

    canvas.rect(314, 608, 2, 46, LINE)
    canvas.sprite(336, 628, MOON, 3, COLORS)
    last_val = (
        f"{last['time']}  ({date_label(last['date'])})"
        if last
        else short_date(report["last_date"])
    )
    canvas.text(358, 616, text("最晚收工", "Latest sign-off"), 2, DIM)
    canvas.text(358, 642, last_val, 2, LILAC, weight=1, limit=200)


def _right_column(canvas: Canvas, report: Report) -> None:
    # Panel 1: Full-year calendar heatmap.
    _box(canvas, 596, 172, 648, 214)
    canvas.text(622, 198, text("全年热力图", "YEARLY HEATMAP"), 2, INK, weight=1, gap=1)
    if report["peak"] and report["tokens"]:
        note = text(
            f"金格 = 峰值 {date_label(report['peak']['date'])}",
            f"GOLD = PEAK {date_label(report['peak']['date'])}",
        )
        canvas.text(1218, 198, note, 2, GOLD, "right", gap=1)
    cells = list(calendar_cells(report))
    columns = cells[-1][1] + 1
    left, width = 620, 600
    edges = [left + round(width * i / columns) for i in range(columns + 1)]
    top = 248
    for day, week, row, color in cells:
        x = edges[week]
        if day.day == 1:
            m = MONTHS[day.month - 1] if english() else f"{day.month}月"
            canvas.text(x, top - 20, m, 1, DIM)
        canvas.rect(x, top + row * 17, max(4, edges[week + 1] - x - 2), 14, color)

    # Panel 2: Hourly + Weekday distributions.
    _box(canvas, 596, 402, 648, 266)
    hours, weekdays = report["hourly_tokens"], report["weekday_tokens"]
    if not weekdays or not max(weekdays):
        msg = (
            text("仅包含活动记录，暂无分时与星期分布", "Activity only — no hourly or weekday split")
            if report["tokens"] is None
            else text("暂无分时与星期分布", "No hourly or weekday breakdown")
        )
        canvas.text(920, 535, msg, 2, DIM, "center", limit=580)
        return

    # Hourly bars (left half of rhythm panel).
    if hours and max(hours):
        peak_h = hours.index(max(hours))
        _mini_bars(
            canvas,
            hours,
            text("分时用量", "By hour"),
            text("高峰", "Peak") + f" {peak_h:02}:00",
            622,
            296,
            618,
            136,
            weekly=False,
        )
    else:
        share = sum(weekdays[5:]) / sum(weekdays)
        canvas.text(622, 434, text("工作日 vs 周末", "Mon-Fri vs Weekend"), 2, INK, weight=1)
        split = round(20 * (1 - share))
        for i in range(20):
            canvas.rect(622 + i * 15, 514, 11, 36, MINT if i < split else LILAC)
        canvas.text(622, 578, f"{100 - round(100 * share)}%", 3, MINT, weight=1)
        canvas.text(918, 578, f"{round(100 * share)}%", 3, LILAC, "right", weight=1)

    # Weekday bars (right half of rhythm panel).
    best_day = weekdays.index(max(weekdays))
    _mini_bars(
        canvas,
        weekdays,
        text("一周用量", "By weekday"),
        text(f"周{WEEKDAYS[best_day]}最多", f"Peak {DAYS_EN[best_day]}"),
        946,
        272,
        618,
        136,
        weekly=True,
    )


def _mini_bars(
    canvas: Canvas,
    values: list[int],
    title: str,
    peak_label: str,
    x: int,
    width: int,
    bottom: int,
    height: int,
    *,
    weekly: bool,
) -> None:
    top = bottom - height
    canvas.text(x, top - 44, title, 2, INK, weight=1)
    canvas.text(x + width, top - 44, peak_label, 2, GOLD, "right", limit=width - 100)
    peak = max(values, default=0) or 1
    gap = 4
    edges = [x + round(i * (width + gap) / len(values)) for i in range(len(values) + 1)]
    for i, value in enumerate(values):
        accent = (i >= 5) if weekly else (i < 6 or i >= 18)
        color = GOLD if value == peak else LILAC if accent else MINT
        filled = max(1, round(value / peak * 8)) if value else 0
        for j in range(8):
            dy = round((j + 1) * height / 8)
            canvas.rect(
                edges[i],
                bottom - dy,
                max(2, edges[i + 1] - edges[i] - gap),
                max(2, dy - round(j * height / 8) - 2),
                color if j < filled else "1B2444",
            )
    if weekly:
        labels = [d[:2] for d in DAYS_EN] if english() else WEEKDAYS
        for i, name in enumerate(labels):
            canvas.text((edges[i] + edges[i + 1] - gap) // 2, bottom + 22, name, 2, DIM, "center")
    else:
        for h in (0, 6, 12, 18, 24):
            canvas.text(x + round(h * width / 24), bottom + 22, f"{h:02}", 2, DIM, "center")


def _footer(canvas: Canvas) -> None:
    canvas.text(40, 694, "github.com/toszyrt/token-rewind", 2, DIM, gap=1)
    canvas.text(
        1240,
        694,
        text("纯 Python 零依赖 · 本地统计不上传", "Pure Python | Zero deps | 100% local"),
        2,
        MUTED,
        "right",
        gap=1,
    )


def render(report: Report, output: Path) -> None:
    canvas = Canvas(WIDTH, HEIGHT, BG)
    badge = award(report)
    _topbar(canvas, report, badge)
    _avatar_and_header(canvas, report, badge)
    _left_column(canvas, report)
    _right_column(canvas, report)
    _footer(canvas)
    canvas.save(output)
