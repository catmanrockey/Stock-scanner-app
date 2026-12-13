# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 110 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.21**. Of the top ten by training, **3 of 10** stayed
positive out of sample. Median test spread of the ten: -3.1 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| momentum + one-month reversal + gross margin | +5.0 | -2.9 |
| book/market + one-month reversal + gross margin | +4.7 | -7.3 |
| shareholder yield + momentum 12-1 + one-month reversal | +4.7 | +2.5 |
| book/market + one-month reversal + cash flow/assets | +4.6 | -4.5 |
| momentum 12-1 + one-month reversal + gross margin | +4.5 | -3.4 |
| gross profit/assets + momentum 12-1 + one-month reversal | +4.3 | -4.2 |
| low PEG + one-month reversal + gross margin | +4.2 | -6.5 |
| shareholder yield + momentum 12-1 + gross margin | +4.1 | +0.5 |
| App four-signal mix | +4.0 | -0.1 |
| shareholder yield + low PEG + one-month reversal | +4.0 | +3.3 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.06**. Of the top ten by training, **2 of 10** stayed
positive out of sample. Median test spread of the ten: -1.2 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +9.3 | +0.5 |
| Ohlson O + one-month reversal + gross margin | +8.3 | -1.4 |
| free cash flow/assets + gross margin | +8.2 | +1.6 |
| Ohlson O + momentum 12-1 + gross margin | +7.4 | -1.2 |
| momentum 12-1 + one-month reversal + gross margin | +7.4 | -2.3 |
| book/market + one-month reversal + ROIC | +7.4 | -2.2 |
| gross profit/assets + Ohlson O + one-month reversal | +7.3 | -1.3 |
| momentum 12-1 + MAX lottery + gross margin | +7.3 | -1.7 |
| momentum + free cash flow/assets + gross margin | +7.3 | -1.0 |
| book/market + gross margin + Altman Z | +7.2 | -0.1 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
