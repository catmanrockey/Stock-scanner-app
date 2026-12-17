# Debt, refinancing and liquidity gates on the 2010-2025 panels

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank, buy-zone
test, report, panel or app file was changed.

Files:
- `scratch/buyzone_debt_gates.py`
- `reports/buyzone_research/debt_refinancing_gates.md`

## Short answer

The saved SEC facts allow a point-in-time test of four previously unavailable
research gates: current ratio < 1.0, interest coverage < 3.0, net debt/EBITDA
> 3.5 and debt/equity > 2.0. Their primary results are **not consistently
better than the frozen mix across large, mid and small caps**.

- **Large caps: some gates look better on return, but not consistently.**
  Interest coverage < 3.0 gives mean +3.67 / compounded +3.30 against the
  frozen baseline +2.95 / +2.40 (p 0.060), and debt/equity > 2.0 gives +3.53 /
  +3.00 (p 0.056). Both worsen the worst-year loss or down capture, and both
  lose badly in mid-caps. Debt/equity > 3.0 has an uncorrected p of 0.048 in
  large caps only. No gate beats the baseline in all three universes.
- **Mid and small caps reject the gates.** The best primary result is mid-cap
  current ratio < 1.0 (mean +0.89, compounded +0.30 against +0.04 / -0.40),
  but its worst year is worse (-17.42% against -15.10%), p is 0.376, and the
  same gate loses in small caps (-2.26 mean). In small caps every primary
  gate has negative mean and compounded spread.
- **Net debt/EBITDA > 3.5 is not supported.** In large caps it lowers mean
  from +2.95 to +2.27 and compounded from +2.40 to +2.10; mid and small are
  worse still.
- **The combined strict debt gate is not a usable buy filter.** It passes only
  28.4% (large), 28.1% (mid) and 21.8% (small) of all rows, cuts average
  holdings from 48.9 to 18.3 in large caps, and leaves only 12 mid-cap years
  and 9 small-cap years testable under the 8-name floor. Large-cap mean falls
  to +1.84 / +1.40 and worst year to -14.85%. Mid and small compounded spreads
  are -5.90 points. Allowing missing fields to pass gives large +2.34 / +1.70,
  mid +1.98 / +0.60 and small -1.03 / -1.80: again not consistent.
- **Missing data is a major part of the gate effect.** Only 66.5-79.2% of rows
  have a finite interest coverage or current ratio, and only 57.9-69.7% have a
  usable net debt/EBITDA. A strict fail-closed gate therefore selects on data
  availability as well as on leverage. For example, current ratio < 1.0 blocks
  831 of 1,055 large-cap financial rows: 789 are missing current
  assets/liabilities and 42 have an observed ratio below 1.0. Debt/equity > 2.0
  blocks 301 large-cap financial rows: 221 lack usable inputs and 80 have an
  observed breach.

The frozen mix and the frozen buy-zone rule remain unchanged. No gate from this
test should be promoted.

## 1. Data and method

### Panels and baseline

Panels were loaded with `tools/method_search.load`, the same cleaning as
`reports/buyzone_research/panel_analysis.md`.

| Universe | File | Rows | Tickers | Years | Financial tickers | Financial rows |
|---|---|---:|---:|---|---:|---:|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 | 87 | 1,055 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 | 50 | 336 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 | 91 | 818 |

Baseline:
- Frozen mix: book/market + gross profit/assets + accruals + Ohlson O, equal
  weight.
- Percentile ranks are computed inside each year. The basket is the top fifth,
  equal weight, held one year, with 10 bp a side and an 8-name floor.
- A gate is applied **before** the yearly top-fifth selection, so it changes
  the eligible pool. The frozen score itself is not recomputed after the gate.
- Spread is against the average eligible name in the same year; `Worst` is the
  worst-year net return; `Down` is down capture. The panel has one forward
  return per company-year and no intra-year path, so these are proxies, not
  true peak-to-trough drawdowns.
- The baseline reproduces `panel_analysis.md`: large mean/compounded
  +2.95/+2.40, mid +0.04/-0.40, small -0.98/-1.20. The script checks this
  before printing results.

### Point-in-time debt metrics

The panels do not carry debt, current assets or interest expense. The script
rebuilds them from saved SEC facts with no network calls:

