# P0 operations proposal

Decision draft for [PLAN.md §§2, 3a, 5–6](../PLAN.md). No services are provisioned.
Pricing and published limits were checked November 29, 2026 (CT). Runtime,
volume and retention figures are planning assumptions to validate in P1.

## 1. Run location

| Option | Trade-off |
| --- | --- |
| GitHub Actions only | Standard public Linux runners have no minute charge and capture can run while the laptop is off. Schedule delays, runner limits, public logs and vendor hosting terms constrain the workload. |
| RTX laptop only | Keeps licensed research local and supports longer jobs. Sleep, connectivity and power failures can lose first observations. |
| Both | Public Actions runs eligible capture and heartbeat checks. WSL2 handles private warehouse assembly, nightly sync, heavy backtests and minute data. |

| Job | Location | Estimated elapsed time per run |
| --- | --- | ---: |
| SEC, FDA, trials, filings and eligible calendar snapshots | Action, daily | 8–15 min |
| Eligible market cross-checks and macro snapshots | Action, daily | 3–7 min |
| Heartbeat checker | Separate Action, daily after capture deadline | 1–2 min |
| Incremental warehouse sync and validation | Laptop, nightly | 5–20 min |
| Large backtests or licensed minute-data jobs | Laptop, later phases | 30–180 min |
| Sunday report assembly | Laptop or approved reporting task, later phase | 5–15 min |

