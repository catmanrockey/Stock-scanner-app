# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 141 tickers appear in both panels).

The forward table is saved as reports/joint_test.csv and the reverse table as
reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid
minus the all-in mix, which has no family of its own to correct against.

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.06**. Of the top 10 by training, **6 of 10** stayed positive out of sample. Median test spread of those: +0.5 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +6.8 | -4.9 |
| gross profit/assets + low PEG + low asset growth | +6.7 | +1.1 |
| low PEG + low volatility + one-month reversal | +5.4 | -1.3 |
| one-month reversal + low asset growth + low share issuance | +5.1 | +3.8 |
| shareholder yield + low PEG + one-month reversal | +4.8 | +0.9 |
| low PEG + one-month reversal + ROIC | +4.7 | +0.1 |
| momentum + one-month reversal + gross margin | +4.6 | -7.6 |
| one-month reversal + low net operating assets + low share issuance | +4.6 | +5.2 |
| low PEG + gross margin + Altman Z | +4.5 | -0.3 |
| low PEG + one-month reversal + low share issuance | +4.5 | +2.5 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.08**. Of the top 10 by training, **1 of 10** stayed positive out of sample. Median test spread of those: -1.6 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| Ohlson O + momentum 12-1 + gross margin | +7.4 | -1.5 |
| one-month reversal + gross margin + Altman Z | +7.2 | -1.2 |
| momentum 12-1 + gross margin + Altman Z | +6.8 | -1.7 |
| gross profit/assets + momentum 12-1 + one-month reversal | +6.7 | -3.7 |
| Ohlson O + one-month reversal + gross margin | +6.6 | -1.7 |
| momentum + one-month reversal + free cash flow/assets | +6.3 | -2.7 |
| momentum + one-month reversal + Altman Z | +6.3 | -1.1 |
| low PEG + one-month reversal + gross margin | +6.2 | +1.3 |
| momentum + one-month reversal + low net operating assets | +6.0 | -0.8 |
| momentum + gross margin + Altman Z | +6.0 | -2.2 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
