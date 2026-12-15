# Sell rules

Run 2026-12-15 00:47 on 6,854 company-years, 667 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 794. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 32 to 55 names a year, 50 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +17.9% | +18.9% a trade | +0.0% | 794 | -63% | 0 | 0 |
| stop -30% | +17.0% | +18.0% a trade | -0.9% | 794 | -73% | 99 | 0 |
| trailing stop -25% | +16.8% | +17.7% a trade | -1.1% | 794 | -67% | 211 | 0 |
| stop -20% | +16.6% | +17.6% a trade | -1.3% | 794 | -67% | 189 | 0 |
| exit after 9 months | +14.9% | +15.5% a trade | -3.0% | 794 | -64% | 0 | 0 |
| target +50% | +14.7% | +14.9% a trade | -3.2% | 794 | -63% | 0 | 151 |
| stop -10% | +14.1% | +14.8% a trade | -3.8% | 794 | -35% | 356 | 0 |
| trailing stop -15% | +13.5% | +14.1% a trade | -4.4% | 794 | -35% | 441 | 0 |
| target +30% | +12.3% | +12.4% a trade | -5.6% | 794 | -63% | 0 | 323 |
| exit after 6 months | +11.3% | +11.7% a trade | -6.6% | 794 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.1% | +11.2% a trade | -6.8% | 794 | -67% | 186 | 316 |
| target +20% | +10.2% | +10.2% a trade | -7.7% | 794 | -63% | 0 | 449 |
| exit after 3 months | +3.7% | +3.6% a trade | -14.2% | 794 | -48% | 0 | 0 |
