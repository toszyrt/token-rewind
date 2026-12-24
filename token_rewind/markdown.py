"""Format a schema 1 report without accessing raw logs."""

from .accounts import coverage_line, has_history
from .awards import award
from .contracts import Report
from .cost import cost_label
from .i18n import english, text
from .metrics import ranked
from .pricing import price_table

_STATUSES = {
    "probe": "仅检测存在",
    "absent": "未发现本机记录",
    "empty": "未读到当年活动",
    "activity": "仅活动",
    "measured": "有用量",
    "partial": "部分会话缺用量",
    "error": "读取失败",
}


def amount(n):
    return f"{n:,}" if n is not None else "—"


def _badge(r):
    item = award(r)
    if not r["first_date"]:
        return []
    return ["", text(f"**年度称号 · {item.label}**", f"**Annual title · {item.label}**")]


def markdown(r: Report) -> str:
    if english():
        return _english(r)
    out = [
        f"# {r['year']} 年 AI 编程报告",
        "",
        f"统计截至 {r['as_of'][:16].replace('T', ' ')}（{r['timezone']}）。",
    ]
    out += _badge(r) + [""]
    if has_history(r):
        out += _combined_intro(r)
    else:
        if r["first_date"]:
            out.append(
                f"本机可见记录从 {r['first_date']} 到 {r['last_date']}。本报告只汇总日志中可以核对的用量。"
            )
        out += [
            "",
            f"- 已记录 **{amount(r['tokens'])} tokens**，{r['sessions']} 个主会话，{r['subagents']} 个子会话。",
        ]
    if r["cached_read"] is not None:
        out += [
            f"- 其中可确认的缓存读取为 {amount(r['cached_read'])}，提供缓存明细的记录共含 {amount(r['cache_coverage'])} tokens。"
        ]
    if r["sessions"] or not has_history(r):
        out.append(f"- 本机主会话活跃 {r['active_days']} 天，最长连续 {r['longest_streak']} 天。")
    if r["streak_dates"]:
        out.append(f"- 最长连续活跃从 {r['streak_dates'][0]} 到 {r['streak_dates'][1]}。")
    out += _daily_usage(r)
    if r["favorite_agent"]:
        out.append(f"- 主会话最多的助手是 **{r['favorite_agent']}**。")
    if r["favorite_model"]:
        out.append(
            f"- 共识别 {r['model_count']} 个模型标识，用量最高的是 `{r['favorite_model']}`。"
        )
    if p := r["peak"]:
        out.append(f"- 单日峰值出现在 {p['date']}，共 {amount(p['tokens'])} tokens。")
    if last := r["latest"]:
        out.append(f"- 估算最晚收工时间为 {last['date']} {last['time']}，来自 {last['agent']}。")
    out += _tables(r)
    out += [
        "",
        "## 怎么读这些数字",
        "",
        "- 主会话按各助手内部 ID 去重。最常用助手按主会话数排名，并列时看用量。子会话计入用量，不影响主会话排名、连续活跃天数和最晚时间。",
        "- 本机用量与活跃日按本地自然日计算。最晚收工以凌晨 04:00 为界，只考虑之后至少 60 分钟未再出现主会话活动的记录。该值反映日志时间，后台运行可能使它偏晚。",
        "- 模型按去掉提供方前缀并转成小写的标识计数，版本和档位可能分列。缺少模型的用量仍计入合计。",
        "- 缓存读取包含在已记录总量内。各工具对缓存、推理和压缩的计量有差异，无法据此推算账单。破折号表示无可核实数据，历史迁移、清理或云端活动都可能导致缺失。",
    ]
    for s in r["sources"]:
        for note in s["notes"]:
            out.append(f"- {s['name']} · {note}")
        for why, count in s["skipped"].items():
            out.append(f"- {s['name']} · {why}（{count} 处）")
    return "\n".join(out) + "\n"


_EN_STATUSES = {
    "probe": "Detected only",
    "absent": "No local records",
    "empty": "No activity this year",
    "activity": "Activity only",
    "measured": "Usage recorded",
    "partial": "Some sessions lack usage",
    "error": "Read failed",
}


def status_label(status: str) -> str:
    labels = _EN_STATUSES if english() else _STATUSES
    return labels.get(status, status)


def _combined_intro(r):
    added = sum(sum(s.get("account", {}).get("added", {}).values()) for s in r["sources"])
    local = r["tokens"] - added
    out = [
        text(
            f"用量和活动记录覆盖 {r['first_date']} 至 {r['last_date']}。补录沿用来源日期，计入每日、每周、每月用量和峰值。会话、分时、模型、收工和开销只看本机明细。",
            f"Records span {r['first_date']} through {r['last_date']}. Added days retain their source dates and contribute to daily, weekday and monthly totals and peaks. Sessions, hours, models, sign-offs and prices use local records only.",
        ),
        "",
        text(
            f"- 合计 **{r['tokens']:,} tokens**，本机 {local:,}，补录 {added:,}。",
            f"- **{r['tokens']:,} tokens** combined · {local:,} local · {added:,} added.",
        ),
        text(
            f"- 最长连续用量为 {r['usage_streak']} 天。",
            f"- Longest usage streak of {_count(r['usage_streak'], 'day')}.",
        ),
    ]
    if r["sessions"] or r["subagents"]:
        out.append(
            text(
                f"- 本机有 {r['sessions']} 个主会话，{r['subagents']} 个子会话。",
                f"- Local logs recorded {_count(r['sessions'], 'main session')} and {_count(r['subagents'], 'subagent session')}.",
            )
        )
    else:
        out.append(text("- 没有本机会话明细。", "- No local session details available."))
    return out


