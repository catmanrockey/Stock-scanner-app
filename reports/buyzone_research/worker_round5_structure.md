# Round-five structure worker — ten new buy-zone structure ideas

Date: 2026-12-29. Research only. No production file, app file, frozen score,
weight, rank, buy-zone rule, alert, existing report or `reports/decisions.md`
was changed. Work is under `scratch/worker_round5_structure/` only. Everything
here is exploratory; no rule is proven and nothing is investment advice.

## 1. Bottom line

- I pre-registered and tested **exactly 10 new buy-zone structure ideas**
  (price bands, ladders, staged entry, limit orders, wait-for-dip, zone
  durability). None uses the old "passing tests" count. Each was tested on the
  **15 November cohorts 2010-2024** in three universes (**core** =
  large+mid+small, **large**, **mid**): **30 rule-universe tests**.
- **0 strict passes, 3 exploratory passes, 0 promising candidates.** The three
  exploratory passes are **S04 core**, **S05 large** and **S10 core**. Each
  fails the strict bar, fails the brief's "promising" bar, and none is stable
  in large and mid caps.
- **The closest-looking result, S04 (hold the 10-30% off-high band for three
  consecutive month-ends), is fragile.** Core mean excess was **+10.28 pp**
  (t 1.19, shuffle p 0.01), but 13.5 names/year, **one name in 2011 (REGN,
  +216% raw) accounts for most of it**: without 2011 the mean falls to
  **+2.35 pp** and without 2011 and 2020 to **+1.12 pp**. Mid caps are
  **-2.85 pp**, large cap worst year is **-40.3 pp**, and core worst year is
  **-23.7 pp**. Reject as a buy zone.
- **S10 (upper-half 52-week range band) is weak and not new enough.** Core
  **+1.26 pp** (t 1.30, shuffle p 0.07, halves +0.33/+2.32, worst -5.07 pp,
  114 names/yr), large +0.43, mid +0.91, but only **44.8%** beat the universe.
  The existing exploratory baseline `off15 + above200` scores **+3.03 pp core**
  (t 1.85), **+2.20 large**, **+2.31 mid** on the same window and evaluator.
  S10 is a weaker variation of a rule we already have; do not promote it.
- **S05 (cross back above 200-DMA) only looked good in large caps** (+5.09 pp,
  t 1.82, shuffle p 0.04) but mid was -0.87, core second half -3.44, worst
  year -37.7 pp, and beat-universe 48.3%. Reject.
- **Staged / limit-order structures hurt in this sample.** Every plan that
  waits for lower prices (S01, S02, S06, S08, S09) had **negative excess
  (-4.1 to -11.8 pp core)** and lost to simply buying the same eligible names
  at the decision date (**-6.9 to -12.8 pp**). The main cause is **cash drag**:
  tranches that never fill earn 0%, and alternative entry prices are never
  reached for much of the book. When a limit does fill, the entry is much
  better than the decision price (mean entry benefit +9 to +17 pp for the
  filled rows), but that is conditional on the stock falling enough to fill;
  it is not a free edge. This agrees with round three's risk finding that
  staged entry mostly holds cash and does not beat a simple entry.
- **For the user's three names (descriptive only, not a buy signal):** SWK,
  ECPG and SPOK are in the 10-30% off-high band above their 200-DMA, so they
  pass the broad eligibility for S01/S06/S09. ECPG also passes S03, S07 and
  S10; SWK passes S07 and S10; SPOK cannot be checked for S03/S04/S05/S07
  because no saved daily price history exists for SPOK. None of these passes
  is a recommendation.

## 2. Pre-registered ideas

Written in `scratch/worker_round5_structure/preregister_ideas.md` before the
first run. Common fields: `off_high = 1 - close/52W high`;
`px_vs_200 = close/200-DMA - 1`; `above200 = px_vs_200 > 0`;
`pos52 = (close - 52W low)/(52W high - 52W low)`; `vol_1y` = 252-day daily
return standard deviation x sqrt(252); `slope200_1m` = 200-DMA / 200-DMA 21
trading days earlier - 1. "Band" = above 200-DMA and 10-30% below the 52-week
high.

