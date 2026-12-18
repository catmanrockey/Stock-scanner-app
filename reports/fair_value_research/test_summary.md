# Consolidated test summary

Date: 2026-12-18. Research only. All numbers below are after the audit and second-pass fixes.
See each `tests_*.md` file for formulas, samples and caveats.

## 1. Test scorecard

| # | Test | Sample | What was tested | Key result | Verdict |
|---|---|---|---|---:|---|
| 1 | Scan-wide methods | 5,439 common corporations | 22 methods from scan columns | Core median 0.845x price; scan FV 1.177x price; 25th pct 0.590x; analyst target 1.301x | Methods disagree on level; coverage gaps |
| 2 | Facts-matched nonfinancials | 1,262 firms | 24 methods incl. EPV, DCF, RI, Graham, multiples, DDM, R&D | Median 11-method value 0.657x price; 28.6% above price; median range 1.80x | Generic models are conservative; wide spread |
| 3 | REITs | 57 equity, 7 mortgage, 12 other real estate | FFO, AFFO, NAV, DDM, P/B, NII/equity | Equity REIT median 0.827x price; book NAV 0.504x; mREIT P/B 0.46x | Asset-specific methods fit better |
| 4 | Financials | 45 banks, 41 insurers, 105 other financial | P/E, P/B, P/TBV, RI, DDM, Graham | Bank median 0.957x; scan 1.329x. Insurer median 1.006x; scan 1.142x | One-stage RI too high; faded RI sensible |
| 5 | Panel backtest | 43 variants x 3 panels = 129 tests | Value, quality, EPV proxies, composites | Best: 5y EPV proxy large +2.47 pts, t 1.80, p 0.036 | No method survives correction (p x43 = 1.000) |
| 6 | PIT pilot | 148 tickers, 1,532 rows, 2014-2025 | Direct Graham, EPV, DCF, RI, 12x EBIT, ensembles | Best: 5y avg EPV +1.84 pts, t 0.82, CI -1.69 to +5.40 | No reliable edge |
| 7 | Asset-class backtest | 129 tickers, 1,773 rows, 2010-2025 | REIT, bank, insurer value signals | Bank RI +5.80 pts, t 3.66, 13/16 yrs; composite +4.85, t 2.83 | Exploratory candidate only |
| 8 | Ridge ML | Large-cap panel, 2010-2017 train, 2018-2025 test | 23 signals + missing share | Ridge +2.26 vs EW value+quality +3.04; walk-forward -1.68 | No gain from ML |
| 9 | Reverse DCF | 1,262 firms | Solve 10-year fade growth at current EV | 770 solved; median 5.2%; 34.7% >15%; correlation with realised growth 0.16 | Useful expectations check |
| 10 | Ensembles / disagreement | Panel and PIT pilot | Precision weights, median, dispersion | Precision weights +1.95 vs EW +3.04; dispersion IC +0.003 | No reliable gain |

## 2. Detailed results

### 2.1 Scan-wide

- 22 methods; 5,439 common corporations; 3,754 liquid subset.
- Core median ensemble: **0.845x price**; 39.9% of names above price.
- Conservative 25th percentile: **0.590x price**.
- Scan Fair Value: **1.177x price** (median premium 17.7%; 63.4% of names
  above price).
- Analyst target: **1.301x price** (median premium 30.1%; 96.2% above price).
- Core median vs scan Fair Value: Spearman 0.763, within ±25% for 39.5%.
- Core median vs analyst target: Spearman 0.252, same side of price 36.4%.

Detailed: `tests_scan_methods.md`.

### 2.2 Nonfinancial facts-matched firms

- 1,262 firms; 24 methods; 11-method ensemble.
- Median ensemble value/price: **0.657**; 28.6% above price.
- Median ensemble range width: **1.80x** the central value.
- Median ensemble / scan Fair Value: **0.634**; Spearman 0.848.
- Only 25.3% were within ±25% of scan Fair Value.
- EPV coverage 58.6%; DCF 59.0%; sector P/E 58.3%; R&D DCF 31.7%.
- Hand checks: BBY EPV $66.79, DCF $65.79, scan $120.83; AAPL EPV $89.40,
  R&D DCF $149.16, scan $225.08; CAT EPV $145.76, owner-earnings DCF $175.17,
  scan $434.72.

Detailed: `tests_stock_methods.md`.

