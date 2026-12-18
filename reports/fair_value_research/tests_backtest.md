# Backtests of fair-value methods on saved panels

Date: 2026-12-18. Research only. This file does not change any frozen signal,
weight, score, rank, buy-zone rule, panel or report. See `reports/decisions.md`.

Script: `scratch/fv_backtest.py`. Self-check: `.venv/bin/python
scratch/fv_backtest.py --check`.

Data outputs: `backtest_panel_methods.csv`,
`backtest_panel_conditional.csv`, `backtest_pit_methods.csv`,
`backtest_pit_levels.csv`, `backtest_pit_screens.csv`,
`backtest_pit_rows.csv`, `backtest_pit_validation.json`.

## Bottom line

- **No fair-value method passed the multiple-testing bar on the saved panels.**
  43 variants were tested on each of the large-cap, mid-cap and small-cap
  panels (129 panel tests). The smallest uncorrected p value was **0.0356**
  (5y EPV proxy, large caps, t 1.80, 90% CI +0.22 to +4.56). After 43 tests it
  is **1.000**. No other method had t above 1.80.
- **A median of several cheapness measures is mildly positive across sizes.**
  The broad median of 8 methods (at least 6 available) earned **+0.75** points
  a year in large caps, **+1.09** in mid-caps and **+2.19** in small caps.
  t values were 0.56, 0.41 and 1.26; all intervals include zero. Coverage was
  88.8%, 94.9% and 93.8%.
- **The frozen mix is positive only in large caps:** +2.95 mean / +2.45
  compounded points, t 1.37, p 0.086, 9/16 years. In mid caps it was +0.04
  and in small caps -0.98.
- **Value plus quality is mildly positive.** Low accruals, book/market and
  value plus safety were positive in all three panels, but none had t above
  1.6. These are known factors and may be weaker after publication.
- **The point-in-time pilot found no reliable edge.** On 148 tickers and 1,532
  company-year rows (2014-2025), the best method was Greenwald EPV with the
  5-year average EBIT margin: **+1.84** points a year, t 0.82, 9/12 years, 90%
  CI -1.69 to +5.40. Trough-margin EPV earned +1.08 (t 0.36). The median of
  five fair-value ratios lost **-1.91** points (t -0.71).
- **The saved panel cannot test exact Graham or exact Greenwald EPV.** Its
  `ey` field is EBIT/EV, not EPS/price. The panel therefore uses a Graham-style
  proxy (B/M + EBIT/EV) and EPV proxies; the pilot tests true Graham Number and
  a simplified EPV. Direct fields were validated: EBIT/EV and book/market
  matched the panel values exactly (`ey_corr 1.0`, `bm_corr 1.0`, median abs
  diff 0.0).

These tests do not support replacing the frozen score with a new fair-value
method.

## 1. Panel samples and test rule

| Panel | Rows | Names | Years | Test rule |
|---|---:|---:|---|---|
| Large cap (`data/panel.csv`) | 6,824 | 664 | 2010-2025 | Cheapest fifth, equal weight, 1-year hold, 10 bp a side on changed names |
| Mid cap (`data/panel_mid.csv`) | 2,700 | 472 | 2012-2025 | Same |
| Small cap (`data/panel_sp600.csv`) | 3,265 | 414 | 2011-2025 | Same |

- The engine matches `tools/method_search.py` and `tools/factor_lab.py`:
  percentile ranks, cheapest fifth, equal weight, yearly rebalance, 20 bp round
  trip on turnover. Rows missing a component are dropped, except the broad
  composite which needs at least 6 of 8.
- **Composite and weighted scores now rank inside each year.** This prevents
  future cross-sections from affecting a current score. Single-signal tests are
  unchanged. The `--check` mode tests this behavior.
- Spread = basket yearly return minus the average member return. Tables show
  mean yearly spread **after costs** in percentage points and compounded spread.
- Uncertainty: 3,000 bootstrap draws of yearly net spreads per method. One-sided
  p values use the normal approximation; `p_bonferroni` multiplies by 43.
- 43 variants are not an independent search: most reuse the same 23 panel
  fields. The frozen search in `reports/decisions.md` is not reopened.

## 2. What panel fields mean

| Field | Exact panel definition | Not |
|---|---|---|
| `bm` | Stockholders' equity / market cap | Not EV/IC |
| `ey` | EBIT / enterprise value x 100 | Not EPS/price |
| `fcf_a` | (Operating cash flow - capex) / total assets | Not FCF yield |
| `sy` | (Buybacks + common dividends) / market cap x 100 | Not dividend yield alone |
| `peg` | (Market cap / net income) / (net-income growth % x 100) | Missing if NI <=0 or growth <=2% |
| `gpa` | Gross profit / total assets | Not gross margin |
| `roa` | Net income / total assets | Not ROE |
| `roic` | EBIT / (equity + debt - cash) | No tax adjustment |
| `accruals` | (Net income - operating cash flow) / total assets | Lower is better |
| `fscore` | Piotroski F-score 0-9 | Scaled to 9 when 6-8 checks exist |
| `altman` | Altman Z-score | Higher is safer |
| `ohlson` | Ohlson O-score | Lower is safer |
| `prox` | Price / highest close in prior 52 weeks | Higher is nearer high |
| `noa` | (Assets - cash - liabilities + debt) / prior assets | Lower is better |
| `asset_growth` | Year-over-year asset growth | Lower is better |

