# Poster templates

[简体中文](README.md)

Each template turns one [Report](../token_rewind/contracts.py) into a single 1080 × 1920 PNG. Develop against the [synthetic report](../examples/report.json) without installing any coding assistants. Keep images, fonts, licenses and rendering tests in the template package.

| CLI ID | Package and guide | Design |
|---|---|---|
| `shell-pixel` | [shell_pixel/](shell_pixel/README.en.md) | Pixel-art night scene with titles, rankings, a yearly heatmap, time-of-day patterns and an optional sponsor footer |

<p>
  <img src="shell_pixel/previews/overview-en.png" width="320" alt="English Shell Pixel year-in-review poster">
</p>

## Preview in English

Chinese is the default (`--lang zh`). The following command writes `wrapped-YYYY-shell-pixel-en.png` using the year in the saved report. It leaves the original JSON and Markdown untouched.

```sh
python3 -B -m token_rewind --from-summary examples/report.json --lang en --out wrapped/demo
```

## Add a template

```sh
cp -R examples/example_poster templates/my_style
python3 -B -m token_rewind --list
python3 -B -m token_rewind --from-summary examples/report.json --template my-style --lang en --out wrapped/demo
python3 -B -m unittest templates.my_style.test_renderer
```

Start with `render(report, output)` in the [receipt example](../examples/example_poster/README.en.md). The `output` argument is a `Path` to the PNG file. The CLI translates underscores in directory names to hyphens.

- Keep `__init__.py`, `renderer.py`, `test_renderer.py` and `README.md` in each package. Place custom assets under `assets/`.
- Select labels using [text(zh, en)](../token_rewind/i18n.py). Test the English layout inside `with language("en"):`. Check long labels, leap years, activity-only reports and the layout without sponsorship.
- To support sponsors, declare `SUPPORTS_SPONSOR = True` in `renderer.py` and use `render(report, output, *, sponsor=None)`. When the CLI supplies a [Sponsor](../token_rewind/contracts.py), show it only in the [footer](shell_pixel/sponsorship.py). Templates without this flag always receive two arguments.
- Treat the report as read-only. Allow `tokens`, `latest` and `peak` to be `None`. Hide unfamiliar model aliases and keep directory names and session IDs out of the image and its metadata.
