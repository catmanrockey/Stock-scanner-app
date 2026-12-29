# Worker report: round-four pass-count scorecard

Date: 2026-12-29. Research only. No production file, frozen score, weight,
rank, buy-zone rule, alert, existing report or `reports/decisions.md` was
changed. Work is under `scratch/worker_round4_passcount/` only.

## 1. Bottom line

- I tested a pre-registered **15-check pass-count scorecard** on
  `scratch/worker_composite/common_panel.csv.gz`: **12,620 rows with a
  forward 12-month return**, 1,327 tickers, annual July panels 2010-2025
  (large 6,794, mid 2,561, small 3,265 usable rows).
- **No rule passes the strict evidence bar: 0 strict passes in 40 tests**
  (10 rules x 4 universes: all panels pooled, large, mid, small). There are
  19 exploratory passes, all of which fail `beat universe > 50%` and
  Bonferroni p <= 0.05 (smallest Bonferroni p in small caps is 0.10; all
  others are 1.0).
- **The pass count itself has almost no link to next-year returns.**
  Spearman correlation between pass count and `fwd_12m` is **-0.003 in large
  caps, +0.039 in mid caps, +0.037 in small caps**. Mean pass count is 8.55
  large, 8.50 mid, 8.27 small (out of 15), and the range is only 2-13. Most
  checks are easy: 11 of 15 pass more than 40% of rows, and several pass
  80-95%, so the count mostly measures how ordinary a stock is and has little
  spread.
- **The pass-count spread is not monotonic.** In dipped names, the 11-12 bucket
  lost **-7.11 pp** in large caps and **-1.58 pp** in mid caps, while the 0-4
  bucket in large caps (51 rows) gained +5.37 pp. In small caps the 11-12
  bucket gained +9.72 pp (96 rows). This is noise, not a usable pattern.
- **The dip guard and trend are still the only checks with a consistent
  positive direction**, matching round three: `off15` +2.90 pp all panels,
  `si_drop` +6.57 pp and `cluster_buy` +8.75 pp (both thin, later-era checks),
  while `above200` (-1.10 pp) and `tsmom_pos` (-1.09 pp) are negative as
  simple standalone checks. The combined baseline `off15_above200` still did
  best in the pooled and small universes (+3.55 pp all, +6.68 pp small).
- **Best exploratory rows are not proven and are thin or size-limited:**
  - Pooled `pc_top_decile_dip`: +2.74 pp gross / **+1.84 pp net** (58.8
    names/yr, both halves positive +3.43/+2.06, worst year -7.47 pp, t 1.61,
    shuffle p 0.01, beats universe 47.2%, Bonferroni p 1.00).
  - Mid `pc_ge_10_dip`: +4.68 pp gross / +3.74 pp net (15.9 names/yr, both
    halves positive +3.72/+5.63, worst -7.17 pp, t 2.25, Bonferroni p 1.00).
  - Small `share_ge_70_dip` (pass share >=70% of applicable checks): +6.26 pp
    gross / +5.32 pp net (13.1 names/yr, halves +4.78/+7.75, worst -8.54 pp,
    t 2.80, shuffle p 0.02, Bonferroni p 0.56).
  - Large caps are flat to negative for every scorecard rule: the best large
    row is `pc_ge_8_dip` +1.26 gross / +0.42 net, second half -0.10 pp, t 0.74.
  None of these passes the strict gates.
- **Do not change the frozen rule.** No pass-count threshold, pass-share
  threshold or top-decile rule is stable across sizes, halves and
  multiple-testing correction. The honest answer to "pass a lot of tests" is
  that the number of passed checks is not a useful ranking by itself.

## 2. Pre-registered checks and rules

### The 15 checks (missing input fails closed)

