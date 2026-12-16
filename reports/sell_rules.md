# Sell rules

Run 2026-12-16 03:01 on 6,824 company-years, 664 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 777. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 27 to 56 names a year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.0% | +18.8% a trade | +0.0% | 777 | -63% | 0 | 0 |
| stop -30% | +17.1% | +17.8% a trade | -1.0% | 777 | -71% | 95 | 0 |
| trailing stop -25% | +16.9% | +17.5% a trade | -1.2% | 777 | -67% | 207 | 0 |
| stop -20% | +16.7% | +17.4% a trade | -1.4% | 777 | -67% | 185 | 0 |
| exit after 9 months | +15.1% | +15.4% a trade | -3.0% | 777 | -64% | 0 | 0 |
| target +50% | +14.8% | +14.8% a trade | -3.3% | 777 | -63% | 0 | 152 |
| stop -10% | +14.2% | +14.7% a trade | -3.8% | 777 | -35% | 353 | 0 |
| trailing stop -15% | +13.7% | +14.0% a trade | -4.4% | 777 | -35% | 435 | 0 |
| target +30% | +12.3% | +12.3% a trade | -5.7% | 777 | -63% | 0 | 314 |
| exit after 6 months | +11.3% | +11.5% a trade | -6.8% | 777 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.0% | +10.9% a trade | -7.1% | 777 | -67% | 183 | 307 |
| target +20% | +10.1% | +10.0% a trade | -7.9% | 777 | -63% | 0 | 435 |
| exit after 3 months | +3.8% | +3.6% a trade | -14.3% | 777 | -48% | 0 | 0 |
