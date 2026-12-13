# Sector-neutral ranking test

Panel: 4,714 rows over 518 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 4,442 of 4,714 rows have one (2,470 of 2,683 scored rows). 46 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average member | Spread | Years beaten | 2010-17 | 2018-25 |
|---|---|---|---|---|---|---|
| Across the whole index | +16.0% | +15.9% | +0.1% | 8/16 | +0.8% | -0.5% |
| Inside each sector, union of winners | +16.8% | +15.9% | +0.9% | 8/16 | +0.2% | +1.5% |
| Sector percentile, same size | +16.4% | +16.4% | -0.0% | 8/16 | -0.5% | +0.5% |

**Result: ranking inside sectors wins by 0.7 points a year.**

Whole index: +0.1 points, 8 of 16 years. Union of sector winners: +0.9 points, 8 of 16 years. Sector percentile at the same size: -0.0 points, 8 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +39.2% | +42.3% | +38.2% | 12 |
| 2011 | +10.8% | +1.4% | +8.7% | 21 |
| 2012 | +24.3% | +26.1% | +18.8% | 23 |
| 2013 | +19.9% | +27.4% | +21.7% | 26 |
| 2014 | +11.4% | +11.4% | +10.3% | 27 |
| 2015 | -0.3% | +3.4% | +4.1% | 28 |
| 2016 | +25.0% | +22.2% | +28.8% | 26 |
| 2017 | +25.1% | +16.0% | +19.5% | 31 |
| 2018 | +0.9% | +8.8% | +3.5% | 31 |
| 2019 | -0.1% | +1.1% | +11.6% | 31 |
| 2020 | +50.6% | +49.8% | +49.1% | 35 |
| 2021 | -2.8% | -7.8% | -0.0% | 33 |
| 2022 | +18.8% | +18.3% | +23.6% | 33 |
| 2023 | +23.6% | +10.7% | +24.2% | 32 |
| 2024 | +8.5% | +9.8% | +5.9% | 34 |
| 2025 | +14.8% | +28.3% | +11.1% | 37 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