| Family | Check | Rule |
|---|---|---|
| value | `ey8` | earnings yield `ey >= 0.08` |
| value | `fcf_a6` | FCF/assets `fcf_a >= 0.06` |
| value | `bm50` | book/market `bm >= 0.50` |
| quality | `fscore5` | F-Score `>= 5` |
| quality | `roa_pos` | `roa > 0` |
| quality | `accruals3` | `accruals <= 0.03` |
| quality | `altman18` | Altman Z `>= 1.8` |
| quality | `roic8` | `roic >= 0.08` |
| dip | `off15` | `off_high_52 >= 0.15` (price at least 15% below 52W high) |
| dip | `above200` | `px_vs_200 > 0` (price above 200-day average) |
| dip | `tsmom_pos` | `px_mom12_1 > 0` (12-1 month momentum positive) |
| dip | `ret3m_not_crash` | `ret_3m > -0.20` (3-month return above -20%) |
| confirm | `si_drop` | short interest fell >=20% (`si_drop_20`) |
| confirm | `cluster_buy` | insider big cluster buy, 6 months (`big_cluster_buy_6m`) |
| confirm | `buyback` | buyback proxy (`buyback_proxy`) |

`pass_count` = number of the 15 checks passed. `applicable_count` = number of
checks whose input field is present (short-interest checks count as applicable
only when `has_short` is true, which starts in 2018). `pass_share` =
`pass_count / applicable_count`. Family subtotals are also saved.

### The 10 pre-registered rules (fixed before looking at results)

1. `pc_ge_10_dip`: pass >=10/15 and off-high >=15%.
2. `pc_ge_8_dip`: pass >=8/15 and off-high >=15%.
3. `pc_ge_11_dip`: pass >=11/15 and off-high >=15%.
4. `pc_ge_10_all`: pass >=10/15, no dip guard.
5. `share_ge_70_dip`: pass share >=70% with >=10 applicable checks and off-high
   >=15%.
6. `pc_top_decile_dip`: pass count in the top decile of its panel-year and
   off-high >=15%.
7. `pc_top_quintile_dip`: pass count in the top quintile of its panel-year and
   off-high >=15%.
8. `dip_only` (baseline): off-high >=15%.
9. `off15_above200` (baseline): off-high >=15% and above 200DMA.
10. `ey10_off15_roa` (baseline): EY >=10%, ROA > 0, off-high >=15%.

Top-decile/quintile cutoffs are computed inside each panel-year, so the rule
uses only data known at that decision date. 10 rules x 4 universes = **40
tests**, and every Bonferroni p uses `n_tested = 40`.

## 3. Data and method

- Source: `scratch/worker_composite/common_panel.csv.gz` (12,789 rows) filtered
  to rows with non-null `fwd_12m` (**12,620 rows**). Panels are annual July
  rows: large 6,824, mid 2,700, small 3,265 before filtering. Years 2010-2025
  (mid/small start 2012/2011). These panels are **not strict point-in-time**:
  fundamentals can contain restatements, and current membership is a proxy
  for the historical universe. Delisted names are only partly covered.
- Price features (`off_high_52`, `px_vs_200`, `px_mom12_1`, `ret_3m`,
  `vol_1y`) are attached to each annual row and use data known at the July
  decision date.
- Short-interest and insider columns start in 2018; before that they are
  missing and fail closed. This creates a time break in `applicable_count`
  and means the 2010-2017 train years have fewer possible confirmation checks.
- Harness: `tools/safe_buy_eval.py --check` passed, then `evaluate_mask` with
  `fwd = fwd_12m`, `shuffle=200`, `bootstrap=200`, `n_tested=40`. Winsorised
  yearly excess vs the same-year universe mean is used. Strict gates are the
  shared ones: >=5 names per active year, active in >=60% of years, positive
  winsorised yearly excess, positive both halves, shuffle p <=0.10,
  Bonferroni p <=0.05, worst year >= -15 pp, and beat universe > 50%.
- Train/test split: 2010-2017 vs 2018-2025, yearly winsorised excess computed
  inside each period. Gross numbers are before costs. Net numbers subtract an
  equal-weight yearly turnover cost (`one-way turnover x 1.0%`, i.e. 0.5% per
  side; entry from cash counts half a turn). Cost is a simple proxy; no taxes,
  bid-ask spread or market impact.

## 4. Results

