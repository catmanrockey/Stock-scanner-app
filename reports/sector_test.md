# Sector-neutral ranking test

Panel: 6,741 rows over 659 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 6,014 of 6,741 rows have one (3,069 of 3,527 scored rows). 119 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +15.9% | +15.4% | +0.52 pts | 9/16 | -0.0 pts | +1.1 pts |
| Inside each sector, union of winners | +15.9% | +15.4% | +0.51 pts | 7/16 | -0.7 pts | +1.7 pts |
| Sector percentile, same size | +16.2% | +15.4% | +0.77 pts | 8/16 | +0.0 pts | +1.5 pts |

**Result: ranking inside sectors wins by 0.25 points a year.** The best sector line is the sector percentile run at +0.77 points, against +0.52 for the whole index.

Whole index: +0.52 points, 9 of 16 years. Union of sector winners: +0.51 points, 7 of 16 years. Sector percentile at the same size: +0.77 points, 8 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +37.8% | +37.9% | +33.7% | 13 |
| 2011 | +7.7% | -0.0% | -2.2% | 23 |
| 2012 | +30.5% | +28.5% | +27.3% | 27 |
| 2013 | +22.3% | +28.6% | +21.5% | 31 |
| 2014 | +4.3% | +9.8% | +8.8% | 33 |
| 2015 | -4.7% | +3.0% | +0.8% | 34 |
| 2016 | +20.6% | +19.1% | +25.1% | 35 |
| 2017 | +22.7% | +13.8% | +20.2% | 38 |
| 2018 | +2.1% | +10.4% | +3.8% | 40 |
| 2019 | +4.0% | +1.7% | +6.0% | 41 |
| 2020 | +58.3% | +48.8% | +51.0% | 46 |
| 2021 | -8.1% | -8.4% | -1.5% | 47 |
| 2022 | +14.3% | +16.7% | +15.1% | 47 |
| 2023 | +15.2% | +11.8% | +15.6% | 48 |
| 2024 | +9.3% | +12.1% | +9.5% | 49 |
| 2025 | +37.0% | +26.3% | +33.3% | 50 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

