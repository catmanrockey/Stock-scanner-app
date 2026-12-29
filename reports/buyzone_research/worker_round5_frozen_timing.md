# Round-five cycle-2 worker: frozen four-signal mix + buy-zone timing overlays

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, bucket, buy-zone rule, alert, `reports/decisions.md`,
production data or another worker's file was changed.

## 1. Bottom line

- I pre-registered and tested **10 timing overlays on the frozen four-signal
  mix** (book/market + gross profit/assets + accruals + Ohlson O, equal
  weight, top quintile held one year) on the large, mid and small annual
  panels: **30 comparisons** (24 harness binary tests + 6 custom staged /
  monthly tests). **0 strict passes, 3 exploratory passes (all in large caps
  only), 0 "promising" rules.** No rule here is a working buy zone.
- **Best candidate: `R09_frozen_off10`** = buy frozen top-quintile names when
  they are **at least 10% below their 52-week high** (no 200-DMA filter).
  - Large caps (2010-2025): **+6.17 pp a year** mean winsorised excess vs the
    same-year universe, t **2.07**, halves **+7.95 / +4.40 pp**, worst year
    **-8.49 pp**, beat-universe **51.2%**, 10 of 16 years positive, **23.8
    names a year**, CAGR **19.3%** vs frozen baseline **17.0%** and universe
    **14.3%**. Shuffle p 0.003; raw normal p about 0.019; **Bonferroni p 0.57
    across 30 tests** -> exploratory only.
  - Mid caps: +1.95 pp, t 0.58, halves **-1.70 / +5.59**, beat 43.9%,
    CAGR 13.3% vs frozen 13.1%. Small caps: +2.98 pp, t 0.82, halves
    +0.42 / +5.54, beat 46.7%, CAGR 17.8% vs frozen 17.8%.
  - Cost sanity: 77.4% one-way yearly turnover -> about **0.15 pp a year** at
    10 bp a side (0.31 pp at 20 bp). Costs do not explain the large-cap edge.
  - It is **not good enough**: it works only in large caps, fails the
    multiple-testing bar and fails the mid-cap half/beat conditions. Treat it
    as an exploratory lead for a new sample, not a rule.
- **Second: `R02_frozen_off15`** (frozen top quintile + at least 15% off high,
  no trend filter). Large: +6.36 pp, t 1.95, halves +8.57 / +4.15, worst
  **-15.84 pp**, beat 52.0%, CAGR 19.1% vs frozen 17.0%, exploratory only.
  Mid: +0.86 pp, first half **-8.90 pp**, worst -35.03 pp, beat 42.1%,
  CAGR 11.2% vs frozen 13.1%. Small: +2.57 pp, first half -2.75 pp, worst
  -32.54 pp, beat 48.4%, CAGR 17.0% vs frozen 17.8%. Not good.
- **Adding "above the 200-DMA" to the frozen quality mix did not help.**
  `R01` (10-25% off high + above 200DMA) is negative in all three universes
  (-0.27 / -3.23 / -2.65 pp); `R03` (above 200DMA only) is about zero
  (+0.66 / -3.31 / +1.73 pp); `R08` (50DMA above 200DMA + 10-25% off high)
  looks big in large caps (+10.72 pp) but has t 1.24, worst -26.25 pp, beat
  46.9%, price-derived 12m excess only **+1.77 pp** (vs +10.72 on the panel
  return), and is negative in mid (-12.50) and small (-7.14) -> reject.
- **Staged entry (`R05`) looked strong in large caps but is not good.**
  Half the money buys frozen names >=15% off high, half buys frozen names
  >=25% off high (cash if a tranche has no names). Large: **+9.26 pp**,
  t 2.08, halves +10.46 / +8.07, CAGR **21.5%** vs frozen 17.0%, beat 52.0%,
  cost about 0.18 pp/y; but worst year **-20.92 pp**, raw Bonferroni p 0.57,
  and mid caps fail (first half -9.68 pp, worst -31.19 pp, beat 42.1%,
  CAGR 12.1% vs frozen 13.1%). In large caps both tranches were filled every
  year (100% invested), so it is really a 50/50 blend of the 15% and 25%
  off-high subsets, not a cash-timing rule.
