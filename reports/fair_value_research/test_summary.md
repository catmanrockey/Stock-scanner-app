# Consolidated test summary

Date: 2026-12-18. Research only. All numbers below are after the audit fixes
and the rebuild of every test script. See each `tests_*.md` file for formulas,
samples and caveats.

## 1. Test scorecard

| # | Test | Sample | What was tested | Key result | Verdict |
|---|---|---|---|---|---|
| 1 | Scan-wide methods | 5,439 common corporations | 22 methods from scan columns | Core median 0.845x price; scan FV 1.177x price; 25th pct 0.590x; analyst target 1.301x | Methods disagree on level; coverage gaps |
| 2 | Facts-matched nonfinancials | 1,243 firms | 24 methods incl. EPV, DCF, RI, Graham, multiples, DDM, R&D | Median 11-method value 0.652x price; 28.1% above price; median range 1.82x | Generic models are conservative; wide spread |
| 3 | REITs | 56 equity, 7 mortgage, 11 other real estate | FFO, AFFO, NAV, DDM, P/B, NII/equity | Equity REIT median 0.819x price; book NAV 0.504x; mREIT P/B 0.458x | Asset-specific methods fit better |
| 4 | Financials | 43 banks, 32 insurers, 9 brokers, 101 other financial | P/E, P/B, P/TBV, RI, DDM, Graham | Bank median 0.949x; scan 1.329x. Insurer median 1.036x; scan 1.242x | One-stage RI too high; faded RI sensible |
| 5 | Panel backtest | 43 variants x 3 panels = 129 tests | Value, quality, EPV proxies, composites | Best: 5y EPV proxy large +2.47 pts, t 1.80, p 0.036 | No method survives correction (p x43 = 1.000) |
| 6 | PIT pilot | 148 tickers, 1,532 rows, 2014-2025 | Direct Graham, EPV, DCF, RI, 12x EBIT, ensembles | Best: 5y avg EPV +1.84 pts, t 0.82, CI -1.69 to +5.40 | No reliable edge |
| 7 | Asset-class backtest | 130 tickers, 1,654 rows, 2010-2025 | REIT, bank, insurer value signals | Bank E/P +3.10 pts, t 1.83, p 0.034; bank RI +2.60, t 1.25; REIT FFO -2.66 | No reliable edge after multiple testing |
| 8 | Ridge ML | Large-cap panel, 2010-2017 train, 2018-2025 test | 23 signals + missing share | Ridge +2.26 vs EW value+quality +3.04; walk-forward -1.68 | No gain from ML |
| 9 | Reverse DCF | 1,243 firms | Solve 10-year fade growth at current EV | 767 solved; median 5.0%; 34.4% >15%; correlation with realised growth 0.17 | Useful expectations check |
| 10 | Ensembles / disagreement | Panel and PIT pilot | Precision weights, median, dispersion | Precision weights +1.95 vs EW +3.04; dispersion IC +0.003 | No reliable gain |

## 2. Detailed results

### 2.1 Scan-wide

- 22 methods; 5,439 common corporations; 3,754 liquid subset.
- Core median ensemble: **0.845x price**; 39.9% of names above price.
- Conservative 25th percentile: **0.590x price**.
- Scan Fair Value: **1.177x price** (median premium 17.7%; 63.4% of names
  above price).
- Analyst target: **1.301x price** (median premium 30.1%; 96.2% above price).
- Core median vs scan Fair Value: Spearman 0.763, within ±25% for 39.4%,
  same side of price 70.1%, median ratio 0.730.
- Core median vs analyst target: Spearman 0.252, same side of price 36.4%.

Detailed: `tests_scan_methods.md`.

### 2.2 Nonfinancial facts-matched firms

- 1,243 firms; 24 methods; 754 firms have at least five methods; 11-method
  ensemble.
- Median ensemble value/price: **0.652**; 28.1% above price.
- Median ensemble range width: **1.82x** the central value.
- Median ensemble / scan Fair Value: **0.633**; Spearman 0.848.
- Only 25.5% were within ±25% of scan Fair Value. Scan Fair Value was above
  price for 57.0% of the same firms, versus 27.5% for the ensemble median.
- The universe excludes 19 misclassified finance, REIT and preferred tickers
  found by SIC and split-history checks.
- Hand checks: BBY EPV $66.79, 5y FCF DCF $61.91, scan $120.83; AAPL EPV
  $89.40, R&D DCF $152.50, scan $225.08; CAT EPV $145.76, owner-earnings DCF
  $211.24, ensemble median $204.78, scan $434.72.

Detailed: `tests_stock_methods.md`.

### 2.3 REITs and financials

- 56 equity REITs: median of all methods **0.819x price**; FFO multiple 1.000
  (by construction, n=52); AFFO 1.000 (n=24); DDM 0.631; two-stage DDM 0.672;
  NAV 0.933; book NAV 0.504; scan 0.813.
- 7 mortgage REITs: median P/B **0.458x**; P/TBV 0.480x; dividend yield
  21.2%. Constant-growth DDM is misleading; use book value.
- 43 banks: median methods **0.949x**; scan 1.329x; simple RI 1.072; faded RI
  0.943; Graham 1.309.
