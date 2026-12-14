# Sell rules

Run 2026-12-14 00:39 on 6,880 company-years, 669 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 791. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 32 to 55 names a year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +17.9% | +18.8% a trade | +0.0% | 791 | -63% | 0 | 0 |
| stop -30% | +17.0% | +18.0% a trade | -0.8% | 791 | -73% | 99 | 0 |
| trailing stop -25% | +16.9% | +17.8% a trade | -1.0% | 791 | -67% | 211 | 0 |
| stop -20% | +16.7% | +17.7% a trade | -1.1% | 791 | -67% | 188 | 0 |
| exit after 9 months | +15.0% | +15.5% a trade | -2.9% | 791 | -64% | 0 | 0 |
| target +50% | +14.6% | +14.8% a trade | -3.2% | 791 | -63% | 0 | 150 |
| stop -10% | +14.2% | +14.9% a trade | -3.7% | 791 | -35% | 354 | 0 |
| trailing stop -15% | +13.6% | +14.3% a trade | -4.2% | 791 | -35% | 438 | 0 |
| target +30% | +12.3% | +12.3% a trade | -5.6% | 791 | -63% | 0 | 322 |
| exit after 6 months | +11.4% | +11.7% a trade | -6.5% | 791 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.2% | +11.2% a trade | -6.7% | 791 | -67% | 185 | 316 |
| target +20% | +10.1% | +10.1% a trade | -7.8% | 791 | -63% | 0 | 448 |
| exit after 3 months | +3.8% | +3.7% a trade | -14.0% | 791 | -45% | 0 | 0 |