- **Weak-breadth gate (`R06`)** only fired in **2 of 16 large years** (2010,
  2022; mid/small: 2020, 2022). Its active-year excess looks large (large
  +4.41 pp; small +18.61 pp, t 4.95) but cash in all other years cuts large
  CAGR to **3.2%** vs frozen 17.0% (small 6.7% vs 17.8%), and it fails the
  active-years / average-names gates. Do not use it as a buy gate.
- **Monthly zone entry (`R10`)** was negative in large (-2.56 pp a month-cohort
  vs universe; active) and mid (-5.88 pp), and small (+2.02 pp) did not beat
  the frozen mix held every month (+2.46 pp active). Reject.
- The frozen top-quintile baseline itself is **not proven** by this harness:
  large +3.05 pp (t 1.54), mid +1.00 pp (t 0.38), small +2.02 pp (t 0.76);
  none passes exploratory/strict. This matches `reports/decisions.md`.

## 2. What is new vs prior rounds

- Round 3 `worker_round3_ensemble.md` tested frozen-mix baselines, rank
  scorecards, voting, walk-forward ridge/logistic and role separation (value,
  quality, trend, risk). It did **not** test whether a buy-zone **timing
  overlay** (subset or cash gate on the frozen top quintile) improves that
  mix, and did not use a 10-25% pullback band, staged entry, breadth gate,
  volatility-scaled band or monthly zone entry on the frozen universe.
- Cycle 1 round-five workers tested `off-high >=15% & above 200DMA` and other
  price rules on the whole price universe, not conditional on the frozen
  top quintile.
- R04 uses `days_since_high` from the path panel; R08 uses the 50-day and
  200-day averages from the July price-feature panel / month-end path panel;
  R05 and R10 are portfolio rules, not binary stock filters.
- R01/R02/R03/R09 are the build-up decomposition (zone + trend, each alone)
  so we can see whether the frozen quality filter changes the old
  exploratory direction.

## 3. Data and method

- Panels: `data/panel.csv` (large, 2010-2025, 6,824 rows, 664 tickers),
  `data/panel_mid.csv` (mid, 2012-2025, 2,700 rows, 472 tickers),
  `data/panel_sp600.csv` (small, 2011-2025, 3,265 rows, 414 tickers). These
  are July annual panels and are **not strict point-in-time**; restatements
  can leak. `fwd` is the 1-year forward return.
- **Frozen top-quintile mask:** within each date and panel, percentile ranks
  of `bm` (higher better), `gpa` (higher), `accruals` (lower), `ohlson`
  (lower), mean of the four, all four finite, date-wise percentile >= 0.80.
  It matches `_rule_frozen_mix` in `tools/safe_buy_eval.py` on all three
  panels (verified: identical masks, 729 / 332 / 349 frozen rows).
- Price features merged on ticker + date from
  `scratch/worker_validation/panel_price_features.csv.gz`:
  `off_high_52` (1 - close / 52-week high), `px_vs_200` (>0 = above 200DMA),
  `vol_1y` (annualized), `fwd_12m` (price-derived check), `dma200`. Coverage
  of `off_high_52`: large 98.5%, mid 94.8%, small 97.7%.
- `dma50` and `days_since_high` from
  `scratch/worker_round3_path/path_panel.parquet`: latest month-end on or
  before the panel date, within 45 days (`dma50_pp`, `days_since_high_pp`).
  Coverage: 99.6% / 94.9% / 99.9% for dma50, 98.5% / 94.7% / 97.7% for
  days_since_high. Price features are at the July date; these path fields
  are month-end closes (a small timing difference).
- Market breadth: for each panel/date, share of rows with finite `px_vs_200`
  that are above their 200-DMA.