### 4.1 Descriptive pass rates and single-check spreads (pooled rows)

Full table: `individual_check_spreads.csv`.

| Check | Pass % | Mean winsorised excess (pp) |
|---|---:|---:|
| `ey8` | 83.7 | -0.33 |
| `fcf_a6` | 43.6 | +0.06 |
| `bm50` | 42.4 | +0.66 |
| `fscore5` | 82.7 | -0.14 |
| `roa_pos` | 91.2 | -0.59 |
| `accruals3` | 94.8 | -0.16 |
| `altman18` | 58.5 | +0.40 |
| `roic8` | 67.0 | -0.04 |
| `off15` | 34.9 | **+2.90** |
| `above200` | 63.0 | -1.10 |
| `tsmom_pos` | 65.3 | -1.09 |
| `ret3m_not_crash` | 94.9 | -0.22 |
| `si_drop` | 2.1 | **+6.57** |
| `cluster_buy` | 4.8 | **+8.75** |
| `buyback` | 17.5 | +1.67 |

Large-cap check spreads are similar (`off15` +2.18 pp, `above200` -0.98,
`tsmom_pos` -1.16, `si_drop` +6.60, `cluster_buy` +5.74). These are raw
one-check spreads, not controlled for other effects and not corrected for
multiple testing.

Pass-count distribution (from `pass_count_describe.csv`): large mean 8.55
(std 1.64, min 2, max 13), mid 8.50 (1.67, 3-13), small 8.27 (1.72, 2-13).
Because 11 of the 15 checks pass more than 40% of rows, the count saturates
around 7-10; it does not separate a small group of "high evidence" names.

### 4.2 Pass-count bucket spreads among dipped names

`passcount_bucket_spreads.csv`; rows are names with `off15` true.

| Panel | Pass bucket | n | Mean excess pp | Median pp | Hit % |
|---|---:|---:|---:|---:|---:|
| large | 0-4 | 51 | +5.37 | +7.72 | 82.4 |
| large | 5-6 | 280 | -2.29 | -8.17 | 70.4 |
| large | 7-8 | 718 | -3.95 | -5.47 | 70.6 |
| large | 9-10 | 834 | -1.33 | -3.77 | 70.9 |
| large | 11-12 | 133 | -7.11 | -8.78 | 69.2 |
| large | 13-15 | 3 | -11.15 | -16.71 | 66.7 |
| mid | 0-4 | 27 | -0.43 | -3.94 | 70.4 |
| mid | 5-6 | 128 | -2.02 | -11.60 | 58.6 |
| mid | 7-8 | 344 | -5.99 | -9.74 | 66.6 |
| mid | 9-10 | 409 | +0.46 | -3.49 | 68.7 |
| mid | 11-12 | 67 | -1.58 | -5.65 | 62.7 |
| small | 0-4 | 54 | +17.35 | +14.07 | 59.3 |
| small | 5-6 | 222 | +7.93 | -0.57 | 67.1 |
| small | 7-8 | 494 | +2.90 | -4.55 | 70.2 |
| small | 9-10 | 546 | +4.74 | -1.78 | 68.9 |
| small | 11-12 | 96 | +9.72 | +4.69 | 71.9 |

The pattern is flat/non-monotonic in every size. The largest positive cells
are small samples (large 0-4 n=51, small 0-4 n=54). This does not support a
"more checks passed = better return" rule.

### 4.3 Main harness results (all universes)

Full table: `harness_results.csv`; yearly rows: `yearly_excess.csv`.
Gross = winsorised yearly excess; net subtracts turnover cost.

