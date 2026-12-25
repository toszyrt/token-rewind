# Harnesses and data sources

[简体中文](README.md)

`--only` and offline `--history` imports accept all 25 assistant IDs. Run `--list` for the full list. By default, scans try to fill gaps from authorized accounts. Add `--offline` to skip account queries. Each assistant name below links to its package notes and each ID links to the reader.

## Local usage records

| Assistant | ID and implementation | Typical location | Synthetic data |
|---|---|---|---|
| [Antigravity](antigravity/README.en.md) | [`antigravity`](antigravity/adapter.py) | `~/.gemini/{antigravity,antigravity-cli}/brain/*/.system_generated/logs` | [Tests](antigravity/test_adapter.py) |
| [Claude Code](claude_code/README.en.md) | [`claude_code`](claude_code/adapter.py) | `~/.claude/projects` | [Tests](claude_code/test_adapter.py) |
| [Cline](cline/README.en.md) | [`cline`](cline/adapter.py) | Editor `globalStorage/saoudrizwan.claude-dev/tasks` | [Tests](cline/test_adapter.py) |
| [Codex](codex/README.en.md) | [`codex`](codex/adapter.py) | `~/.codex/{sessions,archived_sessions}` | [Tests](codex/test_adapter.py) |
| [Docker Agent](docker_agent/README.en.md) | [`docker_agent`](docker_agent/adapter.py) | `~/.cagent/session.db` | [Tests](docker_agent/test_adapter.py) |
| [Gemini CLI](gemini_cli/README.en.md) | [`gemini_cli`](gemini_cli/adapter.py) | `~/.gemini/tmp/*/chats` | [Tests](gemini_cli/test_adapter.py) |
| [GitHub Copilot](copilot/README.en.md) | [`copilot`](copilot/adapter.py) | `~/.copilot/session-state` and VS Code `chatSessions` | [Tests](copilot/test_adapter.py) |
| [OpenCode](opencode/README.en.md) | [`opencode`](opencode/adapter.py) | `~/.local/share/opencode/opencode.db` | [Tests](opencode/test_adapter.py) |
| [Pi](pi/README.en.md) | [`pi`](pi/adapter.py) | `~/.pi/agent/sessions` | [Tests](pi/test_adapter.py) |
| [Roo Code](roo_code/README.en.md) | [`roo_code`](roo_code/adapter.py) | Editor `globalStorage/rooveterinaryinc.roo-cline/tasks` | [Tests](roo_code/test_adapter.py) |
| [WorkBuddy](workbuddy/README.en.md) | [`workbuddy`](workbuddy/adapter.py) | `~/.workbuddy/projects` | [Tests](workbuddy/test_adapter.py) |

Cline and Roo Code share an [editor log parser](_shared/cline_logs.py). The [additional Codex tests](codex/test_usage.py) cover compressed logs, archived copies and counter resets across year boundaries.

## Local installation detection only

[detection_only.json](detection_only.json) maps tool IDs to command names and local paths. The scanner checks whether a command exists without running it. Leftover settings can survive an uninstall. Detection alone tells us nothing about usage. An adapter with the same ID takes precedence over the detection record.

## Account imports

Automatic imports support [Codex](codex/account.py), [GitHub Copilot](copilot/account.py), [Claude Code](claude_code/account.py), [OpenCode](opencode/account.py) and [Cursor team members](cursor/README.en.md). Use `--account` to query only the named accounts. Local scans only detect Cursor installations. Check [permissions, date limits and double-counting risks](../docs/accounts.en.md) first.

## Add a harness

Start with the [working example](../examples/example_agent/README.en.md). Local readers use `__init__.py`, `adapter.py`, `test_adapter.py` and `README.md`. Account imports use `account.py` and `test_account.py`. Follow the [contribution guide](../CONTRIBUTING.en.md) and shared [counting rules](../docs/metrics.en.md).

The CLI defaults to Chinese (`--lang zh`). Use `--lang en` for English output. The language leaves harness IDs and counting rules unchanged. Choose fixed diagnostics with [text(zh, en)](../token_rewind/i18n.py) before sending them to the event sink.

```sh
python3 -B -m token_rewind --lang en --list
python3 -B -m unittest discover -s harnesses/codex -t .
```
