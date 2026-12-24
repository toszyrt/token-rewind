# GitHub Copilot

[简体中文](README.md)

The CLI reader scans `*/events.jsonl` and `*.jsonl` under `~/.copilot/session-state/`. The VS Code and Insiders reader scans `User/workspaceStorage/*/chatSessions/` and `User/globalStorage/emptyWindowChatSessions/`.

- **CLI.** Within each session, deduplicate by `usageId`, then `apiCallId`, then event ID. Checkpoints and shutdown snapshots contribute only the additional usage for a single known day. For sessions spanning multiple days or missing dates, keep the individual calls.
- **Editor.** Only count requests clearly attributed to Copilot. Skip sessions already counted by the CLI, then deduplicate by session and request ID or index. Prefer `modelTotals`. Otherwise count the last call only if both its input and output are available.
- **Cost estimate.** The estimate excludes cache writes and covers only individual CLI `assistant.usage` calls with a model ID and cache details.
- **Coverage.** The sum of `inputTokens` and `outputTokens` includes cache reads and reasoning. Autocomplete and requests with incomplete counts may be missing.

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