| Universe | Rule | n | Names/yr | Gross pp | Net pp | Cost pp/yr | Worst yr | Half1 / Half2 | Train / Test | t | Shuffle p | Strict |
|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|---:|:---:|
| all | `pc_ge_10_dip` | 1005 | 62.8 | +2.26 | +1.35 | 0.91 | -17.66 | +2.14 / +2.38 | +2.14 / +2.38 | 1.15 | 0.01 | No |
| all | `pc_ge_8_dip` | 2978 | 186.1 | +1.42 | +0.59 | 0.83 | -14.51 | +2.33 / +0.51 | +2.33 / +0.51 | 0.86 | 0.00 | No |
| all | `pc_ge_11_dip` | 302 | 18.9 | +0.53 | -0.41 | 0.94 | -10.34 | +1.53 / -0.46 | +1.53 / -0.46 | 0.26 | 0.35 | No |
| all | `pc_ge_10_all` | 3770 | 235.6 | +0.61 | +0.05 | 0.56 | -5.55 | +1.13 / +0.09 | +1.13 / +0.09 | 0.73 | 0.07 | No |
| all | `share_ge_70_dip` | 631 | 39.4 | +2.16 | +1.23 | 0.93 | -12.47 | +3.40 / +0.91 | +3.40 / +0.91 | 1.20 | 0.06 | No |
| all | `pc_top_decile_dip` | 940 | 58.8 | +2.74 | +1.84 | 0.91 | -7.47 | +3.43 / +2.06 | +3.43 / +2.06 | 1.61 | 0.01 | No |
| all | `pc_top_quintile_dip` | 1107 | 69.2 | +2.38 | +1.48 | 0.90 | -16.22 | +2.36 / +2.40 | +2.36 / +2.40 | 1.25 | 0.02 | No |
| all | `dip_only` | 4409 | 275.6 | +1.18 | +0.40 | 0.77 | -13.59 | +1.82 / +0.54 | +1.82 / +0.54 | 0.72 | 0.01 | No |
| all | `off15_above200` | 726 | 45.4 | +3.55 | +2.62 | 0.94 | -12.13 | +2.34 / +4.77 | +2.34 / +4.77 | 1.32 | 0.00 | No |
| all | `ey10_off15_roa` | 3429 | 214.3 | +0.16 | -0.67 | 0.82 | -19.98 | +0.62 / -0.31 | +0.62 / -0.31 | 0.09 | 0.39 | No |
| large | `pc_ge_10_dip` | 472 | 29.5 | +0.64 | -0.25 | 0.89 | -16.97 | +0.79 / +0.49 | +0.79 / +0.49 | 0.34 | 0.34 | No |
| large | `pc_ge_8_dip` | 1393 | 87.1 | +1.26 | +0.42 | 0.84 | -14.42 | +2.61 / -0.10 | +2.61 / -0.10 | 0.74 | 0.05 | No |
| large | `pc_ge_11_dip` | 136 | 8.5 | -3.14 | -4.07 | 0.93 | -30.14 | -0.11 / -6.16 | -0.11 / -6.16 | -0.87 | 0.90 | No |
| large | `pc_ge_10_all` | 2199 | 137.4 | +0.28 | -0.24 | 0.52 | -4.54 | +1.01 / -0.46 | +1.01 / -0.46 | 0.40 | 0.32 | No |
| large | `share_ge_70_dip` | 323 | 20.2 | -0.45 | -1.37 | 0.92 | -22.57 | +3.53 / -4.43 | +3.53 / -4.43 | -0.17 | 0.53 | No |
| large | `pc_top_decile_dip` | 418 | 26.1 | +0.61 | -0.29 | 0.90 | -8.46 | +0.81 / +0.41 | +0.81 / +0.41 | 0.40 | 0.31 | No |
| large | `pc_top_quintile_dip` | 483 | 30.2 | +0.66 | -0.23 | 0.89 | -16.97 | +0.84 / +0.49 | +0.84 / +0.49 | 0.35 | 0.28 | No |
| large | `dip_only` | 2019 | 126.2 | +0.29 | -0.51 | 0.80 | -13.24 | +2.33 / -1.75 | +2.33 / -1.75 | 0.15 | 0.31 | No |
| large | `off15_above200` | 263 | 16.4 | +0.06 | -0.87 | 0.93 | -17.68 | -2.82 / +2.94 | -2.82 / +2.94 | 0.02 | 0.48 | No |
| large | `ey10_off15_roa` | 1552 | 97.0 | -0.44 | -1.27 | 0.83 | -19.29 | +0.35 / -1.22 | +0.35 / -1.22 | -0.23 | 0.73 | No |
| mid | `pc_ge_10_dip` | 222 | 15.9 | +4.68 | +3.74 | 0.94 | -7.17 | +3.72 / +5.63 | +4.22 / +5.02 | 2.25 | 0.05 | No |
| mid | `pc_ge_8_dip` | 665 | 47.5 | +2.50 | +1.65 | 0.85 | -11.76 | +5.28 / -0.27 | +6.57 / -0.54 | 1.20 | 0.03 | No |
| mid | `pc_ge_11_dip` | 68 | 4.9 | -1.16 | -2.12 | 0.96 | -31.65 | -1.92 / -0.39 | +1.86 / -3.42 | -0.23 | 0.58 | No |
| mid | `pc_ge_10_all` | 746 | 53.3 | +2.21 | +1.60 | 0.61 | -2.89 | +1.04 / +3.38 | +0.62 / +3.41 | 1.85 | 0.02 | No |
| mid | `share_ge_70_dip` | 124 | 8.9 | +0.89 | -0.05 | 0.94 | -23.70 | +3.45 / -1.67 | +5.27 / -2.39 | 0.23 | 0.37 | No |
| mid | `pc_top_decile_dip` | 210 | 15.0 | +2.86 | +1.93 | 0.93 | -31.65 | +0.08 / +5.63 | -0.02 / +5.02 | 0.76 | 0.23 | No |
| mid | `pc_top_quintile_dip` | 259 | 18.5 | +4.60 | +3.65 | 0.94 | -7.17 | +3.72 / +5.47 | +4.22 / +4.88 | 2.23 | 0.02 | No |
| mid | `dip_only` | 976 | 69.7 | +1.49 | +0.70 | 0.79 | -9.29 | +3.27 / -0.29 | +4.23 / -0.57 | 1.03 | 0.07 | No |
| mid | `off15_above200` | 162 | 11.6 | +4.61 | +3.65 | 0.96 | -25.88 | +6.00 / +3.23 | +8.89 / +1.40 | 0.91 | 0.06 | No |
| mid | `ey10_off15_roa` | 793 | 56.6 | +2.05 | +1.21 | 0.84 | -8.61 | +4.79 / -0.69 | +6.18 / -1.04 | 1.25 | 0.02 | No |
| small | `pc_ge_10_dip` | 311 | 22.2 | +4.36 | +3.45 | 0.91 | -10.58 | +6.47 / +2.26 | +6.16 / +3.02 | 1.64 | 0.04 | No |
| small | `pc_ge_8_dip` | 920 | 61.3 | +1.14 | +0.33 | 0.82 | -6.44 | +0.75 / +1.59 | +0.81 / +1.44 | 0.84 | 0.25 | No |
| small | `pc_ge_11_dip` | 98 | 7.0 | +5.85 | +4.88 | 0.97 | -9.82 | +3.79 / +7.91 | +3.57 / +7.56 | 1.84 | 0.07 | No |
| small | `pc_ge_10_all` | 825 | 55.0 | +2.17 | +1.52 | 0.65 | -12.76 | +4.56 / -0.55 | +4.97 / -0.28 | 0.91 | 0.05 | No |
| small | `share_ge_70_dip` | 184 | 13.1 | +6.26 | +5.32 | 0.94 | -8.54 | +4.78 / +7.75 | +3.52 / +8.32 | 2.80 | 0.02 | No |
| small | `pc_top_decile_dip` | 312 | 20.8 | +4.09 | +3.18 | 0.91 | -10.58 | +5.70 / +2.26 | +5.32 / +3.02 | 1.65 | 0.05 | No |
| small | `pc_top_quintile_dip` | 365 | 24.3 | +3.77 | +2.85 | 0.91 | -10.58 | +5.70 / +1.56 | +5.32 / +2.41 | 1.56 | 0.04 | No |
| small | `dip_only` | 1414 | 94.3 | +2.22 | +1.48 | 0.73 | -5.77 | +2.01 / +2.46 | +1.87 / +2.52 | 2.07 | 0.06 | No |
| small | `off15_above200` | 301 | 20.1 | +6.68 | +5.75 | 0.92 | -5.99 | +9.02 / +3.99 | +7.56 / +5.90 | 2.39 | 0.01 | No |
| small | `ey10_off15_roa` | 1084 | 77.4 | +0.34 | -0.46 | 0.79 | -5.25 | +0.15 / +0.52 | -0.26 / +0.78 | 0.28 | 0.47 | No |

