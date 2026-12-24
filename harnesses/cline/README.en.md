# Cline

[简体中文](README.md)

For VS Code and compatible editors, the adapter reads `ui_messages.json` under `User/globalStorage/saoudrizwan.claude-dev/tasks/<task ID>/`. It tries `api_conversation_history.json` only if the UI file is absent.

- **Duplicates.** Merge copies across editors by task ID. Within each task, keep the last valid record for each `api_req_started` timestamp in milliseconds. The history file uses the assistant message time.
- **Usage.** Add input and output. When `modelInfo.providerId` is `anthropic`, also include cache reads and writes, or `metrics.tokens.cached` for history records.
- **Cost estimate.** The estimate requires a model ID and separate cache counts, excludes cache writes and accepts history records only when cached usage is explicitly zero.
- **Coverage.** The adapter skips request placeholders without counts. Separately reported cache usage can be missing when the provider is unknown.

[Shared parser](../_shared/cline_logs.py) · [Task implementation](https://github.com/cline/cline/blob/main/apps/vscode/src/core/task/index.ts)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