- Harness: `tools/safe_buy_eval.py:evaluate_mask`, same-date winsorised
  (1%/99%) yearly excess vs the equal-weight eligible universe, t across
  active years, halves split by the harness midpoint (large 2010-2017 vs
  2018-2025; mid 2012-2019 vs 2020-2025; small 2011-2018 vs 2019-2025),
  worst year, beat-universe %, 300 shuffles, Bonferroni `n_tested = 30`
  (10 ideas x 3 universes, including the custom ideas).
- Missing inputs fail closed. A rule may hold cash / select zero names.
  Decisions use only rows dated on or before the decision date; `fwd` is
  used only as the outcome.
- Verdicts: strict = harness `passes_strict`; exploratory = harness
  `passes_exploratory`; promising = positive excess in both halves of large
  AND mid, positive small, >=5 names per active year, worst year >= -15 pp,
  beat-universe >50%, overlay mean excess AND CAGR >= frozen baseline in
  large and mid, and a clear economic reason. Full text:
  `scratch/worker_round5_frozen_timing/PRE_REGISTRATION.md`.

## 4. The 10 pre-registered ideas

All require the frozen top quintile first. `off` = 52-week off-high fraction.

| ID | Name | Exact condition on top of the frozen top quintile |
|---|---|---|
| R01 | `frozen_zone_10_25_trend` | 0.10 <= off <= 0.25 AND price above 200DMA |
| R02 | `frozen_off15` | off >= 0.15 |
| R03 | `frozen_above200` | price above 200DMA |
| R04 | `frozen_recent_high_pullback` | 0.10 <= off <= 0.25 AND above 200DMA AND days since 52W high <= 126 |
| R05 | `frozen_staged_entry` | Custom: half the capital buys frozen names with off >= 0.15, half buys frozen names with off >= 0.25 (equal weight); unfilled half earns 0% that year |
| R06 | `frozen_weak_breadth_gate` | buy frozen names only when market breadth < 40%; otherwise cash |
| R07 | `frozen_vol_scaled_zone` | off >= max(0.10, 1Y volatility) |
| R08 | `frozen_50_above_200_zone` | 50DMA > 200DMA AND 0.10 <= off <= 0.25 |
| R09 | `frozen_off10` | off >= 0.10 (a 10% drawdown from the 52-week high; no trend filter) |
| R10 | `frozen_monthly_zone_entry` | Custom: each month-end, buy frozen names with 0.10 <= off <= 0.25 AND close > 200DMA, hold 12 months (overlapping cohorts); cash if none |

## 5. Results

### 5.1 Frozen baseline and reference filter (context, not candidates)

| Row | Universe | Selected | Names/active yr | Mean excess pp | t | Half 1 | Half 2 | Worst yr | Beat univ % | CAGR % | Bench CAGR % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen top quintile | large | 729 | 45.6 | +3.05 | 1.54 | +3.72 | +2.39 | -8.96 | 49.0 | 16.99 | 14.33 |
| Frozen top quintile | mid | 332 | 23.7 | +1.00 | 0.38 | -1.51 | +3.50 | -12.69 | 42.8 | 13.13 | 12.88 |
| Frozen top quintile | small | 349 | 23.3 | +2.02 | 0.76 | -0.86 | +5.32 | -14.34 | 46.1 | 17.83 | 16.67 |
| `off>=15% & above200` (whole panel) | large | 263 | 16.4 | +0.04 | 0.01 | -2.84 | +2.93 | -17.66 | 42.6 | 12.78 | 14.33 |
| `off>=15% & above200` (whole panel) | mid | 162 | 11.6 | +4.63 | 0.93 | +6.10 | +3.15 | -25.89 | 48.2 | 15.28 | 12.88 |
| `off>=15% & above200` (whole panel) | small | 301 | 20.1 | +6.66 | 2.39 | +9.10 | +3.88 | -5.99 | 47.2 | 23.07 | 16.67 |

