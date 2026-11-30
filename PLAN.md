# Golden Egg v2 — Build Plan & Checklist

Owner: Sunny · Builder: ChatGPT/Codex · Reviewer: Claude · Machine: RTX laptop (+ GitHub Actions for daily capture)
Started: 2026-11-30 · Status: PLAN (nothing scheduled)

## 0. The rules that stop the "build → enhance → rebuild" loop

1. **One spec per strategy, frozen before code.** Rules, parameters, universe, entry/exit, costs written first (`specs/<strategy>.md`). Code implements the spec; it does not invent it.
2. **Pre-register every backtest.** Hypothesis, variants to try (max 10 per strategy), train/test dates and pass bar written *before* the run. Every variant tried is logged (`research/trials.csv`) — it feeds the deflated Sharpe.
3. **One acceptance bar for everything** (from the vault's Golden Cross Validation Manual §4): out-of-sample after 25 bps/side, t ≥ 3 discovery / ≥ 2 validation same sign, Holm-adjusted p < 0.05, deflated Sharpe ≥ 0.95, PBO < 0.20, beats benchmark Sharpe and IR ≥ 0.3, beats random-entry control, ≥ 100 OOS trades, positive in ≥ 60% of years, parameter plateau ±20%.
4. **Pass → paper trade 3 months. Fail → killed, not tweaked.** A failed strategy may be re-proposed once, as a new pre-registered spec, at the monthly review only.
5. **Change window = monthly review only.** Between reviews: bug fixes only, with a test that reproduces the bug. No "small improvements".
6. **Every PR is reviewed by Claude** against the spec and this checklist before Sunny merges. Branches: `codex/*`, `claude/*`. Nothing lands on `main` directly.
7. **Point-in-time or it doesn't count.** No feature may use data published after the signal timestamp (filing acceptance time, PR time, 13F filing date — never quarter-end).
8. **Version and freeze.** Each strategy release is tagged (`<strategy>-vX.Y`); scheduled runs pin a tag, never `main`.

## 1. Phases (gates — do not start the next until the current one passes)

| Phase | Weeks | Output | Gate |
|---|---|---|---|
| P0 Setup | 1 | Laptop env, repo, data accounts, keys in env vars | Checklist §2–3 all ticked |
| P1 Data layer | 2–4 | Point-in-time warehouse (Parquet + DuckDB), daily capture jobs | Data QA report: no gaps, delisted names present, timestamps verified |
| P2 Engine | 5–6 | One shared event-driven backtester + paper ledger | Engine tests pass; reproduces a known textbook result (e.g. SPY 50/200 cross) |
| P3 Strategies | 7–14 | One strategy at a time, in priority order §4 | Each: spec → pre-reg → backtest → acceptance bar → keep/kill |
| P4 Paper | 15–27 | Survivors run live on paper, scheduled | 3 months, live vs backtest within tolerance |
| P5 Portfolio | 28+ | Combine survivors with regime overlay + risk caps | Portfolio passes the same bar; Sunny decides on real money |

## 2. Tools checklist

- [ ] RTX laptop: Windows + WSL2 Ubuntu, Python 3.11 (one version only), `uv` for env, Git, VS Code
- [ ] Power settings: never sleep on AC; Task Scheduler "wake to run"; UPS optional
- [ ] Storage: 1 TB free; Parquet files + DuckDB (no server DB needed)
- [ ] Libraries: pandas, polars, duckdb, pyarrow, numpy, scipy, statsmodels, scikit-learn, hmmlearn, vectorbt (fast sweeps), custom event-driven engine for final tests, matplotlib/plotly, pytest
- [ ] GPU use (only where it helps): PyTorch/cuML for ML ranking models and large parameter sweeps — not needed for rule-based strategies
- [ ] Schedulers: **GitHub Actions** for daily data capture (survives laptop off); **Windows Task Scheduler** on the laptop for heavy backtests/minute data; Claude/Codex scheduled tasks only for the *reporting/analysis* layer
- [ ] Monitoring: each job writes a heartbeat row; a daily "missed run" check alerts (push/email) — no more silent deaths like Oct 23
- [ ] Backups: warehouse synced nightly to external drive or cloud bucket; git for code, specs and small reports only (no large data in git)
- [ ] TradingView: MCP connector (charts, screener, Pine for visual check only — signals computed in Python)

## 3. Data & website access checklist

| Need | Source | Cost | Status |
|---|---|---|---|
| Survivorship-free daily US equities + delisted + index membership history | **Norgate Data** (best value) or Sharadar (Nasdaq Data Link) | ~$300–650/yr | [ ] |
| Minute bars (liquidity sweeps, intraday) + options | Polygon.io (Massive) Stocks Starter/Developer; options tier if needed | ~$30–200/mo | [ ] |
| Free daily cross-check | yfinance (unofficial, no delisted — never sole source for backtests) | Free | [ ] |
| Crypto daily/minute | Binance/Coinbase public APIs, CryptoCompare | Free | [ ] |
| SEC filings (Form 4, 13F, 13D/G, 8-K, S-1/424B, 10-Q cash) | SEC EDGAR API + full-text search (set User-Agent) | Free | [ ] |
| Clinical trials | ClinicalTrials.gov API v2 (archive daily — history of *changes* is the edge) | Free | [ ] |
| FDA: PDUFA dates, AdComs, approvals, CRLs | FDA calendars + openFDA; BiopharmCatalyst / RTTNews for PDUFA calendar | Free–$30/mo | [ ] |
| Conference abstracts (ASCO, ASH, ESMO, AACR) | Conference sites — dates calendar | Free | [ ] |
| Short interest | FINRA (bi-monthly) | Free | [ ] |
| Earnings dates/estimates | Finnhub / FMP free tier; Nasdaq calendar | Free–$20/mo | [ ] |
| IPO calendar, pricing, lockup expiries | Nasdaq IPO calendar, SEC S-1/424B, IPOScoop | Free | [ ] |
| ARK daily trades | ARK daily trade emails/CSV | Free | [ ] |
| Congress trades | Quiver Quant (existing key) | Paid | [ ] |
| Unusual options flow (optional, later) | Unusual Whales / Polygon options | $50+/mo | [ ] |
| Macro/regime | FRED API, VIX from CBOE | Free | [ ] |

### 3a. Free-data-first (decision 2026-11-30)

Build on free sources now; paid vendors are added later as adapters, with no strategy code changes.

1. **Adapter rule.** Every feed sits behind a provider interface (`PriceProvider`, `FilingsProvider`, `TrialsProvider`, `CalendarProvider`, `MacroProvider`) that returns one internal schema keyed by a stable internal `security_id`. Strategy, engine and report code never import a vendor library. Adding Sharadar/Norgate/Polygon = one new adapter + its tests.
2. **Free now, full quality:** SEC EDGAR, ClinicalTrials.gov, openFDA/FDA calendars, FINRA short interest, FRED, Cboe VIX, ARK daily trades, Nasdaq IPO/earnings calendars, crypto exchange APIs.
3. **Free now, degraded:** prices from yfinance (Stooq as cross-check). No delisted history → survivorship bias. Mitigation: build the security master from EDGAR (`company_tickers`, Form 25 delistings, CIK history) and point-in-time S&P membership (fja05680/sp500), so delisted names are *known and counted* even without prices.
4. **Labelling.** Every backtest records its data tier: `FREE_SURVIVOR_BIASED` or `PAID_POINT_IN_TIME`. A `FREE_SURVIVOR_BIASED` result can rank ideas and kill bad ones, but **cannot pass the acceptance bar or enter paper trading**. Strategies that look good on free data are re-run on paid data before any keep decision.
5. **When to buy:** at the start of P3, once module 1 has a pre-registered spec. Buy only the datasets that spec needs (likely Sharadar Core US Equities prices + delisted + tickers).
6. **Capture runs in GitHub Actions** (free for private repos within monthly minutes). Raw captures go to object storage, not git — proposal: Cloudflare R2 free tier (10 GB), synced nightly to the laptop. Sunny approves the storage choice in P0.

**Start the clock on day 1:** anything without free history (trial-registry changes, PDUFA calendars, ARK trades, news timestamps) must be archived daily from now — it becomes your proprietary point-in-time dataset.

## 4. Strategy modules (build in this order; one at a time)

| # | Module | Data needed | Testable history |
|---|---|---|---|
| 1 | Golden cross / death cross + leg/retest (port existing vault logic) | Daily, survivorship-free | 20+ yrs |
| 2 | Trendline / base breakouts (VCP, pivots) + RS rating | Daily | 20+ yrs |
| 3 | Post-gap continuation (MRNA-type) | Daily + earnings/8-K timestamps | 15+ yrs |
| 4 | Smart-money flow: 13F changes (filed date), insider cluster buys, 13D, ARK daily trades | EDGAR | 13F/Form 4: 20 yrs; ARK: 2017+ |
| 5 | Bio pre-catalyst (PDUFA/Phase 3 run-up + specialist-fund ownership) | FDA + trials + EDGAR | PDUFA ~10 yrs (hand-built); trials archive from now |
| 6 | Early IPO (first base breakout, post-lockup, analyst initiation at quiet-period end) | IPO dates, lockups, daily | 15+ yrs |
| 7 | Liquidity sweeps / stop runs (intraday) | Minute bars | 3–5 yrs (paid data) |
| 8 | Regime overlay (HMM, breadth, VIX) applied to all | Index + macro | 20+ yrs |

## 5. Risk & ops (fixed, not optimized)

- [ ] Position risk 0.5–1% of equity per trade; sector cap 25%; single binary-event cap 2%
- [ ] Next-open fills, 25 bps/side costs (50 bps small caps, 100 bps < $500M cap)
- [ ] Liquidity filter: price ≥ $2, 20-day $ volume ≥ $2M
- [ ] Paper first (Alpaca paper). Real money is a separate manual decision by Sunny.

## 6. Review cadence

- Daily: automated runs + heartbeat check (no human input)
- Weekly (Sunday): auto report — signals, paper P&L, live-vs-backtest drift
- Monthly: the only change window — keep/kill/new pre-registered specs; Claude reviews

## 7. Known traps (each must be handled, with a test)

Survivorship bias · look-ahead (filing time vs period end) · 13F 45-day lag · adjusted-price stops · overlapping windows (block bootstrap) · too many variants (deflated Sharpe) · sector-wide moves mistaken for alpha (benchmark vs XBI/QQQ/IWM) · halts/gaps through stops · tiny samples in bio events · laptop sleep / silent job failure.
