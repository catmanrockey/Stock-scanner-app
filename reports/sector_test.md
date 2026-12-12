# Sector-neutral ranking test

Panel: 4,553 rows over 488 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 4,430 of 4,553 rows have one (789 of 813 scored rows). 16 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average member | Spread | Years beaten | 2010-17 | 2018-25 |
|---|---|---|---|---|---|---|
| Across the whole index | +20.7% | +17.6% | +3.2% | 9/16 | +1.2% | +5.0% |
| Inside each sector, union of winners | +14.9% | +17.6% | -2.7% | 8/16 | -4.8% | -0.6% |
| Sector percentile, same size | +13.5% | +18.6% | -5.2% | 7/15 | -6.0% | -4.5% |

**Result: ranking across the whole index wins by 5.8 points a year.**

Whole index: +3.2 points, 9 of 16 years. Union of sector winners: -2.7 points, 8 of 16 years. Sector percentile at the same size: -5.2 points, 7 of 15 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +41.2% | +44.7% | +21.3% | 1 |
| 2011 | +3.2% | +3.9% | -16.9% | 3 |
| 2012 | +16.3% | +27.4% | +11.4% | 4 |
| 2013 | +7.3% | +25.8% | +14.3% | 3 |
| 2014 | +21.2% | +14.9% | +9.1% | 6 |
| 2015 | +11.9% | +6.2% | +12.6% | 5 |
| 2016 | +44.5% | +24.5% | +45.9% | 6 |
| 2017 | +29.1% | +15.7% | +32.8% | 7 |
| 2018 | -2.9% | +3.8% | +3.9% | 9 |
| 2019 | +10.5% | +5.4% | +15.6% | 9 |
| 2020 | +47.8% | +57.0% | +38.7% | 10 |
| 2021 | -4.9% | -13.1% | -7.6% | 11 |
| 2022 | +35.7% | +20.9% | +36.5% | 10 |
| 2023 | +36.9% | +14.1% | +49.3% | 11 |
| 2024 | -1.2% | +9.5% | +2.8% | 12 |
| 2025 | +60.0% | +39.6% | -6.5% | 14 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

