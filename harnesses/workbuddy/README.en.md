# WorkBuddy

Reads `~/.workbuddy/projects/**/*.jsonl` recursively. Under each workspace folder, main sessions are `<workspace>/<session>.jsonl` and subagent sessions are `<workspace>/<session>/subagents/agent-*.jsonl`.

- **Duplicates.** Deduplicate by each model response's `providerData.messageId`. When a response is written more than once, keep the record with the highest usage. Break ties by preferring a main session, then a later timestamp.
- **Usage.** Add `input_tokens` and `output_tokens` from `message.usage`. `input_tokens` already includes `cache_read_input_tokens`; when the cache field is missing, count it as zero.
- **Cost estimate.** Each response keeps separate uncached input, cache reads and output. If `total_tokens` disagrees with input plus output, keep the usage but skip this response's cost estimate.
- **Coverage.** Usage comes from `function_call` or assistant `message` records carrying `message.usage`. Sibling records for the same step and tool results are not counted again. Logs under `subagents` are counted as child sessions. Rejected or interrupted requests without `message.usage` contribute no usage, and only local logs are covered, not cloud history.

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
