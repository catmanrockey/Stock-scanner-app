# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 600, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.03 (low share issuance), and book/market is +0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +1.7 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -0.9 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.9 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 3,265 company-years over 423 names, 2011-2025 of panel_sp600.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2011-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French value (B/M) | +1.7 pts | 8/15 | +0.2 | +3.2 | 41% | +0.92 | 0.180 | 1.000 | - |
| App four-signal mix | +1.3 pts | 9/14 | +2.3 | +0.8 | 52% | +0.78 | 0.219 | 1.000 | - |
| Graham value (B/M + E/P) | -0.0 pts | 7/14 | -1.2 | +1.0 | 48% | +0.09 | 0.464 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | -0.1 pts | 8/14 | -1.7 | +1.2 | 54% | -0.00 | 0.500 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.8 pts | 8/14 | -1.1 | -0.4 | 50% | +0.25 | 0.400 | 1.000 | - |
| Fama-French profitability (RMW) | -0.9 pts | 7/14 | +1.9 | -2.8 | 36% | +0.00 | 0.498 | 1.000 | - |
| Shareholder yield (Boudoukh) | -1.4 pts | 4/15 | -3.1 | +0.2 | 56% | -0.32 | 0.626 | 1.000 | - |
| App six-signal mix | -2.3 pts | 8/14 | -3.0 | -1.5 | 66% | -1.00 | 0.842 | 1.000 | - |
| Fama-French momentum (UMD) | -2.9 pts | 6/14 | -0.9 | -4.1 | 84% | -1.27 | 0.898 | 1.000 | - |
| Piotroski F-score value | -3.2 pts | 6/15 | -3.9 | -2.3 | 65% | -1.78 | 0.962 | 1.000 | - |
| Quality (ROA + gross profit) | -3.8 pts | 4/14 | -2.9 | -4.4 | 44% | -1.46 | 0.928 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -3.9 pts | 5/14 | -0.0 | -6.5 | 53% | -1.26 | 0.896 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -4.3 pts | 5/15 | -1.2 | -6.5 | 87% | -1.41 | 0.920 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) (unsteady) | -6.5 pts | 5/15 | -0.7 | -11.2 | 51% | -2.03 | 0.979 | 1.000 | - |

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

Best published configuration: **Fama-French value (B/M)**, +1.7 points
a year after costs, 8/15 years, t +0.92,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2011-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low asset growth | +3.0 pts | 8/15 | +3.1 | +3.2 | 70% | +1.78 | 0.038 | 0.872 | +0.009 |
| accruals | +3.0 pts | 10/15 | +1.5 | +4.5 | 59% | +1.89 | 0.029 | 0.673 | +0.006 |
| low PEG | +2.8 pts | 10/14 | +3.1 | +2.8 | 90% | +1.83 | 0.034 | 0.772 | +0.025 |
| book/market | +1.7 pts | 8/15 | +0.2 | +3.2 | 41% | +0.92 | 0.180 | 1.000 | +0.021 |
| free cash flow/assets | +0.9 pts | 10/15 | +3.3 | -0.9 | 52% | +0.14 | 0.446 | 1.000 | +0.016 |
| ROA | +0.6 pts | 6/15 | +0.3 | +1.0 | 47% | -0.05 | 0.521 | 1.000 | +0.000 |

Best single: **low asset growth**, +3.0 points, t +1.78, p after correction 0.872.

## Best pairs

| Method | Spread after costs | Years beaten | 2011-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + free cash flow/assets | +6.0 pts | 10/14 | +3.6 | +8.0 | 85% | +2.15 | 0.016 | 1.000 | - |
| low PEG + cash flow/assets | +5.3 pts | 9/14 | +1.5 | +8.5 | 84% | +2.08 | 0.019 | 1.000 | - |
| low PEG + low share issuance | +4.7 pts | 12/14 | +5.1 | +4.7 | 88% | +2.89 | 0.002 | 0.480 | - |
| low net operating assets + gross margin | +4.0 pts | 10/14 | +6.6 | +2.3 | 40% | +1.29 | 0.098 | 1.000 | - |
| shareholder yield + Altman Z | +4.0 pts | 9/14 | +1.8 | +5.8 | 56% | +1.51 | 0.065 | 1.000 | - |
| ROA + low PEG | +3.9 pts | 8/14 | +1.0 | +6.3 | 85% | +1.61 | 0.054 | 1.000 | - |
| accruals + low net operating assets | +3.4 pts | 9/14 | +1.8 | +4.8 | 62% | +1.99 | 0.024 | 1.000 | - |
| accruals + low asset growth | +3.4 pts | 11/15 | +3.9 | +3.2 | 66% | +1.93 | 0.027 | 1.000 | - |

Best pair: **low PEG + free cash flow/assets**, +6.0 points, t +2.15, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2011-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| earnings yield + gross profit/assets + low PEG | +7.4 pts | 7/10 | +3.4 | +8.6 | 78% | +1.76 | 0.039 | 1.000 | - |
| low PEG + low share issuance + ROIC | +7.3 pts | 10/14 | +8.7 | +6.6 | 85% | +2.68 | 0.004 | 1.000 | - |
| ROA + low PEG + low share issuance | +6.3 pts | 11/14 | +4.3 | +8.1 | 84% | +3.08 | 0.001 | 1.000 | - |
| low PEG + low share issuance + free cash flow/assets | +6.3 pts | 11/14 | +5.0 | +7.5 | 84% | +2.97 | 0.001 | 1.000 | - |
| low PEG + low net operating assets + Altman Z | +6.3 pts | 8/11 | +1.9 | +8.3 | 84% | +1.99 | 0.023 | 1.000 | - |
| ROA + low PEG + low net operating assets | +6.2 pts | 10/14 | +6.1 | +6.5 | 88% | +2.40 | 0.008 | 1.000 | - |
| shareholder yield + low PEG + Altman Z (unsteady) | +6.1 pts | 9/13 | -5.4 | +13.9 | 81% | +1.76 | 0.039 | 1.000 | - |
| momentum + low PEG + low share issuance | +5.9 pts | 9/14 | +3.8 | +7.7 | 87% | +2.49 | 0.006 | 1.000 | - |

Best triple: **earnings yield + gross profit/assets + low PEG**, +7.4 points, t +1.76, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 600 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2011-17, tested on 2018-2025

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2011-17 (gross) | 2018-2025 (gross) | Both halves positive |
|---|---|---|---|
| low PEG + low net operating assets + gross margin | +11.8 | +3.7 | yes |
| accruals + momentum + gross margin | +10.4 | -2.5 | **no** |
| low PEG + one-month reversal + low net operating assets | +10.0 | -0.0 | **no** |
| accruals + momentum 12-1 + gross margin | +9.3 | -3.2 | **no** |
| Ohlson O + low PEG + low net operating assets | +9.3 | +2.5 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_sp600.csv, grouped by family and sorted by spread
  inside each family.
