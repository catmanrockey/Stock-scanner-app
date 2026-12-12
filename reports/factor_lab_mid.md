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
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +0.8 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -0.2 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,553 company-years over 421 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Shareholder yield (Boudoukh) | +3.8 pts | 8/14 | +0.5 | +6.4 | 60% | +1.77 | 0.039 | 0.542 | - |
| Graham value (B/M + E/P) | +2.6 pts | 10/14 | +4.1 | +1.8 | 44% | +1.44 | 0.074 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +1.1 pts | 8/14 | +1.1 | +1.2 | 45% | +0.85 | 0.198 | 1.000 | - |
| App four-signal mix | +0.9 pts | 8/14 | +2.6 | -0.0 | 51% | +0.57 | 0.285 | 1.000 | - |
| Fama-French value (B/M) | +0.9 pts | 6/14 | +2.3 | -0.0 | 39% | +0.74 | 0.229 | 1.000 | - |
| Fama-French profitability (RMW) | +0.8 pts | 9/14 | +1.4 | +0.5 | 33% | +0.42 | 0.338 | 1.000 | - |
| Quality growth (ROA + gross profit) | +0.0 pts | 8/14 | +2.3 | -1.4 | 42% | -0.01 | 0.503 | 1.000 | - |
| Fama-French momentum (UMD) | -0.2 pts | 6/14 | -0.6 | +0.3 | 87% | +0.02 | 0.494 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -1.4 pts | 5/14 | -1.3 | -1.2 | 51% | -0.50 | 0.690 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -2.1 pts | 7/14 | -1.4 | -2.4 | 49% | -0.54 | 0.704 | 1.000 | - |
| Piotroski F-score value | -2.4 pts | 6/14 | -0.3 | -3.7 | 69% | -0.93 | 0.823 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.5 pts | 5/14 | -1.0 | -3.4 | 47% | -1.03 | 0.848 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.6 pts | 6/14 | -4.1 | -1.2 | 84% | -1.25 | 0.895 | 1.000 | - |
| App six-signal mix | -2.8 pts | 4/14 | -2.2 | -3.0 | 62% | -1.04 | 0.851 | 1.000 | - |

Best published configuration: **Shareholder yield (Boudoukh)**, +3.8 points
a year after costs, 8/14 years, t +1.77,
p after correction 0.542.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield | +3.8 pts | 8/14 | +0.5 | +6.4 | 60% | +1.77 | 0.039 | 0.890 | +0.065 |
| low net operating assets | +2.6 pts | 9/14 | +3.7 | +1.9 | 32% | +1.30 | 0.097 | 1.000 | +0.035 |
| low share issuance | +2.4 pts | 7/14 | -0.1 | +4.4 | 59% | +1.29 | 0.099 | 1.000 | +0.027 |
| accruals | +2.4 pts | 7/14 | +2.3 | +2.7 | 63% | +1.21 | 0.113 | 1.000 | -0.004 |
| ROIC | +1.7 pts | 10/14 | +2.7 | +1.2 | 44% | +0.96 | 0.169 | 1.000 | +0.040 |
| ROA | +1.3 pts | 7/14 | +1.0 | +1.7 | 43% | +0.51 | 0.305 | 1.000 | +0.023 |

Best single: **shareholder yield**, +3.8 points, t +1.77, p after correction 0.890.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance | +4.1 pts | 9/14 | +2.3 | +5.7 | 57% | +1.83 | 0.033 | 1.000 | - |
| free cash flow/assets + gross margin | +3.8 pts | 9/14 | +8.0 | +1.0 | 43% | +1.32 | 0.093 | 1.000 | - |
| low PEG + ROIC | +3.0 pts | 9/14 | +0.2 | +5.4 | 83% | +1.31 | 0.095 | 1.000 | - |
| momentum + low asset growth (unsteady) | +2.9 pts | 10/14 | -1.5 | +6.5 | 82% | +1.14 | 0.127 | 1.000 | - |
| low share issuance + ROIC | +2.9 pts | 11/14 | +2.5 | +3.4 | 49% | +1.35 | 0.088 | 1.000 | - |
| cash flow/assets + gross margin | +2.8 pts | 9/14 | +7.0 | +0.1 | 42% | +0.92 | 0.178 | 1.000 | - |
| Piotroski + momentum 12-1 | +2.8 pts | 9/14 | +2.4 | +3.4 | 76% | +1.20 | 0.114 | 1.000 | - |
| book/market + shareholder yield | +2.8 pts | 8/14 | +2.0 | +3.5 | 48% | +1.50 | 0.067 | 1.000 | - |

Best pair: **shareholder yield + low share issuance**, +4.1 points, t +1.83, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance + Altman Z | +4.5 pts | 12/14 | +3.9 | +5.1 | 54% | +3.18 | 0.001 | 1.000 | - |
| shareholder yield + low net operating assets + low share issuance | +4.1 pts | 8/14 | +1.4 | +6.3 | 52% | +1.57 | 0.058 | 1.000 | - |
| momentum + free cash flow/assets + gross margin | +3.9 pts | 9/14 | +6.5 | +2.3 | 61% | +1.56 | 0.059 | 1.000 | - |
| shareholder yield + momentum + one-month reversal | +3.8 pts | 11/14 | +3.8 | +4.2 | 73% | +3.03 | 0.001 | 1.000 | - |
| book/market + shareholder yield + low share issuance | +3.8 pts | 8/14 | +1.1 | +6.0 | 51% | +1.85 | 0.032 | 1.000 | - |
| shareholder yield + MAX lottery + low share issuance | +3.7 pts | 10/14 | +0.9 | +6.0 | 61% | +2.03 | 0.021 | 1.000 | - |
| shareholder yield + momentum 12-1 + one-month reversal | +3.7 pts | 10/14 | +5.6 | +2.6 | 75% | +2.76 | 0.003 | 1.000 | - |
| momentum + low asset growth + Altman Z | +3.6 pts | 6/14 | +1.5 | +5.4 | 73% | +1.16 | 0.124 | 1.000 | - |

Best triple: **shareholder yield + low share issuance + Altman Z**, +4.5 points, t +3.18, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| Ohlson O + one-month reversal + gross margin | +9.8 | -2.6 | **no** |
| gross profit/assets + Ohlson O + one-month reversal | +8.4 | -3.0 | **no** |
| free cash flow/assets + gross margin | +8.0 | +1.0 | yes |
| gross profit/assets + cash flow/assets + gross margin | +7.7 | -1.4 | **no** |
| momentum 12-1 + gross margin + Altman Z | +7.5 | +0.1 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, sorted by spread.