**Graham check:** Graham Number is `sqrt(22.5 x EPS x BVPS)`. The buy test
`price <= Graham Number` is `P/E x P/B <= 22.5`. With `e` = EPS/price and
`b` = book/market, this is `22.5 x e x b >= 1`. Example: e = 0.10, b = 0.50
gives 1.125 (pass). The panel's `ey` is EBIT/EV x 100, not e. Plugging it in
would test an EV/EBIT and P/B blend, not Graham. The panel also lacks current
ratio, 10-year earnings and 20-year dividend checks. So the panel row is named
**"Graham-style proxy (B/M + EBIT/EV; NOT exact Graham Number)"**. Exact Graham
is tested in the PIT pilot.

## 3. Panel test results

### 3.1 Large-cap top methods (after costs, sorted by mean spread)

| Method | Coverage | Years | Mean net spread (pts) | Compounded (pts) | Years beaten | t | p one side |
|---|---:|---:|---:|---:|---:|---:|---:|
| Benchmark: App four-signal frozen mix | 57.8% | 16 | **+2.95** | +2.45 | 9/16 | 1.37 | 0.086 |
| Low net operating assets | 90.7% | 16 | +2.49 | +1.93 | 8/16 | 1.39 | 0.083 |
| 5y EPV proxy (5y EBIT/EV + 5y FCF/assets) | 60.1% | 14 | **+2.47** | +2.21 | 9/14 | **1.80** | **0.036** |
| Graham-style proxy (B/M + EBIT/EV; NOT exact Graham Number) | 80.1% | 16 | +1.89 | +0.58 | 10/16 | 0.70 | 0.242 |
| 5y value + quality (5y EBIT/EV + 5y FCF/A + ROIC + F-score) | 58.9% | 14 | +1.84 | +1.78 | 8/14 | 1.41 | 0.079 |
| Quality value (B/M + ROIC + low accruals) | 79.8% | 16 | +1.83 | +1.26 | 10/16 | 1.02 | 0.155 |
| Low accruals | 99.9% | 16 | +1.69 | +1.25 | 10/16 | 0.97 | 0.166 |
| EBIT/EV yield (EPV-like) | 84.4% | 16 | +1.62 | +0.61 | 9/16 | 0.69 | 0.245 |
| Median composite: 4 fair-value methods | 67.0% | 16 | +1.59 | +0.98 | 9/16 | 0.78 | 0.217 |
| Mean composite: value + quality (6 methods) | 66.7% | 16 | +1.56 | +1.22 | 12/16 | 1.07 | 0.142 |
| Broad median of 8 methods, at least 6 available | 88.8% | 16 | +0.75 | +0.47 | 8/16 | 0.56 | 0.286 |

The 5y EPV proxy is the only large-cap method with p below 0.05 before
correction. Its 90% CI is +0.22 to +4.56; corrected p is 1.000.

### 3.2 Mid and small top methods

| Panel | Method | Coverage | Years | Mean net spread (pts) | Compounded | Years beaten | t | p one side |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Mid | Shareholder yield (cash returned) | 94.0% | 14 | +4.45 | +3.42 | 8/14 | 1.59 | 0.056 |
| Mid | Value + cash return (B/M + shareholder yield) | 91.5% | 14 | +4.16 | +3.30 | 9/14 | 1.76 | 0.040 |
| Mid | Broad median of 8 methods | 94.9% | 14 | +1.09 | +0.49 | 9/14 | 0.41 | 0.340 |
| Mid | Benchmark: frozen mix | 62.3% | 14 | +0.04 | -0.41 | 6/14 | 0.02 | 0.493 |
| Small | Quality value (B/M + ROIC + low accruals) | 91.7% | 15 | +4.72 | +3.61 | 10/15 | 1.53 | 0.063 |
| Small | Value + low accruals (B/M + low accruals) | 95.2% | 15 | +4.57 | +2.81 | 8/15 | 1.31 | 0.095 |
| Small | Low accruals | 99.7% | 15 | +3.97 | +2.82 | 10/15 | 1.57 | 0.059 |
| Small | Broad median of 8 methods | 93.8% | 15 | +2.19 | +1.99 | 9/15 | 1.26 | 0.104 |
| Small | Benchmark: frozen mix | 53.8% | 15 | -0.98 | -1.24 | 7/15 | -0.50 | 0.692 |