- **Fiscal period and filing cut.** For panel year `Y`, the script uses
  `fiscal_year = Y - 1` and the panel date (1 July). Only facts with
  `filed_date <= panel date` are used. Annual duration facts (period kind year
  or four quarters) anchor the fiscal period end using the same rule as
  `tools/facts_sources.py`: period ends in `Y-1`, or in `Y` through March, with
  the mode period end chosen. Balance-sheet and duration facts must sit within
  five days of that end.
- **Primary source:** `cache/hf_slim.parquet` (tag values and filed dates).
  Tag order matches `tools/build_panel.py` where applicable (`AssetsCurrent`,
  `LiabilitiesCurrent`, debt tags, cash tags, equity tags, operating income,
  interest expense, pretax income).
- **Fallback and D&A:** `cache/hf_wide.parquet` is used for missing fields and
  for depreciation/amortization, matched to the same fiscal period end and
  `filed_date <= panel date`. The latest filing on or before the cut is used for
  each period; no later-filed restatement is used.
- **Validation:** a deterministic sample of 12 rows per universe (36 rows
  total) was compared with `tools/facts_sources.annual_facts` on current assets,
  current liabilities, EBIT, interest expense, equity and cash. Result:
  - large: 12 rows tested, 1 row with a mismatch, 1 of 67 fields mismatched;
  - mid: 12 tested, 2 rows with a mismatch, 2 of 71 fields mismatched;
  - small: 12 tested, 0 mismatched, 0 of 67 fields mismatched.

  The 3 field mismatches are small in count and consistent with tag or 52/53-week
  fiscal-end differences between the wide extract and `annual_facts`. This is a
  proxy reconstruction, not the official panel builder, and the validation is a
  sample rather than exhaustive.

### Gate definitions

All primary gates are **fail-closed**: a required missing field means the name
is not eligible. Fixed sensitivities are labelled and were not tuned after
results.

1. **Current ratio < 1.0 block:** `current_assets / current_liabilities`; pass
   when finite and `>= 1.0`. A missing or non-positive current liabilities value
   fails closed. Applies to all names, including financials. Sensitivity:
   `< 1.2` block.
2. **Interest coverage < 3.0 block:** `EBIT / |interest expense|`; pass when
   finite and `>= 3.0`. EBIT is operating income; if absent, pretax income plus
   interest expense is used. Zero interest with known zero/negative total debt
   passes (debt-free); missing interest with positive or unknown debt fails;
   missing EBIT with positive interest fails. **Financials are exempt** (they
   pass this gate). Sensitivity: `< 2.0` block.
3. **Net debt/EBITDA > 3.5 block:** total debt = long-term debt + current debt;
   net debt = total debt - cash and equivalents; EBITDA = EBIT + depreciation
   and amortization. If net debt is finite and `<= 0`, the name passes. If net
   debt is positive and EBITDA is missing or `<= 0`, it fails; otherwise pass
   when `net_debt / EBITDA <= 3.5`. Missing debt, cash or D&A fails closed.
   **Financials are exempt.** Sensitivity: `> 3.0` block (strictly, block when
   ratio exceeds 3.0).
4. **Debt/equity > 2.0 block:** total debt divided by total equity. If total
   debt is known and `<= 0`, the name passes. If debt is positive, equity must
   be positive and the ratio `<= 2.0`; missing equity, zero/negative equity
   with positive debt, or missing debt fails closed. Applies to all names.
   Sensitivity: `> 3.0` block.
5. **Combined debt gate (strict):** all four primary gates pass, with the same
   financial exemptions for interest coverage and net debt/EBITDA.
6. **Combined debt gate (missing allowed):** a sensitivity in which missing
   fields pass. A name is blocked only when an observed value breaches a gate:
   current ratio present and below 1.0, coverage present and below 3.0, net debt
   positive with present EBITDA `<= 0` or ratio above 3.5, or positive debt with
   present equity `<= 0` or ratio above 2.0. Financials remain exempt from
   interest coverage and net debt/EBITDA, as in the strict gate.

### Financial-sector exemption map

The financial set is the union of saved sector labels:
`data/whole_market_scan.csv.gz` Sector == Financial Services,
`data/sectors.csv` sector == Financials, and the S&P 600 current and PIT
membership sector fields. The union contains **204 tickers** across the saved
universe (source hits: scan 178, sectors 82, S&P 600 current 85, S&P 600 PIT
78; overlaps are included in the union count).

