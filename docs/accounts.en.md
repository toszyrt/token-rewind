# Fill usage gaps after switching computers

[简体中文](accounts.md) · [Project home](../README.en.md) · [Counting rules](metrics.en.md)

Run `python3 -B -m token_rewind --lang en` from the project root. Token Rewind reads local logs, then tries account queries using existing access. It never signs in automatically, changes permissions or uploads logs or reports.

- Codex needs the `codex` command. GitHub Copilot needs both a detected Copilot installation or profile and the `gh` command. Claude Code, OpenCode and Cursor each need a configured key and your user ID.
- `--only` limits local scans and automatic account queries. `--account` replaces automatic selection with the named accounts. When using both, include all requested accounts in `--only`.
- `--offline` disables account queries and cannot be combined with `--account`. The `--home` and `--history` options disable automatic queries but allow explicit `--account` selections. The `--list`, `--prices` and `--from-summary` commands always run offline.

```sh
python3 -B -m token_rewind --lang en --offline
python3 -B -m token_rewind --lang en --account codex
python3 -B -m token_rewind --lang en --account codex copilot
python3 -B -m token_rewind --lang en --account claude_code opencode
python3 -B -m token_rewind --lang en --only cursor --account cursor
```

## Account coverage

Use only accounts dedicated to your own usage of that assistant. Sharing a subscription across clients can double count usage across assistants. Supply keys through local environment variables. Keep secrets out of chat, command-line arguments and the repository.

| Assistant | Setup and scope |
|---|---|
| [Codex](https://learn.chatgpt.com/docs/app-server) | Sign in with ChatGPT through a Codex CLI that supports `account/usage/read`. API-key-only authentication is unsupported. The adapter reads optional `dailyUsageBuckets`, keeping each `startDate` without assuming UTC. Coverage may be incomplete. Lifetime totals never substitute for daily data. |
| [GitHub Copilot](https://docs.github.com/en/rest/billing/usage#get-billing-ai-credit-usage-report-for-a-user) | Check which account `gh` uses. [Environment variables](https://cli.github.com/manual/gh_help_environment) `GH_TOKEN` and `GITHUB_TOKEN`, in that order, override stored credentials. Fine-grained tokens need user `Plan` read access. Covers up to 24 months of personally billed usage. [Token fields start on 2026-12-01](https://docs.github.com/en/billing/tutorials/automate-usage-reporting). Only `tokenInput` and `tokenOutput` count, without adding cache or images separately. |
| [Claude Code](https://platform.claude.com/docs/en/manage-claude/usage-cost-analytics-api) | For a Claude Console organization or Enterprise, set `ANTHROPIC_ADMIN_KEY` and your own `TOKEN_REWIND_CLAUDE_ACTOR_ID`. Personal and Team plans lack access. Only complete local days within the last 365 days starting on or after 2026-01-01 00:00 UTC qualify. The report time zone must have a whole-hour UTC offset. |
| [Cursor](https://cursor.com/docs/account/teams/admin-api) | Requires a team API key with `read:*` and your team member ID. A personal login alone is insufficient. Counts are a conservative lower bound for complete local days starting on or after 2026-07-19 00:00 UTC. [Setup and counting rules](../harnesses/cursor/README.en.md). |
| [OpenCode](https://opencode.ai/docs/console/api/usage-export) | Set `TOKEN_REWIND_OPENCODE_KEY` and `TOKEN_REWIND_OPENCODE_USER_ID`. Use an owner, admin or service account key with `Usage` read access. The 90-day export includes today, leaving up to 89 complete UTC days. Use a member or service account dedicated to OpenCode. Routing other tools through that account can double count their usage. |

## Import a file offline

[Antigravity’s /usage](https://antigravity.google/docs/cli/commands/usage/) reports model quotas, which cannot recover token counts. Export a single assistant on the old computer and transfer the JSON to the new one. Use the same year and time zone on both.

```sh
# Old computer
python3 -B -m token_rewind --lang en --year 2026 --tz Asia/Shanghai --only antigravity --summary-only

# New computer, choose either JSON or CSV
python3 -B -m token_rewind --lang en --year 2026 --tz Asia/Shanghai --history antigravity /path/to/old.json
python3 -B -m token_rewind --lang en --year 2026 --tz Asia/Shanghai --history antigravity days.csv
```

The export above creates `wrapped/wrapped-2026-en.json`. Replace `/path/to/old.json` with the path to your copy. New summaries have `daily_tokens` for each source. Older summaries work only when a single source has tokens.

UTF-8 CSV imports support two formats:

1. **Daily summary CSV**: Header must be `date,tokens`, listing each ISO date once with a nonnegative integer token count.

```csv
date,tokens
2026-04-01,125000
2026-04-02,87000
```

2. **Cursor personal usage export CSV**: Pass the CSV downloaded from the Cursor dashboard Usage tab directly (containing `Date` and `Total Tokens` columns). Events are converted to the report time zone and aggregated per local day automatically:

```sh
python3 -B -m token_rewind --lang en --history cursor /path/to/usage-events.csv
```

`--history` and `--only` accept [all 25 assistant IDs](../harnesses/README.en.md), including tools with local installation detection only. Repeat `--history` once per distinct assistant. Each assistant can use either `--account` or one history file.

## Verify the merge

For each assistant, any local token count takes precedence for the whole day, even if the local record is incomplete. Account imports also check overlaps using the service’s date basis. UTC reports skip today and dates that cross the report year. File imports retain their original dates and cannot shift usage between time zones.

Daily totals cannot recover sessions, hours, models, cache details or per-request costs. Regular reports, including automatic imports, go to `wrapped/`. Explicit `--account` or `--history` selections use `wrapped/combined/`. An explicit `--out` always takes precedence.

Check the terminal or Markdown report for added tokens, skipped dates and failures. A failed query leaves available results intact. To compare local usage separately, run `python3 -B -m token_rewind --lang en --offline --out wrapped/local`.
