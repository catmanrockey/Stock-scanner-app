# Financial-sector survival gates on the 2010-2025 panels

Research only, 2026-12-17. No frozen signal, weight, score, rank, buy-zone test,
report, panel, scan or app file was changed.

Files:
- `scratch/buyzone_financial_gates.py`
- `reports/buyzone_research/financial_survival_gates.md`

## Bottom line

- **The saved panels can test a financial-sector bank-run proxy and a
  reconstructed equity/assets gate, but the frozen mix gives them almost no
  room to act.** The frozen four-signal score needs gross profit/assets, Ohlson
  O, accruals and book/market. Only 0-9 financial names a year have all four, so
  a financial-only top-fifth basket never reaches the 8-name floor in any
  universe.
- **Global gates before the frozen top-fifth leave the basket essentially
  unchanged.** The bank-run proxy (`roa > 0` and `cfo_a < 0`) blocked 43 large,
  9 mid and 41 small financial rows. It blocked **zero** baseline top-fifth
  holdings in all three panels. The small-cap basket is identical to baseline;
  the large-cap change is only +0.02 mean and +0.10 compounded spread, and the
  large-cap basket holds the same financial names. Mid changes by rounding of
  the top-quintile count, not by excluding a held name.
- **The bank-run proxy did not help the separate all-financial equal-weight
  diagnostic.** Pass-basket return was below the all-financial baseline in all
  three universes: large -0.25, mid -0.07, small -0.30 points a year on average,
  with only 0.6-2.7 blocked names a year. This is a small diagnostic, not a
  proven refutation.
- **The reconstructed equity/assets <7% gate also blocked no baseline
  holding.** It blocked 103 large, 7 mid and 20 small financial rows on the
  actual signal, plus 3, 5 and 7 missing-data rows under fail-closed. Large banks
  had no <7% observations in 2010-2025; the large blocks were mostly insurers
  (37) and other financials (69). The global gate results are effectively the
  baseline.
- **Current 24 IN BUY ZONE snapshot:** five financial names (EZPW, MCY, SEIC,
  FCFS, EVR). None has `Risk: Debt Danger` set. MCY is an insurer with missing
  Altman Z; Interest Coverage is missing for four of the five. The current scan
  does not contain `roa`, `cfo_a` or historical equity/assets, so the two new
  gates cannot be computed on the snapshot without a fresh facts pass. This
  report does not change the scan or add them as hard gates.

## 1. Method

Panels are loaded with `tools/method_search.load`, the same cleaning as
`reports/buyzone_research/panel_analysis.md`: drop rows without `fwd`, remove
extreme `bm`, `ey` and `sy` outliers, and clip the stated bands. The baseline is
the frozen mix (book/market + gross profit/assets + accruals + Ohlson O, equal
weight), ranked inside each year, top fifth, equal weight, one-year hold,
10 bp a side, 8-name floor. `scratch/buyzone_panel.run_condition` is reused
directly.

Baseline check matches `panel_analysis.md` and `scratch/buyzone_panel_results.json`:

| Universe | Years | Avg eligible | Avg holdings | Mean spread | Compounded spread | Hit rate | Worst year |
|---|---:|---:|---:|---:|---:|---:|---:|
| Large | 16 | 246.7 | 48.9 | +2.95 | +2.40 | 56.2% | -3.77 (2021) |
| Mid | 14 | 120.2 | 23.6 | +0.04 | -0.40 | 42.9% | -15.10 (2021) |
| Small | 15 | 117.2 | 23.1 | -0.98 | -1.20 | 46.7% | -5.44 (2018) |

### Pre-specified gates

Each gate is applied **before** the yearly top-fifth. The mask is global, but
only financial names can fail it; non-financial names are always unaffected.
For financial names, a missing required field is a fail (strict fail-closed).

| Gate | Financial name is blocked when |
|---|---|
| `bankrun` | `roa > 0` and `cfo_a < 0` (positive GAAP earnings, negative operating cash flow) |
| `cfo_neg` | `cfo_a < 0` alone |
| `fcf_burn` | `roa > 0` and `fcf_a < 0` |
| `eq_a_7` | equity/assets < 7%, or equity/assets unavailable |
| `eq_a_5` | equity/assets < 5%, or equity/assets unavailable (fixed sensitivity) |

