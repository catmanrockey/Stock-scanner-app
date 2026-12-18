# Advanced fair-value tests: ML, reverse DCF, ensembles and uncertainty

Date: 2026-12-18. Research only. This file changes no app score, weight, rank,
buy-zone rule, frozen report or 2010-2025 panel. See `reports/decisions.md`.

Script: `scratch/fv_advanced.py`

Run:

```bash
.venv/bin/python scratch/fv_advanced.py --check
.venv/bin/python scratch/fv_advanced.py --all
```

## Bottom line

- **A simple regularized linear ML model did not beat an equal-weight
  value+quality rank rule out of sample.** On the large-cap panel, trained on
  2010-2017 and tested on 2018-2025, the 23-signal ridge model earned
  **+2.26** points a year after costs (t 0.66, 5 of 8 years). The simple
  equal-weight rank of 8 value+quality signals earned **+3.04** points
  (t 1.32, 5 of 8 years). Retraining year by year (walk-forward) turned the
  ridge result negative: **-1.68** points (2 of 8 years). The ML model added
  turnover and complexity without a reliable gain.
- **Reverse DCF shows how much growth the market price requires.** Only 770 of
  1,262 nonfinancial companies (61.0%) had positive latest unlevered free cash
  flow (FCFF) and a solvable growth rate. Among those 770, the median implied
  10-year fade growth is **5.2%**. **34.7%** require more than 15% growth,
  **28.3%** more than 20%, **17.5%** more than 30% and **5.7%** more than 50%.
  Nine more need growth above 100% (or a much smaller FCFF base) and 471 have
  non-positive free cash flow. The median realised 5-year revenue growth was
  5.7%; the median implied-minus-realised gap was +0.2 points, and the
  correlation between implied and realised growth was only **0.16**.
- **No ensemble weighting beat equal weight reliably.** Precision weights made
  from training-period IC and variance scored **1.95** (fixed) and **1.57**
  (expanding) versus **3.04** for equal-weight 8 signals. In the point-in-time
  pilot, all seven methods had negative training IC in 2014-2018, so the
  precision-weighted rule fell back to equal weights. Tested on 2019-2025,
  equal-weight rank earned **+0.72** points (t 0.20, 3 of 7 years), median
  rank **+1.07** (t 0.28), inverse-dispersion weighting **+0.37** (t 0.09).
  None is statistically meaningful.
- **Method disagreement did not reliably predict lower future returns or
  higher volatility.** In the pilot, dispersion across methods had a mean
  yearly rank IC of **+0.003** with next-year return (t 0.09) and **+0.006**
  with next-year volatility (t 0.27). The top-vs-bottom dispersion quintile
  spread was +2.40 points for return (t 0.39) and +0.79 points for volatility
  (t 1.57). Only the 2020-2025 volatility split looked positive (+1.38, t 2.08);
  the 2014-2019 split was +0.19 (t 0.26). On the larger panel, dispersion of
  8 signal ranks had a rank IC of +0.020 with next-year return (t 0.78), and
  high-dispersion stocks earned +2.64 points more than low-dispersion stocks
  (t 1.24). That is not evidence of lower returns; it is weak and not stable.

These are exploratory tests on saved data. They do not prove a new method or
justify changing the frozen scoring rule.

## 1. ML / ridge test on the 2010-2025 panels

### Data and test rule

- Panel: `data/panel.csv` (6,824 company-years, 664 names, 2010-2025), plus
  `data/panel_mid.csv` and `data/panel_sp600.csv` for robustness.
- Loading and clipping: same as `tools/method_search.py` (`ms.load`), including
  its winsorization and drop of non-finite forward returns.
- **Strict split:** train on 2010-2017 (large cap; 2012-2017 mid; 2011-2017
  small), test on 2018-2025. No test-year return is used to fit coefficients,
  choose the penalty or compute weights.
- **Walk-forward:** for each test year, retrain on all earlier years only, and
  choose the penalty inside those earlier years.
- **Top fifth** equal-weight basket, held one year, changed names charged
  10 bp a side (20 bp round trip). Spread is basket return minus the average
  member return. Minimum 8 names per year.
- Bootstrap: 3,000 draws of the yearly net spreads, seed 20261218.
- The simple benchmark "App four-signal frozen mix" is the existing frozen
  rule (book/market + gross profit/assets + accruals + low Ohlson O). Its
  coverage is lower (58.2% on the test years).