Six of 129 tests had 90% CI lower bounds above zero: large 5y EPV, mid
shareholder yield, mid value + cash return, small quality value, small low
accruals and small low asset growth. None survives correction. The mid
shareholder-yield CI is +0.52 to +9.38 and the small quality-value CI is +0.33
to +10.33, both wide.

### 3.3 Conditional checks

`backtest_panel_conditional.csv` tests cheap B/M and cheap EBIT/EV with momentum,
nearness to 52-week high, and Piotroski F-score overlays. The overlays did not
produce a stable gain: many are negative in the large-cap panel, while some
positive mid/small rows rest on 4-5 names in the basket. They are diagnostic
only and are not promoted.

## 4. Point-in-time pilot (2014-2025)

- 148 tickers, 1,532 rows; direct fundamental values computed from facts filed
  by the cut-off. Annual 10-K data, filed-date cut-off 1 July; latest period
  ending on or before the cut-off.
- Pilot uses the **full pilot average** for the benchmark each year, not only
  method-eligible rows. The benchmark's 90-day and 180-day holding variants were
  removed; this is a 1-year hold test.
- Direct EBIT/EV and book/market matched the saved panel values exactly
  (`ey_corr 1.0`, `bm_corr 1.0`, `fwd_corr 1.0`).

| Method | n | Coverage | Years | Mean net spread (pts) | t | p one side | 90% CI | Years beaten |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| Greenwald EPV (5y avg margin, simplified) / price | 1,055 | 68.9% | 12 | **+1.84** | 0.82 | 0.207 | -1.69 to +5.40 | 9/12 |
| Greenwald EPV (trough margin) / price | 893 | 58.3% | 12 | +1.08 | 0.36 | 0.358 | -3.51 to +5.68 | 8/12 |
| Direct book/market | 1,532 | 100.0% | 12 | +0.94 | 0.32 | 0.376 | -3.65 to +5.53 | 5/12 |
| 12x EBIT fair value / price | 1,197 | 78.1% | 12 | +0.75 | 0.26 | 0.398 | -3.73 to +5.37 | 6/12 |
| Direct EBIT/EV yield (percent) | 1,321 | 86.2% | 12 | +0.10 | 0.04 | 0.485 | -3.93 to +4.23 | 6/12 |
| Graham Number / price | 1,348 | 88.0% | 12 | -0.34 | -0.11 | 0.543 | -5.33 to +4.54 | 5/12 |
| DCF (5y avg FCF) / price | 1,233 | 80.5% | 12 | -0.61 | -0.27 | 0.606 | -4.05 to +3.19 | 6/12 |
| Mean of 5 fair-value ratios (at least 3) | 1,310 | 85.5% | 12 | -0.96 | -0.36 | 0.641 | -5.17 to +3.25 | 6/12 |
| 25th percentile of 5 fair-value ratios | 1,310 | 85.5% | 12 | -0.97 | -0.39 | 0.654 | -4.72 to +2.91 | 6/12 |
| DCF (current FCF, 5y + terminal, r 9.5%) / price | 1,200 | 78.3% | 12 | -1.37 | -0.46 | 0.678 | -5.75 to +3.49 | 6/12 |
| Median of 5 fair-value ratios (at least 3) | 1,310 | 85.5% | 12 | -1.91 | -0.71 | 0.761 | -6.12 to +2.49 | 4/12 |
| Residual income (5y avg ROE) / price | 1,301 | 84.9% | 12 | -2.05 | -0.72 | 0.765 | -6.14 to +2.67 | 4/12 |

All p values are above 0.20. No method is reliable.

## 5. What failed and was fixed

- Weighted scores used pooled ranks across all years. They now use
  **within-year** ranks, and `--check` asserts this.
- The PIT benchmark used only method-eligible rows; it now uses the full pilot
  average for each year. Without this, EPV results shifted by about 0.7-0.8
  points.
- The PIT run uses 2 workers because 4 workers hit memory limits
  (`BrokenProcessPool`). The full log is in `backtest_pit_run.log`.
- `fv_backtest.py --panels` was rerun after the rank fix; all panel rows are
  rebuilt. PIT rows were unchanged by the rank fix and were rerun cleanly.
- Self-check covers the Graham condition algebra, within-year rank behavior,
  benchmark arithmetic and saved hand rows.

## Limits

- Panels are not pure point-in-time. Restatements can leak into prior years.
  The PIT pilot uses filed dates but is only 148 tickers.
- Survivorship: the panels use current index members/historical panel rows from
  the frozen project data; the PIT pilot uses today's tickers with saved facts.
- Costs are a simple 10 bp a side on turnover. No taxes, borrow costs, market
  impact or capacity limits.
- One-year holding period only; a single macro history (2010-2025). Results
  depend on a few years and a handful of names in the smallest baskets.
- 43 tests per panel are correlated; Bonferroni is conservative but shows that
  none is individually strong enough.
