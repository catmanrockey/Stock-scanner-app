# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.05 (low net operating assets), and book/market is -0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.4 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.0 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.1 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,766 company-years over 650 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.7 pts | 9/16 | +3.4 | +2.1 | 44% | +1.47 | 0.070 | 0.986 | - |
| Shareholder yield (Boudoukh) | +1.3 pts | 11/16 | +2.4 | +0.5 | 50% | +1.02 | 0.154 | 1.000 | - |
| Graham value (B/M + E/P) | +0.7 pts | 9/16 | +2.1 | -0.6 | 38% | +0.73 | 0.233 | 1.000 | - |
| Quality (ROA + gross profit) | +0.6 pts | 7/16 | -0.7 | +2.1 | 32% | +0.22 | 0.413 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.5 pts | 8/16 | +3.1 | -1.8 | 41% | +0.26 | 0.396 | 1.000 | - |
| Fama-French value (B/M) | +0.4 pts | 7/16 | +0.4 | +0.5 | 27% | +0.58 | 0.281 | 1.000 | - |
| App six-signal mix | +0.4 pts | 9/16 | +1.2 | -0.1 | 57% | +0.50 | 0.307 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.4 pts | 8/16 | +0.5 | +0.4 | 41% | +0.53 | 0.298 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.6 pts | 7/16 | -0.2 | -0.7 | 38% | -0.31 | 0.621 | 1.000 | - |
| Fama-French profitability (RMW) | -1.0 pts | 8/16 | -0.0 | -1.9 | 27% | -0.50 | 0.691 | 1.000 | - |
| Piotroski F-score value | -1.3 pts | 8/16 | -0.8 | -1.4 | 67% | -0.16 | 0.565 | 1.000 | - |
| Fama-French momentum (UMD) | -2.1 pts | 6/16 | -2.5 | -1.3 | 85% | -0.98 | 0.837 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.9 pts | 6/16 | -1.8 | -3.8 | 43% | -1.17 | 0.879 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -3.0 pts | 6/16 | -3.1 | -2.5 | 83% | -1.58 | 0.943 | 1.000 | - |

### What each published name is built from

A few names come from a paper whose exact inputs this panel does not hold. The row
still tests the idea, but it must not read as the paper's own number:

- Fama-French profitability (RMW): gross profit / assets (Novy-Marx's gross profitability), not the Fama-French operating-profitability spread.
- Quality minus Junk (AQR): profit, safety: gross profit/assets for profit, accruals for quality and Ohlson O for safety; AQR also uses growth and leverage.
- Magic Formula (Greenblatt): EBIT/EV + ROC: earnings yield stands in for EBIT/EV, and gross profit/assets for return on capital; neither is the exact formula.
- Low volatility (Baker-Bradley-Wurgler): one year of daily returns; the paper ranks on five years of monthly returns.
- 52-week high momentum (George-Hwang): price over the 52-week high at the cut-off, which is the paper's ratio.
- Barra-style value (B/P, E/P, S/Y): three equal-weighted value signals; a Barra model fits its own exposures.
- Quality (ROA + gross profit): profitability only: the row used to be called 'quality growth', but no growth signal is in it.

Best published configuration: **App four-signal mix**, +2.7 points
a year after costs, 9/16 years, t +1.47,
p after correction 0.986.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| accruals | +1.3 pts | 10/16 | -0.2 | +3.1 | 54% | +1.03 | 0.152 | 1.000 | +0.008 |
| shareholder yield | +1.3 pts | 11/16 | +2.4 | +0.5 | 50% | +1.02 | 0.154 | 1.000 | +0.048 |
| low net operating assets | +1.0 pts | 8/16 | +1.6 | +0.5 | 22% | +0.81 | 0.208 | 1.000 | +0.051 |
| ROIC | +0.9 pts | 8/16 | +0.5 | +1.4 | 32% | +0.59 | 0.276 | 1.000 | +0.030 |
| free cash flow/assets | +0.7 pts | 9/16 | +0.6 | +1.0 | 38% | +0.31 | 0.378 | 1.000 | +0.031 |
| cash flow/assets | +0.7 pts | 7/16 | -0.3 | +1.9 | 34% | +0.36 | 0.359 | 1.000 | +0.012 |

Best single: **accruals**, +1.3 points, t +1.03, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets + free cash flow/assets | +2.2 pts | 11/16 | +1.5 | +3.1 | 38% | +2.15 | 0.016 | 1.000 | - |
| accruals + cash flow/assets | +1.9 pts | 9/16 | +0.9 | +3.0 | 48% | +1.37 | 0.085 | 1.000 | - |
| low net operating assets + cash flow/assets | +1.9 pts | 9/16 | +1.7 | +2.2 | 36% | +1.56 | 0.059 | 1.000 | - |
| shareholder yield + gross margin | +1.8 pts | 9/16 | +2.8 | +1.0 | 40% | +1.26 | 0.104 | 1.000 | - |
| low PEG + low net operating assets | +1.8 pts | 9/16 | +2.7 | +1.3 | 81% | +1.21 | 0.113 | 1.000 | - |
| ROIC + gross margin | +1.7 pts | 11/16 | +1.2 | +2.3 | 33% | +0.93 | 0.176 | 1.000 | - |
| shareholder yield + ROA | +1.7 pts | 9/16 | +1.4 | +2.1 | 45% | +1.77 | 0.038 | 1.000 | - |
| shareholder yield + low net operating assets | +1.7 pts | 9/16 | +1.9 | +1.6 | 37% | +1.10 | 0.135 | 1.000 | - |

Best pair: **low net operating assets + free cash flow/assets**, +2.2 points, t +2.15, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + free cash flow/assets + gross margin | +3.5 pts | 13/16 | +3.4 | +3.7 | 38% | +3.24 | 0.001 | 1.000 | - |
| shareholder yield + low PEG + low net operating assets | +3.0 pts | 13/16 | +5.0 | +1.4 | 82% | +1.80 | 0.036 | 1.000 | - |
| shareholder yield + cash flow/assets + gross margin | +2.8 pts | 10/16 | +3.0 | +2.9 | 39% | +2.22 | 0.013 | 1.000 | - |
| gross profit/assets + low PEG + one-month reversal | +2.8 pts | 10/16 | +3.3 | +2.7 | 88% | +2.05 | 0.020 | 1.000 | - |
| low PEG + one-month reversal + Altman Z | +2.5 pts | 9/16 | +4.3 | +1.1 | 88% | +1.63 | 0.052 | 1.000 | - |
| shareholder yield + ROA + gross margin | +2.4 pts | 13/16 | +2.3 | +2.7 | 44% | +2.14 | 0.016 | 1.000 | - |
| low PEG + cash flow/assets + gross margin | +2.4 pts | 10/16 | +0.8 | +4.2 | 76% | +1.74 | 0.041 | 1.000 | - |
| ROA + low PEG + gross margin | +2.3 pts | 10/16 | +0.4 | +4.6 | 79% | +1.74 | 0.041 | 1.000 | - |

Best triple: **shareholder yield + free cash flow/assets + gross margin**, +3.5 points, t +3.24, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.7% | - | - |
| App four-signal mix | 17.9% | 15.3% | 14.1% | +3.9 pts |
| Piotroski + shareholder yield + low PEG | 15.5% | 14.2% | 14.1% | +1.4 pts |
| Earnings yield + low NOA + FCF/assets | 16.9% | 14.9% | 14.1% | +2.8 pts |

The gap over the index is measured in this sample, but most of it is the equal-weight
and small-size tilt, not stock picking. Adjust for market, size and value and the
gap is about -1% (reports/factor_check.md). Part of the gap is also survivorship:
47 of the 378 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| shareholder yield + low PEG + low net operating assets | +5.0 | +1.4 | yes |
| shareholder yield + momentum 12-1 + one-month reversal | +4.6 | -1.6 | **no** |
| book/market + one-month reversal + cash flow/assets | +4.6 | -2.8 | **no** |
| shareholder yield + low PEG + one-month reversal | +4.6 | -0.3 | **no** |
| shareholder yield + one-month reversal | +4.4 | -1.2 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