| ID | Kind | Rule (one threshold each) |
|---|---|---|
| S01 | daily plan | Above 200-DMA and 0-40% off high. Three limit orders at **85% / 75% / 65% of 52W high** (one third each), valid 12 months. Unfilled tranche = cash (0%). Plan return = mean of three tranche returns to decision + 12 months. |
| S02 | daily plan | Above 200-DMA and <=15% above 200-DMA. Two limit orders at **100% / 90% of 200-DMA** (half each), valid 12 months. Same fill rule and 12-month plan return. |
| S03 | static | Above 200-DMA, 0-8% above 200-DMA, 10-30% off high, and 200-DMA rising (`slope200_1m > 0`). |
| S04 | static | Current and prior **two consecutive month-ends** all in the band. |
| S05 | static | Above 200-DMA now, at or below 200-DMA at the prior month-end, 15-50% off high. |
| S06 | daily plan | Above 200-DMA. One limit order at **85% of 52W high**, valid 12 months. Unfilled = cash. |
| S07 | static | Above 200-DMA, `0 < px_vs_200 <= 0.5 * vol_1y`, 10-30% off high. |
| S08 | monthly plan | Above 200-DMA, **5-15% off high** now. Wait up to 12 month-ends for the first month-end >=15% off high while still above 200-DMA; buy there; no trigger = cash. Return to decision + 12 months. |
| S09 | monthly plan | Above 200-DMA, 10-30% off high. Buy thirds at decision, +1 month and +2 months, but only while above 200-DMA and 5-35% off high; skipped tranche = cash. Return to decision + 12 months. |
| S10 | static | Above 200-DMA, 52-week range position **50-85%**, 10-30% off high. |

Fill rule for daily plans: if price is already at or below a limit at the
decision date, the tranche fills at that decision close; otherwise it fills at
the limit on the first daily close at or below it (close-only data, no
intraday low). No fill = 0% cash. Cost assumption (10 bp entry + 10 bp exit):
static rules 0.20 pp; S01 0.40; S02 0.30; S06 0.20; S08 0.30; S09 0.40.

## 3. Data and method

- Source panel: `scratch/worker_round3_path/path_panel.parquet`, built from
  saved daily/Tiingo adjusted closes; 267,296 month-ends, 1,738 tickers,
  2010-01 to 2025-11. Daily closes from `cache/daily_*.csv` and
  `cache/tiingo2_*.csv`; 1,722 of the November tickers have a usable series.
- Test frame: November month-ends 2010-2024 (15 non-overlapping 12-month
  windows; 20,966 rows in 2010-2024; 22,558 including 2025, which is
  excluded so every daily plan has a full forward year in the monthly panel /
  daily cache). Core universe = `large`, `mid`, `small`
  (excludes `other`).
- Outcome: 12-month forward return from the decision date (`fwd_12m` for
  static rules; for plan rules the strategy return described above, including
  0% cash for unfilled tranches). Per-year 1%/99% winsorisation; yearly excess
  = selected winsorised mean - same-year universe winsorised mean; mean excess
  = average over active years. Halves/train/test = 2010-2017 vs 2018-2024.
  t-stat across active-year winsorised excess; one-sided normal p; Bonferroni
  p = p x 30 (10 ideas x 3 universes); shuffle p = 300 random same-sized
  within-year baskets; beat-universe = share of selected names above the same
  year's raw universe mean. Strict and exploratory gates match
  `tools/safe_buy_eval.py`.
- **Cross-check:** the five static rules were also run through the shared
  harness `tools/safe_buy_eval.py:evaluate_mask` for all three universes. All
  15 counts, mean-excess values, worst years, beat rates and pass/fail flags
  matched my evaluator exactly (largest difference 8.9e-16 pp; see
  `harness_crosscheck.csv`). The harness also flags **S05 large** as an
  exploratory pass (counted in the 3 exploratory passes above).
- Limits: close-only prices (no intraday low, open, volume); the daily plan
  assumes a limit fills at the limit when the close is at or below it (a
  gap-down would fill better, a touch-and-reverse intraday low would fill more
  often than close-only data can show); 15 annual cohorts; not point-in-time
  fundamentals or a point-in-time universe; no taxes; costs are simple
  estimates. A limit-order plan with cash idle is compared with a fully
  invested universe, which mechanically penalises it in up years; that is the
  honest outcome of the structure, and the control table shows both sides.

## 4. Full results

### 4.1 Core universe (large + mid + small)

