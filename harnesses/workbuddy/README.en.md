# WorkBuddy

Reads `~/.workbuddy/projects/**/*.jsonl` recursively. Under each workspace folder, main sessions are `<workspace>/<session>.jsonl` and subagent sessions are `<workspace>/<session>/subagents/agent-*.jsonl`.

- **Duplicates.** Deduplicate by `providerData.messageId`, falling back to the record's `id`. Convert Unix seconds, milliseconds and ISO timestamps with a time zone to Unix seconds first. Skip invalid timestamps. Keep the record with the highest usage. Break ties by preferring a main session, then a later timestamp.
- **Usage.** Add `input_tokens` and `output_tokens` from `message.usage`. `input_tokens` already includes `cache_read_input_tokens`; when the cache field is missing, count it as zero.
- **Cost estimate.** Each response keeps separate uncached input, cache reads and output. If `total_tokens` disagrees with input plus output, keep the usage but skip this response's cost estimate.
- **Coverage.** Only `function_call` and `message` records with `message.usage` count. Records may omit the role. Explicit non-assistant roles, tool results and reasoning steps are excluded. Only files matching the subagent path above count as child sessions. The adapter reads local logs only and does not query cloud history.

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
