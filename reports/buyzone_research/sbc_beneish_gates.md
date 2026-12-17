# SBC and Beneish gates on the 2010-2025 panels

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank, buy-zone
test, report, panel, scan or app file was changed.

Files:
- `scratch/buyzone_sbc_beneish.py`
- `reports/buyzone_research/sbc_beneish_gates.md`

## Short answer

1. **The Beneish reconstruction is validated.** On the overlap with the current
   scan, the companyfacts source matches the app's `Beneish M-Score` on
   **325 of 325** rows (100%; rounded to two decimals). The `hf_wide` fallback is
   less faithful: 129 of 182 rows (70.9%), because that table lacks some of the
   app's tag fallbacks, such as separate SG&A components and some D&A tags.
   Companyfacts is therefore the primary source in the panel tests.

2. **Beneish as a hard block is not supported and is dominated by missing data.**
   Under strict fail-closed, the large-cap mean spread rises from **+2.95** to
   **+3.37** and compounded spread from **+2.40** to **+2.80**, but the
   worst-year loss worsens from **-3.8%** to **-10.0%**, down capture worsens
   from **-0.40** to **+0.99**, and **181 baseline top-fifth holdings** are
   blocked because they lack a score or fail. Allowing missing values to pass,
   the actual red-flag block is only **+3.10** mean / **+2.60** compounded in
   large caps (p 0.065), **-0.91 / -1.10** in mid caps and **-3.71 / -3.40** in
   small caps. The existing app treatment — Beneish as a warning, not a hard
   gate — fits this evidence.

3. **SBC/OCF > 20% is the only gate with a positive large-cap signal, but it is
   not consistent across universes.** In large caps, the strict block gives
   **+3.63** mean / **+3.10** compounded (p 0.061) and a slightly worse worst
   year (-3.9% against -3.8%), but in mid caps it is **-0.35 / -1.30** and in
   small caps it is **+0.42 / -0.50** with a much worse worst year (-10.6%
   against -5.4%). The missing-allowed large-cap version is **+3.58 / +3.00**
   (p 0.062) and lowers the worst year to -2.4%, but still fails in mid and
   small caps. The looser >10% threshold is worse in large and mid caps.

4. **The combined Beneish + SBC gate is not a consistent improvement.** In large
   caps, the strict red-flag + SBC>20% gate gives **+3.88** mean / **+3.10**
   compounded (p 0.071) but worsens the worst year to **-10.3%** and down
   capture to **+1.07** while blocking **280 baseline holdings**. Mid caps are
   negative (`-0.19` mean) and small caps are unchanged in compounded spread
   (`-1.20` against baseline `-1.20`) with a much worse worst year (`-11.1%`).
   The 10% SBC combined gate has only **10 testable small-cap years** and a
   **-19.6%** worst year.

5. **Do not add Beneish or SBC/OCF as hard buy-zone gates from this evidence.**
   No condition clears p < 0.05 before multiple-testing correction. The strict
   Beneish gate in particular mostly measures whether a company has saved
   point-in-time filing data, not whether its accounts are stretched.

## 1. Method

### Panels and baseline

Loaded with `tools/method_search.load`, the same cleaning as
`panel_analysis.md` and `buyzone_survival_panel.md`.

| Universe | File | Rows | Names | Years | Financial rows |
|---|---|---:|---:|---|---:|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 | 1,055 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 | 336 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 | 818 |

Baseline:
- Frozen mix: book/market + gross profit/assets + accruals + Ohlson O, equal
  weight, percentile-ranked inside each year.
- Top fifth of eligible names, equal weight, held one year, **10 bp a side**,
  **8-name floor**.
- A gate is applied **before** the yearly top-fifth ranking.
- `Mean` and `Comp` are mean and compounded yearly spreads after cost against
  the average eligible name. `MeanAll` is against all panel members. `Worst` is
  the worst-year basket return after cost. `Down` is down capture. `1st/2nd` are
  compounded spreads in 2010-2017 and 2018-2025 (mid starts 2012, small 2011).
- `held blocked` counts baseline top-fifth holdings that fail the gate or lack
  required data. This is why strict gates shrink the basket.
- `Input fill%` is the share of rows with the required inputs, treating financial
  rows as exempt from Beneish. For Beneish, raw coverage of non-financial rows is
  shown separately below.

### Beneish M-Score

