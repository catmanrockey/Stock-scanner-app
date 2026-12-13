# Robustness check

Run 2026-12-13 03:27 on 4,731 company-years, 522 names, 2010-2025.

Held: best fifth, equal weight, one year. Spread is the picked fifth minus the average member, in points a year, compounded. Mean year is the plain average of the yearly gaps, so it is higher.

| Portfolio | Spread | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated prob. |
|---|---|---|---|---|---|---|---|
| Best of the search | +4.8% | 12/16 | +5.5 | +2.4 to +9.1 | 100% | 0.64 | 55% |
| Simple value pair | +3.3% | 12/16 | +3.6 | +1.0 to +6.2 | 99% | 0.54 | 40% |

Methods tried in the search: 2062. Spread of the Sharpe across the 473 methods it could recompute: 0.18.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + Piotroski | +4.1% | -5.0% | 1/4 |
| 2010-2020 | 2021-2025 | book/market + earnings yield + gross profit/assets + accruals | +3.7% | +2.5% | 4/5 |

## Verdict

The edge does not clear every check. Failed: deflated, walk_forward.

- Bootstrap: **passes**. 100% of resamples keep the best mix above zero, and the range is +2.4 to +9.1 points a year.
- Walk-forward: **passes in 1 of 2 windows** (fails). Frozen weights gave: 2017-2020 -5.0 points, 1/4 years beaten; 2021-2025 +2.5 points, 4/5 years beaten.
- Deflated Sharpe: **fails**. After 2,062 methods are counted, a Sharpe of 0.64 is not distinguishable from luck (55%, below the 95% bar).

The simpler pair is not the answer either: Sharpe 0.54, 99% of resamples above zero, deflated 40%. Read it as: the signals are worth keeping, but the size of the edge is not established. Use the simpler mix for decisions and let the forward record settle it.

Caveats: 16 yearly observations, so the confidence range is wide. Costs are not included here. The panel starts in 2010, so 16 years is the whole record.
