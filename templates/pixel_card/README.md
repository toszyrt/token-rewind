# Pixel Card · 16:9 横版分享卡

[English](README.en.md)

`pixel-card` 将年度汇总绘制成一张 1280 × 720 的 16:9 横版像素卡片，专为 X / Twitter、GitHub Profile README、博客封面与聊天群横屏预览设计。内置动态像素猫徽章（Lv.8 及以上自动佩戴金色皇冠，不同习惯附带月亮、朝阳、分身等专属彩蛋）、全年热力图与分时/星期分布。

<p>
  <img src="previews/overview.png" width="540" alt="Pixel Card 16:9 横版分享卡预览">
</p>

## 使用方式

```sh
python3 -B -m token_rewind --template pixel-card
python3 -B -m token_rewind --from-summary examples/report.json --template pixel-card --out wrapped/demo
python3 -B -m token_rewind --from-summary examples/report.json --template pixel-card --lang en --out wrapped/demo
```
