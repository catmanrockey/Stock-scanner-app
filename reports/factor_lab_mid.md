# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P MidCap 400, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (low share issuance), and book/market is +0.03.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.4 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +3.7 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -3.7 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,125 company-years over 639 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Fama-French profitability (RMW) | +3.7 pts | 7/14 | -0.2 | +6.8 | 30% | +1.02 | 0.154 | 1.000 | - |
| Fama-French value (B/M) | +3.4 pts | 8/14 | +2.0 | +4.5 | 34% | +1.05 | 0.146 | 1.000 | - |
| Shareholder yield (Boudoukh) | +2.7 pts | 8/14 | +0.2 | +4.7 | 59% | +1.39 | 0.082 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +1.8 pts | 8/14 | +1.0 | +2.6 | 49% | +1.17 | 0.122 | 1.000 | - |
| Graham value (B/M + E/P) | +0.4 pts | 9/14 | +1.4 | -0.2 | 43% | +0.55 | 0.291 | 1.000 | - |
| App four-signal mix | -0.4 pts | 6/14 | +1.3 | -1.4 | 52% | -0.23 | 0.590 | 1.000 | - |
| Quality (ROA + gross profit) | -1.0 pts | 7/14 | +0.1 | -1.6 | 38% | -0.45 | 0.672 | 1.000 | - |
| Piotroski F-score value | -1.5 pts | 6/14 | -0.1 | -2.3 | 63% | -0.88 | 0.810 | 1.000 | - |
| App six-signal mix | -2.3 pts | 6/14 | -2.9 | -1.7 | 62% | -1.37 | 0.915 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -2.6 pts | 3/14 | -6.0 | +0.1 | 44% | -1.41 | 0.920 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -2.7 pts | 4/14 | -0.4 | -4.2 | 47% | -1.03 | 0.848 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.7 pts | 5/14 | -1.1 | -3.8 | 44% | -0.98 | 0.837 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -3.2 pts | 6/14 | -2.6 | -3.3 | 85% | -1.16 | 0.878 | 1.000 | - |
| Fama-French momentum (UMD) | -3.7 pts | 6/14 | -2.1 | -4.6 | 85% | -1.48 | 0.930 | 1.000 | - |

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

Best published configuration: **Fama-French profitability (RMW)**, +3.7 points
a year after costs, 7/14 years, t +1.02,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low share issuance (unsteady) | +5.2 pts | 10/14 | +0.1 | +9.2 | 49% | +1.34 | 0.090 | 1.000 | +0.070 |
| low net operating assets | +4.5 pts | 8/14 | +2.5 | +6.1 | 31% | +1.23 | 0.110 | 1.000 | +0.040 |
| gross profit/assets | +3.7 pts | 7/14 | -0.2 | +6.8 | 30% | +1.02 | 0.154 | 1.000 | -0.008 |
| book/market | +3.4 pts | 8/14 | +2.0 | +4.5 | 34% | +1.05 | 0.146 | 1.000 | +0.026 |
| shareholder yield | +2.7 pts | 8/14 | +0.2 | +4.7 | 59% | +1.39 | 0.082 | 1.000 | +0.052 |
| low asset growth | +2.1 pts | 7/14 | -0.9 | +4.5 | 71% | +0.86 | 0.195 | 1.000 | +0.012 |

Best single: **low share issuance**, +5.2 points, t +1.34, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets + Altman Z | +4.6 pts | 7/14 | +1.3 | +7.2 | 37% | +1.26 | 0.104 | 1.000 | - |
| MAX lottery + low share issuance | +4.6 pts | 10/14 | +0.9 | +7.5 | 53% | +1.31 | 0.095 | 1.000 | - |
| book/market + Altman Z | +4.3 pts | 9/14 | +0.9 | +7.0 | 39% | +1.20 | 0.115 | 1.000 | - |
| gross profit/assets + Piotroski | +4.1 pts | 6/14 | -0.2 | +7.6 | 63% | +1.07 | 0.142 | 1.000 | - |
| near 52w high + low share issuance | +4.0 pts | 10/14 | +0.4 | +6.9 | 67% | +1.67 | 0.047 | 1.000 | - |
| book/market + low share issuance (unsteady) | +3.9 pts | 7/14 | -0.6 | +7.4 | 47% | +1.11 | 0.134 | 1.000 | - |
| gross profit/assets + low share issuance | +3.8 pts | 7/14 | -0.0 | +6.8 | 41% | +0.98 | 0.164 | 1.000 | - |
| low asset growth + Altman Z (unsteady) | +3.8 pts | 8/14 | -2.3 | +8.6 | 64% | +1.19 | 0.116 | 1.000 | - |

Best pair: **low net operating assets + Altman Z**, +4.6 points, t +1.26, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market + low share issuance + Altman Z (unsteady) | +5.7 pts | 9/14 | +0.1 | +10.2 | 47% | +1.29 | 0.099 | 1.000 | - |
| book/market + low net operating assets + Altman Z | +5.3 pts | 10/14 | +2.4 | +7.6 | 39% | +1.19 | 0.118 | 1.000 | - |
| low volatility + low net operating assets + low share issuance | +4.8 pts | 10/14 | +3.1 | +6.3 | 45% | +1.21 | 0.113 | 1.000 | - |
| gross profit/assets + low share issuance + Altman Z | +4.8 pts | 8/14 | +0.9 | +7.8 | 40% | +1.19 | 0.118 | 1.000 | - |
| book/market + low share issuance + free cash flow/assets | +4.7 pts | 9/14 | +0.4 | +8.1 | 54% | +1.18 | 0.118 | 1.000 | - |
| momentum + low net operating assets + low share issuance | +4.6 pts | 7/14 | +2.5 | +6.5 | 58% | +1.33 | 0.091 | 1.000 | - |
| book/market + low volatility + low net operating assets | +4.6 pts | 8/14 | +1.0 | +7.4 | 30% | +1.20 | 0.115 | 1.000 | - |
| book/market + MAX lottery + low share issuance (unsteady) | +4.6 pts | 9/14 | -0.2 | +8.3 | 50% | +1.21 | 0.114 | 1.000 | - |

Best triple: **book/market + low share issuance + Altman Z**, +5.7 points, t +1.29, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 (gross) | 2018-25 (gross) | Both halves positive |
|---|---|---|---|
| gross profit/assets + momentum 12-1 + one-month reversal | +7.3 | -5.6 | **no** |
| momentum 12-1 + gross margin + Altman Z | +7.0 | -4.8 | **no** |
| low PEG + one-month reversal + gross margin | +6.8 | -4.8 | **no** |
| momentum + gross margin + Altman Z | +6.4 | -5.2 | **no** |
| Ohlson O + momentum 12-1 + gross margin | +6.3 | -5.1 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_mid.csv, grouped by family and sorted by spread
  inside each family.