### Sector classification

Saved maps disagree and none is a historical point-in-time sector file. The
financial set is the union of:

- `data/whole_market_scan.csv.gz`: `Sector == "Financial Services"`
- `data/sectors.csv`: `sector == "Financials"`
- `data/sp600_membership.csv`: `sector == "Financials"`
- `data/sp600_membership_pit.csv`: `sector == "Financials"`

Industry labels come first from the saved scan, then the S&P 600 maps. Banks are
industry names containing "Bank"; insurers contain "Insurance" or "Reinsurance"
and not "Broker"; the rest is "other financial". Current sector/industry labels
are applied backwards, so a name that changed classification over 2010-2025 can
be misclassified in this test.

### Reconstructed equity/assets

The saved panels do not carry equity/assets directly. It is rebuilt from saved
SEC facts with no network calls:

- Primary source: `cache/hf_slim.parquet` (Hugging Face facts extract).
- Fallback for missing rows only: saved `cache/facts_<CIK>.json` through
  `tools/facts_sources.annual_facts`.
- Point-in-time rule: only facts with `filed_date <=` the panel date (1 July)
  are used. The annual period end is the mode of the fiscal-year revenue and net
  income facts; balance-sheet assets and equity must sit within 5 days of that
  end. Equity tag order matches `tools/build_panel.py` (`StockholdersEquity`,
  then including-NCI, then common equity).
- CIK comes from membership active at the panel date. A unique-CIK fallback is
  used only when the ticker has exactly one saved CIK; this affected 10 large
  rows, all TROW 2010-2019. No other rows needed fallback.
- Validation: the direct rebuild was compared on 30 rows per panel (90 total)
  against `facts_sources.annual_facts`; **0 mismatches**. A separate 45-row
  cross-check before the final run also had 0 mismatches.
- Missing or unmapped equity/assets is fail-closed for financial names.

## 2. Financial coverage

| Panel | Panel rows | Tickers | Financial tickers | Banks | Insurers | Other financial | Financial rows after load | Industry label known | Equity/assets covered | Missing |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Large | 6,824 | 664 | 87 | 14 | 20 | 53 | 1,055 | 81 | 1,052 (1,027 HF + 25 companyfacts) | 3 |
| Mid | 2,700 | 472 | 50 | 19 | 17 | 14 | 336 | 50 | 331 (331 HF) | 5 |
| Small | 3,265 | 414 | 91 | 48 | 14 | 29 | 818 | 91 | 811 (811 HF) | 7 |

Source overlap (same ticker can appear in more than one map):

| Panel | Scan Financial Services | `sectors.csv` | S&P 600 current | S&P 600 PIT |
|---|---:|---:|---:|---:|
| Large | 72 | 81 | 5 | 2 |
| Mid | 49 | 9 | 9 | 4 |
| Small | 80 | 2 | 77 | 77 |

The union is much better than any single map, especially in the small panel
where `sp600_membership.csv` covers 77 of 91 financial names. In the large panel
the scan covers only 72 of 87; `sectors.csv` adds 9 more. Six large financial
tickers have no industry label in the saved maps (they remain in the broad
financial set and "other financial" bucket, not banks or insurers).

Large-panel banks: BAC, BNY, C, CFG, FHN, FITB, HBAN, JPM, MTB, RF, TFC, USB,
WFC, ZION.

Large-panel insurers: ACGL, AFL, AIG, AIZ, ALL, BRK-B, CB, CINF, EG, GL, GNW,
HIG, L, LNC, MET, PGR, PRU, TRV, UNM, WRB.

## 3. Global gate results

`avgElig` is average names with a frozen score and gate pass; `avgHold` is
average top-fifth holdings. `mean` is mean yearly spread vs eligible names in
points; `meanAll` is vs all panel members; `comp` is compounded spread; `worst`
is worst-year net return; `down` is down capture. `gate pass%` is all rows
passing; `fin pass%` is financial rows passing; `fin blocked` is the number of
financial rows blocked across the sample. Yearly counts are below.

### Large caps (2010-2025)

