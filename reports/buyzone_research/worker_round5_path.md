# Round-five path worker — 10 new price-path buy-zone rules

Date: 2026-12-29. Research only. No production code, app file, frozen score,
weights, ranks, buy-zone rule, alert, existing report or `reports/decisions.md`
was changed. Everything here is under `scratch/worker_round5_path/`.

## 1. Bottom line

- I pre-registered and tested **exactly 10 new price-path rules** on saved
  month-end prices, 2010-01 to 2025-11 (267,296 rows, 1,738 tickers). The main
  test uses the **16 November cohorts (2010-2025, 22,558 rows)** with the
  12-month forward return and the shared harness
  `tools/safe_buy_eval.py:evaluate_mask`. Four universe checks per rule (`all`,
  `large`, `mid`, `core`) = **40 tests**, Bonferroni `n_tested = 40`.
- **0 strict passes. 8 exploratory passes across 5 rules. 0 rules meet the
  fixed "promising" definition.** No rule here is a working buy zone. The
  frozen rule stays unchanged; no dollar safe-buy level comes from this work.
- **The closest rules** are:
  - **R10 `recent_high_pullback`** (10-25% off high, above 200DMA, 52-week high
    set in the last 126 trading days): all-universe **+2.64 pp** mean 12m
    excess (t 1.56), halves +0.82 / +4.45, worst year **-8.61 pp**, 69% of
    years positive, large +1.52 / mid +2.87. It is exploratory; it fails
    **beat-universe > 50% (45.5%)** and **Bonferroni p = 1.00**.
  - **R07 `higher_low_pullback`** (10-30% off high, above 200DMA, last 3-month
    low above the prior 3-month low): **+1.45 pp** (t 1.19), halves +0.45 /
    +2.45, worst **-8.39 pp**, 69% of years positive, mid +2.65, large -0.04.
    Also exploratory only; fails beat-universe (45.1%) and Bonferroni (1.00).
  - **R02 `sustained_trend_pullback`** (+4.09 pp, t 1.26) and **R06
    `calm_pullback`** (+5.54 pp, t 1.49) show bigger all-universe means, but
    both fail on risk: worst year **-25.5 / -22.1 pp**, and R06 is negative in
    large caps (-6.66 pp). Do not use them as they stand.
  - **R01, R03, R05, R08, R09 fail outright.** R09 (5-15% off high, tight
    3-month base, positive momentum) is **negative** in every universe
    (all -2.07 pp, large -2.27 pp). That is a direct test of "near-high
    shallow dip" and it did not work.
- **The older exploratory filter still looks better:** round three's
  `off15 + above200` (price >=15% below the 52W high and above the 200DMA) had
  +4.63 pp, t 2.79, worst year -6.31 pp, both halves positive, Bonferroni
  p 0.06 (still exploratory). None of the 10 new rules beats that on the
  combined evidence. Do not replace it with anything in this batch.
- **Near-high names:** R09 shows that 5-15% off high with a tight base is not
  a good rule. **BBY (13.8% off high) passes R02, R07 and R10** because those
  bands start at 10% off high. So these rules do **not** fix the original BBY
  "too near the high" complaint; keep a separate near-high guard (the existing
  `off15` style wait) if that is wanted.
- **Snapshot (2026-12-28 scan, descriptive only, not a buy signal):**
  - **SWK** passes R02, R03, R04, R07, R10 (5 rules).
  - **ECPG** passes R02, R03, R07, R10 (4 rules).
  - **SPOK** has no saved daily price file in `cache/`, so only R05 can be
    evaluated from scan fields; it fails R05 (price is about 5.3% above its
    200DMA, above the 5% limit, and 12-1 momentum is -9%). The other nine
    rules fail closed as "missing history".
  - **BBY, HRB, SAIC** also pass several rules; **MCY, PRDO, EZPW** are below
    their 200DMA and pass none.
  "PASS" here only means the path condition is true today; it is not evidence
  the rule works and not a recommendation.

## 2. The 10 pre-registered rules (written before results)

