"""Render a 1080 x 1920 retro thermal-paper AI coding receipt using only the stdlib."""

import hashlib
from bisect import bisect_left
from calendar import isleap
from datetime import date, timedelta
from pathlib import Path

from templates.shell_pixel.canvas import Canvas, score
from templates.shell_pixel.style import compact, date_label, short_date
from token_rewind.accounts import has_history
from token_rewind.awards import award
from token_rewind.contracts import Report
from token_rewind.cost import cost_label
from token_rewind.i18n import text
from token_rewind.insights import (
    cache_hit_ratio,
    habit_tagline,
    safe_model_label,
    token_equivalence,
)

WIDTH, HEIGHT = 1080, 1920

DESK = "111626"
DESK_DOT = "1C243D"
SHADOW = "080B14"
PAPER = "FFF9EC"
BAND = "F3EAD6"
INK = "16222B"
DIM = "556270"
MUTED = "8C8574"
RULE = "C4BBA6"
RED = "D94522"
TEAL = "0F8A73"

# Thermal-ink heatmap shades from quiet paper to charcoal, with red-hot peak.
HEAT = ("DCE3DC", "9BBAB1", "4A8F81", INK)

CAT_STAMP = (
    "..o......o..",
    ".ooo....ooo.",
    ".oooooooooo.",
    "ooowooooowoo",
    "oooboooooboo",
    "oooooppvoooo",
    ".oooooooooo.",
    "..oooooooo..",
)
CAT_COLORS = {"o": INK, "w": PAPER, "b": RED, "p": RED, "v": RED}


def _backdrop(canvas: Canvas) -> None:
    for y in range(24, HEIGHT, 36):
        for x in range(24, WIDTH, 36):
            canvas.rect(x, y, 4, 4, DESK_DOT)


def _paper(canvas: Canvas) -> None:
    left, right = 76, 1004
    top, bottom = 68, 1852
    width = right - left
    tooth = 29
    count = width // tooth
    actual_w = count * tooth
    left = (WIDTH - actual_w) // 2

    # Crisp pixel drop shadow behind the receipt body.
    canvas.rect(left + 12, top + 12, actual_w, bottom - top + 6, SHADOW)
    canvas.rect(left, top, actual_w, bottom - top, PAPER)

    # Top and bottom serrated tear-off teeth.
    for i in range(count):
        tx = left + i * tooth
        for step in range(1, 14):
            span = max(1, tooth - step * 2)
            offset = (tooth - span) // 2
            canvas.rect(tx + offset, top - step, span, 1, PAPER)
            canvas.rect(tx + offset, bottom + step - 1, span, 1, PAPER)


def _dashed(canvas: Canvas, y: int, *, double: bool = False) -> None:
    for x in range(116, 964, 22):
        canvas.rect(x, y, 12, 3, RULE)
        if double:
            canvas.rect(x, y + 7, 12, 3, RULE)


def _header(canvas: Canvas, report: Report, badge) -> None:
    canvas.sprite(222, 134, CAT_STAMP, 4, CAT_COLORS)
    canvas.sprite(858, 134, CAT_STAMP, 4, CAT_COLORS)
    canvas.text(540, 128, "TOKEN REWIND", 6, INK, "center", weight=2, gap=5)
    subtitle = text("AI 编程年度账单 · OFFICIAL RECEIPT", "AI CODING RECEIPT | YEAR IN REVIEW")
    canvas.text(540, 184, subtitle, 2, DIM, "center", gap=2)
    _dashed(canvas, 214, double=True)

    # Order metadata and red pixel title stamp.
    year_line = text(f"年度  {report['year']}", f"YEAR  {report['year']}")
    if has_history(report):
        year_line += text(" · 含历史补录", " +HISTORY")
    canvas.text(118, 256, year_line, 3, INK, weight=1)
    span = (
        f"{short_date(report['first_date'])} - {short_date(report['last_date'])}"
        if report["first_date"]
        else "--.--"
    )
    meta_sub = text(f"统计范围  {span}", f"PERIOD    {span}")
    canvas.text(118, 296, meta_sub, 2, DIM, gap=1)

    # Stamp box on the right for Lv + title.
    stamp = badge.label
    stamp_scale = 3 if canvas.text_width(stamp, 3) <= 340 else 2
    box_w = min(388, max(224, canvas.text_width(stamp, stamp_scale, 1) + 44))
    box_x = 962 - box_w
    canvas.rect(box_x, 232, box_w, 78, RED)
    canvas.rect(box_x + 4, 236, box_w - 8, 70, PAPER)
    canvas.text(
        box_x + box_w // 2,
        257 if badge.milestone else 271,
        stamp,
        stamp_scale,
        RED,
        "center",
        weight=1,
        gap=1,
        limit=box_w - 20,
    )
    if badge.milestone:
        canvas.text(
            box_x + box_w // 2,
            291,
            badge.milestone,
            2,
            DIM,
            "center",
            limit=box_w - 20,
        )
    _dashed(canvas, 328)


