# Harness 数据源

[English](README.en.md)

默认语言为中文（`--lang zh`）。使用 `--lang en` 导出英文报告时，`--only` 的 ID 和计量口径保持一致。新增静态提示可使用 [text(zh, en)](../token_rewind/i18n.py) 选择语言。

每个目录对应一个编程助手。点击名称查看来源、去重规则和限制，点击 ID 查看读取代码。`--only` 接受这里的 ID。

## 可以读取用量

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

Cline 和 Roo Code 共享 [编辑器日志解析](./_shared/cline_logs.py)。Codex 的[补充回归测试](codex/test_usage.py)覆盖压缩文件、归档镜像和跨年计数器重置。

## 只能检测安装痕迹

[detection_only.json](detection_only.json) 按 ID 记录命令和本地目录。命令仅用于检查是否存在。可能残留卸载前的配置，无法推断实际使用情况。有同名计量适配器时优先计量。

## 增加助手

从[可运行示例](../examples/example_agent/README.md)开始。每个目录包含 `__init__.py`、`adapter.py`、`test_adapter.py` 和 `README.md`。先在本地核对增量，再按[贡献指南](../CONTRIBUTING.md)接入。所有适配器共享[统计口径](../docs/metrics.md)。

```sh
python3 -B -m token_rewind --list
python3 -B -m unittest discover -s harnesses/codex -t .
```
