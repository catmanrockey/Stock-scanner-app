# Robustness check

Run 2026-12-14 01:58 on 6,880 company-years, 669 names, 2010-2025.

Held: best fifth, equal weight, one year. **Spread is in points a year** (the picked fifth's yearly growth minus the average member's, compounded). Mean year is the plain average of the yearly gaps, so it is higher.

Ranks are taken across all years together, as tools/method_search.py does. The section on the ranking basis shows what changes when each year is ranked on its own, which is what a screen does.

| Portfolio | Spread (pts) | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated |
|---|---|---|---|---|---|---|---|
| Best of the frozen 473-row table (recomputed) | +2.2 | 12/16 | +2.7 | -0.3 to +5.3 | 94% | 0.39 | 13% |
| Saved pick from the table | +0.5 | 10/16 | +1.6 | -2.7 to +5.2 | 68% | 0.16 | 1% |
| Simple value pair | -0.6 | 7/16 | -0.2 | -2.8 to +2.4 | 41% | -0.03 | 0% |

The bootstrap resamples the 16 years, 2,000 times, seed fixed, and recompounds each draw, so the interval belongs to the compounded spread.

## Where the winner comes from

The saved table holds 473 rows (468 distinct methods). It does not match a recomputation on the current panel, so either the panel or the scoring code changed after the table was written. Recomputed, 4 of 468 methods are within 0.05 points of their saved spread, the mean gap is 2.02 and the largest is 5.46; 426 moved by more than half a point.

So the winner is chosen from the recomputation, by the frozen rule (the highest of the two weaker 8-year spreads), not from the saved number. That winner is **gross profit/assets(1) + accruals(0.5) + shareholder yield(1) + low PEG(2) + Piotroski(1)**, with halves +2.4 and +2.1 points. The saved table's own pick was book/market(2) + Piotroski(0.5) + accruals(1), which recomputes to halves +0.2 and +0.8. Both are in the table above so the difference cannot pass unseen.

Methods tried in the search: 3,325. Spread of the Sharpe across the 2,048 grid methods this script could rebuild (1,277 have no readable weights or fewer than 5 years): 0.20; across the 468 methods that survived their two halves: 0.17. The deflation bar uses the wider spread, because the search looked at every method: a Sharpe of 0.71 against the winner's 0.39. Deflated is the chance the winner clears that bar, not the chance its true Sharpe is above zero.

## Ranking basis

| Portfolio | Spread, all years pooled | Spread, each year ranked alone |
|---|---|---|
| Best of the frozen 473-row table (recomputed) | +2.2 | +1.5 |
| Saved pick from the table | +0.5 | +0.3 |
| Simple value pair | -0.6 | -0.8 |

Pooling compares a 2010 name with a 2025 name, which no live screen can do. The pooled column is kept because the frozen record was measured that way.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + gross profit/assets + accruals + Ohlson O | +2.7 | +0.8 | 2/4 |
| 2010-2020 | 2021-2025 | book/market + gross profit/assets + accruals + Ohlson O | +2.5 | +3.8 | 2/5 |

With each year ranked on its own:

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + gross profit/assets + Piotroski + accruals + Ohlson O | +2.8 | -1.5 | 2/4 |
| 2010-2020 | 2021-2025 | earnings yield + gross profit/assets + accruals | +2.0 | -0.7 | 2/5 |

## Verdict

The edge does not clear every check. Failed: bootstrap, deflated, walk_forward.

- Bootstrap: **fails**. 94% of resamples keep the winner above zero, and the range is -0.3 to +5.3 points a year.
- Walk-forward: **passes in 0 of 2 windows** with pooled ranks (2017-2020 +0.8 points, 2/4 years; 2021-2025 +3.8 points, 2/5 years). Ranking each year on its own gives 0 of 2 (2017-2020 -1.5 points, 2/4 years; 2021-2025 -0.7 points, 2/5 years). One of the two windows fails either way, so the out-of-sample test is not passed.
- Deflated Sharpe: **fails**. With 3,325 methods counted, the bar is a Sharpe of 0.71. The winner reaches 0.39, so the deflated score is 13%, below the 95% bar.

The simple value pair is not the answer either: Sharpe -0.03, deflated 0%, spread -0.6 points. Read it as: the signals are worth keeping, but the size of the edge is not established.

Caveats: 16 yearly observations, so the range is wide. Costs are not included in this file. The panel starts in 2010, so 16 years is the whole record. The search table is frozen, but the panel under it has been rebuilt since, which is why the winner is recomputed here.
