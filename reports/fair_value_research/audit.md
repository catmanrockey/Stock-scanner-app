# Audit and correction record

Date: 2026-12-18. Research only. No frozen score, weight, rank, buy-zone rule,
frozen report or 2010-2025 panel was changed. See `reports/decisions.md`.

This file records the independent review findings and their final resolution.
It replaces the earlier snapshots whose numbers were superseded by the data
fixes below. Current numbers live in `00_MASTER_REPORT.md`,
`test_summary.md` and the `tests_*.md` files.

## 1. Freeze and scope

- Research files live under `reports/fair_value_research/` and
  `scratch/fv_*.py`. The app, frozen reports and panels were not edited except
  for the earlier BBY/8-K fixes that predate this research.
- A later commit added the app fixes and an early version of this research
  pack. The corrective changes in the current worktree supersede that early
  pack; no history was rewritten and no force push was used.

## 2. Findings and final fixes

### 2.1 Preferred stock and common equity

- **Finding:** financial, REIT and stock tests missed common XBRL preferred
  tags; financial and asset-class tests left preferred inside common equity.
  JPM common book value was overstated.
- **Fix:** all carrying and liquidation preferred tags are used, preferred is
  removed from common equity and added to net debt/EV/NAV where appropriate.
  JPM common BVPS is **$128.93**; preferred is **$20.045bn**.
- Self-checks assert JPM values and the preferred fallback order.

### 2.2 Payout units

- **Finding:** financial residual income treated scan payout (percent) as a
  fraction, so almost every bank fell back to 40%.
- **Fix:** scan payout 0-100% is used directly; missing or out-of-range uses
  40%. JPM faded RI is **$169.60** after the preferred and payout fixes.
- Scan payout above 300% now means zero retention (not negative). This changed
  the scan core ensemble slightly; current values are in
  `tests_scan_methods.md` (core 0.845, scan 1.177, within ±25% 39.4%).

### 2.3 Equity vs enterprise cash flow

- **Finding:** owner earnings are an equity cash flow but were discounted at
  WACC with net debt subtracted. The stock DCF used after-interest FCF at WACC.
- **Fix:** owner earnings are discounted at Ke with no net-debt subtraction
  (5-year basis). The stock DCF adds back after-tax interest to get an FCFF
  proxy before discounting at WACC and subtracting net debt. Missing interest
  tags remain zero and are disclosed as a limitation. CAT owner-earnings DCF is
  **$211.24**.

### 2.4 Residual income and outliers

- **Finding:** the stock 10-year fade did not reach Ke in year 10; financial
  residual income had no ROE cap, so shell-like firms with tiny book equity
  produced `ri_fade` above $1 million and an `Other Financial` median above
  20,000x. The stock R&D amortisation add-back was mis-scaled.
- **Fix:** fade uses `(t-1)/9`; stock and financial RI cap ROE at ±50%
  (`roe_capped`). The financial outlier is now bounded (JPM is $169.60; the
  largest remaining `ri_fade` is far below the old shell outliers). R&D
  amortisation uses the average-R&D proxy properly. `fv_reits_financials.py
  --check` asserts saved-row values and the cap.

### 2.5 Universe and classification

- **Finding:** 19 tickers were misclassified as nonfinancial; the asset-class
  REIT group included mortgage REITs and a mixed real-estate name; the
  asset-class sample description mixed matched and usable tickers.
- **Fix:** `scratch/fv_sic_map.csv` plus split history removes 19 finance,
  REIT and preferred names from the stock test. The asset-class test keeps
  pure equity REITs (55), banks (43) and insurers (32); insurance brokers are a
  separate financial class (9). Final stock universe: **1,243 firms**.
  Final asset-class sample: **130 tickers, 1,654 rows**.

### 2.6 Asset-class backtest rebuild

- **Finding:** the old build had stale rows, omitted preferred, mixed mortgage
  REITs into equity REITs, used total dividends in some payout/yield fields,
  did not cap row age, and relied on stale share-basis scaling. Its bank
  residual-income result (+5.80 points, t 3.66) was too strong.
- **Fix:** rebuilt `acbt_prices.csv` from Yahoo split-adjusted closes (2,135
  rows, no dividends), removed `shares_basis`, added preferred/NCI/common
  equity fixes, kept pure equity REITs, used common dividends only, capped row
  age at 547 days, added market-cap/share/B-M/yield guards, fixed BRK-B
  multiclass shares, and dropped 29 implausible share-history rows.
- **Result:** bank RI is **+2.60 points, t 1.25, p 0.105, 9/16 years**; bank
  composite +3.11, t 1.34; bank E/P +3.10, t 1.83, p 0.034 (does not clear
  multiple testing); insurer composite +0.57, t 0.18; REIT FFO -2.66, t -1.17.
  The earlier bank edge is gone. See `tests_assetclass_backtest.md`.

### 2.7 Rank timing and point-in-time benchmark

- **Finding:** composite and weighted scores used pooled all-year ranks, so
  future cross-sections affected current scores. The PIT benchmark used only
  method-eligible rows, not the full pilot average.
