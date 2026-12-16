# Point-in-time fundamentals: free and low-cost source hunt

Checked 2026-12-15; panel note updated 2026-12-16. Scope: free or very
low-cost ways to get as-reported / point-in-time fundamentals for 2010-2025,
plus market cap, enterprise value and forward EPS growth. No paywall bypass, no
login bypass, no captcha solving and no secret values were printed.

## Short answer

1. **The best free point-in-time source is already on disk.**
   `ZipLime/company-fundamentals` on Hugging Face is free, Apache-2.0, and
   covers 2009-04-15 to 2026-06-30. The local extract
   (`cache/hf_wide.parquet` and `cache/hf_slim.parquet`) covers 1,775 of 1,916
   membership CIKs for 2010-2025 annual periods, with filed date, acceptance
   time and every filing version. The local test caught the TKO and WDC
   restatements correctly.
2. **The panel is now rebuilt without SEC frames, but is still not fully
   point-in-time.** The 2026-12-16 rebuild of `data/panel.csv` has **6,824 rows
   and 664 tickers, with 0 rows using `frames`**. Companyfacts supplies 6,740
   rows, but it is a saved snapshot taken later, not strictly first-filed data;
   only 7 rows are pure HF. A weighted-share fallback added 83 rows and 5 names. The freeze stays until the owner accepts a source.
3. **Figurewell/CyberMax is the best free API for gap-filling and validation.**
   It works with no key, 100 calls a day per IP, and returned full AAPL 10-K
   history back to 2009 and BABA 20-F history back to 2015 in one call each.
   Paid packs are low cost ($5 for 1,500 calls), but not needed for a small
   validation sample.
4. **Forward EPS growth history is still blocked for free.**
   No free full-history consensus estimate source was found. Free candidates
   are current snapshots, small samples, or short 2020-2026 windows. The
   existing Yahoo/FMP long-term growth figures are live proxies only, not
   2010-2025 point-in-time history.
5. **Market cap and EV can be built free from PIT fundamentals, not bought.**
   Use filed shares, the split factor from `ZipLime/corporate-actions`, a
   point-in-time price, plus debt and cash. This is not a new vendor feed.

## 1. ZipLime / company-fundamentals — best free lead

- **URL:** <https://huggingface.co/datasets/ZipLime/company-fundamentals>
- **Local files:** `cache/hf_wide.parquet` (9.8 MB), `cache/hf_slim.parquet`
  (36 MB). Built by `tools/hf_facts.py`.
- **Free limits:** Free download; no key. The full dataset is 4.06 GB, 16,206
  companies, 433,717 filings, 97.9M facts. Local extract keeps only membership
  CIKs.
- **License / terms:** Apache-2.0. Source data is SEC Financial Statement Data
  Sets (DERA), a US Government public-domain source. The dataset card asks
  users to coalesce columns instead of keeping the latest row.
- **History:** 2009-04-15 to 2026-06-30. No pre-2009 history.
- **Live/local test result (2026-12-15):**
  - `hf_slim.parquet`: **5,038,017 rows**, 1,792 distinct CIKs, filed dates
    2009-04-29 to 2026-09-30.
  - `hf_wide.parquet`: **73,585 rows**, 1,779 distinct CIKs, 65 columns, filed
    dates 2009-07-22 to 2026-09-29.
  - Filter to `period_kind == "year"` and `period_end` in 2010-2025:
    **69,076 filing rows**, **1,775 CIKs**, **24,155 unique CIK-period_end
    groups**; 22,064 of those groups have more than one filed date; max 11
    versions.
  - Coverage after column-wise coalescing (last known value per column, not
    last row): revenue 97.9%, net income 98.2%, total assets 97.9%, total
    equity 99.3%, cash 98.3%, operating cash flow 99.4%, capex 88.0%,
    operating income 74.7%, long-term debt 74.7%, short-term debt 59.0%, total
    debt (both parts) 55.2%, diluted EPS 94.0%, shares outstanding 87.0%,
    basic weighted shares 76.6%.
  - **PIT proof, TKO FY2024 (CIK 1973266):** filed 2025-02-26 revenue
    **$2,804,341,000**; filed 2026-02-25 revenue **$4,884,241,000**. The
    as-of filter returns $2.804B before 2026-02-25 and $4.884B after it.
  - **PIT proof, WDC FY2024 (CIK 106040):** filed 2024-08-20 revenue
    **$13,003,000,000**; filed 2025-08-14 revenue **$6,317,000,000**. Total
    assets stay **$24,188,000,000** with column-wise coalescing; a naive
    latest-row read would drop them.
