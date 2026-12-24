# Docker Agent

[简体中文](README.md)

The adapter opens `~/.cagent/session.db` read-only and queries `sessions` and `session_items`. When scanning the local profile, `DOCKER_AGENT_DATA_DIR` can override the data directory.

- **Duplicates.** Prefer `message_id`. For an assistant message with no ID that predates its branch, compare timestamp, model, total and cache reads against earlier messages. A match indicates a copy.
- **Usage.** Add input, output, `cached_input_tokens` and `cached_write_tokens`. Reasoning forms part of output. The adapter skips session-wide totals to avoid double counting.
- **Cost estimate.** For each assistant message with a model ID, the estimate prices uncached input, cache reads and output, excluding cache writes.
- **Coverage.** Only messages with a timezone in `message_json.created_at` qualify. A missing input or output count leaves an activity record. Usage stays unknown when the database lacks individual message rows.

[Session documentation](https://docs.docker.com/ai/docker-agent/features/sessions/) · [Usage fields](https://github.com/docker/docker-agent/blob/main/pkg/chat/chat.go)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
