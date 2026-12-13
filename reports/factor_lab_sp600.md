# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (book/market), and book/market is +0.07.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +4.7 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -0.6 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -4.8 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,668 company-years over 304 names, 2011-2025 of panel_sp600.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French value (B/M) | +4.7 pts | 9/14 | +3.9 | +5.4 | 39% | +2.12 | 0.017 | 0.237 | - |
| Graham value (B/M + E/P) | +2.4 pts | 8/14 | +2.4 | +2.5 | 47% | +1.36 | 0.087 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC (unsteady) | +2.0 pts | 8/14 | +7.8 | -2.0 | 48% | +1.05 | 0.147 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +1.4 pts | 7/14 | +1.1 | +1.9 | 48% | +0.90 | 0.184 | 1.000 | - |
| Shareholder yield (Boudoukh) | +0.7 pts | 8/14 | +1.3 | +0.4 | 54% | +0.58 | 0.282 | 1.000 | - |
| App four-signal mix | -0.6 pts | 6/14 | -1.3 | +0.1 | 49% | -0.03 | 0.514 | 1.000 | - |
| Fama-French profitability (RMW) | -0.6 pts | 8/14 | +1.0 | -1.7 | 34% | +0.27 | 0.395 | 1.000 | - |
| Piotroski F-score value | -0.9 pts | 7/14 | -1.9 | +0.1 | 68% | -0.31 | 0.620 | 1.000 | - |
| Quality (ROA + gross profit) | -2.2 pts | 7/14 | -3.6 | -1.0 | 41% | -0.64 | 0.738 | 1.000 | - |
| Fama-French momentum (UMD) | -4.8 pts | 3/14 | -3.4 | -5.6 | 85% | -1.93 | 0.973 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -5.0 pts | 4/14 | -5.6 | -4.4 | 48% | -2.44 | 0.993 | 1.000 | - |
| App six-signal mix | -5.5 pts | 3/14 | -6.9 | -4.2 | 63% | -3.15 | 0.999 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) (unsteady) | -6.6 pts | 4/14 | -0.3 | -10.9 | 48% | -2.03 | 0.979 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -7.2 pts | 3/14 | -5.2 | -8.3 | 87% | -2.45 | 0.993 | 1.000 | - |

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

Best published configuration: **Fama-French value (B/M)**, +4.7 points
a year after costs, 9/14 years, t +2.12,
p after correction 0.237.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +4.7 pts | 9/14 | +3.9 | +5.4 | 39% | +2.12 | 0.017 | 0.390 | +0.070 |
| low PEG | +3.9 pts | 8/14 | +4.4 | +3.9 | 85% | +1.75 | 0.040 | 0.915 | +0.033 |
| low asset growth | +3.4 pts | 8/14 | +1.9 | +4.7 | 70% | +1.60 | 0.055 | 1.000 | +0.027 |
| accruals | +2.5 pts | 9/14 | -0.5 | +4.9 | 57% | +1.36 | 0.086 | 1.000 | -0.001 |
| low share issuance | +1.3 pts | 8/14 | +1.3 | +1.6 | 55% | +0.52 | 0.302 | 1.000 | +0.046 |
| shareholder yield | +0.7 pts | 8/14 | +1.3 | +0.4 | 54% | +0.58 | 0.282 | 1.000 | +0.019 |

Best single: **book/market**, +4.7 points, t +2.12, p after correction 0.390.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + free cash flow/assets | +7.0 pts | 8/14 | +7.4 | +6.9 | 84% | +2.17 | 0.015 | 1.000 | - |
| low PEG + gross margin (unsteady) | +5.5 pts | 7/9 | +15.6 | +4.5 | 85% | +2.05 | 0.020 | 1.000 | - |
| accruals + low PEG | +4.4 pts | 10/14 | +4.7 | +4.4 | 86% | +1.75 | 0.040 | 1.000 | - |
| ROA + low PEG | +4.0 pts | 9/14 | +1.0 | +6.6 | 82% | +1.46 | 0.072 | 1.000 | - |
| book/market + low PEG | +4.0 pts | 9/14 | +3.1 | +4.9 | 84% | +2.07 | 0.019 | 1.000 | - |
| low PEG + cash flow/assets | +3.9 pts | 8/14 | +0.8 | +6.5 | 82% | +1.35 | 0.088 | 1.000 | - |
| book/market + accruals | +3.5 pts | 8/14 | +0.2 | +6.2 | 48% | +1.54 | 0.062 | 1.000 | - |
| book/market + low share issuance | +3.5 pts | 9/14 | +1.7 | +5.0 | 51% | +1.96 | 0.025 | 1.000 | - |

Best pair: **low PEG + free cash flow/assets**, +7.0 points, t +2.17, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG + Altman Z (unsteady) | +10.7 pts | 7/8 | +0.0 | +10.8 | 80% | +3.20 | 0.001 | 1.000 | - |
| book/market + low PEG + Altman Z (unsteady) | +9.1 pts | 7/8 | +0.0 | +9.3 | 94% | +1.78 | 0.038 | 1.000 | - |
| low PEG + low net operating assets + Altman Z | +8.6 pts | 7/10 | +10.0 | +8.5 | 82% | +2.51 | 0.006 | 1.000 | - |
| gross profit/assets + ROA + low PEG | +8.4 pts | 7/9 | +14.8 | +7.9 | 78% | +2.20 | 0.014 | 1.000 | - |
| gross profit/assets + low PEG + low net operating assets (unsteady) | +8.2 pts | 6/9 | +19.5 | +7.1 | 79% | +2.38 | 0.009 | 1.000 | - |
| gross profit/assets + shareholder yield + low PEG (unsteady) | +8.2 pts | 6/7 | +0.0 | +8.3 | 80% | +1.89 | 0.029 | 1.000 | - |
| book/market + Ohlson O + low PEG (unsteady) | +8.0 pts | 6/9 | -3.2 | +10.0 | 90% | +1.77 | 0.038 | 1.000 | - |
| Ohlson O + low PEG + low net operating assets (unsteady) | +7.7 pts | 8/10 | +0.7 | +9.9 | 84% | +1.99 | 0.023 | 1.000 | - |

Best triple: **shareholder yield + low PEG + Altman Z**, +10.7 points, t +3.20, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| low PEG + low net operating assets + gross margin | +33.4 | +5.1 | yes |
| low PEG + low share issuance + gross margin | +22.5 | +3.6 | yes |
| gross profit/assets + low PEG + one-month reversal | +19.9 | +3.7 | yes |
| gross profit/assets + low PEG + low net operating assets | +19.5 | +7.1 | yes |
| gross profit/assets + low PEG + free cash flow/assets | +18.9 | +5.5 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_sp600.csv, grouped by family and sorted by spread
  inside each family.
