# Strategy preregistration

- Module and hypothesis ID
- Hypothesis and tradeable mechanism. Identify who is on the other side and why the edge should persist after costs.
- Universe and benchmarks
- Data source, release and tier
- Discovery dates
- Validation dates
- Planned variants. List each ID and its exact parameter configuration before running. Limit the list to 10.
- Market-cap cost buckets and basis points per side
- Random-entry control on the same securities and holding periods

## Pass criteria

| Criterion | Threshold |
| --- | --- |
| Discovery and validation | Discovery t ≥ 3.0 and validation t ≥ 2.0 with the same sign |
| Multiple testing | Holm-adjusted p < 0.05 |
| Deflated Sharpe | ≥ 0.95 using the count of all configurations tried for the hypothesis, including failures |
| PBO | CSCV PBO < 0.20 |
| Benchmarks | Sharpe ≥ benchmark and information ratio ≥ 0.3 |
| Random-entry control | Strategy beats the control |
| Trade count | ≥ 100 out-of-sample trades |
| Calendar years | Positive excess in ≥ 60% of years and largest yearly contribution ≤ 50% of total excess |
| Parameter plateau | Neighbours within ±20% retain ≥ 70% of Sharpe |
| Drawdown | Strictly shallower than benchmark |
| Trade returns | Profit factor ≥ 1.5 and positive mean and median net return per trade |
| Tail dependence | Report the top decile's share of profit |
| Costs | ≥ 25 bps/side standard, ≥ 50 small cap, ≥ 100 under $500M |
| Eligibility | Every required metric is available and data tier is `PAID_POINT_IN_TIME` |

Log every run using [the trial log](../trials.csv). Results from
`FREE_SURVIVOR_BIASED` data are ineligible for acceptance.
