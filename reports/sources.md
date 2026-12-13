# What data we have

Written 2026-12-13 04:23 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

## Saved sources

| Source | Files | Rows or names | Newest | Used for |
|---|---|---|---|---|
| Yahoo daily prices | 1046 | 1,046 | 2026-12-13 | price history |
| Tiingo prices | 335 | 335 | 2026-12-13 | price history |
| Nasdaq prices | 491 | 491 | 2026-12-12 | price history |
| Twelve Data prices | 150 | 150 | 2026-12-12 | price history |
| SEC company facts | 516 | 516 | 2026-12-12 | filings, ratios, tests |
| FINRA short interest | 1 | 1,839,379 | 2026-12-12 | short data |
| Insider Form 4 summary | 1 | 324,538 | 2026-12-12 | insider data |
| Saved panel (S&P 500) | 1 | 4,731 | 2026-12-13 | backtest |
| Saved panel (MidCap 400) | 1 | 2,576 | 2026-12-13 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-12 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| accruals | 4,729 of 4,731 | 100.0 |
| roa | 4,731 of 4,731 | 100.0 |
| prox | 4,731 of 4,731 | 100.0 |
| cfo_a | 4,729 of 4,731 | 100.0 |
| rev1m | 4,730 of 4,731 | 100.0 |
| vol | 4,728 of 4,731 | 99.9 |
| max_ret | 4,728 of 4,731 | 99.9 |
| mom12_1 | 4,683 of 4,731 | 99.0 |
| mom | 4,683 of 4,731 | 99.0 |
| noa | 4,658 of 4,731 | 98.5 |
| asset_growth | 4,658 of 4,731 | 98.5 |
| fscore | 4,560 of 4,731 | 96.4 |
| ey | 4,553 of 4,731 | 96.2 |
| roic | 4,537 of 4,731 | 95.9 |
| sy | 4,523 of 4,731 | 95.6 |
| bm | 4,486 of 4,731 | 94.8 |
| fcf_a | 4,181 of 4,731 | 88.4 |
| shares_chg | 4,144 of 4,731 | 87.6 |
| ohlson | 3,972 of 4,731 | 84.0 |
| altman | 3,713 of 4,731 | 78.5 |
| gpa | 3,045 of 4,731 | 64.4 |
| gp_margin | 2,947 of 4,731 | 62.3 |
| peg | 2,495 of 4,731 | 52.7 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

