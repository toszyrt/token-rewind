"""A short monthly summary and two usage distributions."""

from token_rewind.i18n import english, text

from .style import DIM, GOLD, INK, LILAC, LINE, MINT, MONTHS, compact, dashes, date_label

WEEKDAYS = "一二三四五六日"
DAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def _monthly(canvas, report, y):
    amounts = report["monthly_tokens"]
    if not amounts:
        return
    if len(amounts) > 3:
        key = min(amounts, key=lambda k: (-amounts[k], k))
        month = int(key[5:7])
        title = text(f"用量最高的月份   {month}月", f"Peak month   {MONTHS[month - 1]}")
        line = f"{title}   {compact(amounts[key])} TOKENS"
        canvas.text(540, y, line, 3, DIM, "center", gap=1, limit=950)
        return
    step = 960 // len(amounts)
    for i, (key, count) in enumerate(sorted(amounts.items())):
        if i:
            canvas.rect(60 + step * i - 2, y - 13, 4, 26, LINE)
        x = 60 + step * i + step // 2
        month = int(key[5:7])
        label = text(f"{month}月", MONTHS[month - 1])
        canvas.text(x, y, f"{label}  {compact(count)}", 3, DIM, "center", gap=1, limit=step - 20)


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
    if not hours or not max(hours):
        dashes(canvas, 60, 1490, 960)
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
    _monthly(canvas, report, 1489 + extra // 6)
    hour = hours.index(max(hours))
    day = weekdays.index(max(weekdays))
    height = 93 + extra // 2
    peak = text("高峰", "Peak") + f" {hour:02}:00"
    width = 448
    _distribution(canvas, hours, text("分时用量", "By hour"), peak, 62, width, bottom - 50, height)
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
