# Sell rules

Run 2026-12-13 18:32 on 6,809 company-years, 659 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 780. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 27 to 56 names a year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.0% | +19.0% a trade | +0.0% | 780 | -79% | 0 | 0 |
| stop -30% | +17.0% | +18.1% a trade | -1.0% | 780 | -71% | 103 | 0 |
| trailing stop -25% | +16.9% | +17.8% a trade | -1.1% | 780 | -67% | 207 | 0 |
| stop -20% | +16.7% | +17.7% a trade | -1.3% | 780 | -67% | 187 | 0 |
| exit after 9 months | +15.3% | +15.9% a trade | -2.7% | 780 | -78% | 0 | 0 |
| target +50% | +14.7% | +14.8% a trade | -3.3% | 780 | -79% | 0 | 154 |
| stop -10% | +14.4% | +15.2% a trade | -3.6% | 780 | -51% | 348 | 0 |
| trailing stop -15% | +13.8% | +14.4% a trade | -4.2% | 780 | -51% | 429 | 0 |
| target +30% | +12.3% | +12.3% a trade | -5.7% | 780 | -79% | 0 | 317 |
| exit after 6 months | +11.4% | +11.7% a trade | -6.6% | 780 | -52% | 0 | 0 |
| stop -20% / target +30% | +11.1% | +11.0% a trade | -6.9% | 780 | -67% | 184 | 309 |
| target +20% | +10.1% | +10.0% a trade | -7.9% | 780 | -79% | 0 | 443 |
| exit after 3 months | +4.1% | +3.9% a trade | -13.9% | 780 | -52% | 0 | 0 |
