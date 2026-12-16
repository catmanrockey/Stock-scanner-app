# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P MidCap 400, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.06 (shareholder yield), and book/market is +0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.7 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -0.2 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -0.1 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,700 company-years over 472 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Shareholder yield (Boudoukh) | +3.4 pts | 8/14 | -0.4 | +6.5 | 60% | +1.59 | 0.056 | 0.787 | - |
| Graham value (B/M + E/P) | +2.1 pts | 9/14 | +3.7 | +1.1 | 45% | +1.26 | 0.103 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.9 pts | 7/14 | +1.0 | +1.0 | 46% | +0.78 | 0.217 | 1.000 | - |
| Fama-French value (B/M) | +0.7 pts | 8/14 | +2.3 | -0.3 | 39% | +0.66 | 0.254 | 1.000 | - |
| Quality (ROA + gross profit) | +0.0 pts | 8/14 | +1.5 | -0.9 | 41% | +0.02 | 0.494 | 1.000 | - |
| Fama-French momentum (UMD) | -0.1 pts | 6/14 | -0.6 | +0.6 | 86% | +0.08 | 0.467 | 1.000 | - |
| Fama-French profitability (RMW) | -0.2 pts | 8/14 | -1.2 | +0.7 | 33% | +0.08 | 0.469 | 1.000 | - |
| App four-signal mix | -0.8 pts | 6/14 | -1.1 | -0.5 | 51% | -0.14 | 0.554 | 1.000 | - |
| Piotroski F-score value | -1.4 pts | 7/14 | +1.0 | -3.0 | 69% | -0.48 | 0.685 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -1.7 pts | 5/14 | -2.1 | -1.3 | 49% | -0.62 | 0.732 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.0 pts | 5/14 | +0.0 | -3.3 | 48% | -0.89 | 0.813 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.4 pts | 6/14 | -3.4 | -1.4 | 84% | -1.23 | 0.890 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -2.8 pts | 6/14 | -2.9 | -2.5 | 48% | -0.77 | 0.780 | 1.000 | - |
| App six-signal mix | -3.7 pts | 4/14 | -5.1 | -2.4 | 62% | -1.31 | 0.905 | 1.000 | - |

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

Best published configuration: **Shareholder yield (Boudoukh)**, +3.4 points
a year after costs, 8/14 years, t +1.59,
p after correction 0.787.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield | +3.4 pts | 8/14 | -0.4 | +6.5 | 60% | +1.59 | 0.056 | 1.000 | +0.064 |
| low net operating assets | +2.7 pts | 9/14 | +4.2 | +1.7 | 33% | +1.30 | 0.096 | 1.000 | +0.030 |
| low share issuance | +2.4 pts | 8/14 | +0.1 | +4.3 | 60% | +1.30 | 0.097 | 1.000 | +0.030 |
| accruals | +1.5 pts | 6/14 | -0.2 | +2.9 | 62% | +0.83 | 0.204 | 1.000 | -0.027 |
| ROIC | +1.3 pts | 9/14 | +2.1 | +0.9 | 44% | +0.72 | 0.236 | 1.000 | +0.031 |
| ROA | +1.3 pts | 7/14 | +1.4 | +1.3 | 44% | +0.52 | 0.302 | 1.000 | +0.016 |

Best single: **shareholder yield**, +3.4 points, t +1.59, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance | +4.1 pts | 9/14 | +2.3 | +5.7 | 58% | +1.78 | 0.038 | 1.000 | - |
| low PEG + ROIC | +3.2 pts | 9/14 | -0.2 | +6.0 | 85% | +1.35 | 0.089 | 1.000 | - |
| ROA + low share issuance | +3.0 pts | 9/14 | +2.5 | +3.5 | 51% | +1.76 | 0.039 | 1.000 | - |
| low net operating assets + low share issuance | +2.9 pts | 6/14 | +2.0 | +3.8 | 50% | +1.28 | 0.101 | 1.000 | - |
| low share issuance + ROIC | +2.9 pts | 11/14 | +3.4 | +2.7 | 51% | +1.33 | 0.091 | 1.000 | - |
| book/market + shareholder yield | +2.8 pts | 8/14 | +2.3 | +3.3 | 48% | +1.56 | 0.059 | 1.000 | - |
| momentum + low asset growth | +2.8 pts | 10/14 | -1.0 | +5.9 | 83% | +1.26 | 0.104 | 1.000 | - |
| momentum + low net operating assets | +2.8 pts | 8/14 | +3.4 | +2.5 | 65% | +1.79 | 0.037 | 1.000 | - |

Best pair: **shareholder yield + low share issuance**, +4.1 points, t +1.78, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| momentum + free cash flow/assets + gross margin | +4.3 pts | 10/14 | +6.9 | +2.6 | 58% | +1.65 | 0.049 | 1.000 | - |
| momentum + low asset growth + Altman Z | +4.0 pts | 5/14 | +2.2 | +5.5 | 72% | +1.28 | 0.100 | 1.000 | - |
| shareholder yield + low net operating assets + low share issuance | +3.9 pts | 8/14 | +0.9 | +6.2 | 52% | +1.50 | 0.067 | 1.000 | - |
| low PEG + low net operating assets + ROIC | +3.8 pts | 7/14 | +1.4 | +5.9 | 80% | +1.52 | 0.065 | 1.000 | - |
| book/market + shareholder yield + low share issuance | +3.8 pts | 8/14 | +1.3 | +5.8 | 53% | +1.77 | 0.039 | 1.000 | - |
| MAX lottery + low net operating assets + low share issuance | +3.8 pts | 10/14 | +3.0 | +4.6 | 53% | +1.66 | 0.048 | 1.000 | - |
| shareholder yield + momentum + one-month reversal | +3.7 pts | 11/14 | +3.3 | +4.3 | 72% | +2.92 | 0.002 | 1.000 | - |
| shareholder yield + MAX lottery + low share issuance | +3.7 pts | 10/14 | +1.4 | +5.6 | 61% | +2.03 | 0.021 | 1.000 | - |

Best triple: **momentum + free cash flow/assets + gross margin**, +4.3 points, t +1.65, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 (gross) | 2018-25 (gross) | Both halves positive |
|---|---|---|---|
| momentum 12-1 + free cash flow/assets + gross margin | +7.9 | +0.5 | yes |
| momentum 12-1 + one-month reversal + gross margin | +7.5 | -3.1 | **no** |
| momentum + one-month reversal + gross margin | +7.5 | -3.0 | **no** |
| accruals + momentum 12-1 + gross margin | +7.5 | -0.8 | **no** |
| momentum 12-1 + gross margin + Altman Z | +7.0 | -0.0 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_mid.csv, grouped by family and sorted by spread
  inside each family.
