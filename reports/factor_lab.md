# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison, and
it sits in the same weak range as the published factors: value +0.04, quality +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.4 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -2.8 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.3 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,714 company-years over 518 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +3.9 pts | 10/16 | +3.0 | +5.0 | 47% | +1.73 | 0.042 | 0.585 | - |
| Fama-French value (B/M) | +3.4 pts | 11/16 | +2.7 | +4.3 | 35% | +1.80 | 0.036 | 0.501 | - |
| Graham value (B/M + E/P) | +2.8 pts | 7/16 | +2.4 | +3.3 | 41% | +1.63 | 0.051 | 0.720 | - |
| Shareholder yield (Boudoukh) | +2.6 pts | 11/16 | +3.0 | +2.5 | 55% | +1.72 | 0.043 | 0.603 | - |
| Barra-style value (B/P, E/P, S/Y) | +2.3 pts | 9/16 | +2.8 | +2.0 | 46% | +1.37 | 0.086 | 1.000 | - |
| Piotroski F-score value | +2.0 pts | 10/16 | +2.8 | +1.5 | 67% | +1.35 | 0.089 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.5 pts | 7/16 | +1.6 | +1.7 | 39% | +0.85 | 0.196 | 1.000 | - |
| Quality growth (ROA + gross profit) | +0.0 pts | 7/16 | -2.0 | +2.2 | 37% | -0.08 | 0.534 | 1.000 | - |
| App six-signal mix | -0.0 pts | 7/16 | +0.8 | -0.5 | 53% | -0.05 | 0.519 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -0.5 pts | 7/16 | +0.4 | -1.2 | 42% | -0.25 | 0.599 | 1.000 | - |
| Fama-French momentum (UMD) | -2.3 pts | 7/16 | -2.9 | -1.2 | 86% | -0.97 | 0.835 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -3.2 | -1.8 | 84% | -1.17 | 0.880 | 1.000 | - |
| Fama-French profitability (RMW) | -2.8 pts | 5/16 | -1.7 | -3.8 | 31% | -1.86 | 0.969 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.3 pts | 7/16 | -1.8 | -4.6 | 47% | -1.20 | 0.885 | 1.000 | - |

Best published configuration: **App four-signal mix**, +3.9 points
a year after costs, 10/16 years, t +1.73,
p after correction 0.585.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.4 pts | 11/16 | +2.7 | +4.3 | 35% | +1.80 | 0.036 | 0.823 | +0.039 |
| shareholder yield | +2.6 pts | 11/16 | +3.0 | +2.5 | 55% | +1.72 | 0.043 | 0.991 | +0.072 |
| accruals | +2.5 pts | 10/16 | +2.5 | +2.8 | 58% | +1.69 | 0.045 | 1.000 | +0.027 |
| earnings yield | +2.2 pts | 11/16 | +1.2 | +3.3 | 44% | +1.40 | 0.081 | 1.000 | +0.052 |
| low net operating assets | +2.0 pts | 9/16 | +2.5 | +1.7 | 27% | +1.28 | 0.100 | 1.000 | +0.061 |
| ROIC | +1.2 pts | 8/16 | +0.4 | +2.1 | 34% | +0.94 | 0.173 | 1.000 | +0.023 |

Best single: **book/market**, +3.4 points, t +1.80, p after correction 0.823.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG | +3.7 pts | 12/16 | +3.3 | +4.4 | 87% | +2.31 | 0.010 | 1.000 | - |
| book/market + Ohlson O | +3.6 pts | 11/16 | +2.7 | +4.6 | 39% | +1.80 | 0.036 | 1.000 | - |
| earnings yield + low PEG | +3.5 pts | 12/16 | +2.7 | +4.6 | 84% | +2.31 | 0.011 | 1.000 | - |
| low PEG + low net operating assets | +3.5 pts | 10/16 | +5.4 | +1.9 | 83% | +2.06 | 0.020 | 1.000 | - |
| book/market + accruals | +3.4 pts | 11/16 | +3.0 | +4.1 | 46% | +1.83 | 0.034 | 1.000 | - |
| book/market + gross profit/assets | +3.3 pts | 12/16 | +4.9 | +1.9 | 37% | +2.09 | 0.018 | 1.000 | - |
| book/market + cash flow/assets | +3.3 pts | 10/16 | +2.1 | +4.7 | 41% | +2.00 | 0.023 | 1.000 | - |
| book/market + gross margin | +3.2 pts | 13/16 | +4.5 | +2.2 | 38% | +2.33 | 0.010 | 1.000 | - |

Best pair: **shareholder yield + low PEG**, +3.7 points, t +2.31, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market + accruals + low net operating assets | +4.7 pts | 11/16 | +3.6 | +5.9 | 48% | +2.50 | 0.006 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +4.5 pts | 12/16 | +3.3 | +6.0 | 84% | +3.13 | 0.001 | 1.000 | - |
| Piotroski + shareholder yield + low PEG | +4.4 pts | 12/15 | +5.4 | +3.8 | 89% | +3.21 | 0.001 | 1.000 | - |
| book/market + accruals + free cash flow/assets | +4.2 pts | 12/16 | +4.0 | +4.6 | 54% | +2.79 | 0.003 | 1.000 | - |
| earnings yield + low PEG + ROIC | +3.9 pts | 12/16 | +3.3 | +4.8 | 79% | +2.68 | 0.004 | 1.000 | - |
| book/market + accruals + gross margin | +3.8 pts | 11/16 | +4.6 | +3.2 | 45% | +3.13 | 0.001 | 1.000 | - |
| book/market + earnings yield + gross profit/assets | +3.8 pts | 11/16 | +4.4 | +3.4 | 43% | +2.66 | 0.004 | 1.000 | - |
| book/market + accruals + ROIC | +3.7 pts | 11/16 | +2.2 | +5.5 | 53% | +2.34 | 0.010 | 1.000 | - |

Best triple: **book/market + accruals + low net operating assets**, +4.7 points, t +2.50, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 15.1% | - | - |
| App four-signal mix | 19.8% | 15.8% | 14.1% | +5.7 pts |
| Piotroski + shareholder yield + low PEG | 17.1% | 12.7% | 13.9% | +3.2 pts |
| Earnings yield + low NOA + FCF/assets | 18.3% | 15.3% | 14.1% | +4.2 pts |

The gap over the index is real in this sample, but most of it is the equal-weight
and small-size tilt, not stock picking. Adjust for market, size and value and the
gap is about -1% (reports/factor_check.md). Part of the gap is also survivorship:
145 of the 379 delisted members in our list have no price file, so their bad years
are missing. Read the gap as an upper bound, not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| low PEG + one-month reversal + low net operating assets | +7.1 | -1.8 | **no** |
| book/market + low PEG + one-month reversal | +7.0 | -0.8 | **no** |
| earnings yield + low PEG + one-month reversal | +6.0 | +0.2 | yes |
| book/market + shareholder yield + one-month reversal | +5.8 | -1.1 | **no** |
| accruals + shareholder yield + one-month reversal | +5.7 | +0.4 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, sorted by spread.