Daily Actions jobs total an estimated 360–720 runner minutes in 30 days.
Use the exchange calendar for session-only sources and retain daily cadence for
feeds whose historical vintages matter. Schedule away from the top of the hour.
Scheduled workflows are declared on the default branch. Pin the capture code
checkout to a reviewed release tag. Laptop tasks wake on AC with a catch-up
policy and log delayed runs. Paper routing remains a P4 activity using dedicated
paper credentials. [GitHub billing](https://docs.github.com/en/actions/concepts/billing-and-usage) ·
[Workflow events and schedule limits](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)

**Recommendation.** Use both, with eligible capture off the laptop.

**Decision needed from Sunny.** Choose both, Actions only, or laptop only.

## 2. Raw-capture storage

Storage-only USD per 30-day month, at steady retained volume in decimal GB.
Charges can vary with operation volume, egress, retention and taxes.

| Option | Free allowance and egress | 10 GB | 100 GB | 500 GB | Private access and Actions authentication |
| --- | --- | ---: | ---: | ---: | --- |
| Cloudflare R2 Standard | 10 GB-month, 1M Class A and 10M Class B ops monthly. No Internet egress charge. Storage overage $0.015/GB-month. | $0 | $1.35 | $7.35 | Private bucket with public access disabled. Use scoped temporary S3 credentials where available, obtained from a protected parent token. Limit write credentials to the capture bucket and appropriate prefixes. |
| Backblaze B2 pay-as-you-go | First 10 GB free. $6.95/TB per 30 days. Free egress up to 3× average monthly storage, then $0.01/GB. A/B/C calls free. Class D charges may apply. | $0 | $0.63 | $3.41 | Private bucket with a bucket/prefix-restricted application key, only the required capabilities, and expiration/rotation. Treat credentials as scoped keys unless short-lived issuance is verified. |
| Laptop-only | No cloud storage or egress bill. Capacity is limited by available disk. | $0 incremental | $0 incremental | $0 incremental | Private local files. Capture runs locally. A hosted runner cannot write to the laptop without a separate private transfer design. Hardware, power and backup media are separate. |

Keep capture data and manifests in private storage. Commit code and synthetic
fixtures only for this subsystem. Public Actions logs, artifacts, summaries and
caches must contain no captured data. Use a separate download credential for the
laptop and avoid giving capture credentials administrative access.

[R2 pricing](https://developers.cloudflare.com/r2/pricing/) ·
[R2 temporary credentials](https://developers.cloudflare.com/api/resources/r2/subresources/temporary_credentials/methods/create/) ·
[B2 pricing](https://www.backblaze.com/cloud-storage/pricing) ·
[B2 application keys](https://www.backblaze.com/docs/cloud-storage-application-keys) ·
[B2 bucket access](https://www.backblaze.com/docs/cloud-storage-buckets)

**Recommendation.** Start with private R2 Standard. Revisit B2 if stored
volume makes the price difference material or native object versions are needed.

**Decision needed from Sunny.** Choose R2, B2, or laptop-only.

## 3. Security-master ID registry

The registry is the source of truth for allocations in the
[security-master spec](../specs/security-master.md). One writer allocates IDs
against the latest verified snapshot. A missing registry blocks allocation and
rebuild. Retired IDs stay registered.

| Option | Consequence |
| --- | --- |
| Small public CSV | Git review and version history make IDs easy to recover. Include only UUID, CIK and approved public evidence pointers. History exposes all published mappings. |
| Private bucket with versioned snapshots | Keeps provenance private. Store immutable release-keyed snapshots and a manifest. R2 lacks S3 bucket versioning, so use unique object names and a dedicated bucket-lock policy where supported. |
| Both | Publish only the approved minimal mirror. The private registry remains authoritative. Reconcile the mirror to its source snapshot before publishing. |

Each manifest records release, predecessor, row count, SHA-256 of the canonical
registry and a previous-row integrity check. A checksum has no meaningful
size ordering. Verify it against the manifest and verify that every prior
allocation still exists with the same identity, including retired records.
Reject unexpected row-count decreases, checksum mismatches and changed or
missing prior IDs. Write and verify the snapshot before marking it current.

To restore, pause writing, recover the latest validated snapshot and manifest
from the bucket or offline backup, confirm SHA-256 and row count and verify
unique IDs and continuity against the previous manifest. Run a known CIK and
ticker lookup before resuming. Investigate missing releases before making
new allocations. [R2 S3 compatibility](https://developers.cloudflare.com/r2/api/s3/api/) ·
[R2 bucket locks](https://developers.cloudflare.com/r2/buckets/bucket-locks/)

**Recommendation.** Keep the registry in private versioned snapshots and on
nightly offline backup.

**Decision needed from Sunny.** Choose public CSV, private registry, or private
registry plus public mirror.

## 4. Backups

Nightly pull new completed captures, manifests, warehouse releases and registry
snapshots to WSL2. Keep an encrypted independent external-drive backup of the
registry and warehouse, subject to feed terms. Preserve immutable originals
needed for point-in-time replay. Keep registry allocation snapshots indefinitely
and retain 30 nightly recovery points plus 12 monthly checkpoints for derived
warehouse and operations state. Expiry applies to recovery copies once another
verified copy exists. Snapshot consistent DuckDB state after checkpoint or
rebuild from versioned Parquet.

Once each month, restore a registry release and one sampled warehouse partition
into a scratch directory. Verify manifest checksums and row counts. Compare a
recorded DuckDB query with a deterministic cutoff and sorted result against
the release baseline. Log date, release, outcome and elapsed restore time.
Treat an unsuccessful restore as an operational failure.

**Recommendation.** Use nightly private-bucket-to-WSL sync and an encrypted
external copy with a monthly restore drill.

**Decision needed from Sunny.** Approve the backup target and retention, yes or no.

## 5. Alerts and heartbeats

Record job ID, expected slot, attempt, release tag, start and finish UTC,
status, safe error category and manifest reference in private storage. Persist
a start heartbeat and terminal success or failure. Emit success after the
manifest is committed. Keep prior attempts. A second daily job derives the
expected slots from reviewed schedules and market calendars, then compares
them with heartbeats. After a proposed 60-minute grace period, flag absent
attempts, a failure without a successful retry, or a start without a terminal
record by the deadline. An unreadable store is a checker failure.

Fail the checker with a sanitized job ID and slot. Use GitHub Actions failure
email with the scheduled actor's notification settings verified. For an
end-to-end drill, run a test-only expected slot with a missing heartbeat and
confirm Sunny receives the email with the correct slot. Then exercise a failed
attempt and a stale start, rerun with a successful heartbeat and verify the
alert clears. Public schedules can be delayed or disabled after inactivity.
A laptop check for the checker's own heartbeat can catch a common Actions
outage when the laptop is up. Optional push uses an approved route and the
same sanitized fields. [GitHub notification behavior](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs) ·
[Scheduled workflow limitations](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

**Recommendation.** Use failure email and a laptop check for checker silence.

**Decision needed from Sunny.** Choose email only or email plus an approved push route.

## 6. Secrets

Store GitHub job credentials only in Actions secrets, scoped to the trusted
job or environment. Keep push protection enabled. Avoid echoing secrets,
request headers, credential-bearing URLs, debug dumps and remote exception
bodies. Use redacted summaries and mask temporary tokens. Store laptop
credentials in a local secret store and inject them at runtime.

| Future job | Minimum access |
| --- | --- |
| SEC capture | Object write credential and `SEC_USER_AGENT` containing a project identifier and monitored contact email. The header identifies the client to SEC and stays out of public logs. |
| Trials and FDA capture | Object write credential. Add an openFDA key only if quota requires one. |
| Macro capture | FRED API key and object write credential. |
| Other eligible capture | Separate source key only for feeds requiring it, plus scoped object writes. |
| Checker | Read-only access to heartbeat objects. Optional push credential only in the alert job. |
| Laptop sync and backup | Read-only cloud download, with registry and backup write access restricted to their respective writers. |
| P4 paper execution | Dedicated Alpaca paper keys limited to the paper runtime. |

Use `pull_request` for fork tests with read-only repository access and no
secrets. Avoid `pull_request_target` for untrusted checkout or execution.
Only trusted release jobs receive capture credentials. [GitHub secrets](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions) ·
[Workflow event security](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) ·
[GitHub push protection](https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection)

**Recommendation.** Use scoped credentials per job and keep fork tests isolated.

**Decision needed from Sunny.** Approve this secret model and designate the SEC contact, yes or no.

## 7. Public-repo rules

Commit code, specs, preregistrations, the trial log and aggregate reports only
after confirming they contain no secrets or restricted vendor-derived data.
Keep raw captures, warehouse files, vendor data, paid-feed outputs, per-trade
paid data and other license-restricted material private. Keep restricted trial
details in private storage and publish only approved fields. Treat public Actions
logs, artifacts and job summaries as public disclosure surfaces. Removing a file
from Git later cannot recall copies.

Proposed ignore patterns include `data/raw/`, `data/captures/`, `data/vendor/`,
`data/registry/`, `reports/private/`, `*.duckdb.*`, `*.parquet`, `*.arrow`,
and `*.sqlite*`. Preserve the existing secret exclusions. A future PR check
should inspect every added or modified blob, reject data paths, binary files,
and files exceeding a proposed 1 MiB, and allow small, reviewed synthetic fixtures
and explicitly designated text ledger files. Test it with prohibited paths
and a binary renamed to a text extension.

Redistribution review for each row in [data sources](data-sources.md).
All raw payloads stay private under this proposal even where public reuse is
permitted. Unknown rights remain unverified until the applicable terms are reviewed.

| Source | Redistribution status or handling |
| --- | --- |
| Norgate and Sharadar | Licensed equity data and derivative-output terms unverified. Keep feeds and paid outputs private. |
| Massive and optional Massive options | Entitlements and exchange redistribution rights unverified. Keep private. |
| yfinance and Stooq cross-check | Library availability does not convey market-data rights. Terms unverified for project redistribution. |
| Binance, Coinbase and CryptoCompare | Public API access does not establish redistribution rights. Check product and regional terms. |
| SEC EDGAR | SEC states public filing content is free to access and reuse. Retain provenance and check any separate third-party terms for other materials. [SEC FAQ](https://www.sec.gov/files/about/webmaster-faq.htm) |
| ClinicalTrials.gov | Check the registry terms for attribution and submitted content before republishing. Project-specific rights unverified. [ClinicalTrials.gov terms](https://clinicaltrials.gov/about-site/terms-conditions) |
| FDA, openFDA, BiopharmCatalyst and RTTNews | Check dataset-specific FDA terms and third-party material separately. Commercial-calendar redistribution rights unverified. [openFDA terms](https://open.fda.gov/terms/) |
| ASCO, ASH, ESMO and AACR | Link and cite calendars. Abstract copying and embargo terms need conference-specific review. |
| FINRA short interest | Review dataset and use terms before sharing extracts. Redistribution unverified. |
| Finnhub, FMP and Nasdaq earnings | Free access does not establish rights to publish calendars or estimates. Check each provider. |
| Nasdaq IPO calendar, EDGAR and IPOScoop | Apply EDGAR guidance to public filings. Nasdaq and IPOScoop calendar rights remain unverified. |
| ARK | Archive permitted disclosures privately where authorized. Email and CSV redistribution unverified. |
| Quiver | Check the account tier and derivative-data rights. Keep outputs private pending verification. |
| Unusual Whales | Paid output and redistribution terms unverified. Keep private. |
| FRED and Cboe VIX | FRED rights depend on the original series source. Cboe redistribution unverified. [FRED terms](https://fred.stlouisfed.org/legal/) |
| Alpaca Paper | Keep account and per-order records private. Verify separately before sharing any market-data extracts. |
| fja05680/sp500 | Verify repository and upstream constituent source rights before distributing a derived history. |

**Recommendation.** Approve the public allowlist and require a file-policy check
before capture workflows are introduced.

**Decision needed from Sunny.** Approve the public-repo rules, yes or no.

## 8. Rate limits and etiquette

| Source | Published limit or proposed policy |
| --- | --- |
| SEC EDGAR | 10 requests/sec total across machines, identifying User-Agent required. Start at 2/sec aggregate and prefer incremental requests or bulk archives. [SEC fair access](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) |
| ClinicalTrials.gov | Numerical ceiling unverified. Start at 1/sec, one worker, and use documented pagination and incremental queries where possible. [API docs](https://clinicaltrials.gov/data-api/about-api) |
| openFDA | 240/min, 1,000/day per IP without key. 240/min and 120,000/day per key with key. Start at 1/sec and cap anonymous requests below the daily limit. [openFDA authentication](https://open.fda.gov/apis/authentication/) |
| FRED | API key required. Up to 120/min before HTTP 429. Start at 1/sec and cache vintages. [FRED API errors](https://fred.stlouisfed.org/docs/api/fred/errors.html) · [Keys](https://fred.stlouisfed.org/docs/api/api_key.html) |
| yfinance and Stooq | yfinance is an unofficial cross-check. Stable quotas unverified. Batch limited samples, cache results and stop when throttled. [yfinance project](https://github.com/ranaroussi/yfinance) |
| Other free sources | FINRA, FDA calendars, ARK, conference and IPO/earnings calendars use their published cadence and terms. Crypto exchanges and free vendor tiers use endpoint-specific quotas. Exact limits remain unverified and must be checked before enabling each feed. |

Default to one worker per host, caching and conditional requests where supported.
Honor `Retry-After`, back off exponentially with jitter on 429 or transient
5xx, cap retries and defer remaining work after repeated failures. Do not retry
authorization errors blindly. Report incomplete captures and retain first
observation timestamps. Never rotate identities to evade a limit.

**Recommendation.** Use conservative defaults and document each adapter's
verified quota before enabling it.

**Decision needed from Sunny.** Approve these starting limits, yes or no.

## 9. Cost summary

| Recommended setup, USD/month | Month 1 at ≤10 GB | At 100 GB | At 500 GB |
| --- | ---: | ---: | ---: |
| Public Actions standard Linux runs | $0 | $0 | $0 |
| Private R2 Standard | $0 | $1.35 | $7.35 |
| GitHub email alert | $0 incremental | $0 incremental | $0 incremental |
| **Estimated service subtotal** | **$0** | **$1.35** | **$7.35** |

Assumes existing laptop and external disk, no paid feeds or push service, and
R2 requests within the free tier. Retained volume includes versions. For context,
100,000 monthly Class A requests and 1M Class B requests would remain within
R2 free operation allowances. Storage costs above are calculated as
`max(0, retained GB-month − 10) × $0.015`. Backup media, electricity, taxes,
other account usage and optional paid data are outside the subtotal.
[Fully itemized R2 pricing](https://developers.cloudflare.com/r2/pricing/) ·
[GitHub billing](https://docs.github.com/en/actions/concepts/billing-and-usage)

**Recommendation.** Budget $0 in service charges at ≤10 GB and reassess when
retained data approaches the free allowance.

**Decision needed from Sunny.** Approve the proposed cost assumptions, yes or no.
