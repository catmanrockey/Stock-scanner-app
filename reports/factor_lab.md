# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.05 (low net operating assets), and book/market is -0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.2 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.0 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.0 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,824 company-years over 659 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.8 pts | 9/16 | +3.5 | +2.3 | 45% | +1.47 | 0.070 | 0.983 | - |
| App six-signal mix | +1.0 pts | 9/16 | +2.4 | -0.1 | 59% | +0.86 | 0.194 | 1.000 | - |
| Shareholder yield (Boudoukh) | +0.9 pts | 10/16 | +1.8 | +0.2 | 51% | +0.77 | 0.220 | 1.000 | - |
| Graham value (B/M + E/P) | +0.7 pts | 9/16 | +2.6 | -1.0 | 41% | +0.73 | 0.234 | 1.000 | - |
| Quality (ROA + gross profit) | +0.6 pts | 8/16 | -0.9 | +2.3 | 33% | +0.29 | 0.385 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.5 pts | 8/16 | +2.9 | -1.7 | 41% | +0.27 | 0.393 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.3 pts | 8/16 | +0.8 | -0.1 | 43% | +0.51 | 0.306 | 1.000 | - |
| Fama-French value (B/M) | +0.2 pts | 7/16 | +0.0 | +0.6 | 29% | +0.51 | 0.306 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.7 pts | 7/16 | -0.3 | -1.1 | 40% | -0.34 | 0.632 | 1.000 | - |
| Fama-French profitability (RMW) | -1.0 pts | 7/16 | -0.4 | -1.5 | 27% | -0.45 | 0.673 | 1.000 | - |
| Piotroski F-score value | -1.5 pts | 8/16 | -1.1 | -1.5 | 69% | -0.41 | 0.659 | 1.000 | - |
| Fama-French momentum (UMD) | -2.0 pts | 7/16 | -2.5 | -1.1 | 85% | -0.94 | 0.825 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.5 pts | 7/16 | -2.8 | -1.9 | 83% | -1.36 | 0.913 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.7 pts | 7/16 | -1.6 | -3.6 | 44% | -1.07 | 0.858 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +2.8 points
a year after costs, 9/16 years, t +1.47,
p after correction 0.983.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets | +1.2 pts | 8/16 | +1.3 | +1.3 | 23% | +0.93 | 0.177 | 1.000 | +0.052 |
| accruals | +1.1 pts | 9/16 | -0.2 | +2.7 | 54% | +0.89 | 0.188 | 1.000 | +0.007 |
| ROIC | +1.1 pts | 8/16 | +0.3 | +2.0 | 33% | +0.79 | 0.215 | 1.000 | +0.034 |
| gross margin | +1.1 pts | 11/16 | +3.6 | -1.2 | 22% | +0.38 | 0.353 | 1.000 | +0.044 |
| shareholder yield | +0.9 pts | 10/16 | +1.8 | +0.2 | 51% | +0.77 | 0.220 | 1.000 | +0.048 |
| cash flow/assets | +0.9 pts | 7/16 | -0.3 | +2.2 | 34% | +0.48 | 0.317 | 1.000 | +0.016 |

Best single: **low net operating assets**, +1.2 points, t +0.93, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + gross margin | +2.8 pts | 10/16 | +4.1 | +1.6 | 42% | +1.72 | 0.042 | 1.000 | - |
| low net operating assets + free cash flow/assets | +2.4 pts | 10/16 | +1.4 | +3.6 | 38% | +2.44 | 0.007 | 1.000 | - |
| low net operating assets + cash flow/assets | +2.1 pts | 11/16 | +1.8 | +2.6 | 36% | +1.97 | 0.024 | 1.000 | - |
| gross profit/assets + gross margin | +2.1 pts | 9/16 | +2.5 | +1.9 | 27% | +1.58 | 0.057 | 1.000 | - |
| accruals + cash flow/assets | +2.1 pts | 10/16 | +1.3 | +3.0 | 48% | +1.50 | 0.067 | 1.000 | - |
| ROA + gross margin | +2.0 pts | 10/16 | +1.2 | +3.0 | 33% | +1.24 | 0.108 | 1.000 | - |
| ROIC + gross margin | +2.0 pts | 10/16 | +1.2 | +2.8 | 32% | +1.24 | 0.108 | 1.000 | - |
| shareholder yield + ROIC | +2.0 pts | 10/16 | +1.7 | +2.4 | 45% | +2.10 | 0.018 | 1.000 | - |

Best pair: **shareholder yield + gross margin**, +2.8 points, t +1.72, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + free cash flow/assets + gross margin | +3.3 pts | 13/16 | +3.1 | +3.6 | 41% | +2.48 | 0.007 | 1.000 | - |
| low PEG + gross margin + Altman Z | +3.0 pts | 10/16 | +3.1 | +3.1 | 75% | +1.72 | 0.043 | 1.000 | - |
| low PEG + one-month reversal + Altman Z | +2.9 pts | 10/16 | +5.1 | +1.1 | 87% | +1.93 | 0.027 | 1.000 | - |
| shareholder yield + momentum 12-1 + gross margin | +2.9 pts | 11/16 | +4.1 | +1.9 | 58% | +1.41 | 0.079 | 1.000 | - |
| shareholder yield + gross margin + Altman Z | +2.8 pts | 11/16 | +3.3 | +2.5 | 40% | +2.21 | 0.014 | 1.000 | - |
| shareholder yield + cash flow/assets + gross margin | +2.8 pts | 10/16 | +2.8 | +2.9 | 42% | +1.68 | 0.046 | 1.000 | - |
| shareholder yield + ROA + gross margin | +2.7 pts | 9/16 | +2.5 | +3.0 | 46% | +2.00 | 0.023 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +2.5 pts | 12/16 | +2.2 | +3.1 | 83% | +2.25 | 0.012 | 1.000 | - |

Best triple: **shareholder yield + free cash flow/assets + gross margin**, +3.3 points, t +2.48, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.4% | - | - |
| App four-signal mix | 17.9% | 15.1% | 14.1% | +3.8 pts |
| Piotroski + shareholder yield + low PEG | 14.8% | 14.2% | 14.1% | +0.7 pts |
| Earnings yield + low NOA + FCF/assets | 16.6% | 14.7% | 14.1% | +2.5 pts |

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
| low PEG + one-month reversal + Altman Z | +5.1 | +1.1 | yes |
| book/market + one-month reversal + gross margin | +5.0 | -3.4 | **no** |
| momentum + one-month reversal + gross margin | +5.0 | -2.4 | **no** |
| shareholder yield + momentum 12-1 + one-month reversal | +4.8 | -1.4 | **no** |
| low PEG + one-month reversal + gross margin | +4.7 | -0.0 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