The formula and tag order are copied from
`android_scanner_app.calculate_beneish_m_score` (8-variable M-score):

```
M = -4.84
    + 0.920 * DSRI + 0.528 * GMI + 0.404 * AQI + 0.892 * SGI
    + 0.115 * DEPI - 0.172 * SGAI + 4.679 * TATA - 0.327 * LVGI
```

Inputs and fallbacks:
- revenue: `RevenueFromContractWithCustomerExcludingAssessedTax`, `Revenues`,
  `SalesRevenueNet`;
- receivables: `AccountsReceivableNetCurrent`, `ReceivablesNetCurrent`;
- gross profit: `GrossProfit`, or revenue minus cost of revenue;
- current assets: `AssetsCurrent`; PP&E: `PropertyPlantAndEquipmentNet`;
  total assets: `Assets`;
- D&A: `DepreciationDepletionAndAmortization`, `DepreciationAndAmortization`,
  `Depreciation`, `DepreciationAmortizationAndAccretionNet`,
  `DepreciationAmortizationAndOther`;
- SG&A: `SellingGeneralAndAdministrativeExpense`, or
  `SellingAndMarketingExpense` + `GeneralAndAdministrativeExpense`;
- current liabilities: `LiabilitiesCurrent`;
- long-term debt: `LongTermDebtNoncurrent`, `LongTermDebt`, or total liabilities
  minus current liabilities when the long-term-debt tag is absent;
- net income: `NetIncomeLoss`, `ProfitLoss`;
- operating cash flow: `NetCashProvidedByUsedInOperatingActivities`.

Point-in-time rules follow `tools/sec_helpers.annual_facts`:
- only forms starting `10-K`, `20-F` or `40-F`;
- only facts with `filed <=` the panel formation date (1 July);
- annual duration facts must cover 330-400 days;
- latest filing wins within one tag and period end; the earlier tag in the list
  wins for the same period end;
- the latest two annual balance-sheet period ends are used; a gap below 330 or
  above 400 days is treated as missing.