Full text with thresholds and the date-span addendum:
`scratch/worker_round5_path/preregistered_rules.md`.

| ID | Name | Exact condition at month-end |
|---|---|---|
| R01 | `reclaim200_3m` | `above200` now AND at/below 200DMA (`px_vs_200 <= 0`) in at least one of the prior 3 month-ends AND `10% <= off <= 35%`. |
| R02 | `sustained_trend_pullback` | `above200` now AND above 200DMA at all of the prior 5 month-ends (6 consecutive) AND `10% <= off <= 25%`. |
| R03 | `trend_persistence_9of12` | `above200` now AND above 200DMA in at least 9 of the last 12 month-ends AND `10% <= off <= 25%`. |
| R04 | `pullback_to_rising_50dma` | `above200` AND 50DMA > 200DMA AND 50DMA now > 50DMA 3 months ago AND `10% <= off <= 25%` AND `abs(price/50DMA - 1) <= 5%`. |
| R05 | `near_200dma_support` | `above200` AND 0 to 5% above 200DMA AND `10% <= off <= 25%` AND `mom12_1 > 0`. |
| R06 | `calm_pullback` | `above200` AND `vol_3m / vol_1y <= 0.85` AND `mom12_1 > 0` AND `10% <= off <= 25%`. |
| R07 | `higher_low_pullback` | `above200` AND `10% <= off <= 30%` AND lowest close of last 3 month-ends > lowest close of the 3 month-ends before those. |
| R08 | `turn_up_after_pullback` | `above200` AND `10% <= off <= 30%` AND `ret_3m < 0` AND `ret_1m > 0` AND `mom12_1 > 0`. |
| R09 | `tight_base_near_high` | `above200` AND `5% <= off <= 15%` AND `abs(ret_3m) <= 5%` AND `mom12_1 > 0` AND `price > 50DMA`. |
| R10 | `recent_high_pullback` | `above200` AND `10% <= off <= 25%` AND 52-week high set within the last 126 trading days (`days_since_high <= 126`). |

Definitions: `off = 1 - close / 52W high` (252-day rolling close maximum);
`above200 = close > 200DMA`; `mom12_1 = close[-21] / close[-252] - 1`;
`ret_1m`, `ret_3m` are 21- and 63-trading-day returns at month-end; `vol_ratio`
= 3-month / 1-year annualised volatility. All missing inputs fail closed; a
rule may select zero names. The ten structures (re-entry after losing 200DMA,
6-month trend persistence, 9-of-12 persistence, rising-50DMA pullback, 200DMA
proximity, volatility contraction, higher lows, pullback turn-up, tight
5-15% base, recent-high pullback) are not in `WHAT_WE_TRIED.md`'s tested list.

Date-span guard added before any result (panel has missing month rows for some
tickers): R01 3-row lag span <=120 days; R02 5-row <=190; R03 11-row <=400;
R07 5-row <=220. Longer spans fail closed.

## 3. Data and method

- Source: `scratch/worker_round3_path/path_panel.parquet` (read-only), which
  extends `scratch/worker_price/price_panel.parquet` with daily-derived
  features (252-day high, 200DMA, 50DMA, RSI, momentum, volatilities, 3/6/12m
  forward returns, excess returns, universe label, days since high).
- Rows: 267,296; tickers: 1,738; dates: 2010-01-29 to 2025-11-28 (191
  month-ends). Some tickers start later or have missing months.
- Main test cohort: November month-ends, 2010-2025 (16 non-overlapping
  12-month periods, 22,558 rows; `fwd = fwd_12m`). 2025-11 has forward returns
  for 1,575 of 1,592 rows because saved daily data runs to 2026-12.
- Universes: `all` (all tickers), `large` (657 tickers), `mid` (320),
  `core` (large+mid+small, excluding `other`). Labels are static, from the
  saved panels, not point-in-time membership.
