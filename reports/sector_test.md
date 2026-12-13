# Sector-neutral ranking test

Panel: 4,700 rows over 518 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 4,425 of 4,700 rows have one (2,458 of 2,669 scored rows). 49 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +17.0% | +15.8% | +1.11 pts | 7/16 | +0.6 pts | +1.6 pts |
| Inside each sector, union of winners | +16.7% | +15.8% | +0.89 pts | 8/16 | +0.3 pts | +1.5 pts |
| Sector percentile, same size | +16.7% | +15.8% | +0.89 pts | 7/16 | +1.1 pts | +0.7 pts |

**Result: ranking across the whole index wins by 0.22 points a year.** The best sector line is the union of sector winners at +0.89 points, against +1.11 for the whole index.

Whole index: +1.11 points, 7 of 16 years. Union of sector winners: +0.89 points, 8 of 16 years. Sector percentile at the same size: +0.89 points, 7 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +39.2% | +42.3% | +38.2% | 12 |
| 2011 | +10.8% | +1.2% | +8.7% | 21 |
| 2012 | +24.6% | +26.4% | +18.8% | 23 |
| 2013 | +19.9% | +27.3% | +21.7% | 26 |
| 2014 | +10.6% | +11.1% | +10.3% | 27 |
| 2015 | -1.3% | +3.3% | +4.1% | 28 |
| 2016 | +25.0% | +22.2% | +28.8% | 26 |
| 2017 | +25.1% | +15.9% | +19.5% | 31 |
| 2018 | +0.2% | +8.8% | +4.3% | 30 |
| 2019 | -0.1% | +1.1% | +11.6% | 31 |
| 2020 | +48.8% | +50.1% | +49.1% | 35 |
| 2021 | -2.9% | -8.3% | -1.2% | 33 |
| 2022 | +19.0% | +18.2% | +23.6% | 33 |
| 2023 | +23.6% | +10.7% | +24.2% | 32 |
| 2024 | +8.3% | +9.8% | +5.9% | 34 |
| 2025 | +35.4% | +28.4% | +11.1% | 37 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

