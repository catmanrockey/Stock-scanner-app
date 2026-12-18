# Advanced fair-value tests: ML, reverse DCF, ensembles and uncertainty

Date: 2026-12-18. Research only. No app score, weight, rank, buy-zone rule,
frozen report or 2010-2025 panel was changed. See `reports/decisions.md`.

Script: `scratch/fv_advanced.py`

```bash
.venv/bin/python scratch/fv_advanced.py --check
.venv/bin/python scratch/fv_advanced.py --all
```

## Bottom line

- **A regularized linear ML model did not beat an equal-weight value+quality
  rank rule out of sample.** On the large-cap panel (train 2010-2017, test
  2018-2025), the 23-signal ridge model earned **+2.26** points a year after
  costs (t 0.66, 5 of 8 years). Equal-weight 8 value+quality signals earned
  **+3.04** (t 1.32, 5 of 8 years). Walk-forward retraining turned ridge
  negative: **-1.68** points (2 of 8 years).
- **Reverse DCF shows what growth the price requires.** 767 of 1,243
  nonfinancial companies (61.7%) had positive latest FCFF and a solvable growth
  rate. Among those, median implied 10-year fade growth is **5.01%**;
  **34.4%** need more than 15%, **27.8%** more than 20%, **17.3%** more than
  30%, and **5.5%** more than 50%. 456 have non-positive FCFF, 9 need above
  100%, 7 fall below -50% and 4 have invalid EV. Realised 5-year revenue growth
  had a median of 5.69%; the correlation between implied and realised growth
  was only **0.171**.
- **No ensemble weighting beat equal weight reliably.** Precision weights made
  from training IC and variance scored **1.95** (fixed) and **1.57**
  (expanding) versus **3.04** for equal-weight 8 signals. In the point-in-time
  pilot, all seven methods had negative training IC in 2014-2018; the
  precision rule falls back to equal weights. On 2019-2025, equal-weight rank
  earned **+0.72** points (t 0.20, 3/7 years), median rank **+1.07** (t 0.28),
  conservative 25th-percentile rank **+0.79**, inverse-dispersion weight
  **+0.37** (t 0.09). Training-period equal weight was **-0.27**.
- **Method disagreement did not reliably predict lower returns or higher
  volatility.** In the pilot, dispersion had mean yearly rank IC **+0.003**
  with next-year return (t 0.09) and **+0.006** with volatility (t 0.27). The
  top-minus-bottom dispersion quintile was +2.40 points for return (t 0.39) and
  +0.79 for volatility (t 1.57). Only 2020-2025 volatility was positive
  (+1.38, t 2.08); 2014-2019 was +0.19 (t 0.26). On the larger panel, 8-signal
  dispersion had rank IC +0.020 with return (t 0.78) and high-minus-low
  +2.64 points (t 1.24). This is weak and unstable.

These are exploratory tests on saved data. They do not justify changing the
frozen score.

## 1. ML / ridge test

- Panels: `data/panel.csv` (6,824 rows, 664 names, 2010-2025), `panel_mid.csv`
  and `panel_sp600.csv` for robustness. Loading and clipping match
  `tools/method_search.py`.
- **Strict split:** train on years before 2018 (large 2010-2017, mid 2012-2017,
  small 2011-2017); test 2018-2025. No test-year return is used to select
  features, coefficients or penalty. Walk-forward retrains each year on earlier
  years only.
- Cheapest/top fifth equal weight, 1-year hold, 10 bp a side on changed names
  (20 bp round trip). Minimum 8 names per year.
- Bootstrap: 3,000 draws of yearly net spreads, seed 20261218.
- **Features:** all 23 signals in `tools/signals.py`, plus a missing-share
  column. Each signal is a within-year percentile rank; lower-is-better signals
  are flipped so higher = more attractive. Missing values = 0.5. Target =
  within-year percentile rank of next-year return. Standardize on training rows
  only.
- **Ridge penalty:** `alpha x n_train`, alpha in
  `[0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0]`, chosen by
  leave-one-year-out rank IC inside training years only. Intercept not
  penalized.

### Large-cap results, test 2018-2025

