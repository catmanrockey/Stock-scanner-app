# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.06 (low net operating assets), and book/market is -0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.1 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.2 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.0 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,840 company-years over 666 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.4 pts | 9/16 | +2.9 | +2.1 | 45% | +1.31 | 0.095 | 1.000 | - |
| Shareholder yield (Boudoukh) | +1.4 pts | 11/16 | +2.4 | +0.7 | 51% | +1.07 | 0.142 | 1.000 | - |
| Graham value (B/M + E/P) | +0.7 pts | 9/16 | +2.9 | -1.1 | 41% | +0.75 | 0.226 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.4 pts | 9/16 | +1.6 | -0.5 | 42% | +0.56 | 0.288 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.4 pts | 8/16 | +3.0 | -1.9 | 42% | +0.23 | 0.410 | 1.000 | - |
| Quality (ROA + gross profit) | +0.3 pts | 7/16 | -1.3 | +2.1 | 32% | +0.03 | 0.487 | 1.000 | - |
| Fama-French value (B/M) | +0.1 pts | 7/16 | +0.0 | +0.4 | 27% | +0.48 | 0.317 | 1.000 | - |
| App six-signal mix | -0.1 pts | 7/16 | +0.3 | -0.2 | 58% | +0.22 | 0.412 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.6 pts | 7/16 | -0.5 | -0.5 | 39% | -0.27 | 0.606 | 1.000 | - |
| Piotroski F-score value | -0.7 pts | 7/16 | -1.5 | +0.3 | 62% | +0.12 | 0.453 | 1.000 | - |
| Fama-French profitability (RMW) | -1.2 pts | 7/16 | -0.5 | -1.8 | 27% | -0.57 | 0.717 | 1.000 | - |
| Fama-French momentum (UMD) | -2.0 pts | 7/16 | -2.5 | -1.3 | 85% | -0.97 | 0.834 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.9 pts | 6/16 | -3.0 | -2.4 | 83% | -1.53 | 0.937 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.9 pts | 6/16 | -1.6 | -3.9 | 44% | -1.16 | 0.877 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +2.4 points
a year after costs, 9/16 years, t +1.31,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| ROIC | +1.4 pts | 7/16 | +0.5 | +2.5 | 33% | +0.86 | 0.195 | 1.000 | +0.037 |
| shareholder yield | +1.4 pts | 11/16 | +2.4 | +0.7 | 51% | +1.07 | 0.142 | 1.000 | +0.046 |
| low net operating assets | +1.3 pts | 9/16 | +2.3 | +0.5 | 26% | +1.02 | 0.154 | 1.000 | +0.058 |
| accruals | +1.2 pts | 10/16 | -0.3 | +2.9 | 54% | +0.98 | 0.164 | 1.000 | +0.006 |
| free cash flow/assets | +0.7 pts | 9/16 | +0.4 | +1.1 | 38% | +0.28 | 0.388 | 1.000 | +0.030 |
| cash flow/assets | +0.7 pts | 7/16 | -0.5 | +1.9 | 34% | +0.33 | 0.372 | 1.000 | +0.010 |

Best single: **ROIC**, +1.4 points, t +0.86, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + low net operating assets | +2.5 pts | 11/16 | +4.3 | +1.1 | 81% | +1.69 | 0.046 | 1.000 | - |
| low net operating assets + free cash flow/assets | +2.1 pts | 10/16 | +1.5 | +2.9 | 39% | +2.05 | 0.020 | 1.000 | - |
| ROIC + gross margin | +2.1 pts | 10/16 | +1.4 | +2.9 | 34% | +1.22 | 0.110 | 1.000 | - |
| shareholder yield + ROIC | +2.1 pts | 11/16 | +2.1 | +2.2 | 43% | +2.25 | 0.012 | 1.000 | - |
| low PEG + ROIC | +1.8 pts | 9/16 | +1.0 | +2.9 | 86% | +1.72 | 0.043 | 1.000 | - |
| shareholder yield + gross margin | +1.8 pts | 11/16 | +2.7 | +1.0 | 40% | +1.27 | 0.102 | 1.000 | - |
| accruals + cash flow/assets | +1.7 pts | 10/16 | +0.6 | +3.0 | 48% | +1.27 | 0.103 | 1.000 | - |
| earnings yield + ROIC | +1.7 pts | 9/16 | +1.5 | +2.1 | 43% | +1.66 | 0.048 | 1.000 | - |

Best pair: **low PEG + low net operating assets**, +2.5 points, t +1.69, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG + low net operating assets | +3.4 pts | 13/16 | +5.7 | +1.5 | 82% | +2.10 | 0.018 | 1.000 | - |
| shareholder yield + free cash flow/assets + gross margin | +3.3 pts | 13/16 | +3.3 | +3.4 | 39% | +3.14 | 0.001 | 1.000 | - |
| low PEG + gross margin + Altman Z | +2.5 pts | 11/16 | +2.7 | +2.6 | 73% | +1.44 | 0.075 | 1.000 | - |
| gross profit/assets + low PEG + one-month reversal | +2.4 pts | 10/16 | +3.0 | +2.2 | 87% | +1.90 | 0.029 | 1.000 | - |
| low PEG + one-month reversal + Altman Z | +2.4 pts | 9/16 | +3.9 | +1.3 | 87% | +1.59 | 0.056 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +2.3 pts | 11/16 | +1.5 | +3.5 | 83% | +2.19 | 0.014 | 1.000 | - |
| earnings yield + low PEG + free cash flow/assets | +2.3 pts | 11/16 | +1.8 | +3.2 | 82% | +2.04 | 0.021 | 1.000 | - |
| shareholder yield + cash flow/assets + gross margin | +2.3 pts | 10/16 | +2.6 | +2.2 | 39% | +1.71 | 0.044 | 1.000 | - |

Best triple: **shareholder yield + low PEG + low net operating assets**, +3.4 points, t +2.10, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.7% | - | - |
| App four-signal mix | 17.6% | 15.2% | 14.1% | +3.5 pts |
| Piotroski + shareholder yield + low PEG | 15.0% | 14.1% | 14.1% | +0.9 pts |
| Earnings yield + low NOA + FCF/assets | 17.0% | 14.9% | 14.1% | +2.9 pts |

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
| shareholder yield + low PEG + low net operating assets | +5.7 | +1.5 | yes |
| earnings yield + low PEG + one-month reversal | +4.9 | -0.5 | **no** |
| book/market + earnings yield + one-month reversal | +4.9 | -3.0 | **no** |
| shareholder yield + low PEG + one-month reversal | +4.8 | -0.4 | **no** |
| book/market + one-month reversal + cash flow/assets | +4.5 | -2.9 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
