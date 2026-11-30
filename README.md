# Golden Egg v2

Systematic multi-strategy research system: point-in-time data, one shared backtest engine,
pre-registered strategy tests, paper trading. Built by ChatGPT/Codex, reviewed by Claude,
merged by Sunny.

- [PLAN.md](PLAN.md) — phases, gates, tools, data sources, strategy order, risk rules, acceptance bar
- [CODEX_PROMPT.md](CODEX_PROMPT.md) — operating prompt for ChatGPT/Codex

Branches: `codex/<topic>` (Codex), `claude/<topic>` (Claude). Only merged PRs land on `main`.
Nothing is scheduled until each script is reviewed.

## Set up on the RTX laptop

1. In Windows, verify Ubuntu is running under WSL2 with `wsl -l -v`. Install
   [VS Code and the WSL extension](https://code.visualstudio.com/docs/remote/wsl).
   Open the checkout from Ubuntu so the editor and terminal both use WSL.
2. In Ubuntu, install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/).
   Keep the checkout in the WSL filesystem. Reserve 1 TB of free warehouse storage
   and check it from WSL with `df -h /path/to/warehouse`.
3. From the checkout, run `./scripts/setup.sh`. It installs Python 3.11 through uv,
   syncs the lockfile and runs the smoke tests. Re-run tests with
   `uv run --locked pytest`.
4. Use the [account checklist](research/data-sources.md) to verify access and
   licensing. Export credentials as environment variables. The names in
   [.env.example](.env.example) are placeholders for future integrations.
5. Review the [Week 1 handoff](reports/week-1.md) and [data QA plan](research/data-qa-plan.md).

## Review and operations

Use `codex/*` and `claude/*` branches. Claude reviews each PR against the
spec and plan before Sunny merges. Future scheduled runs must pin a release
tag. Data capture, backtesting, reporting and Alpaca paper orders are reserved
for their respective phases.
