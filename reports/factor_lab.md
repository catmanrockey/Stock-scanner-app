# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison, and
it sits in the same weak range as the published factors: value +0.04, quality +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.2 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -2.6 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.1 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,553 company-years over 488 names, 2010-2025.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +4.5 pts | 10/16 | +3.2 | +5.9 | 46% | +1.92 | 0.027 | 0.383 | - |
| Fama-French value (B/M) | +3.2 pts | 10/16 | +2.4 | +4.2 | 35% | +1.66 | 0.049 | 0.681 | - |
| Graham value (B/M + E/P) | +3.0 pts | 9/16 | +2.4 | +3.7 | 41% | +1.69 | 0.045 | 0.634 | - |
| Shareholder yield (Boudoukh) | +2.8 pts | 11/16 | +3.2 | +2.7 | 55% | +1.82 | 0.035 | 0.486 | - |
| Piotroski F-score value | +2.3 pts | 10/16 | +3.2 | +1.6 | 67% | +1.50 | 0.067 | 0.936 | - |
| Barra-style value (B/P, E/P, S/Y) | +2.1 pts | 10/16 | +2.7 | +1.8 | 45% | +1.27 | 0.102 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.7 pts | 8/16 | +1.6 | +1.9 | 40% | +0.84 | 0.202 | 1.000 | - |
| Quality growth (ROA + gross profit) | +0.4 pts | 8/16 | -1.7 | +2.7 | 37% | +0.09 | 0.464 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.2 pts | 10/16 | +1.5 | -0.8 | 43% | +0.16 | 0.437 | 1.000 | - |
| App six-signal mix | +0.0 pts | 7/16 | +0.9 | -0.6 | 54% | -0.03 | 0.513 | 1.000 | - |
| Fama-French momentum (UMD) | -2.1 pts | 7/16 | -2.9 | -1.1 | 87% | -0.91 | 0.819 | 1.000 | - |
| Fama-French profitability (RMW) | -2.6 pts | 6/16 | -1.6 | -3.5 | 31% | -1.78 | 0.963 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -3.7 | -1.5 | 84% | -1.17 | 0.879 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.5 pts | 7/16 | -2.1 | -4.6 | 46% | -1.23 | 0.890 | 1.000 | - |

Best published configuration: **App four-signal mix**, +4.5 points
a year after costs, 10/16 years, t +1.92,
p after correction 0.383.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.2 pts | 10/16 | +2.4 | +4.2 | 35% | +1.66 | 0.049 | 1.000 | +0.037 |
| shareholder yield | +2.8 pts | 11/16 | +3.2 | +2.7 | 55% | +1.82 | 0.035 | 0.798 | +0.071 |
| accruals | +2.7 pts | 10/16 | +2.5 | +3.1 | 57% | +1.80 | 0.036 | 0.820 | +0.029 |
| earnings yield | +2.0 pts | 10/16 | +0.7 | +3.5 | 44% | +1.31 | 0.095 | 1.000 | +0.053 |
| low net operating assets | +1.9 pts | 9/16 | +2.3 | +1.6 | 27% | +1.23 | 0.110 | 1.000 | +0.059 |
| ROIC | +1.3 pts | 8/16 | +0.7 | +2.1 | 34% | +1.09 | 0.139 | 1.000 | +0.022 |

Best single: **book/market**, +3.2 points, t +1.66, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG | +3.9 pts | 12/16 | +3.4 | +4.7 | 87% | +2.39 | 0.008 | 1.000 | - |
| book/market + accruals | +3.9 pts | 11/16 | +3.1 | +4.8 | 47% | +2.00 | 0.023 | 1.000 | - |
| earnings yield + low PEG | +3.8 pts | 12/16 | +2.7 | +5.1 | 84% | +2.43 | 0.008 | 1.000 | - |
| book/market + cash flow/assets | +3.5 pts | 10/16 | +2.3 | +4.9 | 41% | +2.08 | 0.019 | 1.000 | - |
| book/market + Ohlson O | +3.3 pts | 11/16 | +2.3 | +4.6 | 38% | +1.62 | 0.053 | 1.000 | - |
| low PEG + low net operating assets | +3.1 pts | 10/16 | +4.9 | +1.7 | 84% | +1.86 | 0.031 | 1.000 | - |
| book/market + gross profit/assets | +3.1 pts | 10/16 | +5.1 | +1.3 | 37% | +1.88 | 0.030 | 1.000 | - |
| accruals + low net operating assets | +3.0 pts | 12/16 | +3.9 | +2.3 | 53% | +2.49 | 0.006 | 1.000 | - |

Best pair: **shareholder yield + low PEG**, +3.9 points, t +2.39, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Piotroski + shareholder yield + low PEG | +4.7 pts | 12/15 | +5.2 | +4.7 | 89% | +3.44 | 0.000 | 0.507 | - |
| book/market + accruals + low net operating assets | +4.6 pts | 11/16 | +3.9 | +5.4 | 48% | +2.36 | 0.009 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +4.3 pts | 12/16 | +2.9 | +6.0 | 83% | +2.95 | 0.002 | 1.000 | - |
| book/market + accruals + free cash flow/assets | +4.3 pts | 11/16 | +4.0 | +4.7 | 54% | +2.75 | 0.003 | 1.000 | - |
| book/market + accruals + gross margin | +4.2 pts | 11/16 | +5.0 | +3.6 | 45% | +3.01 | 0.001 | 1.000 | - |
| earnings yield + low PEG + ROIC | +4.0 pts | 12/16 | +3.0 | +5.4 | 79% | +2.68 | 0.004 | 1.000 | - |
| book/market + accruals + ROIC | +3.9 pts | 11/16 | +2.3 | +5.7 | 54% | +2.42 | 0.008 | 1.000 | - |
| book/market + gross profit/assets + cash flow/assets | +3.9 pts | 11/16 | +4.6 | +3.4 | 38% | +2.94 | 0.002 | 1.000 | - |

Best triple: **Piotroski + shareholder yield + low PEG**, +4.7 points, t +3.44, p after correction 0.507.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 15.2% | - | - |
| App four-signal mix | 20.5% | 16.0% | 14.1% | +6.4 pts |
| Piotroski + shareholder yield + low PEG | 17.7% | 13.0% | 13.9% | +3.8 pts |
| Earnings yield + low NOA + FCF/assets | 18.8% | 15.5% | 14.1% | +4.7 pts |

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
| accruals + shareholder yield + one-month reversal | +6.3 | -0.1 | **no** |
| book/market + shareholder yield + one-month reversal | +6.2 | -1.2 | **no** |
| book/market + low PEG + one-month reversal | +6.1 | -0.4 | **no** |
| low PEG + MAX lottery + gross margin | +6.1 | +0.1 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, sorted by spread.
