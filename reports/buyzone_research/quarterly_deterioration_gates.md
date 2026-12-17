# Quarterly deterioration and falling-knife gates on the 2010-2025 panels

Date: 2026-12-17. Research only. No frozen signal, weight, score, rank, buy-zone
test, report, panel, scan or app file was changed.

Files:
- `scratch/buyzone_quarterly_deterioration.py`
- `reports/buyzone_research/quarterly_deterioration_gates.md`

## Short answer

The saved data can test the gross-margin and net-income parts of the pasted
falling-knife rule, but only as proxies:

- **Gross margin contracted year-over-year in each of the latest two reported
  quarters** is not a consistently useful hard block. In large caps the strict
  gate lowers the frozen mix mean spread from +2.95 to +1.13 and compounded
  spread from +2.40 to +0.20, while blocking 540 baseline holdings and 4,622
  rows. The missing-allowed version leaves mean/compounded near the baseline
  (+2.83/+2.30) and still has p 0.109. Mid and small caps have some
  positive-looking strict rows, but only 11 and 9 testable years, much worse
  worst-year losses, and weak p-values.
- **Gross margin declined sequentially for two quarters** is also inconsistent:
  large caps are roughly flat, mid caps are negative under the strict gate and
  lose 4 years to the 8-name floor, and small caps depend on only 9 testable
  years with a -10.87% worst year.
- **Net income contracted year-over-year in each of the latest two quarters**
  (a proxy for the unavailable EPS-revision rule) is not consistently better
  either. Large-cap strict gives +3.72 mean / +2.60 compounded but only
  53.3% hit, a -5.19% worst year, and p 0.169; the missing-allowed version is
  below baseline on mean and compounded spread.
- **The combined falling-knife proxy** (`12-1 momentum < -20%` AND either
  two-quarter gross-margin contraction or two-quarter net-income contraction)
  does not improve the frozen mix in large, mid or small caps. Large-cap
  strict gives +2.35 mean / +1.40 compounded against +2.95/+2.40; the
  missing-allowed version gives +2.05/+1.70. Mid caps are negative in both
  versions. Small caps are mixed and still below the 8-name-floor era's weak
  baseline.
- **The simpler momentum + gross-margin gate** (`momentum < -20%` AND
  two-quarter gross-margin contraction) is also not supported. Large-cap strict
  and missing-allowed rows are below baseline on mean and compounded spread;
  mid-cap strict is -3.35 mean / -3.60 compounded; small-cap missing-allowed
  is -1.39 / -1.80.

The main limit is coverage, not a small effect: nonfinancial gross-margin
coverage is only **30.0%** large, **40.4%** mid and **35.8%** small. Net-income
coverage is **55.9% / 64.9% / 55.8%**. Strict fail-closed gates therefore mostly
select on whether quarterly facts are available. Under the missing-allowed
sensitivity, actual observed contractions are much rarer and do not produce a
reliable edge.

The frozen mix, frozen buy-zone rule and app behavior should stay unchanged.
No rule from this test is promoted.

## 1. Data and method

### Panels and baseline

Loaded with `tools/method_search.load`, the same cleaning as
`reports/buyzone_research/panel_analysis.md`:

| Universe | File | Rows | Tickers | Years | Financial rows (exempt from GM) |
|---|---|---:|---:|---|---:|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 | 1,055 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 | 336 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 | 818 |

Baseline: frozen mix = book/market + gross profit/assets + accruals + Ohlson O,
equal weight, percentile ranks inside each year, top fifth, equal weight,
10 bp a side, 8-name floor. A gate is applied **before** the yearly top-fifth
selection; the frozen score itself is not recomputed. Spread is against the
average eligible name; `Worst` and `Down` are yearly proxies, not intra-year
drawdowns. `HeldBlocked` counts baseline top-fifth holdings that fail the gate;
`FrozenEligBlocked` counts rows with a complete frozen score that are blocked.

### Quarterly facts

Source: `cache/hf_slim.parquet`, filtered to `period_kind == "quarter"`,
`unit == "USD"`, forms starting `10-Q` or `10-K` (including amendments and
transition forms that start with those prefixes), and the tags below. The
filtered extract has **700,935 rows** and **1,786 CIKs**. No `quarters != 1`
rows remained in the filtered set.

