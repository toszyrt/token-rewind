# Token Rewind

[简体中文](SKILL.md)

## Choose the language

Honor the user's explicit output language first. Otherwise follow the natural language of the current request. Ignore code, paths, model names and logs. If the request is ambiguous, follow the conversation language, falling back to Chinese. Use `--lang en` for English or `--lang zh` for Chinese. Generate a single poster in the selected language. The CLI defaults to Chinese.

## Generate a report

Run the bundled script with Python 3.11 or newer. Examples assume the skill root. From another working directory, use an absolute script path and set `--out` to the task's output directory. Scanning and rendering work offline.

```sh
python3 -B scripts/wrapped.py --lang en --out /path/to/report
```

The default scan covers the current year through the start of the scan, using the local time zone. To inspect available extensions or honor a requested year, time zone or assistant selection, use the corresponding options.

```sh
python3 -B scripts/wrapped.py --lang en --list
python3 -B scripts/wrapped.py --lang en --year 2026 --tz Asia/Shanghai --only codex claude_code antigravity --out /path/to/report
```

- A full export writes `wrapped-YYYY-shell-pixel-en.png`, `wrapped-YYYY-en.md` and `wrapped-YYYY-en.json`. The PNG is one 1080 × 1920 poster. Use `--summary-only` for a report without a poster.
- Explain the API cost as a per-request estimate using local rates. Report partial coverage or a range when shown. Subscriptions can change actual charges. If an old summary lacks `cost`, explain that pricing requires a fresh scan.
- The footer shows one randomly selected sponsor. Use `--no-sponsor` for an ad-free request or `--sponsor ucloud` to preview that sponsor.
- Without token counts, the poster emphasizes sessions. When there is no activity, report the diagnostics. Check for stale images from previous runs.
- To redraw the same data or change languages, pass a saved JSON file via `--from-summary`. This renders only the PNG. Preview with synthetic data as follows.

```sh
python3 -B scripts/wrapped.py --lang en --from-summary examples/report.json --template shell-pixel --out wrapped/demo
```

## Look up API prices

Run `python3 -B scripts/wrapped.py --lang en --prices` with optional model IDs or `--from-summary /path/to/report/wrapped-2026-en.json`. These queries use the [local price catalog](pricing/README.en.md) without reading logs. The three rates cover uncached input, cached input and output per million text tokens. English displays USD and Chinese displays CNY. Both use one source price per tier and the exchange rate from [fx.json](pricing/fx.json). The † marker indicates approximate conversions. Give the check date, region, tier and any alias mapping. Annual totals lack the request details needed for billing.

## Verify and deliver

1. Inspect the Markdown source table, date range, skipped records and sessions without usage. For missing compressed logs, retry with an available Python 3.14+ interpreter, the `zstandard` module or the `zstd` command.
2. Report the coverage and gaps. Recorded cache reads and subagent usage contribute to the total. Main sessions determine the favorite assistant. Latest sign-off is an estimate based on a 04:00 cutoff followed by 60 minutes without main-session activity.
3. Check the PNG. Keep logs, conversations, local paths, credentials and private reports out of the skill package. Share only the selected artifacts. Markdown and JSON contain model identifiers and dates.
4. Consult the [assistant index](harnesses/README.en.md), [metric definitions](docs/metrics.en.md) and [contribution guide](CONTRIBUTING.en.md) for data sources, limitations and extension points.