| Condition | Yrs | AvgElig | AvgHold | Mean | MeanAll | Comp | Hit% | Worst (year) | Down | 1st/2nd | p | Gate pass% | Fin pass% | Fin blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Frozen mix baseline | 16 | 246.7 | 48.9 | +2.95 | +3.56 | +2.40 | 56.2 | -3.77 (2021) | -0.40 | +2.97/+1.94 | 0.086 | 100.0 | 100.0 | 0 |
| bankrun | 16 | 246.5 | 48.9 | +2.97 | +3.56 | +2.50 | 56.2 | -3.77 (2021) | -0.40 | +3.00/+1.94 | 0.085 | 99.4 | 95.9 | 43 |
| cfo_neg | 16 | 246.5 | 48.9 | +2.97 | +3.56 | +2.50 | 56.2 | -3.77 (2021) | -0.40 | +3.00/+1.94 | 0.085 | 99.3 | 95.5 | 48 |
| fcf_burn | 16 | 246.0 | 48.9 | +2.97 | +3.56 | +2.50 | 56.2 | -3.79 (2021) | -0.39 | +2.99/+1.96 | 0.085 | 94.7 | 65.8 | 361 |
| eq_a_7 | 16 | 246.4 | 48.9 | +2.95 | +3.56 | +2.50 | 56.2 | -3.79 (2021) | -0.39 | +2.98/+1.94 | 0.086 | 98.4 | 90.0 | 106 |
| eq_a_5 | 16 | 246.5 | 48.9 | +2.95 | +3.56 | +2.40 | 56.2 | -3.79 (2021) | -0.39 | +2.98/+1.92 | 0.086 | 99.2 | 94.9 | 54 |

Reading: no large-cap gate changes the mean by more than +0.02 points. The
bankrun and cfo_neg baskets hold exactly the baseline financial names in every
year; the small mean change is from eligible-count rounding. Worst year is
unchanged except for a 0.02-point change under fcf_burn, eq_a_7 and eq_a_5.

### Mid caps (2012-2025)

| Condition | Yrs | AvgElig | AvgHold | Mean | MeanAll | Comp | Hit% | Worst (year) | Down | 1st/2nd | p | Gate pass% | Fin pass% | Fin blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Frozen mix baseline | 14 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.493 | 100.0 | 100.0 | 0 |
| bankrun | 14 | 120.1 | 23.5 | -0.10 | +1.07 | -0.50 | 42.9 | -15.10 (2021) | 0.99 | -1.72/+0.31 | 0.516 | 99.7 | 97.3 | 9 |
| cfo_neg | 14 | 120.1 | 23.5 | -0.10 | +1.07 | -0.50 | 42.9 | -15.10 (2021) | 0.99 | -1.72/+0.31 | 0.516 | 99.6 | 96.4 | 12 |
| fcf_burn | 14 | 120.1 | 23.5 | -0.10 | +1.07 | -0.50 | 42.9 | -15.10 (2021) | 0.99 | -1.72/+0.31 | 0.516 | 95.6 | 64.9 | 118 |
| eq_a_7 | 14 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.493 | 99.6 | 96.4 | 12 |
| eq_a_5 | 14 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.493 | 99.7 | 97.6 | 8 |

Reading: the mid-cap bankrun/cfo_neg/fcf_burn mean falls from +0.04 to -0.10.
This is not because a held financial name was blocked: `baselineHoldingsBlocked`
is 0. It is because 2012 eligible count drops from 115 to 114, so the rounded top
quintile falls from 23 to 22 names. With a baseline mean of +0.04 (p 0.493), a
0.14-point change is noise, not a finding.

### Small caps (2011-2025)

| Condition | Yrs | AvgElig | AvgHold | Mean | MeanAll | Comp | Hit% | Worst (year) | Down | 1st/2nd | p | Gate pass% | Fin pass% | Fin blocked |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Frozen mix baseline | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | 0.692 | 100.0 | 100.0 | 0 |
| bankrun | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | 0.692 | 98.7 | 95.0 | 41 |
| cfo_neg | 15 | 117.1 | 23.1 | -0.96 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.51 | 0.690 | 98.7 | 94.7 | 43 |
| fcf_burn | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | 0.692 | 95.4 | 81.8 | 149 |
| eq_a_7 | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | 0.692 | 99.2 | 96.7 | 27 |
| eq_a_5 | 15 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | 0.692 | 99.6 | 98.3 | 14 |

