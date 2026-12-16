# Sector-neutral ranking test

Panel: 6,824 rows over 664 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
The whole-index and sector-percentile runs hold the best fifth for one year, equal weight, no costs, no cash. The union-of-winners run holds the best fifth of each sector with at least five scored names, so its basket can be a different size.
Sectors from data/sectors.csv: 6,078 of 6,824 rows have one (3,093 of 3,570 scored rows). 120 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.8% | +15.3% | +0.52 pts | 8/16 | -0.1 pts | +1.2 pts |
| Inside each sector, union of winners | +15.8% | +15.3% | +0.54 pts | 7/16 | -0.6 pts | +1.7 pts |
| Sector percentile, same size | +16.1% | +15.3% | +0.77 pts | 9/16 | +0.1 pts | +1.4 pts |

**Result: ranking inside sectors wins by 0.26 points a year.** The best sector line is the sector percentile run at +0.77 points, against +0.52 for the whole index.

Whole index: +0.52 points, 8 of 16 years. Union of sector winners: +0.54 points, 7 of 16 years. Sector percentile at the same size: +0.77 points, 9 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +36.8% | +37.6% | +33.7% | 13 |
| 2011 | +7.4% | +0.2% | -2.2% | 23 |
| 2012 | +30.8% | +28.4% | +27.3% | 27 |
| 2013 | +22.3% | +28.6% | +21.2% | 31 |
| 2014 | +4.3% | +9.7% | +8.8% | 33 |
| 2015 | -4.1% | +3.4% | +1.2% | 35 |
| 2016 | +20.6% | +18.7% | +25.1% | 35 |
| 2017 | +21.9% | +13.6% | +20.2% | 38 |
| 2018 | +3.0% | +10.4% | +3.8% | 40 |
| 2019 | +2.8% | +1.3% | +6.0% | 41 |
| 2020 | +58.4% | +48.6% | +51.0% | 46 |
| 2021 | -8.3% | -8.3% | -1.5% | 47 |
| 2022 | +14.2% | +16.6% | +15.1% | 47 |
| 2023 | +15.2% | +11.4% | +14.8% | 49 |
| 2024 | +9.9% | +11.9% | +9.4% | 50 |
| 2025 | +35.9% | +25.8% | +32.5% | 51 |

## Note

The union-of-winners run can hold a different number of names than the
whole-index run when sectors are thin, so it can be more concentrated or more
spread out. The sector percentile run keeps the whole-index basket size.
Compare the spread, not the raw return.

