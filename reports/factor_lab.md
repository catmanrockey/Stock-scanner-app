# Every method, alone and in combination

## Do our signals behave like the real factors?

The same years, from the published factor file in data/factors.csv.
These are not the same quantity. HML is a long-short over all stocks; our number is a
top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.
So a sign mismatch is expected. The rank IC in the tables is the better comparison; the
largest single-signal rank IC here is +0.05 (low share issuance), and book/market is -0.01.

| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |
|---|---|---|---|---|
| Fama-French value (HML) | -0.5% | Fama-French value (B/M) | +0.4 pts | **no** |
| Fama-French profitability (RMW) | +2.4% | Fama-French profitability (RMW) | -1.3 pts | **no** |
| Fama-French momentum (UMD) | +2.6% | Fama-French momentum (UMD) | -2.2 pts | **no** |
| Fama-French investment (CMA) | +0.2% | not built | - | - |
| Fama-French size (SMB) | -1.5% | not built | - | - |


2062 tests on 6,776 company-years over 669 names, 2010-2025 of panel.csv.
Best fifth held one year, equal weight, 10 basis points a side on names that change.

A p after correction above 0.05 means the result could be luck. With hundreds of
combinations, the correction is severe: a top result needs a t near 4 to survive.

## The published configurations

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (14 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| App four-signal mix | +3.2 pts | 10/16 | +3.7 | +3.0 | 45% | +1.54 | 0.061 | 0.859 | - |
| Shareholder yield (Boudoukh) | +1.3 pts | 10/16 | +1.6 | +1.2 | 52% | +1.00 | 0.158 | 1.000 | - |
| Quality minus Junk (AQR): profit, safety | +0.8 pts | 8/16 | +3.5 | -1.5 | 41% | +0.49 | 0.311 | 1.000 | - |
| Graham value (B/M + E/P) | +0.7 pts | 8/16 | +2.1 | -0.4 | 40% | +0.75 | 0.226 | 1.000 | - |
| Quality (ROA + gross profit) | +0.6 pts | 7/16 | -0.9 | +2.1 | 31% | +0.19 | 0.425 | 1.000 | - |
| Fama-French value (B/M) | +0.4 pts | 7/16 | +0.1 | +0.8 | 28% | +0.59 | 0.277 | 1.000 | - |
| Barra-style value (B/P, E/P, S/Y) | +0.4 pts | 8/16 | +0.6 | +0.4 | 42% | +0.57 | 0.285 | 1.000 | - |
| Magic Formula (Greenblatt): EBIT/EV + ROC | -0.3 pts | 7/16 | -0.4 | +0.1 | 39% | -0.17 | 0.569 | 1.000 | - |
| Piotroski F-score value | -0.5 pts | 9/16 | +0.0 | -0.7 | 65% | +0.21 | 0.418 | 1.000 | - |
| App six-signal mix | -0.9 pts | 7/16 | +0.7 | -2.2 | 57% | -0.39 | 0.652 | 1.000 | - |
| Fama-French profitability (RMW) | -1.3 pts | 8/16 | -0.5 | -1.9 | 27% | -0.58 | 0.718 | 1.000 | - |
| Fama-French momentum (UMD) | -2.2 pts | 6/16 | -2.6 | -1.4 | 85% | -1.04 | 0.852 | 1.000 | - |
| 52-week high momentum (George-Hwang) | -2.8 pts | 6/16 | -3.0 | -2.4 | 83% | -1.53 | 0.937 | 1.000 | - |
| Low volatility (Baker-Bradley-Wurgler) | -3.0 pts | 7/16 | -1.8 | -4.0 | 44% | -1.18 | 0.882 | 1.000 | - |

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

Best published configuration: **App four-signal mix**, +3.2 points
a year after costs, 10/16 years, t +1.54,
p after correction 0.859.

## Best single signals

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (23 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| accruals | +1.3 pts | 10/16 | -0.0 | +2.9 | 54% | +1.01 | 0.155 | 1.000 | +0.008 |
| shareholder yield | +1.3 pts | 10/16 | +1.6 | +1.2 | 52% | +1.00 | 0.158 | 1.000 | +0.046 |
| low net operating assets | +1.3 pts | 8/16 | +1.9 | +0.7 | 22% | +0.93 | 0.177 | 1.000 | +0.054 |
| ROIC | +1.2 pts | 9/16 | +0.7 | +1.8 | 32% | +0.79 | 0.214 | 1.000 | +0.030 |
| low share issuance | +1.1 pts | 9/16 | +1.9 | +0.5 | 54% | +1.15 | 0.126 | 1.000 | +0.055 |
| cash flow/assets | +0.9 pts | 6/16 | -0.1 | +2.0 | 34% | +0.49 | 0.313 | 1.000 | +0.011 |

Best single: **accruals**, +1.3 points, t +1.01, p after correction 1.000.

## Best pairs

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (253 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| low net operating assets + free cash flow/assets | +2.3 pts | 12/16 | +1.7 | +3.0 | 37% | +2.56 | 0.005 | 1.000 | - |
| low net operating assets + cash flow/assets | +2.1 pts | 11/16 | +1.8 | +2.5 | 36% | +1.97 | 0.024 | 1.000 | - |
| low PEG + low net operating assets | +2.1 pts | 10/16 | +2.7 | +1.7 | 82% | +1.24 | 0.108 | 1.000 | - |
| low PEG + low share issuance | +1.9 pts | 10/16 | +2.9 | +1.3 | 88% | +1.41 | 0.079 | 1.000 | - |
| accruals + cash flow/assets | +1.9 pts | 9/16 | +1.2 | +2.7 | 48% | +1.39 | 0.082 | 1.000 | - |
| low net operating assets + Altman Z | +1.9 pts | 8/16 | +2.4 | +1.5 | 33% | +1.18 | 0.119 | 1.000 | - |
| shareholder yield + gross margin | +1.9 pts | 11/16 | +2.2 | +1.6 | 41% | +1.36 | 0.087 | 1.000 | - |
| ROA + low net operating assets | +1.8 pts | 10/16 | +2.4 | +1.4 | 36% | +1.33 | 0.093 | 1.000 | - |

Best pair: **low net operating assets + free cash flow/assets**, +2.3 points, t +2.56, p after correction 1.000.

## Best triples

| Method | Spread after costs | Years beaten | 2010-17 (gross) | 2018-25 (gross) | Turnover | t | p (one side, normal) | p after correction (1771 tests) | Rank IC |
|---|---|---|---|---|---|---|---|---|---|
| shareholder yield + free cash flow/assets + gross margin | +3.6 pts | 14/16 | +2.8 | +4.6 | 39% | +3.73 | 0.000 | 0.169 | - |
| low PEG + low net operating assets + free cash flow/assets | +3.2 pts | 14/16 | +3.7 | +3.0 | 78% | +3.48 | 0.000 | 0.442 | - |
| shareholder yield + cash flow/assets + gross margin | +3.1 pts | 11/16 | +2.7 | +3.6 | 41% | +3.09 | 0.001 | 1.000 | - |
| ROA + low PEG + low net operating assets | +3.0 pts | 14/16 | +3.4 | +2.9 | 81% | +3.23 | 0.001 | 1.000 | - |
| low PEG + one-month reversal + Altman Z | +2.8 pts | 11/16 | +5.4 | +0.6 | 87% | +1.89 | 0.029 | 1.000 | - |
| earnings yield + low PEG + ROIC | +2.8 pts | 13/16 | +2.6 | +3.3 | 82% | +2.34 | 0.010 | 1.000 | - |
| shareholder yield + low PEG + low net operating assets | +2.7 pts | 11/16 | +4.1 | +1.7 | 84% | +1.59 | 0.056 | 1.000 | - |
| shareholder yield + ROA + gross margin | +2.7 pts | 13/16 | +1.9 | +3.6 | 45% | +2.73 | 0.003 | 1.000 | - |

Best triple: **shareholder yield + free cash flow/assets + gross margin**, +3.6 points, t +3.73, p after correction 0.169.

## Against the index fund itself

Every other number here is against the average member, equal weight. A buyer asks a
different question: what would I have earned against the S&P 500 index fund?

| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |
|---|---|---|---|---|
| S&P 500 index fund | - | - | 14.1% | - |
| Average member, equal weight | - | 14.7% | - | - |
| App four-signal mix | 18.5% | 15.3% | 14.1% | +4.4 pts |
| Piotroski + shareholder yield + low PEG | 15.5% | 14.0% | 14.1% | +1.4 pts |
| Earnings yield + low NOA + FCF/assets | 17.1% | 14.9% | 14.1% | +3.0 pts |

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
| low PEG + one-month reversal + Altman Z | +5.4 | +0.6 | yes |
| book/market + one-month reversal + cash flow/assets | +4.6 | -2.3 | **no** |
| ROA + one-month reversal + low net operating assets | +4.4 | -0.4 | **no** |
| gross profit/assets + low PEG + low asset growth | +4.3 | +0.1 | yes |
| one-month reversal | +4.3 | -3.0 | **no** |

## How to read this

- The best of hundreds of combinations will look strong by construction. Only a corrected
  p below 0.05
  means it is worth keeping.
- A method that works in one half but loses in the other is marked unsteady. Do not use it.
- The full list is in reports/factor_lab.csv, grouped by family and sorted by spread
  inside each family.
