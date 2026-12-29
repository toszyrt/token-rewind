"""Render a compact, zero-dependency 24-bit ANSI terminal card from a schema 1 report."""

import os
import sys
import unicodedata
from bisect import bisect_left
from calendar import isleap
from datetime import date, timedelta

from .accounts import has_history
from .awards import award
from .contracts import Report
from .cost import cost_label
from .i18n import english, text
from .insights import cache_hit_ratio, habit_tagline, safe_model_label, token_equivalence

_RESET = "\033[0m"
_BOLD = "\033[1m"
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _compact(number: int | None) -> str:
    if number is None:
        return "--"
    for base, suffix in ((10**12, "T"), (10**9, "B"), (10**6, "M"), (10**3, "K")):
        if number >= base:
            scaled = number / base
            decimals = 2 if scaled < 10 else 1
            return f"{scaled:.{decimals}f}".rstrip("0").rstrip(".") + suffix
    return str(round(number))


def _date_label(iso_date: str | None) -> str:
    if not iso_date:
        return "--.--"
    if english():
        return f"{_MONTHS[int(iso_date[5:7]) - 1]} {int(iso_date[8:10])}"
    return iso_date[5:10].replace("-", ".")

_RGB = {
    "border": (60, 70, 120),
    "ink": (255, 243, 216),
    "dim": (165, 173, 218),
    "mint": (93, 248, 205),
    "gold": (255, 207, 104),
    "lilac": (184, 160, 255),
    "pink": (255, 134, 143),
    "empty": (29, 38, 74),
    "h1": (32, 81, 106),
    "h2": (25, 127, 132),
    "h3": (41, 181, 157),
    "h4": (93, 248, 205),
}


def _use_color(explicit: bool | None = None) -> bool:
    if explicit is not None:
        return explicit
    if os.environ.get("NO_COLOR") is not None or os.environ.get("TERM") == "dumb":
        return False
    return bool(getattr(sys.stdout, "isatty", lambda: False)() or os.environ.get("FORCE_COLOR"))


def _fg(name: str, text_str: str, *, bold: bool = False, color: bool = True) -> str:
    if not color:
        return text_str
    r, g, b = _RGB[name]
    prefix = _BOLD if bold else ""
    return f"{prefix}\033[38;2;{r};{g};{b}m{text_str}{_RESET}"


def _width(s: str) -> int:
    """Display cell width for East Asian + ASCII text (without ANSI codes)."""
    total = 0
    for ch in s:
        if unicodedata.combining(ch):
            continue
        total += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return total


