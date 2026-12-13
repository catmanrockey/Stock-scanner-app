# Sell rules

Run 2026-12-13 13:18 on 4,700 company-years, 518 names. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O).
Trades: 541. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 22 to 40 names a year, 34 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. 2026 has no complete 12-month return yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

A rule that leaves early holds cash for the rest of the year at 0%, so its
column is not an annual rate: the 3-month row is three months of return, not
a year of it. Read those rows against hold within the same exposure.

| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +20.2% | +22.0% a trade | +0.0% | 541 | -74% | 0 | 0 |
| stop -30% | +19.9% | +21.7% a trade | -0.3% | 541 | -73% | 64 | 0 |
| trailing stop -25% | +19.2% | +20.9% a trade | -1.0% | 541 | -67% | 135 | 0 |
| stop -20% | +18.9% | +20.7% a trade | -1.3% | 541 | -67% | 130 | 0 |
| stop -10% | +17.3% | +18.8% a trade | -2.9% | 541 | -35% | 225 | 0 |
| exit after 9 months | +16.7% | +17.7% a trade | -3.5% | 541 | -70% | 0 | 0 |
| target +50% | +15.9% | +16.3% a trade | -4.3% | 541 | -74% | 0 | 114 |
| trailing stop -15% | +15.8% | +17.0% a trade | -4.4% | 541 | -58% | 286 | 0 |
| exit after 6 months | +13.1% | +13.7% a trade | -7.1% | 541 | -55% | 0 | 0 |
| target +30% | +13.0% | +13.1% a trade | -7.3% | 541 | -74% | 0 | 234 |
| stop -20% / target +30% | +11.7% | +11.8% a trade | -8.5% | 541 | -67% | 129 | 231 |
| target +20% | +10.3% | +10.4% a trade | -9.9% | 541 | -74% | 0 | 316 |
| exit after 3 months | +4.7% | +4.7% a trade | -15.5% | 541 | -69% | 0 | 0 |
