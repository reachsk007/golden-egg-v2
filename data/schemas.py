"""Immutable, runtime-validated records shared by all providers."""

from dataclasses import dataclass, fields
from datetime import date, datetime, timedelta
from math import isfinite
from types import UnionType
from typing import Literal, get_args, get_origin, get_type_hints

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
    if origin is UnionType:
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
