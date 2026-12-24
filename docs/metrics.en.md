# How Token Rewind counts usage

[简体中文](metrics.md)

Token Rewind scans standard log locations in your profile. Use `--home` for a synthetic profile or an offline copy. The scanner works locally without launching assistants or calling provider APIs. Usage and conversation text can share a JSONL record. Exports include aggregate counts, dates, assistant and model identifiers, and fixed diagnostics. Deleted logs, remote history and unsupported formats can leave gaps.

Check the [harness index](../harnesses/README.en.md) for each adapter's paths, deduplication rules and limitations. Use `--list` to inspect supported sources and `--only` to select them. An installation trace alone provides no usage estimate.

## Source status

| JSON value | Meaning |
|---|---|
| `measured` | Every identified session has at least one usage record. Individual calls may still be missing. |
| `partial` | Some sessions have usage records and others have none. |
| `activity` | Activity exists but usage is unknown. The token total is `null`. |
| `empty` | The scanner found the application or log directory but no activity for the year. |
| `absent` | The scanner found no sign of the source. |
| `probe` | Only installation detection is available. |
| `error` | The adapter failed. The collector discarded all counts for that source. |

## Sessions, activity and usage

- **Sessions.** Each source counts a main session once per year. Agent-created threads count as child sessions. The resulting total can differ from the number of windows you opened. Two tools can record the same cross-tool call. Without a shared identifier, both may count it.
- **Active days.** Main-session inputs, responses and recognizable task activity determine active days. Token totals use the calendar date of each usage record and include child sessions. The daily average uses days with measured usage. A tie for peak usage goes to the earlier date.
- **Latest sign-off.** The calculation combines main-session activity across assistants. A workday starts at 04:00 local time. The latest event followed by at least 60 minutes of inactivity qualifies. An unattended response can count. The field stays empty if the observation period is too short.
- **Favorites.** Main-session count ranks assistants. Token volume ranks models. The scanner normalizes case and provider prefixes. Different versions or reasoning levels may count separately. The poster replaces unfamiliar model aliases with numbers. Review filtered model IDs in Markdown and JSON before sharing.
- **Units.** K, M, B and T denote thousands, millions, billions and trillions. The poster rounds abbreviated numbers. Cache reads count within total usage. The detailed reports retain the daily average, cache reads and child-session usage.

## Language and pricing

Chinese is the default (`--lang zh`). With `--lang en`, a full Shell Pixel export writes `wrapped-YYYY-en.json`, `wrapped-YYYY-en.md` and `wrapped-YYYY-shell-pixel-en.png`. Both languages use the same JSON keys and counting rules.

Markdown includes [reference API prices](../pricing/README.en.md) by model. Each tier has one source price. A single exchange rate converts that price to CNY for Chinese and USD for English.

## API cost estimate

After deduplication, each request uses its own model and applicable tiers. Multiply uncached input, cache reads and output by their respective rates, sum the products and divide by one million. Each token counts once, including reasoning already in the output. Input length includes cache reads and writes for tier selection. If cache mode, reasoning mode or time-of-day pricing remains ambiguous, the estimate spans all plausible tiers.

Coverage is the share of metered tokens with a price. Tokens with missing model IDs, unreliable breakdowns or no quoted rate are excluded from the estimate. Cache writes, storage, tools and other charges are also excluded. Catalog rates cannot capture historical price changes, subscriptions or actual payments. Sessions without counts contribute no tokens to the coverage denominator.

The optional `cost` field stores `priced_tokens` and the summed `low` and `high` amounts in their source currencies. Switching languages uses the current [fx.json](../pricing/fx.json). Rescan to apply a new price catalog. Older summaries still render, but a yearly total alone cannot recover their costs.

## Verify a report

In the [sample JSON](../examples/report.json), `daily_tokens` follows local calendar dates, `hourly_tokens` starts at midnight and `weekday_tokens` starts on Monday. For measured usage, the sum of each breakdown equals `tokens`. Summing model usage and adding `unattributed_tokens` gives the same total.

See [Report and Source](../token_rewind/contracts.py) for the fields and [metrics.py](../token_rewind/metrics.py) for the calculations. Re-rendering with `--from-summary` preserves the original timezone and cutoff timestamp. Sponsor selection affects only the poster.
