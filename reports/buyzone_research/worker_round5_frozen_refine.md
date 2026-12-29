# Round-five cycle-3 worker: frozen four-signal mix, 10 refinements

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, bucket, buy-zone rule, alert, `reports/decisions.md`,
production data or another worker's file was changed.

## 1. Bottom line

- I pre-registered and tested **exactly 10 refinements** of the cycle-2 lead
  (frozen four-signal top quintile + a pullback / trend / valuation overlay)
  on the large, mid and small annual panels: **30 primary tests** (10 ideas x 3
  universes) plus labelled robustness checks. Result: **0 strict passes, 0
  "promising" rules.** No refinement turns the cycle-2 lead into a buy zone
  that works in both large and mid caps.
- **Best: F02 `frozen_off12`** = frozen top quintile + price at least **12%
  below its 52-week high** (no trend filter).
  - Large caps: **+5.83 pp/yr** mean winsorised excess vs same-year universe,
    t **2.27**, halves **+7.91 / +3.75**, worst year **-8.49 pp**, beat-universe
    **51.69%**, 10/16 positive years, 22.1 names/yr, CAGR **19.11%** vs frozen
    **16.99%** and universe **14.33%**; exploratory only (shuffle p 0.00,
    Bonferroni p 0.35 across 30 tests).
  - Mid caps: +3.04 pp, t 0.80, halves **-1.08 / +7.16**, worst **-15.27 pp**,
    beat-universe **44.19%**, CAGR 14.04% vs frozen 13.13% and universe 12.88%.
    It fails the mid-cap half, beat-universe and 5%-name bars.
  - Small caps: +4.34 pp, t 0.98, beats 47.60%, worst -15.98 pp.
- **F01 `frozen_off8`** is almost the same: large +5.39 pp (t 1.99, halves
  +6.80/+3.97, worst -8.80, beat 50.83%), mid +0.94 pp (half1 -3.10, beat
  44.29%). **F08 `frozen_off10_bm50`** is the only large-cap rule above 50%
  beat with a positive first half (+6.07 pp, t 1.47, beat 50.68%), but mid is
  +1.50 pp with half1 -2.14 and worst -31.46 pp. None is good in both large
  and mid.
- **Adding a trend filter to the frozen quality mix did not fix it**: F05
  (above 200DMA) is weak in large (+1.80) and negative in mid (-4.52); F06
  (50DMA > 200DMA) looks large (+10.83) but has t 1.27, worst -18.19 pp, beat
  46.36% and mid -7.71 pp; F07 (near 200DMA) is also weak/negative. F03
  (positive momentum), F04 (low volatility) and F09 (cap at 30% off high) fail
  in large and/or mid. **F10** (monthly overlapping 12-month cohorts) is
  negative in large (-1.20 pp active, Newey-West t -0.64) and mid (-3.25 pp,
  NW t -1.27).
- **Conclusion: no cycle-3 refinement is a working buy zone.** The only
  repeatable-looking result remains the cycle-2 exploratory lead itself:
  frozen quality + a 10-15% drawdown from the 52-week high in **large caps
  only**. It is not robust enough to promote and does not work in mid caps.
- Snapshot 2026-12-28 (descriptive only, not a buy signal): only 3 of the 18
  `IN BUY ZONE` names are in the approximate frozen top quintile (EZPW, ADBE,
  BRC), all below their 200-DMA; **SPOK** is in the top quintile and passes
  F01/F02/F03/F05/F08/F09, while **SWK**, **BBY** are not in it and
  **ECPG**, HRB, MCY, PRDO lack at least one mix input (fail closed).

## 2. Data and method

- Panels: `data/panel.csv` (large, 2010-2025, 6,824 rows, 664 tickers),
  `data/panel_mid.csv` (mid, 2012-2025, 2,700 rows, 472 tickers),
  `data/panel_sp600.csv` (small, 2011-2025, 3,265 rows, 414 tickers). Annual
  July rows; `fwd` is the 1-year forward return. **Not strict point-in-time**;
  restatements can leak.
- Frozen top-quintile mask: `_rule_frozen_mix` in `tools/safe_buy_eval.py`
  (book/market + gross profit/assets + accruals + Ohlson O, equal weight,
  top 20% within date). Verified identical on all three panels (729 / 332 /
  349 frozen rows).
