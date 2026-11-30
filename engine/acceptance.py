"""Evaluate precomputed, net-of-cost strategy metrics against the research bar."""

from dataclasses import dataclass
from math import isfinite
from typing import Literal, get_args

from data.schemas import DataTier

DISCOVERY_T_MIN = 3.0
VALIDATION_T_MIN = 2.0
HOLM_P_MAX = 0.05
DEFLATED_SHARPE_MIN = 0.95
PBO_MAX = 0.20
INFORMATION_RATIO_MIN = 0.3
OOS_TRADES_MIN = 100
POSITIVE_YEARS_MIN = 0.60
SINGLE_YEAR_SHARE_MAX = 0.50
NEIGHBOUR_RADIUS = 0.20
NEIGHBOUR_SHARPE_MIN = 0.70
PROFIT_FACTOR_MIN = 1.5
NET_RETURN_FLOOR = 0.0

CapBucket = Literal["STANDARD", "SMALL_CAP", "UNDER_500M"]
COST_BPS_MIN: dict[CapBucket, int] = {"STANDARD": 25, "SMALL_CAP": 50, "UNDER_500M": 100}


@dataclass(frozen=True, kw_only=True)
class StrategyResult:
    """Convention: drawdowns are positive magnitudes and shares use unit fractions.

    Populate n_variants from TrialLog.count_variants at assessment time.
    deflated_sharpe_n records the N actually used for the supplied statistic.
    """

    data_tier: DataTier
    cap_bucket: CapBucket
    discovery_t: float | None = None
    validation_t: float | None = None
    holm_adjusted_p: float | None = None
    deflated_sharpe: float | None = None
    deflated_sharpe_n: int | None = None
    n_variants: int | None = None
    pbo_cscv: float | None = None
    sharpe: float | None = None
    benchmark_sharpe: float | None = None
    information_ratio: float | None = None
    beats_random_entry: bool | None = None
    n_trades_oos: int | None = None
    positive_year_fraction: float | None = None
    largest_year_excess_share: float | None = None
    neighbour_sharpe_retention: float | None = None
    max_drawdown: float | None = None
    benchmark_max_drawdown: float | None = None
    profit_factor: float | None = None
    mean_net_return: float | None = None
    median_net_return: float | None = None
    top_decile_profit_share: float | None = None
    cost_bps_per_side: float | None = None

    def __post_init__(self) -> None:
        if self.data_tier not in get_args(DataTier):
            raise ValueError("Invalid data_tier")
        if self.cap_bucket not in COST_BPS_MIN:
            raise ValueError("Invalid cap_bucket")


CriterionStatus = Literal["PASS", "FAIL", "NOT_RUN"]
Verdict = Literal["PASS", "FAIL", "INELIGIBLE"]


@dataclass(frozen=True)
class Criterion:
    name: str
    status: CriterionStatus
    observed: float | bool | tuple[float | None, ...] | None
    threshold: str


@dataclass(frozen=True)
class AcceptanceReport:
    verdict: Verdict
    criteria: tuple[Criterion, ...]


def _numeric(value: float | None) -> bool:
    return type(value) in (int, float) and isfinite(value)


def _check(name, observed, threshold, predicate, *required) -> Criterion:
    values = required or (observed,)
    if any(value is None for value in values):
        status = "NOT_RUN"
    else:
        valid = type(observed) is bool if name == "random_entry" else all(map(_numeric, values))
        status = "PASS" if valid and predicate() else "FAIL"
    return Criterion(name, status, observed, threshold)