- **Can it supply 2010-2025 PIT?** **Yes for most of the membership
  universe.** The local extract covers 1,775 of 1,916 membership CIKs. The full
  dataset has 16,206 companies if all filers are needed.
- **Can it supply QVMT inputs?** Mostly:
  - EBIT: operating income for 74.7% (not every company tags it).
  - FCF: operating cash flow minus capex for 88.0%.
  - Debt: long-term plus short-term for about 55%.
  - Book equity, cash, net income, revenue: high coverage.
  - Market cap / EV: compute from shares × point-in-time price, plus debt −
    cash. Use `ZipLime/corporate-actions` for `cumulative_split_factor` before
    multiplying as-filed shares by a split-adjusted price. On DECK the dataset
    card measured a 6x error without this.
  - Forward EPS growth: **not present**. The card states there are no analyst
    estimates, price targets or consensus.
- **Traps:**
  - `fiscal_year` is the filing's fiscal year, not always the period's year.
    Filter `period_kind == "year"` and join on `period_end` and `filed_date`.
  - Do not keep only the latest row. A later 10-K may carry three income years
    but only two balance sheets; coalesce each column over filings known on the
    cut date.
  - Share counts are as filed; price series are split-adjusted.
  - About one in ten facts is in a non-USD currency; no FX conversion is in
    the file.
  - No ticker column; CIK is the key.
- **Next action:** test `tools/build_panel.py --facts hf --no-write` (or a
  scratch output) and compare row coverage and the frozen four-signal result
  against the current panel. Remove or isolate the frames fallback for any
  declared PIT panel. Do not lift the freeze until the owner accepts the
  source and the rebuild is recorded.

## 2. Figurewell / CyberMax SEC XBRL API — best free API backup

- **URL:** <https://figurewell-api.cybermaxtools.com/docs>
- **Endpoints:**
  - `/api/financials?ticker=AAPL&form=all&as_of=YYYY-MM-DD&limit=40`
  - `/api/snapshot?tickers=...&as_of=YYYY-MM-DD` (up to 10 tickers, newest
    filing per company; from the published docs and MCP tools list)
  - `/api/metric?ticker=AAPL&metric=revenue&period=annual`
  - MCP: `https://figurewell-api.cybermaxtools.com/mcp`
- **Free limits:** No key, **100 calls/day per IP**, 10 requests/minute,
  **40 filings per call**, 10 tickers per snapshot, 12-hour server cache;
  local helper caches 12 hours too.
- **Paid option:** $5 for 1,500 calls, $19/month for 10,000 calls; commercial
  dataset licence from $49/year. Underlying SEC data is public domain. Check
  the site terms before public or commercial display.
- **Fields:** accession, CIK, form, fiscal year and period, period end, filed
  date, `accepted_utc`, `accepted_et`, after-close flag, filing URL, revenue,
  cost of revenue, gross profit, operating income, net income, EPS basic and
  diluted, diluted shares, total assets, current assets, total liabilities,
  current liabilities, stockholders' equity, cash, long-term debt, operating
  cash flow YTD, capex YTD, dividends paid YTD, free cash flow YTD, margins,
  tags used, amended-later flag.
- **History:** Most US filers from 2009-2011 onward; 20-F filers from their
  XBRL start. No pre-2009.
