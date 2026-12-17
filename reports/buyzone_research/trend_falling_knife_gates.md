# Falling-knife and trend gate tests

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank, buy-zone
test, report, panel or app file was changed.

Files:
- `scratch/buyzone_trend_gates.py`
- `reports/buyzone_research/trend_falling_knife_gates.md`

## Short answer

1. **A simple `12-1 momentum < -20%` block does not help.** In the large-cap
   panel it lowers the frozen mix's mean spread from **+2.95** to **-0.32**
   points a year and turns the second half (2018-2025) from **+1.94** to
   **-2.18**. In mid-caps it is **-0.86** against **+0.04**. In small caps it is
   less negative than the baseline (**-0.41** against **-0.98**) but still
   negative, and its worst year is much worse (**-11.39%** against **-5.44%**).

2. **Adding a fundamental deterioration proxy does not make the momentum block
   a reliable gate.** The combined `momentum < -20% AND accruals > 10%` block is
   slightly better than the large-cap baseline (**+3.14** mean, **+2.70**
   compounded, p 0.069), but it blocks only about 1.5% of rows and is worse in
   mid-caps (**-0.23** against **+0.04**) and small caps (**-1.47** against
   **-0.98**). The negative-FCF, `ROIC <= 0` and negative-earnings-yield blocks
   all land below the large-cap baseline and do not help in mid or small caps.
   No gate beats the frozen baseline in all three universes.

3. **In the price histories, excluding low-momentum names is also not supported.**
   The rule `12-1 momentum >= -20%` gives a November-cohort winsorised mean
   excess return of **-2.0%** a year, below the all-observation baseline of
   **-1.4%** (t -3.43 against -3.12). It removes about 20% of November
   observations.

4. **The deep-drawdown recovery rule remains the only positive price condition.**
   `drawdown >= 30% AND price above the 200-day average` gives **+12.1%**
   winsorised mean excess a year (t 2.12), **12 of 16** positive November years,
   and **+11.7%** (t 2.02) after dropping sub-$1 names. Adding
   `momentum >= -20%` raises the average to **+21.9%** but leaves only **66**
   November observations across **14** years, lowers the t-stat to **1.83**,
   and is inconsistent by period (**-10.1%** in 2010-2014, **+56.4%** in
   2015-2019). That is too small and too outlier-sensitive to trust.

5. **Excluding the two "knife" conditions does not improve average returns.**
   Excluding prices more than 30% below the 200-day average gives **-1.7%**
   winsorised mean excess against **-1.4%** for all observations. Excluding
   prices more than 30% below the 52-week high gives **-2.1%**. The excluded
   groups themselves have positive winsorised means (**+6.1%** and **+2.3%**),
   but both have negative medians (**-5.8%** and **-5.5%**) and very wide
   dispersion. This is not evidence for buying them either.

6. **The exact pasted "EPS revisions turn negative or gross margin contracts
   for two 10-Qs" rule could not be tested.** The saved panels have no analyst EPS
   estimates/revisions and no quarterly gross-margin history. The tests here use
   the available annual proxies: accruals, FCF/assets, ROIC, earnings yield and
   ROA.

## Data and method

### A. Fundamental panels

The three saved panels were loaded with `tools/method_search.load`, the same
cleaning as `reports/buyzone_research/panel_analysis.md`.

| Universe | File | Rows | Names | Years |
|---|---|---:|---:|---|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 |

Baseline and scoring:
- The frozen mix is `book/market + gross profit/assets + accruals + Ohlson O`,
  equal weight. Each signal is percentile-ranked inside each year. Missing any
  component drops the row, never scores it as zero.
- The basket is the top fifth of eligible names, equal weight, held for one
  year, with **10 bp a side** and an **8-name floor**.
- A gate is applied **before** the top-fifth ranking. A name missing any input
  required by that gate fails closed and is not eligible.
- `Mean` and `Comp` are the mean yearly and compounded spread after cost against
  the average **eligible** name in the same year. `MeanAll` is the spread
  against all panel members. `Worst` is the worst-year basket return after cost.
  `Down cap` is the average basket return divided by the average eligible return
  in years when the eligible average fell; lower is better. `1st/2nd` are the
  compounded spreads in 2010-2017 and 2018-2025 (mid starts 2012, small 2011).
- `p` is the one-sided normal p on the yearly spreads, matching the existing
  panel analysis. It is not corrected for multiple testing.