def _hero(canvas: Canvas, report: Report) -> None:
    measured = report["tokens"] is not None
    label = (
        text("*** 年度消耗 TOKENS 总计 ***", "*** TOTAL TOKENS CONSUMED ***")
        if measured
        else text("*** 年度主会话总数 ***", "*** TOTAL MAIN SESSIONS ***")
    )
    canvas.text(540, 360, label, 3, DIM, "center", gap=1)
    total = report["tokens"] if measured else report["sessions"]
    number = f"{total:,}" if total < 10**14 else compact(total)
    score(canvas, 540, 434, number, 14, INK, limit=830, shadow="DFD5BE", height=10)

    equiv = token_equivalence(report["tokens"]) if measured else ""
    if equiv:
        canvas.rect(144, 488, 792, 42, BAND)
        canvas.text(540, 509, equiv, 3, TEAL, "center", weight=1, gap=1, limit=760)
    elif not measured:
        canvas.rect(144, 488, 792, 42, BAND)
        msg = text("仅有活动记录，缺少 token 明细", "Activity logged without token counts")
        canvas.text(540, 509, msg, 3, DIM, "center", limit=760)
    _dashed(canvas, 552)


def _items(canvas: Canvas, report: Report) -> None:
    models = [(name, n) for name, n in report["models"].items() if n > 0]
    total = report["tokens"] or 0
    mode = "models"
    if models and total:
        rows = [
            (safe_model_label(name, i, max_len=24), f"{n / total:.0%}", compact(n))
            for i, (name, n) in enumerate(models[:5], 1)
        ]
        extra = len(models) - 5
        head_left = text("模型清单 / ITEM", "MODEL / ITEM")
        head_mid = text("占比", "SHARE")
        head_right = "TOKENS"
    elif report["daily_tokens"] and total:
        mode = "days"
        top_days = sorted(
            ((d, n) for d, n in report["daily_tokens"].items() if n > 0),
            key=lambda kv: (-kv[1], kv[0]),
        )
        rows = [
            (date_label(d), f"{n / total:.0%}", compact(n))
            for d, n in top_days[:5]
        ]
        extra = max(0, len(top_days) - 5)
        head_left = text("高峰日期 / TOP DAYS", "TOP USAGE DAYS")
        head_mid = text("占比", "SHARE")
        head_right = "TOKENS"
    else:
        mode = "agents"
        agents = [s for s in report["sources"] if s["sessions"]]
        sess_total = report["sessions"] or 1
        rows = [
            (s["name"], f"{s['sessions'] / sess_total:.0%}", f"{s['sessions']:,}")
            for s in agents[:5]
        ]
        extra = max(0, len(agents) - 5)
        head_left = text("助手清单 / AGENT", "ASSISTANT / ITEM")
        head_mid = text("占比", "SHARE")
        head_right = text("会话", "SESSIONS")

    canvas.text(118, 582, head_left, 3, DIM, weight=1)
    canvas.text(725, 582, head_mid, 3, DIM, "right", weight=1)
    canvas.text(962, 582, head_right, 3, DIM, "right", weight=1)
    canvas.rect(118, 606, 844, 3, INK)

    if not rows:
        canvas.text(
            540,
            735,
            text("暂无可归属明细", "No itemized usage available"),
            3,
            MUTED,
            "center",
        )
    else:
        for i, (name, share, qty) in enumerate(rows):
            y = 640 + i * 48
            tag = f"{i + 1:02d}  {name}"
            canvas.text(118, y, tag, 3, INK, weight=1 if i == 0 else 0, limit=480)
            # Subtle thermal receipt dots between item and share.
            name_w = min(480, canvas.text_width(tag, 3))
            dot_start = 138 + name_w
            if dot_start + 24 < 626:
                for dx in range(dot_start, 624, 14):
                    canvas.rect(dx, y + 6, 4, 4, RULE)
            canvas.text(725, y, share, 3, DIM, "right")
            canvas.text(962, y, qty, 3, RED if i == 0 else INK, "right", weight=1)
        if extra > 0:
            more = (
                text(f"+ 其余 {extra} 个模型未展开", f"+ {extra} more models")
                if mode == "models"
                else text(f"+ 其余 {extra} 项", f"+ {extra} more entries")
            )
            canvas.text(118, 886, more, 2, MUTED, gap=1)
    _dashed(canvas, 918)


