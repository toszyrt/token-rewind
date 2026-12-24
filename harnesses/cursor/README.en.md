# Cursor

[简体中文](README.md)

Cursor supplies daily token totals for one team member. Local detection checks installation traces. With both variables below configured, regular scans automatically try the Cursor account API. This feature requires team API access. A personal subscription login alone cannot provide it.

Set both environment variables with your local secret manager. Keep the key out of prompts and command lines.

- `TOKEN_REWIND_CURSOR_KEY` holds a team API key with the `read:*` scope.
- `TOKEN_REWIND_CURSOR_USER_ID` holds your own `user_…` member ID for that team. Ask your administrator for it. Email addresses and numeric IDs do not work.

To query only the Cursor account while retaining other assistants’ local records, run this from the project root.

```sh
python3 -B -m token_rewind --lang en --account cursor
```

The [billing API](https://cursor.com/docs/account/teams/admin-api) also labels earlier Grok Bot activity as Cursor. The reader includes only completed local days in the selected year that start on or after July 19, 2026 at 00:00 UTC. In UTC+8, the first eligible day is July 20.

Only `cursor` items with `chargeCategory=usage` billed to that user qualify. The API does not specify whether cache meters overlap the prompt count. Each item contributes **max(prompt, cache read, cache write) + completion** as a conservative lower bound. Actual usage may be higher. Requests, charges, credit grants and adjustments never count as tokens.

The reader queries windows of up to 31 days, 500 items per page and up to 60 requests per minute. It discards the whole Cursor import on rate limits, duplicate billing IDs, unexpected members or more than 600 pages. Only daily totals reach reports. Keys, member information and billing details stay out of them.

[Account import rules](../../docs/accounts.en.md) · [Reader](account.py) · [Offline tests](test_account.py)