- Harness: `evaluate_mask` with 300 shuffles, 300 bootstraps, seed 20261229,
  `n_tested = 40`. Yearly excess is the selected minus same-year universe
  winsorised mean (1%/99%); t-stat is across active years; halves are
  2010-2017 vs 2018-2025; worst year, beat-universe % (raw yearly mean),
  shuffle p and Bonferroni p are from the harness.
- Verdicts: `strict` = harness `passes_strict`; `exploratory` = harness
  `passes_exploratory`; `promising` = all-universe mean > 0, both halves > 0,
  worst year >= -15 pp, beat-universe > 50%, >=60% positive active years,
  >=5 names per active year, and large + mid mean > 0. All fixed before
  results. Every one of the 40 tests is in
  `scratch/worker_round5_path/rule_universe_results.csv`.
- Checks run: `tools/safe_buy_eval.py --check` PASS; the analysis script ran
  with exit 0 in 17.6 s. Selected rows have zero missing required inputs
  (verified for all 10 rules). I manually spot-checked raw values for selected
  R02/R07/R10 rows (for example A on 2021-11-30: off 15.7%, days since high
  60, above 200DMA, forward 12m +3.4%).

## 4. Results

### 4.1 All-universe results (10 pre-registered rules)

`mean exc` = average yearly winsorised excess vs same-year universe (pp);
`half1/half2` = 2010-2017 / 2018-2025 mean yearly excess (pp); `beat univ` =
share of selected rows beating the raw same-year universe mean; `pos yrs` =
share of active years with positive winsorised yearly excess.

| Rule | n | names/yr | active yrs | mean exc | t | half1 | half2 | worst yr | beat univ | pos yrs | shuffle p | Bonf p | strict | exploratory | main failure |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| `R01` reclaim200_3m | 2169 | 135.6 | 16 | -0.02 | -0.02 | 0.10 | -0.15 | -9.25 | 43.6% | 0.56 | 0.538 | 1.00 | fail | fail | no edge; fails one half; beat-universe; shuffle; Bonferroni |
| `R02` sustained_trend_pullback | 763 | 47.7 | 16 | +4.09 | 1.26 | 1.31 | 6.87 | -25.47 | 46.5% | 0.69 | 0.007 | 1.00 | fail | PASS | worst year -25.5 pp; beat-universe; Bonferroni |
| `R03` trend_persistence_9of12 | 1983 | 132.2 | 15 | +0.42 | 0.44 | 0.52 | 0.34 | -6.26 | 45.8% | 0.60 | 0.329 | 1.00 | fail | fail | tiny edge; beat-universe; shuffle; Bonferroni |
| `R04` pullback_to_rising_50dma | 826 | 51.6 | 16 | +1.55 | 1.09 | 2.85 | 0.25 | -5.97 | 43.9% | 0.56 | 0.179 | 1.00 | fail | fail | beat-universe; shuffle; Bonferroni; large -0.34 |
| `R05` near_200dma_support | 627 | 39.2 | 16 | +0.14 | 0.07 | 0.59 | -0.31 | -13.29 | 46.9% | 0.50 | 0.435 | 1.00 | fail | fail | no edge; fails one half; beat-universe; shuffle; Bonferroni |
| `R06` calm_pullback | 385 | 25.7 | 15 | +5.54 | 1.49 | 4.91 | 6.09 | -22.07 | 44.7% | 0.60 | 0.017 | 1.00 | fail | PASS | worst year -22.1 pp; large -6.66; beat-universe; Bonferroni |
| `R07` higher_low_pullback | 1821 | 113.8 | 16 | +1.45 | 1.19 | 0.45 | 2.45 | -8.39 | 45.1% | 0.69 | 0.060 | 1.00 | fail | PASS | beat-universe; Bonferroni; large -0.04 |
| `R08` turn_up_after_pullback | 279 | 18.6 | 15 | -0.18 | -0.04 | -0.49 | 0.09 | -32.29 | 44.8% | 0.53 | 0.525 | 1.00 | fail | fail | negative; fails one half; worst year -32.3 pp; beat-universe; shuffle; Bonferroni |
| `R09` tight_base_near_high | 749 | 46.8 | 16 | -2.07 | -1.32 | -3.04 | -1.10 | -19.40 | 42.7% | 0.31 | 0.877 | 1.00 | fail | fail | negative in all universes; worst year -19.4 pp; beat-universe; Bonferroni |
| `R10` recent_high_pullback | 1293 | 80.8 | 16 | +2.64 | 1.56 | 0.82 | 4.45 | -8.61 | 45.5% | 0.69 | 0.023 | 1.00 | fail | PASS | beat-universe 45.5%; Bonferroni p 1.00 |