The map is applied backwards to 2010-2025, so a company that changed sector or
industry can be misclassified. It is also a broad Financials set, not only
banks and insurers; exempting all of them from interest coverage and net
debt/EBITDA is generous to financials. This matches the construction in
`reports/buyzone_research/financial_survival_gates.md`.

## 2. Metric coverage

`Finite` is the count and share of panel rows with a computable value. The
frozen-score fill is unchanged at 57.8% large, 62.3% mid and 53.8% small, so
`Pass scored%` in the appendix is over a smaller pool than `Pass all%`.

| Universe | Current ratio | Interest coverage | Net debt/EBITDA | Debt/equity |
|---|---:|---:|---:|---:|
| Large | 5,405 (79.2%) | 4,535 (66.5%) | 4,759 (69.7%) | 5,864 (85.9%) |
| Mid | 2,138 (79.2%) | 1,990 (73.7%) | 1,851 (68.6%) | 2,210 (81.9%) |
| Small | 2,178 (66.7%) | 2,413 (73.9%) | 1,889 (57.9%) | 2,207 (67.6%) |

Metric distributions have extreme tails: for example, large-cap debt/equity runs
from -497.5 to 422.1 and net debt/EBITDA from -24.3 to 1,569.1. Values are not
winsorised; a small equity denominator can produce a large ratio. No new
threshold was chosen from these tails.

## 3. Results

`PassAll%` is the share of all panel rows passing the gate. `BlockHold` is the
number of baseline top-fifth holdings (across all testable years) that the gate
would exclude; the large baseline has 783 holdings across the panel years (777
of them have saved price data in the separate sell-rule sample). `Mean` and `Comp` are the
mean yearly and compounded spreads after cost against eligible names, in
points. `Hit%` is the share of years beating the eligible average. `Worst` is
the worst-year net return. `1st/2nd` are compounded spreads in 2010-2017 and
2018-2025 (or available halves for mid/small). `p` is the uncorrected one-sided
normal p-value on yearly spreads.

### Large caps (2010-2025)

| Condition | Yrs | PassAll% | AvgElig | Hold | BlockHold | Mean | Comp | Hit% | Worst | Down | 1st/2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline | 16 | 100.0 | 246.7 | 48.9 | 0 | +2.95 | +2.40 | 56.2 | -3.77 (2021) | -0.40 | +2.97/+1.94 | 1.37 | 0.086 |
| Current ratio < 1.0 block | 16 | 60.4 | 191.2 | 37.8 | 123 | +3.05 | +2.20 | 43.8 | -7.30 (2021) | -0.02 | +2.68/+1.66 | 1.16 | 0.123 |
| Interest coverage < 3.0 block | 16 | 59.4 | 140.6 | 27.8 | 405 | +3.67 | +3.30 | 56.2 | -6.03 (2021) | 0.66 | +4.85/+1.77 | 1.56 | 0.060 |
| Net debt/EBITDA > 3.5 block | 16 | 68.0 | 168.6 | 33.2 | 275 | +2.27 | +2.10 | 56.2 | -5.63 (2021) | -0.14 | +2.79/+1.48 | 1.35 | 0.089 |
| Debt/equity > 2.0 block | 16 | 72.3 | 187.9 | 37.1 | 182 | +3.53 | +3.00 | 56.2 | -3.62 (2021) | -0.35 | +3.03/+2.99 | 1.59 | 0.056 |
| Combined debt gate (strict) | 16 | 28.4 | 93.2 | 18.3 | 501 | +1.84 | +1.40 | 50.0 | -14.85 (2021) | 0.15 | +4.35/-1.32 | 0.78 | 0.218 |
| Current ratio < 1.2 block (sens) | 16 | 49.6 | 162.6 | 32.1 | 180 | +2.17 | +1.50 | 43.8 | -8.86 (2021) | 0.13 | +2.99/+0.15 | 1.14 | 0.126 |
| Interest coverage < 2.0 block (sens) | 16 | 64.6 | 150.0 | 29.7 | 398 | +3.90 | +3.30 | 56.2 | -5.67 (2021) | 0.69 | +4.13/+2.51 | 1.30 | 0.096 |
| Net debt/EBITDA > 3.0 block (sens) | 16 | 64.6 | 159.8 | 31.6 | 283 | +2.62 | +2.40 | 62.5 | -7.12 (2021) | 0.00 | +2.38/+2.47 | 1.50 | 0.066 |
| Debt/equity > 3.0 block (sens) | 16 | 76.8 | 200.2 | 39.6 | 179 | +3.27 | +2.90 | 62.5 | -3.49 (2021) | 0.41 | +3.02/+2.76 | 1.67 | 0.048 |
| Combined gate (missing allowed) | 16 | 65.0 | 169.7 | 33.7 | 101 | +2.34 | +1.70 | 68.8 | -11.30 (2021) | 0.35 | +3.37/+0.18 | 1.39 | 0.082 |

