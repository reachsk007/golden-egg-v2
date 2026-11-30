"""Query contracts for source adapters."""

from datetime import date, datetime
from typing import Protocol

from data.schemas import CalendarEvent, DailyBar, Filing, MacroObservation, TrialSnapshot


class PriceProvider(Protocol):
    def daily_bars(
        self, start_date: date, end_date: date, *, as_of_utc: datetime
    ) -> tuple[DailyBar, ...]:
        """Return bars by inclusive session date.

        Exclude records published after as_of_utc, using first observation
        when publication is unknown.
        """
        ...


class FilingsProvider(Protocol):
    def filings(
        self, start_date: date, end_date: date, *, as_of_utc: datetime
    ) -> tuple[Filing, ...]:
        """Return filings by inclusive UTC acceptance date, preserving amendments.

        Exclude records published or accepted after as_of_utc. Use first
        observation when publication is unknown.
        """
        ...


class TrialsProvider(Protocol):
    def trial_snapshots(
        self, start_date: date, end_date: date, *, as_of_utc: datetime
    ) -> tuple[TrialSnapshot, ...]:
        """Return trial snapshots by inclusive UTC event date.

        Exclude records published after as_of_utc, using first observation
        when publication is unknown.
        """
        ...


class CalendarProvider(Protocol):
    def calendar_events(
        self, start_date: date, end_date: date, *, as_of_utc: datetime
    ) -> tuple[CalendarEvent, ...]:
        """Return calendar records by inclusive event date.

        Exclude records published after as_of_utc, using first observation
        when publication is unknown.
        """
        ...


class MacroProvider(Protocol):
    def macro_observations(
        self, start_date: date, end_date: date, *, as_of_utc: datetime
    ) -> tuple[MacroObservation, ...]:
        """Return macro vintages by inclusive observation date.

        Exclude records published after as_of_utc, using first observation
        when publication is unknown.
        """
        ...
