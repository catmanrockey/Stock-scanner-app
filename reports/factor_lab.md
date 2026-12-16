# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.06 (low net operating assets), and book/market is -0.02.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.3 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.1 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -1.9 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,824 company-years over 664 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.5 pts | 9/16 | +3.1 | +2.2 | 45% | +1.38 | 0.084 | 1.000 | - |
| Shareholder yield (Boudoukh) | +0.9 pts | 10/16 | +1.3 | +0.6 | 51% | +0.75 | 0.226 | 1.000 | - |
| Quality (ROA + gross profit) | +0.8 pts | 8/16 | -0.8 | +2.6 | 32% | +0.42 | 0.338 | 1.000 | - |
| Graham value (B/M + E/P) | +0.6 pts | 10/16 | +2.6 | -1.2 | 43% | +0.69 | 0.246 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.4 pts | 8/16 | +2.7 | -1.6 | 41% | +0.26 | 0.397 | 1.000 | - |
| App six-signal mix | +0.4 pts | 8/16 | -0.1 | +1.2 | 60% | +0.47 | 0.320 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.3 pts | 9/16 | +0.6 | +0.2 | 45% | +0.48 | 0.317 | 1.000 | - |
| Fama-French value (B/M) | +0.3 pts | 7/16 | +0.0 | +0.6 | 28% | +0.52 | 0.302 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.4 pts | 7/16 | -0.4 | -0.2 | 41% | -0.19 | 0.576 | 1.000 | - |
| Piotroski F-score value | -0.8 pts | 8/16 | -1.3 | -0.1 | 63% | +0.01 | 0.497 | 1.000 | - |
| Fama-French profitability (RMW) | -1.1 pts | 8/16 | -0.5 | -1.5 | 28% | -0.53 | 0.702 | 1.000 | - |
| Fama-French momentum (UMD) | -1.9 pts | 6/16 | -2.6 | -1.0 | 85% | -0.93 | 0.824 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 7/16 | -2.9 | -2.1 | 83% | -1.45 | 0.927 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.9 pts | 7/16 | -1.7 | -4.0 | 44% | -1.16 | 0.877 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +2.5 points
a year after costs, 9/16 years, t +1.38,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets | +1.9 pts | 8/16 | +2.6 | +1.3 | 27% | +1.39 | 0.083 | 1.000 | +0.062 |
| ROIC | +1.6 pts | 9/16 | +0.2 | +3.1 | 34% | +1.03 | 0.152 | 1.000 | +0.042 |
| accruals | +1.3 pts | 10/16 | -0.2 | +2.9 | 54% | +0.97 | 0.166 | 1.000 | +0.007 |
| low share issuance | +1.0 pts | 11/16 | +2.0 | +0.3 | 47% | +1.40 | 0.080 | 1.000 | +0.047 |
| cash flow/assets | +1.0 pts | 8/16 | -0.1 | +2.1 | 34% | +0.53 | 0.299 | 1.000 | +0.015 |
| free cash flow/assets | +0.9 pts | 9/16 | +0.8 | +1.1 | 38% | +0.42 | 0.338 | 1.000 | +0.037 |

Best single: **low net operating assets**, +1.9 points, t +1.39, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low PEG + low net operating assets | +2.8 pts | 10/16 | +4.3 | +1.7 | 83% | +1.90 | 0.029 | 1.000 | - |
| ROIC + gross margin | +2.7 pts | 10/16 | +1.5 | +4.0 | 33% | +1.82 | 0.034 | 1.000 | - |
| low PEG + ROIC | +2.3 pts | 9/16 | +2.5 | +2.4 | 87% | +1.59 | 0.056 | 1.000 | - |
| gross profit/assets + gross margin | +2.2 pts | 10/16 | +2.4 | +2.1 | 26% | +1.53 | 0.063 | 1.000 | - |
| low net operating assets + free cash flow/assets | +2.2 pts | 12/16 | +1.2 | +3.4 | 39% | +2.41 | 0.008 | 1.000 | - |
| low net operating assets + ROIC | +2.1 pts | 12/16 | +1.8 | +2.5 | 36% | +2.20 | 0.014 | 1.000 | - |
| cash flow/assets + gross margin | +2.0 pts | 11/16 | +1.5 | +2.7 | 30% | +1.17 | 0.121 | 1.000 | - |
| shareholder yield + ROIC | +2.0 pts | 11/16 | +1.0 | +3.1 | 45% | +2.10 | 0.018 | 1.000 | - |

Best pair: **low PEG + low net operating assets**, +2.8 points, t +1.90, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + free cash flow/assets + gross margin | +3.7 pts | 13/16 | +2.8 | +4.8 | 40% | +2.79 | 0.003 | 1.000 | - |
| low share issuance + cash flow/assets + gross margin | +3.2 pts | 11/16 | +3.1 | +3.4 | 39% | +1.77 | 0.038 | 1.000 | - |
| shareholder yield + cash flow/assets + gross margin | +3.1 pts | 10/16 | +2.2 | +4.2 | 40% | +2.45 | 0.007 | 1.000 | - |
| shareholder yield + low PEG + ROIC | +3.1 pts | 12/16 | +3.1 | +3.5 | 85% | +2.68 | 0.004 | 1.000 | - |
| ROA + low share issuance + gross margin | +2.9 pts | 10/16 | +2.2 | +3.8 | 40% | +1.69 | 0.046 | 1.000 | - |
| shareholder yield + momentum 12-1 + gross margin | +2.9 pts | 11/16 | +3.7 | +2.3 | 58% | +1.38 | 0.084 | 1.000 | - |
| low PEG + gross margin + Altman Z | +2.8 pts | 9/16 | +4.4 | +1.6 | 74% | +1.43 | 0.076 | 1.000 | - |
| low PEG + low share issuance + ROIC | +2.8 pts | 9/16 | +3.3 | +2.7 | 81% | +2.14 | 0.016 | 1.000 | - |

Best triple: **shareholder yield + free cash flow/assets + gross margin**, +3.7 points, t +2.79, p after correction 1.000.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.7% | - | - |
| App four-signal mix | 17.9% | 15.3% | 14.1% | +3.8 pts |
| Piotroski + shareholder yield + low PEG | 15.0% | 14.3% | 14.1% | +0.9 pts |
| Earnings yield + low NOA + FCF/assets | 17.0% | 14.9% | 14.1% | +2.9 pts |

The gap over the index is measured in this sample. It is not the same as
the factor-adjusted alpha: reports/factor_check.md holds the current alpha
after market, size, value, profitability, investment and momentum are
controlled. Part of the gap is also survivorship:
32 of the 358 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 (gross) | 2018-25 (gross) | Both halves positive |
|---|---|---|---|
| book/market + earnings yield + one-month reversal | +4.5 | -2.6 | **no** |
| momentum + one-month reversal + gross margin | +4.5 | -2.7 | **no** |
| low PEG + gross margin + Altman Z | +4.4 | +1.6 | yes |
| one-month reversal | +4.3 | -3.0 | **no** |
| shareholder yield + low PEG + low net operating assets | +4.3 | +1.3 | yes |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
