# Shell Pixel

[English](README.en.md)

`shell-pixel` 将年度汇总绘制成一张 1080 × 1920 的[夜景像素海报](previews/overview.png)。加 `--lang en` 可生成[英文版](previews/overview-en.png)。

- **用量与活跃度**　累计 token、API 估价、主会话数、子会话数、模型数、活跃天数和最长连续天数。
- **助手与模型**　按主会话数展示常用助手的占比，按 token 用量排列模型。
- **编程习惯**　单日用量峰值、估算的最晚收工时间、全年热力图，以及时段和星期分布。

插画下方左侧展示[等级和称号](../../token_rewind/awards.py)，右侧展示 API 估价。称号反映使用习惯，Lv.1 至 Lv.10 按估价划分。无法估价时保留称号，省略等级。

热力图固定呈现全年，金色标记峰值日。只有活动记录时展示会话数和活动日期。只有日汇总时展示来源占比、高峰日期、工作日与周末用量占比。详见[统计口径](../../docs/metrics.md)。

更新模板后运行 `make previews` 重新生成中英文示例，再运行 `make test` 检查 README 图片与实际导出像素是否一致。

## 在本地预览

在仓库根目录运行以下命令。输入是[合成示例](../../examples/report.json)，无需扫描个人日志。

```sh
python3 -B scripts/wrapped.py --from-summary examples/report.json --template shell-pixel --out wrapped/demo
python3 -B -m unittest templates.shell_pixel.test_renderer
```

## 从哪里开始改

| 想改的内容 | 文件 |
|---|---|
| 调整区块顺序 | [renderer.py](renderer.py) 的 `render` |
| 修改指标、助手占比、模型排行、峰值和收工时间 | [overview.py](overview.py) |
| 调整全年热力图、时段和星期分布 | [rhythm.py](rhythm.py) |
| 配色、图标、标题栏和斜排仓库水印 | [style.py](style.py) |
| 字形、数字、绘图和 PNG 编码 | [canvas.py](canvas.py) |
| 赞助文案和二维码位置 | [sponsorship.py](sponsorship.py)，品牌和链接由[赞助商目录](../../sponsors/README.md)提供 |
| 新增输入样例与回归检查 | [test_renderer.py](test_renderer.py) |

绘图原点在左上角，文字按字符格的纵向中心定位。所有坐标均为像素。新加展示字段时检查缺失值、极长名称和敏感别名。用 `--sponsor ucloud` 和 `--no-sponsor` 分别检查赞助区与无赞助排版。两个图表共用宽度和基线。报告日期和估算口径只出现在明细中。

## 素材

[夜景插画](assets/night.bmp)为 1080 × 360 的 24 位未压缩 BMP，按从上到下的顺序存储。替换时保留该格式。点阵字体随模板提供，无需安装系统字体。字体和插画的来源见[素材记录](assets/credits.md)。分发时请一并保留[字体许可](assets/OFL.txt)及[上游许可](assets/LICENSES/)。
