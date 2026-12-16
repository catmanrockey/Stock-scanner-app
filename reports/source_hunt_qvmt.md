# Source hunt: free inputs for a current-day QVMT screen

Date: 2026-12-15. Research only. This does not change any score, rank, buy zone or the frozen 2010-2025 panel.

Goal: find free or very low-cost inputs for the 6,537-name whole-market scan:
market cap, enterprise value, EBIT, FCF, total debt, cash, shares, P/E, dividend yield,
5-year expected EPS growth, and average daily dollar volume.

## Short answer

A current-day QVMT screen is possible with free sources, but **not as one clean bulk download**.
The best path combines the saved whole-market scan, the free Quotelinks SEC API, and FMP's
5-year analyst estimates. Each source has a limit:

- **Saved scan:** gives price, shares, P/E, dividend yield, EV/EBIT, FCF/EV, net cash per share and debt/equity for many names.
- **Quotelinks:** gives standardized TTM EBIT, FCF, cash, debt, ROIC, EBITDA, net debt/EBITDA and cash conversion, no key, but **personal non-commercial use only** and about 45 minutes for 5,438 names at 2 calls a second.
- **FMP free:** gives 5 annual analyst-estimate rows for EPS, EBIT, EBITDA and revenue, but only **single-symbol calls** on the free key, 250 calls a day. That is about 22 days for 5,438 names.
- **Forward growth is the hard field.** Yahoo's long-term growth estimate (`LTG`) fell back to the market index value (12.20%) for AAPL, KO and XOM, not company-specific growth.
- **Nasdaq's public JSON endpoint works but is not usable.** Nasdaq's legal terms prohibit automated extraction or data mining without written permission.
- **SequelSEC** has a CC BY 4.0 bulk file with 5,060 companies and normalized SEC facts, but its static download returned HTTP 502 today.
- **AIDb** claims a free bulk CSV, but the CSV returned HTTP 402 payment required.
- **Alpha Vantage, Zacks/Nasdaq Data Link and getmarkethistory** did not offer free whole-universe access. XOOMAR is free but covers about 2,000 companies and lacks EBIT.

## 1. What the saved scan already has

Source: `data/whole_market_scan.csv.gz`, 6,537 rows, 5,438 corporations.
Counts below are for those 5,438 corporations.

| Input | Saved column | Non-null rows | Notes |
|---|---|---:|---|
| Price | `Price` | 5,438 | All corporations |
| Shares | `Shares Out` | 5,438 | All corporations |
| Market cap | `Price * Shares Out` | 5,438 (5,241 positive) | No new source needed |
| Net cash | `Net Cash / Sh ($) * Shares Out` | 5,211 | Blank for some foreign/currency-blocked names |
| Enterprise value | Market cap minus net cash | 5,211 (4,831 positive) | Must check currency and financials |
| EV / EBIT | `EV / EBIT` | 2,102 (2,075 positive) | Only saved when EBIT > 0 |
| FCF / EV % | `FCF/EV %` | 5,290 | **For financials this column is 1/P/E, not FCF/EV** |
| Implied EBIT | EV / (`EV / EBIT`) | 2,023 | Only positive EBIT names |
| Implied FCF | (`FCF/EV %` / 100) * EV | 5,200 | Not valid for financials; check formula |
| Implied FCF yield | FCF / market cap | 5,200 | Derived, not a saved field |
| P/E | `P/E` | 3,359 | Positive 3,294 |
| Dividend yield | `Div Yield %` | 1,695 | Positive 1,668 |
| EY + FCFY + P/E + dividend yield all present | Derived | 1,011 | Only 18.6% of corporations |
| 5-year EPS growth | `5Y EPS Growth Est %` | 0 in this saved scan | Audit code has it, but the saved part files do not |
| 20-day average dollar volume | `Avg $ Vol 20D` | 0 in this saved scan | Audit code computes it, but saved parts do not |

The saved part files hold 104 columns. The scan was built before the audit's
`Avg $ Vol 20D` and `5Y EPS Growth Est %` fields were added, or those fields were not carried into the parts.
A full audit rerun would carry them.