Large-cap reading:
- The return gains for interest coverage and debt/equity are not free: both
  increase the worst-year loss and down capture, cut holdings sharply, and rely
  on more than a quarter of rows being blocked. The debt/equity > 3.0 p-value
  is uncorrected and does not survive the multiple comparisons in this report.
- Current ratio < 1.0 has slightly higher mean but lower compounded spread,
  much lower hit rate and a worse worst year.
- Net debt/EBITDA > 3.5 is below the baseline on both return measures.
- The strict combined gate has the worst drawdown proxy and cuts the basket to
  less than two-fifths of its baseline size.

### Mid caps (2012-2025)

| Condition | Yrs | PassAll% | AvgElig | Hold | BlockHold | Mean | Comp | Hit% | Worst | Down | 1st/2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline | 14 | 100.0 | 120.2 | 23.6 | 0 | +0.04 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.02 | 0.493 |
| Current ratio < 1.0 block | 14 | 67.3 | 109.3 | 21.3 | 13 | +0.89 | +0.30 | 42.9 | -17.42 (2021) | 0.84 | -0.81/+1.11 | 0.32 | 0.376 |
| Interest coverage < 3.0 block | 14 | 59.0 | 71.7 | 13.9 | 155 | -3.34 | -3.80 | 28.6 | -16.63 (2021) | 1.03 | -4.64/-3.16 | -1.27 | 0.899 |
| Net debt/EBITDA > 3.5 block | 14 | 64.6 | 78.9 | 15.4 | 130 | -1.76 | -2.60 | 35.7 | -16.73 (2021) | 0.99 | -6.23/+0.20 | -0.54 | 0.706 |
| Debt/equity > 2.0 block | 14 | 70.6 | 88.1 | 17.4 | 118 | -2.00 | -2.60 | 35.7 | -19.35 (2021) | 1.09 | -5.00/-0.81 | -0.82 | 0.793 |
| Combined debt gate (strict) | 12 | 28.1 | 49.6 | 9.6 | 212 | -5.14 | -5.90 | 33.3 | -11.34 (2015) | 1.85 | -7.99/-4.26 | -1.58 | 0.943 |
| Current ratio < 1.2 block (sens) | 14 | 59.9 | 100.6 | 19.8 | 26 | +1.27 | +0.60 | 42.9 | -17.71 (2021) | 0.89 | -1.17/+1.90 | 0.43 | 0.333 |
| Interest coverage < 2.0 block (sens) | 14 | 65.3 | 77.5 | 15.1 | 149 | -3.85 | -4.10 | 28.6 | -15.91 (2021) | 1.15 | -5.71/-3.01 | -1.64 | 0.949 |
| Net debt/EBITDA > 3.0 block (sens) | 14 | 60.6 | 74.1 | 14.3 | 134 | -0.95 | -1.80 | 35.7 | -17.43 (2021) | 0.93 | -6.33/+1.64 | -0.26 | 0.603 |
| Debt/equity > 3.0 block (sens) | 14 | 74.7 | 93.3 | 18.3 | 118 | -2.95 | -3.50 | 35.7 | -19.58 (2021) | 1.20 | -5.24/-2.28 | -1.32 | 0.906 |
| Combined gate (missing allowed) | 14 | 66.1 | 84.9 | 16.5 | 44 | +1.98 | +0.60 | 42.9 | -21.24 (2021) | 1.17 | -1.63/+2.18 | 0.53 | 0.297 |

Mid-cap reading:
- The baseline is weak (+0.04 mean, -0.40 compounded), so a positive-looking
  gate must be read against high uncertainty. Current ratio < 1.0 and the
  missing-allowed combined gate improve mean/compounded spread, but both have a
  worse worst-year loss, and neither is statistically strong (p 0.376 and
  0.297).
- Interest coverage, net debt/EBITDA and debt/equity all turn the mean negative
  in mid-caps. The strict combined gate is only testable in 12 years and loses
  about 5.9 points compounded.
