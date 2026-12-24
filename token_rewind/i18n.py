"""Language of the current export. Keep independent requests and tests isolated."""

from contextlib import contextmanager
from contextvars import ContextVar

LANGUAGES = ("zh", "en")
_current = ContextVar("token_rewind_language", default="zh")


def english() -> bool:
    return _current.get() == "en"


def text(zh: str, en: str) -> str:
    """Pick a localized string before interpolating any user data."""
    return en if english() else zh


@contextmanager
def language(code: str):
    if code not in LANGUAGES:
        raise ValueError(f"Unknown language {code!r}")
    token = _current.set(code)
    try:
        yield
    finally:
        _current.reset(token)
