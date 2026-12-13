# Short interest signals

Run 2026-12-13 12:42.
1307 stocks with prices and 118,006 stock-months of short interest (from 1,839,379 FINRA rows). Excess return is against the average of those stocks in the same month, in percentage points.

324,180 raw rows hold 999.99, FINRA's no-volume placeholder. They are dropped, or they take the whole top fifth of days to cover.

| Signal | 3 months | 6 months | 12 months | t (12m) | 2018-21 | 2022-26 | 12m months |
|---|---|---|---|---|---|---|---|
| high days to cover: top fifth | +0.1% | -0.2% | -0.6% | -1.34 | +1.5% | -2.7% | 96 |
| low days to cover: bottom fifth | +0.5% | +1.4% | +2.8% | +4.77 | +0.1% | +5.5% | 96 |
| heavily shorted: over 5 days to cover | +0.0% | -0.1% | -0.6% | -1.42 | +0.8% | -1.9% | 96 |
| short interest rose 20% or more | -0.1% | -0.8% | -0.6% | -0.97 | -0.8% | -0.4% | 96 |
| short interest fell 20% or more | +0.2% | +0.6% | +1.9% | +1.22 | +2.2% | +1.6% | 96 |

A t above 2 (or below -2) means the edge is probably not luck. The t is computed over months, not over stocks, so one busy month counts once. The signal is read at the first month end after FINRA publishes the report (settlement plus 8 business days).