Reading: all small-cap global gates are identical to baseline except a 0.02-point
change in cfo_neg mean. No gate blocks a baseline small-cap financial holding.

## 4. Block breakdown

"Actual signal" is the rule triggering data; "missing data" is fail-closed on an
absent field; "frozen eligible blocked" is the subset that also had a complete
frozen score; "baseline holdings blocked" counts rows actually held in the
baseline top fifth. Subcategory counts are over all blocked financial rows.

| Universe | Gate | Actual signal | Missing data | Frozen eligible blocked | Baseline holdings blocked | Banks | Insurers | Other |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Large | bankrun | 43 | 0 | 3 | 0 | 15 | 3 | 25 |
| Large | cfo_neg | 48 | 0 | 3 | 0 | 17 | 4 | 27 |
| Large | fcf_burn | 32 | 329 | 11 | 0 | 107 | 122 | 132 |
| Large | eq_a_7 | 103 | 3 | 5 | 0 | 0 | 37 | 69 |
| Large | eq_a_5 | 51 | 3 | 3 | 0 | 0 | 8 | 46 |
| Mid | bankrun | 9 | 0 | 1 | 0 | 3 | 2 | 4 |
| Mid | cfo_neg | 12 | 0 | 1 | 0 | 3 | 5 | 4 |
| Mid | fcf_burn | 7 | 111 | 1 | 0 | 36 | 70 | 12 |
| Mid | eq_a_7 | 7 | 5 | 0 | 0 | 6 | 3 | 3 |
| Mid | eq_a_5 | 3 | 5 | 0 | 0 | 5 | 0 | 3 |
| Small | bankrun | 41 | 0 | 0 | 0 | 14 | 5 | 22 |
| Small | cfo_neg | 43 | 0 | 1 | 0 | 14 | 6 | 23 |
| Small | fcf_burn | 36 | 113 | 0 | 0 | 58 | 46 | 45 |
| Small | eq_a_7 | 20 | 7 | 0 | 0 | 14 | 0 | 13 |
| Small | eq_a_5 | 7 | 7 | 0 | 0 | 7 | 0 | 7 |

Key points:
- `fcf_a` is missing for 329 of 1,055 large financial rows (31%), 111 of 336 mid
  (33%) and 113 of 818 small (14%). Strict fail-closed therefore blocks mostly
  data-poor names, not cash-burning names.
- Most blocked financial rows do not have a complete frozen score. Only 3
  large bankrun rows, 1 mid and 0 small were frozen-score eligible, and none of
  those was held.
- Equity/assets below 7% among large banks did not occur in 2010-2025. The large
  `eq_a_7` blocks are 37 insurers and 69 other financials; small banks account
  for 14 of the 20 small signal blocks.

## 5. Yearly sample counts

### Bank-run proxy: yearly counts

`baseElig` / `gateElig` are names with a frozen score before/after the gate;
`finAll` and `finBlocked` are financial rows and financial rows blocked in that
year; `baseFinHold` / `gateFinHold` are financial names in the selected
top-fifth; `net` and `spread` are the gate basket net return and spread vs
eligible names in points.

