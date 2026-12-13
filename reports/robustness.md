# Robustness check

Run 2026-12-13 13:18 on 4,700 company-years, 518 names, 2010-2025.

Held: best fifth, equal weight, one year. **Spread is in points a year** (the picked fifth's yearly growth minus the average member's, compounded). Mean year is the plain average of the yearly gaps, so it is higher.

Ranks are taken across all years together, as tools/method_search.py does. The section on the ranking basis shows what changes when each year is ranked on its own, which is what a screen does.

| Portfolio | Spread (pts) | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated |
|---|---|---|---|---|---|---|---|
| Best of the frozen 473-row table (recomputed) | +4.9 | 12/16 | +5.7 | +2.2 to +9.0 | 100% | 0.63 | 14% |
| Saved pick from the table | +4.9 | 12/16 | +5.7 | +2.1 to +8.9 | 100% | 0.63 | 14% |
| Simple value pair | +3.3 | 12/16 | +3.6 | +0.6 to +6.5 | 98% | 0.51 | 7% |

The bootstrap resamples the 16 years, 2,000 times, seed fixed, and recompounds each draw, so the interval belongs to the compounded spread.

## Where the winner comes from

The saved table holds 473 rows (468 distinct methods). It does not match a recomputation on the current panel, so either the panel or the scoring code changed after the table was written. Recomputed, 70 of 468 methods are within 0.05 points of their saved spread, the mean gap is 0.23 and the largest is 0.98; 48 moved by more than half a point.

So the winner is chosen from the recomputation, by the frozen rule (the highest of the two weaker 8-year spreads), not from the saved number. That winner is **book/market(2) + Piotroski(0.5) + accruals(1)**, with halves +4.5 and +5.2 points. The saved table's own pick was book/market(2) + Piotroski(0.5) + accruals(1), which recomputes to halves +4.5 and +5.2. Both are in the table above so the difference cannot pass unseen.

Methods tried in the search: 3,325. Spread of the Sharpe across the 2048 grid methods this script could rebuild: 0.25; across the 468 methods that survived their two halves: 0.17. The deflation bar uses the wider spread, because the search looked at every method: a Sharpe of 0.90 against the winner's 0.63. Deflated is the chance the winner clears that bar, not the chance its true Sharpe is above zero.

## Ranking basis

| Portfolio | Spread, all years pooled | Spread, each year ranked alone |
|---|---|---|
| Best of the frozen 473-row table (recomputed) | +4.9 | +4.5 |
| Saved pick from the table | +4.9 | +4.5 |
| Simple value pair | +3.3 | +2.9 |

Pooling compares a 2010 name with a 2025 name, which no live screen can do. The pooled column is kept because the frozen record was measured that way.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + Piotroski | +3.7 | -4.8 | 1/4 |
| 2010-2020 | 2021-2025 | book/market + earnings yield + gross profit/assets + accruals | +3.9 | +2.5 | 4/5 |

With each year ranked on its own:

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + gross profit/assets | +4.0 | +0.8 | 2/4 |
| 2010-2020 | 2021-2025 | book/market + earnings yield + gross profit/assets + accruals | +3.6 | +3.2 | 4/5 |

## Verdict

The edge does not clear every check. Failed: deflated, walk_forward.

- Bootstrap: **passes**. 100% of resamples keep the winner above zero, and the range is +2.2 to +9.0 points a year.
- Walk-forward: **passes in 1 of 2 windows** with pooled ranks (2017-2020 -4.8 points, 1/4 years; 2021-2025 +2.5 points, 4/5 years). Ranking each year on its own gives 1 of 2 (2017-2020 +0.8 points, 2/4 years; 2021-2025 +3.2 points, 4/5 years). One of the two windows fails either way, so the out-of-sample test is not passed.
- Deflated Sharpe: **fails**. With 3,325 methods counted, the bar is a Sharpe of 0.90. The winner reaches 0.63, so the deflated score is 14%, below the 95% bar.

The simple value pair is not the answer either: Sharpe 0.51, deflated 7%, spread +3.3 points. Read it as: the signals are worth keeping, but the size of the edge is not established.

Caveats: 16 yearly observations, so the range is wide. Costs are not included in this file. The panel starts in 2010, so 16 years is the whole record. The search table is frozen, but the panel under it has been rebuilt since, which is why the winner is recomputed here.
