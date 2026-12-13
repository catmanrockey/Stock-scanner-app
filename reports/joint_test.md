# Choose on one sample, judge on another

The split is 2017. The choice never sees a year after it, and the test names are
not the names the choice was made on (only 88 tickers appear in both panels).

### Choose on the S&P 500 to 2017, test on mid-caps 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **+0.02**. Of the top ten by training, **4 of 10** stayed
positive out of sample. Median test spread of the ten: -0.9 points.

| Method | S&P 500 2010-17 spread | mid-cap 2018-25 spread |
|---|---|---|
| low PEG + one-month reversal + low net operating assets | +6.8 | +2.8 |
| book/market + shareholder yield + one-month reversal | +6.2 | -0.9 |
| accruals + shareholder yield + one-month reversal | +6.1 | -1.4 |
| book/market + low PEG + one-month reversal | +6.0 | +0.7 |
| one-month reversal + low net operating assets + low share issuance | +5.8 | +0.8 |
| book/market + accruals + one-month reversal | +5.8 | -4.8 |
| shareholder yield + one-month reversal + low net operating assets | +5.7 | +3.0 |
| earnings yield + low PEG + one-month reversal | +5.6 | -1.0 |
| book/market + one-month reversal + free cash flow/assets | +5.5 | -5.8 |
| low PEG + one-month reversal + MAX lottery | +5.5 | -4.1 |

### Choose on mid-caps to 2017, test on the S&P 500 2018-2025

2061 methods. Rank correlation between the training spread and the test
spread: **-0.19**. Of the top ten by training, **1 of 10** stayed
positive out of sample. Median test spread of the ten: -3.0 points.

| Method | mid-cap 2012-17 spread | S&P 500 2018-25 spread |
|---|---|---|
| Ohlson O + one-month reversal + gross margin | +9.2 | -5.7 |
| low PEG + one-month reversal + gross margin | +8.4 | -1.0 |
| gross profit/assets + Ohlson O + one-month reversal | +8.1 | -4.0 |
| free cash flow/assets + gross margin | +8.0 | +2.2 |
| Ohlson O + momentum 12-1 + gross margin | +7.5 | -4.3 |
| momentum 12-1 + gross margin + Altman Z | +7.4 | -5.3 |
| ROA + gross margin + Altman Z | +7.3 | -2.1 |
| book/market + low PEG + one-month reversal | +7.3 | -0.8 |
| book/market + one-month reversal | +7.2 | -1.4 |
| momentum 12-1 + one-month reversal + gross margin | +7.1 | -5.6 |

## What this means

- A rank correlation near zero means the training score tells you nothing about the
  test score. In that case the search is fitting noise, and a bigger search only
  fits more noise.
- A method worth trading would show up high in one panel and positive in the other.
  The lines above are the whole answer; there is no second chance in this test.
## One more look: what was positive in both worlds since 2018

Choosing on one panel and testing on the other is the harsh test, and it failed.
For completeness, here is the same question asked the other way: which methods
were positive from 2018 to 2025 in **both** universes? No choice period, so this
is not a clean test either, but a method that fails here cannot be traded.

350 of 2,061 methods were positive in both. The eight best by their weaker panel:

| Method | S&P 500 2018-25 | Mid-cap 2018-25 |
|---|---|---|
| Piotroski + shareholder yield + low PEG | +4.6 | +4.9 |
| Low PEG + near 52-week high + free cash flow/assets | +4.4 | +5.0 |
| Low PEG + low share issuance + ROIC | +4.2 | +4.0 |
| Gross profit/assets + shareholder yield + low PEG | +4.0 | +5.8 |
| Earnings yield + low PEG + ROIC | +5.2 | +4.0 |
| Shareholder yield + low PEG + ROIC | +6.4 | +3.4 |
| Shareholder yield + low PEG | +3.3 | +4.2 |
| Earnings yield + gross profit/assets + low PEG | +3.9 | +3.2 |

Two things stand out. Low PEG appears in every row, and shareholder yield or
ROIC appears in six of eight. The trio at the top, Piotroski + shareholder yield
+ low PEG, is also the one that was best in the S&P 500 search and held in both
halves of it. Three separate looks now agree on it, which is more than any other
method has.

It is still not proven: no corrected p is under 0.05, the turnover is 89% a year,
and this row was read after the answer was known. But it is the one method with
evidence from three directions rather than one.
