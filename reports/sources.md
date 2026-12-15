# What data we have

Written 2026-12-15 16:58 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

## Saved sources

| Source | Files | Rows or names | Newest | Used for |
|---|---|---|---|---|
| Yahoo daily prices | 1472 | 1,472 | 2026-12-14 | price history |
| Tiingo prices | 475 | 475 | 2026-12-14 | price history |
| Nasdaq prices | 491 | 491 | 2026-12-14 | price history |
| Twelve Data prices | 154 | 154 | 2026-12-15 | price history |
| SEC company facts | 1802 | 1,802 | 2026-12-15 | filings, ratios, tests |
| FINRA short interest | 1 | 1,849,900 | 2026-12-15 | short data |
| Insider Form 4 summary | 1 | 320,250 | 2026-12-14 | insider data |
| Saved panel (S&P 500) | 1 | 6,840 | 2026-12-15 | backtest |
| Saved panel (MidCap 400) | 1 | 2,700 | 2026-12-15 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-14 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| accruals | 6,837 of 6,840 | 100.0 |
| prox | 6,840 of 6,840 | 100.0 |
| cfo_a | 6,837 of 6,840 | 100.0 |
| shares_as_filed | 6,840 of 6,840 | 100.0 |
| rev1m | 6,838 of 6,840 | 100.0 |
| roa | 6,840 of 6,840 | 100.0 |
| max_ret | 6,823 of 6,840 | 99.8 |
| vol | 6,823 of 6,840 | 99.8 |
| asset_growth | 6,826 of 6,840 | 99.8 |
| fscore | 6,799 of 6,840 | 99.4 |
| shares_chg | 6,796 of 6,840 | 99.4 |
| mom12_1 | 6,730 of 6,840 | 98.4 |
| mom | 6,730 of 6,840 | 98.4 |
| bm | 6,454 of 6,840 | 94.4 |
| sy | 6,426 of 6,840 | 93.9 |
| noa | 6,260 of 6,840 | 91.5 |
| fcf_a | 5,992 of 6,840 | 87.6 |
| ey | 5,902 of 6,840 | 86.3 |
| roic | 5,874 of 6,840 | 85.9 |
| ohlson | 5,690 of 6,840 | 83.2 |
| altman | 5,428 of 6,840 | 79.4 |
| gpa | 4,407 of 6,840 | 64.4 |
| gp_margin | 4,365 of 6,840 | 63.8 |
| peg | 3,615 of 6,840 | 52.9 |
| facts_source | 0 of 6,840 | 0.0 |
| shares_basis | 0 of 6,840 | 0.0 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

