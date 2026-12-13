# Sector-neutral ranking test

Panel: 6,844 rows over 655 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,108 of 6,844 rows have one (3,484 of 3,987 scored rows). 114 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.1% | +15.1% | +0.06 pts | 8/16 | +1.3 pts | -1.1 pts |
| Inside each sector, union of winners | +16.8% | +15.1% | +1.73 pts | 11/16 | +0.8 pts | +2.6 pts |
| Sector percentile, same size | +16.1% | +15.1% | +1.03 pts | 11/16 | +0.8 pts | +1.3 pts |

**Result: ranking inside sectors wins by 1.67 points a year.** The best sector line is the union of sector winners at +1.73 points, against +0.06 for the whole index.

Whole index: +0.06 points, 8 of 16 years. Union of sector winners: +1.73 points, 11 of 16 years. Sector percentile at the same size: +1.03 points, 11 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +44.6% | +40.8% | +44.7% | 22 |
| 2011 | +6.9% | -0.7% | +2.6% | 31 |
| 2012 | +28.7% | +27.0% | +27.0% | 34 |
| 2013 | +24.8% | +28.2% | +23.7% | 36 |
| 2014 | +8.0% | +9.7% | +7.8% | 37 |
| 2015 | -2.6% | +2.3% | +1.2% | 37 |
| 2016 | +18.3% | +18.3% | +24.6% | 40 |
| 2017 | +23.0% | +15.0% | +15.8% | 45 |
| 2018 | -1.8% | +9.3% | +4.8% | 47 |
| 2019 | -5.3% | +0.5% | +0.6% | 47 |
| 2020 | +67.5% | +51.4% | +56.4% | 51 |
| 2021 | -5.8% | -9.3% | +0.2% | 50 |
| 2022 | +11.1% | +16.4% | +15.6% | 51 |
| 2023 | +12.8% | +11.0% | +11.9% | 52 |
| 2024 | +6.6% | +11.4% | +12.6% | 53 |
| 2025 | +27.9% | +25.0% | +35.5% | 53 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

