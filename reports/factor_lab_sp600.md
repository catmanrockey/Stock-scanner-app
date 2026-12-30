# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.06 (book/market), and book/market is +0.06.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.8 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.2 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.6 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 3,240 company-years over 420 names, 2011-2025 of panel_sp600.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French value (B/M) | +3.8 pts | 8/15 | +1.5 | +6.0 | 41% | +1.46 | 0.072 | 1.000 | - |
| Graham value (B/M + E/P) | +0.8 pts | 9/14 | -1.2 | +2.5 | 50% | +0.38 | 0.353 | 1.000 | - |
| App four-signal mix | +0.5 pts | 7/14 | +0.4 | +0.8 | 52% | +0.15 | 0.442 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.5 pts | 9/14 | -1.8 | +2.5 | 52% | +0.19 | 0.426 | 1.000 | - |
| Shareholder yield (Boudoukh) | +0.5 pts | 7/15 | -0.9 | +1.9 | 56% | +0.40 | 0.346 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -1.0 pts | 7/14 | -1.9 | -0.1 | 50% | +0.21 | 0.417 | 1.000 | - |
| Fama-French profitability (RMW) | -1.2 pts | 7/14 | +1.5 | -3.1 | 36% | -0.12 | 0.547 | 1.000 | - |
| App six-signal mix | -1.6 pts | 8/14 | -3.9 | +0.4 | 64% | -0.79 | 0.784 | 1.000 | - |
| Piotroski F-score value | -1.9 pts | 7/15 | -1.4 | -2.1 | 65% | -0.97 | 0.834 | 1.000 | - |
| Fama-French momentum (UMD) | -2.6 pts | 5/14 | -0.2 | -4.1 | 84% | -1.11 | 0.867 | 1.000 | - |
| Quality (ROA + gross profit) | -3.6 pts | 4/14 | -3.0 | -3.9 | 43% | -1.38 | 0.917 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -4.1 pts | 5/14 | -0.4 | -6.5 | 53% | -1.28 | 0.900 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -4.3 pts | 5/15 | -1.3 | -6.6 | 87% | -1.41 | 0.920 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) (unsteady) | -6.5 pts | 4/15 | -0.7 | -11.0 | 50% | -2.01 | 0.978 | 1.000 | - |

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

Best published configuration: **Fama-French value (B/M)**, +3.8 points
a year after costs, 8/15 years, t +1.46,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.8 pts | 8/15 | +1.5 | +6.0 | 41% | +1.46 | 0.072 | 1.000 | +0.058 |
| accruals | +3.1 pts | 10/15 | +1.7 | +4.7 | 59% | +1.94 | 0.026 | 0.597 | +0.005 |
| low asset growth | +2.9 pts | 8/15 | +2.8 | +3.4 | 70% | +1.72 | 0.043 | 0.992 | +0.010 |
| low PEG | +2.7 pts | 9/14 | +3.0 | +2.7 | 90% | +1.48 | 0.069 | 1.000 | +0.032 |
| free cash flow/assets | +0.9 pts | 10/15 | +3.3 | -1.0 | 52% | +0.13 | 0.449 | 1.000 | +0.017 |
| earnings yield | +0.6 pts | 9/14 | -1.4 | +2.4 | 52% | +0.33 | 0.371 | 1.000 | +0.027 |

Best single: **book/market**, +3.8 points, t +1.46, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + free cash flow/assets | +6.7 pts | 12/14 | +4.9 | +8.3 | 82% | +2.81 | 0.002 | 0.617 | - |
| low PEG + cash flow/assets | +5.4 pts | 10/14 | +1.3 | +8.8 | 82% | +2.30 | 0.011 | 1.000 | - |
| low PEG + low share issuance | +4.9 pts | 13/14 | +3.9 | +5.9 | 86% | +3.79 | 0.000 | 0.019 | - |
| shareholder yield + low PEG | +4.8 pts | 10/14 | +5.9 | +4.3 | 85% | +2.21 | 0.014 | 1.000 | - |
| book/market + Ohlson O (unsteady) | +4.6 pts | 9/14 | +0.1 | +8.3 | 41% | +1.80 | 0.036 | 1.000 | - |
| low net operating assets + gross margin | +4.5 pts | 9/14 | +6.3 | +3.2 | 40% | +1.39 | 0.083 | 1.000 | - |
| book/market + accruals (unsteady) | +4.3 pts | 10/15 | -0.3 | +8.5 | 53% | +1.85 | 0.032 | 1.000 | - |
| low PEG + ROIC (unsteady) | +3.9 pts | 9/14 | -1.4 | +8.3 | 83% | +1.58 | 0.057 | 1.000 | - |

Best pair: **low PEG + free cash flow/assets**, +6.7 points, t +2.81, p after correction 0.617.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| earnings yield + low PEG + gross margin | +8.5 pts | 9/10 | +12.7 | +7.7 | 84% | +2.82 | 0.002 | 1.000 | - |
| low PEG + ROIC + Altman Z | +7.6 pts | 8/10 | +1.6 | +9.3 | 83% | +2.44 | 0.007 | 1.000 | - |
| earnings yield + gross profit/assets + low PEG | +7.3 pts | 7/10 | +9.3 | +7.0 | 75% | +1.65 | 0.049 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +7.1 pts | 11/13 | +3.9 | +9.5 | 82% | +3.14 | 0.001 | 1.000 | - |
| earnings yield + low PEG + Altman Z (unsteady) | +7.0 pts | 8/11 | -0.6 | +10.2 | 81% | +2.02 | 0.022 | 1.000 | - |
| shareholder yield + low PEG + Altman Z (unsteady) | +6.9 pts | 9/13 | -5.6 | +15.4 | 79% | +1.92 | 0.027 | 1.000 | - |
| low PEG + low net operating assets + Altman Z | +6.6 pts | 8/11 | +2.8 | +8.3 | 85% | +2.14 | 0.016 | 1.000 | - |
| earnings yield + shareholder yield + low PEG | +6.6 pts | 11/14 | +6.5 | +6.9 | 85% | +4.56 | 0.000 | 0.005 | - |

Best triple: **earnings yield + low PEG + gross margin**, +8.5 points, t +2.82, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 (gross) | 2018-25 (gross) | Both halves positive |
|---|---|---|---|
| earnings yield + low PEG + gross margin | +12.7 | +7.7 | yes |
| Ohlson O + low PEG + low net operating assets | +11.0 | +2.4 | yes |
| accruals + momentum + gross margin | +10.1 | -2.1 | **no** |
| accruals + momentum 12-1 + gross margin | +9.3 | -2.9 | **no** |
| low PEG + ROIC + gross margin | +9.3 | +4.5 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_sp600.csv, grouped by family and sorted by spread
  inside each family.
