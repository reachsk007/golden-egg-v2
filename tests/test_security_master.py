import json
from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from data.schemas import (
    IdentifierCrosswalk,
    IndexMembership,
    ListingEvent,
    Security,
    TickerInterval,
    validate_ticker_intervals,
)


@pytest.fixture
def master():
    return json.loads((Path(__file__).parent / "fixtures" / "security_master.json").read_text())


def day(value):
    return date.fromisoformat(value)


def evidence(available="2024-01-01", *, published=True):
    timestamp = datetime.combine(day(available), datetime.min.time(), tzinfo=timezone.utc)
    return {
        "source": "synthetic",
        "event_time_utc": timestamp,
        "published_utc": timestamp if published else None,
        "first_observed_utc": timestamp,
        "capture_id": available,
        "data_tier": "FREE_SURVIVOR_BIASED",
    }


@pytest.fixture
def ticker_history(master):
    rows = []
    for fixture in master["ticker_history"]:
        fields = fixture.copy()
        fields["security_id"] = master["ids"][fields.pop("listing")]
        fields["valid_from"] = day(fields["valid_from"])
        if "valid_to" in fields:
            fields["valid_to"] = day(fields["valid_to"])
        rows.append(TickerInterval(**fields, **evidence(fixture["valid_from"])))
    return rows


def test_rename_transfer_and_ticker_reuse(master, ticker_history):
    validate_ticker_intervals(reversed(ticker_history))

    def lookup(ticker, effective):
        cutoff = evidence(effective)["first_observed_utc"]
        return [
            row.security_id for row in ticker_history
            if row.ticker == ticker and row.available_utc <= cutoff and row.contains(day(effective))
        ]

    original = master["ids"]["original"]
    reused = master["ids"]["reused"]
    assert original != reused
    assert lookup("OLD", "2022-06-08") == [original]
    assert lookup("OLD", "2022-06-09") == []
    assert lookup("NEW", "2022-06-09") == [original]
    assert lookup("NEW", "2023-01-03") == [original]
    assert lookup("OLD", "2023-06-01") == [reused]


@pytest.mark.parametrize("open_ended", [False, True])
def test_overlapping_ticker_intervals_rejected(ticker_history, open_ended):
    original = ticker_history[0]
    if open_ended:
        original = replace(original, valid_to=None)
    duplicate = replace(ticker_history[-1], valid_from=day("2022-06-08"))
    with pytest.raises(ValueError, match="Overlapping ticker intervals for OLD"):
        validate_ticker_intervals([duplicate, original])


def test_interval_requires_end_after_start(ticker_history):
    row = ticker_history[0]
    for end in (row.valid_from, day("2019-12-31")):
        with pytest.raises(ValueError, match="valid_to"):
            replace(row, valid_to=end)


def test_delisting_keeps_prior_membership(master):
    original = master["ids"]["original"]
    start = day(master["membership"]["valid_from"])
    end = day(master["membership"]["valid_to"])
    open_row = IndexMembership(
        security_id=original, index=master["membership"]["index"], valid_from=start,
        **evidence(start.isoformat()),
    )
    closed_row = replace(
        open_row, valid_to=end, **evidence(end.isoformat(), published=False),
    )
    event_fields = master["delisting"].copy()
    for name in ("effective_date", "last_tradable_session"):
        event_fields[name] = day(event_fields[name])
    delisting = ListingEvent(
        security_id=original, successor_security_id=master["ids"]["reused"],
        **event_fields, **evidence(end.isoformat(), published=False),
    )

    def universe(session, as_of):
        cutoff = evidence(as_of)["first_observed_utc"]
        known = [row for row in (open_row, closed_row) if row.available_utc <= cutoff]
        latest = max(known, key=lambda row: row.available_utc)
        return {latest.security_id} if latest.contains(day(session)) else set()

    assert open_row.valid_to is None
    assert closed_row.available_utc == delisting.first_observed_utc
    assert universe("2024-06-28", "2024-06-28") == {original}
    assert universe("2024-07-01", "2024-06-28") == {original}
    assert universe("2024-06-28", "2024-07-01") == {original}
    assert universe("2024-07-01", "2024-07-01") == set()


def test_external_ids_attach_without_changing_internal_id(master):
    original = master["ids"]["original"]
    security = Security(security_id=original, cik="0000000123", **evidence())
    crosswalks = [
        IdentifierCrosswalk(
            security_id=security.security_id, id_type=id_type, external_id=external_id,
            valid_from=day("2024-01-01"), **evidence(),
        )
        for id_type, external_id in master["external_ids"].items()
    ]
    assert {row.security_id for row in crosswalks} == {original}
    assert security.security_id == original
    with pytest.raises(FrozenInstanceError):
        crosswalks[0].security_id = master["ids"]["reused"]
    with pytest.raises(TypeError, match="id_type"):
        replace(crosswalks[0], id_type="TICKER")