- **Point-in-time:** only facts with `filed_date <=` the panel date (1 July) and
  `period_end <=` the panel date are used. For each `(tag, period_end)`, the
  latest filing on or before the panel date is kept; no later amendment or
  restatement is used. The stock-level 10-K/10-Q facts are matched to panel
  rows by active membership CIK or unique-ticker CIK fallback using the same
  mapping as `financial_survival_gates.md`.
- **CIK mapping:** large active 6,793 / fallback 31 / unmapped 0; mid active
  2,700 / fallback 0 / unmapped 0; small active 3,265 / fallback 0 /
  unmapped 0.
- **Tag order:** follows `tools/build_panel.py` where tags exist in the slim
  extract.
  - Revenue: `Revenues`, `RevenueFromContractWithCustomerExcludingAssessedTax`,
    `SalesRevenueNet`, `RevenueFromContractWithCustomerIncludingAssessedTax`,
    and the lower-priority revenue tags in `build_panel.DURATION["rev"]`.
  - Gross profit: `GrossProfit` first; if absent, revenue minus cost using the
    `CostOfRevenue` / cost tag order in `build_panel.DURATION["cost"]`.
  - Net income: `NetIncomeLoss`, `ProfitLoss`.
- **Quarter spacing:** the latest two reported quarters must be **60-120 days**
  apart. The prior-year comparison quarter must be **330-400 days** before the
  current quarter and is chosen as the closest to 365 days. A missing or
  non-spaced quarter makes the metric missing.
- **Gross margin:** `GrossProfit / Revenue`, falling back to
  `(Revenue - CostOfRevenue) / Revenue`; revenue must be positive. Extreme
  `|gross margin| > 2.0` quarter ends are recorded in validation but not
  winsorised.
- **Financial exemption:** banks, insurers and other financials are exempt from
  gross-margin tests because gross margin is not meaningful for them. Net-income
  tests apply to all names. Financial classification is the union of saved
  sector maps, applied backwards to 2010-2025, with the same limitations as in
  `financial_survival_gates.md`.

### Pre-specified gates

All gates are fixed before running. Primary strict gates fail closed on missing
required inputs; a clearly labelled missing-allowed sensitivity lets missing
components pass so only observed signals block.

1. **Gross margin YoY contraction, latest two quarters (strict):** nonfinancial
   rows are blocked when gross margin is lower year-over-year in each of the
   latest two reported quarters. Financials pass this gate; missing gross-margin
   inputs fail.
2. **Gross margin YoY contraction (missing allowed):** only observed
   contraction blocks; missing passes.
3. **Gross margin sequential decline for two quarters (strict):** nonfinancial
   rows are blocked when latest gross margin < prior quarter < quarter before.
   Financials pass; missing fails.
4. **Net income YoY contraction, latest two quarters (strict):** all names are
   blocked when net income is lower year-over-year in each of the latest two
   reported quarters. Missing fails. This is a proxy for negative EPS revisions,
   which are not in the saved data.
5. **Net income YoY contraction (missing allowed):** only observed contraction
   blocks; missing passes.
6. **Falling-knife proxy (strict):** block when `mom12_1 < -20%` AND
   (nonfinancial gross-margin YoY contraction OR net-income YoY contraction).
   For financials the gross-margin leg is not applicable, so they need momentum
   and net income. All applicable inputs must be present.
7. **Falling-knife proxy (missing allowed):** only an observed
   `mom12_1 < -20%` plus an observed contraction blocks; missing passes.
8. **Momentum + gross-margin gate (strict):** financials pass;
   nonfinancials are blocked when `mom12_1 < -20%` AND two-quarter gross-margin
   contraction. Missing momentum or gross margin fails.
9. **Momentum + gross-margin gate (missing allowed):** only observed combined
   condition blocks; missing passes.

## 2. Coverage and validation

### Overall coverage

`GM available` is nonfinancial rows with two-quarter year-over-year gross
margin; `NI available` is all rows with two-quarter year-over-year net income.
Contractions are observed counts among available rows.

| Universe | Panel rows | Nonfinancial rows | GM available | GM contractions | GM sequential available | NI available | NI contractions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Large | 6,824 | 5,769 | 1,733 (30.0%) | 586 | 1,439 (24.9%) | 3,817 (55.9%) | 796 |
| Mid | 2,700 | 2,364 | 954 (40.4%) | 317 | 806 (34.1%) | 1,752 (64.9%) | 403 |
| Small | 3,265 | 2,447 | 877 (35.8%) | 277 | 781 (31.9%) | 1,822 (55.8%) | 384 |