`mean` = average active-year winsorised excess (pp); `halves` = 2010-17 /
2018-24; `worst` = worst active-year excess; `beat` = share of selected names
above the same-year universe mean; `net` = mean minus the cost assumption.

| ID | Kind | Active yrs | Avg names | Mean pp | t | Halves pp | Worst pp | Positive yrs | Beat | Shuffle p | Bonf. p | Net pp | Exploratory | Strict |
|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| S01 | daily | 15/15 | 731.7 | -9.12 | -2.44 | -13.40 / -4.24 | -38.10 | 27% | 21.9% | 1.00 | 1.00 | -9.52 | no | no |
| S02 | daily | 15/15 | 464.5 | -8.56 | -2.41 | -11.13 / -5.62 | -36.44 | 40% | 26.7% | 1.00 | 1.00 | -8.86 | no | no |
| S03 | static | 15/15 | 43.5 | +0.23 | 0.15 | +0.50 / -0.07 | -14.27 | 53% | 48.1% | 0.40 | 1.00 | +0.03 | no | no |
| S04 | static | 15/15 | 13.5 | +10.28 | 1.19 | +15.17 / +4.68 | -23.69 | 60% | 50.7% | 0.01 | 1.00 | +10.08 | **YES** | no |
| S05 | static | 15/15 | 48.7 | +1.53 | 0.48 | +5.88 / -3.44 | -37.69 | 73% | 47.0% | 0.22 | 1.00 | +1.33 | no | no |
| S06 | daily | 15/15 | 737.7 | -7.01 | -2.28 | -10.80 / -2.68 | -33.30 | 33% | 27.2% | 1.00 | 1.00 | -7.21 | no | no |
| S07 | static | 15/15 | 137.5 | +0.72 | 0.82 | 0.00 / +1.54 | -4.43 | 60% | 45.2% | 0.18 | 1.00 | +0.52 | no | no |
| S08 | monthly | 15/15 | 247.9 | -11.84 | -3.74 | -15.01 / -8.21 | -38.00 | 27% | 11.9% | 1.00 | 1.00 | -12.14 | no | no |
| S09 | monthly | 15/15 | 145.3 | -4.10 | -3.56 | -5.56 / -2.44 | -11.55 | 27% | 33.7% | 1.00 | 1.00 | -4.50 | no | no |
| S10 | static | 15/15 | 114.4 | +1.26 | 1.30 | +0.33 / +2.32 | -5.07 | 67% | 44.8% | 0.07 | 1.00 | +1.06 | **YES** | no |

### 4.2 Large and mid caps

All 10 ideas were also tested in large caps only and mid caps only (part of
the 30 tests). Large / mid mean excess in pp, with t, beat rate and average
names per active year:

| ID | Large mean (t, beat, names) | Mid mean (t, beat, names) |
|---|---|---|
| S01 | -9.96 (-2.77, 18.8%, 397.5) | -7.35 (-1.78, 24.1%, 173.1) |
| S02 | -8.85 (-2.56, 25.4%, 268.9) | -6.77 (-1.69, 27.7%, 105.2) |
| S03 | -2.15 (-0.85, 43.5%, 20.7) | +0.13 (0.08, 51.3%, 10.4) |
| S04 | +2.51 (0.35, 48.4%, 6.1) | -2.85 (-0.37, 44.2%, 4.0) |
| S05 | +5.09 (1.82, 48.3%, 23.1) | -0.87 (-0.24, 48.2%, 14.1) |
| S06 | -7.73 (-2.43, 25.1%, 400.4) | -5.94 (-1.82, 28.5%, 174.4) |
| S07 | +0.14 (0.11, 44.2%, 61.8) | +1.26 (1.20, 47.1%, 35.5) |
| S08 | -12.75 (-4.13, 9.5%, 128.6) | -10.66 (-2.96, 12.4%, 59.8) |
| S09 | -4.38 (-2.94, 32.1%, 64.7) | -3.96 (-3.05, 34.6%, 37.4) |
| S10 | +0.43 (0.24, 44.1%, 50.2) | +0.91 (0.67, 46.1%, 29.7) |

