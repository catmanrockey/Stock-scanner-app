# Panel analysis: quality, value and momentum gates on the 2010-2025 panels

Date: 2026-12-16. Research only. No frozen signal, weight, score, rank, buy-zone
test, report or panel was changed.

Files:
- `scratch/buyzone_panel.py`
- `scratch/buyzone_panel_results.json`

## Short answer

None of the 12 pre-specified conditions beat the frozen mix consistently in
large caps, mid-caps and small caps, and none reduced the worst-year loss
without also hurting returns.

The frozen mix remains the best of the conditions tested in large caps. Its
edge is small and not statistically significant. In mid-caps it is about flat.
In small caps it is negative after costs under yearly ranks.

The only gate with a positive mean spread in all three universes is **frozen mix
+ quality above the yearly median**. It is better than the frozen baseline in
mid-caps and small caps, but worse in large caps. It also makes the worst-year
loss larger in all three universes. It is a candidate for a pre-registered
follow-up, not a replacement rule.

## Data and method

The three saved panels were loaded with `tools/method_search.load`, the same
cleaning as the saved research: drop rows with no forward return, remove extreme
`bm`, `ey` and `sy` outliers, and clip the stated bands.

| Universe | File | Rows | Names | Years |
|---|---|---:|---:|---|
| Large | `data/panel.csv` | 6,824 | 664 | 2010-2025 |
| Mid | `data/panel_mid.csv` | 2,700 | 472 | 2012-2025 |
| Small | `data/panel_sp600.csv` | 3,265 | 414 | 2011-2025 |

Rules:
- Each signal is percentile-ranked **inside each year** over the eligible rows.
- A composite is the equal-weight mean of its component ranks. A name missing
  any component is dropped, never scored as zero.
- The basket is the top fifth of eligible names, equal weight, held for one
  year. The first year is a full build, so it pays a full round trip.
- Cost is 10 bp a side, the same as `tools/custom_backtest.py`.
- A year is skipped when the top fifth has fewer than 8 names.
- The benchmark is the average eligible name in the same year, the same basis
  as `tools/custom_backtest.py`. A second column shows the spread against all
  panel members, because a gate changes the eligible pool.

For reference, the saved large-cap headline uses pooled ranks and reads +2.5
points compounded. With yearly ranks the same frozen mix reads +2.40. The
difference is the ranking basis, not a changed method.
- `Worst` is the worst-year basket return after cost. `Down cap` is the average
  basket return divided by the average eligible return in years when the
  eligible average fell. Lower is better; a negative number means the basket
  rose while the benchmark fell. The panel has no intra-year path, so these are
  drawdown proxies, not true peak-to-trough drawdowns.

### Pre-specified conditions

These were written before running the comparison. No weights or thresholds were
tuned.

1. **Frozen mix baseline**: book/market + gross profit/assets + accruals +
   Ohlson O, equal weight.
2. **Quality composite**: gross profit/assets + accruals + Ohlson O + Piotroski
   + ROIC, equal weight.
3. **Value composite**: book/market + earnings yield + free cash flow/assets +
   shareholder yield, equal weight.
4. **Momentum/risk composite**: momentum 12-1 + near 52-week high + low
   volatility + low MAX lottery, equal weight.
5. **Quality + value**: the quality and value composites, equal weight.
6. **Quality + value + momentum/risk**: the three composites, equal weight.
7. **Frozen + quality above median**: top fifth of the frozen score among names
   whose quality composite is at or above the yearly median.
8. **Frozen + value above median**: same gate on the value composite.
9. **Frozen + momentum/risk above median**: same gate on the momentum/risk
   composite.
10. **Frozen + quality + momentum/risk above median**: both gates.
11. **Frozen + all three above median**: all three gates.
12. **Frozen + exclude bottom 20% momentum/risk**: drop the bottom fifth of the
    momentum/risk composite, then take the top fifth of the frozen score.

## Sample and gate pass rates

| Condition | Large fill / gate | Mid fill / gate | Small fill / gate |
|---|---:|---:|---:|
| Frozen mix baseline | 57.8% / 100% | 62.3% / 100% | 53.8% / 100% |
| Quality composite | 54.9% / 100% | 63.2% / 100% | 56.4% / 100% |
| Value composite | 67.0% / 100% | 76.2% / 100% | 68.7% / 100% |
| Momentum/risk composite | 98.7% / 100% | 99.7% / 100% | 97.6% / 100% |
| Frozen + quality above median | 57.8% / 27.5% | 62.3% / 31.7% | 53.8% / 28.3% |
| Frozen + value above median | 57.8% / 33.5% | 62.3% / 38.2% | 53.8% / 34.5% |
| Frozen + momentum/risk above median | 57.8% / 49.4% | 62.3% / 50.0% | 53.8% / 49.0% |
| Frozen + quality + momentum/risk above median | 57.8% / 14.1% | 62.3% / 14.9% | 53.8% / 13.6% |
| Frozen + all three above median | 57.8% / 5.9% | 62.3% / 7.0% | 53.8% / 4.2% |
| Frozen + exclude bottom 20% momentum/risk | 57.8% / 78.9% | 62.3% / 79.7% | 53.8% / 78.0% |

