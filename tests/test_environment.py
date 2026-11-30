"""Smoke checks for the Week 1 research environment."""

import importlib
import sys

import pytest


def test_python_version():
    assert sys.version_info[:2] == (3, 11)


@pytest.mark.parametrize(
    "module",
    [
        "duckdb", "hmmlearn", "matplotlib", "numpy", "pandas", "plotly",
        "polars", "pyarrow", "scipy", "sklearn", "statsmodels", "vectorbt",
    ],
)
def test_research_library_imports(module):
    importlib.import_module(module)


def test_parquet_round_trip(tmp_path):
    import duckdb
    import pyarrow as pa
    import pyarrow.parquet as pq

    path = tmp_path / "fixture.parquet"
    pq.write_table(pa.table({"source_id": ["fixture"], "observations": [2]}), path)
    with duckdb.connect() as connection:
        row = connection.execute(
            "SELECT source_id, observations FROM read_parquet(?)", [str(path)]
        ).fetchone()
    assert row == ("fixture", 2)
