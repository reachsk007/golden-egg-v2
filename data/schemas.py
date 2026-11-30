"""Immutable, runtime-validated records shared by all providers."""

from collections.abc import Iterable
from dataclasses import dataclass, fields
from datetime import date, datetime, timedelta
from math import isfinite
from types import UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

DataTier = Literal["FREE_SURVIVOR_BIASED", "PAID_POINT_IN_TIME"]
EventType = Literal["PDUFA", "ADCOM", "EARNINGS", "IPO", "LOCKUP", "CONFERENCE"]
DatePrecision = Literal["exact", "month", "quarter"]


def require_utc(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")
    if value.utcoffset() != timedelta(0):
        raise ValueError(f"{field_name} must be UTC-aware")


def _matches(value: object, annotation: object) -> bool:
    origin = get_origin(annotation)
    if origin in (UnionType, Union):
        return any(_matches(value, member) for member in get_args(annotation))
    if origin is Literal:
        return isinstance(value, str) and value in get_args(annotation)
    if annotation is float:
        return type(value) in (int, float)
    return type(value) is annotation


@dataclass(frozen=True, kw_only=True)
class Record:
    source: str
    event_time_utc: datetime
    published_utc: datetime | None
    first_observed_utc: datetime
    capture_id: str
    data_tier: DataTier

    def __post_init__(self) -> None:
        annotations = get_type_hints(type(self))
        for field in fields(self):
            value = getattr(self, field.name)
            if not _matches(value, annotations[field.name]):
                raise TypeError(f"Invalid {field.name}: expected {annotations[field.name]}")
            if isinstance(value, datetime):
                require_utc(value, field.name)
            elif isinstance(value, str) and not value.strip():
                raise ValueError(f"{field.name} must not be blank")
            elif type(value) is float and not isfinite(value):
                raise ValueError(f"{field.name} must be finite")

    @property
    def available_utc(self) -> datetime:
        """Return documented publication time or the first observation."""
        return self.published_utc or self.first_observed_utc


@dataclass(frozen=True, kw_only=True)
class DailyBar(Record):
    """Session OHLC in raw, unadjusted prices."""

    security_id: str
    session_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
    adj_factor: float
    currency: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if min(self.open, self.high, self.low, self.close) <= 0:
            raise ValueError("prices must be positive")
        if self.low > self.high:
            raise ValueError("low must be at or below high")
        if self.low > min(self.open, self.close):
            raise ValueError("low must be at or below open and close")
        if self.high < max(self.open, self.close):
            raise ValueError("high must be at or above open and close")
        if self.volume < 0:
            raise ValueError("volume must be nonnegative")
        if self.adj_factor <= 0:
            raise ValueError("adj_factor must be positive")


@dataclass(frozen=True, kw_only=True)
class Filing(Record):
    security_id: str | None = None
    cik: str
    accession: str
    form_type: str
    accepted_utc: datetime
    period_of_report: date | None
    is_amendment: bool
    url: str

    @property
    def available_utc(self) -> datetime:
        return max(super().available_utc, self.accepted_utc)


@dataclass(frozen=True, kw_only=True)
class TrialSnapshot(Record):
    """A registry snapshot whose event_time_utc is the capture time."""

    security_id: str | None = None
    nct_id: str
    sponsor: str
    phase: str | None
    status: str
    primary_completion_date: date | None
    last_update_posted: date | None
    payload_checksum: str


@dataclass(frozen=True, kw_only=True)
class CalendarEvent(Record):
    """Use the first day of the period for month or quarter event dates."""

    security_id: str | None
    event_type: EventType
    event_date: date
    date_precision: DatePrecision
    source_url: str


@dataclass(frozen=True, kw_only=True)
class MacroObservation(Record):
    series_id: str
    observation_date: date
    value: float
    vintage_date: date | None


@dataclass(frozen=True, kw_only=True)
class Security(Record):
    """One tradable listing of an issuer's share class."""

    security_id: str
    cik: str


@dataclass(frozen=True, kw_only=True)
class _SecurityInterval(Record):
    security_id: str
    valid_from: date
    valid_to: date | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.valid_to is not None and self.valid_to <= self.valid_from:
            raise ValueError("valid_to must be later than valid_from")

    def contains(self, effective_date: date) -> bool:
        """Check effective dates within an already resolved evidence snapshot."""
        return self.valid_from <= effective_date and (
            self.valid_to is None or effective_date < self.valid_to
        )


@dataclass(frozen=True, kw_only=True)
class TickerInterval(_SecurityInterval):
    ticker: str
    exchange: str


def validate_ticker_intervals(intervals: Iterable[TickerInterval]) -> None:
    """Reject ticker overlaps in one resolved snapshot of canonical US symbols."""
    previous = None
    for current in sorted(intervals, key=lambda row: (row.ticker, row.valid_from)):
        if previous is not None and previous.ticker == current.ticker:
            if previous.valid_to is None or current.valid_from < previous.valid_to:
                raise ValueError(f"Overlapping ticker intervals for {current.ticker}")
        previous = current


ListingEventType = Literal[
    "IPO", "SPIN_OFF", "DIRECT_LISTING", "OTHER_START", "DELISTING",
]
DelistingReason = Literal[
    "MERGER", "CASH_ACQUISITION", "STOCK_ACQUISITION", "BANKRUPTCY",
    "EXCHANGE_INITIATED", "VOLUNTARY", "UNKNOWN",
]


@dataclass(frozen=True, kw_only=True)
class ListingEvent(Record):
    security_id: str
    event_type: ListingEventType
    effective_date: date | None
    delisting_reason: DelistingReason | None = None
    last_tradable_session: date | None = None
    successor_security_id: str | None = None
    predecessor_security_id: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.event_type == "DELISTING":
            if self.delisting_reason is None:
                raise ValueError("Delisting requires a reason or UNKNOWN")
            if (
                self.last_tradable_session is not None
                and self.effective_date is not None
                and self.last_tradable_session >= self.effective_date
            ):
                raise ValueError("last_tradable_session must precede the delisting effective date")
        elif self.delisting_reason is not None or self.last_tradable_session is not None:
            raise ValueError("Delisting details require a DELISTING event")
        if self.security_id in (self.successor_security_id, self.predecessor_security_id):
            raise ValueError("Listing relationships require a distinct security_id")


@dataclass(frozen=True, kw_only=True)
class IndexMembership(_SecurityInterval):
    index: str


IdentifierType = Literal["SHARADAR_PERMATICKER", "NORGATE_ASSET_ID"]


@dataclass(frozen=True, kw_only=True)
class IdentifierCrosswalk(_SecurityInterval):
    id_type: IdentifierType
    external_id: str
