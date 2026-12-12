# Robustness check

Run 2026-12-12 22:54 on 4,553 company-years, 488 names, 2010-2025.

Held: best fifth, equal weight, one year. Spread is the picked fifth minus the average member, in points a year, compounded. Mean year is the plain average of the yearly gaps, so it is higher.

| Portfolio | Spread | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated prob. |
|---|---|---|---|---|---|---|---|
| Best of the search | +4.9% | 12/16 | +5.7 | +2.5 to +9.3 | 100% | 0.64 | 73% |
| Simple value pair | +3.2% | 10/16 | +3.5 | +0.6 to +6.2 | 98% | 0.48 | 47% |

Methods tried in the search: 473. Spread of the Sharpe across the 473 methods it could recompute: 0.17.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + Piotroski | +3.9% | -4.6% | 1/4 |
| 2010-2020 | 2021-2025 | book/market + earnings yield + gross profit/assets + accruals | +4.0% | +2.6% | 4/5 |

## Verdict

The edge does not clear every check. Failed: deflated, walk_forward.

- Bootstrap: **passes**. 100% of resamples keep the best mix above zero, and the range is +2.5 to +9.3 points a year.
- Walk-forward: **passes**. Weights frozen on the old years still beat the average member by -4.6 and +2.6 points a year on unseen years.
- Deflated Sharpe: **fails**. After 473 methods are counted, a Sharpe of 0.64 is not distinguishable from luck (73%, below the 95% bar).

The simpler pair is not the answer either: Sharpe 0.48, 98% of resamples above zero, deflated 47%. Read it as: the signals are worth keeping, but the size of the edge is not established. Use the simpler mix for decisions and let the forward record settle it.

Caveats: 16 yearly observations, so the confidence range is wide. Costs are not included here. The panel starts in 2010, so 16 years is the whole record.