### Features

All 23 signals in `tools/signals.py` (value, quality, momentum, safety, accrual
and investment signals), plus a missing-share column. Each signal is converted
to a percentile rank **within its year**; lower-is-better signals are flipped,
so higher always means more attractive. Missing values are set to 0.5. The
target is the within-year percentile rank of next-year return, so extreme
returns do not dominate the fit. Features are standardized on training rows
only inside the model.

Ridge penalty: `alpha * n_train`, chosen from
`[0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]` by
leave-one-year-out rank IC inside the training years only. The intercept is
not penalized.

### Large-cap results, test 2018-2025

`mean net spread` is the average yearly basket-minus-average-member spread
after costs, in percentage points. `compounded` is the compounded net spread
in points. `rank IC` is the mean yearly Spearman rank correlation between
score and next-year return.

| Method | Avg holdings | Mean net spread (pts) | Compounded (pts) | Years beaten | Turnover | t | p one side | 90% bootstrap CI | Rank IC |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| **EW rank: 4 value signals** (B/M, EBIT/EV, FCF/assets, shareholder yield; missing 0.5) | 92.2 | +1.55 | +0.36 | 4/8 | 46% | 0.41 | 0.340 | -3.75 to +7.57 | 0.052 |
| **EW rank: 8 value+quality signals** (missing 0.5) | 92.2 | **+3.04** | +2.40 | 5/8 | 55% | 1.32 | 0.093 | -0.30 to +6.80 | 0.065 |
| Median rank: 8 value+quality signals (missing 0.5) | 92.2 | +1.93 | +1.38 | 4/8 | 55% | 0.96 | 0.169 | -1.00 to +5.04 | 0.065 |
| EW rank: all 23 signals (missing 0.5) | 92.2 | -2.08 | -1.48 | 4/8 | 56% | -0.67 | 0.749 | -7.12 to +2.50 | -0.001 |
| Value+quality weighted rank (50/50) | 92.2 | +3.04 | +2.40 | 5/8 | 55% | 1.32 | 0.093 | -0.30 to +6.80 | 0.065 |
| Value-tilted rank (75/25 value/quality) | 92.2 | +2.04 | +0.95 | 4/8 | 48% | 0.57 | 0.285 | -3.06 to +7.81 | 0.064 |
| EW rank: 8 signals, complete cases only | 63.2 | +3.48 | +2.68 | 5/8 | 60% | 1.22 | 0.111 | -0.75 to +8.05 | 0.058 |
| Benchmark: App four-signal frozen mix | 53.6 | +2.93 | +2.05 | 4/8 | 49% | 0.73 | 0.233 | -2.48 to +9.74 | -0.017 |
| Precision-weighted rank: 8 signals (train IC/var) | 92.2 | +1.95 | +2.17 | 5/8 | 39% | 0.98 | 0.162 | -1.11 to +4.96 | 0.059 |
| Precision-weighted rank: 8 signals (expanding IC/var) | 92.2 | +1.57 | +1.96 | 5/8 | 38% | 0.65 | 0.258 | -2.16 to +5.51 | 0.052 |
| **Ridge ML: 23 signals + missing share (fixed train)** | 92.2 | **+2.26** | +1.42 | 5/8 | 68% | 0.66 | 0.256 | -3.12 to +7.73 | 0.058 |
| **Ridge ML: 23 signals + missing share (walk-forward)** | 92.2 | **-1.68** | -1.70 | 2/8 | 69% | -0.60 | 0.727 | -6.06 to +2.53 | -0.010 |
| Ridge ML: 4 value signals (fixed train) | 92.2 | +1.89 | +1.85 | 5/8 | 44% | 1.37 | 0.085 | -0.35 to +3.93 | 0.054 |
| Ridge ML: 8 value+quality signals (fixed train) | 92.2 | +1.38 | +0.71 | 3/8 | 45% | 0.67 | 0.252 | -1.65 to +4.60 | 0.045 |

The 50/50 value+quality weighted rank is identical to EW8 by construction
(both groups contain 4 equal-weight signals). The 75/25 value tilt is lower.

### Feature-set and small-cap/mid-cap sensitivity

Test 2018-2025, same rule. `ridge23` uses all 23 signals; `ridge4` uses the four
value signals; `ridge8` uses the eight value+quality signals.