- Price features merged from
  `scratch/worker_validation/panel_price_features.csv.gz`:
  `off_high_52` (1 - close / 52-week high), `px_vs_200` (>0 = above 200DMA),
  `vol_1y`, `px_mom12_1`, `dma200`, `fwd_12m`. `dma50` from
  `scratch/worker_round3_path/path_panel.parquet`, latest month-end on or
  before the panel date within 45 days.
- Harness: `tools/safe_buy_eval.py:evaluate_mask` (`--check` passed):
  same-date winsorised (1%/99%) yearly excess vs the equal-weight eligible
  universe, t across active years, halves split by the harness midpoint,
  worst year, beat-universe %, 300 shuffles, 300 bootstraps, seed 20261229,
  **Bonferroni n_tested = 30** (10 ideas x 3 universes). Missing inputs fail
  closed; a rule may select zero names (cash).
- Baselines (not counted in n_tested): frozen top quintile on the same panel;
  none is strict. Frozen baseline large +3.05 pp (t 1.54, halves +3.72/+2.39,
  worst -8.96, beat 48.97%, CAGR 16.99% vs universe 14.33%); mid +1.00 pp
  (t 0.38, halves -1.51/+3.50, worst -12.69, beat 42.77%, CAGR 13.13% vs
  12.88%); small +2.02 pp (t 0.76, halves -0.86/+5.32, worst -14.34, beat
  46.13%, CAGR 17.83% vs 16.67%).
- Verdicts: strict = harness `passes_strict`; exploratory = harness
  `passes_exploratory`; **promising** = positive mean excess in both halves
  and beat-universe >50% in BOTH large and mid, >=5 average names per active
  year, worst year >= -15 pp, positive CAGR vs frozen baseline AND vs universe
  in large and mid, and a clear economic reason. Exploratory only; never
  proven.
- Robustness diagnostics (not used to select or claim significance): for every
  F01-F09 rule and universe, rerun the harness with `fwd` replaced by
  `fwd_12m` (price-derived 12m return), and report mean active-year excess
  excluding 2020. Diagnostics are labelled and not counted as new hypotheses.
- Costs: average one-way yearly turnover on the selected ticker set, cost =
  2 x turnover x 10 bp (base) or 20 bp.
- No lookahead: decisions use only data at or before the decision date; `fwd`
  is the outcome only.

## 3. The 10 pre-registered ideas

Fixed before results; full text in `PRE_REGISTRATION.md`. All require the
frozen top quintile first. `off` = `off_high_52`; `above200` = `px_vs_200 > 0`;
`mom` = `px_mom12_1`; `vol` = `vol_1y`; `vol_med` = median finite `vol` in the
same date rows; `bm_pct` = date-wise percentile rank of `bm`; `golden` =
`dma50_pp > dma200_pp`; `near200` = `0 < px_vs_200 <= 0.10`.

| ID | Name | Exact condition on top of the frozen top quintile |
|---|---|---|
| F01 | `frozen_off8` | `off >= 0.08` |
| F02 | `frozen_off12` | `off >= 0.12` |
| F03 | `frozen_off10_mom_pos` | `off >= 0.10` AND `mom > 0` |
| F04 | `frozen_off10_lowvol` | `off >= 0.10` AND `vol <= vol_med` |
| F05 | `frozen_off10_above200` | `off >= 0.10` AND `above200` |
| F06 | `frozen_off10_golden` | `off >= 0.10` AND `golden` |
| F07 | `frozen_off10_near200` | `off >= 0.10` AND `0 < px_vs_200 <= 0.10` |
| F08 | `frozen_off10_bm50` | `off >= 0.10` AND `bm_pct >= 0.50` |
| F09 | `frozen_off10_cap30` | `0.10 <= off <= 0.30` |
| F10 | `frozen_off10_monthly` | Custom: each month-end, take the frozen top-quintile list from the latest July panel at or before that month, buy names with `off = 1 - close / 252-day high >= 0.10`, hold 12 months (overlapping cohorts); cash if none. |

