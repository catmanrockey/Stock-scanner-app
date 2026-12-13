# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 102 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.06**. Of the top ten by training, **4 of 10** stayed
positive out of sample. Median test spread of the ten: -0.8 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + low net operating assets | +7.0 | +2.7 |
| book/market + low PEG + one-month reversal | +6.9 | +0.3 |
| earnings yield + low PEG + one-month reversal | +6.2 | -0.6 |
| book/market + shareholder yield + one-month reversal | +5.9 | -1.0 |
| shareholder yield + low PEG + one-month reversal | +5.9 | +3.3 |
| shareholder yield + low PEG + low net operating assets | +5.8 | +5.0 |
| accruals + shareholder yield + one-month reversal | +5.6 | -1.6 |
| Piotroski + low PEG + one-month reversal | +5.6 | -1.9 |
| book/market + one-month reversal + free cash flow/assets | +5.5 | -5.3 |
| low PEG + one-month reversal + MAX lottery | +5.5 | -4.1 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.23**. Of the top ten by training, **1 of 10** stayed
positive out of sample. Median test spread of the ten: -2.8 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +9.3 | -0.2 |
| Ohlson O + one-month reversal + gross margin | +8.3 | -5.2 |
| free cash flow/assets + gross margin | +8.2 | +2.1 |
| Ohlson O + momentum 12-1 + gross margin | +7.4 | -4.4 |
| momentum 12-1 + one-month reversal + gross margin | +7.4 | -5.5 |
| book/market + one-month reversal + ROIC | +7.4 | -0.1 |
| gross profit/assets + Ohlson O + one-month reversal | +7.3 | -3.4 |
| momentum 12-1 + MAX lottery + gross margin | +7.3 | -4.3 |
| momentum + free cash flow/assets + gross margin | +7.3 | -2.3 |
| book/market + gross margin + Altman Z | +7.2 | -1.8 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
