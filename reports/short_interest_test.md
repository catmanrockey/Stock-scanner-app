# Short interest signals

Run 2026-12-14 00:58.
1727 stocks with prices and 156,583 stock-months of short interest (from 1,839,379 FINRA rows). Excess return is against the average of those stocks in the same month, in percentage points.

324,180 raw rows hold 999.99, FINRA's no-volume placeholder. They are dropped, or they take the whole top fifth of days to cover.

| Signal | 3 months | 6 months | 12 months | t (12m) | 2018-21 | 2022-26 | 12m months |
|---|---|---|---|---|---|---|---|
| high days to cover: top fifth | +0.0% | -0.1% | -0.7% | -1.98 | +0.7% | -2.1% | 96 |
| low days to cover: bottom fifth | +0.5% | +1.2% | +2.5% | +4.94 | +0.5% | +4.5% | 96 |
| heavily shorted: over 5 days to cover | +0.0% | -0.3% | -0.9% | -3.53 | +0.1% | -1.9% | 96 |
| short interest rose 20% or more | +0.0% | -0.2% | +0.4% | +0.59 | -0.3% | +1.1% | 96 |
| short interest fell 20% or more | +0.2% | +0.6% | +1.7% | +1.30 | +1.8% | +1.7% | 96 |

A t above 2 (or below -2) means the edge is probably not luck. The t is computed over months, not over stocks, so one busy month counts once. The signal is read at the first month end after FINRA publishes the report (settlement plus 8 business days).
