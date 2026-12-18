# REIT and financial fair-value tests

Date: 2026-12-18. Research only. No app, score, weight, buy-zone rule, frozen
report or panel was changed.

Script: `scratch/fv_reits_financials.py`. Self-check: `.venv/bin/python
scratch/fv_reits_financials.py --check`.

## Bottom line

- **Equity REITs:** use FFO and AFFO multiples, implied cap rate and a NAV range
  from EBITDA/NOI divided by an explicit cap rate. Raw accounting book value is
  not appraisal NAV and sits far below price. DDM is a cross-check, not the
  anchor: it is sensitive to Ke and growth.
- **Mortgage REITs:** use tangible book value, P/B, dividend coverage and net
  interest income / common equity. They are lenders. Constant-growth DDM can
  produce a value far above book. The class median P/B is **0.458x** and the
  median dividend yield is **21.2%**.
- **Banks:** P/TBV and a fading residual-income model are the best XBRL tests.
  A one-stage permanent-ROE model reads high. DDM is weak when payout is low.
  Graham reads high and is not a bank model.
- **Insurers:** P/B vs ROE and faded residual income are useful first cuts.
  One-stage residual income reaches **1.82x price**. Insurance brokers are now a
  separate class: they are not insurers.
- **Asset managers and capital markets firms:** P/E and residual income fit
  better than P/TBV because goodwill makes tangible book small or negative.
- **This is not an accuracy test.** Price is not truth. It is a coverage,
  agreement and sanity-check test on one cross-section.

## Scope and data

Saved scan `data/whole_market_scan.csv.gz` (6,536 rows) and SEC facts
`cache/facts_<CIK>.json`. After removing preferred/secondary tickers and
keeping one common row per CIK: 74 real-estate rows and 185 financial rows had
usable facts.

| Class | n | Main tests |
|---|---:|---|
| Equity REIT | 56 | FFO, AFFO, DDM, EBITDA-cap-rate NAV, book NAV |
| Mortgage REIT | 7 | P/B, P/TBV, NII/common equity, dividend yield |
| Other real estate | 11 | Same framework, mostly operating or holding companies |
| Banks | 43 | P/E, P/B, P/TBV, simple and faded RI, DDM, Graham |
| Insurers | 32 | Same, plus combined-ratio proxy |
| Insurance brokers | 9 | Separate class; low-payout, high-multiple model errors |
| Capital markets | 31 | P/E, P/B, RI, DDM, Graham |
| Asset managers | 22 | P/E, P/B, RI, DDM, Graham |
| Consumer / mortgage finance | 14 | Same framework |
| Other financial | 34 | Mixed; many lack bank-like inputs |

Most facts are FY2025 10-K. VICI is labelled `Other / General` in the scan and
is not in the real-estate filter; that is a scan classification gap.

## Formulas and assumptions

- **Price/shares:** scan Price and Shares Out. **RF:** scan 4.84%.
  **Ke:** `RF + Beta x 5.0%` (missing beta = 1.0). **Long-run growth:** 2.5%;
  two-stage DDM uses 4.0% for five years.
- **Balance sheet:** latest annual instant value within 60 days of the annual
  income-statement date. Missing tags stay blank.
- **Preferred stock:** removed from common equity. Order: preferred stock net
  of discount, preferred value, preferred value outstanding, liquidation
  preference; missing = zero. Preferred is added to EV/NAV and net debt.
- **Net income:** common net income tags first; fallback total net income can
  include noncontrolling interests. History is disclosed.

Equity REITs:

- **FFO proxy:** common net income + D&A + real-estate impairment - property
  gains. **D&A is required**; FFO is blank when D&A is missing.
- **AFFO proxy:** FFO - recurring capital improvements.
- **P/FFO, P/AFFO:** price / FFO or AFFO per share.
- **Implied cap rate:** EBITDA proxy / EV; EV = market cap + net debt +
  preferred.
- **EBITDA-cap-rate NAV per share:** `(EBITDA / cap rate - net debt -
  preferred) / shares`. Cap rates: retail 6.5%, industrial 5.5%, residential
  5.5%, office 7.5%, hotel 8.0%, healthcare 6.5%, specialty 6.0%, diversified
  6.5%. These are illustrative, not appraisals.
- **Book NAV per share:** common accounting equity per share; reference only.
- **DDM:** Gordon `DPS x (1+g)/(Ke-g)` and two-stage. DPS uses annual common
  dividends per share, summing quarterly common dividends where needed; a DPS
  with implied yield above 50% is rejected. No total-dividend fallback.
- **Fair-value median:** median of FFO value, AFFO value, Gordon DDM, two-stage
  DDM and EBITDA-cap-rate NAV. Book NAV is not in the median.

Mortgage REITs:

- **Book/tangible NAV:** common and tangible common equity per share.
- **P/B and P/TBV:** price / book or tangible book per share.
- **NII / common equity:** net interest income / average common equity. It is
  an equity-return proxy, not a lending spread.
- **DDM:** comparison only. AGNC DDM is $15.97 on $8.18 book value and $7.67
  price; that shows why DDM is not an anchor here.

