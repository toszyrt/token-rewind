# Contributing to Token Rewind

[简体中文](CONTRIBUTING.md)

Use Python 3.11 or newer. Run these commands from the project root to list available extensions, render an English poster from synthetic data, and run the test suite.

```sh
python3 -B -m token_rewind --list
python3 -B -m token_rewind --lang en --from-summary examples/report.json --out wrapped/demo
python3 -B -m unittest discover
```

## Find the right directory

```text
token-rewind/
├── harnesses/                  One package per coding assistant
│   ├── codex/                  Reader, tests and counting rules
│   ├── _shared/                Parsers shared by related assistants
│   └── detection_only.json     Tools detected by installation traces
├── templates/                  One package per poster style
│   └── shell_pixel/            Rendering, layout, assets, previews and tests
├── pricing/                    One directory per API provider
│   └── openai/                 provider.json and rates.csv
├── sponsors/                   One data directory per sponsor
│   └── ucloud/                 sponsor.json and qr.txt
├── token_rewind/               CLI, discovery, aggregation and public types
├── examples/                   Synthetic report, sample adapter and receipt template
├── tests/                      Integration tests and shared test helpers
├── docs/                       Counting rules and history imports
├── scripts/                    Compatibility entry point and QR development tools
├── agents/                     Skill metadata
└── SKILL.md                    Skill instructions
```

The [CLI](token_rewind/cli.py) uses the [catalog](token_rewind/catalog.py) to find extensions. Each adapter sends usage increments to an [EventSink](token_rewind/contracts.py). The [collector](token_rewind/collect.py) isolates failures by source, and [metrics.py](token_rewind/metrics.py) combines the results into a single report. Markdown looks up model IDs in a local price table. Templates receive the aggregate report and, optionally, a sponsor at render time.

- `--list` reads the extension directories and detection settings without scanning logs.
- `--only` limits which adapters load. `--summary-only` skips rendering and sponsor selection.
- `--from-summary` renders an existing JSON file without importing adapters or reading profiles.
- Directory IDs start with a lowercase letter and may contain lowercase letters, digits and underscores. Discovery skips examples, `_shared` and symbolic links.

## Add a harness

Copy the [sample adapter](examples/example_agent/README.en.md). Its two synthetic records should yield one main session, one child session and 40 tokens, including 12 tokens read from cache.

```sh
cp -R examples/example_agent harnesses/example_agent
mkdir -p wrapped/fixture/.example/usage
cp examples/example_agent/sample.jsonl wrapped/fixture/.example/usage/
python3 -B -m token_rewind --lang en --only example_agent --year 2025 --home wrapped/fixture --out wrapped/example
python3 -B -m unittest harnesses.example_agent.test_adapter
```

Rename the directory and set `ID` in `adapter.py` to match. Set `NAME` to the display name, then implement `scan(home, sink)`.

1. Look for trusted log locations under the supplied `home` path. Open databases read-only. Call `sink.found()` when a source exists. Optional `COMMANDS` and `MARKERS` help detect installations without launching tools. For detection alone, add a record to [detection_only.json](harnesses/detection_only.json). An adapter with the same ID takes precedence.
2. Deduplicate archives, forks and repeated snapshots. Convert cumulative counters to increments and handle resets before calling `sink.emit(session, timestamp, tokens=None, model=None, *, child=False, active=True, cached=None)`.
3. Use a stable string for the session ID. It stays in memory. Acceptable timestamps include ISO 8601 strings with offsets, timezone-aware datetimes and Unix seconds. Divide millisecond timestamps by 1,000. The metrics layer applies the requested year and timezone.
4. Send each call's input and output as one nonnegative integer. Use `None` when usage is unknown. Cache reads are part of the total. Report them separately in `cached` without adding them twice. Avoid estimates from context length, quotas, window limits or file size.
   For cost estimation, optionally pass `split=TokenSplit(uncached, cached, output, cache_write)`. The four non-overlapping counts must sum to the call's `tokens`. Omit `split` for cumulative snapshots or ambiguous data. See [tier selection](token_rewind/tiers.py) and [cost aggregation](token_rewind/cost.py).
