# What data we have

Written 2026-12-13 17:43 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

## Saved sources

| Source | Files | Rows or names | Newest | Used for |
|---|---|---|---|---|
| Yahoo daily prices | 1046 | 1,046 | 2026-12-13 | price history |
| Tiingo prices | 379 | 379 | 2026-12-13 | price history |
| Nasdaq prices | 491 | 491 | 2026-12-12 | price history |
| Twelve Data prices | 150 | 150 | 2026-12-12 | price history |
| SEC company facts | 516 | 516 | 2026-12-12 | filings, ratios, tests |
| FINRA short interest | 1 | 1,839,379 | 2026-12-13 | short data |
| Insider Form 4 summary | 1 | 320,250 | 2026-12-13 | insider data |
| Saved panel (S&P 500) | 1 | 6,647 | 2026-12-13 | backtest |
| Saved panel (MidCap 400) | 1 | 2,572 | 2026-12-13 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-12 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| prox | 6,647 of 6,647 | 100.0 |
| roa | 6,647 of 6,647 | 100.0 |
| asset_growth | 6,647 of 6,647 | 100.0 |
| noa | 6,644 of 6,647 | 100.0 |
| rev1m | 6,645 of 6,647 | 100.0 |
| shares_as_filed | 6,647 of 6,647 | 100.0 |
| max_ret | 6,639 of 6,647 | 99.9 |
| vol | 6,639 of 6,647 | 99.9 |
| cfo_a | 6,635 of 6,647 | 99.8 |
| accruals | 6,635 of 6,647 | 99.8 |
| shares_chg | 6,609 of 6,647 | 99.4 |
| fscore | 6,603 of 6,647 | 99.3 |
| mom | 6,563 of 6,647 | 98.7 |
| mom12_1 | 6,563 of 6,647 | 98.7 |
| ey | 6,328 of 6,647 | 95.2 |
| roic | 6,301 of 6,647 | 94.8 |
| bm | 6,259 of 6,647 | 94.2 |
| sy | 6,155 of 6,647 | 92.6 |
| fcf_a | 5,750 of 6,647 | 86.5 |
| ohlson | 5,518 of 6,647 | 83.0 |
| altman | 5,318 of 6,647 | 80.0 |
| gpa | 4,161 of 6,647 | 62.6 |
| gp_margin | 4,139 of 6,647 | 62.3 |
| peg | 3,514 of 6,647 | 52.9 |
| facts_source | 0 of 6,647 | 0.0 |
| shares_basis | 0 of 6,647 | 0.0 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