The app's audit already computes the core fields inside `_fundamentals`:
market cap, EV inputs (`total_debt`, `total_cash`), EBIT, FCF, EBITDA, net debt/EBITDA,
ROIC, P/E, dividend yield and EPS growth. `tools/whole_market.py` drops `_fundamentals` as
non-scalar, so they never reach the CSV.

### Two important traps in the saved scan

1. **Financials:** line 2604 of `android_scanner_app.py` sets `FCF/EV %` to
   `(1/P/E) * 100` for financial companies. That is earnings yield, not FCF/EV.
   Do not use that column to build FCF yield for banks, insurers or brokers.
2. **Yahoo long-term growth:** `tools/ohlcv.py` uses `growth_estimates` `LTG`.
   Live check on 2026-12-15:

   | Ticker | `LTG stockTrend` | `LTG indexTrend` | `+1y stockTrend` |
   |---|---|---:|---:|
   | AAPL | NaN | 12.20% | 12.31% |
   | KO | NaN | 12.20% | 5.47% |
   | XOM | NaN | 12.20% | -9.62% |

   The fallback uses `indexTrend`, so those three get the market growth rate, not their own.
   This is not a valid 5-year company growth input for PEGY.

## 2. Live source tests

### 2.1 Quotelinks SEC Fundamentals API — best private-research source

- URL: <https://www.quotelinks.com/api/sec-fundamentals>
- Live tests on 2026-12-15:
  - `GET https://api.quotelinks.com/v1/financials/AAPL?period=ttm` returned HTTP 200, 195,072 bytes, 71 TTM periods.
  - Latest row: period end `2026-09-26`, revenue 478.834B, operating income 158.063B, FCF 136.056B, cash 36.305B, long-term debt 68.208B, shares 14.532B, net income 132.175B, diluted EPS 8.97.
  - `GET /v1/ratios/AAPL?period=ttm` returned HTTP 200: ROIC 1.008758, net debt 11.486B, EBITDA 171.486B, net debt/EBITDA 0.0670, cash conversion 1.0978, FCF margin 0.2841.
- Coverage: 21,000+ companies; about 17,000 have standardized financials; annual, quarterly and TTM, from 2009 onward; also `basis=original` as first reported with filing dates. This can help PIT research too, but that is outside this QVMT assignment.
- Fields: 39 financial fields including operating income, FCF, cash, long-term debt, shares, net income, EPS, dividends per share; about 60 ratios including ROIC, EBITDA, net debt, net debt/EBITDA, cash conversion.
- Limits: one ticker per call; about 2 requests/second per IP (10/second with a free key); ~45 minutes at 2/s for 5,438 names. No price, market cap or forward estimates.
- License: **personal, non-commercial only; redistribution not allowed** (Terms of Service, updated 2026-12-04). It can be used for the owner's private research, but not to publish a public screen.
- Can build current-day QVMT: **yes for financial inputs, if combined with a growth source and price/shares**. Does not touch the frozen panel.

### 2.2 FMP free key — best forward-growth trial, but slow coverage

- Base: `https://financialmodelingprep.com/stable/`
- Live tests on 2026-12-15, key from `FMP_API_KEY` only, never printed:
  - `/quote?symbol=AAPL` -> HTTP 200; market cap 4.800T, price 330.35, volume 19.77M.
  - `/analyst-estimates?symbol=AAPL&period=annual&limit=5` -> HTTP 200; 5 annual rows, dates 2027-09-26 to 2031-09-26; fields include `epsAvg`, `epsHigh`, `epsLow`, `revenueAvg`, `ebitAvg`, `ebitdaAvg`, `netIncomeAvg`, `numAnalystsEps`, `numAnalystsRevenue`.
  - `/analyst-estimates?symbol=KO&period=annual&limit=5` -> HTTP 200; dates 2026-12-31 to 2030-12-31.
  - `/key-metrics-ttm?symbol=AAPL` -> HTTP 200; `enterpriseValueTTM`, `netDebtToEBITDATTM`, `roicTTM` and other TTM metrics.
  - Comma batch calls (`quote?symbol=AAPL,MSFT,KO`, `analyst-estimates?symbol=AAPL,MSFT`) -> **HTTP 402** premium response. Free key is single-symbol only.
