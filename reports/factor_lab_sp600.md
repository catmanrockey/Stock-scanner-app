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
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +0.4 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.7 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 3,227 company-years over 414 names, 2011-2025 of panel_sp600.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French value (B/M) | +2.4 pts | 7/15 | +0.2 | +4.4 | 40% | +1.15 | 0.126 | 1.000 | - |
| Graham value (B/M + E/P) | +0.5 pts | 8/15 | +0.5 | +0.6 | 45% | +0.42 | 0.336 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +0.4 pts | 8/15 | +2.6 | -1.3 | 48% | +0.53 | 0.297 | 1.000 | - |
| Fama-French profitability (RMW) | +0.4 pts | 7/15 | +2.1 | -0.9 | 38% | +0.50 | 0.310 | 1.000 | - |
| App four-signal mix | -1.1 pts | 7/15 | -2.1 | -0.0 | 54% | -0.42 | 0.662 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | -1.5 pts | 5/15 | -1.3 | -1.4 | 48% | -0.78 | 0.784 | 1.000 | - |
| Shareholder yield (Boudoukh) | -1.9 pts | 5/15 | -1.8 | -1.8 | 56% | -0.78 | 0.783 | 1.000 | - |
| Piotroski F-score value | -2.3 pts | 5/15 | -3.9 | -0.6 | 68% | -1.55 | 0.939 | 1.000 | - |
| Quality (ROA + gross profit) | -2.5 pts | 7/15 | -2.5 | -2.4 | 45% | -0.82 | 0.795 | 1.000 | - |
| Fama-French momentum (UMD) | -2.7 pts | 5/14 | -0.9 | -3.7 | 84% | -1.23 | 0.890 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -4.1 pts | 6/15 | -1.7 | -5.9 | 55% | -1.46 | 0.928 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -4.7 pts | 6/15 | -2.1 | -6.5 | 86% | -1.54 | 0.938 | 1.000 | - |
| App six-signal mix | -5.2 pts | 2/14 | -5.4 | -4.8 | 65% | -2.70 | 0.997 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) (unsteady) | -6.3 pts | 6/15 | +0.3 | -11.6 | 51% | -1.86 | 0.968 | 1.000 | - |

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
a year after costs, 7/15 years, t +1.15,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low asset growth | +3.5 pts | 9/15 | +2.7 | +4.5 | 70% | +1.52 | 0.064 | 1.000 | +0.018 |
| low PEG | +3.3 pts | 7/14 | +2.2 | +4.4 | 86% | +1.54 | 0.062 | 1.000 | +0.024 |
| accruals | +2.8 pts | 10/15 | +1.3 | +4.3 | 59% | +1.57 | 0.058 | 1.000 | +0.013 |
| book/market | +2.4 pts | 7/15 | +0.2 | +4.4 | 40% | +1.15 | 0.126 | 1.000 | +0.021 |
| free cash flow/assets | +1.8 pts | 10/15 | +2.6 | +1.4 | 51% | +0.88 | 0.189 | 1.000 | +0.018 |
| cash flow/assets | +0.9 pts | 7/15 | +1.2 | +0.9 | 49% | +0.52 | 0.301 | 1.000 | +0.009 |

Best single: **low asset growth**, +3.5 points, t +1.52, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + free cash flow/assets | +6.5 pts | 9/14 | +4.8 | +8.0 | 83% | +2.07 | 0.019 | 1.000 | - |
| low PEG + cash flow/assets | +4.7 pts | 8/14 | +1.0 | +7.7 | 83% | +1.59 | 0.056 | 1.000 | - |
| shareholder yield + Altman Z | +4.1 pts | 9/14 | +3.2 | +5.0 | 53% | +1.71 | 0.044 | 1.000 | - |
| accruals + low share issuance | +4.1 pts | 11/15 | +0.4 | +7.6 | 68% | +2.10 | 0.018 | 1.000 | - |
| accruals + gross margin | +3.9 pts | 11/15 | +4.3 | +3.6 | 47% | +1.89 | 0.029 | 1.000 | - |
| low PEG + ROIC | +3.8 pts | 10/14 | +1.3 | +5.9 | 83% | +2.16 | 0.015 | 1.000 | - |
| accruals + low asset growth | +3.6 pts | 10/15 | +2.5 | +4.8 | 66% | +1.59 | 0.055 | 1.000 | - |
| ROA + low PEG | +3.5 pts | 8/14 | -0.6 | +6.9 | 81% | +1.39 | 0.082 | 1.000 | - |

Best pair: **low PEG + free cash flow/assets**, +6.5 points, t +2.07, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG + Altman Z (unsteady) | +7.5 pts | 10/13 | -0.1 | +12.8 | 84% | +2.06 | 0.020 | 1.000 | - |
| earnings yield + gross profit/assets + low PEG | +7.1 pts | 10/14 | +7.8 | +6.8 | 80% | +1.92 | 0.027 | 1.000 | - |
| low PEG + low net operating assets + gross margin | +6.8 pts | 11/13 | +6.3 | +7.4 | 79% | +2.89 | 0.002 | 1.000 | - |
| Ohlson O + low PEG + low net operating assets | +6.5 pts | 11/14 | +3.8 | +8.7 | 81% | +2.73 | 0.003 | 1.000 | - |
| gross profit/assets + low PEG + low net operating assets (unsteady) | +6.4 pts | 10/14 | +1.8 | +10.3 | 78% | +1.90 | 0.028 | 1.000 | - |
| gross profit/assets + shareholder yield + low PEG (unsteady) | +6.2 pts | 6/9 | +17.3 | +5.1 | 83% | +1.36 | 0.087 | 1.000 | - |
| Ohlson O + shareholder yield + low PEG (unsteady) | +6.0 pts | 8/13 | +0.6 | +9.7 | 86% | +2.02 | 0.021 | 1.000 | - |
| book/market + low PEG + Altman Z | +5.9 pts | 10/14 | +1.9 | +9.2 | 90% | +2.01 | 0.022 | 1.000 | - |

Best triple: **shareholder yield + low PEG + Altman Z**, +7.5 points, t +2.06, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| shareholder yield + low PEG + gross margin | +24.0 | +1.9 | yes |
| gross profit/assets + shareholder yield + low PEG | +17.3 | +5.1 | yes |
| accruals + momentum + gross margin | +7.9 | -2.1 | **no** |
| earnings yield + gross profit/assets + low PEG | +7.8 | +6.8 | yes |
| accruals + momentum 12-1 + gross margin | +7.7 | -2.6 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_sp600.csv, grouped by family and sorted by spread
  inside each family.
