# Sell rules

Run 2026-12-14 03:34 on 6,776 company-years, 669 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 781. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 32 to 55 names a year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.6% | +19.7% a trade | +0.0% | 781 | -63% | 0 | 0 |
| stop -30% | +17.6% | +18.7% a trade | -1.0% | 781 | -73% | 97 | 0 |
| trailing stop -25% | +17.6% | +18.5% a trade | -1.1% | 781 | -67% | 204 | 0 |
| stop -20% | +17.4% | +18.4% a trade | -1.3% | 781 | -67% | 182 | 0 |
| exit after 9 months | +15.5% | +16.1% a trade | -3.2% | 781 | -64% | 0 | 0 |
| target +50% | +15.1% | +15.2% a trade | -3.6% | 781 | -63% | 0 | 152 |
| stop -10% | +14.7% | +15.5% a trade | -3.9% | 781 | -35% | 344 | 0 |
| trailing stop -15% | +14.0% | +14.6% a trade | -4.6% | 781 | -35% | 427 | 0 |
| target +30% | +12.5% | +12.5% a trade | -6.2% | 781 | -63% | 0 | 318 |
| exit after 6 months | +11.5% | +11.9% a trade | -7.1% | 781 | -43% | 0 | 0 |
| stop -20% / target +30% | +11.3% | +11.3% a trade | -7.4% | 781 | -67% | 180 | 312 |
| target +20% | +10.4% | +10.4% a trade | -8.2% | 781 | -63% | 0 | 443 |
| exit after 3 months | +3.9% | +3.8% a trade | -14.7% | 781 | -48% | 0 | 0 |