| Method | Avg holdings | Mean net spread (pts) | Compounded (pts) | Years beaten | Turnover | t | p one side | Rank IC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| EW rank: 4 value signals (missing 0.5) | 92.2 | +1.55 | +0.36 | 4/8 | 46% | 0.41 | 0.340 | 0.052 |
| EW rank: 8 value+quality signals (missing 0.5) | 92.2 | **+3.04** | +2.40 | 5/8 | 55% | 1.32 | 0.093 | 0.065 |
| Median rank: 8 value+quality signals | 92.2 | +1.93 | +1.38 | 4/8 | 55% | 0.96 | 0.169 | 0.065 |
| EW rank: all 23 signals | 92.2 | -2.08 | -1.48 | 4/8 | 56% | -0.67 | 0.749 | -0.001 |
| Value+quality weighted rank (50/50) | 92.2 | +3.04 | +2.40 | 5/8 | 55% | 1.32 | 0.093 | 0.065 |
| Value-tilted rank (75/25) | 92.2 | +2.04 | +0.95 | 4/8 | 48% | 0.57 | 0.285 | 0.064 |
| EW rank: 8 signals, complete cases only | 63.2 | +3.48 | +2.68 | 5/8 | 60% | 1.22 | 0.111 | 0.058 |
| Benchmark: App four-signal frozen mix | 53.6 | +2.93 | +2.05 | 4/8 | 49% | 0.73 | 0.233 | -0.016 |
| Precision-weighted rank: 8 signals (train IC/var) | 92.2 | +1.95 | +2.17 | 5/8 | 39% | 0.98 | 0.162 | 0.059 |
| Precision-weighted rank: 8 signals (expanding) | 92.2 | +1.57 | +1.96 | 5/8 | 38% | 0.65 | 0.258 | 0.052 |
| **Ridge ML: 23 signals + missing share (fixed train)** | 92.2 | **+2.26** | +1.42 | 5/8 | 68% | 0.66 | 0.256 | 0.058 |
| **Ridge ML: 23 signals + missing share (walk-forward)** | 92.2 | **-1.68** | -1.70 | 2/8 | 69% | -0.60 | 0.727 | -0.010 |
| Ridge ML: 4 value signals (fixed train) | 92.2 | +1.89 | +1.85 | 5/8 | 44% | 1.37 | 0.085 | 0.054 |
| Ridge ML: 8 value+quality signals (fixed train) | 92.2 | +1.38 | +0.71 | 3/8 | 45% | 0.67 | 0.252 | 0.045 |

The 50/50 value+quality weighted rank equals EW8 by construction (both groups
have four equal-weight signals). The 75/25 tilt is lower.

### Mid and small sensitivity (test 2018-2025)

| Panel | Method | Mean net spread (pts) | Years beaten | t | Rank IC |
|---|---|---:|---:|---:|---:|
| Mid | EW rank: 8 value+quality | +3.45 | 5/8 | 1.08 | 0.045 |
| Mid | Benchmark: frozen mix | +0.07 | 4/8 | 0.03 | -0.020 |
| Mid | Ridge 23 (fixed) | -2.75 | 5/8 | -0.68 | -0.031 |
| Mid | Ridge 23 (walk-forward) | -4.23 | 4/8 | -1.10 | -0.066 |
| Small | EW rank: 8 value+quality | -0.55 | 5/8 | -0.24 | 0.013 |
| Small | Benchmark: frozen mix | +0.27 | 4/8 | 0.10 | -0.019 |
| Small | Ridge 23 (fixed) | +2.90 | 6/8 | 0.80 | 0.032 |
| Small | Ridge 23 (walk-forward) | +6.51 | 6/8 | 1.93 | 0.054 |

The small-cap walk-forward row has t 1.93, but the same model is negative in
mid caps and fixed-train ridge is not positive in large caps. With six model
variants and three panels, one t near 2 is not evidence.

## 2. Reverse DCF

Method: solve 10-year fade growth at current enterprise value, using the stock
test's FCFF DCF (5-year explicit fade, terminal 2.5%), WACC from the stock
model, net debt subtracted. Growth is solved in [-50%, +100%]; values outside
that range are reported as status `above_100pct` or `below_-50pct`. No growth
is forced when FCFF is non-positive.

