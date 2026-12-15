# Sector-neutral ranking test

Panel: 6,840 rows over 666 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,081 of 6,840 rows have one (3,180 of 3,653 scored rows). 127 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.4% | +15.3% | +0.05 pts | 7/16 | +0.3 pts | -0.2 pts |
| Inside each sector, union of winners | +15.7% | +15.3% | +0.35 pts | 9/16 | -0.8 pts | +1.5 pts |
| Sector percentile, same size | +15.2% | +15.3% | -0.09 pts | 7/16 | -0.8 pts | +0.6 pts |

**Result: ranking inside sectors wins by 0.30 points a year.** The best sector line is the union of sector winners at +0.35 points, against +0.05 for the whole index.

Whole index: +0.05 points, 7 of 16 years. Union of sector winners: +0.35 points, 9 of 16 years. Sector percentile at the same size: -0.09 points, 7 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +36.2% | +37.6% | +31.8% | 20 |
| 2011 | +6.2% | -0.6% | +0.4% | 26 |
| 2012 | +30.7% | +28.2% | +25.3% | 31 |
| 2013 | +23.3% | +29.1% | +22.8% | 33 |
| 2014 | +5.5% | +9.3% | +8.2% | 33 |
| 2015 | -3.3% | +3.2% | +0.8% | 34 |
| 2016 | +19.5% | +18.7% | +26.7% | 36 |
| 2017 | +24.1% | +14.3% | +16.3% | 42 |
| 2018 | -0.5% | +10.2% | +3.4% | 43 |
| 2019 | -0.2% | +0.9% | +2.5% | 43 |
| 2020 | +69.5% | +49.4% | +51.3% | 46 |
| 2021 | -9.2% | -8.5% | +0.3% | 48 |
| 2022 | +12.1% | +16.5% | +16.6% | 47 |
| 2023 | +15.1% | +11.7% | +15.1% | 48 |
| 2024 | +10.6% | +12.7% | +12.1% | 50 |
| 2025 | +28.1% | +26.8% | +29.4% | 50 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

