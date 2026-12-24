# Antigravity

[简体中文](README.md)

The adapter looks under `~/.gemini/antigravity` and `~/.gemini/antigravity-cli` for `brain/*/.system_generated/logs/`. In each directory it chooses one source, trying `transcript.jsonl`, then `transcript_full.jsonl`, then the fragments in `chunks/`.

- **Duplicates.** Desktop and CLI copies share a session ID and `step_index`. For repeated steps, the adapter keeps the highest token count.
- **Usage.** Add `input_tokens`, `cache_read_tokens` and `output_tokens`. A `CHECKPOINT` with usage contributes to the total. Only `USER_INPUT` and `PLANNER_RESPONSE` contribute activity timestamps from the log.
- **Cost estimate.** Uncached input, cache reads and output are separate counts. Only the retained copy of a step contributes to the estimate. If a recorded `total_tokens` disagrees with their sum, the step contributes usage only.
- **Coverage.** The adapter opens `conversation_summaries.db` read-only to identify child sessions. For sessions with only a summary, it records the last input time and leaves usage unknown.

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