- **Live test result (2026-12-15):**
  - AAPL `form=10-K`, as_of 2026-12-15: **18 filings, 2009-10-27 to
    2026-11-03**, in one call.
  - BABA `form=20-F`, as_of 2026-12-15: **12 filings, 2015-06-25 to
    2026-05-20**, in one call.
  - AAPL as_of 2010-01-01 returned the 10-K filed 2009-10-27 and 10-Q filed
    2009-07-22. AAPL as_of 2020-01-01 returned the 10-K filed 2019-10-31.
  - Response `limits` returned: `requestsPerMinutePerIp=10`,
    `filingsPerCall=40`, `tickersPerSnapshot=10`, `cacheHours=12`,
    `timeoutSeconds=25`.
- **Can it supply 2010-2025 PIT?** **Yes for one ticker at a time, and it
  includes ADRs and 20-F filers.** With 669 S&P 500 tickers and one call per
  ticker for 10-Ks, that is about 669 calls, or about 7 days at 100/day. The
  $5 pack of 1,500 calls covers the S&P 500 plus room for retries.
- **Can it supply QVMT inputs?** Most quality/value inputs: revenue, EBIT
  (operating income), net income, cash, long-term debt, equity, capex, OCF,
  diluted shares. It does **not** give market cap, EV, EBITDA/depreciation or
  short-term debt separately, and it has no analyst estimates. Market cap and
  EV still need prices and split factors.
- **Free snapshot limit:** The free Kaggle/Hugging Face snapshot
  (`cybermaxtools/figurewell-sec-xbrl-financials`, CC0, 60.8 MB) covers only
  **the latest four published quarters**. It cannot replace the API for
  2010-2025.
- **Next action:** Use the free API to validate the HF extract on a 30-50
  name sample across 2010, 2015, 2020 and 2025. If it matches, keep it as a
  second as-of source or as the gap-filler for CIKs missing from HF.

## 3. Sharadar free sample — useful for validation, not full history

- **URL:** <https://sharadar.com/sample> and
  <https://api.sharadar.com/v1.0/data/fundamentals>
- **Free sample:** Public key `test-api-key` documented on the Sharadar site;
  no account. **30 Dow stocks only, last 5 years.** Includes fundamentals,
  prices and corporate actions.
- **Live test (AAPL, `dimension=ARY`, CSV):** HTTP 200; **5 annual rows**, 112
  columns; `date` from 2022-10-28 to 2026-11-03; `reportperiod` from 2022-09-24
  to 2026-09-26. Fields include `marketcap`, `ev`, `pe`, `pb`, `divyield`,
  `ebit`, `ebitda`, `fcf`, `netinc`, `revenue`, `shareswa`, `debt`, `cashneq`.
- **Can it supply 2010-2025 PIT?** No. It is as-reported (ARY) but only the
  last five years and only 30 Dow names.
- **Can it supply QVMT inputs?** Yes for those 30 names and five years,
  including direct market cap and EV. Good for checking our market cap/EV
  formulas.
- **Terms:** Personal Use License for individuals; no organisations, no
  public redistribution. Paid plans from $19/month (5 years) to $39/month
  full history; bundle $29-$69/month.

## 4. Tiingo Fundamentals free DOW 30 evaluation — small but live

- **URL:** <https://www.tiingo.com/documentation/fundamentals>
- **Free evaluation:** DOW 30, 3 years, with the existing `TIINGO_API_KEY`.
  Tiingo's pricing page says the Starter plan does **not** include the
  Fundamentals API; paid add-on tiers are $9.99/month (3 years), $29.99/month
  (10 years) and $49.99/month (20+ years). Internal use only.
- **Live test (3 calls total, 2026-12-15):**
  - `/tiingo/fundamentals/definitions` HTTP 200, **85 field definitions**.
  - `/tiingo/fundamentals/AAPL/statements?asReported=true` HTTP 200, **15
    period objects**; latest date 2026-11-03. Fields are nested under
    `statementData` (`incomeStatement`, `balanceSheet`, `cashFlow`,
    `overview`). Docs say `date` is the date the statement was released to the
    public, and `asReported=true` uses the current-period value as reported.
  - `/tiingo/fundamentals/AAPL/daily` HTTP 200, **763 daily rows** starting
    2023-12-15, with `marketCap`, `enterpriseVal`, `peRatio`, `pbRatio`,
    `trailingPEG1Y`.
