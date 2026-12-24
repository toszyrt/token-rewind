# Token Rewind · Token 倒带

[English](README.en.md)

把这一年的 AI 编程记录做成一张手机海报。看看你最常用哪个助手、哪天消耗的 token 最多、最晚几点收工。

## 复制提示词

复制给 Codex、Claude Code 或 Antigravity 等能在本机运行命令的助手。

```text
用 https://github.com/toszyrt/token-rewind 把我今年的 AI 编程记录做成一张海报。
```

已安装 [Skill](SKILL.md) 或已有本地项目时，可将网址换成 `$token-rewind` 或项目路径。

<p>
  <a href="templates/shell_pixel/previews/overview.png"><img src="templates/shell_pixel/previews/overview.png" width="360" alt="像素夜景中的年度编程海报，展示 token 总量、助手与模型排行、峰值和时段分布"></a>
</p>

点击图片可查看原图。[Shell Pixel 模板](templates/shell_pixel/README.md)使用[合成数据](examples/report.json)生成此示例。

## 年度称号和等级

插画下方左侧是等级和称号，右侧是 API 估价。示例里用过 4 个助手，获得「多面手」称号。按本机明细估算的 API 开销为 ¥4,396.49，对应 **Lv.6**。

称号取决于使用习惯。**Lv.1 至 Lv.10** 按 API 估价划分，无法估价时只显示称号。右上角的里程碑单独按年度 token 总量计算。全年热力图每天一格，金色标出峰值日。[查看等级门槛与称号规则](docs/metrics.md#年度称号和等级)。

## 直接运行

在项目根目录使用 Python 3.11+。常规运行只需标准库。

```sh
# 先用示例预览，不扫描个人记录
python3 -B -m token_rewind --from-summary examples/report.json --out wrapped/demo

# 查看可用助手、检测项、模板和赞助商
python3 -B -m token_rewind --list

# 按系统本地时间统计今年的所有助手
python3 -B -m token_rewind

# 指定年份、时区和助手
python3 -B -m token_rewind --year 2026 --tz Asia/Shanghai --only codex claude_code antigravity
```

默认输出中文（`--lang zh`）。完整年报保存在 `wrapped/`，包括一张 PNG、Markdown 明细和 JSON 汇总。加 `--lang en` 导出英文版，文件名带 `-en`，两种语言可放在同一目录。`python3 -B scripts/wrapped.py` 兼容相同参数。

| 想做什么 | 参数 |
|---|---|
| 只生成明细和汇总 | `--summary-only` |
| 用已有汇总重绘英文海报 | `--from-summary wrapped/wrapped-2026.json --lang en` |
| 读取离线用户目录并指定输出位置 | `--home /path/to/profile --out /path/to/report` |
| 关闭赞助或指定赞助商预览 | `--no-sponsor` 或 `--sponsor ucloud` |

读取 Codex 的 `.zst` 压缩日志需要 Python 3.14+ 的 `compression.zstd`、`zstandard` 包或本机的 `zstd` 命令。

## 换机后补齐用量

默认只读本机。用 `--account` 联网查询指定助手的账号，或用 `--history` 离线导入旧机器的 JSON 汇总或每日 CSV。两种方式都只补同一助手没有本机计量的日期。

```sh
python3 -B -m token_rewind --account codex
python3 -B -m token_rewind --history antigravity /path/to/old.json
```

账号补录支持 Codex、GitHub Copilot、Claude Code、OpenCode 和 Cursor，能查到的日期取决于账号权限和服务商。合并结果默认写入 `wrapped/combined/`。补入量计入总量和每日统计，会话、模型、小时分布和费用估算仍依赖本机明细。[查看权限、导出步骤与去重规则](docs/accounts.md)。

## 离线查单价

Markdown 会列出本次出现的模型的 [API 参考单价](pricing/README.md)，按每百万 token 分列普通输入、缓存命中输入和输出。单独查询无需读取本机日志。

```sh
python3 -B -m token_rewind --prices
python3 -B -m token_rewind --prices qwen-plus deepseek-flash
python3 -B -m token_rewind --lang en --prices --from-summary examples/report.json
```

每个模型的每个档位只保存一份官方原币报价。中文显示人民币（CNY），英文显示美元（USD），需要换算时共用 [fx.json](pricing/fx.json) 中的汇率。切换语言不会更换计费地区。海报只估算能计价的请求，已计价的 token 数见明细。实际支付金额还受订阅和优惠影响。[查看估算方法](docs/metrics.md#api-开销估算)。

## 覆盖范围和隐私

[用量适配器](harnesses/README.md)覆盖 Codex、Claude Code、Antigravity、GitHub Copilot、Gemini CLI、OpenCode、Pi、Cline、Roo Code 和 Docker Agent。[仅检测清单](harnesses/detection_only.json)中的工具在本机只检查安装痕迹，也可用每日 CSV 补录。

- 已清理的日志、远端历史和缺失字段可能让统计偏低。总量包含可核实的缓存读取与子会话用量。最晚收工是估算值，详见[统计口径](docs/metrics.md)。
- 只有活动记录时，海报突出显示会话数。没有活动时只输出诊断报告，已有图片会保留。分享前请核对文件名和年份。
- 扫描、汇总和绘图都在本机完成。分享前先检查 PNG，含日期和模型标识的 JSON 与 Markdown 建议留在本机。默认页脚随机展示一位可用赞助商，二维码使用固定链接，不携带个人用量。

## 扩展项目

| 目标 | 开发指南 | 参考实现 |
|---|---|---|
| 接入新助手 | [助手目录](harnesses/README.md) | [JSONL 适配器与测试](examples/example_agent/README.md) |
| 设计新海报 | [模板目录](templates/README.md) | [收据模板](examples/example_poster/README.md) |
| 更新模型单价 | [价格目录](pricing/README.md) | [OpenAI 单价](pricing/openai/rates.csv) |
| 添加赞助商 | [赞助目录](sponsors/README.md) | [UCloud 配置](sponsors/ucloud/sponsor.json) |
| 理解统计流程 | [核心代码](token_rewind/) | [字段定义](token_rewind/contracts.py) · [报告样例](examples/report.json) |

阅读[贡献指南](CONTRIBUTING.md)，用 `python3 -B -m unittest discover` 离线运行测试。也可用 `make list`、`make demo` 和 `make test`。
