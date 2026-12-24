"""Normalize verified single-call counts without changing adapter usage totals."""

from token_rewind.contracts import TokenSplit


def request_split(
    total, input_tokens, cached, output, cache_write=0, *, inclusive=False
) -> TokenSplit | None:
    """Some providers include both cache buckets in the input count."""
    if not all(
        type(n) is int and n >= 0 for n in (total, input_tokens, cached, output, cache_write)
    ):
        return None
    uncached = input_tokens - cached - cache_write if inclusive else input_tokens
    if uncached < 0 or uncached + cached + output + cache_write != total:
        return None
    return TokenSplit(uncached, cached, output, cache_write)
