# Security master

P0 Step 3 defines the security identity and evidence needed for the free-tier
universe in [PLAN.md §3a](../PLAN.md#3a-free-data-first-decision-2026-11-30).
The schemas are in [data/schemas.py](../data/schemas.py). Dates, values and
records in the worked examples are illustrative unless explicitly cited.

## 1. Identity and assignment

Allocate an opaque UUIDv4 once when evidence establishes a distinct tradable
US equity listing. Store the canonical UUID string as `security_id`. Check
uniqueness at allocation and retain retired IDs permanently. Record the
issuer's SEC CIK as a zero-padded string. Resolve existing listing evidence
before allocating, so an import replay or an issuer name change cannot create
a second ID. Unresolved identity evidence stays pending.

One ID represents one tradable listing of a share class. A documented
continuous listing transferred to another exchange keeps its ID. A distinct
share class or a new listing after a termination receives a new ID.

**Example.** Alphabet's GOOG and GOOGL represent different share classes.
They receive IDs A and B and share issuer CIK `0001652044`. A and B are
abbreviations for opaque IDs in these examples.

## 2. Ticker and exchange history

A ticker row records `security_id, ticker, exchange, valid_from, valid_to`.
Effective dates are exchange-local calendar dates. All intervals include
`valid_from` and exclude `valid_to`. A null end means the interval is open
in that evidence version. Canonicalize ticker spelling and venue aliases
before comparing source records. This initial master covers the canonical
US symbol namespace. Within a resolved snapshot, overlapping intervals for
one ticker are invalid even across exchanges. Adjacent intervals are valid.
Same-listing aliases require evidence and are kept outside the primary ticker
history.

**Examples.** A rename modeled on FB → META closes FB on June 9 and opens
META on June 9 for the same ID. If another issuer receives FB after it was
released, the new interval points to a new ID. If META subsequently transfers
from Nasdaq to NYSE as a continuous listing, the Nasdaq interval ends when
the NYSE interval begins. The transfer preserves the ID.

## 3. Listing lifecycle

Track listing starts as IPO, spin-off, direct listing or other evidenced
starts. Track delisting by its effective date (the first date the listing is no longer active), cause, last tradable session
and successor when applicable. Causes include merger, cash acquisition, stock
acquisition, bankruptcy, exchange-initiated removal and voluntary withdrawal.
Record trading suspension separately in evidence when it precedes formal
delisting. A spin-off gets a new ID with a relationship to the parent.
A merger's terminated listing can reference the surviving listing. Multiple
successors use distinct relationship event rows. Cash-only deals generally
have no tradable successor.

**Example.** A stock acquisition closes listing A on July 1. June 27 is its
last evidenced trade session and B is the surviving listing. Trading may have
halted before July 1. Keep both dates. A spin-off later creates listing C and
links it to parent B while B stays active.

## 4. Free evidence and unknown history

| Source | Can support | Limits and worked example |
| --- | --- | --- |
| [SEC company tickers](https://www.sec.gov/files/company_tickers.json) | Ticker-to-CIK association in the captured snapshot | A current symbol for A does not establish its historical start. |
| [EDGAR submissions](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) | Former issuer names, reported current tickers and exchanges, filing history and acceptance times | A former issuer name is not ticker history. Use the accession to retrieve the underlying filing for the change. |
| [Form 25 / 25-NSE](https://www.sec.gov/files/form25.pdf) | Exchange removal and registration evidence, with effective dates when supported | A July 1 removal date does not prove the previous session was traded. |
| [Form 8-K items 2.01 and 3.01](https://www.sec.gov/files/form8-k.pdf) | Completed acquisition terms and delisting or listing-compliance notices | An item 3.01 notice can precede removal. A notice alone cannot close the listing interval. |
| [S-1](https://www.sec.gov/files/forms-1.pdf) and [424B filings](https://www.sec.gov/edgar/search/) | Class, intended venue, proposed listing and final offering details when stated | A prospectus dated Monday does not prove trading started Monday. Require independent evidence of first trade. |
| [fja05680/sp500](https://github.com/fja05680/sp500) | Third-party historical constituent snapshots and inferred membership intervals where snapshot coverage supports them | A symbol first seen in a snapshot establishes membership on the snapshot date. Preserve gaps and distinguish an evidenced effective change from a first-seen bound. Verify identity through the dated ticker history. |

Free evidence will leave holes in exact start and end dates, discontinued
symbols and venues, historical sessions, delisting returns and corporate-action
proceeds. Paid data may fill gaps after reconciliation. Mark unsupported
fields `UNKNOWN` in reports and unresolved evidence. In schemas, nullable
event fields represent unavailable details unless evidence explicitly
establishes a field is inapplicable. Keep that distinction in the evidence.
Never use an open interval to assert a known historical row with an unknown
start. Hold such evidence out of resolved intervals until the evidenced date
or a usable bound is available.

## 5. Point-in-time visibility

Keep effective dates separately from when the assertion became knowable.
Use `published_utc` for documented public availability, including EDGAR
acceptance for filing-derived assertions. Otherwise use
`first_observed_utc`. Retain the evidence source and capture ID.
`event_time_utc` records the source event time or snapshot capture time
when the assertion comes from observation. It does not substitute for
effective dates or cutoff eligibility.

Archive revisions instead of replacing earlier evidence. For cutoff T,
resolve only versions available by T, using the last evidenced version
of each assertion and quarantining unresolved conflicts. Apply the
effective-date lookup and validate overlaps on that resolved snapshot.
An interval end learned later cannot close the earlier snapshot's open row.

**Example.** An 8-K documenting a rename effective June 9 is accepted June 7
at 21:05 UTC. At 21:00 UTC the new mapping is unavailable. At 21:05 UTC
the mapping is known and applies to effective dates from June 9. For the
same change learned solely from a June 10 capture, June 10 is the earliest
usable evidence.

## 6. Index membership

Store `security_id, index, valid_from, valid_to, source` using the same
half-open and point-in-time rules. Use canonical key `SP500` now and reserve
`SP400` and `SP600` for later evidence. Resolve joins to the specific share
class using dated ticker evidence.

**Example.** If A joins the S&P 500 on March 3 and exits July 1, store
`A, SP500, [March 3, July 1), source`. A is present on June 30 and absent
on July 1 for a cutoff that knows both changes.

## 7. Paid identifiers

Use `security_id, id_type, external_id, valid_from, valid_to`. Use
`SHARADAR_PERMATICKER` and `NORGATE_ASSET_ID` as separate identifier
namespaces. Match on dated listing and share-class evidence. A source ID
may map to only one internal ID at a time within its namespace. Keep
vendor disagreements as provenance-bearing conflicts for review. Do not
overwrite an established mapping or create an automatic alias. Resolve via
evidence and a new dated revision, retaining the original internal ID.

**Example.** Sharadar ID `12345` and Norgate ID `56789` can each attach to
A. If a later vendor row associates `12345` with B while A's assertion
still applies, quarantine that mapping until reconciled.

## 8. Survivorship accounting

For decision date D and decision cutoff T, resolve index intervals and
listing evidence visible by T. Select members with intervals containing D.
Keep subsequently delisted listings in their historical universe. Flag
unresolved membership and listing evidence separately. Join the expected
set to available prices by internal ID, using the required session and data
tier. Report expected members, priced members, missing prices by reason,
and unresolved identities. A missing price neither removes the name from
the denominator nor creates a tradable bar. Free prices retain the
`FREE_SURVIVOR_BIASED` label and are ineligible for acceptance or paper trading.

**Example.** A June 30 universe contains A, B and C. A delists on July 1 and
the free feed has no June 30 bar for A. The report shows 3 expected members,
2 priced and 1 missing, with A still in the denominator.
