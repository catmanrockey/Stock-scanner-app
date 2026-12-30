# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (low share issuance), and book/market is -0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | -0.2 pts | yes |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.0 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.0 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,772 company-years over 663 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.1 pts | 7/16 | +3.0 | +1.4 | 45% | +1.11 | 0.133 | 1.000 | - |
| Shareholder yield (Boudoukh) | +1.3 pts | 10/16 | +1.4 | +1.4 | 52% | +0.96 | 0.168 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.9 pts | 8/16 | +1.3 | +0.6 | 40% | +0.55 | 0.289 | 1.000 | - |
| Quality (ROA + gross profit) | +0.6 pts | 7/16 | -1.2 | +2.6 | 32% | +0.24 | 0.407 | 1.000 | - |
| Graham value (B/M + E/P) | +0.5 pts | 9/16 | +1.7 | -0.6 | 42% | +0.62 | 0.268 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.3 pts | 8/16 | +0.9 | -0.1 | 45% | +0.51 | 0.307 | 1.000 | - |
| App six-signal mix | +0.1 pts | 7/16 | +1.0 | -0.6 | 58% | +0.24 | 0.407 | 1.000 | - |
| Fama-French value (B/M) | -0.2 pts | 7/16 | -0.3 | -0.1 | 26% | +0.33 | 0.370 | 1.000 | - |
| Piotroski F-score value | -0.6 pts | 8/16 | -0.0 | -0.9 | 60% | +0.12 | 0.452 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.7 pts | 9/16 | -0.0 | -1.3 | 40% | -0.58 | 0.717 | 1.000 | - |
| Fama-French profitability (RMW) | -1.0 pts | 7/16 | -0.1 | -1.7 | 28% | -0.52 | 0.699 | 1.000 | - |
| Fama-French momentum (UMD) | -2.0 pts | 7/16 | -2.5 | -1.1 | 85% | -0.95 | 0.828 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 7/16 | -2.9 | -2.2 | 83% | -1.44 | 0.925 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.0 pts | 6/16 | -1.7 | -4.1 | 44% | -1.17 | 0.879 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +2.1 points
a year after costs, 7/16 years, t +1.11,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets | +2.1 pts | 9/16 | +2.5 | +1.7 | 26% | +1.40 | 0.081 | 1.000 | +0.065 |
| accruals | +1.5 pts | 9/16 | +0.2 | +3.0 | 54% | +1.16 | 0.124 | 1.000 | +0.010 |
| shareholder yield | +1.3 pts | 10/16 | +1.4 | +1.4 | 52% | +0.96 | 0.168 | 1.000 | +0.048 |
| ROIC | +1.3 pts | 9/16 | +0.1 | +2.5 | 33% | +0.64 | 0.261 | 1.000 | +0.039 |
| cash flow/assets | +1.2 pts | 8/16 | +0.7 | +1.7 | 34% | +0.56 | 0.289 | 1.000 | +0.017 |
| low share issuance | +1.1 pts | 9/16 | +1.5 | +1.0 | 46% | +1.24 | 0.107 | 1.000 | +0.067 |

Best single: **low net operating assets**, +2.1 points, t +1.40, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| ROIC + gross margin | +2.6 pts | 11/16 | +1.6 | +3.7 | 32% | +1.66 | 0.049 | 1.000 | - |
| low net operating assets + cash flow/assets | +2.5 pts | 11/16 | +2.5 | +2.7 | 36% | +2.48 | 0.007 | 1.000 | - |
| low net operating assets + free cash flow/assets | +2.5 pts | 13/16 | +1.7 | +3.4 | 38% | +2.62 | 0.004 | 1.000 | - |
| shareholder yield + low net operating assets | +2.4 pts | 11/16 | +2.1 | +2.9 | 39% | +1.55 | 0.061 | 1.000 | - |
| shareholder yield + free cash flow/assets | +2.1 pts | 12/16 | +1.9 | +2.4 | 46% | +1.59 | 0.056 | 1.000 | - |
| low PEG + one-month reversal | +2.1 pts | 9/16 | +3.9 | +0.6 | 94% | +1.43 | 0.076 | 1.000 | - |
| low net operating assets + ROIC | +2.0 pts | 11/16 | +2.4 | +1.8 | 35% | +2.20 | 0.014 | 1.000 | - |
| shareholder yield + gross margin | +2.0 pts | 9/16 | +2.6 | +1.6 | 41% | +1.08 | 0.140 | 1.000 | - |

Best pair: **ROIC + gross margin**, +2.6 points, t +1.66, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-2025 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG + ROIC | +4.0 pts | 12/16 | +3.6 | +4.8 | 86% | +2.73 | 0.003 | 1.000 | - |
| gross profit/assets + low PEG + low asset growth | +3.5 pts | 13/16 | +6.6 | +0.9 | 86% | +1.90 | 0.029 | 1.000 | - |
| gross profit/assets + low PEG + one-month reversal | +3.4 pts | 12/16 | +3.1 | +4.0 | 87% | +2.34 | 0.010 | 1.000 | - |
| low PEG + low asset growth + ROIC | +3.4 pts | 13/16 | +3.7 | +3.4 | 89% | +3.21 | 0.001 | 1.000 | - |
| shareholder yield + free cash flow/assets + gross margin | +3.3 pts | 12/16 | +2.8 | +4.0 | 41% | +2.40 | 0.008 | 1.000 | - |
| low PEG + one-month reversal + gross margin | +3.2 pts | 12/16 | +6.4 | +0.5 | 88% | +1.53 | 0.063 | 1.000 | - |
| low PEG + low share issuance + ROIC | +3.1 pts | 13/16 | +2.8 | +3.7 | 82% | +3.62 | 0.000 | 0.256 | - |
| low PEG + low share issuance + gross margin | +3.1 pts | 15/16 | +3.3 | +3.2 | 85% | +3.82 | 0.000 | 0.118 | - |

Best triple: **shareholder yield + low PEG + ROIC**, +4.0 points, t +2.73, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.7% | - | - |
| App four-signal mix | 17.4% | 15.3% | 14.1% | +3.3 pts |
| Piotroski + shareholder yield + low PEG | 15.0% | 13.9% | 14.1% | +0.9 pts |
| Earnings yield + low NOA + FCF/assets | 17.1% | 14.8% | 14.1% | +3.1 pts |

The gap over the index is measured in this sample. It is not the same as
the factor-adjusted alpha: reports/factor_check.md holds the current alpha
after market, size, value, profitability, investment and momentum are
controlled. Part of the gap is also survivorship:
32 of the 360 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-2025

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 (gross) | 2018-2025 (gross) | Both halves positive |
|---|---|---|---|
| gross profit/assets + low PEG + low asset growth | +6.6 | +0.9 | yes |
| low PEG + one-month reversal + gross margin | +6.4 | +0.5 | yes |
| one-month reversal + low asset growth + low share issuance | +5.4 | -1.2 | **no** |
| low PEG + low volatility + one-month reversal | +5.3 | -2.0 | **no** |
| shareholder yield + low PEG + one-month reversal | +5.1 | +0.2 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
