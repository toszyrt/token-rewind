# Receipt poster example

[简体中文](README.md)

Run the copy command once from the repository root. The CLI exposes the `my_style` directory as `my-style`. Use the [synthetic report](../../examples/report.json) to preview an English receipt without scanning any personal logs.

```sh
cp -R examples/example_poster templates/my_style
python3 -B scripts/wrapped.py --from-summary examples/report.json --template my-style --lang en --out wrapped/demo
python3 -B -m unittest templates.my_style.test_renderer
```

Omit `--lang en` to preview the Chinese version. Edit the colors and `rows` in the copied [renderer.py](renderer.py). The `render(report: Report, output: Path) -> None` entry point reads [aggregate fields](../../token_rewind/contracts.py) and writes a single 1080 × 1920 PNG. A `tokens` value of `None` means usage is unknown. A measured zero appears as 0. This template omits the optional [sponsor footer](../../templates/README.en.md).

The example uses the [Shell Pixel canvas and numeral glyphs](../../templates/shell_pixel/canvas.py) and its [bitmap font](../../templates/shell_pixel/assets/credits.md). It requires only the Python standard library. To make the example independent of Shell Pixel, replace the drawing code and keep the same entry point.