- Coverage and quota: 250 calls a day. One call per company means 22 days for 5,438 corporations, or about 2 days for the S&P 500.
- License: FMP plan terms; check public display and redistribution rights before publishing. Free tier is testing/personal.
- Can build current-day QVMT: **yes for 5-year forward EPS growth and TTM metrics on a shortlist, or over 22 days for all names**. The 5 forecast rows let us compute a 4-year CAGR from FY1 to FY5, or growth from trailing EPS to FY5; label the formula clearly. Do not present it as a consensus long-term growth rate without that definition.

### 2.3 Yahoo via yfinance (no key)

- Live tests on AAPL, KO, XOM on 2026-12-15:
  - `Ticker.info` gives market cap, enterprise value, total debt, total cash, EBITDA, trailing P/E, forward P/E, dividend yield, EPS forward, EPS current year, shares outstanding, average volume, 10-day average volume.
  - `Ticker.growth_estimates` gives 0q, +1q, 0y, +1y and LTG rows. `stockTrend` is filled for +1y (AAPL 12.31%, KO 5.47%, XOM -9.62%) but missing for LTG; `indexTrend` is 12.20% for all three.
- Limits: no batch information endpoint through yfinance; one ticker at a time for `.info` and `.growth_estimates`; heavy for 5,438 names. Terms are Yahoo's, and yfinance is an unofficial client.
- Use: shortlist only, or as a cross-check. `+1y` EPS growth can be shown as a clearly labelled 1-year proxy, not as the 5-year PEGY input. Do not use the current LTG fallback as company growth.

### 2.4 Nasdaq public JSON endpoints — works, but not allowed for automation

- Live tests on 2026-12-15:
  - `https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=5&offset=0&download=true` -> HTTP 200, 7,322 rows, 2.3MB. Fields: `symbol`, `name`, `lastsale`, `netchange`, `pctchange`, `volume`, `marketCap`, `country`, `ipoyear`, `industry`, `sector`, `url`. Overlap with 5,438 scanned corporations: 4,562; 876 missing (mostly OTC or non-listed names). Volume is one day, not 20-day average.
  - `https://api.nasdaq.com/api/quote/AAPL/summary?assetclass=stocks` -> HTTP 200; market cap, annualized dividend, yield, volume, target, 52-week range. No EBIT, FCF, debt, cash or growth.
  - `https://api.nasdaq.com/api/analyst/AAPL/earnings-forecast` -> HTTP 200; 4 annual consensus EPS rows (FY2027-FY2030) plus quarterly rows; fields include consensus, high, low, number of estimates, revisions up/down. No 5-year row.
- Terms: Nasdaq Legal says no use, copy, extraction, scraping, data mining, or automated/manual capture for AI, machine learning or data analysis software without Nasdaq's express written permission.
- Verdict: **gray source; not used**. It works technically, but it fails the license check. Do not build the app on it.

### 2.5 SequelSEC bulk fundamentals — best license-clean bulk, currently down

- URL: <https://sequelsec.com/datasets> and <https://sequelsec.com/static/datasets/us-public-company-fundamentals.csv.gz>
- Docs: snapshot 2026-09-18; 5,060 companies; 3,346,388 rows; 35.5MB gzip; columns `cik`, `ticker`, `metric`, `fiscal_year`, `fiscal_period` (Q1-Q4, FY, TTM), `start_date`, `end_date`, `value`, `unit`, `quality`, `formula`.
- Metrics include `operating_income` (EBIT), `fcf` (derived OCF minus capex), `cash`, `long_term_debt`, `net_income`, `diluted_shares`, `diluted_eps`, `revenue`, `ocf`, `capex`, `ebitda`? (docs list `depreciation_amortization`, `operating_income`, `fcf`; no separate `ebitda` metric in the dictionary, but can compute operating income + D&A).
- Coverage begins around 2013; not 2010. Snapshot is 3 months old as of 2026-12-15.
- License: **CC BY 4.0**, commercial use and redistribution allowed with attribution to SequelSEC; underlying SEC filings are public domain.
- Live test: static `.csv.gz` URL returned **HTTP 502 Bad Gateway** twice. It did not download. Live site says rebuilt daily. Need retry later or use the site/API if a working endpoint is found.
- Can build current-day QVMT: **yes for financial inputs if the file downloads**; no price, market cap, P/E, yield or forward growth; combine with saved scan and FMP for growth.