Note: the last three rows are the annual July panel on panel rows; this is
not the same sample as round 3's monthly November result (+4.63 pp all
universes). Use it as context only. None passes exploratory/strict.

### 5.2 All 10 rules (mean winsorised yearly excess, pp)

`names` = average selected names per active year. `CAGR` is compounded with
0% cash in years with no names. `Turn` = average one-way yearly turnover;
`cost` is the 10 bp/side (20 bp in brackets) yearly drag. "Expl." / "Strict"
are the harness flags. Custom rows are not harness-strict.

| Rule | Universe | n | Names | Excess pp | t | Half 1 | Half 2 | Worst yr | Beat % | CAGR % | Frozen CAGR % | Exc vs frozen pp | Turn % | Cost pp | Expl. | Strict | Main failure |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|
| R01 zone 10-25 + trend | large | 99 | 6.2 | -0.27 | -0.05 | +0.70 | -1.25 | -23.98 | 42.4 | 12.1 | 17.0 | -3.33 | 93.9 | 0.19 (0.38) | no | no | negative; worst year; beat |
| R02 off >=15 | large | 296 | 18.5 | +6.36 | 1.95 | +8.57 | +4.15 | -15.84 | 52.0 | 19.1 | 17.0 | +3.31 | 84.6 | 0.17 (0.34) | **yes** | no | Bonferroni 0.78; worst year; mid/small fail |
| R03 above 200DMA | large | 421 | 26.3 | +0.66 | 0.21 | +1.52 | -0.21 | -15.29 | 45.6 | 14.5 | 17.0 | -2.40 | 74.6 | 0.15 (0.30) | no | no | no edge; one half |
| R04 recent-high pullback | large | 64 | 4.3 | +0.40 | 0.07 | +4.24 | -2.97 | -25.20 | 42.2 | 10.8 | 17.0 | -2.66 | 94.6 | 0.19 (0.38) | no | no | thin; one half; worst |
| R05 staged entry (custom) | large | 16 yrs | 18.5 | +9.26 | 2.08 | +10.46 | +8.07 | -20.92 | 52.0 | 21.5 | 17.0 | +6.21 | 85/92 | 0.18 (0.35) | n/a | no | worst -20.9; Bonferroni 0.57; mid fails |
| R06 weak breadth gate | large | 81 | 40.5 | +4.41 | 0.81 | +9.86 | -1.03 | -1.03 | 53.1 | 3.2 | 17.0 | +1.36 | 100 | 0.20 (0.40) | no | no | only 2 active yrs; cash drag; one half |
| R07 vol-scaled zone | large | 73 | 5.2 | +7.76 | 1.17 | +17.38 | -5.07 | -35.80 | 52.1 | 15.2 | 17.0 | +4.71 | 97.2 | 0.19 (0.39) | no | no | second half negative; worst; mid neg |
| R08 50>200 + zone | large | 96 | 6.0 | +10.72 | 1.24 | +7.53 | +13.92 | -26.25 | 46.9 | 21.8 | 17.0 | +7.67 | 96.1 | 0.19 (0.38) | **yes** | no | worst; beat; price-12m only +1.77; mid/small neg |
| R09 off >=10 | large | 381 | 23.8 | +6.17 | 2.07 | +7.95 | +4.40 | -8.49 | 51.2 | 19.3 | 17.0 | +3.12 | 77.4 | 0.15 (0.31) | **yes** | no | Bonferroni 0.57; mid/small fail |
| R10 monthly zone (custom) | large | 185 mo | 6.0 | -2.56 | -1.85 | -2.77 | -2.37 | -49.00 | 37.5 | n/a | n/a | -1.99 | n/a | n/a | n/a | no | negative; overlapping cohorts; worst |
| R01 zone 10-25 + trend | mid | 45 | 4.1 | -3.23 | -0.52 | +6.38 | -11.24 | -45.99 | 42.2 | 7.1 | 13.1 | -4.23 | 95.9 | 0.19 (0.38) | no | no | negative; worst |
| R02 off >=15 | mid | 145 | 10.4 | +0.86 | 0.16 | -8.90 | +10.63 | -35.03 | 42.1 | 11.2 | 13.1 | -0.13 | 84.3 | 0.17 (0.34) | no | no | first half -8.9; worst; beat; CAGR < frozen |
| R03 above 200DMA | mid | 163 | 11.6 | -3.31 | -0.84 | +3.54 | -10.16 | -32.71 | 46.6 | 9.9 | 13.1 | -4.30 | 76.5 | 0.15 (0.31) | no | no | negative; worst |
| R04 recent-high pullback | mid | 31 | 2.8 | +1.84 | 0.21 | +14.31 | -8.55 | -48.29 | 41.9 | 10.3 | 13.1 | +0.84 | 100 | 0.20 (0.40) | no | no | thin; second half neg; worst |
| R05 staged entry (custom) | mid | 14 yrs | 10.4 | +2.25 | 0.35 | -9.68 | +14.18 | -31.19 | 42.1 | 12.1 | 13.1 | +1.25 | 84/89 | 0.17 (0.33) | n/a | no | first half -9.7; worst; beat; CAGR < frozen |
| R06 weak breadth gate | mid | 47 | 23.5 | +7.52 | 0.98 | n/a | +7.52 | -0.12 | 38.3 | 5.4 | 13.1 | +6.52 | 100 | 0.20 (0.40) | no | no | only 2 active yrs (2020, 2022); beat; cash drag |
| R07 vol-scaled zone | mid | 32 | 3.2 | -4.76 | -0.58 | +0.39 | -12.49 | -44.55 | 28.1 | 2.6 | 13.1 | -5.76 | 100 | 0.20 (0.40) | no | no | negative; thin; worst |
| R08 50>200 + zone | mid | 46 | 3.5 | -12.50 | -1.86 | -7.99 | -17.75 | -58.48 | 39.1 | -1.1 | 13.1 | -13.49 | 94.2 | 0.19 (0.38) | no | no | negative; worst |
| R09 off >=10 | mid | 189 | 13.5 | +1.95 | 0.58 | -1.70 | +5.59 | -13.86 | 43.9 | 13.3 | 13.1 | +0.95 | 78.6 | 0.16 (0.31) | no | no | first half negative; beat; CAGR ~ frozen |
| R10 monthly zone (custom) | mid | 161 mo | 2.9 | -5.88 | -3.24 | -5.13 | -6.31 | -90.99 | 34.8 | n/a | n/a | -3.08 | n/a | n/a | n/a | no | negative; thin; overlapping |
| R01 zone 10-25 + trend | small | 56 | 4.3 | -2.65 | -0.62 | -2.76 | -2.55 | -28.12 | 41.1 | 14.3 | 17.8 | -4.67 | 90.1 | 0.18 (0.36) | no | no | negative; worst |
| R02 off >=15 | small | 188 | 13.4 | +2.57 | 0.51 | -2.75 | +7.88 | -32.54 | 48.4 | 17.0 | 17.8 | +0.54 | 82.4 | 0.16 (0.33) | no | no | first half neg; worst; beat; CAGR < frozen |
| R03 above 200DMA | small | 177 | 11.8 | +1.73 | 0.42 | +2.84 | +0.48 | -17.83 | 44.1 | 18.3 | 17.8 | -0.29 | 75.7 | 0.15 (0.30) | no | no | no edge; worst; beat |
| R04 recent-high pullback | small | 38 | 2.9 | +9.02 | 1.03 | +3.49 | +13.76 | -25.19 | 47.4 | 21.7 | 17.8 | +6.99 | 94.6 | 0.19 (0.38) | no | no | thin; worst; beat; not strict |
| R05 staged entry (custom) | small | 15 yrs | 13.4 | +4.10 | 0.74 | -3.66 | +11.86 | -28.92 | 48.4 | 18.1 | 17.8 | +1.55 | 82/89 | 0.15 (0.31) | n/a | no | first half neg; worst; thin; beat |
| R06 weak breadth gate | small | 61 | 30.5 | +18.61 | 4.95 | n/a | +18.61 | +14.85 | 47.5 | 6.7 | 17.8 | +16.58 | 100 | 0.20 (0.40) | no | no | only 2 active yrs (2020, 2022); cash drag; beat |
| R07 vol-scaled zone | small | 27 | 3.4 | +12.20 | 1.11 | +11.55 | +12.59 | -38.75 | 63.0 | 8.0 | 17.8 | +10.18 | 100 | 0.20 (0.40) | no | no | thin; worst -38.8; CAGR < frozen |
| R08 50>200 + zone | small | 60 | 4.3 | -7.14 | -1.57 | -8.04 | -6.24 | -31.54 | 41.7 | 8.8 | 17.8 | -9.16 | 90.5 | 0.18 (0.36) | no | no | negative; worst |
| R09 off >=10 | small | 229 | 16.4 | +2.98 | 0.82 | +0.42 | +5.54 | -15.34 | 46.7 | 17.8 | 17.8 | +0.95 | 74.5 | 0.15 (0.30) | no | no | t 0.82; beat 46.7; CAGR = frozen |
| R10 monthly zone (custom) | small | 170 mo | 3.5 | +2.02 | 1.09 | +1.03 | +2.67 | -68.94 | 54.9 | n/a | n/a | -0.45 | n/a | n/a | n/a | no | vs frozen monthly +2.46; worst; overlapping |