def _summary_and_total(canvas: Canvas, report: Report) -> None:
    # Row 1: Cache hit rate (highlight savings!) or subagent stats.
    ratio = cache_hit_ratio(report)
    if ratio is not None:
        left1 = text("缓存命中率 / CACHE HIT", "PROMPT CACHE HIT")
        right1 = f"{ratio:.1%}  ({compact(report['cached_read'])})"
        color1 = TEAL
    else:
        left1 = text("子会话代理 / SUBAGENTS", "SUBAGENT RUNS")
        right1 = f"{report['subagents']:,}"
        color1 = INK
    canvas.text(118, 954, left1, 3, DIM)
    canvas.text(962, 954, right1, 3, color1, "right", weight=1, limit=380)

    # Row 2: Top agents breakdown.
    sources = [s for s in report["sources"] if s["sessions"]]
    if sources:
        total_s = report["sessions"] or 1
        parts = [f"{s['name']} {s['sessions'] / total_s:.0%}" for s in sources[:2]]
        if len(sources) > 2:
            rest = sum(s["sessions"] for s in sources[2:])
            parts.append(f"{text('其他', 'Others')} {rest / total_s:.0%}")
        agent_val = text(" · ", " | ").join(parts)
    else:
        agent_val = text("无本机会话", "No local sessions")
    canvas.text(118, 998, text("常用助手", "AGENTS"), 3, DIM)
    canvas.text(962, 998, agent_val, 3, INK, "right", limit=620)

    # Row 3: Sessions & models count.
    sess_val = text(
        f"{report['sessions']:,} 主会话 · {report['subagents']:,} 子会话 · {report['model_count']} 模型",
        f"{report['sessions']:,} sessions | {report['subagents']:,} subagents | {report['model_count']} models",
    )
    canvas.text(118, 1042, text("会话规模", "ACTIVITY"), 3, DIM)
    canvas.text(962, 1042, sess_val, 3, INK, "right", limit=640)

    # Highlighted Grand Total API box.
    canvas.rect(118, 1082, 844, 122, INK)
    canvas.rect(122, 1086, 836, 114, BAND)
    est_label = (
        text("本机 API 等值合计", "EST. LOCAL API TOTAL")
        if has_history(report)
        else text("API 等值合计", "EST. API TOTAL")
    )
    canvas.text(146, 1124, est_label, 3, INK, weight=1)
    canvas.text(
        146,
        1164,
        text("按公开 API 档位估算 · 非真实账单", "Catalog API equivalent | Not a bill"),
        2,
        DIM,
        gap=1,
    )
    estimate = cost_label(report)
    if estimate:
        value, _ = estimate
        scale = min(6, max(3, 360 // max(1, canvas.text_width(value))))
        canvas.text(934, 1142, value, scale, RED, "right", weight=2, limit=370)
    else:
        canvas.text(934, 1142, text("暂无估价", "N/A"), 4, MUTED, "right", weight=1)
    _dashed(canvas, 1232)


def _mini_heatmap(canvas: Canvas, report: Report, top: int) -> None:
    first = date(report["year"], 1, 1)
    count = 365 + int(isleap(first.year))
    days = report["daily_tokens"] if report["tokens"] else dict.fromkeys(report["active_dates"], 1)
    ranked = sorted(n for n in days.values() if n > 0)
    peak = report["peak"]["date"] if report["peak"] and report["tokens"] else None
    columns = (count - 1 + first.weekday()) // 7 + 1
    left, width = 118, 844
    edges = [left + round(width * i / columns) for i in range(columns + 1)]
    for i in range(count):
        day = first + timedelta(days=i)
        week, row = divmod(i + first.weekday(), 7)
        key = day.isoformat()
        n = days.get(key, 0)
        if key == peak:
            color = RED
        elif not n:
            color = "EAE1CD"
        elif ranked[0] == ranked[-1]:
            color = TEAL
        else:
            color = HEAT[4 * bisect_left(ranked, n) // len(ranked)]
        canvas.rect(edges[week], top + row * 15, max(4, edges[week + 1] - edges[week] - 2), 12, color)


def _vitals_and_heatmap(canvas: Canvas, report: Report) -> None:
    days_used = (
        sum(n > 0 for n in report["daily_tokens"].values())
        if has_history(report)
        else report["active_days"]
    )
    streak = report.get("usage_streak") if has_history(report) else report["longest_streak"]
    peak = report["peak"]
    last = report["latest"]
    stats = [
        (text("活跃天数", "DAYS"), f"{days_used:,}"),
        (text("最长连击", "STREAK"), f"{streak or 0}" + text("天", "d")),
        (
            text("单日峰值", "PEAK"),
            compact(peak["tokens"]) if peak else "--",
        ),
        (
            text("最晚收工", "LATEST"),
            last["time"] if last else "--:--",
        ),
    ]
    for i, (label, val) in enumerate(stats):
        cx = 224 + i * 211
        if i:
            canvas.rect(cx - 106, 1262, 3, 86, RULE)
        canvas.text(cx, 1278, label, 2, DIM, "center", gap=1)
        canvas.text(cx, 1324, val, 4, RED if i == 2 and peak else INK, "center", weight=2, limit=188)

    canvas.text(118, 1384, text("全年热力图", "YEARLY HEATMAP"), 2, DIM, weight=1, gap=1)
    if peak:
        peak_note = text(f"红格 = 峰值 {date_label(peak['date'])}", f"RED = PEAK {date_label(peak['date'])}")
        canvas.text(962, 1384, peak_note, 2, RED, "right", gap=1)
    _mini_heatmap(canvas, report, 1412)
    _dashed(canvas, 1546)


def _barcode(canvas: Canvas, report: Report, badge) -> None:
    quote = f'"{habit_tagline(badge)}"'
    canvas.text(540, 1584, quote, 3, INK, "center", weight=1, limit=820)

    # Deterministic pixel barcode seeded strictly from aggregate counts.
    seed = f"token-rewind:{report['year']}:{report['tokens']}:{report['sessions']}:{badge.level}"
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    bits = "".join(f"{b:08b}" for b in digest)
    bars = "101" + bits[:118] + "101"
    bar_w = 5
    start_x = (WIDTH - len(bars) * bar_w) // 2
    for i, bit in enumerate(bars):
        if bit == "1":
            guard = i < 3 or i >= len(bars) - 3 or 58 <= i <= 62
            canvas.rect(start_x + i * bar_w, 1624, bar_w, 108 if guard else 96, INK)

    serial = f"TR-{report['year']}-{report['tokens'] or 0}"
    if badge.level:
        serial += f"-LV{badge.level}"
    canvas.text(540, 1756, serial, 2, DIM, "center", gap=4)
    footer = "github.com/toszyrt/token-rewind  |  $ exit 0"
    canvas.text(540, 1802, footer, 2, MUTED, "center", gap=1)


def render(report: Report, output: Path) -> None:
    canvas = Canvas(WIDTH, HEIGHT, DESK)
    badge = award(report)
    _backdrop(canvas)
    _paper(canvas)
    _header(canvas, report, badge)
    _hero(canvas, report)
    _items(canvas, report)
    _summary_and_total(canvas, report)
    _vitals_and_heatmap(canvas, report)
    _barcode(canvas, report, badge)
    canvas.save(output)
