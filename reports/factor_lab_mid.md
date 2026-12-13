# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison, and
it sits in the same weak range as the published factors: value +0.04, quality +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.9 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +0.7 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | +0.2 pts | yes |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,576 company-years over 426 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Shareholder yield (Boudoukh) | +3.6 pts | 8/14 | +0.2 | +6.4 | 60% | +1.71 | 0.044 | 0.615 | - |
| Graham value (B/M + E/P) | +2.7 pts | 10/14 | +4.3 | +1.7 | 45% | +1.46 | 0.072 | 1.000 | - |
| Fama-French value (B/M) | +0.9 pts | 6/14 | +2.5 | -0.1 | 40% | +0.74 | 0.231 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.7 pts | 7/14 | +0.8 | +0.7 | 45% | +0.67 | 0.253 | 1.000 | - |
| Fama-French profitability (RMW) | +0.7 pts | 8/14 | +1.1 | +0.4 | 32% | +0.36 | 0.360 | 1.000 | - |
| App four-signal mix | +0.7 pts | 8/14 | +2.5 | -0.4 | 51% | +0.43 | 0.332 | 1.000 | - |
| Fama-French momentum (UMD) | +0.2 pts | 6/14 | -0.2 | +0.7 | 86% | +0.17 | 0.432 | 1.000 | - |
| Quality growth (ROA + gross profit) | +0.1 pts | 8/14 | +2.6 | -1.5 | 41% | +0.03 | 0.488 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -1.3 pts | 5/14 | -1.1 | -1.3 | 51% | -0.48 | 0.685 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.4 pts | 5/14 | -0.9 | -3.3 | 47% | -0.98 | 0.838 | 1.000 | - |
| Piotroski F-score value | -2.4 pts | 6/14 | +0.1 | -3.8 | 68% | -0.89 | 0.814 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.5 pts | 6/14 | -3.8 | -1.2 | 83% | -1.25 | 0.895 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -2.6 pts | 6/14 | -2.0 | -2.8 | 47% | -0.76 | 0.776 | 1.000 | - |
| App six-signal mix | -3.1 pts | 4/14 | -2.6 | -3.2 | 62% | -1.17 | 0.879 | 1.000 | - |

Best published configuration: **Shareholder yield (Boudoukh)**, +3.6 points
a year after costs, 8/14 years, t +1.71,
p after correction 0.615.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield | +3.6 pts | 8/14 | +0.2 | +6.4 | 60% | +1.71 | 0.044 | 1.000 | +0.065 |
| low net operating assets | +2.6 pts | 9/14 | +3.9 | +1.8 | 32% | +1.29 | 0.098 | 1.000 | +0.033 |
| accruals | +2.3 pts | 8/14 | +2.3 | +2.6 | 63% | +1.21 | 0.114 | 1.000 | -0.005 |
| low share issuance | +2.3 pts | 7/14 | -0.2 | +4.3 | 59% | +1.23 | 0.110 | 1.000 | +0.027 |
| ROIC | +1.9 pts | 10/14 | +3.3 | +1.0 | 44% | +1.04 | 0.149 | 1.000 | +0.039 |
| ROA | +1.3 pts | 7/14 | +1.2 | +1.5 | 43% | +0.51 | 0.304 | 1.000 | +0.022 |

Best single: **shareholder yield**, +3.6 points, t +1.71, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance | +4.2 pts | 8/14 | +2.6 | +5.6 | 58% | +1.86 | 0.031 | 1.000 | - |
| free cash flow/assets + gross margin | +3.3 pts | 9/14 | +8.0 | +0.2 | 42% | +1.00 | 0.157 | 1.000 | - |
| low PEG + ROIC | +3.2 pts | 9/14 | +0.4 | +5.5 | 84% | +1.36 | 0.087 | 1.000 | - |
| low share issuance + ROIC | +3.0 pts | 9/14 | +2.9 | +3.3 | 50% | +1.44 | 0.076 | 1.000 | - |
| momentum + low asset growth (unsteady) | +3.0 pts | 10/14 | -1.5 | +6.6 | 82% | +1.19 | 0.118 | 1.000 | - |
| Piotroski + momentum 12-1 | +3.0 pts | 9/14 | +2.6 | +3.5 | 76% | +1.24 | 0.107 | 1.000 | - |
| Piotroski + momentum | +2.9 pts | 8/14 | +1.6 | +4.1 | 77% | +1.14 | 0.126 | 1.000 | - |
| book/market + earnings yield | +2.7 pts | 10/14 | +4.3 | +1.7 | 45% | +1.46 | 0.072 | 1.000 | - |

Best pair: **shareholder yield + low share issuance**, +4.2 points, t +1.86, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low net operating assets + low share issuance | +4.2 pts | 8/14 | +1.7 | +6.2 | 53% | +1.61 | 0.054 | 1.000 | - |
| shareholder yield + low share issuance + Altman Z | +4.1 pts | 11/14 | +3.6 | +4.7 | 53% | +2.86 | 0.002 | 1.000 | - |
| momentum + free cash flow/assets + gross margin | +4.0 pts | 9/14 | +6.6 | +2.4 | 60% | +1.64 | 0.050 | 1.000 | - |
| momentum + low asset growth + Altman Z | +3.9 pts | 7/14 | +2.3 | +5.4 | 73% | +1.28 | 0.100 | 1.000 | - |
| shareholder yield + MAX lottery + low share issuance | +3.7 pts | 10/14 | +1.0 | +5.9 | 61% | +2.04 | 0.021 | 1.000 | - |
| shareholder yield + momentum + one-month reversal | +3.7 pts | 10/14 | +3.5 | +4.0 | 73% | +2.77 | 0.003 | 1.000 | - |
| low PEG + low net operating assets + ROIC | +3.6 pts | 7/14 | +1.1 | +5.7 | 81% | +1.48 | 0.070 | 1.000 | - |
| book/market + shareholder yield + low share issuance | +3.5 pts | 8/14 | +1.0 | +5.6 | 52% | +1.74 | 0.041 | 1.000 | - |

Best triple: **shareholder yield + low net operating assets + low share issuance**, +4.2 points, t +1.61, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| Ohlson O + one-month reversal + gross margin | +8.5 | -2.1 | **no** |
| low PEG + one-month reversal + gross margin | +8.3 | -7.4 | **no** |
| gross profit/assets + Ohlson O + one-month reversal | +8.2 | -3.4 | **no** |
| gross profit/assets + cash flow/assets + gross margin | +8.1 | -1.5 | **no** |
| free cash flow/assets + gross margin | +8.0 | +0.2 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, sorted by spread.
