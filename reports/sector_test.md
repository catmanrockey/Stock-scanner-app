# Sector-neutral ranking test

Panel: 6,880 rows over 669 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,081 of 6,880 rows have one (3,463 of 4,016 scored rows). 130 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.5% | +15.3% | +0.26 pts | 9/16 | +0.9 pts | -0.3 pts |
| Inside each sector, union of winners | +16.3% | +15.3% | +0.98 pts | 11/16 | +0.1 pts | +1.9 pts |
| Sector percentile, same size | +15.9% | +15.3% | +0.61 pts | 10/16 | +0.1 pts | +1.1 pts |

**Result: ranking inside sectors wins by 0.73 points a year.** The best sector line is the union of sector winners at +0.98 points, against +0.26 for the whole index.

Whole index: +0.26 points, 9 of 16 years. Union of sector winners: +0.98 points, 11 of 16 years. Sector percentile at the same size: +0.61 points, 10 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +40.6% | +39.8% | +40.4% | 23 |
| 2011 | +8.5% | -0.1% | +3.1% | 31 |
| 2012 | +28.6% | +26.8% | +27.0% | 34 |
| 2013 | +25.2% | +28.6% | +23.7% | 36 |
| 2014 | +8.0% | +10.0% | +8.8% | 35 |
| 2015 | -3.1% | +2.9% | +1.2% | 37 |
| 2016 | +18.8% | +18.7% | +21.7% | 39 |
| 2017 | +22.1% | +14.9% | +15.8% | 45 |
| 2018 | -3.2% | +9.1% | +4.7% | 47 |
| 2019 | -4.3% | +0.6% | +2.4% | 47 |
| 2020 | +67.4% | +51.0% | +53.6% | 51 |
| 2021 | -5.8% | -9.2% | +0.2% | 50 |
| 2022 | +12.2% | +16.5% | +15.6% | 51 |
| 2023 | +15.7% | +11.5% | +13.6% | 52 |
| 2024 | +6.9% | +12.1% | +12.9% | 52 |
| 2025 | +33.6% | +26.2% | +29.1% | 52 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

