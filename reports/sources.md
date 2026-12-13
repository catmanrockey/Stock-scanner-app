# What data we have

Written 2026-12-13 13:21 UTC by `tools/source_coverage.py`.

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
| Saved panel (S&P 500) | 1 | 4,700 | 2026-12-13 | backtest |
| Saved panel (MidCap 400) | 1 | 2,572 | 2026-12-13 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-12 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| accruals | 4,698 of 4,700 | 100.0 |
| roa | 4,700 of 4,700 | 100.0 |
| prox | 4,700 of 4,700 | 100.0 |
| cfo_a | 4,698 of 4,700 | 100.0 |
| rev1m | 4,699 of 4,700 | 100.0 |
| vol | 4,697 of 4,700 | 99.9 |
| max_ret | 4,697 of 4,700 | 99.9 |
| mom12_1 | 4,653 of 4,700 | 99.0 |
| mom | 4,653 of 4,700 | 99.0 |
| noa | 4,627 of 4,700 | 98.4 |
| asset_growth | 4,627 of 4,700 | 98.4 |
| fscore | 4,529 of 4,700 | 96.4 |
| ey | 4,522 of 4,700 | 96.2 |
| roic | 4,507 of 4,700 | 95.9 |
| sy | 4,495 of 4,700 | 95.6 |
| bm | 4,455 of 4,700 | 94.8 |
| fcf_a | 4,154 of 4,700 | 88.4 |
| shares_chg | 4,116 of 4,700 | 87.6 |
| ohlson | 3,942 of 4,700 | 83.9 |
| altman | 3,685 of 4,700 | 78.4 |
| gpa | 3,021 of 4,700 | 64.3 |
| gp_margin | 2,898 of 4,700 | 61.7 |
| peg | 2,478 of 4,700 | 52.7 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