What is new vs prior cycles: cycle 2's R09 was `frozen_off10`; F01/F02 test
nearby thresholds (8%, 12%), and F03-F09 add one specific confirmation filter
(momentum, low vol, 200DMA, 50DMA>200DMA, near-200DMA, valuation, upper cap).
F10 changes the decision frequency to monthly. None repeats a prior rule
exactly.

## 4. Primary results — F01 to F09 (30 tests)

`n` = selected rows; `names/yr` = average selected names per active year;
`exc` = mean winsorised yearly excess vs same-year universe (pp); `h1/h2` =
first/second half mean excess (pp); `worst` = worst active year (pp); `beat` =
share of selected rows beating raw same-year universe mean; `CAGR` vs `froz`
(frozen baseline CAGR) and `univ`; `turn` = average one-way yearly turnover;
`cost` = 10 bp/side drag. `E` = exploratory pass; `S` = strict pass.

### Large caps (2010-2025, 16 years)

| Rule | n | names/yr | exc | t | h1 | h2 | worst | beat % | CAGR | froz | univ | turn % | cost pp | p_Bonf | E | S | Main failure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|---|
| F01 off>=8% | 423 | 26.4 | +5.39 | 1.99 | +6.80 | +3.97 | -8.80 | 50.83 | 18.75 | 16.99 | 14.33 | 74.3 | 0.15 | 0.70 | yes | no | Bonferroni; mid fails |
| F02 off>=12% | 354 | 22.1 | +5.83 | 2.27 | +7.91 | +3.75 | -8.49 | 51.69 | 19.11 | 16.99 | 14.33 | 79.7 | 0.16 | 0.35 | yes | no | Bonferroni; mid fails |
| F03 off10+mom>0 | 147 | 9.8 | +2.78 | 0.73 | +9.79 | -5.23 | -27.03 | 48.30 | 16.14 | 16.99 | 14.33 | 92.2 | 0.18 | 1.00 | no | no | second half negative; worst; beat |
| F04 off10+lowvol | 69 | 5.3 | +3.92 | 1.18 | +7.45 | +0.89 | -17.10 | 44.93 | 15.50 | 16.99 | 14.33 | 97.6 | 0.20 | 1.00 | no | no | worst; beat; Bonferroni |
| F05 off10+above200 | 105 | 6.6 | +1.80 | 0.29 | +0.70 | +2.90 | -23.98 | 44.76 | 13.48 | 16.99 | 14.33 | 92.4 | 0.18 | 1.00 | no | no | weak; worst; beat |
| F06 off10+50>200 | 110 | 6.9 | +10.83 | 1.27 | +6.75 | +14.90 | -18.19 | 46.36 | 21.81 | 16.99 | 14.33 | 93.5 | 0.19 | 1.00 | yes | no | t 1.27; worst; beat; mid neg |
| F07 off10+near200 | 84 | 5.3 | +2.77 | 0.47 | +0.72 | +4.82 | -23.64 | 47.62 | 14.66 | 16.99 | 14.33 | 91.5 | 0.18 | 1.00 | no | no | weak; worst; beat |
| F08 off10+bm50 | 219 | 13.7 | +6.07 | 1.47 | +7.77 | +4.37 | -9.67 | 50.68 | 18.36 | 16.99 | 14.33 | 76.8 | 0.15 | 1.00 | yes | no | t 1.47; mid fails badly |
| F09 off10-30 | 268 | 16.8 | +2.27 | 0.91 | +3.66 | +0.89 | -7.88 | 46.27 | 16.02 | 16.99 | 14.33 | 82.3 | 0.16 | 1.00 | yes | no | weak; beat; mid neg |

### Mid caps (2012-2025, 14 years)