- **Can it supply 2010-2025 PIT?** Not free. The free evaluation is DOW 30 and
  about 3 years. The paid add-on promises as-reported history back over 20
  years, but that needs a paid plan.
- **Can it supply QVMT inputs?** Direct market cap/EV/P/E/P/B daily for DOW 30
  over the free window; statements cover the usual fundamentals. No forward
  EPS growth history. Good for a live market cap/EV check, not the panel.

## 5. SEC sources: DERA data sets and companyfacts

### SEC Financial Statement Data Sets (DERA)

- **URL:** <https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets>
- **Free:** Public domain, no key. Quarterly ZIPs from **2009q2 to 2026q3**;
  about 4-5 GB in total. `sub.txt` has CIK, form, period, filed date and
  accession; `num.txt` has tagged numbers; `pre.txt` has presentation.
- **Live test:** Already tested in `reports/dera.md`: 2010q1 Apple and Eastman
  Kodak matched the 10-K exactly; 2008q1 does not exist; a naive `num.txt`
  reader is only **79% exact** because it loses XBRL segment context. The
  existing build produced 4,217 company-years for 361 mid-cap CIKs from
  2009-12-31 to 2026-07-31.
- **Can it supply 2010-2025 PIT?** Yes from 2009q2 onward with filed dates and
  accession numbers, **but not safely as a standalone reader** without fixing
  the context problem. It is a last-resort fallback for CIKs with no
  companyfacts file.
- **Can it supply QVMT inputs?** Revenue, net income, assets, equity, debt,
  cash, capex, dividends are tagged, but the segment ambiguity means values
  must be marked unverified.
- **Note:** Kaggle `joebeachcapital/sec-financial-statements-ftd` is a 33.7 GB
  CC0 mirror of the same DERA ZIPs plus fails-to-deliver files. Redundant.

### SEC companyfacts / submissions

- **URL:** `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json`
- **Free:** Public domain, no key. Facts carry `filed` dates and accession
  numbers; first-filed versus latest-filed drift is measured in
  `reports/point_in_time.md`: 3.3% of company-years change by more than 5%,
  0.9% by more than 20%.
- **Limits:** 40 member CIKs answer 404 for companyfacts; 57 CIKs have no
  file according to the older data request note. DERA or HF fills some gaps.
- **Can it supply 2010-2025 PIT?** Yes where companyfacts exist, by filtering
  `filed <= asof`; already used as a field-level source in `facts_sources.py`.
- **Can it supply QVMT inputs?** Yes for filed tags, but coverage varies by
  filer and tag; no market cap/EV/forward estimates.

## 6. Kaggle and Hugging Face datasets checked

