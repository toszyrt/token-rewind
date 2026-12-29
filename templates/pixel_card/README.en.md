# Pixel Card (16:9)

[简体中文](README.md)

`pixel-card` turns an annual report into a 1280 × 720 widescreen 16:9 pixel-art card tailored for X / Twitter, GitHub Profile READMEs, blog headers, and chat embeds. It features a dynamic pixel cat emblem (with a golden crown at Lv.8+ and habit-specific accessories like a moon, sun, or twin paws), a full-year heatmap, and hourly/weekday charts.

<p>
  <img src="previews/overview-en.png" width="540" alt="Pixel Card 16:9 preview">
</p>

## Usage

```sh
python3 -B -m token_rewind --lang en --template pixel-card
python3 -B -m token_rewind --lang en --from-summary examples/report.json --template pixel-card --out wrapped/demo
```