Exploratory passes across all 30 tests: **S04 core, S05 large, S10 core**
(3 of 30). Strict passes: **0 of 30**. Brief "promising" bar (exploratory,
large and mid both positive, >=60% positive active years, beat >50%, worst
>= -15 pp): **0 of 10**. For reference on the same 2010-2024 frame, the
already-known `off15 + above200` baseline gives **+3.03 pp core** (t 1.85,
halves +3.29/+2.73, worst -5.40, beat 47.2%), +2.20 large, +2.31 mid; it is
still exploratory only.

### 4.3 Daily limit-order plans (S01, S02, S06)

Plans compared with buying the **same eligible names at the decision close**
(control), across the 15 cohorts:

| Plan | Eligible with data | Plan mean | Immediate mean | Plan - immediate | Any fill | Avg fills | Years plan > immediate |
|---|---:|---:|---:|---:|---:|---:|---:|
| S01 (85/75/65% high, 3 tranches) | 13,435 | +7.41% | +16.96% | **-9.55 pp** | 59.3% | 1.16 of 3 | 3/15 |
| S02 (100/90% of 200-DMA, 2 tranches) | 8,407 | +7.34% | +15.75% | **-8.40 pp** | 66.5% | 1.07 of 2 | 5/15 |
| S06 (single 85% high limit) | 13,569 | +10.14% | +17.38% | **-7.24 pp** | 59.7% | 0.60 of 1 | 6/15 |

Filled-tranche detail (entry to the fixed decision+12m horizon; the holding
period is shorter than 12 months for later fills, so this is descriptive):

| Plan | Filled tranches | At decision | At limit | Mean return | Median | Positive | Mean immediate return of same filled names | Mean entry benefit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | 15,553 | 2,025 | 13,528 | +19.20% | +11.38% | 67.3% | +2.38% | +16.82 pp |
| S02 | 8,967 | 0 | 8,967 | +13.77% | +9.78% | 67.3% | +2.95% | +10.82 pp |
| S06 | 8,096 | 1,653 | 6,443 | +17.00% | +10.05% | 66.2% | +8.00% | +9.00 pp |

How to read this: when a limit fills, the entry is far below the decision
price, but the stocks that fill are the ones that fell enough to fill. On
average only about 39% of S01's capital was invested (1.16 of 3 tranches), so
the **plan as a strategy** earned far less than simply buying the eligible
names at the start; the core universe rose in all 15 years (mean raw 12m
+1.4% to +42.3%, with double-digit gains in 10 of 15). Waiting for a deeper
price was not a free option. The limit at **85% of high (S06)** was filled for
59.7% of eligible names within 12 months, and the outcome still trailed an
immediate purchase of the same eligible names.

### 4.4 Why the exploratory passes fail

- **S04 zone hold 3 months (core):** mean +10.28 pp over 15 years, but the
  2011 cohort had **one core name, REGN (+216% raw)**, which alone adds about
  +8 pp to the average. Excluding 2011 the mean is **+2.35 pp**; excluding
  2011 and 2020 it is **+1.12 pp** (median +0.47 pp). Mid caps -2.85 pp,
  large-cap worst year -40.3 pp, core worst year -23.7 pp, 13.5 names/yr.
  Fails Bonferroni (p 1.0) and the risk gate. Reject.
- **S05 cross back above 200-DMA (large only):** large +5.09 pp (t 1.82,
  shuffle p 0.04), but mid -0.87 pp, core halves +5.88 / -3.44, core worst
  -37.7 pp, beat 48.3%, Bonferroni 1.0. Large is only 23 names/yr and the
  result does not carry to mid or the full core. Reject.
- **S10 upper-half range band (core):** +1.26 pp (t 1.30, shuffle p 0.07),
  halves +0.33/+2.32, worst -5.07, 67% positive years, large +0.43, mid
  +0.91; but **beat-universe only 44.8%**, Bonferroni 1.0, and it is weaker
  than the earlier `off15 + above200` baseline (+3.03 pp core) on the same
  frame. It is a mild variation of an already-known idea, not a new edge.
- **S03, S07, S09 (flat/negative):** S03 +0.23 pp core (t 0.15), S07 +0.72
  (t 0.82), S09 -4.10 (t -3.56). No stable edge in any universe; S09's
  three-month staging puts too much in cash and its zone-break check does not
  rescue it.
- **S08 wait for a 15% dip:** only 29.4% of eligible plans ever got a trigger;
  the rest sat in cash. Plan -12.80 pp vs immediate. Reject.