- `Input fill` is the share of rows with the gate's required inputs. `Gate pass`
  is the share of all rows that pass after missing inputs fail closed. The frozen
  score itself is filled for 57.8% (large), 62.3% (mid) and 53.8% (small) of
  rows; that fill is constant across the conditions in each panel.
- `ey` is in percent; negative `ey` means negative earnings. `mom12_1` is a
  decimal return, so `-0.20` is -20%.

The panels have one forward return per company-year and no intra-year path.
`Worst` and `Down cap` are drawdown proxies, not true peak-to-trough drawdowns.

### B. Price history

The monthly price panel comes from `scratch/buyzone_price.build_panel()`, the
same loader as `reports/buyzone_research/price_history.md` and
`market_regimes.md`:

- 1,738 tickers loaded, 1,737 with a forward return.
- 267,296 month-end rows from 2010-01-29 to 2025-11-28; 265,260 rows with a
  one-year forward return; 191 months.
- 16 non-overlapping November cohorts, 2010-2025, 22,381 November observations.
- The forward return is the close 12 months later divided by the month-end close,
  minus 1. Excess return subtracts the equal-weight average of all names in the
  same month. Returns and excess returns are winsorised at their pooled 1st and
  99th percentiles (forward return bounds -62.8% to +185.6%; excess bounds
  -89.9% to +149.6%).
- Features use only data up to the month-end close: `mom12_1` is the close 21
  trading days earlier divided by the close 252 days earlier minus 1; `dd52` is
  the close divided by the 252-day high minus 1; `px_vs_200` is the close divided
  by the 200-day average minus 1.
- The main table uses the **November cohort**: one observation per ticker per
  year, so the 12-month windows do not overlap. `Mean excess (w)` is the mean of
  the 16 yearly cohort winsorised means. `Positive years` counts years with a
  positive cohort mean. `t` is the t-statistic across the yearly cohort means.
  The pooled all-month count is shown only as context because those windows
  overlap.
- The sub-$1 check drops observations with a close below $1. Only 534 month-end
  rows (0.2%) are removed, so the difference is small.

Pre-specified price conditions (no threshold search):
1. All observations.
2. `12-1 momentum >= -20%` (exclude names below -20%).
3. `drawdown >= 30% AND above 200-day`.
4. `drawdown >= 30% AND above 200-day AND momentum >= -20%`.
5. Not below 70% of the 200-day average (`px_vs_200 > -30%`).
6. Below 70% of the 200-day average (`px_vs_200 <= -30%`), shown as the excluded
   "knife" group.
7. Not below 70% of the 52-week high (`dd52 > -30%`).
8. Below 70% of the 52-week high (`dd52 <= -30%`), shown as the excluded "knife"
   group.

## Part A: Panel results

Baseline reference:
- Large: frozen mix baseline mean **+2.95**, compounded **+2.40**, hit 56.2%,
  worst year **-3.77% (2021)**, down capture **-0.40**, p 0.086.
- Mid: mean **+0.04**, compounded **-0.40**, hit 42.9%, worst **-15.10% (2021)**,
  down capture **0.99**, p 0.493.
- Small: mean **-0.98**, compounded **-1.20**, hit 46.7%, worst **-5.44% (2018)**,
  down capture **0.38**, p 0.692.

### Large caps