Validation counts:

- Latest-two quarter spacing: large 4,021 rows, mid 1,833, small 1,957; all
  selected pairs fell in the 60-120 day rule. Rows without a properly spaced
  pair are treated as missing.
- Extreme quarterly gross margins (`|GM| > 2.0`): 63 large, 4 mid, 0 small
  quarter ends in the filtered facts.
- Negative or zero revenue quarter facts dropped before margin calculation:
  84 large, 87 mid, 129 small rows/quarter ends.
- All facts used passed `filed_date <= panel date` and `period_end <= panel
  date`; no future-filed fact is used.

### Coverage by universe and year

Yearly table: `Rows` is panel rows with a matched CIK; `GM_avail` and `GM_cont`
are nonfinancial rows; `GM_seq_avail` is nonfinancial sequential coverage;
`NI_avail` and `NI_cont` are all-name counts.

#### Large caps

| Year | Rows | GM_avail | GM_cont | GM_seq_avail | NI_avail | NI_cont |
|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 270 | 26 | 8 | 6 | 39 | 11 |
| 2011 | 376 | 93 | 28 | 77 | 224 | 34 |
| 2012 | 395 | 110 | 57 | 96 | 268 | 72 |
| 2013 | 399 | 115 | 37 | 102 | 284 | 58 |
| 2014 | 405 | 114 | 44 | 103 | 292 | 47 |
| 2015 | 408 | 116 | 29 | 104 | 302 | 65 |
| 2016 | 433 | 119 | 56 | 106 | 316 | 96 |
| 2017 | 431 | 126 | 32 | 111 | 320 | 59 |
| 2018 | 441 | 132 | 41 | 117 | 331 | 48 |
| 2019 | 445 | 153 | 59 | 140 | 339 | 64 |
| 2020 | 459 | 155 | 43 | 138 | 342 | 92 |
| 2021 | 463 | 142 | 36 | 126 | 271 | 39 |
| 2022 | 470 | 85 | 38 | 56 | 130 | 20 |
| 2023 | 474 | 82 | 38 | 52 | 118 | 38 |
| 2024 | 478 | 85 | 15 | 54 | 124 | 21 |
| 2025 | 477 | 80 | 25 | 51 | 117 | 32 |

#### Mid caps

| Year | Rows | GM_avail | GM_cont | GM_seq_avail | NI_avail | NI_cont |
|---:|---:|---:|---:|---:|---:|---:|
| 2012 | 174 | 68 | 29 | 61 | 141 | 28 |
| 2013 | 178 | 69 | 27 | 63 | 148 | 42 |
| 2014 | 180 | 65 | 21 | 57 | 146 | 29 |
| 2015 | 183 | 65 | 24 | 58 | 145 | 34 |
| 2016 | 181 | 68 | 19 | 62 | 145 | 37 |
| 2017 | 164 | 61 | 16 | 53 | 130 | 27 |
| 2018 | 175 | 63 | 24 | 56 | 138 | 26 |
| 2019 | 186 | 90 | 40 | 78 | 151 | 37 |
| 2020 | 213 | 96 | 29 | 85 | 175 | 48 |
| 2021 | 202 | 80 | 13 | 69 | 134 | 9 |
| 2022 | 201 | 61 | 29 | 45 | 80 | 28 |
| 2023 | 210 | 58 | 17 | 42 | 72 | 19 |
| 2024 | 213 | 54 | 7 | 36 | 72 | 19 |
| 2025 | 240 | 56 | 22 | 41 | 75 | 20 |

#### Small caps

