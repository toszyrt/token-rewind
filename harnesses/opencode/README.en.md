# OpenCode

[简体中文](README.md)

The adapter opens `~/.local/share/opencode/opencode.db` read-only. When scanning the local profile, `XDG_DATA_HOME` can override `~/.local/share`, or `OPENCODE_DB` can specify the database directly.

- **Duplicates.** Read v2 `session_message` rows before v1 `message` rows and merge by message ID. A message that predates its branch counts as a copy if its send time, completion time, model and total match a previous record.
- **Usage.** Prefer a positive `tokens.total`. Otherwise add input, output, cache reads and cache writes. Version 2 also adds reasoning. Version 1 providers disagree about how to count reasoning, so the adapter skips usage when reasoning is nonzero and a valid total is missing.
- **Cost estimate.** The estimate counts reasoning once, excludes cache writes and skips assistant messages whose model ID is missing or whose counts do not add up.
- **Coverage.** Legacy JSON directories provide installation detection only. If the write-ahead log exists but the shared memory file is missing, pending database changes may be absent from the report.

[Message tables](https://github.com/anomalyco/opencode/blob/dev/packages/core/src/session/sql.ts) · [Usage schema](https://github.com/anomalyco/opencode/blob/dev/packages/schema/src/token-usage.ts)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
