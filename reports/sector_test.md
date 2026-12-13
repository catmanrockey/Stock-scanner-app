# Sector-neutral ranking test

Panel: 6,766 rows over 650 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,081 of 6,766 rows have one (3,463 of 3,937 scored rows). 111 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.9% | +15.4% | +0.52 pts | 9/16 | +1.2 pts | -0.1 pts |
| Inside each sector, union of winners | +16.2% | +15.4% | +0.85 pts | 11/16 | +0.1 pts | +1.6 pts |
| Sector percentile, same size | +15.8% | +15.4% | +0.45 pts | 8/16 | +0.0 pts | +0.8 pts |

**Result: ranking inside sectors wins by 0.32 points a year.** The best sector line is the union of sector winners at +0.85 points, against +0.52 for the whole index.

Whole index: +0.52 points, 9 of 16 years. Union of sector winners: +0.85 points, 11 of 16 years. Sector percentile at the same size: +0.45 points, 8 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +41.6% | +39.7% | +40.4% | 23 |
| 2011 | +7.2% | -0.6% | +3.1% | 31 |
| 2012 | +28.7% | +26.8% | +27.0% | 34 |
| 2013 | +24.9% | +28.5% | +23.7% | 36 |
| 2014 | +8.0% | +10.1% | +8.8% | 35 |
| 2015 | -1.6% | +3.2% | +1.2% | 37 |
| 2016 | +19.3% | +18.9% | +21.7% | 39 |
| 2017 | +23.4% | +15.2% | +15.8% | 45 |
| 2018 | -1.8% | +9.6% | +4.7% | 47 |
| 2019 | -1.9% | +1.0% | +2.4% | 47 |
| 2020 | +65.5% | +50.6% | +51.7% | 51 |
| 2021 | -6.9% | -9.1% | +0.2% | 50 |
| 2022 | +12.5% | +16.6% | +15.6% | 51 |
| 2023 | +16.1% | +11.9% | +13.9% | 52 |
| 2024 | +6.9% | +12.1% | +12.9% | 52 |
| 2025 | +33.6% | +26.2% | +29.1% | 52 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

