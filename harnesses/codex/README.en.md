# Codex

[简体中文](README.md)

The adapter reads `.jsonl` and `.jsonl.zst` files recursively under `~/.codex/sessions/` and `~/.codex/archived_sessions/`. When scanning the local profile, `CODEX_HOME` can override the root directory.

- **Per-response usage.** Prefer `token_usage_record` and deduplicate by `response_id`. If the ID is missing, compare session, timestamp, turn and total. Use `usage.total_tokens` when present, otherwise add input and output. The total already includes cached input and reasoning.
- **Older logs.** Use `token_count` only when the entire file lacks valid per-response records. Prefer `last_token_usage` for the first snapshot or after a counter reset. Otherwise take the difference between successive totals and skip repeated snapshots.
- **Cost estimate.** Cache reads come out of the input count. Output already includes reasoning. Where cache writes are recorded, the explicit total determines whether input includes writes. Writes stay separate. Older snapshots contribute a price breakdown only when `last_token_usage` matches the usage delta and any known cache delta.
- **Coverage.** Only the first session metadata record identifies the session. Agent-created threads and subagents count as child sessions. The adapter excludes automated approvals. Compressed logs require Python 3.14+ with `compression.zstd`, the `zstandard` package or the `zstd` command.

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py) · [Year boundaries and mirrored logs](test_usage.py)