| Panel | Method | Mean net spread (pts) | Years beaten | t | Rank IC |
|---|---|---:|---:|---:|---:|
| Mid | EW rank: 8 value+quality | +3.45 | 5/8 | 1.08 | 0.045 |
| Mid | Benchmark: App frozen mix | +0.07 | 4/8 | 0.03 | -0.020 |
| Mid | Ridge 23 (fixed) | -2.75 | 5/8 | -0.68 | -0.031 |
| Mid | Ridge 23 (walk-forward) | -4.23 | 4/8 | -1.10 | -0.066 |
| Mid | Ridge 4 (fixed) | +0.22 | 4/8 | 0.07 | 0.017 |
| Mid | Ridge 8 (fixed) | +2.45 | 6/8 | 1.01 | 0.014 |
| Small | EW rank: 8 value+quality | -0.55 | 5/8 | -0.24 | 0.013 |
| Small | Benchmark: App frozen mix | +0.27 | 4/8 | 0.10 | -0.019 |
| Small | Ridge 23 (fixed) | +2.90 | 6/8 | 0.80 | 0.032 |
| Small | Ridge 23 (walk-forward) | +6.51 | 6/8 | 1.93 | 0.054 |
| Small | Ridge 4 (fixed) | -0.73 | 3/8 | -0.34 | -0.006 |
| Small | Ridge 8 (fixed) | -0.37 | 4/8 | -0.14 | -0.010 |

The small-cap walk-forward ridge row is the only positive ML row with a
t-stat near 2. It is not enough: the same model is negative in mid-caps, small
fixed-split is only +2.90 with t 0.80, the small-cap panel has only 414 names
and 8 test years, and this is one of many variants tested.

### Why the ridge result is weak

- **The penalty wanted almost no shrinkage in the fixed split.** The best
  training-year cross-validation rank IC was **-0.0064** at alpha 0.0001 for
  the 23-signal model. A negative internal score means the training years did
  not find a stable linear ranking rule. Walk-forward chose different penalties
  in different years: 0.0001, 0.003, 0.1, 0.03, 0.01, 0.03, 0.0003, 0.001.
- **Using all 23 signals hurt.** Equal-weight all-23 rank earned -2.08 points;
  adding momentum and other signals diluted the value+quality signal. Ridge
  coefficients were noisy and collinear. The largest positive training
  coefficients were `mom12_1` and `vol`; the largest negative coefficients
  were `mom` and `max_ret`. Those signs are unstable and should not be read as
  economic rules.
- **Turnover rose** from 55% for EW8 to 68-69% for the 23-signal ridge model,
  so costs were higher for no gain.
- **The panel is not point-in-time and has only 16 years.** It contains
  restatement leakage and only 8 training years in the fixed split.

### Precision weights on the large panel

Weights are `max(mean yearly rank IC, 0) / max(variance of yearly IC, 0.0025)`,
normalized to sum to one, estimated on 2010-2017 only.

| Signal | Mean IC (train) | IC variance | Weight |
|---|---:|---:|---:|
| book/market | -0.0307 | 0.0224 | 0.000 |
| earnings yield | +0.0338 | 0.0133 | 0.105 |
| free cash flow/assets | +0.0438 | 0.0117 | 0.155 |
| shareholder yield | +0.0305 | 0.0219 | 0.058 |
| ROIC | +0.0329 | 0.0029 | 0.478 |
| accruals | +0.0062 | 0.0284 | 0.009 |
| Piotroski | -0.0206 | 0.0044 | 0.000 |
| low net operating assets | +0.0715 | 0.0152 | 0.195 |

The rule put almost half the weight on ROIC because its training IC was
steady. Out of sample that was worse than equal weights (+1.95 versus +3.04).
The expanding version, which re-estimated weights each year, was worse still
(+1.57). Precision weighting is not a free improvement: a signal that was
steady in 2010-2017 may not stay steady.

## 2. Reverse DCF / implied growth

### Formula

For each of the 1,262 nonfinancial, non-REIT companies in
`stock_methods.csv`, solve for the growth `g` that makes this 10-year fade DCF
equal to the current enterprise value:

- FCFF0 = latest operating cash flow minus capex plus after-tax interest
  (`fcf_use`); variant uses the 5-year average FCFF (`fcf_avg`). The after-tax
  interest add-back converts the after-interest equity cash flow into an
  unlevered enterprise cash flow so it matches WACC and enterprise value.