| Universe | Year | baseElig | gateElig | finAll | finBlocked | baseFinHold | gateHold | gateFinHold | net | spread |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Large | 2010 | 142 | 141 | 49 | 4 | 0 | 28 | 0 | +46.86 | +7.25 |
| Large | 2011 | 213 | 213 | 61 | 4 | 0 | 42 | 0 | +7.36 | +7.53 |
| Large | 2012 | 228 | 228 | 61 | 0 | 0 | 45 | 0 | +29.99 | +2.61 |
| Large | 2013 | 237 | 237 | 59 | 1 | 0 | 47 | 0 | +27.15 | -1.37 |
| Large | 2014 | 237 | 237 | 61 | 2 | 0 | 47 | 0 | +6.75 | -3.68 |
| Large | 2015 | 239 | 238 | 61 | 3 | 0 | 47 | 0 | -0.02 | -3.34 |
| Large | 2016 | 246 | 245 | 67 | 2 | 0 | 49 | 0 | +24.22 | +5.65 |
| Large | 2017 | 246 | 246 | 70 | 1 | 0 | 49 | 0 | +25.25 | +10.77 |
| Large | 2018 | 256 | 256 | 72 | 3 | 0 | 51 | 0 | +1.48 | -8.17 |
| Large | 2019 | 256 | 256 | 72 | 0 | 0 | 51 | 0 | +2.31 | +1.51 |
| Large | 2020 | 272 | 272 | 72 | 3 | 0 | 54 | 0 | +57.56 | +7.62 |
| Large | 2021 | 275 | 275 | 69 | 4 | 2 | 55 | 2 | -3.77 | +5.14 |
| Large | 2022 | 274 | 274 | 70 | 3 | 0 | 54 | 0 | +12.74 | -3.88 |
| Large | 2023 | 271 | 271 | 69 | 2 | 0 | 54 | 0 | +11.09 | -0.41 |
| Large | 2024 | 281 | 281 | 70 | 5 | 0 | 56 | 0 | +4.76 | -7.19 |
| Large | 2025 | 274 | 274 | 72 | 6 | 1 | 54 | 1 | +53.33 | +27.48 |
| Mid | 2012 | 115 | 114 | 21 | 2 | 1 | 22 | 1 | +18.25 | -14.24 |
| Mid | 2013 | 114 | 114 | 24 | 0 | 1 | 22 | 1 | +20.43 | -7.47 |
| Mid | 2014 | 111 | 111 | 24 | 0 | 1 | 22 | 1 | +13.57 | +8.76 |
| Mid | 2015 | 113 | 113 | 23 | 1 | 1 | 22 | 1 | -8.41 | -11.18 |
| Mid | 2016 | 109 | 109 | 21 | 0 | 1 | 21 | 1 | +17.03 | -3.97 |
| Mid | 2017 | 107 | 107 | 19 | 0 | 0 | 21 | 0 | +34.69 | +19.17 |
| Mid | 2018 | 116 | 116 | 22 | 1 | 0 | 23 | 0 | -2.88 | -5.58 |
| Mid | 2019 | 114 | 114 | 21 | 1 | 0 | 22 | 0 | -4.81 | +0.52 |
| Mid | 2020 | 129 | 129 | 30 | 2 | 1 | 25 | 1 | +76.41 | +10.37 |
| Mid | 2021 | 127 | 127 | 24 | 0 | 1 | 25 | 1 | -15.10 | -0.29 |
| Mid | 2022 | 126 | 126 | 26 | 0 | 1 | 25 | 1 | +16.52 | -5.80 |
| Mid | 2023 | 131 | 131 | 23 | 0 | 2 | 26 | 2 | +17.36 | +7.87 |
| Mid | 2024 | 129 | 129 | 27 | 1 | 0 | 25 | 0 | -0.85 | -3.58 |
| Mid | 2025 | 142 | 142 | 31 | 1 | 1 | 28 | 1 | +38.21 | +4.05 |
| Small | 2011 | 41 | 41 | 16 | 1 | 0 | 8 | 0 | +5.87 | +4.79 |
| Small | 2012 | 86 | 86 | 35 | 0 | 3 | 17 | 3 | +18.69 | -14.07 |
| Small | 2013 | 85 | 85 | 39 | 2 | 0 | 17 | 0 | +24.18 | -3.21 |
| Small | 2014 | 92 | 92 | 40 | 0 | 1 | 18 | 1 | +10.67 | -0.69 |
| Small | 2015 | 93 | 93 | 46 | 3 | 2 | 18 | 2 | -4.88 | -5.38 |
| Small | 2016 | 102 | 102 | 49 | 5 | 2 | 20 | 2 | +39.51 | +7.21 |
| Small | 2017 | 113 | 113 | 51 | 5 | 2 | 22 | 2 | +34.38 | +6.01 |
| Small | 2018 | 115 | 115 | 56 | 3 | 2 | 23 | 2 | -5.44 | -10.83 |
| Small | 2019 | 117 | 117 | 55 | 3 | 3 | 23 | 3 | -2.32 | +2.37 |
| Small | 2020 | 130 | 130 | 56 | 2 | 2 | 26 | 2 | +99.66 | +9.14 |
| Small | 2021 | 138 | 138 | 70 | 7 | 2 | 27 | 2 | -3.27 | +6.65 |
| Small | 2022 | 152 | 152 | 74 | 1 | 2 | 30 | 2 | +38.14 | +5.36 |
| Small | 2023 | 162 | 162 | 77 | 5 | 2 | 32 | 2 | +8.35 | -4.11 |
| Small | 2024 | 167 | 167 | 77 | 3 | 1 | 33 | 1 | +3.48 | -7.24 |
| Small | 2025 | 165 | 165 | 77 | 1 | 1 | 33 | 1 | +42.69 | -10.65 |

