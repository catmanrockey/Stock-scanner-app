# Survival, solvency, dilution and forensic gates on the 2010-2025 panels

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank, buy-zone test, report, panel or app file was changed.

Files:
- `scratch/buyzone_survival_panel.py`
- `scratch/buyzone_survival_results.json`
- `reports/buyzone_research/survival_gates_panel.md`

## Short answer

None of the pre-specified survival, dilution, cash-burn or accrual gates beats the frozen mix consistently in large caps, mid-caps and small caps.

- **Altman Z < 1.8 as a hard block is not supported.** It lowers the large-cap mean spread from +2.95 to +2.01 points and the compounded spread from +2.40 to +1.50. In mid-caps the mean is slightly higher (+0.29 against +0.04) but compounded spread and worst year are worse. In small caps it is worse on every return measure and loses 2011 to the 8-name floor. Altman Z < 3.0 is worse still.
- **Sloan accruals > 0.10 is almost never triggered in these panels.** Only about 1-2% of rows have accruals above 10%, so the gate leaves results close to the baseline and gives no consistent gain.
- **Cash burn plus negative earnings is not supported.** In large caps it cuts mean and compounded spread, lowers the hit rate and gives a positive down-capture ratio (the basket falls when the benchmark falls instead of rising). Results in mid and small caps are flat to mixed depending on missing-data handling.
- **Dilution above 3% is mixed.** It is close to the baseline in large caps, nominally stronger in mid-caps (+1.85 mean, +1.00 compounded spread against +0.04 and -0.40), and flat in small caps. The mid-cap result is not statistically strong (p 0.238), has a worse worst year (-18.9% against -15.1%), and falls to +0.74 mean / +0.10 compounded when missing `shares_chg` is allowed to pass. Much of the apparent mid-cap gain is the missing-data filter, not just the 3% issuance rule.
- **ROIC <= 0 is not a useful hard block.** It leaves large-cap mean close to the baseline but makes the worst year and down capture worse, and it is weaker in mid and small caps.
- **The combined survival gate is mixed, not a free improvement.** In large caps it raises mean from +2.95 to +3.43 and compounded spread from +2.40 to +2.80, but raises the worst-year loss from -3.8% to -5.6%, worsens down capture from -0.40 to +0.59, and shifts the edge almost entirely into the second half (+4.20 against +1.94 baseline; first half +1.42 against +2.97). It also cuts the basket from 48.9 to 32.9 names. In mid-caps the compounded spread is worse; in small caps it is roughly flat and the worst year is worse. Allowing missing gate fields does not make it consistently better.
- **No p-value is below 0.05** before multiple-testing correction. The best large-cap p-value is 0.062 for the missing-allowed ROIC gate, and its mean gain is small (+3.17 against +2.95). These are exploratory comparisons on 14-16 years, not proof of a new rule.

The evidence does not support adding any of these as a hard buy-zone gate. The only result that might justify a narrow out-of-sample test is mid-cap dilution, and that test must separate the 3% issuance rule from the 10.1% missing-share-count filter.

## Data and method

### Panels

Loaded with `tools/method_search.load`, the same cleaning as `panel_analysis.md`: drop rows without a forward return, set extreme `bm`, `ey` and `sy` values to missing, and clip the stated bands.

| Universe | File | Rows | Names | Years |
|---|---|---:|---:|---|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 |

### Baseline

- Frozen mix: **book/market + gross profit/assets + accruals + Ohlson O**, equal weight.
- Signals are percentile-ranked **inside each year** across all panel rows.
- Top fifth of eligible names, equal weight, held for one year.
- Cost: 10 bp a side. The first year is a full build, so it pays a full round trip.
- A year is skipped when the top fifth has fewer than **8 names**.
- Benchmark: average forward return of the eligible names in the same year, matching `panel_analysis.md` and `tools/custom_backtest.py`.
- The gate is applied **before** the yearly top-fifth selection, so it changes the eligible pool. The frozen score itself is not recomputed after the gate; this matches the baseline convention in `panel_analysis.md`.

