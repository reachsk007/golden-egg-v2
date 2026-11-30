import json
from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest

from data.providers.fake import (
    FakeCalendarProvider, FakeFilingsProvider, FakeMacroProvider,
    FakePriceProvider, FakeTrialsProvider,
)
from data.schemas import CalendarEvent, DailyBar, Filing, MacroObservation, TrialSnapshot

PROVIDERS = [
    (DailyBar, FakePriceProvider, "daily_bars", date(2025, 5, 15)),
    (Filing, FakeFilingsProvider, "filings", date(2025, 5, 15)),
    (TrialSnapshot, FakeTrialsProvider, "trial_snapshots", date(2025, 5, 15)),
    (CalendarEvent, FakeCalendarProvider, "calendar_events", date(2025, 10, 1)),
    (MacroObservation, FakeMacroProvider, "macro_observations", date(2025, 5, 1)),
]
DATE_FIELDS = {"last_update_posted", "period_of_report"}


@pytest.fixture
def records():
    path = Path(__file__).parent / "fixtures" / "provider_records.json"
    fixtures = json.loads(path.read_text())
    common = fixtures.pop("common")

    def build(schema, fields):
        values = common | fields
        for name, value in values.items():
            if value is None:
                continue
            if name.endswith("_utc"):
                values[name] = datetime.fromisoformat(value)
            elif name.endswith("_date") or name in DATE_FIELDS:
                values[name] = date.fromisoformat(value)
        return schema(**values)

    return {
        schema: tuple(build(schema, row) for row in fixtures[schema.__name__])
        for schema, _, _, _ in PROVIDERS
    }


@pytest.mark.parametrize("schema,provider_type,method,record_date", PROVIDERS)
def test_provider_cutoffs_and_inclusive_dates(records, schema, provider_type, method, record_date):
    row = records[schema][0]
    fetch = getattr(provider_type([row]), method)
    cutoff = row.accepted_utc if schema is Filing else row.published_utc or row.first_observed_utc

    assert fetch(record_date, record_date, as_of_utc=cutoff - timedelta(microseconds=1)) == ()
    assert fetch(record_date, record_date, as_of_utc=cutoff) == (row,)
    assert fetch(date(2024, 1, 1), date(2024, 12, 31), as_of_utc=cutoff) == ()
    with pytest.raises(ValueError, match="UTC-aware"):
        fetch(record_date, record_date, as_of_utc=cutoff.replace(tzinfo=None))


def test_filings_use_acceptance_and_keep_originals(records):
    original, amendment, after_close = records[Filing]
    assert (original.accepted_utc.date() - original.period_of_report).days == 45
    provider = FakeFilingsProvider(records[Filing])

    def visible(cutoff):
        return provider.filings(date(2025, 3, 31), date(2025, 5, 16), as_of_utc=cutoff)

    assert visible(datetime(2025, 5, 15, 20, tzinfo=timezone.utc)) == ()
    assert visible(original.accepted_utc) == (original,)
    assert visible(after_close.accepted_utc) == (original, after_close)
    assert visible(amendment.accepted_utc) == (original, amendment, after_close)

    early_publication = replace(after_close, published_utc=original.accepted_utc)
    assert FakeFilingsProvider([early_publication]).filings(
        date(2025, 5, 15), date(2025, 5, 15), as_of_utc=original.accepted_utc
    ) == ()


@pytest.mark.parametrize("schema", [row[0] for row in PROVIDERS])
def test_common_schema_validation(records, schema):
    row = records[schema][0]
    with pytest.raises(TypeError, match="source"):
        schema()
    with pytest.raises(FrozenInstanceError):
        row.source = "replacement"
    for field, value in [
        ("source", 42), ("data_tier", "UNKNOWN"), ("capture_id", None),
        ("published_utc", "2025-05-15"),
    ]:
        with pytest.raises(TypeError, match=field):
            replace(row, **{field: value})
    with pytest.raises(ValueError, match="source"):
        replace(row, source=" ")
    for timestamp in (
        datetime(2025, 5, 15),
        datetime(2025, 5, 15, tzinfo=timezone(timedelta(hours=1))),
    ):
        for field in ("event_time_utc", "published_utc", "first_observed_utc"):
            with pytest.raises(ValueError, match=field):
                replace(row, **{field: timestamp})


@pytest.mark.parametrize(("schema", "field", "value"), [
    (DailyBar, "volume", True),
    (DailyBar, "security_id", None),
    (DailyBar, "session_date", datetime(2025, 5, 15, tzinfo=timezone.utc)),
    (Filing, "is_amendment", 0),
    (Filing, "accepted_utc", "2025-05-15T21:00:00Z"),
    (TrialSnapshot, "nct_id", 1),
    (CalendarEvent, "event_type", "UNLISTED"),
    (CalendarEvent, "date_precision", "year"),
    (MacroObservation, "value", "2.5"),
])
def test_provider_specific_field_types(records, schema, field, value):
    with pytest.raises(TypeError, match=field):
        replace(records[schema][0], **{field: value})


@pytest.mark.parametrize("schema,provider_type,method,record_date,filters", [
    (*PROVIDERS[0], {"security_ids": "security_id"}),
    (*PROVIDERS[1], {"ciks": "cik", "form_types": "form_type"}),
    (*PROVIDERS[2], {"nct_ids": "nct_id"}),
    (*PROVIDERS[3], {"event_types": "event_type", "security_ids": "security_id"}),
    (*PROVIDERS[4], {"series_ids": "series_id"}),
])
def test_provider_selection_filters(records, schema, provider_type, method, record_date, filters):
    row = records[schema][0]
    cutoff = row.available_utc
    alternatives = {"form_type": "8-K", "event_type": "ADCOM"}
    other_rows = [
        replace(row, **{field: alternatives.get(field, "other")})
        for field in filters.values()
    ]
    future = replace(row, published_utc=cutoff + timedelta(seconds=1))
    fetch = getattr(provider_type([row, *other_rows, future]), method)

    def query(**selection):
        return fetch(record_date, record_date, as_of_utc=cutoff, **selection)

    assert query() == (row, *other_rows)
    for name, field in filters.items():
        assert query(**{name: None}) == (row, *other_rows)
        assert query(**{name: []}) == ()
        assert query(**{name: [getattr(row, field)]}) == (
            row, *(other for other in other_rows if getattr(other, field) == getattr(row, field))
        )
    assert query(**{name: {getattr(row, field)} for name, field in filters.items()}) == (row,)


@pytest.mark.parametrize(("changes", "message"), [
    ({"open": 0}, "prices must be positive"),
    ({"high": 0}, "prices must be positive"),
    ({"low": 0}, "prices must be positive"),
    ({"close": -1}, "prices must be positive"),
    ({"low": 101}, "low must be at or below open and close"),
    ({"high": 103}, "high must be at or above open and close"),
    ({"low": 110}, "low must be at or below high"),
    ({"volume": -100}, "volume must be nonnegative"),
    ({"adj_factor": 0}, "adj_factor must be positive"),
])
def test_invalid_daily_bar(records, changes, message):
    with pytest.raises(ValueError, match=message):
        replace(records[DailyBar][0], **changes)


def test_flat_bar_with_zero_volume(records):
    row = replace(records[DailyBar][0], open=1, high=1, low=1, close=1, volume=0)
    assert row.low == row.high == 1
    assert row.volume == 0