### 2.6 AIDb — claimed free, but API returned HTTP 402

- Pages: <https://aidb.si/d/us-company-financials-2025> and <https://aidb.si/d/us-public-companies>
- Page says public domain, bulk CSV free and unmetered, query API free up to 500 requests/day.
  - Annual 2025: 5,747 rows; fields include revenue, net income, operating income, diluted EPS, shares, total assets, cash, long-term debt; no capex/FCF.
  - Latest annual: 7,988 rows; includes operating income, EPS, assets, liabilities, equity, cash; no long-term debt or FCF.
- Live tests of `https://aidb.si/d/us-public-companies.csv` and `.../us-company-financials-2025.csv` returned **HTTP 402 payment_required** ("AIDb is a paid database").
- Verdict: **not usable free**. Do not rely on the page claim without a subscription.

### 2.7 Alpha Vantage, Zacks/Nasdaq Data Link, getmarkethistory, XOOMAR

| Source | Live test / terms | Verdict |
|---|---|---|
| Alpha Vantage (existing key) | `OVERVIEW` returned premium-endpoint message. `EARNINGS_ESTIMATES` returned free rate-limit/premium message (25 requests/day). | Not viable for 5,438 names; no bulk. |
| Zacks / Nasdaq Data Link ZEE, ZEEH, ZEE LTG | Premium datasets. ZEE has 5,000+ US/Canada estimates; LTG covers about 2,000 companies; history back to 1979. No free bulk. | Paid; out of scope now. |
| getmarkethistory.com | Live request returned HTTP 402 payment required; Bearer key needed. Docs claim 20,629 companies, PIT `as_of`, history from 2009. | Paid; not free. |
| XOOMAR financials API | Live `AAPL` request returned HTTP 200 without a key. Covers about 2,000 US companies, updated weekly; 10 requests/minute per IP (30 with free key). Fields: quarterly/annual revenue, net income, EPS, operating cash flow, capex, buybacks, dividends, latest cash/debt/equity/assets/shares. No operating income/EBIT. | Free backup only; coverage and fields too thin for the 5,438-name QVMT screen. |
| Hugging Face `chuyin0321/earnings-estimate-stocks` | 2023 snapshot; current/next quarter/year EPS estimates only; no 5-year growth. | Stale; not used. |

## 3. Official SEC route (free, public domain, no license problem)

SEC EDGAR has the raw inputs and is the safest long-term source:

- **Companyfacts API:** one call per CIK, all XBRL facts with `filed` and accession dates. Repo already has 1,802 cached files. Fetching the rest at SEC's 10 requests/second cap is about 9 minutes of request time for 5,438 names, plus parsing.
- **Bulk companyfacts.zip:** nightly ZIP of all company facts; no key. Large, but one download.
- **Financial Statement Data Sets:** quarterly ZIPs from 2009 to 2026 (latest 2026 Q3 is about 62MB); public domain; `sub.txt` + `num.txt` give standardized numeric filings for all filers.
- **XBRL frames API:** one tag across all companies for a period; good for whole-universe snapshots.
- Suggested tag mapping:
  - EBIT: `OperatingIncomeLoss` (fallback: `IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest` plus interest, not exact).
  - FCF: `NetCashProvidedByUsedInOperatingActivities` minus capex tags such as `PaymentsToAcquirePropertyPlantAndEquipment`, `PaymentsToAcquireProductiveAssets`, `CapitalExpenditures` variants.
  - Total debt: `LongTermDebt`, `LongTermDebtNoncurrent`, `LongTermDebtCurrent`, `ShortTermBorrowings`, finance lease and commercial paper tags; tag sets vary by company.
  - Cash: `CashAndCashEquivalentsAtCarryingValue`, `CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents`, short-term investments if matching the QVMT definition.
  - Shares: `dei:EntityCommonStockSharesOutstanding` (cover page) or `CommonStockSharesOutstanding`.
  - EBITDA: operating income plus `DepreciationDepletionAndAmortization` (or the cash-flow D&A tags).
  - ROIC: NOPAT / (total debt + equity - cash), using `OperatingIncomeLoss` and effective tax rate.
