# Sector-neutral ranking test

Panel: 6,809 rows over 659 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,045 of 6,809 rows have one (3,398 of 3,913 scored rows). 117 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +16.1% | +15.1% | +1.02 pts | 9/16 | +2.3 pts | -0.2 pts |
| Inside each sector, union of winners | +16.2% | +15.1% | +1.12 pts | 10/16 | +0.5 pts | +1.7 pts |
| Sector percentile, same size | +16.1% | +15.1% | +0.96 pts | 10/16 | +1.0 pts | +0.9 pts |

**Result: ranking inside sectors wins by 0.11 points a year.** The best sector line is the union of sector winners at +1.12 points, against +1.02 for the whole index.

Whole index: +1.02 points, 9 of 16 years. Union of sector winners: +1.12 points, 10 of 16 years. Sector percentile at the same size: +0.96 points, 10 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +48.2% | +41.7% | +41.6% | 20 |
| 2011 | +8.2% | -0.6% | +1.6% | 29 |
| 2012 | +30.1% | +27.4% | +28.9% | 31 |
| 2013 | +23.8% | +28.4% | +19.3% | 35 |
| 2014 | +8.0% | +9.8% | +8.4% | 37 |
| 2015 | -2.9% | +2.1% | +2.8% | 38 |
| 2016 | +20.1% | +18.4% | +23.8% | 39 |
| 2017 | +25.6% | +14.8% | +18.8% | 41 |
| 2018 | -1.5% | +9.2% | +1.8% | 43 |
| 2019 | -3.8% | +0.0% | +1.0% | 45 |
| 2020 | +66.9% | +51.1% | +53.7% | 51 |
| 2021 | -6.6% | -9.2% | -1.7% | 50 |
| 2022 | +11.0% | +16.7% | +15.1% | 50 |
| 2023 | +13.8% | +11.2% | +13.3% | 50 |
| 2024 | +8.0% | +11.4% | +10.9% | 54 |
| 2025 | +32.7% | +24.9% | +35.9% | 54 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

