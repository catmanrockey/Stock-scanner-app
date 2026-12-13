# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (shareholder yield), and book/market is +0.04.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.5 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -2.9 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.2 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,700 company-years over 518 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +4.3 pts | 11/16 | +3.2 | +5.6 | 47% | +1.84 | 0.033 | 0.460 | - |
| Fama-French value (B/M) | +3.5 pts | 11/16 | +2.7 | +4.4 | 35% | +1.81 | 0.035 | 0.489 | - |
| Graham value (B/M + E/P) | +3.1 pts | 10/16 | +2.6 | +3.6 | 41% | +1.78 | 0.038 | 0.528 | - |
| Shareholder yield (Boudoukh) | +2.7 pts | 11/16 | +3.1 | +2.6 | 55% | +1.82 | 0.034 | 0.481 | - |
| Barra-style value (B/P, E/P, S/Y) | +2.4 pts | 8/16 | +2.9 | +2.2 | 46% | +1.42 | 0.077 | 1.000 | - |
| Piotroski F-score value | +2.2 pts | 11/16 | +2.8 | +1.8 | 67% | +1.44 | 0.075 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.6 pts | 8/16 | +1.8 | +1.6 | 39% | +0.88 | 0.190 | 1.000 | - |
| App six-signal mix | +1.0 pts | 7/16 | +0.6 | +1.6 | 53% | +0.64 | 0.261 | 1.000 | - |
| Quality (ROA + gross profit) | +0.0 pts | 8/16 | -2.0 | +2.2 | 37% | -0.09 | 0.535 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -0.4 pts | 7/16 | +0.6 | -1.1 | 42% | -0.21 | 0.583 | 1.000 | - |
| Fama-French momentum (UMD) | -2.2 pts | 7/16 | -2.9 | -1.2 | 87% | -0.96 | 0.831 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -3.3 | -1.7 | 84% | -1.17 | 0.878 | 1.000 | - |
| Fama-French profitability (RMW) | -2.9 pts | 7/16 | -1.4 | -4.3 | 31% | -1.65 | 0.951 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.4 pts | 7/16 | -1.9 | -4.6 | 47% | -1.22 | 0.888 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +4.3 points
a year after costs, 11/16 years, t +1.84,
p after correction 0.460.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.5 pts | 11/16 | +2.7 | +4.4 | 35% | +1.81 | 0.035 | 0.804 | +0.041 |
| shareholder yield | +2.7 pts | 11/16 | +3.1 | +2.6 | 55% | +1.82 | 0.034 | 0.790 | +0.074 |
| accruals | +2.6 pts | 10/16 | +2.6 | +2.8 | 58% | +1.71 | 0.043 | 1.000 | +0.028 |
| earnings yield | +2.3 pts | 11/16 | +1.1 | +3.6 | 44% | +1.45 | 0.073 | 1.000 | +0.054 |
| low net operating assets | +2.1 pts | 9/16 | +2.5 | +1.8 | 27% | +1.31 | 0.094 | 1.000 | +0.062 |
| ROIC | +1.3 pts | 8/16 | +0.7 | +2.0 | 34% | +1.04 | 0.149 | 1.000 | +0.023 |

Best single: **book/market**, +3.5 points, t +1.81, p after correction 0.804.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG | +3.8 pts | 12/16 | +3.4 | +4.5 | 87% | +2.33 | 0.010 | 1.000 | - |
| earnings yield + low PEG | +3.8 pts | 12/16 | +3.0 | +4.8 | 84% | +2.47 | 0.007 | 1.000 | - |
| book/market + Ohlson O | +3.7 pts | 11/16 | +2.6 | +5.0 | 39% | +1.82 | 0.034 | 1.000 | - |
| low PEG + low net operating assets | +3.6 pts | 10/16 | +5.7 | +2.0 | 83% | +2.14 | 0.016 | 1.000 | - |
| book/market + accruals | +3.6 pts | 11/16 | +3.0 | +4.3 | 47% | +1.89 | 0.029 | 1.000 | - |
| book/market + cash flow/assets | +3.5 pts | 10/16 | +2.2 | +4.9 | 42% | +2.10 | 0.018 | 1.000 | - |
| book/market + gross profit/assets | +3.2 pts | 12/16 | +4.9 | +1.7 | 37% | +1.99 | 0.023 | 1.000 | - |
| book/market + gross margin | +3.2 pts | 13/16 | +4.3 | +2.2 | 37% | +2.19 | 0.014 | 1.000 | - |

Best pair: **shareholder yield + low PEG**, +3.8 points, t +2.33, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market + accruals + low net operating assets | +4.6 pts | 11/16 | +3.6 | +5.8 | 48% | +2.47 | 0.007 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +4.5 pts | 12/16 | +3.4 | +5.9 | 84% | +3.13 | 0.001 | 1.000 | - |
| Piotroski + shareholder yield + low PEG | +4.4 pts | 12/15 | +5.3 | +3.9 | 89% | +3.13 | 0.001 | 1.000 | - |
| book/market + accruals + free cash flow/assets | +4.2 pts | 11/16 | +4.2 | +4.5 | 55% | +2.75 | 0.003 | 1.000 | - |
| earnings yield + low PEG + ROIC | +4.2 pts | 12/16 | +3.4 | +5.3 | 79% | +2.86 | 0.002 | 1.000 | - |
| book/market + earnings yield + gross profit/assets | +4.2 pts | 12/16 | +4.8 | +3.8 | 44% | +3.03 | 0.001 | 1.000 | - |
| book/market + earnings yield + gross margin | +4.1 pts | 13/16 | +4.7 | +3.6 | 43% | +3.21 | 0.001 | 1.000 | - |
| book/market + accruals + gross margin | +4.0 pts | 12/16 | +4.9 | +3.3 | 45% | +3.16 | 0.001 | 1.000 | - |

Best triple: **book/market + accruals + low net operating assets**, +4.6 points, t +2.47, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 15.1% | - | - |
| App four-signal mix | 20.1% | 15.8% | 14.1% | +6.0 pts |
| Piotroski + shareholder yield + low PEG | 17.0% | 12.7% | 13.9% | +3.2 pts |
| Earnings yield + low NOA + FCF/assets | 18.4% | 15.3% | 14.1% | +4.3 pts |

The gap over the index is measured in this sample, but most of it is the equal-weight
and small-size tilt, not stock picking. Adjust for market, size and value and the
gap is about -1% (reports/factor_check.md). Part of the gap is also survivorship:
49 of the 378 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| book/market + low PEG + one-month reversal | +7.1 | -0.5 | **no** |
| low PEG + one-month reversal + low net operating assets | +7.1 | -1.9 | **no** |
| earnings yield + low PEG + one-month reversal | +6.3 | +0.6 | yes |
| accruals + shareholder yield + one-month reversal | +5.9 | +0.2 | yes |
| book/market + shareholder yield + one-month reversal | +5.9 | -0.9 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