R06 small shows p_bonferroni 0.00 in the harness output, but it has only two
active years (2020, 2022) and cash in the rest: it fails the active-year and
name-count gates, and CAGR is 6.7% vs frozen 17.8%. That is why it is not a
pass.

### 5.3 Key candidate detail

**R09 `frozen_off10` in large caps** (buy frozen top-quintile names at least
10% below their 52-week high, hold one year, equal weight, rebalance each
July):

| Year | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Excess pp | +16.24 | -4.54 | +12.42 | +13.99 | +2.55 | -2.43 | +10.91 | +14.46 | -3.37 | +4.37 | +15.81 | -2.55 | +0.46 | -8.49 | -7.76 | +36.71 |

10 of 16 years positive. The largest positive year is 2025 (+36.71 pp); the
edge is not one year only (2010, 2012, 2013, 2016, 2017, 2020 are also
positive) but 2025 is a large contributor and 2023-2024 are negative. The
price-derived 12-month excess over the same rows is +6.50 pp (consistent
with the +6.17 pp panel result), and 3m/6m/12m price-derived excess are
+0.63 / +3.61 / +6.50 pp. So the 12-month direction is consistent, but the
result is exploratory and large-cap only. Do not promote it.

**R02 `frozen_off15` large**: 11 of 16 years positive; positive years include
2010 +16.1, 2012 +14.1, 2013 +19.6, 2017 +17.9, 2020 +25.0, 2025 +30.3;
negative 2011 -3.0, 2015 -7.3, 2021 -5.3, 2023 -15.8, 2024 -6.0. Worse
worst year than R09, and mid/small fail badly.