| Rule | n | names/yr | exc | t | h1 | h2 | worst | beat % | CAGR | froz | univ | turn % | E | S | Main failure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|---|
| F01 off>=8% | 210 | 15.0 | +0.94 | 0.29 | -3.10 | +4.98 | -16.09 | 44.29 | 12.65 | 13.13 | 12.88 | 73.0 | no | no | half1 negative; beat; worst; CAGR < frozen |
| F02 off>=12% | 172 | 12.3 | +3.04 | 0.80 | -1.08 | +7.16 | -15.27 | 44.19 | 14.04 | 13.13 | 12.88 | 81.5 | no | no | half1 negative; beat; worst |
| F03 off10+mom>0 | 66 | 5.1 | +0.24 | 0.04 | +9.76 | -10.88 | -22.35 | 37.88 | 12.22 | 13.13 | 12.88 | 93.0 | no | no | second half neg; worst; beat; thin risk |
| F04 off10+lowvol | 45 | 3.5 | -7.58 | -1.85 | -4.28 | -10.42 | -33.59 | 42.22 | 5.45 | 13.13 | 12.88 | 96.7 | no | no | negative; thin; worst |
| F05 off10+above200 | 50 | 4.6 | -4.52 | -0.76 | +4.40 | -11.95 | -45.99 | 42.00 | 6.12 | 13.13 | 12.88 | 97.4 | no | no | negative; thin; worst |
| F06 off10+50>200 | 54 | 3.9 | -7.71 | -1.46 | -7.67 | -7.75 | -42.35 | 42.59 | 3.51 | 13.13 | 12.88 | 95.4 | no | no | negative; thin; worst |
| F07 off10+near200 | 35 | 3.2 | -1.87 | -0.25 | +12.29 | -13.68 | -34.76 | 42.86 | 7.30 | 13.13 | 12.88 | 96.4 | no | no | negative; thin; worst |
| F08 off10+bm50 | 107 | 7.6 | +1.50 | 0.25 | -2.14 | +5.14 | -31.46 | 42.06 | 10.04 | 13.13 | 12.88 | 80.4 | no | no | half1 neg; worst; beat; CAGR < frozen |
| F09 off10-30 | 112 | 8.0 | -2.25 | -0.62 | +0.55 | -5.04 | -25.03 | 41.96 | 10.15 | 13.13 | 12.88 | 91.2 | no | no | negative; worst; beat |

### Small caps (2011-2025, 14 active years)

| Rule | n | names/yr | exc | t | h1 | h2 | worst | beat % | CAGR | froz | univ | turn % | E | S | Main failure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|:---:|---|
| F01 off>=8% | 249 | 17.8 | +4.48 | 1.34 | +1.12 | +7.85 | -14.99 | 47.79 | 19.44 | 17.83 | 16.67 | 72.1 | yes | no | beat; Bonferroni; mid fails |
| F02 off>=12% | 208 | 14.9 | +4.34 | 0.98 | +1.96 | +6.71 | -15.98 | 47.60 | 18.54 | 17.83 | 16.67 | 77.2 | yes | no | beat; worst; Bonferroni |
| F03 off10+mom>0 | 97 | 7.5 | -0.07 | -0.02 | -1.36 | +1.04 | -31.03 | 45.36 | 13.41 | 17.83 | 16.67 | 88.0 | no | no | negative; worst |
| F04 off10+lowvol | 74 | 5.7 | -11.87 | -2.20 | -13.91 | -10.12 | -39.15 | 31.08 | 4.13 | 17.83 | 16.67 | 81.6 | no | no | negative; worst |
| F05 off10+above200 | 68 | 5.2 | -0.53 | -0.15 | -2.10 | +0.81 | -21.65 | 44.12 | 15.86 | 17.83 | 16.67 | 89.8 | no | no | negative; worst |
| F06 off10+50>200 | 79 | 5.6 | -6.07 | -1.35 | -9.62 | -2.52 | -31.54 | 43.04 | 9.29 | 17.83 | 16.67 | 89.3 | no | no | negative; worst |
| F07 off10+near200 | 45 | 3.8 | -1.74 | -0.25 | -3.86 | -0.23 | -42.98 | 40.00 | 14.13 | 17.83 | 16.67 | 96.0 | no | no | negative; thin; worst |
| F08 off10+bm50 | 121 | 8.6 | +10.61 | 1.84 | +9.84 | +11.39 | -15.86 | 55.37 | 23.13 | 17.83 | 16.67 | 76.0 | yes | no | worst; Bonferroni; large/mid fail |
| F09 off10-30 | 141 | 10.1 | -7.36 | -1.87 | -5.34 | -9.38 | -30.09 | 39.01 | 9.60 | 17.83 | 16.67 | 80.8 | no | no | negative; worst |