The exploratory PASSes are R02 (all, core), R04 (mid only), R06 (all, mid),
R07 (all), R10 (all, core): 8 of 40 tests. None is strict. No rule passes
both the beat-universe check and Bonferroni.

### 4.2 Universe breakdown (mean 12m excess, pp; t in brackets)

| Rule | all | large | mid | core | strict any | exploratory universes |
|---|---:|---:|---:|---:|---|---|
| `R01` | -0.02 | -0.33 | +0.93 | -0.12 | no | none |
| `R02` | +4.09 | +1.33 (t 0.37) | +5.67 (t 1.13) | +3.34 | no | all, core |
| `R03` | +0.42 | -1.46 | +0.30 | +0.15 | no | none |
| `R04` | +1.55 | -0.34 | +7.58 (t 1.47) | +0.21 | no | mid |
| `R05` | +0.14 | -0.68 | +2.51 | +0.98 | no | none |
| `R06` | +5.54 | -6.66 (t -1.87) | +15.64 (t 1.87) | +1.50 | no | all, mid |
| `R07` | +1.45 | -0.04 | +2.65 | +0.99 | no | all |
| `R08` | -0.18 | +1.06 | +0.62 | +0.77 | no | none |
| `R09` | -2.07 | -2.27 | -1.68 | -1.66 | no | none |
| `R10` | +2.64 | +1.52 (t 0.83) | +2.87 (t 0.90) | +2.37 | no | all, core |

Large-cap results are weak for all but R08 (which is negative overall) and R10
(+1.52 pp, t 0.83). Mid-cap results are stronger for several rules, but mid
alone is not enough for "promising" and is a small universe.

### 4.3 The 8 exploratory tests (detail)

| Rule | universe | n | mean exc | median exc | t | half1 / half2 | worst yr | beat univ | shuffle p | Bonf p | 3m horizon | 6m horizon |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| `R02` | all | 763 | +4.09 | +5.16 | 1.26 | +1.31 / +6.87 | -25.47 | 46.5% | 0.007 | 1.00 | -0.20 | +3.42 |
| `R02` | core | 561 | +3.34 | +4.36 | 1.06 | +1.19 / +5.50 | -26.11 | 47.2% | 0.04 | 1.00 | -0.96 | +2.57 |
| `R04` | mid | 154 | +7.58 | +1.19 | 1.47 | +8.36 / +6.91 | -16.19 | 52.0% | 0.01 | 1.00 | -1.52 | +2.63 |
| `R06` | all | 385 | +5.54 | +4.13 | 1.49 | +4.91 / +6.09 | -22.07 | 44.7% | 0.02 | 1.00 | +0.33 | +2.11 |
| `R06` | mid | 71 | +15.64 | +9.82 | 1.87 | +23.01 / +8.28 | -16.37 | 52.1% | 0.02 | 1.00 | -0.11 | +2.99 |
| `R07` | all | 1821 | +1.45 | +1.17 | 1.19 | +0.45 / +2.45 | -8.39 | 45.1% | 0.06 | 1.00 | +0.37 | +1.79 |
| `R10` | all | 1293 | +2.64 | +2.37 | 1.56 | +0.82 / +4.45 | -8.61 | 45.5% | 0.02 | 1.00 | -0.13 | +1.98 |
| `R10` | core | 954 | +2.37 | +1.29 | 1.41 | +1.07 / +3.68 | -9.60 | 46.4% | 0.02 | 1.00 | -0.54 | +1.72 |