### 2.3 REITs and financials

- 57 equity REITs: median of five methods **0.827x price**; FFO multiple 1.000
  (by construction); AFFO 1.004 (n=26); DDM 0.655; two-stage DDM 0.699; NAV
  0.894; book NAV 0.504; scan 0.809.
- 7 mortgage REITs: median P/B 0.46x; P/TBV 0.48x; dividend yield 18.7%.
  Constant-growth DDM is misleading; use book value.
- 45 banks: median methods 0.957x; scan 1.329x; simple RI 1.076; faded RI
  0.943; Graham 1.309.
- 41 insurers: median methods 1.006x; scan 1.142x; simple RI 1.575; faded RI
  0.978.

Detailed: `tests_reits_financials.md`.

### 2.4 Panel backtest (43 x 3)

- Large-cap best: 5y EPV proxy +2.47 points, t 1.80, p 0.0356, 90% CI +0.22
  to +4.56. Corrected p = 1.000.
- Mid-cap best: shareholder yield +4.45, t 1.59, p 0.056.
- Small-cap best: low accruals +3.97, t 1.57, p 0.059.
- Broad 8-method median: large +0.75 (t 0.56), mid +1.09 (t 0.41), small
  +2.19 (t 1.26).
- Frozen app four-signal mix: large +3.04 (t 1.38), mid -0.34, small -0.44.
- Only 5 of 129 tests had 90% bootstrap intervals entirely above zero; none
  survives multiple-testing correction.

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

- 129 tickers: 59 REITs (includes 4 mortgage REITs and JOE), 34 banks,
  36 insurers; 1,773 rows; 2010-2025.
- Bank RI +5.80 pts, t 3.66, 13/16 years, CI +3.41 to +8.40.
- Bank composite +4.85 pts, t 2.83, 12/16 years.
- Bank large-cap ($1b+) RI +4.03, t 1.28; cap-weighted +3.18, t 0.68.
- Insurer composite +3.56, t 1.07; REIT best +0.76 (composite), not reliable.
- Survivorship bias and small samples remain.

Detailed: `tests_assetclass_backtest.md`.

### 2.7 Advanced tests

- Ridge ML: fixed +2.26 vs EW +3.04; walk-forward -1.68.
- Precision weights: +1.95 (fixed) / +1.57 (expanding) vs EW +3.04.
- Reverse DCF: 770 solved; median 5.2%; 34.7% >15%; 28.3% >20%; 17.5% >30%.
- Disagreement: rank IC +0.003 with next-year return; +0.006 with volatility.
- None justifies a new live signal.

Detailed: `tests_advanced.md`.

## 3. Corrections applied after audit

1. Preferred stock removed from common equity in REIT, financial and stock
   tests; added to EV/NAV where needed. JPM BVPS changed from $136.48 to
   **$128.93**.
2. Financial residual-income payout uses percent units. JPM faded RI changed
   from $171.17 to **$169.60** after preferred and payout fixes.
3. Owner earnings are discounted at cost of equity with no net-debt
   subtraction.
4. PIT benchmark uses the full pilot average for each year.
5. Composite scores rank inside each year, not pooled across all years.
6. Sample counts, REIT composition, scan wording and JPM hand checks corrected.
7. `--check` modes now assert saved-row values and rank behavior.
8. The stock DCF now converts equity cash flow (operating cash flow − capex)
   to an FCFF proxy by adding back after-tax interest before discounting at
   WACC and subtracting net debt.
9. The stock 10-year residual-income fade now reaches Ke exactly in year 10,
   matching the report wording and the sibling scripts.
10. The asset-class test uses `CommonStockholdersEquity` without subtracting
    preferred stock twice. The REIT metric is renamed NII / common equity
    because it is not a lending spread.
11. Averages in the facts test now disclose their fallbacks: 27 firms have
    only one usable EBIT margin, and D&A/capex averages fall back to the
    latest value when fewer than two years exist.

All six `--check` commands pass. The main conclusion is unchanged.

## 4. What was not tested

- Utilities, biotech, distressed, holding companies, preferred stock, credit,
  commodities, farmland, art, crypto and private markets were reviewed from
  literature and examples, not tested on saved panels.
- No live forward record.
- No pure point-in-time fundamental history.
- No transaction-level costs, taxes, capacity or borrow costs.
- No private market cash-flow data.
