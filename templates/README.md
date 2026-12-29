# 海报模板

[English](README.en.md)

默认使用中文（`--lang zh`）。指定 `--lang en` 时，Shell Pixel 将[英文海报](shell_pixel/previews/overview-en.png)写入 `wrapped-YYYY-shell-pixel-en.png`。从现有汇总重绘只需追加 `--lang en`。

每个模板将一份 [Report](../token_rewind/contracts.py) 绘制成一张 1080 × 1920 的 PNG。用[合成样例](../examples/report.json)开发，无需安装任何编程助手。图片、字体、许可和渲染测试随模板存放。

| 命令行 ID | 目录与教程 | 尺寸与输出 |
|---|---|---|
| `shell-pixel` | [shell_pixel/](shell_pixel/README.md) | 1080 × 1920 夜景像素风，含年度称号、用量排行、全年热力图和时段分布，支持赞助页脚 |
| `receipt` | [receipt/](receipt/README.md) | 1080 × 1920 赛博热敏小票，含锯齿撕纸边、模型清单、缓存命中率、Token 换算与像素条形码 |
| `pixel-card` | [pixel_card/](pixel_card/README.md) | 1280 × 720 横版 16:9 分享卡，带动态像素猫徽章（Lv.8+ 皇冠及习惯彩蛋），适配 X 与 GitHub README |

传入 `--template all` 可一次渲染全部已安装的模板。

<p>
  <img src="shell_pixel/previews/overview.png" width="260" alt="Shell Pixel 年度海报预览">
  <img src="receipt/previews/overview.png" width="260" alt="Receipt 赛博小票预览">
</p>
<p>
  <img src="pixel_card/previews/overview.png" width="528" alt="Pixel Card 16:9 横版分享卡预览">
</p>

## 添加模板

本地化文案使用 [token_rewind.i18n](../token_rewind/i18n.py) 的 `text(zh, en)`。测试中可以用 `with language("en"):` 单独检查英文布局。

```sh
cp -R examples/example_poster templates/my_style
python3 -B -m token_rewind --list
python3 -B -m token_rewind --from-summary examples/report.json --template my-style --out wrapped/demo
python3 -B -m unittest templates.my_style.test_renderer
```

从[收据示例](../examples/example_poster/renderer.py)里的 `render(report, output)` 开始。`output` 是 PNG 文件的 `Path`。模板目录名中的下划线在命令行会变成短横线。

- 每个目录保留 `__init__.py`、`renderer.py`、`test_renderer.py`、`README.md`，自定义素材放在 `assets/`。
- 赞助为可选功能。需要时在 `renderer.py` 声明 `SUPPORTS_SPONSOR = True`，入口改为 `render(report, output, *, sponsor=None)`。收到 [Sponsor](../token_rewind/contracts.py) 时只在[页脚](shell_pixel/sponsorship.py)展示。未声明时始终使用两个参数。
- 保持输入只读，允许 `tokens`、`latest` 和 `peak` 为空。分享图应隐藏陌生模型别名，不能把目录或会话 ID 绘入图片或元数据。检查闰年、长标签、只含活动记录及无赞助时的版面。
