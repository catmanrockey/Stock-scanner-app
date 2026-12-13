# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison, and
it sits in the same weak range as the published factors: value +0.04, quality +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.5 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -2.8 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.1 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,702 company-years over 518 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +3.9 pts | 10/16 | +2.9 | +5.0 | 47% | +1.71 | 0.044 | 0.617 | - |
| Fama-French value (B/M) | +3.5 pts | 11/16 | +2.8 | +4.3 | 35% | +1.79 | 0.037 | 0.517 | - |
| Graham value (B/M + E/P) | +2.9 pts | 9/16 | +2.7 | +3.2 | 41% | +1.68 | 0.046 | 0.650 | - |
| Shareholder yield (Boudoukh) | +2.7 pts | 11/16 | +3.0 | +2.5 | 55% | +1.72 | 0.043 | 0.599 | - |
| Barra-style value (B/P, E/P, S/Y) | +2.2 pts | 10/16 | +2.9 | +1.8 | 45% | +1.33 | 0.092 | 1.000 | - |
| Piotroski F-score value | +2.1 pts | 11/16 | +3.0 | +1.4 | 66% | +1.40 | 0.081 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.4 pts | 8/16 | +1.2 | +1.7 | 39% | +0.68 | 0.247 | 1.000 | - |
| Quality growth (ROA + gross profit) | +0.0 pts | 7/16 | -2.0 | +2.2 | 37% | -0.08 | 0.532 | 1.000 | - |
| App six-signal mix | -0.3 pts | 8/16 | +0.6 | -0.9 | 53% | -0.19 | 0.574 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -0.4 pts | 7/16 | +0.6 | -1.2 | 42% | -0.22 | 0.586 | 1.000 | - |
| Fama-French momentum (UMD) | -2.1 pts | 7/16 | -2.8 | -1.1 | 86% | -0.91 | 0.819 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -3.4 | -1.8 | 84% | -1.22 | 0.888 | 1.000 | - |
| Fama-French profitability (RMW) | -2.8 pts | 5/16 | -1.7 | -3.8 | 31% | -1.86 | 0.969 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.3 pts | 7/16 | -1.8 | -4.6 | 47% | -1.19 | 0.883 | 1.000 | - |

Best published configuration: **App four-signal mix**, +3.9 points
a year after costs, 10/16 years, t +1.71,
p after correction 0.617.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.5 pts | 11/16 | +2.8 | +4.3 | 35% | +1.79 | 0.037 | 0.849 | +0.039 |
| shareholder yield | +2.7 pts | 11/16 | +3.0 | +2.5 | 55% | +1.72 | 0.043 | 0.985 | +0.073 |
| accruals | +2.5 pts | 10/16 | +2.5 | +2.8 | 57% | +1.72 | 0.042 | 0.975 | +0.027 |
| low net operating assets | +2.1 pts | 9/16 | +2.5 | +1.7 | 27% | +1.30 | 0.097 | 1.000 | +0.061 |
| earnings yield | +2.0 pts | 11/16 | +1.0 | +3.1 | 44% | +1.32 | 0.093 | 1.000 | +0.053 |
| ROIC | +1.2 pts | 8/16 | +0.4 | +2.1 | 34% | +0.94 | 0.173 | 1.000 | +0.023 |

Best single: **book/market**, +3.5 points, t +1.79, p after correction 0.849.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG | +3.8 pts | 12/16 | +3.4 | +4.5 | 87% | +2.35 | 0.009 | 1.000 | - |
| earnings yield + low PEG | +3.6 pts | 12/16 | +2.9 | +4.7 | 83% | +2.37 | 0.009 | 1.000 | - |
| book/market + accruals | +3.5 pts | 10/16 | +3.1 | +4.1 | 47% | +1.86 | 0.032 | 1.000 | - |
| book/market + Ohlson O | +3.5 pts | 11/16 | +2.5 | +4.6 | 39% | +1.70 | 0.045 | 1.000 | - |
| low PEG + low net operating assets | +3.5 pts | 10/16 | +5.4 | +1.9 | 83% | +2.08 | 0.019 | 1.000 | - |
| book/market + cash flow/assets | +3.3 pts | 10/16 | +2.3 | +4.5 | 41% | +1.95 | 0.026 | 1.000 | - |
| book/market + gross profit/assets | +3.2 pts | 12/16 | +5.1 | +1.7 | 37% | +2.01 | 0.022 | 1.000 | - |
| book/market + gross margin | +3.2 pts | 13/16 | +4.5 | +2.2 | 38% | +2.31 | 0.011 | 1.000 | - |

Best pair: **shareholder yield + low PEG**, +3.8 points, t +2.35, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market + accruals + low net operating assets | +4.6 pts | 11/16 | +3.7 | +5.7 | 48% | +2.43 | 0.008 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +4.4 pts | 12/16 | +3.3 | +5.9 | 84% | +3.05 | 0.001 | 1.000 | - |
| Piotroski + shareholder yield + low PEG | +4.3 pts | 12/15 | +5.3 | +3.8 | 89% | +3.17 | 0.001 | 1.000 | - |
| book/market + accruals + free cash flow/assets | +4.3 pts | 12/16 | +4.1 | +4.7 | 54% | +2.76 | 0.003 | 1.000 | - |
| book/market + accruals + gross margin | +3.9 pts | 12/16 | +4.8 | +3.2 | 45% | +3.28 | 0.001 | 0.916 | - |
| earnings yield + low PEG + ROIC | +3.9 pts | 12/16 | +3.3 | +4.8 | 79% | +2.68 | 0.004 | 1.000 | - |
| book/market + accruals + ROIC | +3.8 pts | 11/16 | +2.4 | +5.3 | 53% | +2.35 | 0.009 | 1.000 | - |
| book/market + earnings yield + gross profit/assets | +3.7 pts | 10/16 | +4.1 | +3.4 | 43% | +2.52 | 0.006 | 1.000 | - |

Best triple: **book/market + accruals + low net operating assets**, +4.6 points, t +2.43, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 15.1% | - | - |
| App four-signal mix | 19.7% | 15.8% | 14.1% | +5.6 pts |
| Piotroski + shareholder yield + low PEG | 17.0% | 12.7% | 13.9% | +3.2 pts |
| Earnings yield + low NOA + FCF/assets | 18.3% | 15.4% | 14.1% | +4.2 pts |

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
| low PEG + one-month reversal + low net operating assets | +7.2 | -1.8 | **no** |
| book/market + low PEG + one-month reversal | +6.9 | -0.8 | **no** |
| book/market + shareholder yield + one-month reversal | +6.1 | -1.0 | **no** |
| earnings yield + low PEG + one-month reversal | +6.0 | +0.6 | yes |
| low PEG + one-month reversal + MAX lottery | +5.7 | -2.3 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, sorted by spread.