## 5. F10 — monthly overlapping 12-month cohorts

Frozen list from the latest July panel; at each month-end buy frozen names
with `off >= 0.10`, equal weight, hold 12 months; cash if none. Overlapping
monthly cohorts are correlated, so the Newey-West t (12 lags) is the primary
t; the July-only rows give non-overlapping annual cohorts for comparison.

| Universe | Active months | Avg names | Mean active excess pp | NW t | Half1 | Half2 | Worst month pp | Beat % | Frozen monthly active pp | July-only mean pp | July t | July h1/h2 | July worst pp | July beat % | July CAGR vs frozen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| large | 185 | 22.6 | -1.20 | -0.64 | -0.70 | -1.67 | -46.79 | 41.08 | -0.56 | +1.45 | 0.53 | +4.27 / -1.36 | -13.30 | 50.00 | 15.92 vs 16.01 |
| mid | 161 | 9.6 | -3.25 | -1.27 | -6.31 | -1.12 | -59.11 | 36.65 | -3.62 | +0.62 | 0.16 | -0.71 / +1.62 | -17.90 | 35.71 | 14.10 vs 11.85 |
| small | 170 | 11.3 | +2.89 | 1.13 | -0.68 | +5.70 | -41.59 | 60.59 | +2.02 | +1.57 | 0.42 | -1.74 / +4.05 | -14.60 | 50.00 | 17.27 vs 16.23 |

F10 fails in large and mid caps (negative active mean excess, negative NW t,
weak beat rate, large worst-cohort losses). The July-only large subset shows
+1.45 pp, far below the cycle-2 R09 large result (+6.17 pp); that gap is
itself a warning that the large-cap lead is sensitive to the sample and price
source. F10 is rejected.

## 6. Robustness checks

### 6.1 Price-derived 12-month returns (`fwd_12m`)

Same rows and masks, return switched from panel `fwd` to price-derived
`fwd_12m` (eligible rows with a finite 12-month price). Large/mid examples:

| Rule | Large exc (panel -> price) | Large t (price) | Mid exc (panel -> price) | Mid t (price) | Small exc (price) |
|---|---|---|---:|---:|---:|---:|
| F01 off>=8% | +5.39 -> +5.28 | 1.95 | +0.94 -> +0.74 | 0.22 | +4.40 |
| F02 off>=12% | +5.83 -> +5.71 | 2.23 | +3.04 -> +2.92 | 0.75 | +4.22 |
| F06 off10+50>200 | +10.83 -> +10.75 | 1.26 | -7.71 -> -8.10 | -1.54 | -5.99 |
| F08 off10+bm50 | +6.07 -> +5.90 | 1.43 | +1.50 -> +1.42 | 0.23 | +10.52 |

The large-cap F01/F02/F08 results are not an artifact of the panel return
column: price-derived results are almost identical. F06's large number is
also consistent across return sources, but it still fails t/worst-year/beat
and is negative in mid and small.

### 6.2 Excluding 2020 (diagnostic only)

| Rule | Large excl-2020 pp | Mid excl-2020 pp |
|---|---:|---:|
| F01 off>=8% | +4.80 | -0.41 |
| F02 off>=12% | +5.09 | +1.02 |
| F06 off10+50>200 | +12.76 | -6.81 |
| F08 off10+bm50 | +4.45 | -2.16 |

The large-cap edge of F01/F02 is not just 2020. Mid-cap F01 turns negative
without 2020; F02 is only +1.02 pp. No rule becomes good by removing 2020.

### 6.3 Turnover and cost

One-way yearly turnover is 72-97% depending on the rule. At 10 bp a side the
drag is about 0.15-0.20 pp a year (0.29-0.39 pp at 20 bp). Costs do not change
any verdict.

## 7. Snapshot — 2026-12-28 scan (descriptive only, not a buy signal)

Approximate frozen-mix score on `whole_market_scan.csv.gz` (6,540 rows, 5,440
corporations; 2,329 have all four inputs; top quintile = 467 rows). Market
breadth is 32.3% above the 200-DMA. Among the 18 `IN BUY ZONE` rows only
EZPW, ADBE and BRC are in the approximate top quintile, and all three are
below their 200-DMA.

