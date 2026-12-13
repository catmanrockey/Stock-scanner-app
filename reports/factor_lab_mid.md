# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P MidCap 400, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (shareholder yield), and book/market is +0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.6 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +0.6 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -0.0 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,572 company-years over 428 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Shareholder yield (Boudoukh) | +3.7 pts | 8/14 | +0.2 | +6.5 | 60% | +1.69 | 0.045 | 0.634 | - |
| Graham value (B/M + E/P) | +2.4 pts | 10/14 | +3.6 | +1.6 | 44% | +1.38 | 0.084 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.9 pts | 7/14 | +0.9 | +1.1 | 45% | +0.77 | 0.222 | 1.000 | - |
| Fama-French value (B/M) | +0.6 pts | 7/14 | +2.0 | -0.2 | 40% | +0.63 | 0.263 | 1.000 | - |
| Fama-French profitability (RMW) | +0.6 pts | 8/14 | +0.6 | +0.7 | 33% | +0.32 | 0.376 | 1.000 | - |
| App four-signal mix | +0.2 pts | 8/14 | +1.5 | -0.5 | 51% | +0.28 | 0.388 | 1.000 | - |
| Fama-French momentum (UMD) | -0.0 pts | 7/14 | -0.6 | +0.7 | 87% | +0.10 | 0.460 | 1.000 | - |
| Quality (ROA + gross profit) | -0.1 pts | 8/14 | +1.9 | -1.4 | 41% | -0.05 | 0.519 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -1.0 pts | 5/14 | -0.6 | -1.2 | 50% | -0.41 | 0.661 | 1.000 | - |
| Piotroski F-score value | -2.2 pts | 7/14 | +0.5 | -3.8 | 68% | -0.81 | 0.791 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.3 pts | 5/14 | -0.8 | -3.3 | 47% | -0.98 | 0.837 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.6 pts | 6/14 | -4.0 | -1.3 | 84% | -1.28 | 0.900 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -2.6 pts | 7/14 | -2.6 | -2.4 | 47% | -0.74 | 0.770 | 1.000 | - |
| App six-signal mix | -2.7 pts | 4/14 | -1.8 | -3.1 | 61% | -0.95 | 0.829 | 1.000 | - |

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

Best published configuration: **Shareholder yield (Boudoukh)**, +3.7 points
a year after costs, 8/14 years, t +1.69,
p after correction 0.634.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield | +3.7 pts | 8/14 | +0.2 | +6.5 | 60% | +1.69 | 0.045 | 1.000 | +0.068 |
| low net operating assets | +2.8 pts | 9/14 | +4.4 | +1.8 | 32% | +1.34 | 0.090 | 1.000 | +0.033 |
| accruals | +2.4 pts | 8/14 | +2.6 | +2.6 | 63% | +1.23 | 0.109 | 1.000 | -0.005 |
| low share issuance | +2.2 pts | 7/14 | -0.3 | +4.3 | 59% | +1.21 | 0.113 | 1.000 | +0.031 |
| ROIC | +1.8 pts | 9/14 | +3.1 | +1.1 | 44% | +1.01 | 0.156 | 1.000 | +0.038 |
| earnings yield | +1.3 pts | 8/14 | +1.1 | +1.7 | 46% | +0.88 | 0.188 | 1.000 | +0.020 |

Best single: **shareholder yield**, +3.7 points, t +1.69, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance | +4.1 pts | 9/14 | +2.6 | +5.4 | 57% | +1.77 | 0.038 | 1.000 | - |
| free cash flow/assets + gross margin (unsteady) | +3.5 pts | 8/14 | +8.4 | +0.2 | 41% | +1.03 | 0.152 | 1.000 | - |
| cash flow/assets + gross margin | +3.1 pts | 10/14 | +7.4 | +0.2 | 41% | +0.97 | 0.166 | 1.000 | - |
| ROA + gross margin | +3.0 pts | 10/14 | +7.5 | +0.1 | 42% | +1.16 | 0.123 | 1.000 | - |
| momentum + low asset growth | +3.0 pts | 10/14 | -1.3 | +6.6 | 82% | +1.20 | 0.114 | 1.000 | - |
| low PEG + ROIC | +3.0 pts | 9/14 | +0.0 | +5.5 | 85% | +1.32 | 0.094 | 1.000 | - |
| low share issuance + ROIC | +2.9 pts | 10/14 | +2.9 | +3.0 | 50% | +1.39 | 0.083 | 1.000 | - |
| Piotroski + momentum 12-1 | +2.8 pts | 9/14 | +2.2 | +3.5 | 77% | +1.15 | 0.125 | 1.000 | - |

Best pair: **shareholder yield + low share issuance**, +4.1 points, t +1.77, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| momentum + free cash flow/assets + gross margin | +4.9 pts | 10/14 | +8.3 | +2.6 | 59% | +1.94 | 0.026 | 1.000 | - |
| shareholder yield + low net operating assets + low share issuance | +4.2 pts | 8/14 | +1.7 | +6.2 | 52% | +1.61 | 0.054 | 1.000 | - |
| momentum + low asset growth + Altman Z | +4.2 pts | 8/14 | +2.7 | +5.5 | 72% | +1.38 | 0.084 | 1.000 | - |
| shareholder yield + low share issuance + Altman Z | +4.0 pts | 11/14 | +3.5 | +4.6 | 53% | +3.25 | 0.001 | 1.000 | - |
| book/market + shareholder yield + low share issuance | +3.9 pts | 8/14 | +1.8 | +5.7 | 53% | +1.86 | 0.032 | 1.000 | - |
| shareholder yield + MAX lottery + low share issuance | +3.9 pts | 10/14 | +1.6 | +5.9 | 61% | +2.17 | 0.015 | 1.000 | - |
| shareholder yield + near 52w high + Altman Z | +3.7 pts | 10/14 | +3.0 | +4.3 | 61% | +1.42 | 0.078 | 1.000 | - |
| momentum 12-1 + free cash flow/assets + gross margin | +3.6 pts | 9/14 | +6.8 | +1.6 | 60% | +1.55 | 0.060 | 1.000 | - |

Best triple: **momentum + free cash flow/assets + gross margin**, +4.9 points, t +1.94, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| Ohlson O + one-month reversal + gross margin | +8.9 | -1.9 | **no** |
| free cash flow/assets + gross margin | +8.4 | +0.2 | yes |
| momentum + free cash flow/assets + gross margin | +8.3 | +2.6 | yes |
| low PEG + one-month reversal + gross margin | +8.1 | -7.4 | **no** |
| gross profit/assets + cash flow/assets + gross margin | +7.9 | -1.6 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_mid.csv, grouped by family and sorted by spread
  inside each family.