**R08 `frozen_50_above_200_zone` large** is a red flag example: +10.72 pp on
the panel `fwd` return but only +1.77 pp on price-derived 12-month returns
over the same rows; worst year -26.25 pp, beat 46.9%, mid -12.50, small
-7.14. The large panel number is not robust to the return source. Reject.

**R05 staged entry large** has the best large-cap mean (+9.26 pp) and CAGR
(21.5% vs frozen 17.0%), t 2.08, both halves positive, but worst year -20.92
pp and it fails in mid caps (first half -9.68, worst -31.19, CAGR 12.1 vs
13.1). It is a blend of the 15%-off and 25%-off frozen subsets, not a timing
gate with cash (both tranches were filled every large year). Not good.

**R10 monthly zone entry**: large and mid are negative; small is +2.02 pp
active but the frozen mix held every month did +2.46 pp active, so the zone
did not improve it. Average names are 3-6 a month, the worst cohort is -49 /
-91 / -69 pp, and the monthly cohorts overlap (correlated). Reject.

## 6. Snapshot reading — 2026-12-28 scan (descriptive only)

Method: approximate frozen-mix score on the 2026-12-28
`whole_market_scan.csv.gz` (6,540 rows, 5,440 corporations). Among the 2,329
corporations with all four inputs (P/B > 0 gives book/market; GP/Assets %;
Accruals %; Ohlson O), percentile-rank each, equal-weight, keep the top
quintile (467 rows). Market breadth: **32.3%** of corporations with price and
200-DMA are above the 200-DMA, so the R06 breadth gate is open today. This is
an approximation of the app's frozen score (the app's exact eligibility and
rank may differ) and it is not a buy signal.

