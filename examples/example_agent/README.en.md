# Example adapter

[简体中文](README.md)

This fictional assistant logs each response to `~/.example/usage/*.jsonl`. The [two sample records](sample.jsonl) contain 27 tokens from a main session and 13 from a child session. The combined total of 40 includes 12 tokens read from cache.

## Verify the sample

Run the test from the project root. It creates a synthetic profile in a temporary directory.

```sh
python3 -m unittest examples.example_agent.test_adapter -v
```

The [test suite](test_adapter.py) also repeats the first line and appends a malformed record. It verifies that the adapter counts the response once, skips the invalid line and keeps prompts and session IDs out of the summary.

## Adapt the reader

1. Copy this directory to `harnesses/<new_id>/`. Set `ID` in [adapter.py](adapter.py) to the directory name. Start with a lowercase letter and use only lowercase letters, digits and underscores. Update `NAME`, `COMMANDS` and `MARKERS`.
2. Adapt `scan(home, sink)` to the new location and fields. This example deduplicates by session and response ID. For cumulative counters, compute the increment before calling [sink.emit](../../token_rewind/contracts.py). Cache reads are part of total usage. Use `None` for unknown counts.
3. Replace the sample and assertions with synthetic examples for the new assistant. The tests use relative imports. After copying the package, substitute your ID in `python3 -m unittest harnesses.<new_id>.test_adapter -v` and run it from the project root.

Discovery loads adapters from `harnesses/`. A sample kept in `examples/` stays out of annual reports.
