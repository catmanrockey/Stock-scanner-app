# Sell rules

Run 2026-12-13 21:53 on 6,766 company-years, 650 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 784. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 31 to 55 names a year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.1% | +19.0% a trade | +0.0% | 784 | -63% | 0 | 0 |
| stop -30% | +17.1% | +18.0% a trade | -1.0% | 784 | -73% | 99 | 0 |
| trailing stop -25% | +17.0% | +17.7% a trade | -1.1% | 784 | -67% | 204 | 0 |
| stop -20% | +16.9% | +17.7% a trade | -1.2% | 784 | -67% | 184 | 0 |
| exit after 9 months | +15.1% | +15.6% a trade | -3.0% | 784 | -64% | 0 | 0 |
| target +50% | +14.9% | +15.0% a trade | -3.2% | 784 | -63% | 0 | 151 |
| stop -10% | +14.4% | +15.0% a trade | -3.7% | 784 | -35% | 347 | 0 |
| trailing stop -15% | +13.6% | +14.1% a trade | -4.5% | 784 | -35% | 432 | 0 |
| target +30% | +12.5% | +12.5% a trade | -5.6% | 784 | -63% | 0 | 317 |
| stop -20% / target +30% | +11.3% | +11.3% a trade | -6.8% | 784 | -67% | 181 | 310 |
| exit after 6 months | +11.3% | +11.6% a trade | -6.8% | 784 | -51% | 0 | 0 |
| target +20% | +10.3% | +10.3% a trade | -7.8% | 784 | -63% | 0 | 445 |
| exit after 3 months | +3.9% | +3.8% a trade | -14.2% | 784 | -48% | 0 | 0 |
