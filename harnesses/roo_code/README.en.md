# Roo Code

[简体中文](README.md)

For VS Code and compatible editors, the adapter reads `ui_messages.json` under `User/globalStorage/rooveterinaryinc.roo-cline/tasks/<task ID>/`.

- **Duplicates.** Merge copies across editors by task ID. Within each task, keep the last valid record for each `api_req_started` timestamp in milliseconds.
- **Usage.** Add `tokensIn` and `tokensOut`. Roo Code already includes cached input in `tokensIn`, so adding cache reads or writes again would inflate the total.
- **Cost estimate.** The adapter separates and excludes cache writes, but without a model ID it can report only token usage.
- **Coverage.** Only UI records with complete counts qualify. The reader keeps usage and request times and leaves the model name blank.

[Shared parser](../_shared/cline_logs.py) · [Usage calculation](https://github.com/RooCodeInc/Roo-Code/blob/main/src/shared/cost.ts)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
