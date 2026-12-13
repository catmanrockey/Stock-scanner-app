# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.04 (low share issuance), and book/market is +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +2.4 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -0.2 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.6 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 3,265 company-years over 414 names, 2011-2025 of panel_sp600.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French value (B/M) | +2.4 pts | 7/15 | +0.2 | +4.5 | 41% | +1.13 | 0.130 | 1.000 | - |
| Graham value (B/M + E/P) | +0.6 pts | 8/15 | +0.9 | +0.6 | 44% | +0.50 | 0.308 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +0.5 pts | 9/15 | +3.8 | -2.1 | 48% | +0.60 | 0.276 | 1.000 | - |
| Fama-French profitability (RMW) | -0.2 pts | 7/15 | +2.4 | -2.3 | 38% | +0.33 | 0.369 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | -0.9 pts | 5/15 | -1.4 | -0.3 | 49% | -0.44 | 0.669 | 1.000 | - |
| App four-signal mix | -0.9 pts | 7/15 | -1.4 | -0.2 | 51% | -0.21 | 0.584 | 1.000 | - |
| Shareholder yield (Boudoukh) | -1.9 pts | 6/15 | -1.7 | -1.9 | 54% | -0.96 | 0.830 | 1.000 | - |
| Piotroski F-score value | -2.4 pts | 5/15 | -3.6 | -1.0 | 68% | -1.55 | 0.940 | 1.000 | - |
| Quality (ROA + gross profit) | -2.6 pts | 7/15 | -2.1 | -2.8 | 45% | -0.86 | 0.806 | 1.000 | - |
| Fama-French momentum (UMD) | -2.6 pts | 5/14 | -0.5 | -3.9 | 84% | -1.17 | 0.879 | 1.000 | - |
| App six-signal mix | -3.9 pts | 3/15 | -1.1 | -6.1 | 65% | -2.29 | 0.989 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -4.2 pts | 5/15 | -1.9 | -6.0 | 53% | -1.68 | 0.953 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -4.7 pts | 6/15 | -2.1 | -6.6 | 86% | -1.55 | 0.939 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) (unsteady) | -6.2 pts | 6/15 | +0.2 | -11.4 | 50% | -1.87 | 0.969 | 1.000 | - |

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

Best published configuration: **Fama-French value (B/M)**, +2.4 points
a year after costs, 7/15 years, t +1.13,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| accruals | +2.8 pts | 10/15 | +1.3 | +4.4 | 59% | +1.57 | 0.059 | 1.000 | +0.015 |
| low asset growth | +2.7 pts | 8/15 | +1.6 | +3.9 | 71% | +1.50 | 0.067 | 1.000 | +0.004 |
| book/market | +2.4 pts | 7/15 | +0.2 | +4.5 | 41% | +1.13 | 0.130 | 1.000 | +0.021 |
| low PEG | +2.4 pts | 6/14 | +0.8 | +3.8 | 86% | +1.16 | 0.123 | 1.000 | +0.020 |
| free cash flow/assets | +2.0 pts | 10/15 | +2.8 | +1.5 | 51% | +0.92 | 0.180 | 1.000 | +0.020 |
| cash flow/assets | +0.9 pts | 7/15 | +1.6 | +0.5 | 48% | +0.44 | 0.332 | 1.000 | +0.010 |

Best single: **accruals**, +2.8 points, t +1.57, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + free cash flow/assets | +7.2 pts | 9/14 | +5.3 | +8.9 | 82% | +2.33 | 0.010 | 1.000 | - |
| low PEG + cash flow/assets | +5.1 pts | 8/14 | +1.8 | +7.8 | 82% | +1.68 | 0.047 | 1.000 | - |
| ROA + low PEG | +4.7 pts | 9/14 | +0.9 | +7.8 | 81% | +1.80 | 0.036 | 1.000 | - |
| low net operating assets + gross margin | +4.2 pts | 10/15 | +5.2 | +3.4 | 38% | +1.77 | 0.038 | 1.000 | - |
| low PEG + ROIC | +3.8 pts | 10/14 | +1.0 | +6.1 | 81% | +2.29 | 0.011 | 1.000 | - |
| accruals + gross margin | +3.8 pts | 11/15 | +4.4 | +3.4 | 47% | +1.93 | 0.027 | 1.000 | - |
| shareholder yield + Altman Z | +3.7 pts | 9/14 | +3.0 | +4.5 | 52% | +1.61 | 0.053 | 1.000 | - |
| accruals + one-month reversal | +3.7 pts | 9/15 | +3.9 | +3.8 | 76% | +1.60 | 0.055 | 1.000 | - |

Best pair: **low PEG + free cash flow/assets**, +7.2 points, t +2.33, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + low share issuance + free cash flow/assets | +6.0 pts | 9/14 | +6.4 | +6.0 | 84% | +2.38 | 0.009 | 1.000 | - |
| Ohlson O + low PEG + low net operating assets | +6.0 pts | 11/14 | +3.6 | +8.0 | 81% | +2.77 | 0.003 | 1.000 | - |
| book/market + Ohlson O + low PEG (unsteady) | +5.7 pts | 9/14 | +1.1 | +9.4 | 85% | +2.00 | 0.023 | 1.000 | - |
| low PEG + cash flow/assets + free cash flow/assets | +5.6 pts | 9/14 | +3.7 | +7.3 | 79% | +1.88 | 0.030 | 1.000 | - |
| shareholder yield + low PEG + Altman Z (unsteady) | +5.6 pts | 11/14 | -0.2 | +10.3 | 81% | +2.07 | 0.019 | 1.000 | - |
| book/market + accruals + low share issuance | +5.6 pts | 11/15 | +2.3 | +8.8 | 62% | +2.19 | 0.014 | 1.000 | - |
| low PEG + free cash flow/assets + ROIC | +5.4 pts | 10/14 | +4.0 | +6.6 | 76% | +2.55 | 0.005 | 1.000 | - |
| low PEG + momentum 12-1 + free cash flow/assets | +5.3 pts | 8/14 | +2.7 | +7.5 | 82% | +1.73 | 0.042 | 1.000 | - |

Best triple: **low PEG + low share issuance + free cash flow/assets**, +6.0 points, t +2.38, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| gross profit/assets + shareholder yield + low PEG | +12.2 | +3.4 | yes |
| accruals + momentum + gross margin | +8.1 | -2.3 | **no** |
| earnings yield + gross profit/assets + low PEG | +7.9 | +3.7 | yes |
| accruals + momentum 12-1 + gross margin | +7.8 | -2.5 | **no** |
| low PEG + one-month reversal + low net operating assets | +7.6 | +0.3 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_sp600.csv, grouped by family and sorted by spread
  inside each family.