- **Fix:** all composite/weight scores rank inside each year; the PIT benchmark
  uses the full pilot average. Current frozen-mix panel rows: large +2.95
  (t 1.37), mid +0.04, small -0.98; broad 8-method median +0.75 / +1.09 /
  +2.19. PIT best remains EPV +1.84 (t 0.82, CI -1.69 to +5.40).

### 2.8 REIT and financial formulas

- **Finding:** insurance brokers were counted as insurers; NCI was left in
  common equity for some REITs; DDM used total dividends and missed quarterly
  common DPS; FFO could be computed without D&A.
- **Fix:** brokers are a separate class (9); NCI is removed where tagged;
  quarterly common DPS is summed to annual and the total-dividend fallback is
  removed; FFO requires D&A. Note: this research's FFO proxy adds real-estate
  impairment, unlike Nareit FFO, which does not add it back.
- Equity REIT results: median of methods **0.819x price** (56 names), FFO
  1.000 (52 names), AFFO 1.000 (24), DDM 0.631, two-stage 0.672, NAV 0.933,
  book NAV 0.504, scan 0.813. Mortgage REITs: P/B 0.458, P/TBV 0.480, median
  dividend yield 21.2%. Banks: median 0.949, scan 1.329, simple RI 1.072,
  faded RI 0.943. Insurers: median 1.036, scan 1.242, simple RI 1.820, faded
  RI 1.018.

### 2.9 Advanced tests

- **Finding:** the industry merge failed after the stock universe changed; the
  precision-weight self-check did not call the real helper; the reverse DCF
  sample was stale.
- **Fix:** industry now comes from `stock_methods.csv`; the precision
  self-check calls the production helper; reverse DCF was rerun on the
  1,243-firm universe. Current reverse DCF: 767 solved, 456 non-positive FCFF,
  9 above 100%, 7 below -50%, 4 invalid EV; median implied growth 5.0%, 34.4%
  above 15%, correlation with realised growth 0.171. Ridge/ensemble results:
  ridge fixed +2.26 vs EW +3.04, walk-forward -1.68; precision +1.95 / +1.57;
  pilot test EW +0.72 (t 0.20).

### 2.10 Report, citation and wording fixes

- Removed statements that the bank RI edge was strong or "the only strong
  exploratory result". Current wording: no reliable asset-class signal.
- Scan wording now says "share of names above price", distinct from the median
  ratio. Payout, sample count and REIT composition text match the CSVs.
- **Bilinski, Lyssimachou and Walker (2012):** target met at any time in
  **59.1%** of cases; mean absolute target error **44.7%** (not 55.9%/47.7%,
  which came from an earlier draft sample).
- **Green, Hand and Sikochi (2022/2024):** target prices predict returns only
  for claimed undervaluation, at 16-18 cents per dollar, not for claimed
  overvaluation. The text no longer attributes this to Bhojraj et al.
- **Boudoukh, Israel and Richardson (2019):** overlapping long-horizon
  regressions overstate t-statistics. The earlier 2008 paper by Boudoukh,
  Richardson and Whitelaw is cited separately.
- **Jensen, Kelly and Pedersen (2023):** 153 equity factors across 93
  countries, not "across asset classes".
- **Gentry, Jones and Mayer (2004):** moved from the general valuation-accuracy
  section to the REIT section; it studies REIT price/NAV discounts.
- **Nareit FFO:** the definition no longer says impairment is added back.
- **Superforecasting:** URL changed to the publisher page for Tetlock and
  Gardner's book.
- Fixed the Acquirer's Multiple spelling and stale test-result rows in
  `method_catalog.md`, `next_steps.md`, `big_firms_and_investors.md` and
  `unconventional_and_math.md`.

## 3. Checks

- `fv_scan_methods.py --check`: hand values, payout, ensemble minimum.
- `fv_stock_methods.py --check`: payout, ROE cap, preferred fallback, fade
  endpoint, maintenance capex, hand values.
- `fv_reits_financials.py --check`: JPM and O values, preferred, RI cap,
  coverage, outlier guard.
- `fv_backtest.py --check`: Graham algebra, within-year ranks, benchmark
  arithmetic, saved hand rows.
- `fv_assetclass_backtest.py --check`: price source/split basis, preferred/NCI,
  guards, within-year ranks, hand rows.
- `fv_advanced.py --check`: ridge split hygiene, precision helper identity,
  reverse DCF solver/status, ensemble arithmetic.

All six checks were rerun after the final rebuild. App checks and the three
clean runs are recorded in `test_summary.md` and the final report; this file
covers the research audit only.

## 4. Remaining limits

- No pure as-first-reported history; restatements can leak into prior years.
- Survivorship bias in the asset-class test (today's tickers only); returns
  exclude dividends.
- Small asset-class samples (43 banks, 32 insurers, 55 equity REITs).
- Fixed discount rates and growth/fade assumptions; no bank-specific cost of
  equity.
- FFO is a proxy that includes impairment, unlike Nareit FFO; cap rates are
  fixed by property type, not appraisals.
- Several asset classes were reviewed from literature only: utilities,
  biotech, distressed, holding companies, preferred stock, credit, commodities
  and private markets.
- Web citations were checked for the corrected items above, not every link in
  `sources.md`.
