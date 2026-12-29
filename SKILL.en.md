# Token Rewind

[简体中文](SKILL.md)

## Choose the language

Honor the user's explicit output language first. Otherwise follow the natural language of the current request. Ignore code, paths, model names and logs. If the request is ambiguous, follow the conversation language, falling back to Chinese. Use `--lang en` for English or `--lang zh` for Chinese. Generate a single poster in the selected language. The CLI defaults to Chinese.

## Generate a report

Run the bundled script with Python 3.11 or newer. Examples assume the skill root. From another working directory, use an absolute script path and set `--out` to the task's output directory. For a regular report, run a fresh scan with automatic account lookups. Add `--offline` for a local-only request.

```sh
python3 -B scripts/wrapped.py --lang en --out /path/to/report
```

The default scan covers the current year through the start of the scan, using the local time zone. To inspect available extensions or honor a requested year, time zone or assistant selection, use the corresponding options.

```sh
python3 -B scripts/wrapped.py --lang en --list
python3 -B scripts/wrapped.py --lang en --year 2026 --tz Asia/Shanghai --only codex claude_code antigravity --out /path/to/report
```

- A full export writes `wrapped-YYYY-shell-pixel-en.png`, `wrapped-YYYY-en.md` and `wrapped-YYYY-en.json`. Pass `--template receipt` for a 1080 × 1920 cyber thermal receipt, `--template pixel-card` for a 1280 × 720 widescreen card, or `--template all` to render all three styles; add `--terminal` for a color ANSI terminal card. Keep the generated title and level. If no estimate is available, show the title alone. Use `--summary-only` for a report without a poster.
- Levels from Lv.1 to Lv.10 use the estimated API cost of priced requests. Both languages use the same CNY thresholds. Preserve any cost range and use its lower bound for the level. Actual charges can differ. If an old summary lacks `cost`, explain that pricing requires a fresh scan.
- Posters are sponsor-free by default. Pass `--sponsor ucloud` explicitly to include a sponsor footer on supported templates.
- Without token counts, the poster emphasizes sessions. When there is no activity, report the diagnostics. Check for stale images from previous runs.
- To redraw the same data or change languages, pass a saved JSON file via `--from-summary`. This renders only the PNG. Preview with synthetic data as follows.

```sh
python3 -B scripts/wrapped.py --lang en --from-summary examples/report.json --template shell-pixel --out wrapped/demo
```

## Automatic lookups and offline mode

- Use the default command above for an ordinary report. Omit `--home` for the current profile and reserve saved summaries for redraws. Use existing access only. Never sign in automatically, change permissions, ask for secrets in chat or upload local logs.
- `--only` limits both scans and lookups. `--account` replaces automatic selection and conflicts with `--offline`. Use `--history` to import an old computer's records. Both `--home` and `--history` default to offline mode. Listing, pricing and redrawing always run offline. See [coverage and examples](docs/accounts.en.md).

```sh
python3 -B scripts/wrapped.py --lang en --account codex --out /path/to/report/combined
python3 -B scripts/wrapped.py --lang en --history antigravity /path/to/old.json --out /path/to/report/combined
```

Even after a PNG is created, check the console and the Markdown source table or JSON `sources[].account`. If network or client restrictions prevented a lookup, use the environment's approval process and retry the same command once after access is granted. Honor offline requests and never bypass restrictions. For missing access or persistent errors, keep local results and explain the gap.

Report added days, tokens and skipped dates for each account. If none were eligible, say the scan used local data only. Local measurements take precedence per assistant and date. Imported days supply no session, model, hourly, cache or cost details. Keep the priced token count in the detailed report only.

## Look up API prices

Run `python3 -B scripts/wrapped.py --lang en --prices` with optional model IDs or `--from-summary /path/to/report/wrapped-2026-en.json`. These queries use the [local price catalog](pricing/README.en.md) without reading logs. The three rates cover uncached input, cached input and output per million text tokens. English displays USD and Chinese displays CNY. Both use one source price per tier and the exchange rate from [fx.json](pricing/fx.json). The † marker indicates approximate conversions. Give the check date, region, tier and any alias mapping. Annual totals lack the request details needed for billing.

## Verify and deliver

1. Inspect the Markdown source table, date range, skipped records and sessions without usage. For missing compressed logs, retry with an available Python 3.14+ interpreter, the `zstandard` module or the `zstd` command.
2. Report the date range and any missing sources. Recorded cache reads, subagent usage and accepted daily imports contribute to the total. Local main sessions determine the favorite assistant and latest sign-off. Sign-off is an estimate based on a 04:00 cutoff followed by 60 minutes without main-session activity.
3. Check the PNG. Keep logs, conversations, local paths, credentials and private reports out of the skill package. Share only the selected artifacts. Markdown and JSON contain model identifiers and dates.
4. Consult the [assistant index](harnesses/README.en.md), [metric definitions](docs/metrics.en.md) and [contribution guide](CONTRIBUTING.en.md) for data sources, limitations and extension points.
