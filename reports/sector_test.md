# Sector-neutral ranking test

Panel: 4,553 rows over 488 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 4,430 of 4,553 rows have one (2,467 of 2,572 scored rows). 16 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average member | Spread | Years beaten | 2010-17 | 2018-25 |
|---|---|---|---|---|---|---|
| Across the whole index | +16.2% | +16.1% | +0.1% | 7/16 | +0.9% | -0.6% |
| Inside each sector, union of winners | +16.7% | +16.1% | +0.6% | 8/16 | -0.4% | +1.6% |
| Sector percentile, same size | +16.3% | +16.3% | -0.0% | 8/16 | -0.6% | +0.6% |

**Result: ranking inside sectors wins by 0.5 points a year.**

Whole index: +0.1 points, 7 of 16 years. Union of sector winners: +0.6 points, 8 of 16 years. Sector percentile at the same size: -0.0 points, 8 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +40.2% | +42.2% | +38.2% | 12 |
| 2011 | +12.1% | +2.2% | +8.8% | 21 |
| 2012 | +24.1% | +27.1% | +18.8% | 23 |
| 2013 | +19.5% | +28.0% | +21.7% | 26 |
| 2014 | +12.0% | +11.3% | +10.3% | 27 |
| 2015 | -0.1% | +3.8% | +4.1% | 28 |
| 2016 | +27.0% | +22.5% | +27.2% | 27 |
| 2017 | +25.1% | +16.3% | +19.5% | 31 |
| 2018 | +1.2% | +8.0% | +4.3% | 31 |
| 2019 | -1.4% | +1.4% | +11.6% | 31 |
| 2020 | +48.4% | +49.3% | +49.1% | 35 |
| 2021 | -2.5% | -7.9% | -0.0% | 33 |
| 2022 | +20.1% | +18.4% | +23.6% | 33 |
| 2023 | +23.7% | +11.0% | +24.2% | 32 |
| 2024 | +8.7% | +10.0% | +5.9% | 34 |
| 2025 | +14.8% | +28.2% | +11.1% | 37 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