| Ticker | Status | Frozen top quintile | Off high | Above 200DMA | F01 | F02 | F03 | F05 | F08 | F09 |
|---|---|---|---:|---:|:---:|:---:|:---:|:---:|:---:|:---:|
| BBY | IN BUY ZONE | no (0.562) | 13.8% | yes | no | no | no | no | no | no |
| HRB | IN BUY ZONE | n/a (P/B missing) | 17.8% | yes | - | - | - | - | - | - |
| EZPW | IN BUY ZONE | yes (0.822) | 38.8% | no | yes | yes | yes | no | yes | no |
| MCY | IN BUY ZONE | n/a (Ohlson missing) | 35.2% | no | - | - | - | - | - | - |
| PRDO | IN BUY ZONE | n/a (GP/Assets missing) | 27.9% | no | - | - | - | - | - | - |
| SAIC | IN BUY ZONE | no (0.164) | 16.3% | yes | no | no | no | no | no | no |
| SWK | Tactical (no buy zone) | no (0.469) | 16.7% | yes | no | no | no | no | no | no |
| SPOK | Cheap, not Core Quality | yes (0.951) | 22.0% | yes | yes | yes | no | yes | yes | yes |
| ECPG | Cheap, not Core Quality | n/a (GP/Assets, Ohlson missing) | 22.8% | yes | - | - | - | - | - | - |

F04 (1Y vol), F06/F07 (50DMA) and F10 (monthly path) are not computable from
the current scan fields and are marked "not checked" in
`snapshot_rules.csv`. Positive flags above are descriptive, not evidence.

## 8. Limits

- In-sample annual July panels, **not strict point-in-time**; restatements can
  leak. No fresh out-of-sample or forward sample exists here.
- 30 primary tests plus many prior rounds; R09/F01/F02 have Bonferroni p 0.35-
  0.70 and fail the strict bar. The Bonferroni count here is 30 for the
   pre-registered tests; robustness diagnostics reuse the same rules and are
  not used for significance.
- Price features are at the July date; `dma50` comes from month-end path rows
  up to 45 days earlier (small timing mismatch). The F10 monthly schedule uses
  the path panel's prices and returns; its July-only large result differs from
  R09 (+1.45 vs +6.17 pp), showing sensitivity to universe/price source.
- Some mid/small subsets are thin (3-5 names/year for F04-F07); a rule can
  return zero names and cash years are included in CAGR.
- Costs are approximate turnover-based estimates; no taxes, liquidity or
  market impact are modelled. No rule here is proven or advice.

## 9. Files and reproduce

All under `scratch/worker_round5_frozen_refine/`:

- `PRE_REGISTRATION.md` — the 10 rules, thresholds and verdicts written before
  results.
- `run_frozen_refine.py` — full analysis script.
- `results_all.csv` — all 27 primary binary rows (F01-F09 x large/mid/small)
  with strict/exploratory flags, turnover and cost fields.
- `idea_summary.csv` — one row per rule with large/mid/small key numbers and
  strict/exploratory/promising verdicts.
- `frozen_baseline_results.csv` — frozen top-quintile baseline per universe.
- `robustness_price12m.csv` — price-derived 12m diagnostic.
- `excl_2020.csv` — excluding-2020 diagnostic.
- `yearly_detail.csv` — per-year selected/universe/excess detail for F01-F09.
- `F10_monthly_summary.csv`, `F10_monthly_<universe>.csv` — monthly F10 stats
  and cohort detail.
- `snapshot_rules.csv`, `snapshot_summary.json` — 2026-12-28 descriptive
  snapshot flags.
- `run_summary.json`, `run.log` — metadata and run output.

Checks run: `tools/safe_buy_eval.py --check` PASS; `run_frozen_refine.py`
exit 0; frozen mask equals `_rule_frozen_mix` on all panels; every selected
mask is a subset of the frozen mask; all 30 primary tests present.

Report: `reports/buyzone_research/worker_round5_frozen_refine.md` (this file).
No production, app, frozen file, production data or another worker's file was
edited; nothing was committed.
