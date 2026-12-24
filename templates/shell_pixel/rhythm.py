"""A Monday-first calendar heatmap and two usage distributions."""

from bisect import bisect_left
from calendar import isleap
from datetime import date, timedelta

from token_rewind.accounts import has_history
from token_rewind.i18n import english, text

from .style import DIM, GOLD, INK, LILAC, MINT, MONTHS, date_label

WEEKDAYS = "一二三四五六日"
DAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


# Rank positive days within the report. Outliers do not wash out ordinary days.
HEAT = ("20516A", "197F84", "29B59D", MINT)


def calendar_cells(report):
    first = date(report["year"], 1, 1)
    count = 365 + int(isleap(first.year))
    days = report["daily_tokens"] if report["tokens"] else dict.fromkeys(report["active_dates"], 1)
    ranked = sorted(n for n in days.values() if n > 0)
    peak = report["peak"]["date"] if report["peak"] and report["tokens"] else None
    for i in range(count):
        day = first + timedelta(days=i)
        week, row = divmod(i + first.weekday(), 7)
        key = day.isoformat()
        n = days.get(key, 0)
        if key == peak:
            color = GOLD
        elif not n:
            color = "1D264A"
        elif ranked[0] == ranked[-1]:
            color = MINT
        else:
            color = HEAT[4 * bisect_left(ranked, n) // len(ranked)]
        yield day, week, row, color


def _calendar(canvas, report, top):
    cells = list(calendar_cells(report))
    columns = cells[-1][1] + 1  # A leap year starting on Sunday spans 54 calendar weeks.
    edges = [62 + round(959 * i / columns) for i in range(columns + 1)]
    for day, week, row, color in cells:
        x = edges[week]
        if day.day == 1:
            name = MONTHS[day.month - 1] if english() else f"{day.month}月"
            canvas.text(x, top - 23, name, 2, DIM, gap=1)
        canvas.rect(x, top + row * 16, edges[week + 1] - x - 3, 13, color)


def _distribution(canvas, values, title, best, x, width, bottom, height, *, weekly=False):
    peak = max(values, default=0) or 1
    top = bottom - height
    canvas.text(x, top - 42, title, 3, INK, weight=1)
    canvas.text(x + width, top - 42, best, 3, GOLD, "right", limit=width - 138)
    # Round each boundary independently so 24 hours and 7 days span the same width.
    gap = 5
    edges = [x + round(i * (width + gap) / len(values)) for i in range(len(values) + 1)]
    for i, value in enumerate(values):
        accent = (i >= 5) if weekly else (i < 6 or i >= 18)
        color = GOLD if value == peak else LILAC if accent else MINT
        filled = max(1, round(value / peak * 9)) if value else 0
        for j in range(9):
            dy = round((j + 1) * height / 9)
            canvas.rect(
                edges[i],
                bottom - dy,
                edges[i + 1] - edges[i] - gap,
                dy - round(j * height / 9) - 2,
                color if j < filled else "1B2444",
            )
    if weekly:
        labels = [day[:2] for day in DAYS_EN] if english() else WEEKDAYS
        for i, name in enumerate(labels):
            canvas.text((edges[i] + edges[i + 1] - gap) // 2, bottom + 30, name, 3, DIM, "center")
    else:
        for hour in (0, 6, 12, 18, 24):
            canvas.text(x + round(hour * width / 24), bottom + 30, f"{hour:02}", 3, DIM, "center")


def draw(canvas, report, *, bottom):
    """Leave more space for the charts when the sponsor slot is unused."""
    extra = bottom - 1738
    hours, weekdays = report["hourly_tokens"], report["weekday_tokens"]
    _calendar(canvas, report, 1408 + extra // 4)
    if not weekdays or not max(weekdays):
        span = report["streak_dates"]
        if span:
            title = text("连续活跃最长的一段", "Longest streak")
            line = f"{title}   {date_label(span[0])} - {date_label(span[1])}"
            canvas.text(540, 1580 + extra // 2, line, 3, INK, "center")
        note = (
            text("只有活动记录，缺少可核实的用量", "Activity logged, no token counts available")
            if report["tokens"] is None
            else text("没有可显示的分时用量", "No hourly usage data")
        )
        canvas.text(540, 1650 + extra // 2, note, 3, DIM, "center")
        return
    day = weekdays.index(max(weekdays))
    height = 93 + extra // 2
    width = 448
    if hours and max(hours):
        hour = hours.index(max(hours))
        peak = text("高峰", "Peak") + f" {hour:02}:00"
        label = (
            text("本机分时", "Local hour") if has_history(report) else text("分时用量", "By hour")
        )
        _distribution(canvas, hours, label, peak, 62, width, bottom - 50, height)
    else:
        # Daily-only history still supports a split by weekday and weekend.
        share = sum(weekdays[5:]) / sum(weekdays)
        split = round(24 * (1 - share))
        y = bottom - 50 - height
        canvas.text(62, y - 42, text("工作日", "Mon-Fri"), 3, INK, weight=1)
        canvas.text(510, y - 42, text("周末", "Weekend"), 3, INK, "right", weight=1)
        for i in range(24):
            left = round(i * (width + 4) / 24)
            right = round((i + 1) * (width + 4) / 24)
            canvas.rect(
                62 + left,
                y + height // 3,
                right - left - 4,
                height // 3,
                MINT if i < split else LILAC,
            )
        canvas.text(62, bottom - 36, f"{100 - round(100 * share)}%", 4, MINT, weight=1)
        canvas.text(510, bottom - 36, f"{round(100 * share)}%", 4, LILAC, "right", weight=1)
    best = text(f"周{WEEKDAYS[day]}最多", f"Peak {DAYS_EN[day]}")
    _distribution(
        canvas,
        weekdays,
        text("一周用量", "By weekday"),
        best,
        570,
        width,
        bottom - 50,
        height,
        weekly=True,
    )