| Dataset | Size / free access | License | What it holds | Live/local check | Verdict |
|---|---:|---|---|---|---|
| `ZipLime/company-fundamentals` | 4.06 GB full; free | Apache-2.0 | 2009-2026, 16,206 companies, 97.9M facts; wide 48 concepts + filed date, acceptance time, version | Local extract 5.0M slims / 73,585 wide rows; 1,775 membership CIKs 2010-2025; TKO/WDC restatements reproduced | **Best free PIT source.** Already on disk. No estimates. |
| `ZipLime/corporate-actions` | Free HEAD 200 | Check card | Split factors by company and date | HEAD 200; not downloaded | Needed for market cap/EV from as-filed shares. |
| `ZipLime/sec-fundamentals-pit` | Free | Check card | 93 issuers, 23,580 facts, 2006-2026 | Web card only | Too small; same SEC origin. |
| `michalszczesniak/survivorship-bias-free-s-and-p-500-fundamentals` | 0.96 MB zip; free | CC BY-SA 4.0 | 692 tickers, 10,094 annual / 38,302 quarterly derived ratios, 2009-2026, publication date; 195 delisted per card | Downloaded and read. 691 tickers in repo membership; 202 not current members; 17 publication dates marked `szacunek` (estimate) | Good for validation/factor research, **not raw fundamentals**. No market cap/EV/debt/cash/shares. Share-alike applies. |
| `equitai/point-in-time-us-equity-fundamental-scores` | 0.81 MB zip; free | CC BY 4.0 | 68,420 monthly scores, 1,234 tickers, 2018-2023; V/G/Q/S/I scores only | Downloaded and read | Too short and no raw inputs; not a QVMT source. |
| `cybermaxtools/figurewell-sec-xbrl-financials` | 60.8 MB; free | CC0 | Latest four published quarters only; key metrics + facts | Metadata read | Free snapshot, **not 2010-2025**. Use API for history. |
| `adarsh1077/epsclassification` | 1.4 MB; free | CC0 | 11,282 S&P 500 earnings observations, 2020-2026; beat flag, surprise, 4Q average, estimate trend | Metadata read | No consensus EPS levels and no 5Y growth; not PEGY history. |
| `kenmutisya/stock-earnings-estimates-sample` | 4.8 KB; free | Other | 30 rows, one-time 2026-11-12 snapshot | Metadata read | One snapshot, not history. |
| `joebeachcapital/sec-financial-statements-ftd` | 33.7 GB; free | CC0 | DERA ZIP archive + fails-to-deliver | Metadata read | Redundant with SEC DERA. |
| `ryantr/us-equities-sec-fundamentals` | Small; free | Check card | 40 US companies, snapshots 2012/2018/2022/2025 | Web card only | Small sample; not full universe. |
| `bwzheng2010/yahoo-finance-data` | 100M-1B rows; free | ODC-BY | Scraped Yahoo/Nasdaq data including `stock_earning_estimates` with 7/30/60/90-day lookbacks | Dataset card only; viewer disabled; not tested | Unclear history and provenance; not a first choice for estimates. |

## 7. Market cap, EV and forward EPS growth

### Market cap and EV

No free full-universe history feed was found. Build them from the PIT
fundamentals:

- **Market cap** = split-adjusted shares × point-in-time price.
  - Use `shares_outstanding` or `shares_basic_weighted` from `hf_wide` (87.0%
    and 76.6% coverage after coalescing), or `diluted_shares` from Figurewell.
  - Apply `ZipLime/corporate-actions` split factors, or the existing
    `tools/shares_basis.py` logic. Without the split factor, DECK's earnings
    yield would be 41.7% instead of 6.9% per the dataset card.
- **EV** = market cap + debt − cash.
  - HF debt (long-term + short-term both present) is only **55.2%**; cash is
    98.3%. Figurewell gives long-term debt only. Some EV values will be
    missing; keep them missing, never set debt to zero.
- **Direct vendor alternatives:** Sharadar sample has marketcap/EV for 30 Dow
  names for 5 years; Tiingo daily has marketCap/enterpriseVal for 30 Dow names
  for 3 years. Neither covers 2010-2025.
- **Recommended check:** compare our computed AAPL market cap/EV for 2022-2026
  with the Sharadar sample and Tiingo daily values before using formulas on
  the wide panel.

### Forward EPS growth

No free source found with 2010-2025 point-in-time consensus estimates.

- **Paid / premium:** Nasdaq Data Link Zacks Consensus Earnings Estimate
  History (ZEEH) from 1979, Zacks Data consensus, S&P Capital IQ Estimates,
  FactSet, LSEG I/B/E/S, Gloom Datasets (free only for 10 symbols and last 30
  days). These are paid or limited.
- **Free snippets found:** Kaggle `adarsh1077/epsclassification` (2020-2026,
  beat features only), `kenmutisya/...sample` (30 rows, one date), HF
  `chuyin0321/earnings-estimate-stocks` (2023-09-07 snapshot), HF
  `artefactory/ledger-market-sentiment` (13.5k EPS surprise rows, 1998-2026,
  one estimate at earnings date, not 5-year growth), HF
  `bwzheng2010/yahoo-finance-data` (scraped estimates, unverified history).
  None gives 5-year expected EPS growth history.