| Year | Rows | GM_avail | GM_cont | GM_seq_avail | NI_avail | NI_cont |
|---:|---:|---:|---:|---:|---:|---:|
| 2011 | 71 | 11 | 4 | 6 | 18 | 1 |
| 2012 | 154 | 41 | 18 | 37 | 85 | 24 |
| 2013 | 159 | 52 | 16 | 50 | 121 | 22 |
| 2014 | 170 | 56 | 19 | 53 | 132 | 28 |
| 2015 | 176 | 59 | 20 | 56 | 142 | 31 |
| 2016 | 189 | 61 | 20 | 57 | 146 | 37 |
| 2017 | 201 | 67 | 23 | 62 | 157 | 24 |
| 2018 | 212 | 71 | 28 | 67 | 164 | 32 |
| 2019 | 218 | 88 | 24 | 84 | 172 | 37 |
| 2020 | 240 | 97 | 34 | 92 | 197 | 53 |
| 2021 | 264 | 73 | 14 | 68 | 166 | 21 |
| 2022 | 288 | 54 | 23 | 42 | 93 | 22 |
| 2023 | 306 | 54 | 15 | 43 | 82 | 22 |
| 2024 | 309 | 47 | 9 | 33 | 74 | 17 |
| 2025 | 308 | 46 | 10 | 31 | 73 | 13 |

Coverage is thin in 2010-2011 and for small caps, so early years are not
comparable to later years. The 2010 large-cap panel has only 26 nonfinancial GM
rows out of 270.

## 3. Results

`Yrs` is testable years after the 8-name floor. `InputFill%` is the share of
rows with required inputs (financials exempt from gross margin); `GatePass%` is
the share of all rows passing the gate. `Blocked` and `HeldBlocked` count rows
and baseline top-fifth holdings excluded under the strict/missing-allowed
definition. `SkippedYrs` counts years where the top fifth fell below 8 names.
Mean/Comp/1st/2nd are yearly spreads in points versus the eligible average;
`Worst` is the worst-year basket net return. p is one-sided and not corrected
for multiple testing.

### Large caps (2010-2025)

| Condition | Yrs | InputFill% | GatePass% | Blocked | HeldBlocked | FrozenEligBlocked | AvgElig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | SkippedYrs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 16 | 100.0 | 100.0 | 0 | 0 | 0 | 246.7 | 48.9 | +2.95 | +3.56 | +2.40 | 56.2 | -3.77 (2021) | -0.40 | +2.97/+1.94 | 1.37 | 0.086 | 0 |
| Gross margin YoY contraction, latest 2 quarters (strict) | 15 | 40.9 | 32.3 | 4,622 | 540 | 2,791 | 75.8 | 14.9 | +1.13 | +2.84 | +0.20 | 46.7 | -8.65 (2021) | 0.62 | +2.60/-1.79 | 0.37 | 0.356 | 1 |
| Gross margin YoY contraction (missing allowed) | 16 | 40.9 | 91.4 | 586 | 120 | 537 | 213.1 | 42.2 | +2.83 | +3.08 | +2.30 | 56.2 | -3.25 (2021) | -0.15 | +3.73/+0.88 | 1.23 | 0.109 | 0 |
| Gross margin sequential decline for 2 quarters (strict) | 15 | 36.5 | 32.8 | 4,586 | 539 | 2,749 | 79.3 | 15.4 | +2.57 | +4.81 | +1.10 | 46.7 | -6.51 (2019) | 0.43 | +1.04/+1.10 | 0.60 | 0.273 | 1 |
| Net income YoY contraction, latest 2 quarters (strict) | 15 | 55.9 | 44.3 | 3,803 | 430 | 2,104 | 121.5 | 23.8 | +3.72 | +4.77 | +2.60 | 53.3 | -5.19 (2021) | -0.50 | +0.59/+4.31 | 0.96 | 0.169 | 1 |
| Net income YoY contraction (missing allowed) | 16 | 55.9 | 88.3 | 796 | 108 | 498 | 215.6 | 42.8 | +2.64 | +2.66 | +2.10 | 62.5 | -4.15 (2021) | -0.62 | +2.80/+1.48 | 1.13 | 0.130 | 0 |
| Falling-knife proxy: mom < -20% AND (GM or NI contraction) (strict) | 15 | 31.3 | 29.7 | 4,800 | 473 | 2,467 | 97.5 | 19.0 | +2.35 | +4.48 | +1.40 | 46.7 | -8.65 (2021) | 0.72 | +0.65/+2.09 | 0.71 | 0.238 | 1 |
| Falling-knife proxy (missing allowed) | 16 | 31.3 | 97.4 | 176 | 46 | 127 | 238.8 | 47.4 | +2.05 | +2.30 | +1.70 | 56.2 | -3.80 (2021) | -0.39 | +2.29/+1.07 | 0.95 | 0.170 | 0 |
| Momentum < -20% AND GM contraction (strict) | 15 | 40.7 | 39.6 | 4,123 | 450 | 2,331 | 106.3 | 20.9 | +1.76 | +3.59 | +0.90 | 46.7 | -8.48 (2021) | 0.70 | +0.93/+0.95 | 0.59 | 0.276 | 1 |
| Momentum < -20% AND GM contraction (missing allowed) | 16 | 40.7 | 98.9 | 77 | 26 | 68 | 242.4 | 48.1 | +2.53 | +2.94 | +2.10 | 56.2 | -3.79 (2021) | -0.26 | +2.54/+1.62 | 1.17 | 0.121 | 0 |