- Limits: tag mapping and TTM calculation need care; some companies use custom tags; foreign filers may use IFRS. This is code work, not a missing vendor.
- The app audit already reads SEC companyfacts for each name. It computes most of these fields; saving them as scalar columns is the fastest way to expose them.

## 4. Can a current-day QVMT Top-20% list be built without touching the frozen panel?

Yes, in principle. The frozen panel is 2010-2025. A **current-day snapshot** uses today's price, shares and latest TTM filings, and can be labelled "current data; not backtested; no point-in-time history". It must not change the frozen 16-test score, ranks, buckets or buy zones, and the owner should approve showing a new QVMT rank.

Two practical paths:

### Path A — private research, fastest, license-limited
1. Use the saved scan for price, shares, P/E, dividend yield and market cap (`Price * Shares Out`).
2. Fetch Quotelinks TTM financials and ratios for 5,438 names at about 2 requests/second (~45 minutes; cache replies). Take `operating_income` (EBIT), `fcf`, `long_term_debt`, `cash`, `net_debt`, `ebitda`, `net_debt_to_ebitda`, `roic`, `cash_conversion`.
3. Fetch FMP `analyst-estimates` single-symbol for the shortlist first (250/day), or over 22 days for all names. Compute 5-year expected EPS growth from the 5 annual `epsAvg` rows. Use this only as a labelled formula.
4. Fetch 20-day average dollar volume from the audit's live Yahoo history on the next whole-market run (or batch Yahoo daily bars); saved scan currently lacks it.
5. For ranking, keep missing values missing. Do not fill PEGY or EY from a proxy without a clear label.

### Path B — license-clean for the public repo/app
1. Add scalar QVMT columns to the whole-market scan from the app audit or a dedicated SEC pipeline: `Market Cap`, `EBIT`, `FCF`, `Total Debt`, `Total Cash`, `EBITDA`, `Net Debt / EBITDA`, `ROIC %`, `Avg $ Vol 20D`, `5Y EPS Growth Est %`.
2. Use SEC public data for financials, not Quotelinks (redistribution ban) or Nasdaq (automated extraction ban).
3. For 5-year forward growth, use FMP only if its plan allows the intended public display and quota (250/day is slow), or pay a low-cost plan, or leave PEGY blank and do not claim a complete Top-20% list. The one missing **free, bulk, license-clean, current** forward-growth feed remains the main blocker.
4. Retry SequelSEC CC BY 4.0 bulk file; if it recovers, use it for normalized SEC fundamentals with attribution.

## 5. Field-by-field coverage and next steps

| QVMT input | Free source that works today | Coverage / limit | Best next step |
|---|---|---|---|
| Market cap | Saved scan: `Price * Shares Out` | 5,438 of 5,438 (5,241 positive) | Use directly; no new source |
| Enterprise value | Saved scan net cash, or Quotelinks/FMP/SEC | 5,211 via scan; Quotelinks one call/name | Use scan where complete; fill Quotelinks/SEC |
| EBIT | Quotelinks `operating_income`; FMP `ebitAvg`/TTM; SEC `OperatingIncomeLoss`; saved scan `EV/EBIT` only for positive EBIT | Quotelinks ~17k companies; SEC all; scan 2,023 | Quotelinks for private screen; SEC for public pipeline |
| FCF | Quotelinks `fcf`; SEC OCF minus capex; saved `FCF/EV %` only non-financials | Quotelinks ~17k; SEC all; scan 5,200 but financial trap | Do not use `FCF/EV %` for financials |
| Total debt | Quotelinks `long_term_debt`; SEC debt tags; scan only `Debt / Equity` and net cash | Quotelinks one call/name; missing short-term debt in notes | Add debt/cash columns to audit export |
| Cash | Quotelinks `cash`; SEC cash tags; scan net cash only | Quotelinks one call/name | Use Quotelinks/SEC |
| Shares | Saved scan `Shares Out`; Quotelinks; SEC | 5,438 of 5,438 in scan | Use scan; cross-check with SEC |
| P/E | Saved scan `P/E`; Quotelinks EPS / price; FMP quote? | 3,359 of 5,438 in scan | Use scan; fill with price / TTM EPS |
| Dividend yield | Saved scan `Div Yield %`; Quotelinks DPS / price | 1,695 of 5,438 in scan | Use scan; fill with DPS / price |
| 5-year expected EPS growth | FMP `analyst-estimates` 5 annual `epsAvg` rows | Single symbol only, 250/day, 22 days for all; formula is 4-year CAGR or FY5 vs trailing | Start caching 250/day, or shortlist; do not use Yahoo LTG index fallback |
| Average daily dollar volume | App audit `Avg $ Vol 20D`; next whole-market scan; batch Yahoo daily bars | 0 in saved scan; audit computes live for each name | Save column on next scan; or batch download 20 days |