| Condition | Input fill% | Gate pass% | Yrs | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down cap | 1st / 2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline (all rows) | — | 100.0 | 16 | 246.7 | 48.9 | +2.95 | +3.56 | +2.40 | 56.2 | -3.77 (2021) | -0.40 | +2.97 / +1.94 | 1.37 | 0.086 |
| Frozen mix, same gate-input sample | 73.4 | 73.4 | 16 | 210.0 | 41.6 | +2.75 | +2.87 | +2.30 | 50.0 | -3.65 (2021) | +0.42 | +1.56 / +2.98 | 1.20 | 0.115 |
| 12-1 momentum < -20% block | 98.7 | 89.4 | 16 | 219.8 | 43.5 | **-0.32** | -0.69 | **-0.40** | 43.8 | -4.63 (2021) | -0.41 | +1.49 / **-2.18** | -0.23 | 0.591 |
| Momentum < -20% AND accruals > 10% block | 98.5 | 98.5 | 16 | 242.8 | 48.2 | **+3.14** | +3.74 | **+2.70** | 56.2 | -3.77 (2021) | +0.42 | +3.19 / +2.15 | 1.48 | 0.069 |
| Momentum < -20% AND negative FCF/assets block | 85.8 | 84.7 | 16 | 229.3 | 45.6 | +2.62 | +2.58 | +2.20 | 56.2 | -3.67 (2021) | +0.40 | +2.27 / +2.07 | 1.34 | 0.091 |
| Momentum < -20% AND ROIC <= 0 block | 82.9 | 82.3 | 16 | 218.1 | 43.1 | +2.36 | +2.66 | +2.10 | 56.2 | -3.78 (2021) | +0.45 | +2.36 / +1.75 | 1.25 | 0.105 |
| Momentum < -20% AND negative earnings yield block | 83.5 | 82.9 | 16 | 218.8 | 43.2 | +2.39 | +2.70 | +2.10 | 56.2 | -3.59 (2021) | +0.43 | +2.39 / +1.78 | 1.27 | 0.102 |
| Momentum < -20% AND ROA < 0 block (sensitivity) | 98.7 | 97.7 | 16 | 240.6 | 47.9 | +2.42 | +2.79 | +2.00 | 56.2 | -3.77 (2021) | +0.42 | +3.07 / +1.06 | 1.29 | 0.099 |

Large-cap reading:
- The pure momentum block removes about 9% of rows with momentum data and cuts
  the mean spread by more than three points. Its second half is negative.
- The accruals combination is the only row above the baseline, but `accruals >
  0.10` is a very rare condition: it blocks roughly 1.5% of rows in total and
  cannot explain a robust edge. Its p-value is still 0.069.
- The negative-FCF, ROIC and earnings-yield gates have positive mean spreads
  only because the frozen mix still works on the remaining pool; all are below
  the baseline and none clears p 0.05.

### Mid caps

| Condition | Input fill% | Gate pass% | Yrs | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down cap | 1st / 2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline (all rows) | — | 100.0 | 14 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40 / +0.31 | 0.02 | 0.493 |
| Frozen mix, same gate-input sample | 82.0 | 82.0 | 14 | 114.9 | 22.6 | -0.48 | +0.79 | -1.00 | 42.9 | -16.26 (2021) | 0.88 | -1.22 / -0.77 | -0.18 | 0.570 |
| 12-1 momentum < -20% block | 99.7 | 84.1 | 14 | 100.0 | 19.7 | -0.86 | -0.70 | -0.90 | 42.9 | -13.65 (2021) | 0.84 | -0.98 / -0.89 | -0.46 | 0.678 |
| Momentum < -20% AND accruals > 10% block | 99.7 | 99.4 | 14 | 119.2 | 23.4 | -0.23 | +0.78 | -0.70 | 42.9 | -15.10 (2021) | 0.97 | -1.63 / 0.00 | -0.09 | 0.536 |
| Momentum < -20% AND negative FCF/assets block | 85.9 | 83.7 | 14 | 114.8 | 22.5 | +0.37 | +1.45 | -0.20 | 42.9 | -16.26 (2021) | 0.82 | -1.91 / +1.12 | 0.15 | 0.442 |
| Momentum < -20% AND ROIC <= 0 block | 94.1 | 92.4 | 14 | 116.1 | 22.8 | +0.17 | +1.07 | -0.30 | 35.7 | -15.10 (2021) | 1.06 | -0.84 / +0.09 | 0.07 | 0.472 |
| Momentum < -20% AND negative earnings yield block | 95.0 | 93.3 | 14 | 117.1 | 23.0 | +0.18 | +0.94 | -0.30 | 42.9 | -15.10 (2021) | 1.05 | -0.36 / -0.19 | 0.07 | 0.470 |
| Momentum < -20% AND ROA < 0 block (sensitivity) | 99.7 | 97.4 | 14 | 116.9 | 22.9 | +0.15 | +0.91 | -0.40 | 35.7 | -15.10 (2021) | 1.05 | -2.02 / +0.70 | 0.06 | 0.476 |

Mid-cap reading:
- Every condition is economically flat and statistically indistinguishable from
  zero (all p >= 0.44). The negative-FCF gate has the best mean, +0.37 against
  +0.04, but its compounded spread is still negative and its worst year is
  slightly worse (-16.26% against -15.10%).
- The pure momentum block is worse than the baseline and reduces eligible names
  by 20%.

### Small caps