- 32 insurers: median methods **1.036x**; scan 1.242x; simple RI 1.820; faded
  RI 1.018.
- 9 insurance brokers are reported as their own class, not as insurers.

Detailed: `tests_reits_financials.md`.

### 2.4 Panel backtest (43 x 3)

- Large-cap best: 5y EPV proxy +2.47 points, t 1.80, p 0.0356, 90% CI +0.22
  to +4.56. Corrected p = 1.000.
- Mid-cap best mean: shareholder yield +4.45, t 1.59, p 0.056; value + cash
  return +4.16, t 1.76, p 0.040.
- Small-cap best mean: quality value +4.72, t 1.53, p 0.063; low accruals is
  the highest-t small-cap method at +3.97, t 1.57, p 0.059.
- Broad 8-method median: large +0.75 (t 0.56), mid +1.09 (t 0.41), small
  +2.19 (t 1.26).
- Frozen app four-signal mix: large +2.95 (t 1.37), mid +0.04, small -0.98.
- Six of 129 tests had 90% bootstrap intervals entirely above zero; none
  survives multiple-testing correction. All weighted scores now rank inside
  each year.

Detailed: `tests_backtest.md`.

### 2.5 Point-in-time pilot

- 148 tickers, 1,532 rows, 2014-2025.
- Best: Greenwald EPV (5y average margin) +1.84 points, t 0.82, 9/12 years,
  90% CI -1.69 to +5.40.
- Trough-margin EPV +1.08 (t 0.36).
- Median of 5 methods -1.91 (t -0.71).
- No method significant; all p > 0.20.

Detailed: `tests_backtest.md`.

### 2.6 Asset-class backtest

- 130 tickers: 55 equity REITs, 43 banks, 32 insurers; 1,654 rows; 2010-2025.
  Mortgage REITs and mixed financials are excluded by the sector map.
- Bank E/P +3.10 pts, t 1.83, p 0.034, 12/16 years, CI +0.43 to +5.92.
- Bank RI +2.60 pts, t 1.25, p 0.105, 9/16 years, CI -0.66 to +5.96.
- Bank composite +3.11 pts, t 1.34, p 0.091, 10/16 years.
- Bank RI robustness: mcap >= $1b +4.64, t 1.71; cap-weighted +4.35, t 1.06;
  exclude 2020 +2.09, t 0.97; winsor ±50% +1.01, t 0.59.
- Insurer E/P +2.40, t 0.90; composite +0.57, t 0.18.
- REIT FFO yield -2.66, t -1.17; book/market -0.57, t -0.23; composite
  -0.74, t -0.26.
- Survivorship bias and small samples remain; no signal survives correction.

Detailed: `tests_assetclass_backtest.md`.

### 2.7 Advanced tests

- Ridge ML: fixed +2.26 vs EW +3.04; walk-forward -1.68.
- Precision weights: +1.95 (fixed) / +1.57 (expanding) vs EW +3.04.
- Pilot ensemble out of sample (2019-2025): EW +0.72, median +1.07, training
  period EW -0.27. No reliable out-of-sample edge.
- Reverse DCF: 767 solved, 456 non-positive FCFF, 9 above 100%, 7 below -50%,
  4 invalid EV; median 5.0%; 34.4% >15%; 27.8% >20%; 17.3% >30%.
- Disagreement: rank IC +0.003 with next-year return; +0.006 with volatility.
- None justifies a new live signal.

Detailed: `tests_advanced.md`.

## 3. Corrections applied after audit

1. Preferred stock removed from common equity in REIT, financial and stock
   tests, and added where needed. JPM common BVPS is **$128.93**.
2. Financial residual-income payout uses percent units. JPM faded RI is
   **$169.60**.
3. Owner earnings are discounted at cost of equity with no net-debt
   subtraction; the stock test uses 5-year owner earnings.
4. PIT benchmark uses the full pilot average for each year.
5. Composite and weight scores rank inside each year, not pooled across years.
6. Stock residual income and financial residual income cap ROE at ±50% to stop
   tiny-book and shell outliers from exploding. Shell-like and buyback-heavy
   names no longer produce million-dollar ri_fade values.
7. Asset-class rows now require split-adjusted prices, exclude mortgage REITs
   and mixed financials, use common dividends only, cap statistical age at 550
   days, and check market cap, yield and B/M bounds.
8. Stock universe excludes 19 misclassified finance, REIT and preferred names
   using a SIC map and split history.
9. REIT FFO requires D&A; quarterly common DPS is summed to annual; preferred
   and NCI are handled; insurance brokers are a separate class.
10. `--check` modes assert saved-row values, outlier bounds and rank behavior.

All six `--check` commands pass. The main conclusion is unchanged: no tested
method is a proven live signal.

## 4. What was not tested

- Utilities, biotech, distressed, holding companies, preferred stock, credit,
  commodities, farmland, art, crypto and private markets were reviewed from
  literature and examples, not tested on saved panels.
- No live forward record.
- No pure point-in-time fundamental history.
- No transaction-level costs, taxes, capacity or borrow costs.
- No private market cash-flow data.