### Equity/assets <7% or missing: yearly blocks

Each cell is `financial rows / blocked`; blocked includes both `<7%` and missing.
Only years in that panel are shown.

| Year | Large | Mid | Small |
|---:|---:|---:|---:|
| 2010 | 49 / 8 | — | — |
| 2011 | 61 / 7 | — | 16 / 5 |
| 2012 | 61 / 5 | 21 / 0 | 35 / 1 |
| 2013 | 59 / 4 | 24 / 1 | 39 / 1 |
| 2014 | 61 / 6 | 24 / 1 | 40 / 1 |
| 2015 | 61 / 6 | 23 / 0 | 46 / 1 |
| 2016 | 67 / 7 | 21 / 0 | 49 / 2 |
| 2017 | 70 / 6 | 19 / 0 | 51 / 0 |
| 2018 | 72 / 7 | 22 / 0 | 56 / 0 |
| 2019 | 72 / 9 | 21 / 0 | 55 / 1 |
| 2020 | 72 / 7 | 30 / 1 | 56 / 3 |
| 2021 | 69 / 6 | 24 / 0 | 70 / 3 |
| 2022 | 70 / 7 | 26 / 1 | 74 / 2 |
| 2023 | 69 / 8 | 23 / 2 | 77 / 4 |
| 2024 | 70 / 6 | 27 / 3 | 77 / 2 |
| 2025 | 72 / 7 | 31 / 3 | 77 / 1 |

## 6. Financial-only baskets

### Frozen top-fifth inside financial names: untestable

When the frozen mix is scored only inside financial names (yearly ranks among
financial rows), far fewer than 8 names a year have all four frozen inputs,
mostly because gross profit/assets is missing for banks and insurers.

| Panel | Financial rows | Frozen-score eligible per year | Testable years (top fifth >= 8) | Reason |
|---|---:|---:|---:|---|
| Large | 1,055 | 4-9 | 0 | Eligible <8 in 2010-2017; top quintile is 2 in 2018-2025 |
| Mid | 336 | 2-4 | 0 | Eligible <8 in every year |
| Small | 818 | 0-6 | 0 | Eligible <8 in every year |

Every financial-only top-fifth run (baseline and all five gates) was therefore
skipped. This is a data-coverage limit, not a result that the gates are safe.

### All-financial equal-weight diagnostic (not the frozen top fifth)

Because the frozen-score route cannot form a financial-only basket, an
additional descriptive check equal-weights **all** financial names with a
forward return in each year, then compares names passing the gate with the
all-financial baseline. This is not the frozen method, has no 8-name top-fifth
requirement beyond 8 financial names in the year, ignores the frozen score and
is not cost-adjusted. It asks only whether the blocked financial names did
worse than the rest of the financial sector.

`baseRet` is the average yearly equal-weight financial return; `passRet` is the
average yearly return of financial names passing the gate; `meanSpread` is
`passRet - baseRet`; `hit%` is the share of years the pass basket beat the
all-financial baseline; `worstSpread` is the worst-year spread; `blockedRet` is
the average yearly equal-weight return of the blocked names (where any exist).

#### Large caps

