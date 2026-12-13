# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.07 (shareholder yield), and book/market is +0.04.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +3.5 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -2.8 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.3 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 4,731 company-years over 522 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +4.0 pts | 10/16 | +3.1 | +5.1 | 47% | +1.76 | 0.039 | 0.551 | - |
| Fama-French value (B/M) | +3.5 pts | 11/16 | +2.7 | +4.4 | 35% | +1.83 | 0.034 | 0.471 | - |
| Graham value (B/M + E/P) | +2.8 pts | 7/16 | +2.4 | +3.3 | 41% | +1.65 | 0.049 | 0.687 | - |
| Shareholder yield (Boudoukh) | +2.4 pts | 11/16 | +3.0 | +2.1 | 55% | +1.83 | 0.033 | 0.467 | - |
| Barra-style value (B/P, E/P, S/Y) | +2.4 pts | 9/16 | +2.9 | +2.2 | 46% | +1.44 | 0.075 | 1.000 | - |
| Piotroski F-score value | +2.0 pts | 10/16 | +2.7 | +1.6 | 67% | +1.39 | 0.083 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | +1.6 pts | 7/16 | +1.6 | +1.7 | 40% | +0.85 | 0.198 | 1.000 | - |
| Quality (ROA + gross profit) | +0.1 pts | 8/16 | -2.0 | +2.4 | 37% | -0.03 | 0.513 | 1.000 | - |
| App six-signal mix | +0.0 pts | 7/16 | +0.8 | -0.5 | 53% | -0.03 | 0.511 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | -0.5 pts | 7/16 | +0.5 | -1.3 | 42% | -0.26 | 0.603 | 1.000 | - |
| Fama-French momentum (UMD) | -2.3 pts | 7/16 | -3.0 | -1.2 | 86% | -0.97 | 0.834 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -3.3 | -1.7 | 84% | -1.19 | 0.883 | 1.000 | - |
| Fama-French profitability (RMW) | -2.8 pts | 5/16 | -1.5 | -3.8 | 31% | -1.82 | 0.966 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.3 pts | 7/16 | -1.9 | -4.4 | 47% | -1.19 | 0.883 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +4.0 points
a year after costs, 10/16 years, t +1.76,
p after correction 0.551.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market | +3.5 pts | 11/16 | +2.7 | +4.4 | 35% | +1.83 | 0.034 | 0.774 | +0.039 |
| accruals | +2.5 pts | 10/16 | +2.5 | +2.7 | 58% | +1.71 | 0.044 | 1.000 | +0.028 |
| shareholder yield | +2.4 pts | 11/16 | +3.0 | +2.1 | 55% | +1.83 | 0.033 | 0.768 | +0.072 |
| earnings yield | +2.1 pts | 11/16 | +1.1 | +3.3 | 45% | +1.41 | 0.079 | 1.000 | +0.052 |
| low net operating assets | +2.0 pts | 9/16 | +2.5 | +1.7 | 27% | +1.30 | 0.097 | 1.000 | +0.062 |
| ROIC | +1.2 pts | 8/16 | +0.5 | +2.0 | 34% | +0.92 | 0.179 | 1.000 | +0.022 |

Best single: **book/market**, +3.5 points, t +1.83, p after correction 0.774.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + low PEG | +3.8 pts | 12/16 | +3.4 | +4.5 | 87% | +2.37 | 0.009 | 1.000 | - |
| book/market + Ohlson O | +3.6 pts | 11/16 | +2.8 | +4.5 | 39% | +1.80 | 0.036 | 1.000 | - |
| earnings yield + low PEG | +3.6 pts | 12/16 | +2.9 | +4.6 | 84% | +2.41 | 0.008 | 1.000 | - |
| low PEG + low net operating assets | +3.4 pts | 10/16 | +5.5 | +1.8 | 84% | +2.03 | 0.021 | 1.000 | - |
| book/market + accruals | +3.4 pts | 11/16 | +3.0 | +3.9 | 47% | +1.84 | 0.033 | 1.000 | - |
| book/market + cash flow/assets | +3.3 pts | 10/16 | +2.1 | +4.7 | 41% | +2.04 | 0.021 | 1.000 | - |
| book/market + gross profit/assets | +3.3 pts | 12/16 | +5.0 | +1.8 | 37% | +2.11 | 0.018 | 1.000 | - |
| book/market + gross margin | +3.1 pts | 13/16 | +4.3 | +2.2 | 38% | +2.26 | 0.012 | 1.000 | - |

Best pair: **shareholder yield + low PEG**, +3.8 points, t +2.37, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| book/market + accruals + low net operating assets | +4.6 pts | 11/16 | +3.6 | +5.7 | 48% | +2.51 | 0.006 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +4.5 pts | 12/16 | +3.3 | +6.0 | 84% | +3.14 | 0.001 | 1.000 | - |
| Piotroski + shareholder yield + low PEG | +4.4 pts | 12/15 | +5.2 | +4.0 | 89% | +3.18 | 0.001 | 1.000 | - |
| book/market + accruals + free cash flow/assets | +4.3 pts | 12/16 | +4.1 | +4.6 | 54% | +2.78 | 0.003 | 1.000 | - |
| book/market + earnings yield + gross profit/assets | +4.0 pts | 12/16 | +4.7 | +3.6 | 44% | +2.88 | 0.002 | 1.000 | - |
| book/market + earnings yield + gross margin | +3.9 pts | 13/16 | +4.7 | +3.3 | 43% | +2.96 | 0.002 | 1.000 | - |
| earnings yield + low PEG + ROIC | +3.8 pts | 12/16 | +3.1 | +4.9 | 79% | +2.68 | 0.004 | 1.000 | - |
| book/market + accruals + gross margin | +3.8 pts | 11/16 | +4.8 | +3.1 | 45% | +3.08 | 0.001 | 1.000 | - |

Best triple: **book/market + accruals + low net operating assets**, +4.6 points, t +2.51, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 15.1% | - | - |
| App four-signal mix | 19.8% | 15.8% | 14.1% | +5.7 pts |
| Piotroski + shareholder yield + low PEG | 17.1% | 12.7% | 13.9% | +3.2 pts |
| Earnings yield + low NOA + FCF/assets | 18.3% | 15.3% | 14.1% | +4.2 pts |

The gap over the index is measured in this sample, but most of it is the equal-weight
and small-size tilt, not stock picking. Adjust for market, size and value and the
gap is about -1% (reports/factor_check.md). Part of the gap is also survivorship:
49 of the 378 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| book/market + low PEG + one-month reversal | +7.0 | -0.9 | **no** |
| low PEG + one-month reversal + low net operating assets | +7.0 | -2.1 | **no** |
| earnings yield + low PEG + one-month reversal | +6.1 | +0.6 | yes |
| book/market + shareholder yield + one-month reversal | +5.8 | -1.1 | **no** |
| shareholder yield + low PEG + one-month reversal | +5.7 | +0.8 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