| Ticker | Status | Frozen top quintile? | Score pct | Off high | Above 200DMA | R01 | R02 | R03 | R06 | R09 |
|---|---|---|---:|---:|:---:|:---:|:---:|:---:|:---:|:---:|
| BBY | IN BUY ZONE | no | 0.562 | 13.8% | yes | no | no | no | no | no |
| HRB | IN BUY ZONE | not computed (P/B missing) | n/a | 17.8% | yes | - | - | - | - | - |
| EZPW | IN BUY ZONE | **yes** | 0.822 | 38.8% | no | no | **yes** | no | **yes** | **yes** |
| MCY | IN BUY ZONE | not computed (Ohlson missing) | n/a | 35.2% | no | - | - | - | - | - |
| PRDO | IN BUY ZONE | not computed (GP/Assets missing) | n/a | 27.9% | no | - | - | - | - | - |
| SAIC | IN BUY ZONE | no | 0.164 | 16.3% | yes | no | no | no | no | no |
| SWK | Tactical (no buy zone) | no | 0.469 | 16.7% | yes | no | no | no | no | no |
| SPOK | Cheap, not Core Quality | **yes** | 0.951 | 22.0% | yes | **yes** | **yes** | **yes** | **yes** | **yes** |
| ECPG | Cheap, not Core Quality | not computed (GP/Assets, Ohlson missing) | n/a | 22.8% | yes | - | - | - | - | - |

- Among the **18 `IN BUY ZONE`** names, only **3** are in the approximate
  frozen top quintile: **EZPW (0.822), ADBE (0.913), BRC (0.804)**. All three
  are **below their 200-DMA**, so R01 and R03 select 0; R02, R06 and R09
  select all 3.
- **SWK** and **BBY** are not in the frozen top quintile; **SPOK** is, and it
  also passes R01/R02/R03/R09 (22.0% off high, above 200-DMA) and is in the
  R05 15%-off tranche (not the 25%-off tranche). **ECPG** cannot be scored on
  the frozen mix because GP/Assets % and Ohlson O are missing (missing fails
  closed). HRB, MCY and PRDO also lack at least one mix input.
- R04 (days since high), R07 (1Y volatility), R08 (50DMA) and R10 (monthly
  path) are not computable from the current scan fields and are marked "not
  checked". The positive flags above are descriptive, not evidence.

## 7. Limits

- The evidence is in-sample on annual July panels that are **not strict
  point-in-time**; restatements can leak. There is no separate point-in-time
  or forward sample here.
- Price features are merged at the July date; dma50 and days_since_high come
  from month-end path rows up to 45 days earlier, a small timing mismatch.
- 30 comparisons were tried in this worker alone (plus all prior rounds).
  R09's adjusted p (0.57) is far from 0.05; small raw p-values do not survive
  multiple-testing correction. The custom R05 and R10 p-values are
  approximate normal one-sided values (no shuffle test) and R10's monthly
  cohorts overlap.