| Gate | Years | avgPassN | avgBlockedN | baseRet | passRet | meanSpread | hit% | worstSpread | blockedRet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 16 | 65.9 | 0.0 | +15.57 | +15.57 | +0.00 | 0.0 | +0.00 | — |
| bankrun | 16 | 63.2 | 2.7 | +15.57 | +15.33 | -0.25 | 31.2 | -3.12 | +19.57 |
| cfo_neg | 16 | 62.9 | 3.0 | +15.57 | +15.28 | -0.30 | 25.0 | -3.12 | +21.14 |
| fcf_burn | 16 | 43.4 | 22.6 | +15.57 | +15.38 | -0.19 | 50.0 | -8.11 | +15.50 |
| eq_a_7 | 16 | 59.3 | 6.6 | +15.57 | +15.62 | +0.04 | 56.2 | -1.88 | +15.12 |
| eq_a_5 | 16 | 62.6 | 3.4 | +15.57 | +15.55 | -0.02 | 62.5 | -1.58 | +20.28 |

#### Mid caps

| Gate | Years | avgPassN | avgBlockedN | baseRet | passRet | meanSpread | hit% | worstSpread | blockedRet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 14 | 24.0 | 0.0 | +15.73 | +15.73 | +0.00 | 0.0 | +0.00 | — |
| bankrun | 14 | 23.4 | 0.6 | +15.73 | +15.66 | -0.07 | 35.7 | -4.76 | +15.39 |
| cfo_neg | 14 | 23.1 | 0.9 | +15.73 | +15.52 | -0.21 | 28.6 | -4.76 | +18.82 |
| fcf_burn | 14 | 15.6 | 8.4 | +15.73 | +14.03 | -1.70 | 35.7 | -8.45 | +19.17 |
| eq_a_7 | 14 | 23.1 | 0.9 | +15.73 | +15.71 | -0.03 | 21.4 | -1.64 | +21.61 |
| eq_a_5 | 14 | 23.4 | 0.6 | +15.73 | +15.73 | -0.00 | 21.4 | -0.93 | +22.08 |

#### Small caps

| Gate | Years | avgPassN | avgBlockedN | baseRet | passRet | meanSpread | hit% | worstSpread | blockedRet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 15 | 54.5 | 0.0 | +15.77 | +15.77 | +0.00 | 0.0 | +0.00 | — |
| bankrun | 15 | 51.8 | 2.7 | +15.77 | +15.47 | -0.30 | 33.3 | -2.44 | +22.24 |
| cfo_neg | 15 | 51.7 | 2.9 | +15.77 | +15.42 | -0.35 | 33.3 | -2.44 | +22.37 |
| fcf_burn | 15 | 44.6 | 9.9 | +15.77 | +15.37 | -0.40 | 40.0 | -3.89 | +18.53 |
| eq_a_7 | 15 | 52.7 | 1.8 | +15.77 | +15.55 | -0.22 | 33.3 | -1.87 | +34.18 |
| eq_a_5 | 15 | 53.6 | 0.9 | +15.77 | +15.73 | -0.03 | 33.3 | -1.87 | +23.94 |

Reading:
- The bank-run proxy's pass basket is slightly below the all-financial baseline
  in every universe: -0.25 large, -0.07 mid, -0.30 small points a year. In large
  and small, the blocked names had higher average returns than the pass basket
  (large +19.57 vs +15.33; small +22.24 vs +15.47); in mid they were slightly
  lower (+15.39 vs +15.66). With only 0.6-2.7 blocked names a year, these
  averages are unstable and none of the differences is statistically tested.
- The `eq_a_7` gate is flat in large (+0.04) and slightly negative in mid
  (-0.03) and small (-0.22). The small-panel blocked return (+34.18) comes from
  very few names in a few years and is not a reliable estimate.
- The `fcf_burn` equal-weight result is negative in all three, but this gate is
  dominated by missing `fcf_a` (it removes 22.6 large, 8.4 mid and 9.9 small
  names a year on average), so it is as much a data-availability filter as a
  cash-burn test.

## 7. Current 24 IN BUY ZONE: financial names

Five of the 24 current buy-zone rows are classified as financial:

