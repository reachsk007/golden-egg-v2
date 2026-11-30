# Instructions for every agent working in this repo (Codex, Claude, others)

Read `PLAN.md` before any task. It is the contract: phases, gates, data sources, strategy order, risk rules and the acceptance bar. `CODEX_PROMPT.md` is the operating role and rules.

## Hard rules
- Work on a branch: `codex/<topic>` (Codex) or `claude/<topic>` (Claude). Open a PR to `main`. Never push to `main`. Sunny merges after Claude's review.
- Stay inside the current phase. Do not start the next phase until Sunny records the gate as passed in `reports/gates.md`.
- Spec before code; pre-register before backtest; log every variant in `research/trials.csv`.
- Free-data-first (PLAN.md §3a): all vendor access behind provider adapters; strategy/engine code never imports a vendor library; label every result with its data tier.
- No refactors or "enhancements" between monthly reviews. Bug fixes only, each with a failing test first.
- No secrets in git. Credentials only as environment variables / GitHub Actions secrets. Keep `.env.example` names only.
- No large data in git (`*.parquet`, `*.duckdb`, raw captures). Small fixtures under `tests/fixtures/` only.
- Never place real orders. Paper trading (Alpaca paper) only, and only in P4.
- Never fabricate data, results or citations. Mark anything unverified as unverified.

## Every PR must include
1. What changed and which PLAN.md section it implements.
2. How to run it, and the test command + result.
3. What could not be verified.
4. Open decisions for Sunny.

## Commands
- Setup: `./scripts/setup.sh`
- Tests: `uv run --locked pytest`