For every row, `beat_universe_pct` is below 50% (43.7-49.3%). Bonferroni p is
1.0 in all universes except small caps, where the smallest is 0.10; the
exploratory `share_ge_70_dip` small row has Bonferroni p 0.56. Annual turnover
cost is about 0.5-1.0 pp per year (56-97 bps).

### 4.4 Train/test split

The train/test split uses 2010-2017 vs 2018-2025 and is shown in the table
above. Rules that look positive in the full sample mostly weaken or reverse in
the test half:
- all `pc_ge_10_dip`: +2.14 train / +2.38 test; net +1.35, t 1.15.
- all `pc_top_decile_dip`: +3.43 train / +2.06 test; net +1.84, t 1.61.
- large `pc_ge_8_dip`: +2.61 / -0.10; large `pc_ge_10_dip`: +0.79 / +0.49.
- mid `share_ge_70_dip`: +5.27 / -2.39; mid `pc_ge_10_dip`: +4.22 / +5.02
  (small sample 15.9 names/yr, worst -7.17 pp, Bonferroni p 1.0).
- small `share_ge_70_dip`: +3.52 / +8.32 (but 13.1 names/yr, Bonferroni 0.56);
  small `pc_ge_11_dip`: +3.57 / +7.56 (7.0 names/yr, Bonferroni 1.0).
