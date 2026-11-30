# Phase gates

**P0 sign-off pending Sunny.** Record decisions and verify the outstanding
setup items before marking P0 passed or authorizing P1. The P0 closeout
implementation is submitted in [PR #12](https://github.com/reachsk007/golden-egg-v2/pull/12).

| Item | Evidence (PR, file or command) | Status | Note |
| --- | --- | --- | --- |
| §1 P0 gate | [PLAN.md §1](../PLAN.md) | PENDING-SUNNY | Confirm the §2–3 checklist and record sign-off. |
| §1 Repository and setup | [PR #1](https://github.com/reachsk007/golden-egg-v2/pull/1) | DONE | Scaffold, locked Python environment and PR CI. |
| §1 Specs and internal contracts | [PR #4](https://github.com/reachsk007/golden-egg-v2/pull/4), [PR #6](https://github.com/reachsk007/golden-egg-v2/pull/6) | DONE | Provider contracts, security master design and fixture tests. |
| §1 Research and repo guards | [PR #8](https://github.com/reachsk007/golden-egg-v2/pull/8), [PR #12](https://github.com/reachsk007/golden-egg-v2/pull/12) | DONE | Trial ledger, acceptance checker, variant cap and CI guards implemented and tested locally. |
| §1 Operations proposal | [PR #10](https://github.com/reachsk007/golden-egg-v2/pull/10) | DONE | Recommendations documented. Operational verification remains open below. |
| §1 Keys in environment variables | [.env.example](../.env.example), [ops §6](../research/ops.md#6-secrets) | PENDING-SUNNY | Placeholders and policy exist. Verify contact, secret scopes and push protection. |
| §2 RTX laptop, WSL2, Python 3.11, uv, Git and VS Code | [Setup](../README.md), `./scripts/setup.sh` | PENDING-SUNNY | Setup verified in Linux CI and workspace. Confirm on the laptop. |
| §2 Power and wake settings | [ops §1](../research/ops.md#1-run-location) | PENDING-SUNNY | Verify AC sleep and wake settings. UPS optional. |
| §2 Storage and warehouse format | [ops §2](../research/ops.md#2-raw-capture-storage) | PENDING-SUNNY | Confirm 1 TB free locally and approve storage. Warehouse implementation is P1. |
| §2 Research libraries and shared engine | [pyproject.toml](../pyproject.toml), [environment tests](../tests/test_environment.py) | DONE | Library imports and Parquet/DuckDB smoke test pass. Event-driven engine is P2. |
| §2 GPU tooling | [PLAN.md §2](../PLAN.md) | PENDING-SUNNY | Confirm CPU-first and defer PyTorch or cuML until a reviewed workload needs it. |
| §2 Schedulers | [ops §1](../research/ops.md#1-run-location) | DEFERRED-P1 | PR tests run now. Capture and laptop task configuration follow approval. Reporting comes later. |
| §2 Monitoring | [ops §5](../research/ops.md#5-alerts-and-heartbeats) | DEFERRED-P1 | Implement heartbeats and prove end-to-end failure email delivery. |
| §2 Backups and registry | [ops §§3–4](../research/ops.md#3-security-master-id-registry) | DEFERRED-P1 | Establish registry backup, nightly sync and monthly restore drill after approval. |
| §2 TradingView | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Verify MCP access for visual checks. |
| §3 Daily equities and delistings | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Purchase deferred to the first pre-registered module in P3. |
| §3 Minute bars and options | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Verify Massive account tier when needed for intraday research. |
| §3 yfinance daily cross-check | [ops §8](../research/ops.md#8-rate-limits-and-etiquette) | DEFERRED-P1 | Verify sample coverage and terms. |
| §3 Crypto daily and minute | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Verify endpoint terms and limits. |
| §3 SEC EDGAR | [ops §§6 and 8](../research/ops.md#6-secrets) | PENDING-SUNNY | Designate the SEC contact and test access in P1. |
| §3 ClinicalTrials.gov | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Verify archival and pagination on the public API. |
| §3 FDA and PDUFA calendars | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Verify coverage, rights and optional key needs. |
| §3 Conference abstracts | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Check calendar availability, embargoes and terms. |
| §3 FINRA short interest | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Verify publication dates and terms. |
| §3 Earnings dates and estimates | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Select feed and check tier and as-of coverage. |
| §3 IPO pricing and lockups | [Data-source checklist](../research/data-sources.md) | DEFERRED-P1 | Verify dated filing and calendar coverage. |
| §3 ARK daily trades | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Confirm disclosure access and archive rights. |
| §3 Congressional disclosures | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Confirm existing Quiver key and entitlements privately. |
| §3 Unusual options flow | [Data-source checklist](../research/data-sources.md) | PENDING-SUNNY | Optional paid access deferred until reviewed. |
| §3 FRED and Cboe VIX | [ops §8](../research/ops.md#8-rate-limits-and-etiquette) | PENDING-SUNNY | Confirm FRED key and Cboe terms. Verify historical vintages in P1. |
| §3a Private raw-capture bucket | [ops §2](../research/ops.md#2-raw-capture-storage) | PENDING-SUNNY | Approve provider and account terms before provisioning. |

## Sunny decisions

| Decision from operations proposal | Claude's recommendation | Sunny's answer |
| --- | --- | --- |
| 1. Run location | Hybrid. Actions for eligible capture and laptop for private workloads. | |
| 2. Raw-capture storage | Private R2 Standard initially. Revisit B2 if volume or native versioning warrants it. | |
| 3. ID registry | Private immutable snapshots plus offline backup. | |
| 4. Backups | Nightly WSL sync and encrypted external copy. Retain 30 nightly and 12 monthly recovery points for derived state and test restores monthly. | |
| 5. Alerts | GitHub failure email and laptop checker-silence detection. Consider push after the email drill. | |
| 6. Secrets and SEC contact | Scoped job credentials, isolated fork tests and an approved SEC contact. | |
| 7. Public-repo rules | Approve the public allowlist and enforce the file-policy check before capture. | |
| 8. Rate limits | Approve conservative defaults. Verify each source's quota before enabling it. | |
| 9. Cost assumptions | Approve the $0 service estimate within the R2 free allowance, then reassess as storage grows. | |
