"""Synthetic Codex JSONL records for adapter and end-to-end tests."""

import json


def row(typ, stamp, **payload):
    return json.dumps({"type": typ, "timestamp": stamp, "payload": payload}) + "\n"


def legacy(when, total, last, cached):
    return row(
        "event_msg",
        when,
        type="token_count",
        info={
            "total_token_usage": {"total_tokens": total, "cached_input_tokens": cached},
            "last_token_usage": {"total_tokens": last, "cached_input_tokens": min(cached, last)},
        },
    )
