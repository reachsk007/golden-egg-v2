# Paste this into Codex to start P0

Repo: https://github.com/reachsk007/golden-egg-v2 (main has PLAN.md, CODEX_PROMPT.md, AGENTS.md — read all three first; AGENTS.md rules apply to every task).

Task: finish P0 (PLAN.md §1, §2, §3, §3a) as one PR from branch `codex/p0-setup`.

1. Rebase your existing `codex/week-1-setup` work onto `main` (keep the uv/Python 3.11 setup, smoke tests, data-sources checklist and data QA plan). Fix the README links to `PLAN.md`.
2. **Free-data-first (PLAN.md §3a).** Add the provider interfaces (`PriceProvider`, `FilingsProvider`, `TrialsProvider`, `CalendarProvider`, `MacroProvider`) and the internal schemas they return, keyed by a stable internal `security_id`. Interfaces + schemas + contract tests only in P0 — no live capture jobs yet. Add a test that fails if any module outside `data/providers/` imports `yfinance`, `requests` to a vendor host, or any vendor SDK.
3. **Security master design** (`specs/security-master.md`): how `security_id` is assigned and kept stable across ticker changes, reuse and delistings, built from SEC EDGAR (`company_tickers.json`, CIK history, Form 25) and point-in-time S&P membership (fja05680/sp500). Include how a later Sharadar `permaticker` maps in. Spec only, for review.
4. **Data tier labelling:** add `data_tier` (`FREE_SURVIVOR_BIASED` | `PAID_POINT_IN_TIME`) to the result/trial schema and `research/trials.csv` header, with a test that the acceptance-bar check refuses `FREE_SURVIVOR_BIASED`.
5. **Ops proposals (docs only, `research/ops.md`):** run location (GitHub Actions capture + laptop backtests), raw-capture storage (Cloudflare R2 free tier vs alternatives, with costs and limits), backup, alert route (GitHub Actions failure email + daily heartbeat-checker design), GitHub Actions minutes estimate for daily capture.
6. `reports/gates.md` with P0 checklist rows and status; `reports/p0.md` handoff in the AGENTS.md PR format.

Out of scope for P0: live data capture, scheduling, backtests, strategy code, paid vendors. Stop after opening the PR and wait for Claude's review.
