"""Append and read the trial ledger. fcntl locking requires Linux or WSL."""

import csv
import json
from dataclasses import fields
from fcntl import LOCK_EX, LOCK_SH, flock
from pathlib import Path
from typing import get_args

from data.schemas import DataTier
from engine.acceptance import StrategyResult

MAX_VARIANTS = 10

BASE_COLUMNS = (
    "module", "preregistration", "variant_id", "run_id", "run_at_utc", "data_release",
    "code_revision", "split", "status", "result_path", "data_tier",
    "hypothesis_id", "variant_params",
)
TRIAL_COLUMNS = BASE_COLUMNS + tuple(
    field.name for field in fields(StrategyResult) if field.name != "data_tier"
)


def _read(stream) -> list[dict[str, str]]:
    reader = csv.DictReader(stream, strict=True)
    if tuple(reader.fieldnames or ()) != TRIAL_COLUMNS:
        raise ValueError("Unexpected trial log header")
    rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Malformed trial log row")
    return rows


class TrialLog:
    """Read snapshots and append rows. Existing run/split keys are immutable."""

    def __init__(self, repository: Path) -> None:
        self._repository = repository.resolve()
        self._path = self._repository / "research" / "trials.csv"

    def read(self) -> list[dict[str, str]]:
        with self._path.open(encoding="utf-8", newline="") as stream:
            flock(stream, LOCK_SH)
            return _read(stream)

    def append(self, row: dict[str, str]) -> None:
        if set(row) - set(TRIAL_COLUMNS) or any(not isinstance(value, str) for value in row.values()):
            raise ValueError("Trial rows require known columns and string values")
        required = ("module", "preregistration", "variant_id", "run_id",
                    "split", "status", "hypothesis_id", "variant_params")
        if any(not row.get(name, "").strip() for name in required):
            raise ValueError("Trial row is missing required fields")
        if row.get("data_tier") not in get_args(DataTier):
            raise ValueError("Invalid data_tier")
        prereg = (self._repository / row["preregistration"]).resolve()
        prereg_directory = self._repository / "research" / "prereg"
        if not prereg.is_relative_to(prereg_directory) or not prereg.is_file():
            raise ValueError("preregistration must reference an existing file under research/prereg")
        params = json.loads(row["variant_params"])
        if not isinstance(params, dict):
            raise ValueError("variant_params must be a JSON object")
        canonical_params = json.dumps(params, sort_keys=True, allow_nan=False)
        row = {**row, "variant_params": canonical_params}
        key = (row["module"], row["hypothesis_id"])
        with self._path.open("a+", encoding="utf-8", newline="") as stream:
            flock(stream, LOCK_EX)
            stream.seek(0)
            variants = set()
            for existing in _read(stream):
                if (existing["module"], existing["hypothesis_id"]) != key:
                    continue
                variants.add(existing["variant_id"])
                if existing["preregistration"] != row["preregistration"]:
                    raise ValueError("hypothesis_id already refers to a different preregistration")
                if all(existing[name] == row[name] for name in ("variant_id", "run_id", "split")):
                    raise ValueError("Trial row already exists and cannot be edited")
                same_variant = existing["variant_id"] == row["variant_id"]
                if same_variant != (existing["variant_params"] == canonical_params):
                    raise ValueError("variant_id and configuration must have a stable one-to-one mapping")
            if row["variant_id"] not in variants and len(variants) >= MAX_VARIANTS:
                raise ValueError(f"A hypothesis can log at most {MAX_VARIANTS} distinct variants")
            csv.DictWriter(stream, fieldnames=TRIAL_COLUMNS, lineterminator="\n").writerow(row)

    def count_variants(self, module: str, hypothesis_id: str) -> int:
        return len({
            row["variant_id"] for row in self.read()
            if row["module"] == module and row["hypothesis_id"] == hypothesis_id
        })