- Growth fades linearly from `g` in year 1 to **2.5%** in year 10.
- After year 10, FCFF grows at 2.5% forever.
- Discount rate = WACC from the sibling stock report (CAPM cost of equity,
  after-tax cost of debt; fixed 5% ERP).
- Target EV = price x shares + net debt.
- Search range: **-50% to +100%**. If EV at -50% is already above the target,
  status is `below_-50pct`; if EV at +100% is still below the target, status is
  `above_100pct`.
- 80-step bisection. No growth is forced to be positive.

### Coverage and distribution

| Status (latest FCFF) | Companies | Share |
|---|---:|---:|
| Solved within -50% to +100% | 770 | 61.0% |
| Non-positive latest FCFF | 471 | 37.3% |
| Requires growth above 100% | 9 | 0.7% |
| Requires growth below -50% | 7 | 0.6% |
| Invalid enterprise value | 5 | 0.4% |

For the 770 solved with latest FCFF:

| Statistic | Implied growth |
|---|---:|
| 5th percentile | -22.4% |
| 25th percentile | -7.5% |
| Median | **5.2%** |
| 75th percentile | 21.8% |
| 95th percentile | 51.4% |
| Share above 15% | 34.7% |
| Share above 20% | 28.3% |
| Share above 30% | 17.5% |
| Share above 50% | 5.7% |

Realised 5-year revenue growth (clipped -5% to +15% by the sibling report):
median **5.7%**. Median implied-minus-realised gap: **+0.2 points**. Correlation
between implied and realised growth: **0.16** (weak).

Using the 5-year average FCF instead: 752 solved, median **7.9%**, 25th
percentile -6.1%, 75th percentile 25.5%, **39.9%** above 15%.

### By sector

Only solved rows enter the growth statistics. Low solved coverage means the
median is selected; read Utilities and Basic Materials with extra care.

| Sector | n | Solved | Solved % | Median implied g | 25th | 75th | Share >15% | Share >30% | Median realised g | Median gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Industrials | 200 | 138 | 69.0% | 10.8 | 0.2 | 21.5 | 42.8% | 13.8% | 6.8% | +5.1 |
| Healthcare | 233 | 115 | 49.4% | 2.2 | -8.9 | 21.6 | 30.4% | 14.8% | 5.9% | -2.1 |
| Technology | 235 | 139 | 59.1% | 14.3 | 0.2 | 36.8 | 48.9% | 30.9% | 8.5% | +6.8 |
| Basic Materials | 66 | 38 | 57.6% | 19.1 | 4.6 | 33.6 | 55.3% | 28.9% | 2.3% | +13.5 |
| Other | 80 | 43 | 53.8% | 2.6 | -8.4 | 11.9 | 23.3% | 14.0% | 2.9% | +0.3 |
| Utilities | 44 | 14 | 31.8% | 20.0 | 7.6 | 37.5 | 64.3% | 35.7% | 6.7% | +12.5 |
| Consumer Defensive | 94 | 58 | 61.7% | -5.6 | -15.8 | 7.7 | 15.5% | 8.6% | 3.2% | -10.6 |
| Consumer Cyclical | 177 | 144 | 81.4% | 0.8 | -8.7 | 14.6 | 24.3% | 11.1% | 5.6% | -2.0 |
| Communication Services | 79 | 47 | 59.5% | -0.4 | -13.9 | 25.6 | 34.0% | 23.4% | 3.0% | -4.8 |
| Energy | 54 | 34 | 63.0% | -1.5 | -11.3 | 4.7 | 14.7% | 5.9% | 10.3% | -11.1 |

Utilities have only 14 solved names out of 44: 29 have non-positive FCF and one
has invalid enterprise value. The 20.0% median for those 14 is not a
utility-sector average.

### Example companies

`fcf_yield_ev` = latest FCFF / target EV. `scan FV/price` is the app's saved
Fair Value divided by price (for context only).