`Fill` is the share of panel rows with the needed score. `Gate` is the share of
rows that pass the gate. For example, the quality gate keeps about 28-32% of
rows, so the average basket falls from 23-49 names to 11-22 names.

## Large caps

`Mean` and `MeanAll` are mean yearly spreads after cost, in points. `Comp` is
the compounded spread against eligible names, points a year. `Hit` is the share
of years the basket beat the eligible average. `Worst` is the worst-year basket
return after cost. `1st/2nd` are compounded spreads in 2010-2017 and 2018-2025.
`p` is the one-sided normal p on the yearly spreads.

| Condition | Yrs | AvgN | Hold | Mean | MeanAll | Comp | Hit% | Worst | Down cap | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 16 | 246.7 | 48.9 | **+2.95** | +3.56 | **+2.40** | 56.2 | -3.77 (2021) | **-0.40** | 2.97 / 1.94 | 0.086 |
| Quality composite | 16 | 233.9 | 46.4 | -0.31 | +0.39 | -0.30 | 50.0 | -11.66 (2021) | +1.35 | -0.71 / 0.15 | 0.578 |
| Value composite | 16 | 285.7 | 56.7 | +1.15 | +1.03 | +0.40 | 62.5 | -12.43 (2019) | +1.84 | 1.51 / -0.66 | 0.294 |
| Momentum/risk composite | 16 | 420.8 | 83.8 | -3.96 | -4.00 | -3.40 | 37.5 | -6.81 (2021) | +0.78 | -2.71 / -4.15 | 0.939 |
| Quality + value | 16 | 200.9 | 39.8 | +0.60 | +0.52 | +0.40 | 62.5 | -7.41 (2015) | +0.76 | -0.93 / 1.63 | 0.355 |
| Quality + value + momentum/risk | 16 | 198.8 | 39.3 | -2.27 | -2.45 | -1.80 | 50.0 | -2.54 (2021) | +0.33 | -0.83 / -2.72 | 0.894 |
| Frozen + quality above median | 16 | 109.1 | 21.5 | +0.83 | +1.53 | -0.10 | 50.0 | -10.96 (2021) | +1.26 | 2.13 / -2.17 | 0.355 |
| Frozen + value above median | 16 | 95.9 | 18.8 | +0.53 | +1.07 | +0.10 | 50.0 | -10.31 (2019) | +3.05 | 0.51 / -0.30 | 0.392 |
| Frozen + momentum/risk above median | 16 | 118.1 | 23.2 | -1.11 | -2.42 | -1.10 | 31.2 | -1.39 (2021) | +0.23 | 0.70 / -2.69 | 0.753 |
| Frozen + quality + momentum/risk above median | 15 | 57.1 | 11.1 | -1.08 | -1.81 | -1.20 | 40.0 | -0.76 (2021) | +0.13 | -0.77 / -1.49 | 0.715 |
| Frozen + all three above median | 0 | 16-34 eligible | — | — | — | — | — | — | — | — | — |
| Frozen + exclude bottom 20% momentum/risk | 16 | 191.8 | 38.0 | -0.22 | -0.14 | -0.20 | 31.2 | -0.25 (2021) | +0.04 | 2.06 / -2.34 | 0.558 |

Large-cap reading:
- The frozen mix is the best mean and compounded spread in this table. No pure
  composite or gate beats it.
- The quality gate is the only gate with a positive mean, but it is below the
  frozen baseline and its worst-year loss is worse: -10.96% against -3.77%.
- The risk filter (exclude bottom 20% momentum/risk) cuts the worst-year loss to
  -0.25%, but its mean spread turns negative and its second half is -2.34.
- All three gates cannot be tested: 16-34 eligible names a year give a top fifth
  of 3-6 names, below the 8-name floor.

## Mid caps

