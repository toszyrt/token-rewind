# Shell Pixel

[简体中文](README.md)

The `shell-pixel` template renders one 1080 × 1920 pixel-art poster from a yearly summary. Preview the [English](previews/overview-en.png) and [Chinese](previews/overview.png) versions.

- **Usage and activity.** Total tokens, estimated API cost, main and child sessions, model count, active days and longest streak.
- **Assistants and models.** Each assistant's share of main sessions and a model ranking by token usage.
- **Coding habits.** Peak day, estimated latest sign-off, annual heatmap, time of day and day of the week.

Below the illustration, the [level and title](../../token_rewind/awards.py) appear on the left and the API cost estimate on the right. Habits determine the title. The estimate determines the level, from Lv.1 to Lv.10. Without an estimate, the title appears alone.

The heatmap always spans the year. Gold marks the peak. Activity-only reports show session counts and active dates. Daily-only reports show source shares, top dates and weekday versus weekend usage. See [how metrics work](../../docs/metrics.en.md) for definitions.

Regenerate both README examples with `make previews`. Then use `make test` to compare the published pixels with a fresh export.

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
| Annual heatmap, time of day and weekday patterns | [rhythm.py](rhythm.py) |
| Palette, icons, title bar and angled repository watermark | [style.py](style.py) |
| Glyphs, numbers, drawing and PNG encoding | [canvas.py](canvas.py) |
| Sponsor copy and QR placement | [sponsorship.py](sponsorship.py) reads brand data supplied from the [sponsor directory](../../sponsors/README.en.md) |
| Input examples and regression tests | [test_renderer.py](test_renderer.py) |

Coordinates are in pixels, starting at the top left. The text position marks the vertical center of the character cell. Test missing values, long names and sensitive aliases when adding fields. Compare `--sponsor ucloud` with `--no-sponsor` in both languages. Both charts use the same width and baseline. The detailed report retains the date range and estimation notes.

## Assets

The [night illustration](assets/night.bmp) is a 1080 × 360 uncompressed 24-bit BMP stored top to bottom. Preserve that format when replacing it. The template includes a bitmap font and needs no system fonts. See the [asset credits](assets/credits.en.md) for provenance. Distribute the [font license](assets/OFL.txt) and [upstream licenses](assets/LICENSES/) with the assets.
