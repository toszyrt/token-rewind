# 收据风海报示例

[English](README.en.md)

在仓库根目录复制一次，目录名 `my_style` 会自动变成命令行选项 `my-style`。用[合成数据](../../examples/report.json)预览，无需扫描本机记录。默认使用中文，加 `--lang en` 可生成英文收据。

```sh
cp -R examples/example_poster templates/my_style
python3 -B scripts/wrapped.py --from-summary examples/report.json --template my-style --out wrapped/demo
python3 -B -m unittest templates.my_style.test_renderer
```

在新目录的 [renderer.py](renderer.py) 中修改配色和 `rows`。入口 `render(report: Report, output: Path) -> None` 读取[汇总字段](../../token_rewind/contracts.py)，写出一张 1080 × 1920 的 PNG。`tokens` 为 `None` 表示缺少计量数据，数值 0 会照常显示。示例省略了可选的[赞助页脚](../../templates/README.md)。

示例复用 [Shell Pixel 的画布和数字字形](../../templates/shell_pixel/canvas.py)及其[点阵字体](../../templates/shell_pixel/assets/credits.md)，仅需 Python 标准库。若要移除对 Shell Pixel 的依赖，可替换绘图实现，保留入口签名。