Median excess is positive for the exploratory rows, but raw beat-universe is
below 50% everywhere. With 40 tests, all Bonferroni p-values are 1.00. The
3-month horizon is flat to negative for the main rows; the positive results
are a 6-12 month effect.

## 5. Current snapshot (descriptive only — NOT a buy signal)

Legend: `PASS` = path conditions are true today under this rule;
`no` = conditions false; `MISSING` = required saved daily history is absent
(fails closed). This table mixes scan fields dated 2026-12-28 (Price, 52W High,
200DMA, 12-1M mom) with saved daily-history features whose last date is shown
(2026-12-23 for SWK; 2026-12-11 for most others). It is stale/mixed and is
not a live signal.

| Ticker | Status | Off high % | Above 200DMA | 12-1M Mom % | last daily | R01 | R02 | R03 | R04 | R05 | R06 | R07 | R08 | R09 | R10 |
|---|---|---:|---|---:|---|---|---|---|---|---|---|---|---|---|---|
| SWK | Tactical (no buy zone) | 16.7 | Yes | 50.4 | 2026-12-23 | no | PASS | PASS | PASS | no | no | PASS | no | no | PASS |
| SPOK | Cheap, but not Core Quality | 22.0 | Yes | -9.0 | none | MISSING | MISSING | MISSING | MISSING | no | MISSING | MISSING | MISSING | MISSING | MISSING |
| ECPG | Cheap, but not Core Quality | 22.8 | Yes | 84.6 | 2026-12-11 | no | PASS | PASS | no | no | no | PASS | no | no | PASS |
| BBY | IN BUY ZONE | 13.8 | Yes | 52.9 | 2026-12-11 | no | PASS | no | no | no | no | PASS | no | no | PASS |
| HRB | IN BUY ZONE | 17.8 | Yes | 12.5 | 2026-12-11 | no | PASS | no | PASS | no | PASS | PASS | no | no | PASS |
| MCY | IN BUY ZONE | 35.2 | No | -12.0 | 2026-12-11 | no | no | no | no | no | no | no | no | no | no |
| SAIC | IN BUY ZONE | 16.3 | Yes | 46.3 | 2026-12-11 | no | PASS | no | PASS | no | no | PASS | no | no | PASS |
| PRDO | IN BUY ZONE | 27.9 | No | -4.0 | 2026-12-11 | no | no | no | no | no | no | no | no | no | no |
| EZPW | IN BUY ZONE | 38.8 | No | 20.3 | 2026-12-11 | no | no | no | no | no | no | no | no | no | no |