## 6. Best three leads

1. **Quotelinks SEC Fundamentals API** — no key, HTTP 200 live, TTM values for EBIT, FCF, debt, cash, ROIC, EBITDA, net debt/EBITDA and cash conversion. Personal non-commercial only; one call per ticker; about 45 minutes for 5,438 names at 2/s. Best immediate source for a private current-day screen. Also has `basis=original` and filing dates, so it may help the separate point-in-time research.
2. **FMP free `analyst-estimates`** — live HTTP 200 on single symbols, 5 annual forecast rows with `epsAvg`, `ebitAvg`, `ebitdaAvg`; can compute forward EPS growth. Single-symbol only, 250 calls/day, so 22 days for full universe. Best free forward-growth lead; start a daily cache or use on a shortlist.
3. **Existing scan + app audit export (`_fundamentals`)/SEC companyfacts** — market cap, shares, P/E, dividend yield, positive-EBIT EV/EBIT, FCF/EV and net cash are already saved for many names, and the live audit already computes all core QVMT inputs. Export the scalar fields and `Avg $ Vol 20D` on the next whole-market scan; this needs no new vendor and no license risk. Add SEC tag mapping for missing names and public use.

## 7. Not used, and why

- **Nasdaq public JSON:** technically live, but Nasdaq legal terms prohibit automated extraction/data mining without written permission.
- **Quotelinks for public display:** free API is personal non-commercial only; no redistribution without permission.
- **AIDb CSV:** returned HTTP 402 payment required today.
- **SequelSEC static file:** returned HTTP 502 today; retry later.
- **Alpha Vantage free:** premium/rate-limited; no bulk.
- **Zacks / Nasdaq Data Link:** premium.
- **getmarkethistory:** HTTP 402 payment required.
- **XOOMAR:** free but about 2,000 companies, 10 requests/minute and no EBIT; not whole-universe.
- **Hugging Face 2023 estimate snapshot:** stale and only current/next year.
- **Scraping broker, Zacks or finance pages, bypassing paywalls, or using leaked/private data:** not done and not recommended.

## Sources

- Saved files: `data/whole_market_scan.csv.gz`, `data/whole_market/parts/part_*.csv.gz`, `android_scanner_app.py`, `tools/scoring.py`, `tools/whole_market.py`, `tools/ohlcv.py`, `tools/qvmt_check.py`.
- Quotelinks docs and terms: <https://www.quotelinks.com/api/sec-fundamentals>, <https://www.quotelinks.com/tos.html>.
- FMP pricing and estimate docs: <https://site.financialmodelingprep.com/pricing-plans>, <https://site.financialmodelingprep.com/developer/docs/stable/financial-estimates>.
- Nasdaq legal and public endpoints: <https://www.nasdaq.com/legal>, <https://api.nasdaq.com/api/analyst/AAPL/earnings-forecast>, <https://api.nasdaq.com/api/quote/AAPL/summary?assetclass=stocks>, <https://api.nasdaq.com/api/screener/stocks?tableonly=true&limit=5&offset=0&download=true>.
- SequelSEC: <https://sequelsec.com/datasets>, <https://sequelsec.com/static/datasets/README.md>.
- AIDb: <https://aidb.si/d/us-company-financials-2025>, <https://aidb.si/d/us-public-companies>.
- SEC EDGAR APIs and bulk data: <https://www.sec.gov/edgar/sec-api-documentation>, <https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets>.
- XOOMAR: <https://xoomar.com/markets/api/financials>, <https://xoomar.com/terms>.
- Alpha Vantage, Zacks/Nasdaq Data Link, getmarkethistory and Yahoo/yfinance checked live on 2026-12-15.
