# Data-source accounts and costs

Budget estimates come from [PLAN.md](../PLAN.md) and are pending checkout
verification. Each row is pending access verification on Sunny's accounts.

| Need | Source and access | Budget from plan | Access check |
|---|---|---:|---|
| Survivorship-free daily US equities | [Norgate](https://norgatedata.com/) or [Sharadar](https://data.nasdaq.com/) | ~$300–650/year | Confirm delisted securities, historical membership, raw OHLC, corporate actions, and licensed storage. Verify Windows-to-WSL export for Norgate or API dataset entitlements for Sharadar. |
| Minute bars and optional options | [Massive](https://massive.com/) Stocks Starter/Developer | ~$30–200/month | Verify history depth, symbol coverage, rate limits, and options entitlement separately. |
| Daily price cross-check | [yfinance](https://github.com/ranaroussi/yfinance) | Free | Compare sample bars only. |
| Crypto daily/minute | [Binance](https://developers.binance.com/), [Coinbase](https://docs.cdp.coinbase.com/), [CryptoCompare](https://min-api.cryptocompare.com/) | Free | Verify regional availability and historical access. |
| SEC Form 4, 13F, 13D/G, 8-K, S-1/424B, 10-Q | [EDGAR](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) and full-text search | Free | Confirm identifying User-Agent and archive filing acceptance times and accession IDs. |
| Clinical trial registry | [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/about-api) | Free | Verify pagination and daily snapshots of public records. |
| PDUFA, AdCom, approvals, CRLs | [FDA](https://www.fda.gov/), [openFDA](https://open.fda.gov/), [BiopharmCatalyst](https://www.biopharmcatalyst.com/) or [RTTNews](https://www.rttnews.com/) | Free–$30/month | Verify calendar archive rights and distinguish public release times from event dates. |
| Conference abstracts | ASCO, ASH, ESMO, AACR conference sites | Free | Record embargo lift and publication time where available. |
| Short interest | [FINRA](https://www.finra.org/finra-data/browse-catalog/equity-short-interest) | Free | Verify twice-monthly publication dates and revisions. |
| Earnings dates and estimates | [Finnhub](https://finnhub.io/), [FMP](https://site.financialmodelingprep.com/), [Nasdaq](https://www.nasdaq.com/market-activity/earnings) | Free–$20/month | Confirm historical as-of coverage and archival terms. |
| IPOs, pricing and lockups | [Nasdaq](https://www.nasdaq.com/market-activity/ipos), EDGAR S-1/424B, [IPOScoop](https://www.iposcoop.com/) | Free | Verify lockup terms and early releases in filings. |
| ARK daily trades | [ARK](https://www.ark-funds.com/) daily trade emails/CSV | Free | Confirm access to disclosures and archive receipt time. |
| Congressional disclosures | [Quiver](https://www.quiverquant.com/) | Paid, tier pending | Plan notes an existing key. Confirm API access and disclosure timestamps. |
| Optional options flow | [Unusual Whales](https://unusualwhales.com/) or Massive options | $50+/month | Defer until reviewed. |
| Macro and regime | [FRED](https://fred.stlouisfed.org/docs/api/fred/) and [Cboe VIX](https://www.cboe.com/tradable_products/vix/vix_historical_data/) | Free | Confirm FRED key, revision vintages, and index data terms. |
| Paper broker | [Alpaca Paper](https://docs.alpaca.markets/docs/paper-trading) | Confirm account terms | Verify paper-only credentials and endpoint during the paper phase. |

Confirm TradingView MCP access for visual checks, GitHub Actions access for
capture, and an external drive or bucket for nightly backups. Keep vendor
data out of Git and verify licensing before copying any feed to a remote runner.

## Free-data-first

Start with the free feeds listed in [PLAN.md §3a](../PLAN.md#3a-free-data-first-decision-2026-11-30).
Reserve paid equities datasets until the first pre-registered spec establishes
the required coverage. Free prices may support QA and idea screening. Results
tagged `FREE_SURVIVOR_BIASED` are ineligible for strategy acceptance and paper
trading.
