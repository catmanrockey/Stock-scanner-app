# Sell rules

Run 2026-12-13 21:22 on 6,844 company-years, 655 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 796. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 30 to 56 names a year, 50 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +17.7% | +18.6% a trade | +0.0% | 796 | -79% | 0 | 0 |
| stop -30% | +16.7% | +17.7% a trade | -1.0% | 796 | -73% | 108 | 0 |
| trailing stop -25% | +16.6% | +17.4% a trade | -1.0% | 796 | -67% | 214 | 0 |
| stop -20% | +16.4% | +17.3% a trade | -1.3% | 796 | -67% | 193 | 0 |
| exit after 9 months | +14.9% | +15.4% a trade | -2.8% | 796 | -78% | 0 | 0 |
| target +50% | +14.5% | +14.5% a trade | -3.2% | 796 | -79% | 0 | 155 |
| stop -10% | +14.0% | +14.7% a trade | -3.6% | 796 | -51% | 361 | 0 |
| trailing stop -15% | +13.3% | +13.8% a trade | -4.4% | 796 | -51% | 445 | 0 |
| target +30% | +12.0% | +12.0% a trade | -5.6% | 796 | -79% | 0 | 321 |
| exit after 6 months | +11.2% | +11.5% a trade | -6.5% | 796 | -52% | 0 | 0 |
| stop -20% / target +30% | +10.8% | +10.8% a trade | -6.8% | 796 | -67% | 190 | 313 |
| target +20% | +9.9% | +9.8% a trade | -7.7% | 796 | -79% | 0 | 450 |
| exit after 3 months | +3.8% | +3.6% a trade | -13.9% | 796 | -52% | 0 | 0 |
