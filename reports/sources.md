# What data we have

Written 2026-12-14 01:21 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

## Saved sources

| Source | Files | Rows or names | Newest | Used for |
|---|---|---|---|---|
| Yahoo daily prices | 1472 | 1,472 | 2026-12-13 | price history |
| Tiingo prices | 479 | 479 | 2026-12-14 | price history |
| Nasdaq prices | 492 | 492 | 2026-12-14 | price history |
| Twelve Data prices | 176 | 176 | 2026-12-14 | price history |
| SEC company facts | 2320 | 2,320 | 2026-12-14 | filings, ratios, tests |
| FINRA short interest | 1 | 1,839,379 | 2026-12-13 | short data |
| Insider Form 4 summary | 1 | 320,250 | 2026-12-13 | insider data |
| Saved panel (S&P 500) | 1 | 6,880 | 2026-12-14 | backtest |
| Saved panel (MidCap 400) | 1 | 2,571 | 2026-12-13 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-14 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| accruals | 6,877 of 6,880 | 100.0 |
| prox | 6,880 of 6,880 | 100.0 |
| cfo_a | 6,877 of 6,880 | 100.0 |
| shares_as_filed | 6,880 of 6,880 | 100.0 |
| rev1m | 6,878 of 6,880 | 100.0 |
| roa | 6,880 of 6,880 | 100.0 |
| asset_growth | 6,870 of 6,880 | 99.9 |
| noa | 6,870 of 6,880 | 99.9 |
| vol | 6,862 of 6,880 | 99.7 |
| max_ret | 6,862 of 6,880 | 99.7 |
| shares_chg | 6,850 of 6,880 | 99.6 |
| fscore | 6,844 of 6,880 | 99.5 |
| mom | 6,766 of 6,880 | 98.3 |
| mom12_1 | 6,766 of 6,880 | 98.3 |
| roic | 6,619 of 6,880 | 96.2 |
| ey | 6,618 of 6,880 | 96.2 |
| bm | 6,493 of 6,880 | 94.4 |
| sy | 6,463 of 6,880 | 93.9 |
| fcf_a | 6,009 of 6,880 | 87.3 |
| ohlson | 5,725 of 6,880 | 83.2 |
| altman | 5,594 of 6,880 | 81.3 |
| gpa | 4,428 of 6,880 | 64.4 |
| gp_margin | 4,386 of 6,880 | 63.7 |
| peg | 3,637 of 6,880 | 52.9 |
| facts_source | 0 of 6,880 | 0.0 |
| shares_basis | 0 of 6,880 | 0.0 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

