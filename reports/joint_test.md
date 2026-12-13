# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 100 tickers appear in both panels).

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.05**. Of the top ten by training, **6 of 10** stayed
positive out of sample. Median test spread of the ten: +0.3 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| book/market + low PEG + one-month reversal | +6.8 | +0.3 |
| low PEG + one-month reversal + low net operating assets | +6.6 | +2.8 |
| earnings yield + low PEG + one-month reversal | +6.1 | -0.8 |
| book/market + shareholder yield + one-month reversal | +5.9 | -1.0 |
| shareholder yield + low PEG + one-month reversal | +5.6 | +3.5 |
| book/market + accruals + gross margin | +5.6 | +0.3 |
| shareholder yield + low PEG + low net operating assets | +5.5 | +5.0 |
| accruals + shareholder yield + one-month reversal | +5.5 | -1.7 |
| low PEG + low volatility + one-month reversal | +5.4 | -2.7 |
| Piotroski + shareholder yield + low PEG | +5.4 | +4.9 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.20**. Of the top ten by training, **2 of 10** stayed
positive out of sample. Median test spread of the ten: -1.7 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + gross margin | +8.4 | -0.3 |
| gross profit/assets + Ohlson O + one-month reversal | +8.0 | -3.3 |
| Ohlson O + one-month reversal + gross margin | +7.9 | -5.1 |
| free cash flow/assets + gross margin | +7.9 | +1.9 |
| book/market + low PEG + one-month reversal | +7.4 | -1.1 |
| gross profit/assets + ROA + gross margin | +7.3 | +1.6 |
| momentum + free cash flow/assets + gross margin | +7.2 | -2.1 |
| Ohlson O + momentum 12-1 + gross margin | +7.2 | -4.1 |
| book/market + one-month reversal | +7.1 | -1.2 |
| momentum 12-1 + gross margin + Altman Z | +7.0 | -5.4 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
