# Factor check

The method is the frozen four-signal mix: book/market, gross profit/assets, accruals, Ohlson O. Panel: 6,824 company-years, 664 names, 2010-2025.
Years: 16 (2010-2025). Factor file runs through 2026-10; the last complete July-June window is 2025. Strategy returns are after 10 bp a side, the same series as the record: +19.3% a year, market excess +14.4%.

| Term | Alpha or beta | t |
|---|---|---|
| alpha | +7.1% a year | +2.05 |
| mkt_rf | +0.77 | +4.05 |
| smb | +1.08 | +4.21 |
| hml | -0.02 | -0.15 |
| rmw | -0.26 | -1.41 |
| cma | +0.47 | +1.71 |
| umd | +0.38 | +2.37 |

R squared: 0.96.
Degrees of freedom: 9 (16 years minus 7 parameters). Two-sided p-value for alpha: 0.071. The 5% cutoff is p < 0.05.

Excluding the last year (2025), alpha is +3.6% a year with t +1.26 (two-sided p 0.244, 8 degrees of freedom). One year can move a short sample, so read both numbers.

Alpha is what the value, quality, size, investment and momentum factors do not explain. A t-stat near 2 is not enough with this few years: read the p-value and degrees of freedom above.

Factor rows are betas, not returns: 1.00 means the strategy moves with that factor, 0.00 means it does not.
