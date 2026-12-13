# Sector-neutral ranking test

Panel: 6,824 rows over 659 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,072 of 6,824 rows have one (3,398 of 3,903 scored rows). 117 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +16.2% | +15.1% | +1.12 pts | 9/16 | +2.4 pts | -0.1 pts |
| Inside each sector, union of winners | +16.4% | +15.1% | +1.28 pts | 11/16 | +0.6 pts | +1.9 pts |
| Sector percentile, same size | +15.8% | +15.1% | +0.74 pts | 9/16 | +0.4 pts | +1.0 pts |

**Result: ranking inside sectors wins by 0.16 points a year.** The best sector line is the union of sector winners at +1.28 points, against +1.12 for the whole index.

Whole index: +1.12 points, 9 of 16 years. Union of sector winners: +1.28 points, 11 of 16 years. Sector percentile at the same size: +0.74 points, 9 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +48.2% | +41.2% | +41.6% | 20 |
| 2011 | +8.7% | -0.8% | +1.6% | 29 |
| 2012 | +28.9% | +27.2% | +28.9% | 31 |
| 2013 | +24.7% | +28.2% | +19.3% | 35 |
| 2014 | +8.0% | +10.0% | +8.4% | 37 |
| 2015 | -1.9% | +2.3% | +2.8% | 38 |
| 2016 | +20.0% | +18.5% | +24.3% | 39 |
| 2017 | +24.8% | +14.8% | +18.8% | 41 |
| 2018 | -1.5% | +9.1% | +1.8% | 43 |
| 2019 | -3.8% | +0.3% | +1.3% | 45 |
| 2020 | +66.9% | +51.1% | +55.6% | 51 |
| 2021 | -6.6% | -9.2% | -1.7% | 50 |
| 2022 | +11.5% | +16.7% | +15.1% | 50 |
| 2023 | +13.8% | +11.2% | +13.3% | 50 |
| 2024 | +8.0% | +11.4% | +10.9% | 54 |
| 2025 | +32.7% | +24.9% | +35.9% | 54 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

