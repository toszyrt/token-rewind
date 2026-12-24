# 换机后补齐历史用量

[English](accounts.en.md) · [项目首页](../README.md) · [统计口径](metrics.md)

默认只读本机记录。在项目根目录运行以下任一命令，`--account` 仅查询指定助手的账号用量，本机扫描范围仍由 `--only` 控制。程序不会向服务商上传本机日志或报告。

```sh
python3 -B -m token_rewind --account codex
python3 -B -m token_rewind --account codex copilot
python3 -B -m token_rewind --account claude_code opencode
python3 -B -m token_rewind --only cursor --account cursor
```

## 账号能补多少

只选本人专用、能明确归属到该助手的账号。同一订阅若也供其他客户端使用，跨助手统计可能重复。通过本机环境变量提供所需密钥，避免粘贴到聊天、命令行参数或仓库。

| 助手 | 准备与范围 |
|---|---|
| [Codex](https://learn.chatgpt.com/docs/app-server) | 用支持 `account/usage/read` 的 Codex CLI 登录 ChatGPT。仅 API Key 登录无法使用。只取服务返回的可选 `dailyUsageBuckets`，日期沿用 `startDate`，不假定为 UTC。返回的日期可能不全，缺少日数据时不会将终身总量计入今年。 |
| [GitHub Copilot](https://docs.github.com/en/rest/billing/usage#get-billing-ai-credit-usage-report-for-a-user) | 核对 `gh` 实际使用的账号，[环境变量](https://cli.github.com/manual/gh_help_environment) `GH_TOKEN`、`GITHUB_TOKEN` 依次优先于已保存的登录凭据。细粒度令牌需要个人 `Plan` 读取权限。仅限个人自付方案，最多 24 个月。[2026-12-01 起](https://docs.github.com/en/billing/tutorials/automate-usage-reporting)只加 `tokenInput` 和 `tokenOutput`，不另加缓存和图片。 |
| [Claude Code](https://platform.claude.com/docs/en/manage-claude/usage-cost-analytics-api) | Claude Console 组织或 Enterprise 使用 `ANTHROPIC_ADMIN_KEY` 和本人的 `TOKEN_REWIND_CLAUDE_ACTOR_ID`。个人订阅和 Team 不支持。仅取最近 365 天内且始于 2026-01-01 00:00 UTC 或之后的完整本地日，时区与 UTC 的偏移须为整小时。 |
| [Cursor](https://cursor.com/docs/account/teams/admin-api) | 需要团队 API 密钥（`read:*`）和本人在团队的成员 ID，个人订阅登录不够。只统计自 2026-07-19 00:00 UTC 起的完整本地日，用量为保守下限。[配置和计量规则](../harnesses/cursor/README.md)。 |
| [OpenCode](https://opencode.ai/docs/console/api/usage-export) | 设置 `TOKEN_REWIND_OPENCODE_KEY` 和 `TOKEN_REWIND_OPENCODE_USER_ID`。需所有者、管理员或服务账号的 `Usage` 读取权限。90 天导出包含今天，最多补 89 个完整 UTC 日。仅使用专供 OpenCode 的成员或服务账号。经 Console 路由其他工具时，导出会包含这些工具的用量，可能重复。 |

## 用旧机器的文件离线补录

[Antigravity 的 /usage](https://antigravity.google/docs/cli/commands/usage/) 展示模型额度，无法据此换算 token。在旧机器导出单个助手的汇总，复制生成的 JSON 到新机器即可。两台机器请使用相同年份和时区。

```sh
# 旧机器
python3 -B -m token_rewind --year 2026 --tz Asia/Shanghai --only antigravity --summary-only

# 新机器，选择 JSON 或 CSV 其中一种
python3 -B -m token_rewind --year 2026 --tz Asia/Shanghai --history antigravity /path/to/old.json
python3 -B -m token_rewind --year 2026 --tz Asia/Shanghai --history antigravity days.csv
```

上例在旧机器上生成 `wrapped/wrapped-2026.json`。把 `/path/to/old.json` 换成复制后的文件路径。新版 JSON 按来源读取 `daily_tokens`。旧版只有一个来源有 token 时才能归属。

CSV 使用 UTF-8，首行固定为 `date,tokens`，每个 ISO 日期只出现一次，用量为非负整数。

```csv
date,tokens
2026-04-01,125000
2026-04-02,87000
```

`--history` 和 `--only` 支持 [全部 24 个助手 ID](../harnesses/README.md)，包括本机仅检测安装痕迹的工具。可为不同助手重复传入 `--history`，每个助手限一份文件。同一助手在 `--account` 和 `--history` 中只能选一种。

## 合并后如何核对

同一助手同一天已有本机计量时，即使只记录了部分用量，也保留本机值并跳过整天的补录。账号日数据还会按来源的日期口径排查重叠。UTC 日跳过当天及跨报告年度的日期。文件沿用原日期，无法重新划分时区。

补录只提供每日 token，不能还原会话、小时分布、模型、缓存和逐次开销。合并报告默认写入 `wrapped/combined/`，可与 `wrapped/` 中的本机报告对照，查看补入量、重叠天数和失败原因。查询失败时保留本机结果。