| Ticker | Company | Industry | Altman Z | Interest Cov | Debt / Equity | Current Ratio | Risk: Debt Danger | FCF/EV % |
|---|---|---|---:|---:|---:|---:|---|---:|
| EZPW | EZCORP, Inc. | Credit Services | 2.92 | — | 0.69 | 4.54 | False | 8.75 |
| MCY | Mercury General Corporation | Insurance - Property & Casualty | — | — | 0.21 | 0.86 | False | 15.77 |
| SEIC | SEI Investments Company | Asset Management | 18.43 | — | 0.02 | 4.31 | False | 5.93 |
| FCFS | FirstCash Holdings, Inc. | Credit Services | 3.22 | — | 1.24 | 4.81 | False | 5.26 |
| EVR | Evercore Inc. | Capital Markets | 4.41 | 33.7 | 0.53 | 1.61 | False | 6.70 |

Notes:
- MCY is a P&C insurer. Its Altman Z is missing, which is expected because the
  Altman model is not built for insurers. Its Debt/Equity is low and Current
  Ratio is 0.86; none of the saved fields triggers the existing Debt Danger
  flag.
- Interest Coverage is missing for EZPW, MCY, SEIC and FCFS. EVR has 33.7.
- The current scan has no `roa`, `cfo_a`, historical equity/assets or combined
  ratio. Therefore the bank-run proxy and the equity/assets gate cannot be
  computed for these five names from the snapshot without a new SEC-facts pass.
  The existing scan does not contain a hard bank-run gate; this report does not
  add one.

## 8. What could not be tested and exact gaps

1. **Insurer combined ratio (loss ratio + expense ratio, or a >102% warning).**
   Not present in the panels, `data/wide_facts_extra.csv` (which covers only
   2024-12-11 to 2026-05-15), or the saved snapshot. The saved HF facts do not
   provide a ready combined-ratio series. Not tested.
2. **Historical statutory capital / risk-based capital / tangible common equity.**
   Only a GAAP equity/assets proxy is available. Tangible equity, preferred
   stock, AOCI and regulatory capital are not reconstructed. The equity/assets
   test is an accounting proxy, not a regulatory capital test.
3. **Historical debt/equity or net debt/EBITDA for financials.** The panels do not
   contain debt or liabilities. `data/whole_market_scan.csv.gz` has current
   `Debt / Equity` and `Interest Cov` only; `wide_facts_extra.csv` is too recent
   and does not cover 2010-2025. Not tested historically.
4. **Point-in-time sector/industry membership.** The sector and industry maps are
   current snapshots applied backwards. A company that was classified
   differently in an earlier year can be in the wrong bucket. The large list
   includes payment networks and data providers in "other financial"; that is
   intentional as a broad financial test, but it means the "banks" and
   "insurers" counts are approximate.
5. **Financial-only frozen top-fifth basket.** Untestable because complete frozen
   scores exist for only 0-9 financial names a year. The equal-weight diagnostic
   is weaker evidence and cannot answer how a financial-only frozen basket would
   perform.
6. **Sample and statistical power.** 9-43 blocked financial rows per gate across
   14-16 years is small, and multiple gates were tested on the same panel. No
   p-value here is corrected for multiple testing; none of the global gate
   changes is close to significant.
7. **No intra-year path.** Like `panel_analysis.md`, this test uses one annual
   forward return per row and cannot see a bank collapse, dividend cut or
   refinancing crisis that happens inside the holding year.

## 9. Conclusion

The saved data cannot support adding a bank/insurer survival gate to the frozen
rule. The specific bank-run proxy (`roa > 0 & cfo_a < 0`) is computable and
blocks a small number of financial rows, but the frozen mix rarely scores or
holds financial names, so the global gate does nothing to the tested baskets.
The reconstructed equity/assets <7% gate is also nearly inert on the frozen
basket. The separate all-financial equal-weight check does not show a benefit
from either gate in this 2010-2025 sample; if anything, the bank-run pass basket
is slightly below the financial-sector baseline.

Keep the frozen rule unchanged. If these checks are developed further, the
useful next step is data acquisition, not another threshold search: point-in-time
bank/insurer regulatory capital, combined ratio, and financial debt/equity with
proper historical sector membership. Until that data exists, the app's existing
Debt Danger and risk-evidence checks remain the only supported financial-risk
logic.

## Reproduce

```bash
.venv/bin/python scratch/buyzone_financial_gates.py
```

The script reads the saved panels, maps, membership and cached SEC facts; it
writes no data or report files and touches no frozen files.