- The 2017 and 2021 combined-gate years are skipped because the eligible pool
  produces a top fifth below 8 names.

### Small caps (2011-2025)

| Condition | Yrs | PassAll% | AvgElig | Hold | BlockHold | Mean | Comp | Hit% | Worst | Down | 1st/2nd | t | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|
| Frozen mix baseline | 15 | 100.0 | 117.2 | 23.1 | 0 | -0.98 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | -0.50 | 0.692 |
| Current ratio < 1.0 block | 14 | 61.8 | 116.1 | 22.7 | 21 | -2.26 | -2.60 | 42.9 | -7.72 (2015) | -0.04 | -3.13/-2.12 | -1.04 | 0.850 |
| Interest coverage < 3.0 block | 14 | 58.8 | 64.8 | 12.5 | 153 | -1.24 | -2.30 | 50.0 | -12.86 (2024) | 0.62 | -1.41/-2.88 | -0.39 | 0.652 |
| Net debt/EBITDA > 3.5 block | 14 | 61.5 | 69.9 | 13.6 | 165 | -1.80 | -1.90 | 57.1 | -5.92 (2019) | 0.68 | +0.28/-3.47 | -0.81 | 0.790 |
| Debt/equity > 2.0 block | 14 | 62.2 | 82.1 | 16.1 | 159 | +0.99 | -0.30 | 50.0 | -4.58 (2021) | -0.03 | -1.46/+0.64 | 0.24 | 0.406 |
| Combined debt gate (strict) | 9 | 21.8 | 48.6 | 9.3 | 230 | -5.47 | -5.90 | 33.3 | -10.69 (2024) | -1.63 | -0.06/-7.50 | -1.50 | 0.934 |
| Current ratio < 1.2 block (sens) | 14 | 57.9 | 109.5 | 21.5 | 31 | -1.60 | -1.90 | 50.0 | -6.59 (2018) | 0.09 | -2.50/-1.39 | -0.81 | 0.792 |
| Interest coverage < 2.0 block (sens) | 14 | 63.7 | 70.6 | 13.6 | 149 | -1.91 | -2.80 | 50.0 | -14.70 (2024) | 0.42 | -1.53/-3.68 | -0.61 | 0.730 |
| Net debt/EBITDA > 3.0 block (sens) | 14 | 59.3 | 67.1 | 13.1 | 165 | -1.13 | -1.40 | 50.0 | -5.92 (2019) | 0.80 | +0.04/-2.53 | -0.49 | 0.689 |
| Debt/equity > 3.0 block (sens) | 14 | 64.3 | 84.1 | 16.4 | 155 | +1.25 | -0.20 | 50.0 | -6.58 (2019) | 0.23 | -0.23/-0.19 | 0.29 | 0.386 |
| Combined gate (missing allowed) | 14 | 73.0 | 90.0 | 17.6 | 45 | -1.03 | -1.80 | 50.0 | -13.59 (2024) | 0.41 | -1.75/-1.82 | -0.46 | 0.676 |

Small-cap reading:
- Every primary gate has negative mean and compounded spread. Debt/equity > 2.0
  has a positive mean (+0.99) but still a negative compounded spread (-0.30)
  and is worse than the 15-year baseline on comp; it is not a reliable result.
- The strict combined gate is testable in only 9 years (2011-2015 and 2021 have
  a top fifth below 8 names). Its mean and compounded spread are far worse than
  the baseline.
- Missing allowed improves the combined result relative to strict but still
  leaves mean -1.03 and compounded -1.80, and worsens the worst year to
  -13.59%.

## 4. Blocked counts and data-filter effect

`Pass scored%` is the gate pass share among rows with a complete frozen score.
`Blocked rows` are all panel rows blocked; `Blocked fin rows` are blocked rows
classified as financial. A large part of `Blocked rows` is missing metric data,
not an observed threshold breach.

### Large caps