Large-cap reading:
- Strict gross-margin contraction is the clearest failure: it blocks 4,622 rows
  and 540 baseline holdings, cuts mean/compounded spread by 1.82/2.20 points,
  and worsens the worst-year loss to -8.65%. The missing-allowed version is
  near the baseline on mean/compounded but still has 120 blocked holdings and
  p 0.109.
- Net-income strict looks better on mean (+3.72), but it also blocks 430
  baseline holdings and 3,803 rows, has only 53.3% hit rate and p 0.169.
  Missing-allowed is below baseline on both mean and compounded spread.
- The combined falling-knife rows are below baseline; strict worst-year loss is
  -8.65% and missing-allowed is +2.05 mean against +2.95 baseline.

### Mid caps (2012-2025)

| Condition | Yrs | InputFill% | GatePass% | Blocked | HeldBlocked | FrozenEligBlocked | AvgElig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | SkippedYrs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 14 | 100.0 | 100.0 | 0 | 0 | 0 | 120.2 | 23.6 | +0.04 | +1.20 | -0.40 | 42.9 | -15.10 (2021) | 0.99 | -1.40/+0.31 | 0.02 | 0.493 | 0 |
| Gross margin YoY contraction, latest 2 quarters (strict) | 11 | 47.8 | 36.0 | 1,727 | 216 | 1,045 | 48.5 | 9.3 | +2.28 | +3.98 | +1.50 | 54.5 | -22.36 (2021) | 0.89 | +1.26/+1.87 | 0.69 | 0.245 | 3 |
| Gross margin YoY contraction (missing allowed) | 14 | 47.8 | 88.3 | 317 | 58 | 298 | 98.9 | 19.4 | +0.73 | +1.96 | +0.30 | 42.9 | -14.51 (2021) | 0.91 | -1.54/+1.58 | 0.25 | 0.402 | 0 |
| Gross margin sequential decline for 2 quarters (strict) | 10 | 42.3 | 36.4 | 1,716 | 184 | 1,021 | 52.7 | 10.2 | -0.14 | +0.53 | -0.90 | 40.0 | -21.81 (2021) | 1.25 | -0.24/-1.80 | -0.04 | 0.517 | 4 |
| Net income YoY contraction, latest 2 quarters (strict) | 11 | 64.9 | 50.0 | 1,351 | 174 | 808 | 69.5 | 13.6 | -0.41 | -0.54 | -0.70 | 45.5 | -20.40 (2021) | 1.10 | -0.24/-1.14 | -0.17 | 0.568 | 3 |
| Net income YoY contraction (missing allowed) | 14 | 64.9 | 85.1 | 403 | 71 | 299 | 98.9 | 19.2 | +1.46 | +2.31 | +0.70 | 35.7 | -16.39 (2021) | 1.09 | +0.60/+0.86 | 0.48 | 0.317 | 0 |
| Falling-knife proxy: mom < -20% AND (GM or NI contraction) (strict) | 13 | 40.7 | 37.2 | 1,695 | 188 | 881 | 58.8 | 11.4 | -2.72 | +0.31 | -2.60 | 46.2 | -21.44 (2021) | 0.86 | +1.24/-5.63 | -0.64 | 0.741 | 1 |
| Falling-knife proxy (missing allowed) | 14 | 40.7 | 94.8 | 140 | 27 | 114 | 112.1 | 22.1 | -0.43 | +0.05 | -0.50 | 42.9 | -15.11 (2021) | 0.87 | -0.75/-0.37 | -0.20 | 0.580 | 0 |
| Momentum < -20% AND GM contraction (strict) | 14 | 47.7 | 44.7 | 1,492 | 174 | 824 | 61.4 | 11.9 | -3.35 | -0.07 | -3.60 | 35.7 | -21.25 (2021) | 1.09 | +0.88/-6.76 | -0.91 | 0.818 | 0 |
| Momentum < -20% AND GM contraction (missing allowed) | 14 | 47.7 | 97.0 | 80 | 16 | 76 | 114.8 | 22.5 | +0.46 | +1.43 | +0.10 | 42.9 | -15.09 (2021) | 0.86 | -0.86/+0.73 | 0.20 | 0.422 | 0 |

