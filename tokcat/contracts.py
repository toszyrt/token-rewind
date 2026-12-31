"""Public boundaries. A harness emits usage deltas. A template sees a schema 1 report."""

from dataclasses import dataclass
from datetime import datetime, tzinfo
from pathlib import Path
from typing import Literal, NotRequired, Protocol, TypedDict

Timestamp = datetime | str | int | float


@dataclass(frozen=True, slots=True)
class TokenSplit:
    """Disjoint token counts for one request. Writes have no price in this catalog."""

    uncached: int
    cached: int
    output: int
    cache_write: int = 0


class EventSink(Protocol):
    """Adapters may report observations, never source text or paths."""

    tz: tzinfo | None

    def found(self) -> None: ...
    def note(self, msg: str) -> None: ...
    def skip(self, msg: str, n: int = 1) -> None: ...

    def emit(
        self,
        session: str,
        timestamp: Timestamp,
        tokens: int | None = None,
        model: str | None = None,
        *,
        child: bool = False,
        active: bool = True,
        cached: int | None = None,
        split: TokenSplit | None = None,
    ) -> None:
        """tokens is a per-call delta including cached reads. None means unmetered."""
        ...


class Harness(Protocol):
    """A package's adapter.py. Optional COMMANDS and MARKERS detect installations."""

    ID: str
    NAME: str

    def scan(self, home: Path, sink: EventSink) -> None: ...


class AccountCoverage(TypedDict):
    basis: str
    reported_tokens: int
    reported_days: int
    added: dict[str, int]
    error: str | None


class Source(TypedDict):
    id: str
    name: str
    status: Literal["measured", "partial", "activity", "empty", "absent", "probe", "error"]
    sessions: int
    subagents: int
    unmetered_sessions: int
    tokens: int | None
    child_tokens: int | None
    cached_read: int | None
    cache_coverage: int
    models: dict[str, int]
    active_days: int
    notes: list[str]
    skipped: dict[str, int]
    daily_tokens: NotRequired[dict[str, int]]
    account: NotRequired[AccountCoverage]


class Peak(TypedDict):
    date: str
    tokens: int


class SignOff(TypedDict):
    date: str
    time: str
    agent: str


class CostEstimate(TypedDict):
    """Unrounded decimal amounts in each provider's currency, with token coverage."""

    priced_tokens: int
    low: dict[str, str]
    high: dict[str, str]


class Report(TypedDict):
    """JSON written by the collector and accepted by all renderers. ISO dates retain the source calendar for daily-only history."""

    schema: Literal[1]
    year: int
    timezone: str
    as_of: str
    first_date: str | None
    last_date: str | None
    tokens: int | None
    cached_read: int | None
    cache_coverage: int
    unattributed_tokens: int | None
    sessions: int
    subagents: int
    active_days: int
    longest_streak: int
    streak_dates: list[str] | None
    monthly_tokens: dict[str, int]
    weekday_tokens: list[int] | None  # Monday first
    daily_average: int | None
    child_tokens: int | None
    active_agents: int
    favorite_agent: str | None
    models: dict[str, int]  # descending volume
    model_count: int
    favorite_model: str | None
    peak: Peak | None
    cutoff_hour: int
    quiet_minutes: int
    latest: SignOff | None
    hourly_tokens: list[int] | None  # 00:00 first
    daily_tokens: dict[str, int]
    active_dates: list[str]
    sources: list[Source]
    cost: NotRequired[CostEstimate]
    usage_streak: NotRequired[int]


class Template(Protocol):
    """A renderer.py entry point that writes exactly one PNG per report."""

    def render(self, report: Report, output: Path) -> None: ...


@dataclass(frozen=True)
class Sponsor:
    """One local creative. QR rows contain only 0 and 1, without the quiet zone."""

    id: str
    name: str
    url: str
    slogan: str
    action: str
    qr: tuple[str, ...]


class SponsoredTemplate(Template, Protocol):
    """An opt-in renderer that also accepts a single local sponsor."""

    SUPPORTS_SPONSOR: Literal[True]

    def render(self, report: Report, output: Path, *, sponsor: Sponsor | None = None) -> None: ...
