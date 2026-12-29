# Token Rewind

[简体中文](README.md) · [Browser Playground](https://toszyrt.github.io/token-rewind/)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-5df8cd?style=flat-square&labelColor=161d3e)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero%20(pure%20stdlib)-ffcf68?style=flat-square&labelColor=161d3e)](templates/shell_pixel/canvas.py)
[![License: MIT](https://img.shields.io/badge/license-MIT-b8a0ff?style=flat-square&labelColor=161d3e)](LICENSE)

Turn a year with **Codex, Claude Code, Antigravity, Gemini CLI, Copilot, Cline, Roo Code, OpenCode, Cursor** and more into **pixel-art posters, cyber thermal receipts, 16:9 social cards**, and **ANSI terminal heatmaps**.

- **Pure Python stdlib, zero dependencies**: Even the 1080×1920 pixel canvas, bitmap font renderer, and metadata-free PNG encoder live in standard-library Python — no Pillow, Node, or headless browser required.
- **Privacy-first & clean by default**: Logs never leave your machine, session IDs and local paths are never serialized, unfamiliar private model aliases are anonymized, exported PNGs strip metadata, and posters ship completely ad-free by default.
- **Exact tiered API pricing across 21 providers**: Prices each request's uncached input, cache reads, output, and context/time tiers, converting cleanly between USD and CNY.
- **3 poster styles + terminal card + browser studio**: Vertical posters for mobile sharing, 16:9 cards for X / GitHub Profile READMEs, instant terminal cards, and a zero-backend HTML playground with shy-mode privacy toggles and a **Subscription ROI Meter**.

---

## Three built-in poster styles (zero-dependency PNG)

<p align="center">
  <a href="templates/shell_pixel/previews/overview-en.png"><img src="templates/shell_pixel/previews/overview-en.png" width="320" alt="Shell Pixel night-scene poster with title, level, API estimate, top models, and yearly heatmap"></a>
  &nbsp;&nbsp;
  <a href="templates/receipt/previews/overview-en.png"><img src="templates/receipt/previews/overview-en.png" width="320" alt="Receipt retro thermal poster with itemized models, cache hit rate, reading equivalence, and barcode"></a>
</p>
<p align="center">
  <a href="templates/pixel_card/previews/overview-en.png"><img src="templates/pixel_card/previews/overview-en.png" width="656" alt="Pixel Card 16:9 widescreen social card with dynamic pixel cat badge and yearly heatmap"></a>
</p>

> Previews are rendered offline from [synthetic data](examples/report.json). Your habits pick your title; Levels 1–10 reflect estimated API equivalents for locally priced requests. In `pixel-card`, the pixel cat automatically gains a golden crown at Lv.8+ and habit-specific accessories (moon, sun, twin paws, or bolt).

---

## Quick start

### Option 1: Paste one prompt into your coding assistant

Works out of the box with Codex, Claude Code, and Antigravity:

```text
Use https://github.com/toszyrt/token-rewind to make my annual AI coding poster from local logs and authorized accounts.
```

Token Rewind scans local logs first, then fills missing days online using existing access. Local records always take priority for each assistant and day, failures preserve local results, and **no local logs are ever uploaded**. For an offline-only report, add “use local records only”.

### Option 2: Run in a terminal

Requires Python 3.11+ with zero external packages. Outputs PNG poster(s), a Markdown breakdown, and a schema-1 JSON summary into `wrapped/`:

```sh
# From the repo root (or `uvx token-rewind --lang en` once published to PyPI)
python3 -B -m token_rewind --lang en                       # Default Shell Pixel poster
python3 -B -m token_rewind --lang en --template all        # Render all 3 styles at once
python3 -B -m token_rewind --lang en --template receipt    # Retro thermal receipt poster
python3 -B -m token_rewind --lang en --template pixel-card # 16:9 widescreen card (X / GitHub)
python3 -B -m token_rewind --lang en --terminal            # 24-bit ANSI terminal card + heatmap
python3 -B -m token_rewind --lang en --offline             # Local logs only
```

Handy flags:
- Select a year or limit assistants: `--year 2026 --only codex claude_code antigravity`
- **Personal Cursor CSV import**: Export your usage CSV from Cursor's dashboard and merge it offline:
  ```sh
  python3 -B -m token_rewind --lang en --history cursor /path/to/usage-events.csv
  ```
- Instant zero-log demo: `python3 -B -m token_rewind --lang en --from-summary examples/report.json --template all --terminal --out wrapped/demo`

### Option 3: Zero-backend browser studio

Open the [Browser Studio](https://toszyrt.github.io/token-rewind/) (or open [docs/index.html](docs/index.html) directly offline):
- Drop your local `wrapped-2026-en.json` — **100% client-side canvas rendering, nothing ever leaves your browser**;
- Switch between all 3 poster styles & Chinese/English, toggle **Shy Mode** (hide API cost, anonymize models, hide sign-off time);
- Calculate your **Subscription ROI multiplier**, download a crisp PNG, or copy a ready-to-post share caption.

---

## Documentation

[25 supported assistants](harnesses/README.en.md) · [Poster templates](templates/README.en.md) · [Accounts & Cursor CSV](docs/accounts.en.md) · [Metrics & levels](docs/metrics.en.md) · [21-provider API prices](pricing/README.en.md) · [Agent Skill](SKILL.en.md) · [Contributing](CONTRIBUTING.en.md)

[MIT License](LICENSE) · [Fonts & assets](templates/shell_pixel/assets/credits.en.md)
