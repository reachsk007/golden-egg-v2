from dataclasses import replace

import pytest

from engine.acceptance import StrategyResult, check_acceptance


@pytest.fixture
def passing():
    return StrategyResult(
        data_tier="PAID_POINT_IN_TIME", cap_bucket="STANDARD",
        discovery_t=3.0, validation_t=2.0, holm_adjusted_p=0.049,
        deflated_sharpe=0.95, deflated_sharpe_n=3, n_variants=3,
        pbo_cscv=0.19, sharpe=1.0, benchmark_sharpe=1.0, information_ratio=0.3,
        beats_random_entry=True, n_trades_oos=100, positive_year_fraction=0.6,
        largest_year_excess_share=0.5, neighbour_sharpe_retention=0.7,
        max_drawdown=0.10, benchmark_max_drawdown=0.11, profit_factor=1.5,
        mean_net_return=0.01, median_net_return=0.001, top_decile_profit_share=0.9,
        cost_bps_per_side=25,
    )


def test_passing_result_is_only_eligible_on_paid_data(passing):
    paid = check_acceptance(passing)
    assert paid.verdict == "PASS"
    assert all(row.status == "PASS" and row.threshold for row in paid.criteria)
    free = check_acceptance(replace(passing, data_tier="FREE_SURVIVOR_BIASED"))
    assert free.verdict == "INELIGIBLE"
    assert free.criteria == paid.criteria


@pytest.mark.parametrize(("field", "value", "criterion"), [
    ("discovery_t", 2.99, "discovery_t"),
    ("validation_t", 1.99, "validation_t"),
    ("validation_t", -2.5, "validation_t"),
    ("holm_adjusted_p", 0.05, "holm_adjusted_p"),
    ("deflated_sharpe", 0.949, "deflated_sharpe"),
    ("deflated_sharpe_n", 2, "deflated_sharpe"),
    ("pbo_cscv", 0.20, "pbo_cscv"),
    ("sharpe", 0.99, "benchmark_sharpe"),
    ("information_ratio", 0.299, "information_ratio"),
    ("beats_random_entry", False, "random_entry"),
    ("n_trades_oos", 99, "n_trades_oos"),
    ("positive_year_fraction", 0.599, "positive_year_fraction"),
    ("largest_year_excess_share", 0.501, "largest_year_excess_share"),
    ("neighbour_sharpe_retention", 0.699, "parameter_plateau"),
    ("max_drawdown", 0.11, "max_drawdown"),
    ("profit_factor", 1.49, "profit_factor"),
    ("mean_net_return", 0, "mean_net_return"),
    ("median_net_return", 0, "median_net_return"),
    ("top_decile_profit_share", float("nan"), "top_decile_profit_share"),
    ("cost_bps_per_side", 24.99, "cost_bps_per_side"),
])
def test_single_failed_criterion(passing, field, value, criterion):
    report = check_acceptance(replace(passing, **{field: value}))
    assert report.verdict == "FAIL"
    assert {row.name for row in report.criteria if row.status != "PASS"} == {criterion}
    row = next(row for row in report.criteria if row.name == criterion)
    assert row.status == "FAIL" and row.threshold


@pytest.mark.parametrize(("field", "criterion"), [
    ("deflated_sharpe_n", "deflated_sharpe"),
    ("top_decile_profit_share", "top_decile_profit_share"),
    ("benchmark_max_drawdown", "max_drawdown"),
])
def test_missing_metrics_are_not_run(passing, field, criterion):
    report = check_acceptance(replace(passing, **{field: None}))
    assert report.verdict == "FAIL"
    assert {row.name: row.status for row in report.criteria if row.status != "PASS"} == {
        criterion: "NOT_RUN",
    }


@pytest.mark.parametrize(("bucket", "floor"), [("STANDARD", 25), ("SMALL_CAP", 50), ("UNDER_500M", 100)])
def test_cost_floors(passing, bucket, floor):
    assert check_acceptance(replace(passing, cap_bucket=bucket, cost_bps_per_side=floor)).verdict == "PASS"
    assert check_acceptance(replace(passing, cap_bucket=bucket, cost_bps_per_side=floor - 1)).verdict == "FAIL"