| Condition | Input fill% | Gate pass% | Yrs | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down cap | 1st / 2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline (all rows) | — | 100.0 | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90 / -1.54 | -0.50 | 0.692 |
| Frozen mix, same gate-input sample | 80.2 | 80.2 | 14 | 116.2 | 22.8 | -1.31 | +1.53 | -1.80 | 42.9 | -6.16 (2018) | 0.39 | -1.26 / -2.17 | -0.60 | 0.725 |
| 12-1 momentum < -20% block | 97.6 | 81.4 | 14 | 99.6 | 19.5 | -0.41 | -0.52 | -1.10 | 57.1 | -11.39 (2024) | -0.23 | -1.97 / -0.39 | -0.16 | 0.565 |
| Momentum < -20% AND accruals > 10% block | 97.3 | 97.0 | 14 | 121.9 | 24.1 | -1.47 | +1.72 | -1.80 | 42.9 | -5.44 (2018) | 0.30 | -1.96 / -1.63 | -0.72 | 0.764 |
| Momentum < -20% AND negative FCF/assets block | 84.7 | 81.5 | 14 | 112.9 | 22.3 | -0.77 | +1.71 | -1.20 | 42.9 | -6.16 (2018) | 0.09 | -0.70 / -1.56 | -0.36 | 0.639 |
| Momentum < -20% AND ROIC <= 0 block | 93.9 | 91.5 | 14 | 117.1 | 23.0 | -1.10 | +0.31 | -1.40 | 35.7 | -6.17 (2018) | 0.29 | -1.36 / -1.35 | -0.61 | 0.728 |
| Momentum < -20% AND negative earnings yield block | 93.0 | 90.6 | 14 | 117.4 | 23.1 | -1.54 | -0.10 | -1.80 | 35.7 | -6.17 (2018) | 0.54 | -1.68 / -1.90 | -0.88 | 0.811 |
| Momentum < -20% AND ROA < 0 block (sensitivity) | 97.6 | 94.0 | 14 | 116.5 | 22.9 | -1.80 | -0.57 | -1.90 | 28.6 | -6.17 (2018) | 0.28 | -1.44 / -2.30 | -1.13 | 0.870 |

Small-cap reading:
- All conditions have negative mean and compounded spreads. The pure momentum
  block is the least negative on mean (-0.41 against -0.98), but its worst year
  is more than twice as bad (-11.39% against -5.44%) and its first half is much
  worse (-1.97 against -0.90). It is not an improvement.
- The combined gates remove 6-18% of rows and make the mean and compounded
  spread worse. The small-cap frozen baseline is already negative after cost.

## Part B: Price-history results

### Full price sample, 2010-2025 (November cohorts)

Pooled monthly context: 265,260 month-end rows with a forward return, 1,737
tickers, 191 months. The table below uses only the non-overlapping November
observations.

| Rule | Nov N | Nov tickers | Nov years | Mean excess (w) | Raw mean excess | Median excess | Positive years | t (w) | t (raw) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All observations | 22,381 | 1,731 | 16 | **-1.4%** | +0.0% | -4.8% | 1/16 | -3.12 | 1.21 |
| 12-1 momentum >= -20% (exclude below -20%) | 17,899 | 1,698 | 16 | **-2.0%** | -1.3% | -4.8% | 2/16 | -3.43 | -3.11 |
| Drawdown >= 30% AND above 200-day | 385 | 330 | 16 | **+12.1%** | +18.5% | -3.0% | **12/16** | 2.12 | 3.12 |
| Drawdown >= 30% AND above 200-day AND momentum >= -20% | 66 | 52 | 14 | **+21.9%** | +53.4% | -10.3% | 9/14 | 1.83 | 2.09 |
| Not below 70% of 200-day (exclude knife) | 21,510 | 1,714 | 16 | -1.7% | -0.8% | -4.8% | 3/16 | -3.07 | -2.27 |
| Below 70% of 200-day (knife condition) | 546 | 373 | 16 | +6.1% | +35.8% | -5.8% | 10/16 | 1.44 | 2.87 |
| Not below 70% of 52-week high (exclude knife) | 18,858 | 1,703 | 16 | -2.1% | -1.5% | -4.8% | 4/16 | -3.28 | -3.09 |
| Below 70% of 52-week high (knife condition) | 3,110 | 1,180 | 16 | +2.3% | +8.7% | -5.5% | 10/16 | 1.26 | 3.16 |