For the small panel, the full 2011-2025 baseline has 15 years. Most gates reduce 2011 eligible names from 41 to 37-39, so the top fifth becomes 7 names and the year is skipped. Those gates are therefore tested on 14 years. On the same 2012-2025 window the baseline is: mean -1.39, compounded spread -1.70, hit rate 42.9%, worst year -5.4%, down capture 0.38, first/second half -2.02/-1.54, p 0.752. Comparisons for 14-year small-cap rows should use this baseline, not the 15-year row.

### Columns, units and missing data

The panel signs and scales were checked before running.

| Column | Meaning / sign | Missing large | Missing mid | Missing small |
|---|---|---:|---:|---:|
| `altman` | Altman Z score; higher is safer; clipped [-50, 50] | 22.0% | 24.3% | 31.8% |
| `accruals` | Accrual ratio; lower is better; clipped [-1, 1] | 0.1% | 0.0% | 0.3% |
| `fcf_a` | Free cash flow / assets, fraction; clipped [-1, 1] | 13.0% | 13.8% | 13.0% |
| `ey` | Earnings yield, percent; clipped [-200, 200] | 15.6% | 4.8% | 4.9% |
| `roa` | Return on assets, percent | 0.0% | 0.0% | 0.0% |
| `shares_chg` | Share-count change, fraction; clipped [-0.9, 1.0] | 0.0% | 10.1% | 0.7% |
| `roic` | Return on invested capital, fraction; clipped [-2, 2] | 16.2% | 5.7% | 3.8% |

`accruals` has a negative median in all three panels (-3.5% large, -3.7% mid, -3.1% small), so the >0.10 threshold is a high-accrual outlier test, not a median split. `ey` and `roa` are in percent; `fcf_a`, `shares_chg`, `roic` and `accruals` are fractions.

### Gate definitions

**Primary gates** are fail-closed: the needed field(s) must be present and must not fail the gate. A missing required field means the name is not eligible.

1. **Altman Z < 1.8 block**: require `altman >= 1.8`.
2. **Sloan accruals > 0.10 block**: require `accruals <= 0.10`.
3. **Cash burn + negative earnings**: block `fcf_a < 0` AND `ey < 0`; both fields must be present.
4. **Dilution**: block `shares_chg > 0.03`.
5. **ROIC <= 0 block**: require `roic > 0`.
6. **Combined survival gate (strict)**: exclude if Altman < 1.8 OR accruals > 0.10 OR (`fcf_a < 0` AND `ey < 0`) OR `shares_chg > 0.03` OR `roic <= 0`. All five fields must be present.
7. **Combined survival gate (missing allowed)**: same exclusions, but a missing field does not block. This is a methodology sensitivity, not the primary gate.

**Fixed threshold sensitivities** (same fail-closed convention): Altman Z < 3.0, accruals > 0.06, accruals > 0.15, dilution `shares_chg > 0.02`; cash burn with negative ROA (`fcf_a < 0` AND `roa < 0`); and missing-allowed variants of each individual primary gate.

These thresholds were fixed before running. No threshold was tuned after seeing results. This is not a search for the best threshold.

### Reading the tables

- **Fill%**: frozen-score fill is unchanged by the gates: 57.8% large, 62.3% mid, 53.8% small.
- **Pass all / scored %**: share of all panel rows that pass the gate / share of rows with a non-missing frozen score that pass the gate. Baseline is 100 / 100.
- **AvgN**: average eligible names per testable year. **Hold**: average names held after the top-fifth cut.
- **Mean**: mean yearly spread after cost, in points, against the average eligible name. **Comp**: compounded spread against eligible names, points a year.
- **Hit%**: share of years the basket beat the eligible average after cost.
- **Worst**: worst-year basket return after cost, with year in parentheses. This is not an intra-year drawdown; the panel has only one return per year.
- **Down**: average basket return divided by the average eligible return in years when the eligible average fell. Lower is better; a negative number means the basket rose while the benchmark fell.
- **1st / 2nd**: compounded spreads in 2010-2017 and 2018-2025 (or the available halves for mid/small).
- **p**: one-sided normal p-value on the yearly spreads, not corrected for multiple testing.

