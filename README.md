# Token Rewind · Token 倒带

[English](README.en.md)

把 Codex、Claude Code、Antigravity 等助手的年度用量做成一张像素海报。看看你最常用哪个模型、哪天消耗的 token 最多、最晚几点收工。

## 复制给你的编程助手

```text
用 https://github.com/toszyrt/token-rewind 汇总本机和已授权账号的用量，生成我今年的 AI 编程海报。
```

默认扫描本机，用已有授权尝试联网补齐缺失日期。同一助手同一天优先采用本机数据，查询失败仍保留本机结果。不会上传本机日志。只想离线统计时，在提示词末尾加上「仅用本机记录」。

<p>
  <a href="templates/shell_pixel/previews/overview.png"><img src="templates/shell_pixel/previews/overview.png" width="360" alt="年度 AI 编程海报，包含称号、等级、用量、模型排行和全年热力图"></a>
</p>

示例使用[合成数据](examples/report.json)。称号取决于使用习惯，Lv.1 至 Lv.10 按本机可计价请求的 API 估价划分，实际费用以账单为准。

## 在终端运行

在项目根目录使用 Python 3.11+，结果保存在 `wrapped/`，包含一张 PNG 海报、Markdown 明细和 JSON 汇总。

```sh
python3 -B -m token_rewind                 # 生成今年的年报
python3 -B -m token_rewind --offline       # 仅用本机记录
python3 -B -m token_rewind --help          # 查看全部选项
```

可加 `--year 2026` 指定年份、`--lang en` 切换为英文和美元、`--no-sponsor` 隐藏赞助信息。

[支持的助手](harnesses/README.md) · [账号补录与换机](docs/accounts.md) · [统计与等级](docs/metrics.md) · [API 单价](pricing/README.md) · [Skill](SKILL.md) · [贡献指南](CONTRIBUTING.md)

[MIT 许可证](LICENSE) · [字体与素材说明](templates/shell_pixel/assets/credits.md)
