# How Token Rewind counts usage

[简体中文](metrics.md)

Token Rewind scans standard log locations in your profile and tries to fill missing dates from [authorized accounts](accounts.en.md) by default. Use `--offline` to skip account queries. Both `--home` for an alternate profile and `--history` for a local summary or CSV disable automatic queries. Usage and conversation text can share a JSONL record. Exports include aggregate counts, dates, assistant and model identifiers, and fixed diagnostics. Deleted logs, remote history and unsupported formats can leave gaps.

Check the [harness index](../harnesses/README.en.md) for each adapter's paths, deduplication rules and limitations. Use `--list` to inspect supported sources and `--only` to select them. An installation trace alone provides no usage estimate.

## Source status

| JSON value | Meaning |
|---|---|
| `measured` | Every identified session has at least one usage record. Individual calls may still be missing. |
| `partial` | Some sessions lack counts or the source includes imported daily totals. |
| `activity` | Activity exists but usage is unknown. The token total is `null`. |
| `empty` | The scanner found the application or log directory but no activity for the year. |
| `absent` | The scanner found no sign of the source. |
| `probe` | Only installation detection is available. |
| `error` | The adapter failed. The collector discarded all counts for that source. |

## Sessions, activity and usage

- **Sessions.** Each source counts a main session once per year. Agent-created threads count as child sessions. The resulting total can differ from the number of windows you opened. Two tools can record the same cross-tool call. Without a shared identifier, both may count it.
- **Active days.** Only local main-session activity contributes to `active_days` and `longest_streak`. After adding imported days, the poster shows the count of dates with positive usage and their longest streak (`usage_streak`). The daily average uses all metered days and includes child sessions. A tie for peak usage goes to the earlier date.
- **Latest sign-off.** The calculation combines main-session activity across assistants. A workday starts at 04:00 local time. The latest event followed by at least 60 minutes of inactivity qualifies. An unattended response can count. The field stays empty if the observation period is too short.
- **Favorites.** Main-session count ranks assistants. Token volume ranks models. The scanner normalizes case and provider prefixes. Different versions or reasoning levels may count separately. The poster replaces unfamiliar model aliases with numbers. Review filtered model IDs in Markdown and JSON before sharing.
- **Units.** K, M, B and T denote thousands, millions, billions and trillions. The poster rounds abbreviated numbers. Cache reads count within total usage. The detailed reports retain the daily average, cache reads and child-session usage.

## Language and pricing

Chinese is the default (`--lang zh`). With `--lang en`, a full Shell Pixel export writes `wrapped-YYYY-en.json`, `wrapped-YYYY-en.md` and `wrapped-YYYY-shell-pixel-en.png`. Both languages use the same JSON keys and counting rules.

Markdown includes [reference API prices](../pricing/README.en.md) by model. Each tier has one source price. A single exchange rate converts that price to CNY for Chinese and USD for English.

## Daily imports

For a given assistant and date, any local measurement takes precedence. The [source rules](accounts.en.md) explain date handling. Each source’s `account.added` lists accepted dates and counts already included in `daily_tokens`. Imported days affect totals, peaks, months and weekdays. Sessions, sign-off, hours, models and cache details still rely on local logs.

## Annual titles and levels

The annual API cost estimate for priced requests determines the level. Both languages use the [same exchange rate](../pricing/fx.json) to convert the estimate to CNY before applying the thresholds. The highest threshold reached applies. A range uses its lower bound. A valid zero estimate earns Lv.1. When the estimate is unavailable, only the title appears.

| Level | Minimum API cost estimate (CNY) |
|---|---:|
| Lv.1 | ¥0 |
| Lv.2 | ¥10 |
| Lv.3 | ¥50 |
| Lv.4 | ¥100 |
| Lv.5 | ¥500 |
| Lv.6 | ¥1,000 |
| Lv.7 | ¥5,000 |
| Lv.8 | ¥10,000 |
| Lv.9 | ¥50,000 |
| Lv.10 | ¥100,000 |

The token milestone in the top right tracks the annual total, including imported days after deduplication. Daily totals lack the details needed for pricing, so they leave the level unchanged.

The [title rules](../token_rewind/awards.py) choose the first match below. Fewer than seven days with positive usage earn Explorer. The first three rules require at least seven local active days and use only local tokens in the percentages.

| Title | Requirement |
|---|---|
| Multitasker | At least 10 subagent sessions accounting for 35% or more of local tokens |
| Night Owl | At least 25% of local usage between midnight and 06:00 |
| Early Bird | At least 30% of local usage between 05:00 and 09:00 |
| Weekend Hero | At least 45% of total usage on weekends |
| Collector | At least 10 model IDs with positive usage |
| All-Rounder | Main sessions across three or more assistants |
| Streak Star | At least 14 consecutive days with usage |
| Marathoner | At least 100 days with usage |
| Explorer | Positive usage with no earlier match |

Heatmap columns run Monday through Sunday from top to bottom. Positive days fall into four shades by rank within the year. Brighter shades mean higher usage. Gold marks the peak. Dark squares have no positive records, which can include missing data. An activity-only report highlights main-session dates in a single color.

## API cost estimate

After deduplication, each request uses its own model and applicable tiers. Multiply uncached input, cache reads and output by their respective rates, sum the products and divide by one million. Each token counts once, including reasoning already in the output. Input length includes cache reads and writes for tier selection. If cache mode, reasoning mode or time-of-day pricing remains ambiguous, the estimate spans all plausible tiers.

The detailed report lists the number of priced tokens. Tokens with missing model IDs, unreliable breakdowns or no quoted rate are excluded from the estimate. Cache writes, storage, tools and other charges are also excluded. Catalog rates cannot capture historical price changes, subscriptions or actual payments.

The optional `cost` field stores `priced_tokens` and the summed `low` and `high` amounts in their source currencies. Switching languages uses the current [fx.json](../pricing/fx.json). Rescan to apply a new price catalog. Older summaries still render, but a yearly total alone cannot recover their costs.

## Verify a report

In the [sample JSON](../examples/report.json), `daily_tokens` is sorted by date and `weekday_tokens` starts on Monday. Daily, monthly and weekday sums each equal `tokens`. Model usage plus `unattributed_tokens` gives the same total. Imported tokens are unattributed. The sum of `hourly_tokens` (midnight first) plus all sources’ `account.added` counts equals the total. Without local hourly data, `hourly_tokens` is `null`.

See [Report and Source](../token_rewind/contracts.py) for the fields and [metrics.py](../token_rewind/metrics.py) for the calculations. Re-rendering with `--from-summary` preserves the original timezone and cutoff timestamp. Sponsor selection affects only the poster.
