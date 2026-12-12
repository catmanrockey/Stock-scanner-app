# Robustness check

Run 2026-12-12 22:06 on 4,553 company-years, 488 names, 2010-2025.

Held: best fifth, equal weight, one year. Spread is the picked fifth minus the average member, in points a year, compounded. Mean year is the plain average of the yearly gaps, so it is higher.

| Portfolio | Spread | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | Sharpe | Deflated prob. |
|---|---|---|---|---|---|---|---|
| Best of the search | +8.2% | 12/16 | +10.2 | +3.5 to +18.1 | 99% | 0.55 | 46% |
| Simple value pair | +2.5% | 10/16 | +2.8 | -1.3 to +7.0 | 87% | 0.27 | 13% |

Methods tried in the search: 469. Spread of the Sharpe across the 469 methods it could recompute: 0.19.

## Walk-forward

| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |
|---|---|---|---|---|---|
| 2010-2016 | 2017-2020 | book/market + gross profit/assets + accruals + Ohlson O | +5.1% | +8.3% | 3/4 |
| 2010-2020 | 2021-2025 | book/market + gross profit/assets + accruals + Ohlson O | +6.8% | +14.7% | 4/5 |

## Verdict

The edge does not clear every check. Failed: deflated.

- Bootstrap: **passes**. 99% of resamples keep the best mix above zero, and the range is +3.5 to +18.1 points a year.
- Walk-forward: **passes**. Weights frozen on the old years still beat the average member by +8.3 and +14.7 points a year on unseen years.
- Deflated Sharpe: **fails**. After 469 methods are counted, a Sharpe of 0.55 is not distinguishable from luck (46%, below the 95% bar).

The simpler pair is not the answer either: Sharpe 0.27, 87% of resamples above zero, deflated 13%. Read it as: the signals are worth keeping, but the size of the edge is not established. Use the simpler mix for decisions and let the forward record settle it.

Caveats: 16 yearly observations, so the confidence range is wide. Costs are not included here. The panel starts in 2010, so 16 years is the whole record.