| Condition | Yrs | AvgN | Hold | Mean | MeanAll | Comp | Hit% | Worst | Down cap | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 14 | 120.2 | 23.6 | **+0.04** | +1.20 | **-0.40** | 42.9 | -15.10 (2021) | 0.99 | -1.40 / 0.31 | 0.493 |
| Quality composite | 14 | 121.9 | 24.0 | -3.00 | -2.18 | -2.80 | 35.7 | -20.90 (2021) | 0.64 | -1.43 / -3.70 | 0.832 |
| Value composite | 14 | 146.9 | 29.1 | +0.13 | +0.24 | -0.50 | 42.9 | -15.66 (2019) | 1.04 | -1.59 / 0.27 | 0.477 |
| Momentum/risk composite | 14 | 192.4 | 38.1 | -3.19 | -3.18 | -2.40 | 42.9 | -11.55 (2019) | 0.88 | -2.41 / -2.47 | 0.861 |
| Quality + value | 14 | 108.5 | 21.4 | -2.13 | -1.78 | -2.80 | 28.6 | -16.18 (2021) | 1.36 | -2.13 / -3.33 | 0.765 |
| Quality + value + momentum/risk | 14 | 108.3 | 21.1 | -3.70 | -3.33 | -3.00 | 57.1 | -13.89 (2021) | 1.09 | -0.68 / -4.63 | 0.861 |
| Frozen + quality above median | 14 | 59.0 | 11.4 | **+3.90** | +3.71 | **+2.40** | 64.3 | -17.62 (2015) | 0.88 | -0.59 / 4.51 | 0.148 |
| Frozen + value above median | 14 | 50.9 | 9.8 | -0.24 | -0.02 | -1.80 | 35.7 | -21.90 (2021) | 1.76 | -1.70 / -1.86 | 0.522 |
| Frozen + momentum/risk above median | 14 | 53.4 | 10.2 | +1.10 | +1.62 | +0.40 | 50.0 | -22.01 (2021) | 1.92 | 5.19 / -2.85 | 0.364 |
| Frozen + quality + momentum/risk above median | 0 | 20-37 eligible | — | — | — | — | — | — | — | — | — |
| Frozen + all three above median | 0 | 8-20 eligible | — | — | — | — | — | — | — | — | — |
| Frozen + exclude bottom 20% momentum/risk | 14 | 92.6 | 18.2 | +0.35 | +1.04 | +0.20 | 57.1 | -13.89 (2021) | 0.88 | 1.28 / -0.59 | 0.434 |

Mid-cap reading:
- The quality gate is the only condition that clearly beats the frozen baseline
  on mean, compounded spread and hit rate. It also improves both halves.
- It is not a free win: the worst-year loss is -17.62% against -15.10%, and the
  basket holds about 11 names. The result is not statistically strong (p 0.148).
- The value gate is flat to negative. The momentum gate has a positive mean but
  a much worse worst-year loss and a negative second half.
- The combined quality + momentum and all-three gates cannot be tested because
  the top fifth is below 8 names.

## Small caps

| Condition | Yrs | AvgN | Hold | Mean | MeanAll | Comp | Hit% | Worst | Down cap | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 15 | 117.2 | 23.1 | **-0.98** | +1.81 | **-1.20** | 46.7 | -5.44 (2018) | 0.38 | -0.90 / -1.54 | 0.692 |
| Quality composite | 15 | 122.7 | 24.2 | -4.70 | -2.10 | -4.10 | 33.3 | -11.32 (2021) | 0.86 | -1.82 / -6.15 | 0.964 |
| Value composite | 15 | 149.6 | 29.5 | +0.26 | +0.22 | +0.30 | 53.3 | -12.83 (2019) | 0.79 | 2.24 / -1.36 | 0.446 |
| Momentum/risk composite | 14 | 227.0 | 45.0 | -8.68 | -8.66 | -7.70 | 28.6 | -10.16 (2019) | 0.80 | -3.66 / -10.50 | 0.990 |
| Quality + value | 14 | 96.4 | 18.9 | -1.15 | +1.28 | -1.50 | 57.1 | -8.22 (2015) | 0.99 | -1.91 / -1.16 | 0.673 |
| Quality + value + momentum/risk | 14 | 95.9 | 18.8 | -4.05 | -1.60 | -3.30 | 57.1 | -6.21 (2021) | 0.39 | 0.81 / -6.33 | 0.915 |
| Frozen + quality above median | 14 | 60.4 | 11.7 | **+2.84** | +2.24 | **+0.90** | 64.3 | -20.89 (2018) | 0.45 | 3.77 / -1.07 | 0.216 |
| Frozen + value above median | 4 | 46.8 | 9.0 | +2.64 | +3.08 | +2.20 | 50.0 | +2.40 (2024) | — | — / 2.23 | 0.279 |
| Frozen + momentum/risk above median | 10 | 59.1 | 11.5 | -2.95 | -7.61 | -3.30 | 40.0 | -15.79 (2024) | 0.52 | 4.14 / -4.90 | 0.788 |
| Frozen + quality + momentum/risk above median | 3 | 46.0 | 8.7 | +3.19 | -9.88 | +2.60 | 66.7 | -10.37 (2021) | 1.21 | — / 2.63 | 0.102 |
| Frozen + all three above median | 0 | 0-22 eligible | — | — | — | — | — | — | — | — | — |
| Frozen + exclude bottom 20% momentum/risk | 14 | 92.9 | 18.2 | -2.54 | -3.49 | -2.90 | 42.9 | -13.54 (2024) | 0.26 | -3.62 / -2.36 | 0.850 |