No rule is positive across all four universes and both halves.

## 5. Current snapshot (descriptive only, 2026-12-28 scan)

Snapshot rule mapping is a **proxy** and differs from the panel fields:
earnings yield = 100/P/E; FCF/assets = `FCF/EV % >= 6`; book/market =
1/(P/B) >= 0.50; `roa_pos` uses `ROE % > 0` (scan has no ROA); accruals =
`Accruals % <= 3`; Altman Z >= 1.8; ROIC = `ROIC Spread % >= 8` (spread, not
level); off-high = price <= 85% of 52W high; above 200DMA from scan;
12-1 mom > 0; cluster buy from `Insider Signal` = "Net Buy"; buyback proxy
from `Payout % > 0`. **Two checks cannot be evaluated in the scan and are
scored false: `ret3m_not_crash` (no 3-month return field) and `si_drop` (no
short-interest change field).** So the count is out of 14 (effectively 13
usable).

Snapshot pass counts for the 18 `IN BUY ZONE` rows (includes the 8 examples):

| Ticker | Pass count /14 | Off-high >=15% | Above 200DMA | EY >=8% | F-Score >=5 | App tests scored 2 / applicable |
|---|---:|---|---|---|---|---:|
| BBY | 9 | No | Yes | No | Yes | 11 / 16 |
| HRB | 11 | Yes | Yes | Yes | Yes | 9 / 13 |
| EZPW | 9 | Yes | No | Yes | Yes | 8 / 15 |
| ADBE | 8 | Yes | No | Yes | Yes | 11 / 16 |
| LOPE | 8 | Yes | No | Yes | Yes | 10 / 14 |
| MCY | 9 | Yes | No | Yes | Yes | 8 / 14 |
| PRDO | 9 | Yes | No | Yes | Yes | 9 / 14 |
| FCFS | 8 | Yes | No | No | Yes | 6 / 13 |
| UNH | 8 | Yes | No | No | Yes | 7 / 16 |
| ACN | 8 | Yes | Yes | No | Yes | 6 / 15 |
| SAIC | 9 | Yes | Yes | No | Yes | 6 / 16 |
| MAT | 8 | Yes | No | Yes | Yes | 7 / 15 |
| EVR | 8 | Yes | No | No | Yes | 5 / 13 |
| BRC | 8 | Yes | No | No | Yes | 6 / 16 |
| UHS | 9 | Yes | Yes | Yes | Yes | 7 / 15 |
| ENS | 7 | Yes | No | No | Yes | 4 / 13 |
| HAL | 5 | Yes | No | No | No | 4 / 12 |
| MLI | 6 | Yes | No | No | Yes | 6 / 14 |

