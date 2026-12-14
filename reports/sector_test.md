# Sector-neutral ranking test

Panel: 6,776 rows over 669 names, 2010-2025.
Signals: book/market, earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O (equal weight).
Best fifth held one year, equal weight, no costs, no cash.
Sectors from data/sectors.csv: 5,983 of 6,776 rows have one (3,392 of 3,930 scored rows). 129 names have none.
A sector enters only with at least 5 scored names.

| Ranking | Held a year | Average scored member | Spread | Years beaten | 2010-2017 | 2018-2025 |
|---|---|---|---|---|---|---|
| Across the whole index | +14.6% | +15.4% | -0.76 pts | 7/16 | +0.7 pts | -2.2 pts |
| Inside each sector, union of winners | +15.4% | +15.4% | +0.08 pts | 8/16 | -0.9 pts | +1.0 pts |
| Sector percentile, same size | +15.4% | +15.4% | +0.00 pts | 7/16 | -0.4 pts | +0.3 pts |

**Result: ranking inside sectors wins by 0.84 points a year.** The best sector line is the union of sector winners at +0.08 points, against -0.76 for the whole index.

Whole index: -0.76 points, 7 of 16 years. Union of sector winners: +0.08 points, 8 of 16 years. Sector percentile at the same size: +0.00 points, 7 of 16 years.

## Year by year

| Year | Whole-index pick | Member | Sector pick | Picks |
|---|---|---|---|---|
| 2010 | +44.7% | +40.5% | +39.3% | 19 |
| 2011 | +8.0% | -0.1% | -0.1% | 29 |
| 2012 | +28.6% | +26.7% | +26.5% | 34 |
| 2013 | +24.3% | +28.6% | +21.7% | 35 |
| 2014 | +8.3% | +10.1% | +8.6% | 35 |
| 2015 | -5.0% | +3.6% | +0.5% | 35 |
| 2016 | +18.4% | +18.6% | +22.0% | 39 |
| 2017 | +22.6% | +15.0% | +17.3% | 43 |
| 2018 | -2.6% | +9.3% | +3.2% | 47 |
| 2019 | -3.2% | +0.8% | +4.1% | 46 |
| 2020 | +58.8% | +50.5% | +51.1% | 49 |
| 2021 | -5.8% | -9.1% | +3.8% | 49 |
| 2022 | +12.0% | +16.5% | +15.2% | 50 |
| 2023 | +13.9% | +11.6% | +13.3% | 50 |
| 2024 | +7.7% | +11.9% | +12.5% | 52 |
| 2025 | +22.3% | +26.0% | +19.8% | 52 |

## Note

A sector run holds fewer names when a sector is thin, so it is a little more
concentrated than the whole-index run. Compare the spread, not the raw return.

