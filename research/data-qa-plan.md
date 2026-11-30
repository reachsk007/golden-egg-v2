# Data QA plan

P1 review requires a reproducible coverage report for each feed, a verified
delisted universe and evidence that publication timestamps control visibility.
Run checks against fixtures and the proposed immutable data release. Record
commands, checksums and failing row examples with the report.

## Capture and timestamp contract

- Retain original payloads and a manifest with source, partition, capture UTC,
  request parameters excluding secrets, pagination, row counts and checksums.
  Preserve revisions and make retries idempotent. Publish completed partitions
  atomically and quarantine incomplete captures.
- Keep event time, source publication time and first observed time distinct.
  Normalize instants to UTC and preserve source precision and timezone. Allow
  historical availability before capture only when independently documented by
  the source. For snapshot-only fields use first observation, or quarantine a
  record whose availability cannot be bounded. Represent date-only timestamps
  using the end of the documented source-local date as a conservative bound.
- Join features by demonstrated availability at the signal cutoff. Archive
  trials, FDA calendar, ARK and news snapshots starting on the first operational
  capture day. Treat earlier snapshot coverage as unknown unless independently
  reconstructed and verified. Amendments add vintages.
- Write job heartbeats keyed by job, expected run and attempt. Calculate expected
  runs independently of heartbeat history, check for stale, missing and failed
  runs daily and test delivery of the alert. Retry without replacing earlier
  captures or heartbeats. Pin scheduled GitHub jobs to release tags.

## Review checks

| Check | Evidence required |
|---|---|
| Completeness | Expected schedule per feed and exchange session including holidays, early closes, listing windows, halts and known no-trade cases. Reconcile pages and counts. Report missing partitions and rows by source and session. Clear every unexplained gap before approval. |
| Survivorship | Verify sampled active and delisted issues, ticker reuse, IPO starts, membership entry/exit, last tradable sessions and delisting outcomes against dated records. Use stable security IDs. Report active versus delisted coverage by year. |
| Bars and corporate actions | Enforce OHLC consistency, nonnegative volume and key uniqueness. Audit raw and adjusted prices across splits and dividends. Preserve raw opens and stops. Compare an overlap sample against yfinance as a cross-check. |
| Filings and disclosures | Spot-check accession, acceptance and amendment timestamps against EDGAR. A fixture with an after-close filing and a delayed 13F must fail any join based on quarter end or earlier availability. Compare FINRA settlement and publication dates. |
| Event calendars | Sample date additions, reschedules and cancellations across successive trial, FDA, earnings and IPO snapshots. Verify ARK receipt timestamps and preserve prior observations. |
| Recovery | Simulate an interrupted page, duplicate retry and missed run. Verify quarantine, idempotence and alert delivery. Restore a sampled backup and compare checksums and DuckDB query results. |

The QA report will list source versions and entitlements, date ranges, expected
and observed counts, exceptions with reasons, missing coverage, timestamp
verification samples, delisted coverage, and a gate verdict. Validate next-open
and gap-through-stop behavior in P2. Handle overlapping samples, multiple
variants, small event samples and benchmark comparisons when strategies enter
P3.