## Large caps

| Condition | Yrs | Pass all / scored % | AvgN | Hold | Mean | Comp | Hit% | Worst | Down | 1st / 2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 16 | 100.0 / 100.0 | 246.7 | 48.9 | +2.95 | +2.40 | 56.2 | -3.8 (2021) | -0.40 | +2.97 / +1.94 | 0.086 |
| Altman Z < 1.8 block | 16 | 59.1 / 81.2 | 200.3 | 39.6 | +2.01 | +1.50 | 43.8 | -6.2 (2021) | -0.10 | +1.99 / +0.98 | 0.173 |
| Sloan accruals > 0.10 block | 16 | 98.8 / 98.6 | 243.3 | 48.4 | +3.04 | +2.50 | 62.5 | -4.1 (2021) | -0.38 | +3.10 / +1.96 | 0.080 |
| Cash burn + negative earnings | 16 | 74.0 / 85.6 | 211.1 | 41.8 | +2.36 | +2.00 | 50.0 | -3.6 (2021) | 0.41 | +1.37 / +2.57 | 0.132 |
| Cash burn + negative ROA (sensitivity) | 16 | 85.3 / 94.0 | 232.0 | 46.0 | +2.59 | +2.10 | 62.5 | -3.3 (2021) | 0.35 | +1.87 / +2.39 | 0.108 |
| Dilution shares_chg > 3% block | 16 | 93.2 / 94.6 | 233.4 | 46.2 | +3.00 | +2.50 | 62.5 | -2.2 (2021) | -0.56 | +2.96 / +2.03 | 0.088 |
| Dilution shares_chg > 2% (sensitivity) | 16 | 92.7 / 93.9 | 231.8 | 45.9 | +3.10 | +2.60 | 62.5 | -2.2 (2021) | -0.59 | +2.72 / +2.44 | 0.096 |
| ROIC <= 0 block | 16 | 80.7 / 87.2 | 215.0 | 42.4 | +2.91 | +2.50 | 56.2 | -6.4 (2021) | 0.76 | +2.53 / +2.53 | 0.077 |
| Combined survival gate (strict) | 16 | 48.6 / 67.4 | 166.3 | 32.9 | +3.43 | +2.80 | 56.2 | -5.6 (2021) | 0.59 | +1.42 / +4.20 | 0.091 |
| Combined survival gate (missing allowed) | 16 | 74.6 / 79.0 | 195.0 | 38.6 | +3.10 | +2.40 | 56.2 | -6.8 (2021) | 0.72 | +3.10 / +1.78 | 0.091 |
| Altman Z < 3.0 block (sensitivity) | 16 | 41.2 / 59.0 | 145.6 | 28.8 | +1.14 | +0.70 | 56.2 | -12.1 (2021) | 0.97 | +3.10 / -1.57 | 0.246 |
| Sloan accruals > 0.06 block (sensitivity) | 16 | 97.9 / 97.7 | 241.1 | 47.9 | +3.12 | +2.60 | 62.5 | -4.1 (2021) | -0.38 | +3.08 / +2.19 | 0.071 |
| Sloan accruals > 0.15 block (sensitivity) | 16 | 99.4 / 99.4 | 245.1 | 48.8 | +2.90 | +2.40 | 56.2 | -3.8 (2021) | -0.41 | +2.95 / +1.85 | 0.089 |
| Altman Z < 1.8 block (missing allowed) | 16 | 81.2 / 85.1 | 210.0 | 41.6 | +1.91 | +1.40 | 43.8 | -5.4 (2021) | -0.24 | +2.48 / +0.39 | 0.171 |
| Sloan accruals > 0.10 block (missing allowed) | 16 | 98.9 / 98.6 | 243.3 | 48.4 | +3.04 | +2.50 | 62.5 | -4.1 (2021) | -0.38 | +3.10 / +1.96 | 0.080 |
| Cash burn + negative earnings (missing allowed) | 16 | 98.9 / 99.0 | 244.3 | 48.6 | +2.82 | +2.40 | 62.5 | -3.7 (2021) | 0.41 | +2.97 / +1.91 | 0.068 |
| Dilution shares_chg > 3% (missing allowed) | 16 | 93.2 / 94.6 | 233.4 | 46.2 | +3.00 | +2.50 | 62.5 | -2.2 (2021) | -0.56 | +2.96 / +2.03 | 0.088 |
| ROIC <= 0 block (missing allowed) | 16 | 96.9 / 97.0 | 239.3 | 47.4 | +3.17 | +2.70 | 62.5 | -6.1 (2021) | 0.68 | +3.68 / +1.72 | 0.062 |

