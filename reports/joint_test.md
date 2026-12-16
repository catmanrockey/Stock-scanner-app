# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 105 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.10**. Of the top ten by training, **5 of 10** stayed
positive out of sample. Median test spread of the ten: -0.2 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| book/market + one-month reversal + cash flow/assets | +4.3 | -4.6 |
| momentum + one-month reversal + gross margin | +4.3 | -2.9 |
| momentum 12-1 + one-month reversal + low net operating assets | +4.2 | +0.5 |
| gross profit/assets + momentum + one-month reversal | +4.2 | -4.8 |
| momentum + one-month reversal + ROIC | +4.2 | -1.0 |
| momentum + one-month reversal + low net operating assets | +4.2 | +0.9 |
| one-month reversal | +4.2 | -6.0 |
| shareholder yield + low PEG + low net operating assets | +4.1 | +4.8 |
| shareholder yield + momentum 12-1 + one-month reversal | +4.1 | +2.5 |
| low PEG + low net operating assets | +4.1 | +6.7 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.11**. Of the top ten by training, **1 of 10** stayed
positive out of sample. Median test spread of the ten: -1.9 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +8.0 | +0.4 |
| Ohlson O + momentum 12-1 + gross margin | +7.9 | -1.3 |
| momentum 12-1 + low net operating assets + gross margin | +7.7 | -1.3 |
| momentum + one-month reversal + gross margin | +7.5 | -2.7 |
| momentum 12-1 + one-month reversal + gross margin | +7.3 | -2.1 |
| momentum 12-1 + gross margin + Altman Z | +7.3 | -1.9 |
| gross profit/assets + momentum 12-1 + gross margin | +7.2 | -2.0 |
| momentum + free cash flow/assets + gross margin | +7.0 | -1.0 |
| gross profit/assets + momentum + one-month reversal | +6.8 | -3.3 |
| low PEG + one-month reversal + MAX lottery | +6.8 | -2.6 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
