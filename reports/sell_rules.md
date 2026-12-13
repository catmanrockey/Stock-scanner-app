# Sell rules

Trades: 723. One trade is one name, bought at the first July close and held for up to a year. The buy rule takes the best fifth of the panel each July: 23 to 56 names a year, 45 on average.
Years 2010-2025, every year the panel has a complete 12-month return for. The newest year has none yet, so it is not used.
Rules are checked on the last close of each full month after entry. The entry month is not checked. A stock that gaps down through a stop is sold at the gapped close, so a stop cannot cap every loss.
The ranking is the pooled one used in the rest of this project: every company-year is ranked against every other, not inside its own year.
A price file that ends early means the company left the index. The trade then ends at the last price we have, which is how a real loss shows up.

| Exit rule | Return a year | Meaning | vs hold | Trades | Worst trade | Stops | Targets |
|---|---|---|---|---|---|---|---|
| hold 12 months | +18.5% | +19.7% a trade | +0.0% | 723 | -77% | 0 | 0 |
| stop -30% | +17.2% | +18.4% a trade | -1.3% | 723 | -73% | 87 | 0 |
| trailing stop -25% | +16.9% | +17.9% a trade | -1.6% | 723 | -67% | 170 | 0 |
| stop -20% | +16.8% | +17.8% a trade | -1.7% | 723 | -67% | 167 | 0 |
| exit after 9 months | +15.8% | +16.4% a trade | -2.7% | 723 | -77% | 0 | 0 |
| stop -10% | +15.6% | +16.5% a trade | -2.9% | 723 | -35% | 292 | 0 |
| target +50% | +15.3% | +15.5% a trade | -3.2% | 723 | -77% | 0 | 144 |
| trailing stop -15% | +14.1% | +14.5% a trade | -4.5% | 723 | -40% | 369 | 0 |
| target +30% | +12.6% | +12.7% a trade | -5.9% | 723 | -77% | 0 | 282 |
| exit after 6 months | +11.4% | +11.8% a trade | -7.1% | 723 | -51% | 0 | 0 |
| stop -20% / target +30% | +11.1% | +11.2% a trade | -7.4% | 723 | -67% | 165 | 274 |
| target +20% | +10.3% | +10.4% a trade | -8.2% | 723 | -77% | 0 | 401 |
| exit after 3 months | +3.7% | +3.6% a trade | -14.8% | 723 | -53% | 0 | 0 |