def check_acceptance(result: StrategyResult) -> AcceptanceReport:
    """Assess every criterion. Free data always yields INELIGIBLE.

    Measure edges as positive t-statistics, including short strategies whose
    profitable short returns are positive. With a positive validation t,
    same-sign therefore requires discovery_t > 0.
    """
    r = result
    cost_floor = COST_BPS_MIN[r.cap_bucket]
    criteria = (
        _check("discovery_t", r.discovery_t, f">= {DISCOVERY_T_MIN}", lambda: r.discovery_t >= DISCOVERY_T_MIN),
        _check("validation_t", r.validation_t, f">= {VALIDATION_T_MIN}, same sign as discovery",
               lambda: r.validation_t >= VALIDATION_T_MIN and r.discovery_t > 0, r.validation_t, r.discovery_t),
        _check("holm_adjusted_p", r.holm_adjusted_p, f"0 <= p < {HOLM_P_MAX}",
               lambda: 0 <= r.holm_adjusted_p < HOLM_P_MAX),
        _check("deflated_sharpe", (r.deflated_sharpe, r.deflated_sharpe_n, r.n_variants),
               f">= {DEFLATED_SHARPE_MIN} with N equal to logged variants and N >= 1",
               lambda: DEFLATED_SHARPE_MIN <= r.deflated_sharpe <= 1
               and type(r.deflated_sharpe_n) is int and type(r.n_variants) is int
               and r.deflated_sharpe_n == r.n_variants >= 1,
               r.deflated_sharpe, r.deflated_sharpe_n, r.n_variants),
        _check("pbo_cscv", r.pbo_cscv, f"0 <= PBO < {PBO_MAX}", lambda: 0 <= r.pbo_cscv < PBO_MAX),
        _check("benchmark_sharpe", (r.sharpe, r.benchmark_sharpe), ">= benchmark",
               lambda: r.sharpe >= r.benchmark_sharpe, r.sharpe, r.benchmark_sharpe),
        _check("information_ratio", r.information_ratio, f">= {INFORMATION_RATIO_MIN}",
               lambda: r.information_ratio >= INFORMATION_RATIO_MIN),
        _check("random_entry", r.beats_random_entry, "must beat random-entry control",
               lambda: r.beats_random_entry is True),
        _check("n_trades_oos", r.n_trades_oos, f">= {OOS_TRADES_MIN}",
               lambda: type(r.n_trades_oos) is int and r.n_trades_oos >= OOS_TRADES_MIN),
        _check("positive_year_fraction", r.positive_year_fraction, f">= {POSITIVE_YEARS_MIN}",
               lambda: POSITIVE_YEARS_MIN <= r.positive_year_fraction <= 1),
        _check("largest_year_excess_share", r.largest_year_excess_share, f"<= {SINGLE_YEAR_SHARE_MAX}",
               lambda: 0 <= r.largest_year_excess_share <= SINGLE_YEAR_SHARE_MAX),
        _check("parameter_plateau", r.neighbour_sharpe_retention,
               f">= {NEIGHBOUR_SHARPE_MIN} within ±{NEIGHBOUR_RADIUS:.0%}",
               lambda: r.neighbour_sharpe_retention >= NEIGHBOUR_SHARPE_MIN),
        _check("max_drawdown", (r.max_drawdown, r.benchmark_max_drawdown), "< benchmark magnitude",
               lambda: 0 <= r.max_drawdown < r.benchmark_max_drawdown, r.max_drawdown, r.benchmark_max_drawdown),
        _check("profit_factor", r.profit_factor, f">= {PROFIT_FACTOR_MIN}", lambda: r.profit_factor >= PROFIT_FACTOR_MIN),
        _check("mean_net_return", r.mean_net_return, f"> {NET_RETURN_FLOOR}", lambda: r.mean_net_return > NET_RETURN_FLOOR),
        _check("median_net_return", r.median_net_return, f"> {NET_RETURN_FLOOR}", lambda: r.median_net_return > NET_RETURN_FLOOR),
        _check("top_decile_profit_share", r.top_decile_profit_share, "must be reported", lambda: True),
        _check("cost_bps_per_side", r.cost_bps_per_side, f">= {cost_floor} bps/side ({r.cap_bucket})",
               lambda: r.cost_bps_per_side >= cost_floor),
    )
    if r.data_tier == "FREE_SURVIVOR_BIASED":
        return AcceptanceReport("INELIGIBLE", criteria)
    verdict = "PASS" if all(row.status == "PASS" for row in criteria) else "FAIL"
    return AcceptanceReport(verdict, criteria)