Notes:
- SPOK has no `cache/daily_SPOK.csv` or `tiingo2_SPOK.csv` in the saved cache.
  R05 is computable from the scan fields: price $10.90 is 5.3% above its
  $10.35 200DMA (above R05's 5% cap) and 12-1 momentum is -9%, so R05 = no.
  Other rules need saved history and show MISSING.
- BBY (13.8% off high, the shallow dip from the user's complaint) passes R02,
  R07, and R10 because those bands start at 10% off high and BBY is above its
  200DMA. These three rules therefore do **not** reject BBY; R09 (the only
  5-15% band rule) fails for BBY and was negative in backtest.
- SWK and ECPG pass the trend-persistence and fresh-pullback rules. That is a
  description of today's price shape only; neither rule is proven and none of
  this creates a safe-buy price.

## 6. Limits and why this batch is not a working buy zone

- **Fixed protocol not met.** All 10 fail the strict bar: no rule beats the
  universe more than half the time, and no rule survives Bonferroni correction
  over the 40 tests (and the research program has tested far more than 40
  rules across rounds). The "beat universe" gate uses raw yearly means while
  mean excess is winsorised; a few large outliers pull the raw mean above the
  typical stock. That is a real weakness of the rules, not a reason to relax
  the bar.
- **Small, unstable samples for several rules.** R08 has only 279 selected
  rows over 15 years; R06 has 385 and only 25.7 names/year; R02 has 763.
  R06's all-universe gain is mid-cap-driven (+15.64 pp) and large-cap negative
  (-6.66 pp). R02 and R06 both have worst years below -20 pp.
- **Not point-in-time data.** Tickers come from saved panels with static
  `large/mid/small/other` labels; delisted names are only partly covered.
  Prices are adjusted close only (no volume, open, high, low). Universe labels
  are a proxy for investable membership.
- **Only 16 year-cohorts.** November cohorts are non-overlapping and honest for
  12m, but 16 years is a small sample for 10 rules x 4 universes. The 3m/6m
  horizon columns use raw year universe means and are secondary checks.
- **No costs, taxes, or turnover limits.** Rules with 50-135 names/yr and
  annual rebalancing would have real trading costs; costs would reduce the
  small positive numbers further.
- **The near-high idea failed.** R09 (5-15% off high, tight base, above
  200DMA, positive momentum) was negative in all four universes. The data does
  not support buying shallow 5-15% dips just because the trend is positive.
  The stronger pattern remains a deeper pullback (15%+) above the 200DMA, as
  round three found.

## 7. What the next cycle should try (suggestions from these failures)

1. **Do not re-test these 10 as-is or with tweaked thresholds on the same
   data.** In particular, drop R09 (near-high tight base), R08 (turn-up), R01
   (200DMA reclaim), R03 (9-of-12 persistence), and R05 (200DMA proximity).
2. **R10 + R07 as separate ideas, not combined yet.** They are the only two
   with decent all-universe stability (worst year about -8.5 pp, positive both
   halves, positive-year share 69%). A next-cycle test could pre-register a
   combined rule (R10 AND R07) and a version with a 15% minimum off-high floor
   (to exclude BBY-style shallow dips), on a fresh design, and count it in
   Bonferroni. It should be tested on a different dataset (for example annual
   July panels via `evaluate_mask` or a post-2018 holdout) before any trust.
3. **Attack the beat-universe / outlier issue directly.** Most selected rows
   lose to the raw universe mean while the winsorised mean is positive. A
   pre-registered test using a size/median/trimmed benchmark (or comparing to
   the equal-weight core universe) would show whether the positive mean is
   just a handful of microcap winners. If it is, the rule is not useful.
4. **Large-cap test is the weak point.** Several rules gain only in mid/small
   caps. The lead should require a positive large-cap result before calling
   anything "promising"; R10 is the only one with positive large (+1.52 pp) and
   mid (+2.87 pp) means, but its t is under 1 in both.
5. **Add a real trend-regime or quality context only in a fresh, pre-registered
   cycle.** Prior rounds already showed quality/pass-count and regime overlays
   did not add a proven edge; do not bolt them onto R10/R07 and call it new
   without counting the extra tests.

## 8. Files, checks and how to reproduce

All under `scratch/worker_round5_path/` unless noted:

- `preregistered_rules.md` — the 10 rules, thresholds, date-span addendum and
  verdict definitions, written before results.
- `analyze_path.py` — features, rules, harness loop, snapshot check.
- `nov_cohort_features.parquet` — November cohort with computed features
  (13 MB).
- `rule_universe_results.csv` — all 40 tests with every harness field and
  failure reasons.
- `rule_summary.csv` — one row per rule (all-universe metrics, large/mid/core
  means, pass flags, promising flag).
- `rule_year_detail.csv` — selected count, year n and winsorised excess by
  rule/universe/year.
- `snapshot_examples.csv` — snapshot table and per-rule status for the nine
  names.
- `summary.json` — counts and verdict summary; `run.log` — run output.
- Report: `reports/buyzone_research/worker_round5_path.md` (this file).

Checks:
- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round5_path/analyze_path.py` — exit 0
  (17.6 s), outputs written.
- Missing-input check: 0 selected rows had missing required inputs for all 10
  rules.
- Manual spot checks on selected R02/R07/R10 rows matched raw feature values.

Nothing was committed or pushed. No production or frozen file was changed.
