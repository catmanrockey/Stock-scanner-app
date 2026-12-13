# Sell rules

Run 2026-12-13 12:39 on 4,731 company-years, 522 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 550. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 22 to 41 names a year, 34 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. The newest year has none yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +19.9% | +21.7% a trade | +0.0% | 550 | -74% | 0 | 0 |
| stop -30% | +19.6% | +21.4% a trade | -0.3% | 550 | -73% | 66 | 0 |
| trailing stop -25% | +18.9% | +20.6% a trade | -1.0% | 550 | -67% | 138 | 0 |
| stop -20% | +18.7% | +20.4% a trade | -1.3% | 550 | -67% | 132 | 0 |
| stop -10% | +17.2% | +18.6% a trade | -2.7% | 550 | -35% | 228 | 0 |
| exit after 9 months | +16.5% | +17.5% a trade | -3.5% | 550 | -70% | 0 | 0 |
| target +50% | +15.8% | +16.1% a trade | -4.2% | 550 | -74% | 0 | 114 |
| trailing stop -15% | +15.6% | +16.7% a trade | -4.3% | 550 | -58% | 290 | 0 |
| exit after 6 months | +13.0% | +13.6% a trade | -6.9% | 550 | -55% | 0 | 0 |
| target +30% | +12.8% | +12.9% a trade | -7.1% | 550 | -74% | 0 | 236 |
| stop -20% / target +30% | +11.6% | +11.7% a trade | -8.3% | 550 | -67% | 131 | 233 |
| target +20% | +10.2% | +10.2% a trade | -9.7% | 550 | -74% | 0 | 318 |
| exit after 3 months | +4.6% | +4.6% a trade | -15.4% | 550 | -69% | 0 | 0 |
