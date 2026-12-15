# Sell rules

Run 2026-12-15 01:51 on 6,840 company-years, 666 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 792. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 31 to 55 names a year, 50 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +17.8% | +18.8% a trade | +0.0% | 792 | -63% | 0 | 0 |
| stop -30% | +16.8% | +17.9% a trade | -1.0% | 792 | -73% | 101 | 0 |
| trailing stop -25% | +16.7% | +17.6% a trade | -1.1% | 792 | -67% | 212 | 0 |
| stop -20% | +16.5% | +17.6% a trade | -1.2% | 792 | -67% | 189 | 0 |
| exit after 9 months | +14.9% | +15.6% a trade | -2.9% | 792 | -64% | 0 | 0 |
| target +50% | +14.6% | +14.8% a trade | -3.2% | 792 | -63% | 0 | 151 |
| stop -10% | +14.1% | +14.8% a trade | -3.7% | 792 | -35% | 354 | 0 |
| trailing stop -15% | +13.4% | +14.1% a trade | -4.3% | 792 | -35% | 441 | 0 |
| target +30% | +12.2% | +12.3% a trade | -5.6% | 792 | -63% | 0 | 320 |
| exit after 6 months | +11.3% | +11.7% a trade | -6.5% | 792 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.0% | +11.1% a trade | -6.7% | 792 | -67% | 186 | 313 |
| target +20% | +10.1% | +10.1% a trade | -7.6% | 792 | -63% | 0 | 447 |
| exit after 3 months | +3.9% | +3.8% a trade | -13.9% | 792 | -48% | 0 | 0 |
