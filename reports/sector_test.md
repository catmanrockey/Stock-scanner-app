# Sector-neutral ranking test

Panel: 6,772 rows over 663 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
The whole-index and sector-percentile runs hold the best fifth for one year, equal weight, no costs, no cash. The union-of-winners run holds the best fifth of each sector with at least five scored names, so its basket can be a different size.
Sectors from data/sectors.csv: 6,026 of 6,772 rows have one (3,071 of 3,558 scored rows). 119 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.5% | +15.2% | +0.21 pts | 7/16 | +1.0 pts | -0.6 pts |
| Inside each sector, union of winners | +15.8% | +15.2% | +0.55 pts | 8/16 | +0.0 pts | +1.0 pts |
| Sector percentile, same size | +15.7% | +15.2% | +0.44 pts | 8/16 | +0.2 pts | +0.7 pts |

**Result: ranking inside sectors wins by 0.35 points a year.** The best sector line is the union of sector winners at +0.55 points, against +0.21 for the whole index.

Whole index: +0.21 points, 7 of 16 years. Union of sector winners: +0.55 points, 8 of 16 years. Sector percentile at the same size: +0.44 points, 8 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +40.0% | +37.6% | +37.2% | 14 |
| 2011 | +9.4% | -0.0% | +1.4% | 23 |
| 2012 | +28.8% | +28.8% | +25.8% | 26 |
| 2013 | +21.8% | +28.9% | +22.8% | 31 |
| 2014 | +7.2% | +9.6% | +9.8% | 32 |
| 2015 | -2.9% | +2.9% | +1.1% | 34 |
| 2016 | +22.1% | +18.8% | +22.3% | 35 |
| 2017 | +22.3% | +13.6% | +19.6% | 38 |
| 2018 | -0.4% | +10.3% | -0.2% | 40 |
| 2019 | -1.4% | +1.2% | +6.3% | 40 |
| 2020 | +62.4% | +48.7% | +54.8% | 46 |
| 2021 | -6.0% | -8.5% | -1.7% | 47 |
| 2022 | +15.0% | +16.8% | +16.4% | 46 |
| 2023 | +14.2% | +11.4% | +11.2% | 49 |
| 2024 | +9.3% | +11.9% | +8.3% | 50 |
| 2025 | +24.0% | +25.9% | +32.5% | 51 |

## Note

The union-of-winners run can hold a different number of names than the
whole-index run when sectors are thin, so it can be more concentrated or more
spread out. The sector percentile run keeps the whole-index basket size.
Compare the spread, not the raw return.

