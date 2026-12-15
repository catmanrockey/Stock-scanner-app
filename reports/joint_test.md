# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 107 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.12**. Of the top ten by training, **6 of 10** stayed
positive out of sample. Median test spread of the ten: +0.7 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| shareholder yield + low PEG + low net operating assets | +5.3 | +4.8 |
| earnings yield + low PEG + one-month reversal | +5.1 | -1.6 |
| book/market + one-month reversal + cash flow/assets | +4.6 | -4.6 |
| shareholder yield + low PEG + one-month reversal | +4.5 | +3.2 |
| momentum + one-month reversal + low net operating assets | +4.4 | +0.9 |
| shareholder yield + one-month reversal + low net operating assets | +4.3 | +3.1 |
| low PEG + one-month reversal + ROIC | +4.3 | +1.1 |
| book/market + earnings yield + one-month reversal | +4.2 | -4.2 |
| book/market + one-month reversal + gross margin | +4.1 | -7.3 |
| momentum 12-1 + one-month reversal + low net operating assets | +4.0 | +0.5 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.17**. Of the top ten by training, **1 of 10** stayed
positive out of sample. Median test spread of the ten: -2.2 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +8.0 | +0.0 |
| Ohlson O + momentum 12-1 + gross margin | +7.9 | -1.6 |
| momentum 12-1 + low net operating assets + gross margin | +7.7 | -1.7 |
| momentum + one-month reversal + gross margin | +7.5 | -3.3 |
| momentum 12-1 + one-month reversal + gross margin | +7.3 | -2.8 |
| momentum 12-1 + gross margin + Altman Z | +7.3 | -1.9 |
| gross profit/assets + momentum 12-1 + gross margin | +7.2 | -2.6 |
| momentum + free cash flow/assets + gross margin | +7.0 | -1.3 |
| gross profit/assets + momentum + one-month reversal | +6.8 | -3.9 |
| low PEG + one-month reversal + MAX lottery | +6.8 | -2.5 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