Full-sample reading:
- The baseline winsorised mean excess is negative even though the raw mean excess
  is about zero. The equal-weight average is pulled up by the right tail; the
  median is -4.8%. A rule is useful only if it is above the baseline in the same
  period.
- The momentum exclusion filter is below the baseline and has a worse t-stat.
- The deep-drawdown recovery rule is above the baseline, positive in 12 of 16
  years, and survives the winsorised check. Its median is still -3.0%: the mean
  is carried by a minority of large winners. The t-stat of 2.12 is below the
  project's `t > 3` hurdle for a new factor.
- The knife conditions have positive winsorised means but negative medians and
  much larger raw means. Their t-stats are weak after winsorising (1.44 and 1.26),
  and the raw t-stats (2.87 and 3.16) depend on outliers. Excluding these names
  from a broad basket lowers the mean return in this sample.

### Sub-$1 robustness (price >= $1)

| Rule | Nov N | Nov tickers | Nov years | Mean excess (w) | Raw mean excess | Median excess | Positive years | t (w) | t (raw) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All observations | 22,335 | 1,731 | 16 | -1.5% | -0.2% | -4.8% | 0/16 | -3.25 | -2.21 |
| 12-1 momentum >= -20% (exclude below -20%) | 17,877 | 1,698 | 16 | -2.1% | -1.3% | -4.8% | 2/16 | -3.52 | -3.24 |
| Drawdown >= 30% AND above 200-day | 382 | 329 | 16 | +11.7% | +18.1% | -3.1% | 12/16 | 2.02 | 3.00 |
| Drawdown >= 30% AND above 200-day AND momentum >= -20% | 64 | 52 | 14 | +19.9% | +51.4% | -11.4% | 8/14 | 1.61 | 1.98 |
| Not below 70% of 200-day (exclude knife) | 21,479 | 1,714 | 16 | -1.7% | -0.9% | -4.8% | 3/16 | -3.16 | -2.45 |
| Below 70% of 200-day (knife condition) | 531 | 368 | 16 | +9.0% | +39.6% | -6.1% | 10/16 | 1.43 | 2.00 |
| Not below 70% of 52-week high (exclude knife) | 18,844 | 1,703 | 16 | -2.1% | -1.6% | -4.8% | 4/16 | -3.33 | -3.19 |
| Below 70% of 52-week high (knife condition) | 3,079 | 1,180 | 16 | +1.9% | +7.4% | -5.6% | 10/16 | 1.03 | 2.68 |

Sub-$1 reading: removing sub-$1 names changes the conclusion very little. The
deep-drawdown recovery rule stays positive (t 2.02), and the momentum filter and
knife exclusions stay below the baseline. The sub-$1 sample is only 0.2% of the
monthly observations, so this is a weak robustness check, not a full
microcap-free test.

### Period detail, full price sample

Each cell is the November-cohort winsorised mean excess return; N is the number
of November observations in that period. t is computed across yearly cohort
means; one-year periods have no t-statistic.

| Rule | 2010-2014 | 2015-2019 | 2020 | 2021 | 2022 | 2023-2025 |
|---|---|---|---|---|---|---|
| All observations | -0.7% (N 5,871; 1/5; t -2.43) | -1.4% (N 7,189; 0/5; t -1.97) | -3.7% (N 1,501; 0/1) | -0.3% (N 1,549; 0/1) | -0.3% (N 1,551; 0/1) | -2.7% (N 4,720; 0/3; t -1.36) |
| Momentum >= -20% | -1.0% (N 4,644; 1/5; t -1.10) | -2.0% (N 6,086; 0/5; t -2.44) | -5.6% (N 990; 0/1) | +0.7% (N 1,448; 1/1) | -3.2% (N 1,007; 0/1) | -3.3% (N 3,724; 0/3; t -1.63) |
| Drawdown >= 30% & above 200-day | +4.2% (N 27; 3/5; t 0.88) | +27.3% (N 47; 4/5; t 1.64) | +11.8% (N 144; 1/1) | +12.5% (N 12; 1/1) | +10.3% (N 64; 1/1) | +0.8% (N 91; 2/3; t 0.43) |
| Drawdown >= 30% & above 200-day & momentum >= -20% | -10.1% (N 11; 0/3; t -20.20) | +56.4% (N 12; 5/5; t 2.25) | +26.7% (N 5; 1/1) | +13.6% (N 10; 1/1) | +9.3% (N 4; 1/1) | +1.7% (N 24; 1/3; t 0.08) |
| Not below 70% of 200-day | -0.8% (N 5,653; 2/5; t -1.50) | -1.9% (N 6,896; 0/5; t -2.05) | -3.7% (N 1,472; 0/1) | +0.6% (N 1,479; 1/1) | -1.1% (N 1,472; 0/1) | -2.9% (N 4,538; 0/3; t -1.33) |
| Below 70% of 200-day (knife) | +4.6% (N 121; 3/5; t 0.48) | +12.0% (N 170; 4/5; t 1.83) | +25.3% (N 3; 1/1) | -20.6% (N 33; 0/1) | +13.2% (N 76; 1/1) | -1.1% (N 143; 1/3; t -0.22) |
| Not below 70% of 52-week high | -1.1% (N 5,134; 2/5; t -1.30) | -2.3% (N 6,198; 1/5; t -1.94) | -5.8% (N 1,263; 0/1) | +1.0% (N 1,289; 1/1) | -2.4% (N 1,105; 0/1) | -3.2% (N 3,869; 0/3; t -1.58) |
| Below 70% of 52-week high (knife) | +1.1% (N 609; 3/5; t 0.23) | +4.2% (N 838; 4/5; t 2.12) | +10.0% (N 206; 1/1) | -2.9% (N 212; 0/1) | +4.4% (N 441; 1/1) | -0.7% (N 804; 1/3; t -0.17) |

