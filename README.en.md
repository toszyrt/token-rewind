# Token Rewind

[简体中文](README.md)

Turn a year of AI coding into one phone-sized poster. See which assistant you used most, which day had the highest token count and how late you worked.

## Copy this prompt

Paste this into a local coding assistant such as Codex, Claude Code or Antigravity.

```text
Use https://github.com/toszyrt/token-rewind to turn my year of AI coding into a poster.
```

If you have the [skill](SKILL.en.md) or a local copy, replace the URL with `$token-rewind` or the project path.

<p>
  <a href="templates/shell_pixel/previews/overview-en.png"><img src="templates/shell_pixel/previews/overview-en.png" width="360" alt="English pixel-art poster showing token usage, assistant and model rankings, peak usage and coding hours"></a>
</p>

Click the image to see it at full size. The [Shell Pixel template](templates/shell_pixel/README.en.md) uses [synthetic data](examples/report.json) for this preview.

## Annual titles and levels

Below the illustration, the level and title appear on the left and the API cost estimate on the right. In this example, using four assistants earned the All-Rounder title. The estimated API cost of $655.40 puts the sample at **Lv.6**.

Usage habits determine the title. Estimated API cost sets the level from **Lv.1 to Lv.10**. When no estimate is available, the title appears without a level. The milestone in the top right tracks annual tokens separately. Each heatmap square represents a day, with gold marking the peak. [See thresholds and title rules](docs/metrics.en.md#annual-titles-and-levels).

## Run the CLI

Use Python 3.11 or newer from the project root. The standard library covers normal use.

```sh
# Preview the sample without scanning your logs
python3 -B -m token_rewind --lang en --from-summary examples/report.json --out wrapped/demo

# List adapters, installation checks, templates and sponsors
python3 -B -m token_rewind --lang en --list

# Include all supported assistants for this year in your local timezone
python3 -B -m token_rewind --lang en

# Select the year, timezone and assistants
python3 -B -m token_rewind --lang en --year 2026 --tz Asia/Shanghai --only codex claude_code antigravity
```

The CLI defaults to Chinese (`--lang zh`). A full English export writes `wrapped-YYYY-shell-pixel-en.png`, `wrapped-YYYY-en.md` and `wrapped-YYYY-en.json` under `wrapped/`. The `-en` suffix keeps the two languages separate. The compatibility entry point `python3 -B scripts/wrapped.py` accepts the same options.

| Goal | Options |
|---|---|
| Export Markdown and JSON only | `--summary-only` |
| Redraw an English poster from saved data | `--from-summary wrapped/wrapped-2026-en.json --lang en` |
| Read an offline profile and choose the output folder | `--home /path/to/profile --out /path/to/report` |
| Hide the sponsor or preview a specific one | `--no-sponsor` or `--sponsor ucloud` |

For compressed Codex `.zst` logs, use Python 3.14+ with `compression.zstd`, the `zstandard` package or a local `zstd` executable.

## Fill gaps after switching computers

By default, Token Rewind reads only local logs. Use `--account` to query a named service online or `--history` to import a saved JSON summary or daily CSV offline. Both skip dates already metered locally for the same assistant.

```sh
python3 -B -m token_rewind --lang en --account codex
python3 -B -m token_rewind --lang en --history antigravity /path/to/old.json
```

Codex, GitHub Copilot, Claude Code, OpenCode and Cursor offer different date ranges and permissions. Merged reports default to `wrapped/combined/`. Imported days contribute to daily and annual totals. Sessions, models, hourly usage and cost estimates still rely on local records. [Check access, export steps and merge rules](docs/accounts.en.md).

## Look up prices offline

The Markdown report lists [reference API prices](pricing/README.en.md) for observed models, with separate rates per million tokens for uncached input, cached input and output. These commands read local price data without scanning your logs.

```sh
python3 -B -m token_rewind --lang en --prices
python3 -B -m token_rewind --lang en --prices qwen-plus deepseek-flash
python3 -B -m token_rewind --lang en --prices --from-summary examples/report.json
```

Each model tier has one official quote in the provider's original currency. English displays USD and Chinese displays CNY. Both use the same exchange rate in [fx.json](pricing/fx.json) when conversion is needed. Switching languages keeps the billing region unchanged. Only requests with enough information to estimate cost contribute to the amount. The detailed report lists the number of priced tokens. Subscriptions and discounts can change what you actually paid. [How the estimate works](docs/metrics.en.md#api-cost-estimate).

## Coverage and privacy

[Usage adapters](harnesses/README.en.md) cover Codex, Claude Code, Antigravity, GitHub Copilot, Gemini CLI, OpenCode, Pi, Cline, Roo Code and Docker Agent. Tools in the [detection-only list](harnesses/detection_only.json) have no local usage reader. They can still import daily CSV totals.

- Deleted logs, remote history and missing fields can leave gaps. Totals include recorded cache reads and child sessions. The latest sign-off is an estimate. See [how usage is counted](docs/metrics.en.md).
- For activity-only records, the poster emphasizes session count. With no activity, the CLI writes diagnostics and leaves existing images in place. Check the filename and year before sharing.
- Scanning, aggregation and rendering run locally. Review the PNG before sharing. Keep JSON and Markdown private because they include dates and model identifiers. The default footer randomly selects one eligible sponsor. Its QR code uses a fixed URL without personal usage data.

## Extend Token Rewind

| Goal | Guide | Example |
|---|---|---|
| Add an assistant | [Harnesses](harnesses/README.en.md) | [JSONL adapter and tests](examples/example_agent/README.en.md) |
| Design a poster | [Templates](templates/README.en.md) | [Receipt template](examples/example_poster/README.en.md) |
| Update model rates | [Pricing](pricing/README.en.md) | [OpenAI rates](pricing/openai/rates.csv) |
| Add a sponsor | [Sponsors](sponsors/README.en.md) | [UCloud configuration](sponsors/ucloud/sponsor.json) |
| Trace the data flow | [Core code](token_rewind/) | [Field definitions](token_rewind/contracts.py) · [Sample report](examples/report.json) |

See the [contribution guide](CONTRIBUTING.en.md). Run `python3 -B -m unittest discover` for the offline test suite. Make targets include `make list`, `make demo` and `make test`.