Large-cap reading:

- Altman Z < 1.8 is the clearest failure: lower mean, lower compounded spread, lower hit rate, worse worst year and worse down capture. Allowing missing Altman values does not rescue it (+1.91 mean).
- Sloan accruals barely changes the result because the exclusion is rare.
- Cash burn and ROIC gates do not improve returns; both worsen the worst-year loss and down capture.
- Dilution >3% is close to neutral-to-slightly-better on return and worst-year loss (-2.2% against -3.8%), but the change is small, the p-value is not better than baseline (0.088 against 0.086), and the edge does not show up in the first half (+2.96 against +2.97).
- The combined gate has the highest mean (+3.43) but its edge is concentrated in 2018-2025 (+4.20 against +1.94) while the first half is much weaker (+1.42 against +2.97), the worst year is worse, and the basket is one-third smaller. This is not consistent evidence for a hard gate.

## Mid caps

| Condition | Yrs | Pass all / scored % | AvgN | Hold | Mean | Comp | Hit% | Worst | Down | 1st / 2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 14 | 100.0 / 100.0 | 120.2 | 23.6 | +0.04 | -0.40 | 42.9 | -15.1 (2021) | 0.99 | -1.40 / +0.31 | 0.493 |
| Altman Z < 1.8 block | 14 | 60.4 / 85.8 | 103.1 | 20.2 | +0.29 | -0.50 | 42.9 | -21.7 (2021) | 1.09 | -1.46 / +0.22 | 0.458 |
| Sloan accruals > 0.10 block | 14 | 98.4 / 97.9 | 117.7 | 23.2 | -0.03 | -0.50 | 50.0 | -14.3 (2021) | 0.93 | -1.65 / +0.41 | 0.504 |
| Cash burn + negative earnings | 14 | 81.4 / 94.8 | 114.0 | 22.4 | -0.04 | -0.60 | 42.9 | -15.7 (2021) | 0.84 | -1.38 / -0.01 | 0.506 |
| Cash burn + negative ROA (sensitivity) | 14 | 83.7 / 94.8 | 114.0 | 22.3 | -0.13 | -0.70 | 42.9 | -15.7 (2021) | 0.86 | -1.68 / +0.04 | 0.520 |
| Dilution shares_chg > 3% block | 14 | 79.2 / 83.1 | 99.9 | 19.6 | +1.85 | +1.00 | 42.9 | -18.9 (2021) | 1.06 | +0.86 / +1.12 | 0.238 |
| Dilution shares_chg > 2% (sensitivity) | 14 | 76.0 / 80.2 | 96.4 | 18.9 | +2.18 | +1.30 | 42.9 | -17.8 (2021) | 1.01 | +0.40 / +1.93 | 0.215 |
| ROIC <= 0 block | 14 | 87.9 / 91.6 | 110.1 | 21.8 | -0.18 | -0.80 | 35.7 | -18.1 (2021) | 1.20 | -1.21 / -0.47 | 0.528 |
| Combined survival gate (strict) | 14 | 45.6 / 66.1 | 79.4 | 15.5 | +0.71 | -0.70 | 42.9 | -20.2 (2021) | 1.11 | -0.95 / -0.57 | 0.423 |
| Combined survival gate (missing allowed) | 14 | 72.2 / 76.9 | 92.5 | 18.2 | +0.17 | -0.80 | 42.9 | -19.4 (2021) | 1.17 | -1.52 / -0.20 | 0.477 |
| Altman Z < 3.0 block (sensitivity) | 14 | 41.7 / 59.7 | 71.8 | 14.0 | -1.25 | -2.30 | 42.9 | -21.0 (2015) | 1.19 | -3.16 / -1.73 | 0.640 |
| Sloan accruals > 0.06 block (sensitivity) | 14 | 97.1 / 96.6 | 116.1 | 22.9 | +0.08 | -0.40 | 50.0 | -14.3 (2021) | 0.93 | -1.37 / +0.36 | 0.487 |
| Sloan accruals > 0.15 block (sensitivity) | 14 | 99.3 / 99.0 | 119.1 | 23.4 | +0.27 | -0.20 | 42.9 | -15.1 (2021) | 0.97 | -1.27 / +0.60 | 0.456 |
| Altman Z < 1.8 block (missing allowed) | 14 | 84.7 / 88.0 | 105.8 | 20.9 | +0.55 | -0.20 | 42.9 | -21.1 (2021) | 1.07 | -0.89 / +0.31 | 0.420 |
| Sloan accruals > 0.10 block (missing allowed) | 14 | 98.4 / 97.9 | 117.7 | 23.2 | -0.03 | -0.50 | 50.0 | -14.3 (2021) | 0.93 | -1.65 / +0.41 | 0.504 |
| Cash burn + negative earnings (missing allowed) | 14 | 97.9 / 97.9 | 117.6 | 23.2 | +0.33 | -0.20 | 42.9 | -14.3 (2021) | 0.95 | -1.16 / +0.52 | 0.445 |
| Dilution shares_chg > 3% (missing allowed) | 14 | 89.3 / 92.0 | 110.6 | 21.6 | +0.74 | +0.10 | 42.9 | -14.6 (2021) | 0.97 | -1.15 / +0.98 | 0.379 |
| ROIC <= 0 block (missing allowed) | 14 | 93.6 / 92.9 | 111.7 | 21.9 | -0.25 | -0.90 | 35.7 | -18.1 (2021) | 1.19 | -1.78 / -0.19 | 0.540 |

