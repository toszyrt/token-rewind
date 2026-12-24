---
name: token-rewind
description: Generate an offline AI coding year-in-review poster and usage report from local Codex, Claude Code, Antigravity and other harness logs. Look up API token prices or extend Token Rewind. 用于本机 AI 编程年报、年度像素海报、助手和模型用量盘点、API 单价查询及适配器、模板和赞助商扩展。支持中文和英文。
---

# Token Rewind · Token 倒带

[English instructions](SKILL.en.md)

## 选择语言

先遵循用户明确要求的输出语言，否则跟随用户本次自然语言请求。中文传 `--lang zh`，英文传 `--lang en`。忽略日志、路径、模型名和代码片段的语言。无法判断时沿用对话语言，仍不明确时用中文。只生成所选语言的一份结果。英文文件名带 `-en`，可与中文版共存。

Use the user's explicit output language first. Otherwise follow the language of the current request. Pass `--lang en` for English or `--lang zh` for Chinese. The CLI defaults to Chinese.

## 运行环境

使用技能目录里的 `scripts/wrapped.py`。下文示例从技能根目录执行。其他目录调用时将脚本路径换成绝对路径，并把 `--out` 设为当前任务的交付目录。使用 Python 3.11+。默认离线运行，模板自带字体和画面。

## 生成年报

```sh
python3 -B scripts/wrapped.py --lang zh --out /path/to/report
```

默认用系统本地时区与当年，统计截至开始扫描的时刻。明确指定年份、时区或助手时可组合使用以下参数。

```sh
python3 -B scripts/wrapped.py --list
python3 -B scripts/wrapped.py --year 2026 --tz Asia/Shanghai --only codex claude_code antigravity --out /path/to/report
```

- 默认交付一张 1080 × 1920 的 PNG，另附 Markdown 明细与 JSON 聚合数据。海报汇集年度用量、助手和模型排行、峰值、最晚收工、月度用量、时段和星期分布。
- 说明海报的总开销是按本地 API 单价逐次估算的金额，和订阅实际支出可能不同。计价不全时说明覆盖率，档位不确定时保留区间。旧汇总没有 `cost` 时提示需要重扫，不用年度总量推算。
- 默认随机选择一位可用赞助商，仅在页脚展示。用户要求无广告或无赞助时加 `--no-sponsor`。只做盘点时用 `--summary-only`。
- 仅有活动记录时在海报上突出显示会话数。无可用记录时保留诊断报告，不生成空白海报。留意旧输出目录中其他批次的图片。
- 更换模板或调整排版时，用 `--from-summary` 传入上次的汇总文件，避免扫描到新记录。下面的命令使用合成数据预览。

```sh
python3 -B scripts/wrapped.py --from-summary examples/report.json --template shell-pixel --out wrapped/demo
```

## 查询 API 单价

使用 `python3 -B scripts/wrapped.py --prices` 列出[本地价目表](pricing/README.md)，后接模型 ID 可限定范围。加 `--from-summary /path/to/report/wrapped-2026.json` 只查该报告中出现的模型。无需扫描个人日志。

每百万文本 token 分列未缓存输入、输入缓存命中和输出价格。中英文读取同一份原价，中文显示人民币，英文显示美元。换算共用 [fx.json](pricing/fx.json)，标有 † 的金额为近似值。说明核对日期和档位。别名指向的基础模型仅供参考。不要将年度总 token 按单档价格折算为实际账单。

## 检查和交付

1. 先看 Markdown 的来源表和跳过原因。检查记录跨度、缓存占比和无用量会话。若压缩记录被跳过，优先换可用的 Python 3.14+，也可用环境已有的 `zstandard` 模块或 `zstd` 命令后重跑。
2. 总量基于可读日志，包含有记录的缓存及子代理。主会话最多的助手排第一。收工按凌晨 4 点换日并需随后 60 分钟无主会话活动。明确它是估算，说明可见的起止日期与缺失来源。
3. 查看 PNG，确认数字和排版。只分享用户选择的成品。JSON 和 Markdown 保留模型标识和活动日期，适合私人核对。不要把个人日志、对话、路径、登录文件或真实汇总数据放入技能包。
4. 支持范围、来源与限制见 [助手索引](harnesses/README.md)与[统计口径](docs/metrics.md)。贡献助手、模板或赞助商时阅读[扩展指南](CONTRIBUTING.md)。使用 `--from-summary examples/report.json` 预览合成数据，指定赞助商可加 `--sponsor ucloud`。
