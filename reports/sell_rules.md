# Sell rules

Run 2026-12-16 02:12 on 6,741 company-years, 659 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 769. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 27 to 55 names a year, 48 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.1% | +19.0% a trade | +0.0% | 769 | -63% | 0 | 0 |
| stop -30% | +17.1% | +18.0% a trade | -1.0% | 769 | -71% | 93 | 0 |
| trailing stop -25% | +16.9% | +17.6% a trade | -1.2% | 769 | -67% | 206 | 0 |
| stop -20% | +16.7% | +17.5% a trade | -1.4% | 769 | -67% | 183 | 0 |
| exit after 9 months | +15.1% | +15.5% a trade | -3.0% | 769 | -64% | 0 | 0 |
| target +50% | +14.8% | +14.9% a trade | -3.3% | 769 | -63% | 0 | 151 |
| stop -10% | +14.3% | +14.9% a trade | -3.8% | 769 | -35% | 348 | 0 |
| trailing stop -15% | +13.8% | +14.2% a trade | -4.3% | 769 | -35% | 430 | 0 |
| target +30% | +12.4% | +12.3% a trade | -5.7% | 769 | -63% | 0 | 312 |
| exit after 6 months | +11.4% | +11.6% a trade | -6.7% | 769 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.0% | +11.0% a trade | -7.1% | 769 | -67% | 181 | 305 |
| target +20% | +10.2% | +10.1% a trade | -7.9% | 769 | -63% | 0 | 432 |
| exit after 3 months | +3.8% | +3.6% a trade | -14.3% | 769 | -48% | 0 | 0 |
