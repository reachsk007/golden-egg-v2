# Week 1 review

**Decision pending.** The repository scaffold, Python 3.11 setup with a uv
lockfile, trial-log header, account checklist and data QA plan are ready for
review. See the [setup instructions](../README.md).

| Item | Status |
|---|---|
| Repository and phase boundaries | Scaffold branch `codex/p0-1-scaffold` targets `main` for Claude’s review. |
| Laptop | Verify WSL2 Ubuntu, VS Code, 1 TB free storage and the setup tests on the RTX laptop. Configure AC power to prevent sleep during runs and set future Task Scheduler jobs to wake the machine. |
| Accounts | Start with the free feeds under PLAN.md §3a. Verify access, quotas and archival rights in the [account checklist](../research/data-sources.md). |
| Operations | Confirm storage and nightly backup destination, alert route, GitHub Actions and TradingView MCP access. GitHub Actions will handle daily capture and Windows Task Scheduler will handle heavy backtests and minute data. Claude/Codex scheduling is reserved for reporting and analysis. |
| GPU | The environment covers CPU research. PyTorch or cuML can be evaluated for ML ranking or large sweeps when a reviewed workload needs them. |

Approve P0 after the laptop and account checks in PLAN.md §§2–3 are complete
and Claude has reviewed the handoff. P1 starts after this gate.

## Verification

The setup script passed on the Codex Linux workspace using CPython 3.11.18.
Pytest passed all 14 checks, covering the interpreter, imports and a
PyArrow-to-DuckDB Parquet round trip. The RTX laptop, credentials, entitlements,
schedulers, alerts and backups still require verification. Budget figures are
planning estimates.