Financials:

- **Tangible book:** common equity - goodwill - intangibles.
- **ROE / ROTCE:** net income to common / average common equity or average
  tangible common equity.
- **Simple RI:** `BVPS x (ROE - g) / (Ke - g)`. **Faded RI:** ten years of
  residual income, ROE fades linearly to Ke by year 10; payout from scan
  (0-100%) else 40%.
- **ROE cap:** simple and faded residual income use ROE clipped to ±50%
  (`roe_capped`) to stop tiny-book and shell outliers. Without this, SPAC-like
  firms (BVPS below $0.01, ROE above 1000%) produced ri_fade above $1 million.
- **P/E, P/B, P/TBV values:** class median multiple x company EPS/BVPS/TBVPS.
  Median fair/price is 1.00 by construction.
- **Graham:** `sqrt(22.5 x EPS x BVPS)`.
- **Combined ratio proxy (P&C):** benefits/losses and expenses / premiums
  earned. Not the reported combined ratio.

## Results: equity REITs (56 names)

| Method | n | Coverage | Median fair/price | 25th | 75th | % above price | % below half price |
|---|---:|---:|---:|---:|---:|---:|---:|
| FFO median multiple | 52 | 92.9% | 1.000 | 0.675 | 1.261 | 50.0 | 11.5 |
| AFFO median multiple | 24 | 42.9% | 1.000 | 0.567 | 1.131 | 50.0 | 16.7 |
| Gordon DDM | 53 | 94.6% | 0.631 | 0.527 | 0.993 | 24.5 | 24.5 |
| Two-stage DDM | 53 | 94.6% | 0.672 | 0.563 | 1.060 | 30.2 | 24.5 |
| EBITDA/cap-rate NAV | 50 | 89.3% | 0.933 | 0.708 | 1.328 | 44.0 | 12.0 |
| Book NAV per share | 52 | 92.9% | 0.504 | 0.353 | 0.713 | 11.5 | 48.1 |
| Median of available methods | 55 | 98.2% | 0.819 | 0.594 | 1.064 | 36.4 | 16.4 |
| Scan Fair Value | 51 | 91.1% | 0.813 | 0.682 | 1.093 | 27.5 | 5.9 |

Key multiples: median P/FFO 13.53x, P/AFFO 15.06x, implied cap rate 5.8%,
P/B 1.985x, P/TBV 2.009x, FFO/share $3.31, AFFO/share $1.88, DPS $2.36.
All REITs: median fair/price 0.862 across 67 names; scan 0.832.

## Results: financial classes

| Class | n | Median of methods | Scan FV | Simple RI | Faded RI | Graham |
|---|---:|---:|---:|---:|---:|---:|
| Banks | 43 | 0.949 | 1.329 | 1.072 | 0.943 | 1.309 |
| Insurers | 32 | 1.036 | 1.242 | 1.820 | 1.018 | 1.271 |
| Insurance brokers | 9 | 0.500 | 1.027 | 0.980 | 0.412 | 0.424 |
| Capital markets | 31 | 0.520 | 1.088 | 0.530 | 0.357 | 0.458 |
| Asset managers | 22 | 0.621 | 1.192 | 0.567 | 0.544 | 0.740 |
| Consumer/mortgage finance | 14 | 0.730 | 1.428 | 0.700 | 0.614 | 0.782 |

Values are median fair/price ratios. Faded RI uses the full 43/32-name
samples; simple RI excludes extreme ratios above the summary guard. For banks,
median P/E is 11.4x, P/B 1.09x, P/TBV 1.45x; the scan says Fair Value is above
price for 90.5% of banks. Insurers are closer to price after switching to the
faded model. Class correlation: median methods vs faded RI 0.98, vs scan 0.89.

## What failed and was fixed

- Preferred stock was not removed from common equity; fixed with a carrying /
  liquidation fallback and added to net debt and EV. JPM common BVPS is
  $128.93; JPM preferred is $20.045bn.
- Insurance brokers were grouped with insurers; now a separate class.
- NCI was left in common equity for some REITs; now removed when tagged.
- DDM used total dividends and missed quarterly common DPS; now sums quarterly
  common DPS to annual and drops the total-dividend fallback.
- FFO could be computed without D&A; D&A is now required.
- Residual income had no ROE cap; it now uses ±50%, which removes the
  `Other Financial` median ri_fade above 20,000x and shell outliers.
- Self-check asserts JPM preferred, BVPS and faded RI, O FFO and NAV, REIT
  coverage, and the outlier guard.

## Limits

- Annual, not point-in-time; many tags are missing.
- Cap rates are fixed by property type, not appraisals.
- Combined-ratio proxy applies to only 16 names and is not a reported ratio.
- Mortgage REIT hedge gains, credit marks and prepayment risk are not modelled.
- One cross-section; no forward-return evidence. See
  `tests_assetclass_backtest.md` for the return test.
- Full rows: `reits_methods.csv`, `financials_methods.csv`; summaries:
  `reits_fv_summary.csv`, `reits_ratios_summary.csv`,
  `financials_fv_summary.csv`, `reits_financials_summary.json`.