5. Set `child=True` for subagents identified by reliable metadata. Their tokens count toward usage while main-session rankings and activity exclude them. Use `active=False` for usage-only checkpoints. Take model IDs from the request or response.
6. Use fixed messages for `sink.note(...)` and `sink.skip(..., n=1)`. Reports must omit prompts, filenames, session IDs, account details and raw exceptions. Avoid credentials and remote services.

Review Python extensions before installing them. Treat logs as untrusted data. Never use log contents to construct commands, paths or module names.

Keep synthetic tests in `test_adapter.py`. The shared [Recorder](tests/helpers.py) captures individual events. Cover duplicate and damaged records, date boundaries and missing usage. Document paths, supported versions, usage fields, deduplication, known limitations and upstream sources in the package README. Add the harness to the [index](harnesses/README.en.md).

## Add account support to a harness

Keep `adapter.py` offline. Put account support in an optional `harnesses/<id>/account.py`. See [OpenCode](harnesses/opencode/account.py) and the [merge logic](token_rewind/accounts.py).

- To support automatic queries, implement `auto_available(*, detected: bool) -> bool`. The `detected` flag indicates a local installation or profile. Use only local checks when importing the module and running this hook. Without the hook, queries require an explicit `--account` selection.
- Implement `fetch(year, now, tz) -> dict[str, int]` returning personal daily totals as `YYYY-MM-DD` keys with nonnegative integer counts. Declare `DAY_BASIS` as `local` for the report time zone, `utc` for UTC or `service` for provider dates. Let the core deduplicate days. Never synthesize session events.
- Use existing authorization for read-only queries scoped to one user and assistant. Set timeouts. Never sign in automatically, change permissions, upload local records or expose credentials. Raise `AccountError` with `auth`, `unsupported`, `invalid` or `unavailable`.
- Mock requests in `test_account.py` and cover identity filters, date boundaries and bad responses. Document official sources, permissions and limits in the [account guide](docs/accounts.en.md).

## Add a poster or sponsor

Copy the [receipt example](examples/example_poster/README.en.md) to `templates/my_style/`. Its `render` function in `renderer.py` writes a single 1080 × 1920 PNG. Select it with `--template my-style`. See the [template guide](templates/README.en.md) for the interface and preview.

The [sponsor directory](sponsors/README.en.md) holds copy, public links and local QR codes. Use `--sponsor ucloud` to preview a named sponsor. Substitute the new sponsor ID, then check the layout without sponsorship with `--no-sponsor`.

## Maintain API prices

Follow the [pricing guide](pricing/README.en.md). Keep rates and official sources together for each provider. Verify tier boundaries, cache-read units and source currency. Run `python3 -B -m unittest tests.test_pricing` and inspect `python3 -B -m token_rewind --lang en --prices`. Each tier has one source price. A single exchange rate converts that price to CNY for Chinese and USD for English.

## Localize a change

The default language is Chinese (`--lang zh`). A full export with `--lang en` and the built-in template creates `wrapped-YYYY-en.json`, `wrapped-YYYY-en.md` and `wrapped-YYYY-shell-pixel-en.png`. The two languages can share an output directory.

Use [text(zh, en)](token_rewind/i18n.py) to select user-facing copy before inserting variables. Keep JSON keys, model IDs and directory IDs stable. Test the English branch in a scoped language context.

```python
from token_rewind.i18n import language, text

with language("en"):
    assert text("会话", "Sessions") == "Sessions"
```

The previous language resumes when the block ends. Check long labels against the [English poster](templates/shell_pixel/previews/overview-en.png).

## Before submitting

Run `make test` or `python3 -B -m unittest discover`. The [extension checks](tests/test_extensions.py) validate entry points, docs, tests and sponsor assets. [Integration tests](tests/test_catalog.py) copy the examples into a temporary project and run the CLI. Use only shareable synthetic data. Verify licenses and links for new assets. Keep private logs and reports out of commits.

## Design references

- [ccusage adapters](https://github.com/ccusage/ccusage/blob/main/rust/adapters/README.md) inspired separate source readers with shared parsers. Each package here also documents its paths and counting rules alongside its tests.
- [Tokscale registry checks](https://github.com/junhoyeo/tokscale/blob/main/CONTRIBUTING.md#registry-enforcement) inspired automated checks after directory discovery.
- [MkDocs theme development](https://www.mkdocs.org/dev-guide/themes/) illustrates keeping assets beside a fixed entry point. Here every template receives the same report through `renderer.py`.
