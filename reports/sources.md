# What data we have

Written 2026-12-16 05:44 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

## Saved sources

| Source | Files | Rows or names | Newest | Used for |
|---|---|---|---|---|
| Yahoo daily prices | 1472 | 1,472 | 2026-12-16 | price history |
| Tiingo prices | 475 | 475 | 2026-12-14 | price history |
| Nasdaq prices | 491 | 491 | 2026-12-14 | price history |
| Twelve Data prices | 154 | 154 | 2026-12-15 | price history |
| SEC company facts | 1814 | 1,814 | 2026-12-15 | filings, ratios, tests |
| FINRA short interest | 1 | 1,849,900 | 2026-12-15 | short data |
| Insider Form 4 summary | 1 | 320,250 | 2026-12-14 | insider data |
| Saved panel (S&P 500) | 1 | 6,824 | 2026-12-16 | backtest |
| Saved panel (MidCap 400) | 1 | 2,700 | 2026-12-15 | backtest |
| Fama-French factors | 1 | 1,198 | 2026-12-14 | index comparison |

## How much of the saved panel is filled

| Signal | Filled | Filled % |
|---|---|---|
| prox | 6,824 of 6,824 | 100.0 |
| roa | 6,824 of 6,824 | 100.0 |
| asset_growth | 6,823 of 6,824 | 100.0 |
| shares_as_filed | 6,824 of 6,824 | 100.0 |
| facts_source | 6,824 of 6,824 | 100.0 |
| shares_basis | 6,824 of 6,824 | 100.0 |
| rev1m | 6,823 of 6,824 | 100.0 |
| shares_chg | 6,823 of 6,824 | 100.0 |
| max_ret | 6,818 of 6,824 | 99.9 |
| accruals | 6,815 of 6,824 | 99.9 |
| vol | 6,818 of 6,824 | 99.9 |
| cfo_a | 6,815 of 6,824 | 99.9 |
| fscore | 6,793 of 6,824 | 99.5 |
| mom12_1 | 6,733 of 6,824 | 98.7 |
| mom | 6,733 of 6,824 | 98.7 |
| bm | 6,483 of 6,824 | 95.0 |
| sy | 6,347 of 6,824 | 93.0 |
| noa | 6,190 of 6,824 | 90.7 |
| fcf_a | 5,934 of 6,824 | 87.0 |
| ey | 5,759 of 6,824 | 84.4 |
| roic | 5,719 of 6,824 | 83.8 |
| ohlson | 5,653 of 6,824 | 82.8 |
| altman | 5,322 of 6,824 | 78.0 |
| gpa | 4,299 of 6,824 | 63.0 |
| gp_margin | 4,269 of 6,824 | 62.6 |
| peg | 3,620 of 6,824 | 53.0 |

A signal under 50% leaves few names scored. The backtest page shows the fill rate for the signals a user picks, so a thin signal is not hidden.