| Ticker | Price | WACC | FCFF yield | Realised rev growth | Implied g (latest FCFF) | Implied g (5y avg FCFF) | Scan FV/price |
|---|---:|---:|---:|---:|---:|---:|---:|
| BBY | $92.92 | 10.25% | 6.9% | -5.0% | **4.9%** | 3.3% | 1.30 |
| MCK | $1,050.44 | 6.0% | 4.8% | 11.2% | -5.0% | -1.3% | 1.06 |
| KO | $93.38 | 5.8% | 1.5% | 5.5% | 19.9% | 11.8% | 0.60 |
| AAPL | $324.67 | 10.1% | 2.9% | 5.0% | 26.7% | 32.0% | 0.69 |
| CAT | $539.50 | 11.4% | 3.3% | 7.3% | 28.2% | 29.3% | 0.81 |
| WMT | $120.49 | 9.6% | 1.7% | 5.6% | 39.1% | 42.6% | 0.26 |
| NVDA | $119.91 | 16.4% | 3.4% | 15.0% | 43.0% | 71.7% | 1.36 |
| COST | $1,013.67 | 8.8% | 2.2% | 7.5% | 28.7% | 37.1% | 0.79 |
| MSFT | $424.21 | 10.1% | 2.2% | 13.7% | 33.6% | 33.6% | 0.95 |
| AMZN | $247.89 | 11.9% | 0.4% | 11.1% | 98.5% | 96.2% | 0.94 |

Read this as an expectations check, not an overvaluation verdict. A low FCF
yield or a temporarily depressed FCF gives a high implied growth even for a
good business. A mature low-growth business with a high FCF yield can have a
negative or low implied growth. Both are information about what the price
assumes.

## 3. Ensemble weightings

### Panel test (large caps, train 2010-2017, test 2018-2025)

- EW rank is the equal-weight average of within-year percentile ranks.
- Median rank takes the middle rank of the 8 value+quality signals.
- Precision weighting uses training IC/variance (section 1 table).
- Value+quality weighting puts 50/50 or 75/25 weight on the four value and four
  quality signals.

Results are in the large-cap table above. Key comparison:

| Rule | Mean net spread (pts) | t | Rank IC |
|---|---:|---:|---:|
| Equal-weight rank, 8 value+quality | **+3.04** | 1.32 | 0.065 |
| Median rank, 8 signals | +1.93 | 0.96 | 0.065 |
| Value-tilted 75/25 | +2.04 | 0.57 | 0.064 |
| Precision-weighted (train IC/var) | +1.95 | 0.98 | 0.059 |
| Precision-weighted (expanding) | +1.57 | 0.65 | 0.052 |
| Ridge ML, 23 signals (fixed) | +2.26 | 0.66 | 0.058 |

Equal weight was at least as good as every more complex weighting in this
test. None of the differences is statistically reliable.

### Point-in-time pilot (train 2014-2018, test 2019-2025)

Methods: Graham Number, Greenwald EPV (5y average margin), Greenwald EPV
(trough margin), DCF current FCF, DCF 5y average FCF, residual income, 12x EBIT.
Each method's value/price ratio is ranked within its year; rows need at least
3 available methods. `train 2014-2018` is shown to show how unstable the
training signal was.

| Period | Rule | Obs | Avg holdings | Mean net spread (pts) | Years beaten | Turnover | t | Rank IC |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Train 2014-2018 | EW rank of 7 methods | 524 | 20.6 | -0.27 | 3/5 | 52% | -0.08 | -0.097 |
| Test 2019-2025 | EW rank | 857 | 24.0 | +0.72 | 3/7 | 44% | 0.20 | 0.065 |
| Test 2019-2025 | Median rank | 857 | 24.0 | +1.07 | 4/7 | 41% | 0.28 | 0.054 |
| Test 2019-2025 | Conservative 25th-percentile rank | 857 | 24.0 | +0.79 | 4/7 | 45% | 0.21 | 0.075 |
| Test 2019-2025 | Precision-weighted (train IC/var) | 857 | 24.0 | +0.72 | 3/7 | 44% | 0.20 | 0.065 |
| Test 2019-2025 | Inverse-dispersion weighted (1/var log ratio) | 857 | 24.0 | +0.37 | 3/7 | 42% | 0.09 | 0.064 |
| All 2014-2025 (descriptive) | EW rank | 1,381 | 22.6 | +0.31 | 6/12 | 43% | 0.13 | -0.003 |

All seven method ratios had **negative** training IC in 2014-2018, so the
precision weights were all zero and the rule fell back to equal weights. That
is why its test row is identical to EW. Inverse-dispersion weights use
`1 / variance(log ratio)` from the training years, normalized to sum to one
(Graham 0.170, DCF 0.152, 12x EBIT 0.149, DCF 5y 0.144, residual income 0.164,
EPV 0.127, EPV trough 0.093). It did not improve the test spread.

