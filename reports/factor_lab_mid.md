# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P MidCap 400, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.05 (shareholder yield), and book/market is -0.03.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | -0.0 pts | yes |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | +0.7 pts | yes |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -0.0 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 2,571 company-years over 427 names, 2012-2025 of panel_mid.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| Shareholder yield (Boudoukh) | +2.6 pts | 8/14 | -0.8 | +5.4 | 59% | +1.33 | 0.091 | 1.000 | - |
| Fama-French profitability (RMW) | +0.7 pts | 9/14 | +0.8 | +0.7 | 33% | +0.35 | 0.362 | 1.000 | - |
| Fama-French value (B/M) | -0.0 pts | 6/14 | +0.4 | -0.2 | 38% | +0.36 | 0.359 | 1.000 | - |
| Fama-French momentum (UMD) | -0.0 pts | 7/14 | -0.6 | +0.6 | 87% | +0.09 | 0.465 | 1.000 | - |
| Graham value (B/M + E/P) | -0.1 pts | 6/14 | +1.2 | -1.0 | 42% | +0.36 | 0.360 | 1.000 | - |
| Quality (ROA + gross profit) | -0.2 pts | 8/14 | +1.6 | -1.3 | 41% | -0.07 | 0.528 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | -0.5 pts | 5/14 | -0.7 | -0.2 | 46% | +0.08 | 0.469 | 1.000 | - |
| App four-signal mix | -1.2 pts | 6/14 | +0.0 | -1.8 | 54% | -0.49 | 0.690 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -1.2 pts | 5/14 | -1.0 | -1.2 | 50% | -0.46 | 0.678 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.4 pts | 5/14 | -0.8 | -3.3 | 47% | -0.99 | 0.839 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.6 pts | 6/14 | -4.0 | -1.4 | 84% | -1.30 | 0.903 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -3.1 pts | 5/14 | -2.6 | -3.3 | 49% | -1.26 | 0.896 | 1.000 | - |
| App six-signal mix | -4.3 pts | 4/14 | -4.0 | -4.4 | 61% | -2.43 | 0.993 | 1.000 | - |
| Piotroski F-score value | -4.8 pts | 6/14 | -3.3 | -5.7 | 66% | -2.14 | 0.984 | 1.000 | - |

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

Best published configuration: **Shareholder yield (Boudoukh)**, +2.6 points
a year after costs, 8/14 years, t +1.33,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets | +2.8 pts | 9/14 | +4.4 | +1.7 | 32% | +1.32 | 0.093 | 1.000 | +0.033 |
| accruals | +2.6 pts | 8/14 | +2.6 | +2.9 | 63% | +1.29 | 0.098 | 1.000 | -0.004 |
| shareholder yield | +2.6 pts | 8/14 | -0.8 | +5.4 | 59% | +1.33 | 0.091 | 1.000 | +0.051 |
| Altman Z | +2.3 pts | 9/14 | +3.1 | +1.9 | 33% | +0.59 | 0.276 | 1.000 | +0.037 |
| low share issuance | +2.2 pts | 7/14 | -0.3 | +4.3 | 59% | +1.21 | 0.113 | 1.000 | +0.031 |
| ROIC | +1.8 pts | 9/14 | +3.1 | +1.0 | 44% | +1.00 | 0.160 | 1.000 | +0.038 |

Best single: **low net operating assets**, +2.8 points, t +1.32, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low share issuance | +3.4 pts | 8/14 | +2.5 | +4.2 | 58% | +1.62 | 0.053 | 1.000 | - |
| gross margin + Altman Z | +3.2 pts | 10/14 | +6.8 | +0.8 | 32% | +0.95 | 0.171 | 1.000 | - |
| free cash flow/assets + gross margin | +3.0 pts | 8/14 | +7.3 | +0.2 | 41% | +0.92 | 0.179 | 1.000 | - |
| momentum + low asset growth | +3.0 pts | 10/14 | -1.3 | +6.5 | 82% | +1.19 | 0.116 | 1.000 | - |
| low share issuance + ROIC | +2.9 pts | 10/14 | +2.9 | +3.0 | 50% | +1.39 | 0.083 | 1.000 | - |
| ROA + Altman Z | +2.7 pts | 8/14 | +2.7 | +2.8 | 39% | +0.85 | 0.197 | 1.000 | - |
| low net operating assets + low share issuance | +2.7 pts | 6/14 | +1.7 | +3.6 | 48% | +1.19 | 0.117 | 1.000 | - |
| cash flow/assets + gross margin | +2.4 pts | 9/14 | +6.1 | +0.0 | 40% | +0.80 | 0.211 | 1.000 | - |

Best pair: **shareholder yield + low share issuance**, +3.4 points, t +1.62, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| momentum + low asset growth + Altman Z | +6.0 pts | 11/14 | +3.0 | +8.4 | 72% | +1.91 | 0.028 | 1.000 | - |
| momentum + free cash flow/assets + gross margin | +4.2 pts | 10/14 | +6.8 | +2.5 | 59% | +1.69 | 0.046 | 1.000 | - |
| shareholder yield + low net operating assets + low share issuance | +3.8 pts | 9/14 | +1.5 | +5.7 | 52% | +1.62 | 0.053 | 1.000 | - |
| momentum 12-1 + low asset growth + Altman Z | +3.7 pts | 8/14 | +1.4 | +5.7 | 72% | +1.22 | 0.112 | 1.000 | - |
| momentum 12-1 + free cash flow/assets + gross margin | +3.7 pts | 9/14 | +6.9 | +1.6 | 59% | +1.51 | 0.065 | 1.000 | - |
| momentum + cash flow/assets + gross margin | +3.5 pts | 9/14 | +6.1 | +1.9 | 58% | +1.36 | 0.087 | 1.000 | - |
| shareholder yield + MAX lottery + low share issuance | +3.5 pts | 10/14 | +1.3 | +5.3 | 60% | +2.19 | 0.014 | 1.000 | - |
| shareholder yield + momentum + one-month reversal | +3.4 pts | 10/14 | +3.4 | +3.7 | 74% | +2.93 | 0.002 | 1.000 | - |

Best triple: **momentum + low asset growth + Altman Z**, +6.0 points, t +1.91, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

index comparison not built: the index comparison is only built for the S&P 500 panel

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| momentum 12-1 + gross margin + Altman Z | +8.5 | -0.5 | **no** |
| momentum + gross margin + Altman Z | +8.0 | -0.0 | **no** |
| Ohlson O + one-month reversal + gross margin | +7.4 | -1.8 | **no** |
| Ohlson O + momentum 12-1 + gross margin | +7.3 | +0.4 | yes |
| free cash flow/assets + gross margin | +7.3 | +0.2 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab_mid.csv, grouped by family and sorted by spread
  inside each family.