- The harness mean excess averages active years only (cash years have no
  excess); CAGR includes 0% cash in empty years. Cost drag is approximate
  (one-way turnover x 10/20 bp a side) and not deducted inside the harness
  p-values.
- Some subsets are thin: R04 about 4 names/year in large and 3 in mid/small;
  R08 about 6 in large and 3-4 elsewhere; R07 about 5 in large and 3 in
  mid/small.
- SWK/SPOK/ECPG snapshot facts: SWK $102.17, 16.7% off high, above $88.74
  200-DMA; SPOK $10.90, 22.0% off, above $10.35; ECPG $97.82, 22.8% off,
  above $91.39. They are above their 200-DMA but 16.7-22.8% below high; none
  has a frozen safe buy. Snapshot frozen-score inputs are incomplete for
  HRB, MCY, PRDO and ECPG (fail closed).
- No forward test, taxes, liquidity or market impact is modelled.

## 8. What would prove a rule, and what cycle 3 should try

- For **R09** (frozen top quintile + at least 10% off high) to be more than
  exploratory, it needs: point-in-time fundamentals, a fresh out-of-sample or
  forward sample, replication in mid/small (or a clear explanation of why it
  is large-only), sector/size-adjusted benchmarks (to check it is not just a
  value/size tilt), and a pre-registered forward test with costs. Its edge is
  from drawdown-conditioned frozen quality in large caps, not from the
  200-DMA trend filter (which did not help here).
- Cycle 3 should test whether the **drawdown band itself** (10-15% vs 15-25%
  vs 25%+) is stable on a new sample, and whether the large-cap edge survives
  sector and size controls. Do not tune thresholds on this same panel.
- If the team wants a **buy zone that uses the frozen mix**, R09 is the only
  lead worth a new test; otherwise keep the frozen rule and wait for the
  point-in-time/forward-record freeze lift.
- Do not use R06 (two active years and large cash drag), R08 (return-source
  conflict), R10 (negative large/mid, overlapping cohorts) or R01/R03 (trend
  filter on frozen quality) as buy rules.

## 9. Files and reproduce

All under `scratch/worker_round5_frozen_timing/`:

- `PRE_REGISTRATION.md` — the 10 rules, thresholds, data and verdicts written
  before results.
- `run_frozen_timing.py` — main script (baselines, binary harness rules,
  R05 staged, R10 monthly, snapshot, sanity checks).
- `binary_rule_results.csv` — all 24 binary harness rows (3 universes x 8
  rules) with strict/exploratory/failure flags, turnover/cost fields.
- `custom_rule_results.csv` — R05 staged and R10 monthly results by universe.
- `idea_summary.csv` — one row per rule with key large/mid/small numbers,
  strict/exploratory/promising verdicts.
- `frozen_baseline_results.csv`, `reference_off15_above200_results.csv` —
  baseline and whole-panel reference harness rows.
- `R05_staged_yearly_<universe>.csv`, `R10_monthly_zone_<universe>.csv` —
  yearly / monthly cohort detail.
- `key_yearly_detail.csv` — per-year excess for R02 and R09 by universe.
- `snapshot_rules.csv`, `snapshot_summary.json` — 2026-12-28 descriptive
  frozen-mix rule flags for SWK, SPOK, ECPG, BBY, HRB, MCY, SAIC, PRDO, EZPW.
- `run_summary.json`, `run.log`, `run_console2.log` — machine summary and
  run output.

Report: `reports/buyzone_research/worker_round5_frozen_timing.md` (this file).

Checks run: `tools/safe_buy_eval.py --check` PASS; `run_frozen_timing.py`
exit 0; frozen mask equals `_rule_frozen_mix` on all panels; no binary rule
selects a non-frozen row; row counts, snapshot numbers and R09 yearly detail
spot-checked. No production, app, frozen file, production data or another
worker's file was edited; nothing was committed.
