# Sell rules

Run 2027-01-01 16:14 on 6,772 company-years, 663 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 778. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July; of those picks, 29 to 55 have a saved price each year, 49 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is the return through the third
full month after the entry month, not a year of it. Read those rows against
hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +17.6% | +18.6% a trade | +0.0% | 778 | -63% | 0 | 0 |
| stop -30% | +16.5% | +17.5% a trade | -1.1% | 778 | -71% | 101 | 0 |
| trailing stop -25% | +16.3% | +17.3% a trade | -1.2% | 778 | -67% | 211 | 0 |
| stop -20% | +16.1% | +17.1% a trade | -1.5% | 778 | -67% | 191 | 0 |
| exit after 9 months | +14.7% | +15.3% a trade | -2.9% | 778 | -64% | 0 | 0 |
| target +50% | +14.4% | +14.5% a trade | -3.2% | 778 | -63% | 0 | 147 |
| stop -10% | +13.6% | +14.4% a trade | -4.0% | 778 | -35% | 361 | 0 |
| trailing stop -15% | +13.1% | +13.7% a trade | -4.5% | 778 | -35% | 440 | 0 |
| target +30% | +12.2% | +12.2% a trade | -5.4% | 778 | -63% | 0 | 313 |
| exit after 6 months | +11.4% | +11.7% a trade | -6.2% | 778 | -43% | 0 | 0 |
| stop -20% / target +30% | +10.8% | +10.8% a trade | -6.8% | 778 | -67% | 188 | 306 |
| target +20% | +10.1% | +10.0% a trade | -7.5% | 778 | -63% | 0 | 430 |
| exit after 3 months | +4.0% | +3.8% a trade | -13.6% | 778 | -48% | 0 | 0 |
