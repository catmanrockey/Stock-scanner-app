# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 109 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.10**. Of the top ten by training, **1 of 10** stayed
positive out of sample. Median test spread of the ten: -2.3 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + Altman Z | +5.1 | -3.6 |
| book/market + one-month reversal + cash flow/assets | +4.6 | -6.1 |
| book/market + one-month reversal + gross margin | +4.5 | -8.5 |
| gross profit/assets + low PEG + low asset growth | +4.2 | -0.4 |
| ROA + one-month reversal + low net operating assets | +4.1 | +0.6 |
| one-month reversal | +4.1 | -6.0 |
| App four-signal mix | +4.0 | -1.1 |
| low PEG + low volatility + one-month reversal | +4.0 | -2.8 |
| one-month reversal + low net operating assets + cash flow/assets | +4.0 | -0.6 |
| one-month reversal + low net operating assets + free cash flow/assets | +4.0 | -1.9 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.08**. Of the top ten by training, **2 of 10** stayed
positive out of sample. Median test spread of the ten: -2.1 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| momentum 12-1 + low net operating assets + gross margin | +7.9 | -2.1 |
| Ohlson O + momentum 12-1 + gross margin | +7.6 | -1.7 |
| momentum 12-1 + MAX lottery + gross margin | +7.6 | -2.3 |
| momentum 12-1 + one-month reversal + gross margin | +7.5 | -2.5 |
| momentum + MAX lottery + gross margin | +7.3 | -2.1 |
| momentum + gross margin + Altman Z | +7.0 | -2.9 |
| Ohlson O + one-month reversal + gross margin | +7.0 | -1.7 |
| free cash flow/assets + gross margin | +6.9 | +1.6 |
| gross margin + Altman Z | +6.9 | +1.1 |
| gross profit/assets + momentum 12-1 + gross margin | +6.8 | -2.6 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
