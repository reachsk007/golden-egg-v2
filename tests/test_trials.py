import csv
from pathlib import Path

import pytest

from engine.trials import TRIAL_COLUMNS, TrialLog


@pytest.fixture
def ledger(tmp_path):
    research = tmp_path / "research"
    prereg = research / "prereg" / "hypothesis.md"
    prereg.parent.mkdir(parents=True)
    prereg.write_text("# Synthetic hypothesis\n")
    with (research / "trials.csv").open("w", newline="") as stream:
        csv.writer(stream).writerow(TRIAL_COLUMNS)
    row = {
        "module": "cross", "hypothesis_id": "h1", "variant_id": "v1",
        "run_id": "run-1", "split": "validation", "status": "PASS",
        "preregistration": "research/prereg/hypothesis.md",
        "variant_params": '{"days": 50}', "data_tier": "PAID_POINT_IN_TIME",
        "n_trades_oos": "112",
    }
    return TrialLog(tmp_path), row


def test_repository_header_matches_schema():
    path = Path(__file__).resolve().parents[1] / "research" / "trials.csv"
    with path.open(newline="") as stream:
        assert tuple(next(csv.reader(stream))) == TRIAL_COLUMNS


def test_append_and_count_all_unique_variants(ledger):
    log, row = ledger
    log.append(row)
    log.append({**row, "variant_id": "v2", "variant_params": '{"days": 60}', "status": "FAIL"})
    log.append({**row, "run_id": "run-2", "split": "discovery", "status": "FAIL"})
    log.append({**row, "hypothesis_id": "h2"})
    assert log.count_variants("cross", "h1") == 2
    assert log.count_variants("cross", "h2") == 1
    assert log.count_variants("other", "h1") == 0
    assert log.read()[0]["n_trades_oos"] == "112"
    assert [entry["status"] for entry in log.read()] == ["PASS", "FAIL", "FAIL", "PASS"]


def test_existing_rows_cannot_be_replaced_or_deleted_through_log(ledger):
    log, row = ledger
    log.append(row)
    with pytest.raises(ValueError, match="cannot be edited"):
        log.append({**row, "status": "FAIL"})
    with pytest.raises(AttributeError):
        log.delete(row)
    snapshot = log.read()
    snapshot[0]["status"] = "FAIL"
    snapshot.clear()
    assert [entry["status"] for entry in log.read()] == ["PASS"]


@pytest.mark.parametrize(("changes", "message"), [
    ({"preregistration": "research/prereg/missing.md"}, "preregistration"),
    ({"preregistration": "research/trials.csv"}, "preregistration"),
    ({"data_tier": "UNKNOWN"}, "data_tier"),
    ({"variant_params": "[]"}, "variant_params"),
])
def test_invalid_rows_are_rejected(ledger, changes, message):
    log, row = ledger
    with pytest.raises(ValueError, match=message):
        log.append({**row, **changes})
    assert not log.read()


def test_variant_configurations_cannot_be_relabelled(ledger):
    log, row = ledger
    log.append(row)
    with pytest.raises(ValueError, match="one-to-one"):
        log.append({**row, "variant_id": "v2"})
    with pytest.raises(ValueError, match="one-to-one"):
        log.append({**row, "run_id": "run-2", "variant_params": '{"days": 60}'})


def test_variant_cap_allows_reruns_and_applies_per_hypothesis(ledger):
    log, row = ledger
    for number in range(10):
        log.append({**row, "variant_id": f"v{number}", "variant_params": f'{{"days": {number}}}'})
    eleventh = {**row, "variant_id": "v10", "variant_params": '{"days": 10}'}
    with pytest.raises(ValueError, match="10"):
        log.append(eleventh)
    log.append({**row, "variant_id": "v0", "variant_params": '{"days": 0}', "run_id": "rerun"})
    log.append({**row, "variant_id": "v0", "variant_params": '{"days": 0}', "split": "discovery"})
    log.append({**eleventh, "hypothesis_id": "h2"})
    assert log.count_variants("cross", "h1") == 10
    assert log.count_variants("cross", "h2") == 1
    assert len(log.read()) == 13
