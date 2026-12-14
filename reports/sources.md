# What data we have

Written 2026-12-14 04:25 UTC by `tools/source_coverage.py`.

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
| Saved panel (S&P 500) | 1 | 6,776 | 2026-12-14 | backtest |
| Saved panel (MidCap 400) | 1 | 2,571 | 2026-12-14 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-14 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| accruals | 6,774 of 6,776 | 100.0 |
| prox | 6,776 of 6,776 | 100.0 |
| cfo_a | 6,774 of 6,776 | 100.0 |
| shares_basis | 6,776 of 6,776 | 100.0 |
| shares_as_filed | 6,776 of 6,776 | 100.0 |
| facts_source | 6,776 of 6,776 | 100.0 |
| rev1m | 6,774 of 6,776 | 100.0 |
| roa | 6,776 of 6,776 | 100.0 |
| max_ret | 6,758 of 6,776 | 99.7 |
| vol | 6,758 of 6,776 | 99.7 |
| asset_growth | 6,696 of 6,776 | 98.8 |
| noa | 6,696 of 6,776 | 98.8 |
| fscore | 6,690 of 6,776 | 98.7 |
| mom12_1 | 6,662 of 6,776 | 98.3 |
| mom | 6,662 of 6,776 | 98.3 |
| shares_chg | 6,641 of 6,776 | 98.0 |
| ey | 6,512 of 6,776 | 96.1 |
| roic | 6,499 of 6,776 | 95.9 |
| bm | 6,412 of 6,776 | 94.6 |
| sy | 6,381 of 6,776 | 94.2 |
| fcf_a | 5,907 of 6,776 | 87.2 |
| ohlson | 5,605 of 6,776 | 82.7 |
| altman | 5,466 of 6,776 | 80.7 |
| gpa | 4,388 of 6,776 | 64.8 |
| gp_margin | 4,346 of 6,776 | 64.1 |
| peg | 3,591 of 6,776 | 53.0 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