## 4. Method disagreement / uncertainty

### Pilot: dispersion of 7 fair-value methods

Dispersion is the standard deviation of `log(method value / price)` across
available methods, requiring at least 3 methods. Higher dispersion means the
methods disagree more. Forward volatility is annualized standard deviation of
daily split-adjusted returns over the year after each July cutoff, from saved
price files; all 1,532 pilot rows have it. Mean forward volatility is 30.4%
(median 27.6%).

`Quintile high-minus-low` is the mean difference between stocks in the top and
bottom fifth of dispersion, averaged over years. `Beta (control)` is the
average within-year regression coefficient of rank(next-year target) on
rank(dispersion), controlling for rank(median log value/price).

| Period | Target | Obs | Mean rank IC | IC t | Quintile high-low (pts) | Quintile t | Beta (control) | Beta t |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| All 2014-2025 | Next-year return | 1,381 | +0.003 | 0.09 | +2.40 | 0.39 | +0.008 | 0.22 |
| All 2014-2025 | Forward volatility | 1,381 | +0.006 | 0.27 | +0.79 | 1.57 | +0.017 | 0.78 |
| 2014-2019 | Next-year return | 652 | 0.000 | -0.01 | -0.30 | -0.07 | -0.008 | -0.21 |
| 2014-2019 | Forward volatility | 652 | -0.013 | -0.34 | +0.19 | 0.26 | -0.011 | -0.28 |
| 2020-2025 | Next-year return | 729 | +0.006 | 0.11 | +5.10 | 0.42 | +0.023 | 0.39 |
| 2020-2025 | Forward volatility | 729 | +0.025 | 1.22 | +1.38 | 2.08 | +0.044 | 2.83 |

There is no stable evidence that disagreement predicts lower returns. There is
a mild link to higher volatility in the 2020-2025 half only; the first half is
near zero, and the full-period t is 1.57.

### Panel: dispersion across 8 signal ranks

Dispersion is the standard deviation of the 8 directional rank signals
(book/market, earnings yield, FCF/assets, shareholder yield, ROIC, accruals,
Piotroski, low net operating assets), requiring at least 4 available signals.
Target is next-year return.

| Period | Obs | Mean rank IC | IC t | High-minus-low quintile (pts) | Quintile t |
|---|---:|---:|---:|---:|---:|
| All 2010-2025 | 6,788 | +0.020 | 0.78 | +2.64 | 1.24 |
| 2010-2017 | 3,085 | +0.008 | 0.20 | +0.51 | 0.17 |
| 2018-2025 | 3,703 | +0.032 | 0.86 | +4.76 | 1.55 |

If anything, high disagreement was followed by slightly **higher** returns,
not lower, and the result is weak. This may be a risk premium or a proxy for
distressed/cheap names; this test cannot separate those explanations.

## 5. Hand checks and validation

The script supports `--check`. It passes all checks.

1. **Ridge:** on `X = [[0,0],[1,0],[0,1],[1,1],[2,1]]`,
   `y = 2 + 3*x1 - x2`: alpha 0 reproduces the exact linear fit, and the
   standardized coefficient divided by training standard deviation equals 3
   and -1. Positive alpha shrinks both coefficients.
2. **Reverse DCF:** with FCF 100, WACC 10%, terminal growth 2.5% and a chosen
   growth of 5%, the 10-year fade DCF EV is computed; feeding that EV back as
   the target returns 5.00% (error < 0.0001).
3. **BBY hand check:** price $92.92 x 208,672,334 shares = $19.39bn; net debt
   -$562m gives target EV $18.83bn. Latest FCFF is $1,294m and WACC is 10.25%.
   Solving gives 4.87% implied fade growth (5y average FCFF gives 3.30%).
   At the historical growth input (-5% clipped), the sibling report's 10-year
   fade DCF value is $62.89/share; the market price implies more growth than that.
4. **Dispersion:** the population standard deviation of `log([1, 2, 4])` is
   `log(2) * sqrt(2/3)`, which the script reproduces exactly.