| Condition | Blocked rows | Blocked fin rows | Blocked baseline holdings | PassAll% | Pass scored% |
|---|---:|---:|---:|---:|---:|
| Current ratio < 1.0 | 2,702 | 831 | 123 | 60.4 | 77.5 |
| Interest coverage < 3.0 | 2,773 | 0 | 405 | 59.4 | 57.0 |
| Net debt/EBITDA > 3.5 | 2,185 | 0 | 275 | 68.0 | 68.4 |
| Debt/equity > 2.0 | 1,888 | 301 | 182 | 72.3 | 76.2 |
| Combined strict | 4,886 | 890 | 501 | 28.4 | 37.8 |
| Current ratio < 1.2 | 3,441 | 934 | 180 | 49.6 | 65.9 |
| Interest coverage < 2.0 | 2,415 | 0 | 398 | 64.6 | 60.8 |
| Net debt/EBITDA > 3.0 | 2,418 | 0 | 283 | 64.6 | 64.8 |
| Debt/equity > 3.0 | 1,580 | 267 | 179 | 76.8 | 81.2 |
| Combined missing allowed | 2,390 | 118 | 101 | 65.0 | 68.8 |

### Mid caps

| Condition | Blocked rows | Blocked fin rows | Blocked baseline holdings | PassAll% | Pass scored% |
|---|---:|---:|---:|---:|---:|
| Current ratio < 1.0 | 884 | 293 | 13 | 67.3 | 90.9 |
| Interest coverage < 3.0 | 1,106 | 0 | 155 | 59.0 | 59.7 |
| Net debt/EBITDA > 3.5 | 957 | 0 | 130 | 64.6 | 65.6 |
| Debt/equity > 2.0 | 794 | 121 | 118 | 70.6 | 73.3 |
| Combined strict | 1,941 | 321 | 212 | 28.1 | 39.8 |
| Current ratio < 1.2 | 1,082 | 297 | 26 | 59.9 | 83.7 |
| Interest coverage < 2.0 | 938 | 0 | 149 | 65.3 | 64.5 |
| Net debt/EBITDA > 3.0 | 1,065 | 0 | 134 | 60.6 | 61.6 |
| Debt/equity > 3.0 | 682 | 121 | 118 | 74.7 | 77.6 |
| Combined missing allowed | 915 | 2 | 44 | 66.1 | 70.6 |

### Small caps

| Condition | Blocked rows | Blocked fin rows | Blocked baseline holdings | PassAll% | Pass scored% |
|---|---:|---:|---:|---:|---:|
| Current ratio < 1.0 | 1,247 | 733 | 21 | 61.8 | 94.1 |
| Interest coverage < 3.0 | 1,346 | 0 | 153 | 58.8 | 52.7 |
| Net debt/EBITDA > 3.5 | 1,258 | 0 | 165 | 61.5 | 56.5 |
| Debt/equity > 2.0 | 1,233 | 341 | 159 | 62.2 | 66.3 |
| Combined strict | 2,553 | 768 | 230 | 21.8 | 35.2 |
| Current ratio < 1.2 | 1,375 | 744 | 31 | 57.9 | 88.7 |
| Interest coverage < 2.0 | 1,186 | 0 | 149 | 63.7 | 57.3 |
| Net debt/EBITDA > 3.0 | 1,328 | 0 | 165 | 59.3 | 54.3 |
| Debt/equity > 3.0 | 1,167 | 325 | 155 | 64.3 | 67.9 |
| Combined missing allowed | 881 | 32 | 45 | 73.0 | 73.7 |

Key observations:
- Interest coverage and net debt/EBITDA block **zero** financial rows because
  the financial exemption is applied, but they block many non-financial rows
  and baseline holdings where the required fact is missing.
- Current ratio and debt/equity have no financial exemption. Current ratio
  blocks most large and small financial rows mainly because financials often do
  not report current assets/liabilities; debt/equity blocks financial rows with
  negative, zero or missing equity.
- The strict combined gate blocks about two-thirds of large-cap holdings and
  about half to three-quarters of baseline holdings in mid/small caps. That is
  a coverage/eligibility effect more than a demonstrated risk screen.

## 5. Yearly counts for the combined strict gate

The combined strict gate is testable in all 16 large-cap years, 12 mid-cap
years (2017 and 2021 skipped) and 9 small-cap years (2011-2015 and 2021
skipped). Large-cap counts:

| Year | Base eligible | Gate eligible | Base holdings | Gate holdings | Blocked baseline holdings | Financial rows |
|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 142 | 50 | 28 | 10 | 20 | 49 |
| 2011 | 213 | 83 | 42 | 16 | 32 | 61 |
| 2012 | 228 | 89 | 45 | 17 | 32 | 61 |
| 2013 | 237 | 90 | 47 | 18 | 30 | 59 |
| 2014 | 237 | 103 | 47 | 20 | 27 | 61 |
| 2015 | 239 | 102 | 47 | 20 | 29 | 61 |
| 2016 | 246 | 93 | 49 | 18 | 31 | 67 |
| 2017 | 246 | 87 | 49 | 17 | 30 | 70 |
| 2018 | 256 | 90 | 51 | 18 | 35 | 72 |
| 2019 | 256 | 95 | 51 | 19 | 32 | 72 |
| 2020 | 272 | 98 | 54 | 19 | 32 | 72 |
| 2021 | 275 | 95 | 55 | 19 | 32 | 69 |
| 2022 | 274 | 112 | 54 | 22 | 33 | 70 |
| 2023 | 271 | 105 | 54 | 21 | 32 | 69 |
| 2024 | 281 | 108 | 56 | 21 | 34 | 70 |
| 2025 | 274 | 92 | 54 | 18 | 40 | 72 |

In testable years, mid-cap gate eligible names range from 42 to 58 a year
(average 49.6), and small-cap gate eligible names range from 43 to 57 a year
(average 48.6). The yearly gate-hold count drops to 0 in the skipped years
because the top fifth falls below the 8-name floor.

## 6. Caveats

- **The panels are 2010-2025, not 20 years.** Large caps have 16 yearly
  observations, mid 14, small 15. The strict combined gate has only 12 mid and
  9 small testable years. Multiple gates and sensitivities were tested; no
  p-value is corrected for multiple testing, and the one result below 0.05
  (large debt/equity > 3.0, p 0.048) is a single uncorrected cell, not a robust
  finding.
- **Metric reconstruction is a proxy.** It uses saved `hf_slim` and `hf_wide`
  facts with point-in-time filing cutoffs, not the official panel builder.
  Validation found 3 mismatched sample rows out of 36 (3 of 205 compared
  fields), consistent with tag and 52/53-week fiscal-end differences. The
  remaining rows were not exhaustively audited against `annual_facts`.
- **Missing data drives the result.** With strict fail-closed gates, names
  missing debt or coverage inputs are excluded regardless of credit quality.
  The missing-allowed sensitivity changes results materially (for example,
  large-cap combined mean +1.84 strict vs +2.34 missing allowed). Do not
  interpret a higher spread from a strict gate as proof of a risk signal when
  the gate also removes data-poor names.
- **Financial exemption is broad and backward-looking.** The sector map is the
  union of current/pit sector labels applied to 2010-2025. It includes asset
  managers, credit services and other financials, not only banks and insurers.
  Current ratio and debt/equity still apply to financials; that is why those
  gates block many financial rows.
- **Definitions differ from some app columns.** Debt/equity here is
  interest-bearing short- plus long-term debt divided by total equity, not total
  liabilities divided by equity. Interest coverage is EBIT divided by absolute
  interest expense; net debt/EBITDA uses EBIT plus D&A and cash and equivalents.
  A different tag mapping or definition could change individual names.
- **No intra-year path.** `Worst` and down capture are annual proxies. A
  refinancing crisis, covenant breach or liquidity squeeze inside the holding
  year cannot be seen.
- **Benchmark changes with the gate.** Spreads are against eligible names, so a
  gate can improve its spread by removing weak or data-poor names from the
  eligible pool. Compare `Mean`, `Comp`, `Worst`, `BlockHold` and the baseline
  together.
- **Costs and turnover.** Gates are applied before the yearly top fifth with
  10 bp a side and the standard 8-name floor. No extra switching cost beyond
  the standard cost is added.

## 7. Conclusion

The saved data can now test the debt and liquidity gates that the panels
previously lacked, but the evidence does **not** support adding them as hard
buy-zone gates. Large-cap interest coverage and debt/equity show some
mean-return improvement, but they lose in mid/small caps, worsen drawdown
proxies, and depend heavily on missing-data exclusions. Net debt/EBITDA and
current ratio do not hold up consistently. The combined strict gate is
especially damaging to holdings, testability and worst-year results.

The frozen formula, buy-zone tests and app behavior should stay unchanged. If
debt metrics are revisited, the next step is better point-in-time coverage and a
pre-registered definition of how missing evidence is handled, preferably on a
new sample or forward record — not more threshold tuning on this 2010-2025
panel.

## Reproduce

```bash
.venv/bin/python scratch/buyzone_debt_gates.py
```

The script prints all tables, coverage distributions, validation results,
yearly combined-gate counts and blocked-row counts. It writes no files and
changes no frozen or existing files.