def _heatmap_lines(report: Report, *, color: bool) -> list[str]:
    first = date(report["year"], 1, 1)
    count = 365 + int(isleap(first.year))
    days = report["daily_tokens"] if report["tokens"] else dict.fromkeys(report["active_dates"], 1)
    ranked = sorted(n for n in days.values() if n > 0)
    peak = report["peak"]["date"] if report["peak"] and report["tokens"] else None
    columns = (count - 1 + first.weekday()) // 7 + 1
    grid = [[None for _ in range(columns)] for _ in range(7)]
    for i in range(count):
        day = first + timedelta(days=i)
        week, row = divmod(i + first.weekday(), 7)
        key = day.isoformat()
        n = days.get(key, 0)
        if key == peak:
            grid[row][week] = "gold"
        elif not n:
            grid[row][week] = "empty"
        elif ranked[0] == ranked[-1]:
            grid[row][week] = "h4"
        else:
            grid[row][week] = ("h1", "h2", "h3", "h4")[4 * bisect_left(ranked, n) // len(ranked)]

    lines = []
    if color:
        # Pair rows vertically with half-block '▀' so 7 weekday rows fit in 4 compact lines.
        for pair_top in range(0, 7, 2):
            row_chars = []
            for col in range(columns):
                top_key = grid[pair_top][col]
                bot_key = grid[pair_top + 1][col] if pair_top + 1 < 7 else None
                if top_key is None and bot_key is None:
                    row_chars.append(" ")
                elif bot_key is None:
                    r, g, b = _RGB[top_key]
                    row_chars.append(f"\033[38;2;{r};{g};{b}m▀{_RESET}")
                elif top_key is None:
                    r, g, b = _RGB[bot_key]
                    row_chars.append(f"\033[38;2;{r};{g};{b}m▄{_RESET}")
                else:
                    tr, tg, tb = _RGB[top_key]
                    br, bg, bb = _RGB[bot_key]
                    row_chars.append(
                        f"\033[38;2;{tr};{tg};{tb};48;2;{br};{bg};{bb}m▀{_RESET}"
                    )
            lines.append("".join(row_chars))
    else:
        plain_map = {None: " ", "empty": "·", "h1": "░", "h2": "▒", "h3": "▓", "h4": "█", "gold": "★"}
        for row in range(7):
            lines.append("".join(plain_map[cell] for cell in grid[row]))
    return lines


def render_terminal(report: Report, *, color: bool | None = None) -> str:
    """Build a boxed terminal card suitable for stdout or screenshots."""
    use_color = _use_color(color)
    inner = 60
    badge = award(report)

    def frame(content: str, visible_len: int) -> str:
        pad = max(0, inner - visible_len)
        left = _fg("border", "│ ", color=use_color)
        right = _fg("border", " │", color=use_color)
        return f"{left}{content}{' ' * pad}{right}"

    def rule(char: str = "─") -> str:
        return _fg("border", f"├{char * (inner + 2)}┤", color=use_color)

    header_left = f"~/token-rewind · {report['year']} " + text("AI 编程年报", "AI REWIND")
    header_right = badge.milestone
    extra = _width(header_right) + 1 if header_right else 0
    dash_count = max(1, inner - 3 - _width(header_left) - extra)
    top_bar = (
        _fg("border", "╭─ ", color=use_color)
        + _fg("ink", header_left, bold=True, color=use_color)
        + _fg("border", f" {'─' * dash_count}", color=use_color)
        + (f" {_fg('gold', header_right, bold=True, color=use_color)}" if header_right else "")
        + _fg("border", " ─╮", color=use_color)
    )
    out = [top_bar]

    # Title + Est. API cost row.
    est = cost_label(report)
    est_str = est[0] if est else text("暂无估价", "N/A")
    title_plain = badge.label
    cost_plain = text("API 估价 ", "API est. ") + est_str
    gap = max(2, inner - _width(title_plain) - _width(cost_plain))
    title_styled = _fg("lilac", badge.label, bold=True, color=use_color)
    cost_styled = _fg("dim", text("API 估价 ", "API est. "), color=use_color) + _fg(
        "gold", est_str, bold=True, color=use_color
    )
    out.append(frame(f"{title_styled}{' ' * gap}{cost_styled}", _width(title_plain) + gap + _width(cost_plain)))

    tag = habit_tagline(badge)
    out.append(frame(_fg("dim", tag, color=use_color), _width(tag)))
    out.append(rule())

    # Hero total tokens + equivalence.
    measured = report["tokens"] is not None
    total_val = f"{report['tokens']:,}" if measured else f"{report['sessions']:,}"
    total_unit = " tokens" if measured else text(" 次主会话", " sessions")
    equiv = token_equivalence(report["tokens"]) if measured else ""
    left_plain = total_val + total_unit
    if equiv and _width(left_plain) + _width(equiv) + 2 <= inner:
        sp = inner - _width(left_plain) - _width(equiv)
        hero = (
            _fg("mint", total_val, bold=True, color=use_color)
            + _fg("dim", total_unit, color=use_color)
            + " " * sp
            + _fg("mint", equiv, color=use_color)
        )
        out.append(frame(hero, inner))
    else:
        hero = _fg("mint", total_val, bold=True, color=use_color) + _fg("dim", total_unit, color=use_color)
        out.append(frame(hero, _width(left_plain)))

    # Compact KPI line.
    days_used = (
        sum(n > 0 for n in report["daily_tokens"].values())
        if has_history(report)
        else report["active_days"]
    )
    streak = report.get("usage_streak") if has_history(report) else report["longest_streak"]
    ratio = cache_hit_ratio(report)
    kpis = [
        text(f"主会话 {report['sessions']:,}", f"Sessions {report['sessions']:,}"),
        text(f"子会话 {report['subagents']:,}", f"Subagents {report['subagents']:,}"),
        text(f"活跃 {days_used}天", f"Days {days_used}"),
        text(f"连击 {streak or 0}天", f"Streak {streak or 0}d"),
    ]
    if ratio is not None:
        kpis.append(text(f"缓存 {ratio:.0%}", f"Cache {ratio:.0%}"))
    kpi_line = " · ".join(kpis)
    if _width(kpi_line) > inner:
        kpi_line = " · ".join(kpis[:4])
    out.append(frame(_fg("ink", kpi_line, color=use_color), _width(kpi_line)))

    # Top models bars.
    models = [(name, n) for name, n in report["models"].items() if n > 0][:3]
    if models:
        out.append(rule())
        top_n = models[0][1]
        bar_colors = ("gold", "mint", "lilac")
        for i, (name, count) in enumerate(models):
            label = safe_model_label(name, i + 1, max_len=24)
            qty = _compact(count)
            bar_len = 16
            filled = max(1, round(bar_len * count / top_n))
            bar = _fg(bar_colors[i], "█" * filled, color=use_color) + _fg(
                "border", "░" * (bar_len - filled), color=use_color
            )
            pad_name = " " * max(1, 26 - _width(label))
            pad_qty = " " * max(1, inner - 26 - bar_len - 2 - _width(qty))
            line = (
                _fg("ink", label, color=use_color)
                + pad_name
                + bar
                + "  "
                + pad_qty
                + _fg(bar_colors[i], qty, bold=True, color=use_color)
            )
            out.append(frame(line, max(inner, _width(label) + len(pad_name) + bar_len + 2 + len(pad_qty) + _width(qty))))

    # Compact calendar heatmap.
    if report["first_date"]:
        out.append(rule())
        hm_title = text("全年热力图", "YEARLY HEATMAP")
        peak_note = ""
        if report["peak"] and report["tokens"]:
            peak_note = text(
                f"峰值 {_date_label(report['peak']['date'])} ({_compact(report['peak']['tokens'])})",
                f"Peak {_date_label(report['peak']['date'])} ({_compact(report['peak']['tokens'])})",
            )
        if peak_note:
            sp = max(2, inner - _width(hm_title) - _width(peak_note))
            out.append(
                frame(
                    _fg("ink", hm_title, bold=True, color=use_color)
                    + " " * sp
                    + _fg("gold", peak_note, color=use_color),
                    _width(hm_title) + sp + _width(peak_note),
                )
            )
        else:
            out.append(frame(_fg("ink", hm_title, bold=True, color=use_color), _width(hm_title)))
        for row in _heatmap_lines(report, color=use_color):
            # Each heatmap line spans 53 or 54 columns; pad inside 60-cell card cleanly.
            raw_cols = 54 if (365 + int(isleap(report["year"])) - 1 + date(report["year"], 1, 1).weekday()) // 7 + 1 == 54 else 53
            pad_left = (inner - raw_cols) // 2
            out.append(frame((" " * pad_left) + row, pad_left + raw_cols))

    # Bottom records + repo credit.
    if report["latest"]:
        last = report["latest"]
        rec = text(
            f"最晚收工 {last['time']} ({_date_label(last['date'])} · {last['agent']})",
            f"Latest sign-off {last['time']} ({_date_label(last['date'])} · {last['agent']})",
        )
        out.append(rule())
        out.append(frame(_fg("lilac", rec, color=use_color), _width(rec)))

    foot = "github.com/toszyrt/token-rewind"
    right_foot = text("纯本地 · 零依赖", "100% local · zero deps") if not english() else "100% local · zero deps"
    f_dashes = max(1, inner - 4 - _width(foot) - _width(right_foot))
    out.append(
        _fg("border", "╰─ ", color=use_color)
        + _fg("dim", foot, color=use_color)
        + _fg("border", f" {'─' * f_dashes} ", color=use_color)
        + _fg("dim", right_foot, color=use_color)
        + _fg("border", " ─╯", color=use_color)
    )
    return "\n".join(out)