- **S01/S02/S06 negative:** cash drag and limit-order waiting dominate.
  Reject as a replacement buy-zone rule; the limit-fill numbers may still be
  useful as a **limit-price reference**, not as a return edge.

## 5. Current snapshot reading (2026-12-28 scan; descriptive only)

These are not buy signals and do not change any frozen field. SWK/SPOK/ECPG
are the three clean-news, above-200-DMA research-watchlist names from round
four. Daily history ends 2026-12-11 or 2026-12-23 while the scan is dated
2026-12-28 (mixed dates); SPOK has no saved daily file, so history-based
features are "not checked".

| Ticker | Status | Price | Off high | Above 200-DMA | 52W pos | vol_1y | slope 200-DMA |
|---|---|---:|---:|---:|---:|---:|---:|
| SWK | Tactical (no buy zone) | $102.17 | 16.7% | +15.1% | 64% | 39% | +2.6%/m |
| SPOK | Cheap, not Core Quality | $10.90 | 22.0% | +5.3% | 24% | n/a | n/a |
| ECPG | Cheap, not Core Quality | $97.82 | 22.8% | +7.0% | 61% | 43% | +5.7%/m |
| BBY | IN BUY ZONE | $92.65 | 13.8% | +15.8% | 72% | 40% | +5.0%/m |
| HRB | IN BUY ZONE | $48.21 | 17.8% | +16.9% | 66% | 49% | +4.0%/m |
| MCY | IN BUY ZONE | $73.24 | 35.2% | -24.0% | 3% | 29% | -1.0%/m |
| SAIC | IN BUY ZONE | $147.86 | 16.3% | +22.3% | 70% | 38% | +6.0%/m |
| PRDO | IN BUY ZONE | $27.77 | 27.9% | -13.8% | 12% | 36% | -1.0%/m |
| EZPW | IN BUY ZONE | $22.72 | 38.8% | -24.0% | 19% | 45% | 0.0%/m |

Rule-by-rule status for the three names the user asked about (full 90-row
table is `snapshot_rules.csv`):

| Idea | SWK | SPOK | ECPG |
|---|---|---|---|
| S01 52W ladder | eligible. Limit 1 ($104.28) is at/above price; next $92.01, $79.74 | eligible. Limit 1 ($11.87) at/above price; next $10.48, $9.08 | eligible. Limit 1 ($107.73) at/above price; next $95.05, $82.38 |
| S02 200-DMA ladder | no (15.1% > 15% above 200-DMA) | eligible. Limits $10.35, $9.31 | eligible. Limits $91.39, $82.25 |
| S03 rising 200-DMA band | no (15.1% above 200-DMA) | not checked (no daily history) | **PASS** (7.0% above 200-DMA) |
| S04 zone hold 3 months | no (prior two months outside band) | not checked | no (two months ago outside band) |
| S05 cross back 200-DMA | no (prior month also above) | not checked | no (prior month also above) |
| S06 85% high limit | in zone (limit $104.28) | in zone (limit $11.87) | in zone (limit $107.73) |
| S07 vol-scaled band | pass (0.5 x vol = 19.3% > 15.1%) | not checked | **PASS** (0.5 x vol = 21.4% > 7.0%) |
| S08 wait for 15% dip | no (already 16.7% off high) | no (22.0% off high) | no (22.8% off high) |
| S09 staged thirds | eligible (band) | eligible (band) | eligible (band) |
| S10 upper-half range | **PASS** (pos 64%, off 16.7%) | no (pos 24% < 50%) | **PASS** (pos 61%, off 22.8%) |

Other snapshot notes: **BBY** is 13.8% off its high, so S06's 85% limit
($91.41) is pending, while S07/S10 show pass; **MCY** and **EZPW** are far
below their 200-DMA (35-39% off high, 52W position 3%/19%), so most structure
rules say no; **HRB** and **SAIC** are in the band and pass the broad S07/S10
conditions like SWK/ECPG. None of this changes the frozen `IN BUY ZONE` list
or the frozen safe buy.

## 6. Failure reasons and limits

- **Cash drag is real.** Any staged or limit plan holds cash while waiting;
  comparing it with a fully invested universe in mostly up years produces
  large negative excess. If the user wants a "buy zone" as a **limit price**
  (where to place a bid), the fill-rate and entry-benefit numbers are useful;
  if the goal is a **return rule**, waiting for deeper prices did not beat
  buying the eligible names immediately in this 2010-2024 sample.