def _daily_usage(r):
    if not r["tokens"]:
        return []
    hours, weekdays = r["hourly_tokens"] or [], r["weekday_tokens"]
    day = weekdays.index(max(weekdays))
    en = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")[day]
    weekend = sum(weekdays[5:]) / r["tokens"]
    out = [
        text(
            f"- 有用量记录的 {len(r['daily_tokens'])} 天，平均每天 {amount(r['daily_average'])} tokens。",
            f"- Average daily usage was {_count(r['daily_average'], 'token')} over {_count(len(r['daily_tokens']), 'day')} with usage records.",
        ),
        text(
            f"- 周{'一二三四五六日'[day]}累计用量最高，周末占总量的 {weekend:.1%}。",
            f"- {en} had the highest total usage. Weekends accounted for {weekend:.1%} of tokens.",
        ),
    ]
    if timed := sum(hours):
        h = hours.index(max(hours))
        night = sum(hours[:6]) / timed
        out.append(
            text(
                f"- 本机最忙时段为 {h:02}:00 到 {h + 1:02}:00，凌晨 00:00 到 06:00 占本机用量的 {night:.1%}。",
                f"- Local usage peaked at {h:02}:00–{h + 1:02}:00. Midnight to 06:00 accounted for {night:.1%} of local tokens.",
            )
        )
    return out


def source_label(s):
    if s.get("account", {}).get("added"):
        return text("含日汇总", "Includes daily totals")
    return status_label(s["status"])


