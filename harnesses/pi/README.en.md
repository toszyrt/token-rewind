# Pi

[简体中文](README.md)

The adapter reads `~/.pi/agent/sessions/**/*.jsonl` recursively. When scanning the local profile, `PI_CODING_AGENT_DIR` can override `~/.pi/agent`.

- **Duplicates.** Merge forked copies by entry ID, timestamp and type. Prefer the original session, then the earliest available branch. For a missing entry ID, try the response ID, then the model and total.
- **Usage.** Prefer a positive `usage.totalTokens`. Otherwise add input, output, `cacheRead` and `cacheWrite`. Reasoning, image output and one-hour cache writes are breakdowns of these counts.
- **Cost estimate.** The estimate excludes cache writes and covers only assistant messages with a model ID, matching token totals and no image output.
- **Coverage.** Tool results, compaction, branch summaries and extra usage entries require explicit counts. The reader uses `parentSession` to identify forks and never follows file paths from the log.

[Session manager](https://github.com/badlogic/pi-mono/blob/main/packages/coding-agent/src/core/session-manager.ts)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