- **Selection of filled limits.** Stocks whose limits filled are the ones that
  fell; comparing their fill-to-horizon return with the decision-to-horizon
  return of the same stock overstates timing skill. The plan-vs-immediate
  control is the fairer comparison.
- **Close-only daily data** cannot see intraday lows; a limit could fill more
  often than shown. It also cannot see gaps; limit fills are assumed at the
  limit (conservative for gap-downs).
- **Thinness and one-event dependence.** S04's headline is mostly REGN 2011;
  S05's positive result is large only; S10's beat rate is below 50%. With only
  15 annual cohorts, a handful of names or one year can move a rule's mean.
- **Multiple testing.** 30 tests were counted in Bonferroni; the wider
  research program has tried far more. No result here is proven.
- **Snapshot limits.** Mixed price dates; SPOK has no saved daily history;
  forward returns for current names do not exist yet.

## 7. What the next cycle should try (new, not repeats)

1. **Separate the two goals:** a *limit-price* rule (where a buy order can sit)
   and a *return* rule (what to own for 12 months). Do not judge a limit plan
   by a fully invested 12-month benchmark without also showing cash-adjusted
   outcomes.
2. **Zone hold on daily data, not monthly.** S04's monthly 3-month hold was
   the only structure idea with a non-trivial core result but was fragile.
   Test a daily "in band for N trading days (20/40/60) with no new 60-day low"
   rule among financially safe names (quality/balance-sheet filter), which
   could separate durable pullbacks from falling knives without relying on the
   13-check pass count.
3. **Tie staged entry to investor/quality evidence.** Combine the limit ladder
   with the round-five investor-history findings (other worker) and the clean
   news / good-data screen, so waiting cash is used only when the evidence is
   strong; test a cash benchmark that earns the risk-free rate.
4. **Test the near-high pullback profile directly.** SWK/SPOK/ECPG are 16-23%
   off high but above 200-DMA; test a rule that requires a prior uptrend
   (200-DMA rising for 3-6 months, or 50-DMA > 200-DMA) plus a pullback band
   and a limit on drawdown from the 200-DMA (e.g. never more than 10% above
   it). The round-five path/fundamental workers cover related angles; the lead
   should compare all 40 ideas before choosing.

## 8. Files and reproduction

All under `scratch/worker_round5_structure/`:

- `preregister_ideas.md` — the 10 pre-registered rules and protocol.
- `analyze_structure.py` — builds features, evaluates all 10 ideas, runs daily
  and monthly plans, writes snapshot tables; exit 0.
- `verify_harness.py` — runs the five static rules through
  `tools/safe_buy_eval.py:evaluate_mask` and compares; all 15 tests match.
- `analysis.log`, `verify.log` — run logs.
- `results_all.csv` — all 30 rule-universe results (full metrics).
- `summary_ideas.csv` — one row per idea with core/large/mid summary.
- `yearly_core.csv` — year-by-year core excess and counts for all ideas.
- `daily_plan_outcomes.csv.gz` — S01/S02/S06 plan outcomes and controls per
  November row.
- `monthly` plan outcomes are recomputed inside `analyze_structure.py`;
  `control_S08.csv`, `control_S09.csv` hold yearly plan-vs-immediate controls.
- `plan_controls.csv`, `control_S01.csv`, `control_S02.csv`,
  `control_S06.csv` — plan vs immediate vs universe controls.
- `fill_events.csv.gz`, `fill_stats.csv` — every filled limit tranche
  (S01/S02/S06) and summary.
- `harness_crosscheck.csv` — shared-harness cross-check (max diff 8.9e-16 pp).
- `snapshot_features.csv`, `snapshot_rules.csv` — current 9-name snapshot
  reading under each idea.

Checks run:
- `/tmp/venv/bin/python tools/safe_buy_eval.py --check` — PASS.
- `/tmp/venv/bin/python scratch/worker_round5_structure/analyze_structure.py`
  — exit 0 (154 s).
- `/tmp/venv/bin/python scratch/worker_round5_structure/verify_harness.py`
  — exit 0; 15/15 static comparisons match.

No network calls were made by this worker. No production file was changed.
