# Token Rewind

[简体中文](README.md)

Turn a year with Codex, Claude Code, Antigravity and other coding assistants into one pixel-art poster. See your favorite model, busiest day and latest sign-off.

## Paste this into your coding assistant

```text
Use https://github.com/toszyrt/token-rewind to make my annual AI coding poster from local logs and authorized accounts.
```

Token Rewind scans local logs and tries to fill missing days online using existing access. Local measurements take priority for each assistant and day. If a lookup fails, you still get the local results. Your logs stay on your machine. For an offline report, add “use local records only” to the prompt.

<p>
  <a href="templates/shell_pixel/previews/overview-en.png"><img src="templates/shell_pixel/previews/overview-en.png" width="360" alt="AI coding poster with a title, level, token usage, top models and a yearly heatmap"></a>
</p>

The preview uses [synthetic data](examples/report.json). Your habits determine your title. Levels 1–10 reflect estimated API costs for local requests with known prices. Actual charges may differ.

## Run in a terminal

Use Python 3.11+ from the project root. The PNG poster, Markdown report and JSON summary go to `wrapped/`.

```sh
python3 -B -m token_rewind --lang en             # This year's report
python3 -B -m token_rewind --lang en --offline   # Local records only
python3 -B -m token_rewind --lang en --help      # All options
```

Use `--year 2026` to select a year or `--no-sponsor` to hide the sponsor. English uses USD. The CLI defaults to Chinese and CNY.

[Supported assistants](harnesses/README.en.md) · [Accounts and migration](docs/accounts.en.md) · [Metrics and levels](docs/metrics.en.md) · [API prices](pricing/README.en.md) · [Skill](SKILL.en.md) · [Contributing](CONTRIBUTING.en.md)

[MIT License](LICENSE) · [Fonts and assets](templates/shell_pixel/assets/credits.en.md)