Period reading:
- The deep-drawdown recovery rule is positive in every period, but the samples
  are small (12-144 November names per period) and the mean is carried by the
  2015-2019 period. The median is still negative in every period except 2022.
- The momentum-filtered version has only 4-24 observations per period. Its
  +56.4% in 2015-2019 and -10.1% in 2010-2014 come from very few names and
  years; the -20.20 t-stat in 2010-2014 is from only three yearly averages and
  should not be read as a strong result.
- The knife conditions are not consistently negative or positive; they are
  high-variance groups. In 2021 the sub-70%-of-200-day group fell 20.6% relative
  to the average. In 2015-2019 it rose 12.0%. This is not a reliable falling-knife
  signal in either direction.
- Sub-$1 period results are directionally the same (e.g. deep-drawdown recovery
  +3.4%, +26.5%, +11.8%, +12.5%, +10.3%, +1.0%; momentum-filtered recovery
  -14.5% in 2010-2014 and +53.4% in 2015-2019).

## Caveats and limits

- **No EPS revisions or quarterly margin history.** The saved panels are annual
  fundamentals; the exact pasted rule "EPS revisions turn negative or gross
  margin contracts for two 10-Qs" cannot be tested. The panel proxies are
  accruals, FCF/assets, ROIC, earnings yield and ROA. The price panel has no
  fundamentals, so it cannot test fundamental deterioration either.
- **Not a 20-year individual-stock sample.** The price panel starts in 2010 and
  the panels start in 2010-2012. There are only 14-16 yearly observations in
  each test. The p-values are not corrected for the multiple conditions tested;
  none of the panel conditions is below 0.05.
- **Survivorship and missing data.** The price panel has 1,737 tickers with a
  forward return; 149 tickers end before 2026. Delisted and acquired names are
  only partly represented, and coverage grows from 2010 to 2025. The deep-cut
  results could change if more failed companies were included.
- **Right-tail sensitivity.** The price means are sensitive to a few large
  winners, especially in the small-sample knife and recovery groups. The median
  excess is negative for every rule except the 2022 recovery periods, and the
  raw and winsorised means differ a lot for the knife groups.
- **Panel drawdown proxies.** The panels have no intra-year price path, so the
  panel tests cannot measure a true stop or peak-to-trough drawdown. They measure
  annual spreads and worst-year returns only.
- **No rule promotion.** Even the better-looking deep-drawdown recovery result
  is a research candidate with t around 2, not a proven rule. The frozen buy
  zone remains unchanged.

## Conclusion

Do not add a falling-knife or trend gate to the buy zone from this evidence.
The simple `12-1 momentum < -20%` block hurts large caps and does not help mid
or small caps. Combining it with the available fundamental proxies does not
produce a consistent improvement across the three universes. In price history,
excluding the two knife conditions lowers average returns, and the only positive
trend rule (deep drawdown plus above the 200-day average) is a small-sample,
outlier-sensitive result that was already known. The exact EPS-revision and
two-quarter margin-deterioration rule remains untested because the saved data
does not contain it.