Findings from the snapshot:
- **HRB has the highest pass count (11/14) and passes the dip and 200DMA
  checks.** But the round-three layered lab shows HRB is still above its
  analyst-target safe ceiling ($42.64 vs price $48.21), so the pass count alone
  is not enough. BBY has **9/14** and **11 of 16 app tests scored 2** (the
  highest app-test count in this list) yet **fails the dip guard** (only 13.8%
  below its high). This shows directly that counting passed tests does not fix
  the near-high complaint.
- UHS and SAIC pass the dip and 200DMA checks with 9/14 (UHS) and 9/14 (SAIC);
  the lab still marks them NO SAFE BUY above analyst-target safe.
- The app's 16 frozen test columns (values 0/1/2) are a different test set
  from my 15 research checks; they are reported only for context and do not
  affect the backtest.
- Snapshot has one date and no forward returns; it is descriptive only.

## 6. Failure reasons and limits

- **Weak signal, no monotonic count:** pass count has near-zero rank
  correlation with next-year returns; the buckets are non-monotonic and the
  positive cells are small.
- **Checks are too easy:** 11 of 15 checks pass more than 40% of rows (and
  five pass 80-95%), so the count clusters around 7-10 and mostly reflects
  ordinary quality/value traits already tested in rounds one to three.
- **Large caps show no edge:** the best large scorecard rule is flat after
  costs (+0.42 pp net) with no stable halves. Mid/small positives do not
  generalize.
- **Multiple testing:** 40 rule-universe comparisons; all Bonferroni p values
  are >=0.10, so nothing survives correction. Beat-universe is ~44-49% for
  every rule, which underscores that means are lifted by tail winners even
  after winsorisation.
- **Not point-in-time:** annual July panels, restatement leakage risk, current
  membership proxy, incomplete delisted names. Close-only price features.
- **Confirmation data time break:** short interest and insider features only
  exist from 2018; the train half has fewer applicable checks and those checks
  default false. Pass share partly controls for this, but the train/test
  comparison is not perfectly like-for-like.
- **No dollar safe-buy level:** these rules only rank/filter; they cannot set
  a safe-buy price. The analyst-target ceiling is snapshot-only.
- **Costs:** simple 0.5% per side estimate; no taxes, spread or impact.

Would prove it: strict pass with point-in-time fundamentals, delisted names,
full cost/turnover accounting, >=8 names/yr across sizes, positive both
halves, worst year >= -15 pp, beat-universe >50%, Bonferroni p <=0.05 counting
every searched rule, and a pre-registered forward test. Would prove it wrong:
out-of-sample negative in large caps, unstable thresholds, or edge driven by
a few small cells.

## 7. Files and reproduce

- `scratch/worker_round4_passcount/run_passcount.py` — full reproducible
  script (checks, rules, harness, costs, buckets, snapshot).
- `scratch/worker_round4_passcount/harness_results.csv` — all 40 rows with
  metrics and fail reasons.
- `scratch/worker_round4_passcount/yearly_excess.csv` — yearly excess by
  rule/universe.
- `scratch/worker_round4_passcount/passcount_bucket_spreads.csv`
- `scratch/worker_round4_passcount/individual_check_spreads.csv`
- `scratch/worker_round4_passcount/pass_count_describe.csv`
- `scratch/worker_round4_passcount/snapshot_scorecard.csv`
- `scratch/worker_round4_passcount/summary.json`
- `scratch/worker_round4_passcount/run.log`

Checks run:
- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round4_passcount/run_passcount.py` —
  exit 0; 0 strict passes, 19 exploratory passes in 40 tests.

Nothing was committed or pushed by this worker. No production file changed.