Mid-cap reading:

- The baseline is weak (mean +0.04, compounded -0.40), so absolute comparisons need care. The baseline's own p-value is 0.493.
- Altman Z < 1.8 raises the mean slightly but does not improve the compounded spread, hit rate or worst year. Altman Z < 3.0 is strongly negative.
- Dilution is the only gate with a visibly higher mean (+1.85) and compounded spread (+1.00). However, it is not significant (p 0.238), the worst year is worse (-18.9% against -15.1%), and the missing-allowed variant falls to +0.74 mean / +0.10 compounded. In mid-caps `shares_chg` is missing for 10.1% of all rows, and the strict gate blocks missing values. The apparent gain is therefore partly a missing-data effect.
- The combined strict gate raises the mean (+0.71 against +0.04) but lowers the compounded spread (-0.70 against -0.40) and worsens the worst year and down capture. It is not a consistent improvement.

## Small caps

The 2011-2025 baseline is shown first. The 2012-2025 row is the same 14-year window used by the gates that skip 2011.

| Condition | Yrs | Pass all / scored % | AvgN | Hold | Mean | Comp | Hit% | Worst | Down | 1st / 2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline (2011-2025) | 15 | 100.0 / 100.0 | 117.2 | 23.1 | -0.98 | -1.20 | 46.7 | -5.4 (2018) | 0.38 | -0.90 / -1.54 | 0.692 |
| Frozen mix baseline (2012-2025, same window) | 14 | 100.0 / 100.0 | 122.6 | 24.2 | -1.39 | -1.70 | 42.9 | -5.4 (2018) | 0.38 | -2.02 / -1.54 | 0.752 |
| Altman Z < 1.8 block | 14 | 55.3 / 87.1 | 106.8 | 20.9 | -1.04 | -2.00 | 35.7 | -9.1 (2021) | 1.05 | -0.40 / -3.07 | 0.683 |
| Sloan accruals > 0.10 block | 14 | 97.6 / 98.2 | 120.6 | 23.7 | -1.54 | -1.80 | 35.7 | -6.2 (2018) | 0.29 | -1.78 / -1.82 | 0.785 |
| Cash burn + negative earnings | 14 | 80.0 / 91.5 | 112.1 | 22.1 | -1.03 | -1.40 | 42.9 | -6.2 (2018) | 0.58 | -0.31 / -2.25 | 0.689 |
| Cash burn + negative ROA (sensitivity) | 14 | 83.1 / 91.6 | 112.4 | 22.1 | -0.74 | -1.20 | 42.9 | -6.2 (2018) | 0.47 | -0.08 / -2.09 | 0.639 |
| Dilution shares_chg > 3% block | 15 | 94.3 / 96.6 | 113.3 | 22.3 | -0.97 | -1.20 | 46.7 | -4.9 (2015) | 0.37 | -1.15 / -1.27 | 0.700 |
| Dilution shares_chg > 2% (sensitivity) | 15 | 92.9 / 95.1 | 111.5 | 21.9 | +0.02 | -0.40 | 53.3 | -6.5 (2019) | 0.54 | -0.70 / -0.18 | 0.495 |
| ROIC <= 0 block | 14 | 87.1 / 87.4 | 107.1 | 21.1 | -0.92 | -1.00 | 42.9 | -7.7 (2021) | 0.51 | -0.87 / -1.01 | 0.698 |
| Combined survival gate (strict) | 14 | 44.3 / 72.9 | 89.5 | 17.5 | -1.14 | -1.20 | 50.0 | -6.5 (2021) | 0.55 | +0.33 / -2.24 | 0.718 |
| Combined survival gate (missing allowed) | 14 | 76.2 / 77.3 | 94.7 | 18.6 | -1.37 | -1.80 | 57.1 | -11.2 (2024) | 0.74 | -0.45 / -2.78 | 0.753 |
| Altman Z < 3.0 block (sensitivity) | 14 | 41.7 / 68.4 | 83.8 | 16.3 | -2.09 | -2.60 | 42.9 | -8.8 (2024) | 0.72 | -0.78 / -3.95 | 0.824 |
| Sloan accruals > 0.06 block (sensitivity) | 14 | 95.9 / 96.4 | 118.4 | 23.4 | -1.58 | -1.80 | 42.9 | -6.6 (2018) | 0.28 | -1.71 / -1.85 | 0.784 |
| Sloan accruals > 0.15 block (sensitivity) | 15 | 98.5 / 99.1 | 116.2 | 22.9 | -0.87 | -1.10 | 46.7 | -6.2 (2018) | 0.38 | -0.57 / -1.65 | 0.674 |
| Altman Z < 1.8 block (missing allowed) | 14 | 87.1 / 88.1 | 107.9 | 21.1 | -0.47 | -1.60 | 35.7 | -9.1 (2021) | 0.94 | -0.59 / -2.25 | 0.576 |
| Sloan accruals > 0.10 block (missing allowed) | 14 | 98.0 / 98.2 | 120.6 | 23.7 | -1.54 | -1.80 | 35.7 | -6.2 (2018) | 0.29 | -1.78 / -1.82 | 0.785 |
| Cash burn + negative earnings (missing allowed) | 15 | 96.7 / 95.7 | 112.1 | 22.0 | -0.29 | -0.60 | 46.7 | -6.2 (2018) | 0.46 | +0.25 / -1.43 | 0.562 |
| Dilution shares_chg > 3% (missing allowed) | 15 | 95.0 / 97.0 | 113.7 | 22.4 | -0.78 | -1.00 | 46.7 | -4.9 (2015) | 0.36 | -1.12 / -0.90 | 0.668 |
| ROIC <= 0 block (missing allowed) | 14 | 90.9 / 88.2 | 107.9 | 21.2 | -1.43 | -1.50 | 35.7 | -7.7 (2021) | 0.36 | -1.19 / -1.72 | 0.810 |