Mid-cap reading:
- Strict gross-margin contraction has a positive mean (+2.28) but only 11
  testable years, worst year -22.36% against -15.10%, p 0.245, and 216 blocked
  baseline holdings. Missing-allowed is close to baseline on mean and lower on
  worst-year loss, but compounded spread is only +0.30 and p 0.402.
- Net-income and combined falling-knife gates are negative in strict form; the
  missing-allowed combined gate is -0.43 mean / -0.50 compounded.
- Mid-cap baseline is weak (+0.04 mean / -0.40 compounded), so small changes
  are noisy and not evidence of a rule.

### Small caps (2011-2025)

Most strict gates lose 2011 and several later years to the 8-name floor. The
15-year baseline is shown first; 14-year rows should be compared with the
2012-2025 baseline context in earlier reports (frozen mean -1.39, compounded
-1.70), and the 9-13 year rows have fewer observations.

| Condition | Yrs | InputFill% | GatePass% | Blocked | HeldBlocked | FrozenEligBlocked | AvgElig | Hold | Mean | MeanAll | Comp | Hit% | Worst (yr) | Down | 1st/2nd | t | p | SkippedYrs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|---:|
| Frozen mix baseline | 15 | 100.0 | 100.0 | 0 | 0 | 0 | 117.2 | 23.1 | -0.98 | +1.81 | -1.20 | 46.7 | -5.44 (2018) | 0.38 | -0.90/-1.54 | -0.50 | 0.692 | 0 |
| Gross margin YoY contraction, latest 2 quarters (strict) | 9 | 51.9 | 43.4 | 1,847 | 231 | 1,129 | 49.3 | 9.4 | +1.28 | +3.53 | +0.60 | 66.7 | -12.98 (2021) | 0.39 | +13.13/-2.42 | 0.31 | 0.377 | 6 |
| Gross margin YoY contraction (missing allowed) | 14 | 51.9 | 91.5 | 277 | 46 | 261 | 104.3 | 20.5 | -1.22 | +2.01 | -1.80 | 42.9 | -10.02 (2015) | 0.23 | -2.66/-1.21 | -0.52 | 0.699 | 1 |
| Gross margin sequential decline for 2 quarters (strict) | 9 | 49.0 | 44.0 | 1,827 | 230 | 1,111 | 52.7 | 10.0 | +3.42 | +4.38 | +2.00 | 66.7 | -10.87 (2015) | 0.70 | +2.29/+1.59 | 0.96 | 0.168 | 6 |
| Net income YoY contraction, latest 2 quarters (strict) | 12 | 55.8 | 44.0 | 1,827 | 190 | 933 | 61.2 | 11.8 | +2.17 | +4.80 | +0.50 | 66.7 | -10.88 (2015) | 0.17 | -3.03/+4.14 | 0.49 | 0.311 | 3 |
| Net income YoY contraction (missing allowed) | 15 | 55.8 | 88.2 | 384 | 60 | 251 | 100.5 | 19.9 | -0.71 | +2.36 | -1.50 | 60.0 | -16.20 (2015) | 1.21 | -2.99/-0.20 | -0.28 | 0.611 | 0 |
| Falling-knife proxy: mom < -20% AND (GM or NI contraction) (strict) | 13 | 37.5 | 33.8 | 2,162 | 224 | 1,045 | 52.2 | 10.1 | +0.23 | +1.95 | -1.00 | 53.8 | -12.85 (2015) | 0.50 | +3.06/-3.45 | 0.06 | 0.476 | 2 |
| Falling-knife proxy (missing allowed) | 15 | 37.5 | 95.1 | 159 | 35 | 114 | 109.6 | 21.6 | +0.46 | +3.13 | -0.70 | 46.7 | -10.79 (2015) | -0.25 | -1.50/-0.03 | 0.14 | 0.445 | 0 |
| Momentum < -20% AND GM contraction (strict) | 13 | 51.5 | 49.2 | 1,658 | 205 | 947 | 59.5 | 11.7 | +0.53 | +2.56 | -0.60 | 53.8 | -12.02 (2021) | 0.61 | +3.40/-3.07 | 0.15 | 0.440 | 2 |
| Momentum < -20% AND GM contraction (missing allowed) | 15 | 51.5 | 97.8 | 73 | 19 | 65 | 112.9 | 22.2 | -1.39 | +1.13 | -1.80 | 46.7 | -9.30 (2015) | 0.19 | -1.22/-2.25 | -0.66 | 0.746 | 0 |

