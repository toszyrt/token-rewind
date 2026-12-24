# Claude Code

[简体中文](README.md)

The adapter reads `~/.claude/projects/**/*.jsonl` recursively. When scanning the local profile, `CLAUDE_CONFIG_DIR` can override `~/.claude`.

- **Duplicates.** For assistant messages, try `message.id`, then `requestId`, then `uuid`. Keep the snapshot with the highest usage. Break ties by preferring a main session, then a later timestamp.
- **Usage.** Add input, output, `cache_creation_input_tokens` and `cache_read_input_tokens`. Nested cache-creation details already count toward these totals.
- **Cost estimate.** Each retained assistant message has separate counts for uncached input, cache reads, output and cache writes. Writes stay separate from ordinary input. If a recorded `total_tokens` disagrees with their sum, the message contributes usage only.
- **Coverage.** Filenames, subagent directories and message flags identify child sessions. The adapter skips synthetic responses and user records containing tool results. Some versions store placeholder output counts, which can understate actual usage.

[Usage tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking) · [Cache fields](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
