# Harness 数据源

[English](README.en.md)

默认语言为中文（`--lang zh`）。使用 `--lang en` 导出英文报告时，`--only` 的 ID 和计量口径保持一致。新增静态提示可使用 [text(zh, en)](../token_rewind/i18n.py) 选择语言。

`--only` 和离线导入 `--history` 接受全部 25 个助手 ID。运行 `--list` 查看清单。默认尝试用已有授权补齐账号用量，加 `--offline` 禁止查询账号。点击下表中的名称查看来源与限制，点击 ID 查看读取代码。

## 本机可读取用量

| 助手 | ID 与实现 | 典型位置 | 样例 |
|---|---|---|---|
| [Antigravity](antigravity/README.md) | [`antigravity`](antigravity/adapter.py) | `~/.gemini/{antigravity,antigravity-cli}/brain/*/.system_generated/logs` | [测试](antigravity/test_adapter.py) |
| [Claude Code](claude_code/README.md) | [`claude_code`](claude_code/adapter.py) | `~/.claude/projects` | [测试](claude_code/test_adapter.py) |
| [Cline](cline/README.md) | [`cline`](cline/adapter.py) | 编辑器的 `globalStorage/saoudrizwan.claude-dev/tasks` | [测试](cline/test_adapter.py) |
| [Codex](codex/README.md) | [`codex`](codex/adapter.py) | `~/.codex/{sessions,archived_sessions}` | [测试](codex/test_adapter.py) |
| [Docker Agent](docker_agent/README.md) | [`docker_agent`](docker_agent/adapter.py) | `~/.cagent/session.db` | [测试](docker_agent/test_adapter.py) |
| [Gemini CLI](gemini_cli/README.md) | [`gemini_cli`](gemini_cli/adapter.py) | `~/.gemini/tmp/*/chats` | [测试](gemini_cli/test_adapter.py) |
| [GitHub Copilot](copilot/README.md) | [`copilot`](copilot/adapter.py) | `~/.copilot/session-state` 与 VS Code 的 chatSessions | [测试](copilot/test_adapter.py) |
| [OpenCode](opencode/README.md) | [`opencode`](opencode/adapter.py) | `~/.local/share/opencode/opencode.db` | [测试](opencode/test_adapter.py) |
| [Pi](pi/README.md) | [`pi`](pi/adapter.py) | `~/.pi/agent/sessions` | [测试](pi/test_adapter.py) |
| [Roo Code](roo_code/README.md) | [`roo_code`](roo_code/adapter.py) | 编辑器的 `globalStorage/rooveterinaryinc.roo-cline/tasks` | [测试](roo_code/test_adapter.py) |
| [WorkBuddy](workbuddy/README.md) | [`workbuddy`](workbuddy/adapter.py) | `~/.workbuddy/projects` | [测试](workbuddy/test_adapter.py) |

Cline 和 Roo Code 共享 [编辑器日志解析](./_shared/cline_logs.py)。Codex 的[补充回归测试](codex/test_usage.py)覆盖压缩文件、归档镜像和跨年计数器重置。

## 本机仅检测安装痕迹

[detection_only.json](detection_only.json) 按 ID 记录命令和本地目录。命令仅用于检查是否存在。可能残留卸载前的配置，无法推断实际使用情况。有同名计量适配器时优先计量。

## 账号补录

自动补录支持 [Codex](codex/account.py)、[GitHub Copilot](copilot/account.py)、[Claude Code](claude_code/account.py)、[OpenCode](opencode/account.py) 和 [Cursor 团队成员](cursor/README.md)。用 `--account` 指定要查询的账号。Cursor 本机仅检测安装痕迹。使用前请核对[账号权限、日期范围与重复计数风险](../docs/accounts.md)。

## 增加助手

从[可运行示例](../examples/example_agent/README.md)开始。本机计量包包含 `__init__.py`、`adapter.py`、`test_adapter.py` 和 `README.md`。账号补录另放 `account.py` 与 `test_account.py`。按[贡献指南](../CONTRIBUTING.md)接入，所有适配器共享[统计口径](../docs/metrics.md)。

```sh
python3 -B -m token_rewind --list
python3 -B -m unittest discover -s harnesses/codex -t .
```
