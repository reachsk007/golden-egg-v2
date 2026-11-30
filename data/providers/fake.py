"""In-memory provider implementations for test fixtures."""

from collections.abc import Callable, Collection, Iterable
from datetime import date, datetime
from typing import Generic, TypeVar

from data.schemas import (
    CalendarEvent, DailyBar, Filing, MacroObservation, Record, TrialSnapshot, require_utc,
)

_Record = TypeVar("_Record", bound=Record)


def _matches(value: str | None, selection: Collection[str] | None) -> bool:
    return selection is None or (value is not None and value in selection)


class _MemoryProvider(Generic[_Record]):
    def __init__(self, records: Iterable[_Record]) -> None:
        self._records = tuple(records)

    def _select(
        self,
        start_date: date,
        end_date: date,
        as_of_utc: datetime,
        record_date: Callable[[_Record], date],
        matches_filters: Callable[[_Record], bool],
    ) -> tuple[_Record, ...]:
        require_utc(as_of_utc, "as_of_utc")
        if type(start_date) is not date or type(end_date) is not date:
            raise TypeError("start_date and end_date must be dates")
        if start_date > end_date:
            raise ValueError("start_date must be on or before end_date")
        return tuple(
            row for row in self._records
            if row.available_utc <= as_of_utc
            and start_date <= record_date(row) <= end_date
            and matches_filters(row)
        )


class FakePriceProvider(_MemoryProvider[DailyBar]):
    def daily_bars(
        self,
        start_date: date,
        end_date: date,
        *,
        as_of_utc: datetime,
        security_ids: Collection[str] | None = None,
    ) -> tuple[DailyBar, ...]:
        return self._select(
            start_date,
            end_date,
            as_of_utc,
            lambda row: row.session_date,
            lambda row: _matches(row.security_id, security_ids),
        )


class FakeFilingsProvider(_MemoryProvider[Filing]):
    def filings(
        self,
        start_date: date,
        end_date: date,
        *,
        as_of_utc: datetime,
        ciks: Collection[str] | None = None,
        form_types: Collection[str] | None = None,
    ) -> tuple[Filing, ...]:
        return self._select(
            start_date,
            end_date,
            as_of_utc,
            lambda row: row.accepted_utc.date(),
            lambda row: _matches(row.cik, ciks) and _matches(row.form_type, form_types),
        )


class FakeTrialsProvider(_MemoryProvider[TrialSnapshot]):
    def trial_snapshots(
        self,
        start_date: date,
        end_date: date,
        *,
        as_of_utc: datetime,
        nct_ids: Collection[str] | None = None,
    ) -> tuple[TrialSnapshot, ...]:
        return self._select(
            start_date,
            end_date,
            as_of_utc,
            lambda row: row.event_time_utc.date(),
            lambda row: _matches(row.nct_id, nct_ids),
        )


class FakeCalendarProvider(_MemoryProvider[CalendarEvent]):
    def calendar_events(
        self,
        start_date: date,
        end_date: date,
        *,
        as_of_utc: datetime,
        event_types: Collection[str] | None = None,
        security_ids: Collection[str] | None = None,
    ) -> tuple[CalendarEvent, ...]:
        return self._select(
            start_date,
            end_date,
            as_of_utc,
            lambda row: row.event_date,
            lambda row: _matches(row.event_type, event_types) and _matches(row.security_id, security_ids),
        )


class FakeMacroProvider(_MemoryProvider[MacroObservation]):
    def macro_observations(
        self,
        start_date: date,
        end_date: date,
        *,
        as_of_utc: datetime,
        series_ids: Collection[str] | None = None,
    ) -> tuple[MacroObservation, ...]:
        return self._select(
            start_date,
            end_date,
            as_of_utc,
            lambda row: row.observation_date,
            lambda row: _matches(row.series_id, series_ids),
        )