Small-cap reading:

- The frozen mix is negative in small caps under yearly ranks, before and after the gates. No gate turns it into a reliable positive strategy.
- Altman Z < 1.8 is worse on compounded spread, hit rate, worst year and down capture than the 14-year baseline. Altman Z < 3.0 is worse again.
- Dilution >3% is essentially the same as the 15-year baseline (-0.97 against -0.98 mean, -1.20 against -1.20 compounded), with a slightly better worst year. The 2% sensitivity turns the mean slightly positive (+0.02) but the compounded spread is still -0.40 and the result is not significant (p 0.495). It is not robust enough to promote.
- The combined strict gate has a higher mean than the 14-year baseline (-1.14 against -1.39) but a worse worst year (-6.5% against -5.4%), worse down capture (0.55 against 0.38), and a second half of -2.24. It is not a clear improvement.

## Caveats

- **This is 2010-2025, not 20 years.** Large caps have 16 yearly observations; mid caps have 14; small caps have 14-15. The effective sample is tiny for annual spreads.
- **Multiple comparisons.** Eighteen conditions are run on each of three universes. The p-values are one-sided normal values on yearly spreads and are not corrected for multiple testing. No p is below 0.05. Treat any single "better" cell as exploratory.
- **Missing data is a treatment, not a nuisance.** The strict gates require fields that are missing for 0-32% of rows. The missing-allowed sensitivities often move results by as much as the gate itself, especially mid-cap dilution and small-cap cash burn. A gate can select on data availability rather than on the intended risk signal.
- **The panels do not hold all the research metrics.** They have Altman Z, accruals, FCF/assets, earnings yield, ROA, share-count change and ROIC. They do not hold current ratio, interest coverage, net debt/EBITDA, debt/equity, Beneish M-score, stock-based compensation/OCF, bank capital ratios, or insurance combined ratios. Those ideas were not tested here and should not be described as tested.
- **No intra-year path.** `Worst` and `Down` are yearly proxies, not peak-to-trough drawdowns. A risk gate that helps inside a year could be missed.
- **The benchmark changes with the gate.** `Mean` and `Comp` are against the average eligible name, matching the existing panel method. A gate can improve its spread simply by removing weak names from the eligible pool. This is why pass rate, holdings and the baseline comparison are shown.
- **No rule is promoted.** The frozen formula and buy-zone rule remain unchanged. The correct next step for any candidate is a pre-registered out-of-sample test on point-in-time data or forward record, not another threshold search on this panel.

## Conclusion

Keep the frozen mix unchanged. Do not add Altman Z, Sloan accruals, cash burn, dilution or ROIC as hard buy-zone gates on the basis of this panel. The combined survival gate is not a consistent improvement either: it helps large-cap mean returns mainly in 2018-2025 while worsening drawdown proxies, and it does not hold in mid or small caps.

If one narrow follow-up is worth pre-registering, it is **mid-cap dilution above 3%**, with a deliberate test of whether the result survives when missing `shares_chg` is handled separately. That test should use a new sample, not more threshold tuning on 2012-2025.