def _tables(r: Report) -> list[str]:
    out = []
    combined = has_history(r)
    requested = [s for s in r["sources"] if "account" in s]
    if requested:
        out += ["", text("## 账号与历史补录", "## Account and history coverage"), ""]
        for source in requested:
            info = source["account"]
            basis = {
                "file": text("文件日期", "File dates"),
                "service": text("服务日期", "Service dates"),
                "utc": "UTC",
                "local": text("本地日期", "Local dates"),
            }[info["basis"]]
            label = f"- **{source['name']}** · {basis} · "
            if not info["error"]:
                label += text(
                    f"返回 {info['reported_days']} 天、{info['reported_tokens']:,} tokens，",
                    f"Reported {info['reported_tokens']:,} tokens over {_count(info['reported_days'], 'day')}. ",
                )
            out.append(label + coverage_line(source))
        out += [
            "",
            text(
                "同一助手有本机计量的日期整天跳过，包括本机仅记录了部分用量的日期。服务日期时区不明时，也排除与本机 UTC 日期重叠的用量。",
                "A local measurement for the same assistant blocks the whole date, even if that day is incomplete. For UTC or unspecified service dates, overlap checks also use the UTC dates of local records.",
            ),
        ]

    if r["tokens"]:
        cost = cost_label(r)
        if cost:
            amount_text, _ = cost
            counted = amount(r["cost"]["priced_tokens"])
            out += [
                "",
                (
                    text("## 本机 API 开销估算", "## Estimated local API cost")
                    if combined
                    else text("## API 总开销估算", "## Estimated API cost")
                )
                + f" · {amount_text}",
                "",
                text(
                    f"本次估算计入 {counted} tokens。按每次请求的未缓存输入、缓存命中和输出分别计价。多个档位都可能适用时显示估算范围。",
                    f"This estimate includes {counted} tokens. The estimate prices each request's uncached input, cache reads and output separately. A range reflects multiple possible tiers.",
                ),
                "",
                text(
                    "按本地价表估算等值 API 开销。缺少分项、型号或报价的部分以及缓存写入、存储和工具费用未计入。订阅、优惠和历史价格可能影响实际账单。",
                    "These are API equivalents at local catalog rates. Unpriced tokens, incomplete records, cache writes, storage and tools are excluded. Subscriptions, discounts and historical rates may change actual charges.",
                ),
            ]
        else:
            out += [
                "",
                text(
                    "API 开销无法估算。请检查逐次用量分项、模型单价和汇率，旧汇总可重新扫描生成。",
                    "API cost unavailable. Check request breakdowns, prices and exchange rates. Rescan if you have an older summary.",
                ),
            ]
    out += [
        "",
        text("## 合并数据来源", "## Combined sources")
        if combined
        else text("## 本机数据来源", "## Local sources"),
        "",
        text(
            "| 助手 | 状态 | 主会话 | 子会话 | 无计量会话 | 活跃天 | Tokens |",
            "| Assistant | Status | Main sessions | Subagent sessions | Unmetered sessions | Active days | Tokens |",
        ),
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for s in r["sources"]:
        counts = [
            str(s[k]) if s["sessions"] or s["subagents"] else "—"
            for k in ["sessions", "subagents", "unmetered_sessions", "active_days"]
        ]
        out.append(
            f"| {s['name']} | {source_label(s)} | "
            + " | ".join(counts)
            + f" | {amount(s['tokens'])} |"
        )
    if r["models"]:
        out += [
            "",
            text("## 模型用量", "## Usage by model"),
            "",
            text("| 模型标识 | Tokens |", "| Model ID | Tokens |"),
            "|---|---:|",
        ]
        for m, n in r["models"].items():
            out.append(f"| `{m}` | {amount(n or None)} |")
        if r["unattributed_tokens"]:
            label = text("未标明模型", "Unknown model")
            out.append(f"| {label} | {amount(r['unattributed_tokens'])} |")
        out += ["", price_table(r["models"])]
    if r["daily_tokens"]:
        out += [
            "",
            text("## 各月用量", "## Monthly usage"),
            "",
            text("| 月份 | 用量天数 | Tokens |", "| Month | Days with usage | Tokens |")
            if combined
            else text("| 月份 | 活跃天数 | Tokens |", "| Month | Active days | Tokens |"),
            "|---|---:|---:|",
        ]
        dates = [d for d, n in r["daily_tokens"].items() if n] if combined else r["active_dates"]
        for m, n in r["monthly_tokens"].items():
            out.append(f"| {m} | {sum(d.startswith(m) for d in dates)} | {n:,} |")
        out += [
            "",
            text("## 用量最高的五天", "## Top five days by token count"),
            "",
            text("| 日期 | Tokens |", "| Date | Tokens |"),
            "|---|---:|",
        ]
        out += [f"| {d} | {n:,} |" for d, n in list(ranked(r["daily_tokens"]).items())[:5]]
    return out


def _count(value: int, unit: str) -> str:
    return f"{value:,} {unit}" + ("" if value == 1 else "s")


def _english(r: Report) -> str:
    out = [
        f"# {r['year']} AI coding report",
        "",
        f"As of {r['as_of'][:16].replace('T', ' ')} ({r['timezone']}).",
    ]
    out += _badge(r) + [""]
    if has_history(r):
        out += _combined_intro(r)
    else:
        if r["first_date"]:
            out.append(f"Local records cover {r['first_date']} through {r['last_date']}.")
        total = r["tokens"]
        usage = _count(total, "token") if total is not None else "No token counts available"
        out += [
            "",
            f"- **{usage}** · {_count(r['sessions'], 'main session')} · "
            f"{_count(r['subagents'], 'subagent session')}",
        ]
    if r["cached_read"] is not None:
        out.append(
            f"- Records with cache details cover {_count(r['cache_coverage'], 'token')}, "
            f"including {amount(r['cached_read'])} read from cache."
        )
    streak = (
        f"- {_count(r['active_days'], 'local active day')} · "
        f"Longest streak of {_count(r['longest_streak'], 'day')}"
    )
    if dates := r["streak_dates"]:
        streak += f" ({dates[0]} to {dates[1]})"
    if r["sessions"] or not has_history(r):
        out.append(streak)
    out += _daily_usage(r)
    if r["favorite_agent"]:
        out.append(f"- **{r['favorite_agent']}** had the most main sessions.")
    if r["favorite_model"] and r["model_count"] == 1:
        out.append(f"- The only recorded model was `{r['favorite_model']}`.")
    elif r["favorite_model"]:
        out.append(
            f"- Of {_count(r['model_count'], 'model ID')}, "
            f"`{r['favorite_model']}` had the highest token count."
        )
    if peak := r["peak"]:
        out.append(f"- Peak usage was {_count(peak['tokens'], 'token')} on {peak['date']}.")
    if last := r["latest"]:
        out.append(
            f"- The latest estimated sign-off was {last['time']} on {last['date']} "
            f"with {last['agent']}."
        )
    out += _tables(r)
    out += [
        "",
        "## How to read the numbers",
        "",
        "- Each main session ID counts once per assistant. Token totals break ties in the "
        "session ranking. Subagent tokens count toward usage. Only main sessions determine "
        "rankings, activity streaks and sign-offs.",
        "- Local logs and active days follow the local calendar. For sign-offs, the day "
        f"ends at {r['cutoff_hour']:02}:00. A sign-off requires at least {r['quiet_minutes']} "
        "minutes without further main session activity across all assistants. "
        "Background tasks may push the estimate later.",
        "- Model IDs appear in lowercase without provider prefixes. Versions and tiers can "
        "appear separately. Totals include tokens with no model ID.",
        "- Token totals include cache reads. Assistants count caching, reasoning and context "
        "compaction differently, so these totals cannot predict your bill. A dash means no verified "
        "data. Records may be missing after a migration or cleanup, or for cloud activity.",
    ]
    for source in r["sources"]:
        for note in source["notes"]:
            out.append(f"- {source['name']} · {note}")
        for reason, count in source["skipped"].items():
            out.append(f"- {source['name']} · {reason} (×{count:,})")
    return "\n".join(out) + "\n"