Small-cap reading:
- Positive-looking strict rows (gross margin sequential +3.42 mean, net income
  strict +2.17) use only 9-12 testable years, have much worse worst-year losses
  than the baseline, and have p 0.168-0.311. Their 1st/2nd halves are
  inconsistent: for example GM sequential strict is +2.29/+1.59 but only 9
  years, and net income strict is -3.03/+4.14.
- The missing-allowed versions are consistently negative or near zero; the
  baseline itself is negative in small caps.
- No small-cap row supports a hard rule.

## 4. Caveats and limits

1. **This is a proxy for the exact pasted rule.** No analyst EPS estimates or
   revision history exists in the saved data. The net-income contraction test
   uses quarterly net income, not EPS; share-count changes and one-off items can
   make EPS revisions differ from net-income changes.
2. **Quarterly coverage is thin and non-random.** Gross margin is available for
   only 30-40% of nonfinancial rows; net income for 56-65% of rows. Early years
   and small caps are especially sparse (large 2010: 26 of 270 nonfinancial
   rows; small 2011: 11 of 71). Strict fail-closed results are heavily driven
   by data availability, as the large 4,622 blocked rows and 540 blocked
   baseline holdings show.
3. **Financial exemption applies only to gross margin.** Banks, insurers and
   other financials are exempt from gross-margin tests, but net-income tests
   and the combined falling-knife proxy still apply to them. A different
   financial-sector treatment could change some cells.
4. **Quarterly data is point-in-time, but tag and fiscal-calendar differences
   remain.** Some firms use 52/53-week years or omit a quarterly tag; spacing
   rules (60-120 days, 330-400 days) are applied consistently and missing values
   fail closed. Extreme margins (63 large quarter ends with |GM| > 2) are kept
   as reported and recorded in validation; they can distort a small number of
   means.
5. **No intra-year path beyond the pre-entry quarters.** The latest two
   reported quarters before 1 July are used. A deterioration that appears after
   entry, or in a later 10-Q, cannot be seen.
6. **The panels are 2010-2025, not 20 years.** Large has 16 yearly observations;
   mid and small have 14-15, and strict gates with the 8-name floor have as few
   as 9-12 testable years. Multiple conditions were tested; p-values are
   one-sided and not corrected. No p-value is below 0.05; the smallest is 0.109
   in large-cap gross margin missing-allowed and 0.121 in large-cap momentum +
   GM missing-allowed, neither of which clears a multiple-testing bar.
7. **No rule promotion.** The frozen mix and buy-zone rule remain unchanged.
   This report does not recommend adding a quarterly margin, net-income or
   falling-knife hard gate.

## 5. Conclusion

The saved quarterly data lets us test the falling-knife rule's gross-margin and
net-income pieces, but the test does not support adding either as a hard
buy-zone gate. The strict versions mainly remove data-poor names and materially
worsen drawdown proxies or cut holdings; the missing-allowed versions show
small or negative spreads and no consistent cross-universe improvement. The
combined falling-knife proxy is below baseline in large and mid caps and mixed
in small caps.

If this line is pursued further, the next step is better quarterly point-in-time
coverage and actual analyst EPS revision history, tested out-of-sample on a new
sample or forward record — not more threshold tuning on the 2010-2025 panel.

## Reproduce

```bash
.venv/bin/python scratch/buyzone_quarterly_deterioration.py
```

The script reads the saved panels, `cache/hf_slim.parquet`, and saved
membership/sector maps; it prints all tables and validation counts and writes no
data or report files.
