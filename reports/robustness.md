# Robustness check

Run 2026-12-30 21:47 on 6,772 company-years, 663 names, 2010-2025.

Held: best fifth, equal weight, one year. **Spread is in points a year** (the picked fifth's yearly growth minus the average member's, compounded). Mean year is the plain average of the yearly gaps, so it is higher.

Ranks are taken across all years together, as tools/method_search.py does. The section on the ranking basis shows what changes when each year is ranked on its own, which is what a screen does.

| Portfolio | Spread (pts) | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated |
|---|---|---|---|---|---|---|---|
| Best of the frozen 473-row table (recomputed) | +3.5 | 10/15 | +3.5 | +0.9 to +5.9 | 99% | 0.58 | 27% |
| Saved pick from the table | +0.2 | 7/16 | +1.4 | -3.1 to +5.2 | 63% | 0.13 | 0% |
| Simple value pair | -1.1 | 6/16 | -0.8 | -3.1 to +1.4 | 24% | -0.15 | 0% |

The bootstrap resamples the 15 years, 2,000 times, seed fixed, and recompounds each draw, so the interval belongs to the compounded spread.

## Where the winner comes from

The saved table holds 473 rows (468 distinct methods). It does not match a recomputation on the current panel, so either the panel or the scoring code changed after the table was written. Recomputed, 0 of 468 methods are within 0.05 points of their saved spread, the mean gap is 2.07 and the largest is 6.42; 439 moved by more than half a point.

So the winner is chosen from the recomputation, by the frozen rule (the highest of the two weaker 8-year spreads), not from the saved number. That winner is **ROA(1) + low PEG(1) + gross profit/assets(0.5) + accruals(0.5) + shareholder yield(1) + earnings yield(1)**, with halves +2.8 and +4.1 points. The saved table's own pick was book/market(2) + Piotroski(0.5) + accruals(1), which recomputes to halves -0.9 and +1.3. Both are in the table above so the difference cannot pass unseen.

Methods tried in the search: 3,325. Spread of the Sharpe across the 2,048 grid methods this script could rebuild (14 of the 2,062 grid rows have no readable weights or fewer than 5 years); the remaining 1,263 trials are the subset and random mixes whose labels are not in the grid table: 0.22; across the 468 methods that survived their two halves: 0.19. The deflation bar uses the wider spread, because the search looked at every method: a Sharpe of 0.78 against the winner's 0.58. Deflated is the chance the winner clears that bar, not the chance its true Sharpe is above zero.

## Ranking basis

| Portfolio | Spread, all years pooled | Spread, each year ranked alone |
|---|---|---|
| Best of the frozen 473-row table (recomputed) | +3.5 | +3.5 |
| Saved pick from the table | +0.2 | +0.5 |
| Simple value pair | -1.1 | -1.0 |

Pooling compares a 2010 name with a 2025 name, which no live screen can do. The pooled column is kept because the frozen record was measured that way.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + gross profit/assets + accruals + Ohlson O | +2.3 | +2.2 | 2/4 |
| 2010-2020 | 2021-2025 | book/market + gross profit/assets + accruals + Ohlson O | +2.2 | +2.7 | 2/5 |

With each year ranked on its own:

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + earnings yield | +2.6 | -3.9 | 1/4 |
| 2010-2020 | 2021-2025 | earnings yield + gross profit/assets + accruals | +2.0 | +0.2 | 3/5 |

## Verdict

The edge does not clear every check. Failed: deflated, walk_forward.

- Bootstrap: **passes**. 99% of resamples keep the winner above zero, and the range is +0.9 to +5.9 points a year.
- Walk-forward: **passes in 0 of 2 windows** with pooled ranks (2017-2020 +2.2 points, 2/4 years; 2021-2025 +2.7 points, 2/5 years). Ranking each year on its own gives 1 of 2 (2017-2020 -3.9 points, 1/4 years; 2021-2025 +0.2 points, 3/5 years). One of the two windows fails either way, so the out-of-sample test is not passed.
- Deflated Sharpe: **fails**. With 3,325 methods counted, the bar is a Sharpe of 0.78. The winner reaches 0.58, so the deflated score is 27%, below the 95% bar.

The simple value pair is not the answer either: Sharpe -0.15, deflated 0%, spread -1.1 points. Read it as: the signals are worth keeping, but the size of the edge is not established.

Caveats: 16 yearly observations, so the range is wide. Costs are not included in this file. The panel starts in 2010, so the panel years are the whole record. The search table is frozen, but the panel under it has been rebuilt since, which is why the winner is recomputed here.
