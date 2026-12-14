# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.05 (low net operating assets), and book/market is -0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.2 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.1 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.1 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,880 company-years over 669 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +2.5 pts | 8/16 | +3.5 | +1.8 | 45% | +1.40 | 0.080 | 1.000 | - |
| Shareholder yield (Boudoukh) | +1.3 pts | 10/16 | +2.3 | +0.5 | 50% | +0.98 | 0.164 | 1.000 | - |
| Graham value (B/M + E/P) | +0.8 pts | 9/16 | +2.3 | -0.5 | 39% | +0.77 | 0.220 | 1.000 | - |
| Quality (ROA + gross profit) | +0.7 pts | 7/16 | -0.7 | +2.2 | 31% | +0.26 | 0.399 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.6 pts | 8/16 | +3.3 | -1.7 | 41% | +0.35 | 0.363 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.4 pts | 8/16 | +0.8 | +0.2 | 41% | +0.56 | 0.289 | 1.000 | - |
| Fama-French value (B/M) | +0.2 pts | 7/16 | +0.1 | +0.4 | 27% | +0.51 | 0.304 | 1.000 | - |
| App six-signal mix | +0.1 pts | 9/16 | +0.9 | -0.3 | 56% | +0.35 | 0.365 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.3 pts | 8/16 | +0.0 | -0.5 | 38% | -0.13 | 0.552 | 1.000 | - |
| Fama-French profitability (RMW) | -1.1 pts | 8/16 | -0.3 | -1.9 | 26% | -0.53 | 0.703 | 1.000 | - |
| Piotroski F-score value | -1.4 pts | 7/16 | -0.8 | -1.8 | 67% | -0.25 | 0.600 | 1.000 | - |
| Fama-French momentum (UMD) | -2.1 pts | 6/16 | -2.7 | -1.3 | 85% | -1.03 | 0.848 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.7 pts | 6/16 | -2.9 | -2.2 | 83% | -1.47 | 0.929 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -2.8 pts | 7/16 | -1.7 | -3.8 | 44% | -1.15 | 0.874 | 1.000 | - |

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
a year after costs, 8/16 years, t +1.40,
p after correction 1.000.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| accruals | +1.3 pts | 10/16 | -0.2 | +3.0 | 54% | +0.98 | 0.162 | 1.000 | +0.006 |
| shareholder yield | +1.3 pts | 10/16 | +2.3 | +0.5 | 50% | +0.98 | 0.164 | 1.000 | +0.049 |
| low net operating assets | +1.0 pts | 8/16 | +1.5 | +0.6 | 22% | +0.83 | 0.202 | 1.000 | +0.051 |
| ROIC | +1.0 pts | 8/16 | +0.5 | +1.5 | 32% | +0.63 | 0.263 | 1.000 | +0.031 |
| cash flow/assets | +0.9 pts | 6/16 | -0.1 | +1.9 | 34% | +0.45 | 0.325 | 1.000 | +0.011 |
| free cash flow/assets | +0.8 pts | 9/16 | +0.6 | +1.1 | 38% | +0.33 | 0.369 | 1.000 | +0.030 |

Best single: **accruals**, +1.3 points, t +0.98, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets + free cash flow/assets | +2.2 pts | 11/16 | +1.6 | +2.9 | 38% | +2.15 | 0.016 | 1.000 | - |
| gross profit/assets + gross margin | +1.9 pts | 10/16 | +2.2 | +1.8 | 25% | +1.22 | 0.111 | 1.000 | - |
| ROIC + gross margin | +1.9 pts | 11/16 | +1.4 | +2.6 | 33% | +1.05 | 0.147 | 1.000 | - |
| shareholder yield + ROIC | +1.9 pts | 11/16 | +2.1 | +1.8 | 43% | +2.29 | 0.011 | 1.000 | - |
| shareholder yield + gross margin | +1.9 pts | 11/16 | +2.8 | +1.2 | 40% | +1.30 | 0.096 | 1.000 | - |
| accruals + cash flow/assets | +1.8 pts | 9/16 | +1.0 | +2.8 | 48% | +1.37 | 0.086 | 1.000 | - |
| low PEG + low net operating assets | +1.8 pts | 10/16 | +2.7 | +1.4 | 81% | +1.24 | 0.107 | 1.000 | - |
| low net operating assets + cash flow/assets | +1.8 pts | 9/16 | +1.5 | +2.2 | 36% | +1.46 | 0.072 | 1.000 | - |

Best pair: **low net operating assets + free cash flow/assets**, +2.2 points, t +2.15, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + free cash flow/assets + gross margin | +3.8 pts | 13/16 | +3.5 | +4.1 | 38% | +3.43 | 0.000 | 0.530 | - |
| shareholder yield + cash flow/assets + gross margin | +3.1 pts | 11/16 | +3.1 | +3.2 | 40% | +2.47 | 0.007 | 1.000 | - |
| shareholder yield + low PEG + low net operating assets | +2.7 pts | 12/16 | +4.6 | +1.3 | 82% | +1.63 | 0.052 | 1.000 | - |
| low PEG + one-month reversal + Altman Z | +2.6 pts | 10/16 | +4.7 | +1.0 | 87% | +1.75 | 0.040 | 1.000 | - |
| shareholder yield + ROA + gross margin | +2.6 pts | 13/16 | +2.6 | +2.8 | 44% | +2.46 | 0.007 | 1.000 | - |
| gross profit/assets + low PEG + gross margin | +2.6 pts | 10/16 | +0.8 | +4.6 | 75% | +1.88 | 0.030 | 1.000 | - |
| gross profit/assets + low PEG + one-month reversal | +2.5 pts | 9/16 | +3.3 | +2.2 | 87% | +1.97 | 0.024 | 1.000 | - |
| ROA + low PEG + low net operating assets | +2.4 pts | 12/16 | +2.3 | +2.9 | 80% | +2.55 | 0.005 | 1.000 | - |

Best triple: **shareholder yield + free cash flow/assets + gross margin**, +3.8 points, t +3.43, p after correction 0.530.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.6% | - | - |
| App four-signal mix | 17.7% | 15.2% | 14.1% | +3.6 pts |
| Piotroski + shareholder yield + low PEG | 15.4% | 14.1% | 14.1% | +1.3 pts |
| Earnings yield + low NOA + FCF/assets | 17.2% | 14.8% | 14.1% | +3.1 pts |

The gap over the index is measured in this sample, but most of it is the equal-weight
and small-size tilt, not stock picking. Adjust for market, size and value and the
gap is about -1% (reports/factor_check.md). Part of the gap is also survivorship:
47 of the 378 delisted members in our list have no daily price file, so their bad years are missing. Read the gap as an upper bound,
not a promise.

## Chosen on 2010-17, tested on 2018-25

These five scored best in the first half. Their second-half number is the one that counts,
because the choice was made before it was seen.

| Method | 2010-17 | 2018-25 | Both halves positive |
|---|---|---|---|
| low PEG + one-month reversal + Altman Z | +4.7 | +1.0 | yes |
| book/market + one-month reversal + cash flow/assets | +4.6 | -3.1 | **no** |
| shareholder yield + low PEG + low net operating assets | +4.6 | +1.3 | yes |
| shareholder yield + momentum 12-1 + one-month reversal | +4.6 | -1.8 | **no** |
| shareholder yield + low PEG + one-month reversal | +4.5 | -0.5 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
