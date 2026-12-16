# Robustness check

Run 2026-12-16 05:44 on 6,824 company-years, 664 names, 2010-2025.

Held: best fifth, equal weight, one year. **Spread is in points a year** (the picked fifth's yearly growth minus the average member's, compounded). Mean year is the plain average of the yearly gaps, so it is higher.

Ranks are taken across all years together, as tools/method_search.py does. The section on the ranking basis shows what changes when each year is ranked on its own, which is what a screen does.

| Portfolio | Spread (pts) | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated |
|---|---|---|---|---|---|---|---|
| Best of the frozen 473-row table (recomputed) | +2.6 | 9/16 | +3.1 | -0.4 to +6.2 | 92% | 0.35 | 3% |
| Saved pick from the table | -0.0 | 10/16 | +1.1 | -3.4 to +4.9 | 59% | 0.10 | 0% |
| Simple value pair | -0.8 | 7/16 | -0.4 | -2.6 to +1.7 | 34% | -0.08 | 0% |

The bootstrap resamples the 16 years, 2,000 times, seed fixed, and recompounds each draw, so the interval belongs to the compounded spread.

## Where the winner comes from

The saved table holds 473 rows (468 distinct methods). It does not match a recomputation on the current panel, so either the panel or the scoring code changed after the table was written. Recomputed, 2 of 468 methods are within 0.05 points of their saved spread, the mean gap is 2.10 and the largest is 5.88; 433 moved by more than half a point.

So the winner is chosen from the recomputation, by the frozen rule (the highest of the two weaker 8-year spreads), not from the saved number. That winner is **book/market + gross profit/assets + accruals + Ohlson O**, with halves +3.1 and +2.2 points. The saved table's own pick was book/market(2) + Piotroski(0.5) + accruals(1), which recomputes to halves -0.8 and +0.7. Both are in the table above so the difference cannot pass unseen.

Methods tried in the search: 3,325. Spread of the Sharpe across the 2,048 grid methods this script could rebuild (14 of the 2,062 grid rows have no readable weights or fewer than 5 years); the remaining 1,263 trials are the subset and random mixes whose labels are not in the grid table: 0.21; across the 468 methods that survived their two halves: 0.17. The deflation bar uses the wider spread, because the search looked at every method: a Sharpe of 0.75 against the winner's 0.35. Deflated is the chance the winner clears that bar, not the chance its true Sharpe is above zero.

## Ranking basis

| Portfolio | Spread, all years pooled | Spread, each year ranked alone |
|---|---|---|
| Best of the frozen 473-row table (recomputed) | +2.6 | +2.5 |
| Saved pick from the table | -0.0 | -0.4 |
| Simple value pair | -0.8 | -0.9 |

Pooling compares a 2010 name with a 2025 name, which no live screen can do. The pooled column is kept because the frozen record was measured that way.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + earnings yield | +3.0 | -4.1 | 1/4 |
| 2010-2020 | 2021-2025 | book/market + gross profit/assets + accruals + Ohlson O | +2.4 | +3.3 | 2/5 |

With each year ranked on its own:

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + earnings yield | +3.0 | -4.2 | 2/4 |
| 2010-2020 | 2021-2025 | book/market + gross profit/assets + Piotroski + accruals + Ohlson O | +2.4 | +1.5 | 3/5 |

## Verdict

The edge does not clear every check. Failed: bootstrap, deflated, walk_forward.

- Bootstrap: **fails**. 92% of resamples keep the winner above zero, and the range is -0.4 to +6.2 points a year.
- Walk-forward: **passes in 0 of 2 windows** with pooled ranks (2017-2020 -4.1 points, 1/4 years; 2021-2025 +3.3 points, 2/5 years). Ranking each year on its own gives 1 of 2 (2017-2020 -4.2 points, 2/4 years; 2021-2025 +1.5 points, 3/5 years). One of the two windows fails either way, so the out-of-sample test is not passed.
- Deflated Sharpe: **fails**. With 3,325 methods counted, the bar is a Sharpe of 0.75. The winner reaches 0.35, so the deflated score is 3%, below the 95% bar.

The simple value pair is not the answer either: Sharpe -0.08, deflated 0%, spread -0.8 points. Read it as: the signals are worth keeping, but the size of the edge is not established.

Caveats: 16 yearly observations, so the range is wide. Costs are not included in this file. The panel starts in 2010, so the panel years are the whole record. The search table is frozen, but the panel under it has been rebuilt since, which is why the winner is recomputed here.