Small-cap reading:
- The frozen mix is negative against eligible names under yearly ranks. It beats
  all panel members on average (+1.81 vs eligible), but loses to the average
  eligible name (-0.98). This matches the warning in `reports/sp600.md` that the
  large-cap mix does not carry over.
- The quality gate improves the mean and compounded spread, and improves both
  halves. It also makes the worst-year loss much worse: -20.89% against -5.44%.
- The value gate looks strong, but only 4 years pass the 8-name floor. That is
  not enough to trust.
- The quality + momentum gate has only 3 testable years. The all-three gate has
  no testable year.
- The risk filter improves down capture (0.26 against 0.38) but has a negative
  mean and a worse worst-year loss.

## What the results say about a refined buy zone

1. **Do not replace the frozen mix with a pure quality, value or momentum
   composite.** Quality and momentum/risk lose in all three universes. Value is
   positive in all three, but below the frozen mix in large caps and mid-caps,
   and only above the negative small-cap baseline.

2. **A quality gate above the yearly median is the only gate worth a closer
   look.** It is positive in all three universes and clearly better in mid-caps
   and small caps. But it is worse in large caps, increases the worst-year loss
   in every universe, and cuts the basket to roughly 11-22 names. It also does
   not clear a 5% p-value in any universe (best p 0.148 in mid).

3. **A momentum/risk gate is not supported as a return filter.** It is negative
   in large and small caps. Excluding the bottom fifth of momentum/risk reduces
   the worst-year loss in large and mid caps, but lowers returns and makes the
   small-cap worst year worse.

4. **Combined gates become untestable.** The all-three gate passes only 4-7% of
   rows. Even in large caps that leaves 16-34 eligible names a year, so the top
   fifth is 3-6 names. A rule that cannot form an 8-name basket is not a tested
   rule.

5. **No condition consistently reduces drawdowns.** The quality gate raises the
   worst-year loss in all three universes. The only risk filter that lowers
   worst-year loss in large and mid caps (exclude bottom 20% momentum/risk) does
   not carry to small caps and gives up return.

## Caveats

- The panel covers 2010-2025, not 20 years. The mid panel starts in 2012 and the
  small panel in 2011, so each has 14-15 yearly observations. A 16-year sample
  cannot settle a new rule.
- This is 12 conditions across three universes. The p-values are not corrected
  for multiple testing. None is below 0.05; the best is 0.148. Treat every
  result as exploratory.
- The benchmark changes when a gate changes the eligible pool. The main spread
  is against eligible names, matching `tools/custom_backtest.py`. The all-member
  spread is shown for context. A positive spread against eligible names does not
  by itself prove the gate beats the frozen mix; compare `Mean` with the frozen
  baseline and read the worst-year and halves columns.
- Missing data matters. The frozen mix score is filled for only 54-62% of rows.
  Quality and value composites drop any name missing a component. A gate can
  therefore select on data availability as well as on the intended signal.
- The panel has one forward return per year and no intra-year path. `Worst` and
  `Down cap` are proxies for drawdown, not true peak-to-trough drawdowns.
- The panel has no price, fair value, safe buy, analyst target, all-time high or
  200-day trend field. It cannot test the price-based part of the buy zone
  (margin of safety, historical ceiling cap, analyst-target reliance or falling
  knife filter). That needs the price-history and analyst-data research.
- `fwd` has extreme right-tail values (the largest is +840% for WDC in 2025).
  The equal-weight mean is sensitive to them. The median basket spread is in
  the JSON, but the main table follows the frozen engine's mean.
- Costs are 10 bp a side. Turnover is 46-81%, so cost differences are small
  (roughly 0.1-0.2 points) compared with the spread differences.
- No new weight search was run. The conditions were fixed before the run. A
  different threshold (for example quality top 40% instead of above median)
  would be a new test and should be pre-registered separately.

## Recommendation

Keep the frozen mix unchanged. Do not add a universal quality, value or momentum
gate to the buy zone from this evidence.

If there is a follow-up, pre-register one narrow test before looking at more
data: **frozen mix top fifth + quality composite above the yearly median**, in
mid and small caps only, with the 8-name floor and the worst-year loss reported.
Then test it on a new sample (point-in-time fundamentals or a forward record),
not on the same 2010-2025 panel. The large-cap failure and the larger worst-year
loss are reasons to be cautious, not reasons to tune the threshold until the
number improves.