Gate thresholds:
- **Beneish > -1.78** (the app's Red Flag threshold) blocks; **> -2.22** (Watch)
  is a fixed sensitivity.
- Financial corporations (banks, insurers, brokers and other financials) are
  **exempt from Beneish**, matching the app; they always pass that check.
- Missing Beneish for a non-financial name fails closed in the strict gate.

### SBC / operating cash flow

Copied from the app's `fetch_sec_xbrl_metrics`:
- SBC: latest annual `ShareBasedCompensation` or
  `AllocatedShareBasedCompensationExpense`.
- Operating cash flow: latest annual
  `NetCashProvidedByUsedInOperatingActivities`.
- Ratio = SBC / OCF, in percent. The primary block is **> 20%**; **> 10%** is a
  fixed sensitivity.
- If OCF <= 0 and SBC > 0, the name is blocked. If OCF <= 0 and SBC <= 0, it
  passes the SBC check (there is no positive stock pay to compare).
- Missing SBC or OCF fails closed in the strict gate.
- Unlike Beneish, the SBC gate is applied to all sectors, including financials.
- `latest annual` means each tag's own latest annual period known at the panel
  date, exactly as the app computes `SEC SBC %`. This can pair a different year
  for SBC and OCF if a tag lags; the app does the same.

### Data sources and missing-data sensitivity

- Primary: saved companyfacts `cache/facts_<CIK>.json`. The file is parsed once
  per CIK and only the needed us-gaap tags are kept.
- Fallback: `cache/hf_wide.parquet` for CIKs without a saved companyfacts file,
  using the latest values known at the panel date and the same formulas where
  the tags map cleanly.
- `CIK` is mapped from membership active at the panel date, with a unique-ticker
  fallback, using the same mapping as `financial_survival_gates.md`.
- Strict primary gates fail closed on missing required fields. For every
  condition, a clearly labelled **missing allowed** sensitivity lets missing
  values pass, so only actual observed signals block.

## 2. Validation against the current scan

Validation is on the fixed overlap of the current scan with CIKs covered by the
panel data sources (1,797 covered CIKs). Scan values are rounded to two decimals
for Beneish and one decimal for SBC; matching uses the same rounding tolerance.

| Metric | Compared | Match within rounding | Missing | Median abs diff | By source |
|---|---:|---:|---:|---:|---|
| Beneish M-Score | 519 | 454 (87.5%) | 12 | 0.003 | companyfacts 325/325 (100%); hf_wide 129/182 (70.9%) |
| SEC SBC % | 1,644 | 1,567 (95.3%) | 35 | 0.00 | companyfacts 1,056/1,058 (99.8%); hf_wide 511/551 (92.7%) |

Beneish mismatches are concentrated in the `hf_wide` fallback (for example SBH
-2.60 against scan -2.70, WDFC -2.44 against -2.69); the companyfacts source
has no mismatches. This is why companyfacts is used first and `hf_wide` is only
a fallback. The fallback covers names with no saved companyfacts JSON; its lower
fidelity is a limitation of those rows.

## 3. Coverage

Beneish is exempt for financial rows. The table shows non-financial row
coverage as well as the gate input fill that includes the financial exemption.

| Universe | Rows | Financial rows (Beneish exempt) | Non-financial rows | Beneish available, non-financial | SBC available | Gate input fill: Beneish | Gate input fill: SBC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Large | 6,824 | 1,055 | 5,769 | 3,147 (54.5%) | 6,298 (92.3%) | 61.6% | 92.3% |
| Mid | 2,700 | 336 | 2,364 | 1,378 (58.3%) | 2,479 (91.8%) | 63.5% | 91.8% |
| Small | 3,265 | 818 | 2,447 | 1,496 (61.1%) | 3,060 (93.7%) | 70.9% | 93.7% |

Raw source counts (including financial rows for Beneish):

| Universe | Beneish companyfacts | Beneish hf_wide | Beneish missing | SBC companyfacts | SBC hf_wide | SBC missing |
|---|---:|---:|---:|---:|---:|---:|
| Large | 2,159 | 1,068 | 3,597 | 6,127 | 171 | 526 |
| Mid | 507 | 883 | 1,310 | 1,311 | 1,168 | 221 |
| Small | 390 | 1,134 | 1,741 | 1,202 | 1,858 | 205 |

The large cap sample has much better companyfacts coverage than mid and small.
The mid and small panels rely more on the less faithful `hf_wide` fallback.

## 4. Results

### Large caps (2010-2025)

`Held blocked` includes rows that fail the gate or lack required data under the
strict version; for missing-allowed rows it counts only observed failures.

| Condition | Yrs | Input fill% | Pass% | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | Held blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 16 | 100.0 | 100.0 | 246.7 | 48.9 | +2.95 | +3.56 | +2.40 | 56.2 | -3.77 (2021) | -0.40 | +2.97/+1.94 | 1.37 | 0.086 | 0 |
| Beneish > -1.78 block (strict) | 16 | 61.6 | 59.8 | 185.2 | 36.6 | +3.37 | +4.34 | +2.80 | 62.5 | -9.97 (2021) | 0.99 | +3.37/+2.16 | 1.65 | 0.050 | 181 |
| Beneish > -2.22 block (strict) | 16 | 61.6 | 56.7 | 172.4 | 33.9 | +3.01 | +4.22 | +2.30 | 62.5 | -9.55 (2021) | 0.98 | +2.35/+2.20 | 1.31 | 0.095 | 205 |
| SBC/OCF > 20% block (strict) | 16 | 92.3 | 84.5 | 211.4 | 41.8 | +3.63 | +3.53 | +3.10 | 62.5 | -3.89 (2021) | -0.05 | +3.10/+3.12 | 1.55 | 0.061 | 150 |
| SBC/OCF > 10% block (strict) | 16 | 92.3 | 74.5 | 181.3 | 35.7 | +3.04 | +2.47 | +2.40 | 50.0 | -4.28 (2019) | 0.61 | +3.26/+1.62 | 1.24 | 0.107 | 301 |
| Combined red Beneish or SBC>20% (strict) | 16 | 58.9 | 51.6 | 164.4 | 32.4 | +3.88 | +4.14 | +3.10 | 62.5 | -10.30 (2021) | 1.07 | +2.90/+3.31 | 1.47 | 0.071 | 280 |
| Combined red Beneish or SBC>10% (strict) | 16 | 58.9 | 44.5 | 140.0 | 27.6 | +3.43 | +3.17 | +2.60 | 43.8 | -7.99 (2021) | 1.05 | +3.37/+1.83 | 1.29 | 0.098 | 407 |
| Beneish > -1.78 block (missing allowed) | 16 | 61.6 | 98.3 | 239.6 | 47.6 | +3.10 | +3.72 | +2.60 | 62.5 | -3.83 (2021) | 0.45 | +3.04/+2.22 | 1.51 | 0.065 | 10 |
| SBC/OCF > 20% block (missing allowed) | 16 | 92.3 | 92.2 | 223.5 | 44.2 | +3.58 | +3.39 | +3.00 | 56.2 | -2.40 (2021) | 0.11 | +3.32/+2.76 | 1.54 | 0.062 | 101 |
| SBC/OCF > 10% block (missing allowed) | 16 | 92.3 | 82.3 | 193.4 | 38.2 | +2.91 | +2.27 | +2.30 | 50.0 | -5.56 (2019) | 0.55 | +3.33/+1.32 | 1.20 | 0.115 | 252 |
| Combined red Beneish or SBC>20% (missing allowed) | 16 | 58.9 | 91.0 | 218.9 | 43.4 | +3.60 | +3.49 | +3.00 | 56.2 | -2.94 (2021) | 0.22 | +3.51/+2.55 | 1.56 | 0.060 | 109 |
| Combined red Beneish or SBC>10% (missing allowed) | 16 | 58.9 | 81.3 | 189.4 | 37.4 | +2.79 | +2.20 | +2.20 | 50.0 | -5.56 (2019) | 0.62 | +3.33/+1.04 | 1.15 | 0.126 | 260 |

Large-cap reading:
- Strict Beneish red flag raises the mean and compounded spread, but it blocks
  **181** baseline holdings, and the result is dominated by whether a row has
  Beneish data. It also raises the worst-year loss from -3.8% to -10.0% and
  turns down capture from negative to positive. The missing-allowed actual
  red-flag block is much smaller: +0.15 points of mean spread and 10 blocked
  holdings; p 0.065.
- SBC>20% strict and missing-allowed are the closest to a positive result in
  large caps: mean about +0.6 points above baseline, compounded about +0.6
  points, and p about 0.06. The missing-allowed version also lowers the worst
  year to -2.4%, while strict is -3.9% against baseline -3.8%. This does not
  carry to the other two universes, and the p-value does not clear 0.05.
- The combined gate's high large-cap mean comes with worse drawdown proxies and
  a much smaller basket. It is not a free improvement.

### Mid caps (2012-2025)

| Condition | Yrs | Input fill% | Pass% | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | Held blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 14 | 100.0 | 100.0 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.02 | 0.493 | 0 |
| Beneish > -1.78 block (strict) | 14 | 63.5 | 61.0 | 91.4 | 17.9 | +0.82 | +1.05 | +0.80 | 42.9 | -12.25 (2021) | 0.67 | +2.27/-0.28 | 0.32 | 0.373 | 77 |
| Beneish > -2.22 block (strict) | 14 | 63.5 | 56.4 | 83.0 | 16.4 | +1.09 | +0.88 | +1.00 | 42.9 | -12.49 (2021) | 0.69 | +1.53/+0.56 | 0.47 | 0.318 | 89 |
| SBC/OCF > 20% block (strict) | 14 | 91.8 | 78.3 | 94.9 | 18.6 | -0.35 | -0.66 | -1.30 | 35.7 | -19.16 (2021) | 1.57 | -2.44/-0.53 | -0.13 | 0.551 | 75 |
| SBC/OCF > 10% block (strict) | 14 | 91.8 | 66.0 | 75.9 | 14.8 | -0.86 | -0.90 | -2.00 | 42.9 | -19.27 (2021) | 1.53 | -0.84/-2.81 | -0.28 | 0.611 | 128 |
| Combined red Beneish or SBC>20% (strict) | 14 | 58.3 | 47.3 | 72.6 | 14.2 | -0.19 | -0.64 | -0.40 | 28.6 | -17.30 (2021) | 1.44 | +1.19/-1.60 | -0.06 | 0.526 | 142 |
| Combined red Beneish or SBC>10% (strict) | 14 | 58.3 | 38.4 | 57.2 | 11.1 | -0.55 | -0.18 | -0.90 | 35.7 | -17.15 (2021) | 1.54 | +4.62/-4.73 | -0.18 | 0.572 | 183 |
| Beneish > -1.78 block (missing allowed) | 14 | 63.5 | 97.6 | 115.7 | 22.8 | -0.91 | -0.58 | -1.10 | 42.9 | -15.11 (2021) | 0.97 | -1.24/-1.05 | -0.38 | 0.648 | 7 |
| SBC/OCF > 20% block (missing allowed) | 14 | 91.8 | 86.5 | 99.1 | 19.4 | -0.29 | -0.49 | -1.20 | 35.7 | -19.59 (2021) | 1.53 | -3.10/+0.17 | -0.10 | 0.541 | 68 |
| SBC/OCF > 10% block (missing allowed) | 14 | 91.8 | 74.1 | 80.2 | 15.6 | -0.87 | -0.79 | -1.90 | 28.6 | -18.96 (2019) | 1.86 | -0.69/-2.77 | -0.29 | 0.613 | 121 |
| Combined red Beneish or SBC>20% (missing allowed) | 14 | 58.3 | 85.0 | 96.4 | 18.8 | -1.86 | -2.70 | -2.30 | 28.6 | -19.61 (2021) | 1.49 | -2.75/-1.98 | -0.80 | 0.787 | 73 |
| Combined red Beneish or SBC>10% (missing allowed) | 14 | 58.3 | 73.1 | 78.4 | 15.2 | -1.98 | -2.42 | -2.60 | 35.7 | -18.96 (2019) | 1.86 | -0.49/-4.06 | -0.74 | 0.770 | 124 |

Mid-cap reading:
- Strict Beneish red/watch improves the mean over the very weak baseline
  (+0.04), but the p-values are 0.32-0.37, the worst year is still a -12% to
  -12.5% loss, and the gate blocks 77-89 baseline holdings. Allowing missing data
  turns Beneish negative and actual red flags add little.
- Every SBC and combined gate is negative in mid caps on mean and compounded
  spread, and makes the 2021 worst-year loss worse than the baseline -15.1%.

### Small caps (2011-2025)

Most strict gates and several missing-allowed gates skip 2011 because the
eligible count falls below the 8-name floor (14 testable years instead of 15).
The combined red + SBC>10% strict gate has only **10 testable years**. The
baseline row is the 15-year result. The same 2012-2025 window baseline in
`survival_gates_panel.md` is mean -1.39 and compounded -1.70, p 0.752, so
14-year rows should be read against that weaker baseline. Skipped years are in
the breakdown below.

| Condition | Yrs | Input fill% | Pass% | Avg elig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | Held blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 15 | 100.0 | 100.0 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | -0.50 | 0.692 | 0 |
| Beneish > -1.78 block (strict) | 14 | 70.9 | 68.3 | 98.9 | 19.4 | -1.70 | +1.24 | -1.80 | 35.7 | -7.67 (2018) | 0.20 | -0.36/-2.89 | -0.70 | 0.758 | 53 |
| Beneish > -2.22 block (strict) | 14 | 70.9 | 63.3 | 88.1 | 17.2 | +0.42 | +2.79 | +0.00 | 64.3 | -7.87 (2021) | 0.40 | +1.40/-0.95 | 0.16 | 0.436 | 73 |
| SBC/OCF > 20% block (strict) | 14 | 93.7 | 74.0 | 87.3 | 17.0 | +0.42 | +1.47 | -0.50 | 64.3 | -10.59 (2018) | 0.75 | +0.10/-0.93 | 0.16 | 0.438 | 85 |
| SBC/OCF > 10% block (strict) | 14 | 93.7 | 57.5 | 59.6 | 11.5 | +3.50 | +3.28 | +2.30 | 57.1 | -11.67 (2024) | 0.05 | +0.26/+3.76 | 1.04 | 0.150 | 162 |
| Combined red Beneish or SBC>20% (strict) | 14 | 66.3 | 50.0 | 70.2 | 13.6 | +0.22 | +0.37 | -1.20 | 50.0 | -11.09 (2024) | 1.11 | +0.45/-2.45 | 0.06 | 0.475 | 127 |
| Combined red Beneish or SBC>10% (strict) | 10 | 66.3 | 38.0 | 52.0 | 10.0 | +6.60 | +4.36 | +4.40 | 70.0 | -19.63 (2024) | -0.11 | +9.19/+3.20 | 1.25 | 0.106 | 190 |
| Beneish > -1.78 block (missing allowed) | 14 | 70.9 | 97.4 | 116.9 | 23.0 | -3.71 | -0.95 | -3.40 | 28.6 | -6.96 (2018) | 0.42 | -2.14/-4.27 | -1.75 | 0.960 | 7 |
| SBC/OCF > 20% block (missing allowed) | 14 | 93.7 | 80.2 | 91.9 | 17.9 | +0.01 | +0.94 | -1.10 | 64.3 | -11.62 (2018) | 0.75 | -0.88/-1.27 | 0.00 | 0.499 | 64 |
| SBC/OCF > 10% block (missing allowed) | 14 | 93.7 | 63.8 | 64.2 | 12.4 | +2.60 | +2.26 | +0.90 | 57.1 | -13.68 (2024) | 0.65 | -2.10/+3.26 | 0.72 | 0.237 | 141 |
| Combined red Beneish or SBC>20% (missing allowed) | 14 | 66.3 | 78.9 | 88.9 | 17.4 | -2.23 | -1.96 | -2.60 | 57.1 | -11.38 (2018) | 0.74 | -1.58/-3.30 | -0.76 | 0.778 | 69 |
| Combined red Beneish or SBC>10% (missing allowed) | 14 | 66.3 | 63.1 | 62.6 | 12.1 | -0.50 | -1.84 | -1.10 | 50.0 | -13.68 (2024) | 0.64 | -2.67/+0.07 | -0.13 | 0.550 | 146 |

Small-cap reading:
- The small panel is already negative for the frozen mix. Beneish red strict and
  missing-allowed are worse than baseline, with p 0.76 and 0.96.
- SBC>20% strict is close to flat mean and worse compounded spread, with a much
  worse worst year (-10.6%). SBC>10% looks stronger on mean but has only 14
  years, p 0.150, and a -11.7% worst year. The combined red+10% row has 10
  testable years and a -19.6% worst year; it is not a reliable result.
- 2011 skip detail: the primary combined red+20% strict gate has 16 eligible
  names in 2011 and top quintile 3, below the 8-name floor. Most 14-year rows
  skip the same year.

### Block breakdown, strict primary gates

`Actual` = observed signal fail. `Missing` = missing required input (for combined
gates, this counts any missing input and can overlap actual fails; for individual
Beneish and SBC gates the two are disjoint). `Frozen eligible blocked` = blocked
rows with a complete frozen score. `Held blocked` = blocked baseline top-fifth
holdings.

| Universe | Condition | Actual | Missing | Frozen eligible blocked | Held blocked | Fin blocked | Non-fin blocked | Skipped yrs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Large | Beneish > -1.78 strict | 119 | 2,622 | 984 | 181 | 0 | 2,741 | 0 |
| Large | Beneish > -2.22 strict | 331 | 2,622 | 1,189 | 205 | 0 | 2,953 | 0 |
| Large | SBC/OCF > 20% strict | 533 | 526 | 564 | 150 | 223 | 836 | 0 |
| Large | SBC/OCF > 10% strict | 1,211 | 526 | 1,046 | 301 | 311 | 1,426 | 0 |
| Large | Combined red + SBC>20% strict | 612 | 2,922 | 1,316 | 280 | 223 | 3,081 | 0 |
| Large | Combined red + SBC>10% strict | 1,279 | 2,922 | 1,707 | 407 | 311 | 3,477 | 0 |
| Mid | Beneish > -1.78 strict | 66 | 986 | 403 | 77 | 0 | 1,052 | 0 |
| Mid | Beneish > -2.22 strict | 190 | 986 | 521 | 89 | 0 | 1,176 | 0 |
| Mid | SBC/OCF > 20% strict | 364 | 221 | 355 | 75 | 96 | 489 | 0 |
| Mid | SBC/OCF > 10% strict | 698 | 221 | 620 | 128 | 114 | 805 | 0 |
| Mid | Combined red + SBC>20% strict | 404 | 1,186 | 666 | 142 | 96 | 1,328 | 0 |
| Mid | Combined red + SBC>10% strict | 726 | 1,186 | 882 | 183 | 114 | 1,548 | 0 |
| Small | Beneish > -1.78 strict | 85 | 951 | 351 | 53 | 0 | 1,036 | 1 |
| Small | Beneish > -2.22 strict | 246 | 951 | 506 | 73 | 0 | 1,197 | 1 |
| Small | SBC/OCF > 20% strict | 645 | 205 | 516 | 85 | 185 | 665 | 1 |
| Small | SBC/OCF > 10% strict | 1,183 | 205 | 911 | 162 | 255 | 1,133 | 1 |
| Small | Combined red + SBC>20% strict | 689 | 1,183 | 759 | 127 | 185 | 1,447 | 1 |
| Small | Combined red + SBC>10% strict | 1,206 | 1,183 | 1,082 | 190 | 255 | 1,770 | 5 |

Under the missing-allowed version, the number of blocked baseline holdings drops
to 10 for Beneish red and 101 for SBC>20% in large caps, and to 7 and 64 in small
caps. The gap between strict and missing-allowed is therefore large and is the
main reason strict Beneish results look better in some panels.

## 5. Interpretation

- **The app's existing warning-only treatment of Beneish is supported.** The
  actual red-flag signal is rare in large caps (119 rows) and missing for a large
  share of non-financial rows. Treating a missing score as a hard fail removes
  many ordinary holdings, which changes the backtest through coverage rather
  than through accounting risk.
- **The SBC>20% signal is a candidate, not a rule.** It has a modest positive
  large-cap spread and better worst year, but it fails in mid and small caps and
  its p-value is above 0.05 even before multiple-testing correction. The 10%
  threshold is too strict and generally hurts.
- **The combined gate is not a consistent solution.** It inherits Beneish's
  missing-data cost and does not improve mid or small caps. Its apparent large-cap
  return gain comes with worse drawdown proxies and a much smaller basket.
- **Financial-sector exemption matters for Beneish.** Without it, banks and
  insurers would mostly fail closed because Beneish is not meaningful for them.
  The SBC gate is applied to financials in this test; financial rows are a large
  part of the blocked count in large caps (223 of 1,055 financial rows under the
  strict SBC>20% gate), so a financial-sector treatment for SBC also deserves
  separate review before any use.

## 6. Caveats

- **2010-2025 only.** Large has 16 yearly observations; mid 14; small 14-15
  after the 8-name floor. The combined red+SBC>10% small result has only 10
  years. No result is statistically strong.
- **Missing data is not random.** Non-financial Beneish coverage is only
  54.5-61.1% depending on universe; strict fail-closed gates therefore select on
  filing-data availability. `hf_wide` fallback is less faithful than
  companyfacts and is used more in mid and small panels. The current scan itself
  has Beneish for only 1,451 of 6,536 rows.
- **The scan validation is on the covered overlap, not the whole scan.** The
  comparison covers 519 Beneish rows and 1,644 SBC rows whose CIKs are present in
  the panel data sources; it is not a full-market validation.
- **SBC uses the app's tag-latest rule.** If SBC and OCF have different latest
  annual period ends, the ratio uses those different years, matching the app's
  `SEC SBC %` behavior. This is a minor consistency risk.
- **Beneish is a screen, not proof of manipulation.** The app already warns that
  the M-score flags many honest companies on its own. This test does not change
  that interpretation.
- **No intra-year path.** The panels have one forward return per year and no
  quarterly filing path. A fundamental exit after a later 10-Q was not tested.
- **Sector maps are current labels applied backwards.** Financial classification
  is the union of saved maps; historical sector changes are not point-in-time.
- **Multiple comparisons.** Eleven conditions were tested on each of three
  universes; p-values are one-sided and not corrected. None is below 0.05.
- **Not tested:** fair-value or analyst-target gates, current ratio, interest
  coverage, net debt/EBITDA, bank/insurer capital, and filing-event exits are
  outside this file's scope. No rule is promoted.

## 7. Conclusion

Keep the frozen mix unchanged and keep Beneish as a warning in the app. Do not
add Beneish > -1.78 or SBC/OCF > 20% as hard buy-zone gates on this evidence.

If a follow-up is desired, pre-register **SBC/OCF > 20% in large caps only** for
an out-of-sample test on point-in-time data, and treat it as a candidate, not a
rule. Before using any Beneish or SBC gate in production, fill the historical
coverage gap (especially mid and small caps) and resolve how financial-sector
SBC/OCF should be treated.

## Reproduce

```bash
.venv/bin/python scratch/buyzone_sbc_beneish.py
```

The script reads the saved panels, saved companyfacts JSON, `cache/hf_wide.parquet`
and the current scan, prints the tables and validation above, and writes no data.
On this machine the full run takes about 1 minute 50 seconds, mostly reading the
saved companyfacts JSON files.