5. **Reconstruction check:** for 727 solved rows with a saved positive
   `fv_dcf_fcf10_fade`, solving back to the saved DCF value returns the saved
   growth input with median absolute difference 4e-17 (maximum 2e-16). The 632
   overlapping rows with the sibling `implied_growth_10y` column match with
   median absolute difference 0.0. The earlier column only searched -20% to
   +40%; this test widens the range to -50% to +100%, which is why more rows
   solve.

## 6. Limitations

1. **The panel is not point-in-time.** The existing panel can include
   restatements and missing delisted names. All panel results keep the same
   caveat as `reports/decisions.md` and `tests_backtest.md`.
2. **Only a short training window.** The fixed split trains on 8 years of
   annual cross-sections (about 3,100 rows). That is tiny for ML. Published
   large-sample ML valuation results use millions of observations and nonlinear
   tree models; this test uses a simple linear ridge model because only numpy
   and pandas are installed. It does not test GBM, random forests or neural
   networks.
3. **Ridge is not a fair-value theory.** It fits the rank of next-year return
   from factor signals, not future cash flows. It inherits every weakness of
   the panel: no sector, no WACC, no normalised margins, no FCF yield. Its
   coefficients are not economically stable.
4. **Multiple testing.** The large-panel test adds 14 rows; mid/small add 13
   each; pilot adds 7; uncertainty adds 12. The reported p-values are
   uncorrected. None of the main results would survive a strict correction;
   the small-cap walk-forward ridge row should be treated as a coincidence
   until forward-tested.
5. **Reverse DCF is only as good as the FCFF and WACC.** It uses latest annual
   FCFF (operating cash flow minus capex plus after-tax interest), not TTM; a
   working-capital swing or one-off capex moves the result. WACC is a CAPM
   estimate with a fixed 5% ERP and a noisy beta. Terminal growth is fixed at
   2.5%. Non-positive-FCFF companies have no implied growth; that is 37.3% of
   the nonfinancial sample. Sector medians only use solved firms, so
   Utilities' 14 solved names are not a representative sample.
6. **Reverse DCF statuses are not ratings.** "Above 100%" means the price
   needs extreme growth on this FCF base, or the FCF base is temporarily
   depressed; it does not prove overvaluation. "Below -50%" can mean high
   current FCF or a shrinking business; it does not prove cheapness.
7. **Pilot ensemble and uncertainty tests are small.** 148 tickers, 1,532 rows,
   1,381 with at least 3 methods, 7 test years for the ensemble, and 1,381
   rows for dispersion. Top-fifth baskets hold about 20-25 names. Ten bp a side
   is optimistic for some small names. Forward volatility uses saved prices
   for current names, so survivor bias applies.
8. **Dispersion is not a clean uncertainty measure.** Methods are correlated
   and share inputs; dispersion can reflect sector, size, negative FCF or
   accounting quirks rather than true value uncertainty. This test does not
   prove that disagreement has no use for position sizing; it only tests
   whether it predicts one-year return or volatility in this sample.
9. **No frozen rule changed.** This is evidence for the research file, not a
   recommendation to change the app's score, fair value or buy zone.

## 7. Files

- `scratch/fv_advanced.py` — script; supports `--check` and `--all`.
- `reports/fair_value_research/advanced_ridge_panel.csv` — all panel
  baselines and ridge results (large, mid, small).
- `reports/fair_value_research/advanced_ridge_coefficients.csv` — fixed-train
  23-signal ridge coefficients.
- `reports/fair_value_research/advanced_ridge_alphas.csv` — walk-forward
  penalty choices and internal CV rank IC.
- `reports/fair_value_research/advanced_precision_weights.csv` — precision
  weights by panel.
- `reports/fair_value_research/advanced_reverse_dcf.csv` — per-company
  reverse DCF inputs, implied growth and status.
- `reports/fair_value_research/advanced_reverse_dcf_sector.csv` — sector
  summary.
- `reports/fair_value_research/advanced_reverse_dcf_validation.csv` —
  reconstruction check from saved DCF values.
- `reports/fair_value_research/advanced_ensemble.csv` — pilot ensemble test.
- `reports/fair_value_research/advanced_pilot_weights.csv` — pilot method
  precision and inverse-dispersion weights.
- `reports/fair_value_research/advanced_pit_uncertainty.csv` — pilot rows
  with dispersion and forward volatility.
- `reports/fair_value_research/advanced_panel_uncertainty.csv` — panel rows
  with 8-signal dispersion.
- `reports/fair_value_research/advanced_disagreement.csv` — uncertainty tests.
