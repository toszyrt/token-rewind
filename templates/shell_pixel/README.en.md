# Shell Pixel

[简体中文](README.md)

The `shell-pixel` template renders one 1080 × 1920 pixel-art poster from a yearly summary. Preview the [English](previews/overview-en.png) and [Chinese](previews/overview.png) versions.

- **Usage and activity.** Total tokens, estimated API cost, main and child sessions, model count, active days and longest streak.
- **Assistants and models.** Each assistant's share of main sessions and a model ranking by token usage.
- **Coding habits.** Peak day, estimated latest sign-off, monthly usage, time of day and day of the week.

When three or fewer months have measured usage, the poster shows each month. Otherwise it highlights only the busiest month. For activity-only reports, the poster emphasizes session count. See [how metrics work](../../docs/metrics.en.md) for definitions.

## Preview locally

Run these commands from the repository root. The [synthetic example](../../examples/report.json) lets you inspect the layout without reading personal logs.

```sh
python3 -B scripts/wrapped.py --from-summary examples/report.json --template shell-pixel --lang en --out wrapped/demo
python3 -B -m unittest templates.shell_pixel.test_renderer
```

The English filename is `wrapped-YYYY-shell-pixel-en.png`. Omit `--lang en` to render the default Chinese version.

## Where to make changes

| Change | File |
|---|---|
| Section order | `render` in [renderer.py](renderer.py) |
| Totals, assistant shares, model rankings, peak usage and sign-off | [overview.py](overview.py) |
| Monthly usage, time of day and weekday patterns | [rhythm.py](rhythm.py) |
| Palette, icons, title bar and angled repository watermark | [style.py](style.py) |
| Glyphs, numbers, drawing and PNG encoding | [canvas.py](canvas.py) |
| Sponsor copy and QR placement | [sponsorship.py](sponsorship.py) reads brand data supplied from the [sponsor directory](../../sponsors/README.en.md) |
| Input examples and regression tests | [test_renderer.py](test_renderer.py) |

Coordinates are in pixels, starting at the top left. The text position marks the vertical center of the character cell. Test missing values, long names and sensitive aliases when adding fields. Compare `--sponsor ucloud` with `--no-sponsor` in both languages. Both charts use the same width and baseline. The detailed report retains the date range and estimation notes.

## Assets

The [night illustration](assets/night.bmp) is a 1080 × 360 uncompressed 24-bit BMP stored top to bottom. Preserve that format when replacing it. The template includes a bitmap font and needs no system fonts. See the [asset credits](assets/credits.en.md) for provenance. Distribute the [font license](assets/OFL.txt) and [upstream licenses](assets/LICENSES/) with the assets.
