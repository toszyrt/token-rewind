# Gemini CLI

[简体中文](README.md)

The adapter reads JSON and JSONL files recursively under `~/.gemini/tmp/*/chats/`. Antigravity can also create `~/.gemini`, so the reader looks specifically for chat directories.

- **Duplicates.** Merge format migrations and appended updates by message ID. Keep the last valid usage count. Tokens spent before a conversation rewind still count.
- **Usage.** Accept only a positive integer in `tokens.total`. The total already includes reasoning and the cache reads reported in `tokens.cached`.
- **Cost estimate.** Subtract `cached` from `input` to obtain uncached input. Include `thoughts` in output when `input + output + thoughts` equals the total. Use output as recorded when `input + output` already matches and the thought count fits within output. Incomplete or inconsistent counts contribute usage only.
- **Coverage.** Zero or missing totals contribute activity only. A nested directory or a session header with `kind=subagent` identifies a child session.

[Chat recording source](https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/services/chatRecordingService.ts)

[Adapter](adapter.py) · [Synthetic tests](test_adapter.py)
