# Factor check

The method is the frozen four-signal mix: book/market, gross profit/assets, accruals, Ohlson O. Panel: 6,772 company-years, 663 names, 2010-2025.
Years: 16 (2010-2025). Factor file runs through 2026-10; the last complete July-June window is 2025. Strategy returns are after 10 bp a side, the same series as the record: mean +19.0% a year (arithmetic mean of the yearly returns), market excess +14.4%.

| Term | Alpha or beta | t |
|---|---|---|
| alpha | +8.3% a year | +2.28 |
| mkt_rf | +0.70 | +3.46 |
| smb | +1.35 | +4.95 |
| hml | -0.00 | -0.01 |
| rmw | -0.24 | -1.24 |
| cma | +0.48 | +1.65 |
| umd | +0.34 | +2.00 |

R squared: 0.96.
Degrees of freedom: 9 (16 years minus 7 parameters). Two-sided p-value for alpha: 0.049. The 5% cutoff is p < 0.05.

Excluding the last year (2025), alpha is +4.4% a year with t +1.58 (two-sided p 0.153, 8 degrees of freedom). One year can move a short sample, so read both numbers.

Alpha is what the value, quality, size, investment and momentum factors do not explain. A t-stat near 2 is not enough with this few years: read the p-value and degrees of freedom above.

Factor rows are betas, not returns: 1.00 means the strategy moves with that factor, 0.00 means it does not.