| Status | Firms |
|---|---:|
| Solved | 767 |
| Non-positive FCFF | 456 |
| Above 100% | 9 |
| Below -50% | 7 |
| Invalid EV | 4 |
| Total | 1,243 |

Solved growth distribution: median **5.01%**, 25th **-7.9%**, 75th
**21.7%**; >15% 34.4%, >20% 27.8%, >30% 17.3%, >50% 5.5%. Realised 5-year
revenue growth median 5.69%; implied-minus-realised gap median -0.13 points;
correlation **0.171**.

| Sector | n | Solved | Median implied g | % >15% |
|---|---:|---:|---:|---:|
| Basic Materials | 66 | 38 | 19.1% | 55.3% |
| Communication Services | 79 | 48 | 0.3% | 33.3% |
| Consumer Cyclical | 177 | 146 | 0.5% | 24.0% |
| Consumer Defensive | 94 | 58 | -7.3% | 13.8% |
| Energy | 54 | 34 | -1.5% | 14.7% |
| Healthcare | 233 | 115 | 1.7% | 29.6% |
| Industrials | 200 | 138 | 10.8% | 42.8% |
| Other | 61 | 36 | 0.9% | 27.8% |
| Technology | 235 | 140 | 14.1% | 47.9% |
| Utilities | 44 | 14 | 20.0% | 64.3% |

The validation file `advanced_reverse_dcf_validation.csv` checks that the
solver reproduces the saved DCF growth values (zero absolute difference on the
validated rows). It is an internal consistency check, not an external accuracy
test.

## 3. Ensemble and uncertainty checks

- **Precision weights** use training-period IC divided by IC variance, with
  zero weight for negative or non-positive inputs. On the large-cap panel:
  fixed-train +1.95 (t 0.98), expanding +1.57 (t 0.65), equal-weight 8 signals
  +3.04 (t 1.32). The precision self-check calls the same helper used in the
  run.
- **Pilot weighted ensembles (test 2019-2025):** EW +0.72 (t 0.20), median
  +1.07 (t 0.28), 25th percentile +0.79 (t 0.21), precision +0.72 (t 0.20),
  inverse-dispersion +0.37 (t 0.09). Training 2014-2018 EW was -0.27. All
  weights in `advanced_pilot_weights.csv` are equal (1/7) because every
  training IC was negative.
- **Disagreement:** pilot return IC +0.003, volatility IC +0.006; panel
  8-signal return IC +0.020. High-dispersion stocks did not lose; the result is
  weak and not stable across halves.

## 4. What failed and was fixed

- An industry merge in `fv_advanced.py` was broken after the stock universe
  changed. It now uses the industry column from `stock_methods.csv`, so sector
  results are populated (Basic Materials, Healthcare, Utilities, etc.).
- The precision-weight self-check did not call the real weighting helper and
  could pass a stale implementation. It now calls the production helper; all
  reported precision numbers come from that helper.
- Reverse DCF rows now use the new 1,243-firm stock universe; the old report
  used 1,262 firms. Validation is limited to solver consistency.
- `--check` verifies ridge split hygiene, precision helper identity, reverse
  DCF solver and status counts, and ensemble test-period arithmetic.

## Limits

- Saved panels are not pure point-in-time; the ML test can leak restatements.
- Test period is 2018-2025 only (8 years), one macro regime.
- Ridge features and penalty are chosen on the same 23 signals that were
  explored elsewhere; this is not a clean out-of-sample discovery test.
- Reverse DCF assumes a single-stage WACC and a 10-year fade. It is not a
  forecast; it only solves the growth implied by today's price.
- Sector medians depend on the sample and on 4-20% coverage gaps.
- Full results: `advanced_ridge_panel.csv`, `advanced_precision_weights.csv`,
  `advanced_reverse_dcf.csv`, `advanced_reverse_dcf_sector.csv`,
  `advanced_ensemble.csv`, `advanced_disagreement.csv`,
  `advanced_panel_uncertainty.csv`, `advanced_pit_uncertainty.csv`.