- **Free workarounds, with clear labels:**
  - Live screen: keep Yahoo/FMP long-term growth as a **current proxy**; label
    it as current, not historical PIT.
  - Research panel: a **trailing 5-year EPS CAGR** from PIT fundamentals is
    computable for many rows, but it is a different signal, not the note's
    expected growth. It needs owner approval and must not be called PEGY.
  - Do not backfill historical estimates from future realized results; that is
    lookahead.

## 8. Recommended next actions

1. **Audit and rebuild the panel as PIT.** Use `cache/hf_wide.parquet` and
   cached `companyfacts` as-of only. Drop `frames` from the PIT path. Run a
   scratch rebuild with `build_panel.py --facts hf` or a no-write comparison.
   Quantify row loss from removing frames and compare the frozen four-signal
   result. Do not change weights or search new signals.
2. **Document the source and owner decision.** If the rebuilt panel is based
   only on HF/companyfacts with filed dates and +1 trading-day lag, it meets
   the written definition of a point-in-time fundamentals source. The freeze
   can then be reviewed under `reports/decisions.md`.
3. **Use Figurewell for spot validation.** Pick 20-30 names across 2010, 2015,
   2020 and 2025; compare revenue, net income, assets, equity and cash against
   a fresh PIT rebuild. Stay inside 100 calls/day; cache replies.
4. **Use Sharadar/Tiingo samples only to check formulas.** Verify market cap
   and EV calculations on 30 Dow names before computing them for the full
   panel.
5. **Leave forward EPS growth blocked unless the owner buys estimates.**
   PEGY and the full QVMT composite remain partial until historical consensus
   estimates are available. Do not fill them with realized future growth.

## 9. Exact blockers

- **Panel is not fully PIT.** The rebuilt `data/panel.csv` uses no `frames`,
  but 6,740 of 6,824 rows use the companyfacts snapshot. Companyfacts is not
  strictly first-filed data. This is a data-source limit, not a missing-data
  issue.
- **No pre-2009 XBRL.** DERA, HF and Figurewell start in 2009 (most US filers
  2009-2011). Panel starts 2010, so this is acceptable for the panel.
- **Missing 141 membership CIKs in the local HF extract.** 1,775 of 1,916 CIKs
  appear in the 2010-2025 annual HF extract. Figurewell/DERA/companyfacts can
  fill some; the rest may have no usable XBRL facts.
- **Debt and gross profit coverage is incomplete.** Total debt both parts
  55.2%; gross profit 39.8%. EBIT 74.7%. QVMT gates will stay Unknown for many
  rows.
- **Forward EPS growth history is paid.** No free source with 2010-2025 PIT
  consensus estimates was found.
- **Licenses:** HF data is Apache-2.0; its source SEC DERA is public domain.
  Figurewell underlying SEC data is public domain, but check its API/site
  terms for public or commercial use. Sharadar is personal-use only. Kaggle
  S&P 500 dataset is CC BY-SA 4.0 (share-alike).

## Files and checks

- Changed only `reports/source_hunt_pit.md`.
- Read: `reports/decisions.md`, `reports/compete_sources.md`,
  `reports/data_sources_hunt.md`, `reports/point_in_time.md`,
  `reports/wisesheets_probe.md`, `tools/pit_check.py`,
  `tools/figurewell_pit.py`, `tools/facts_sources.py`, `reports/dera.md`.
- Downloaded to `/tmp/pit_probe/` only: Kaggle S&P 500 fundamentals and EquitAI
  scores (test files, not repo files).
- Live calls used: existing Tiingo key 3 calls (no key printed); Figurewell
  no-key calls a small number, cached; Kaggle API with existing credentials
  (no credential printed); Sharadar public sample `test-api-key`; no paywall or
  login bypass.
