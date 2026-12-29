# What data we have

Written 2026-12-29 12:35 UTC by `tools/source_coverage.py`.

The scan reads only saved files. A field with no saved data stays blank; nothing is filled in. This page shows what is saved, so a gap is visible before it reaches a screen.

`Newest` is the newest date inside the saved data, not the file change time. When a file has no date field, the table says `save date` or `current list`.

## Saved sources

| Source | Files | Rows or names | Newest data date | Used for |
|---|---|---:|---|---|
| Yahoo daily prices | 1472 | 1,472 | 2026-12-23 | price history |
| Tiingo prices | 475 | 475 | 2026-12-11 | price history |
| Nasdaq prices | 491 | 491 | 2026-12-15 | price history |
| Twelve Data prices | 504 | 504 | 2026-12-24 | price history |
| SEC company facts cache (not in git) | 2010 | 2,010 | 2026-12-29 (save date) | filings, ratios, tests |
| FINRA short interest | 1 | 1,849,900 | 2026-11-30 | short data |
| Insider Form 4 summary | 1 | 320,250 | 2026-09 | insider data |
| Fama-French factors | 1 | 1,198 | 2026-10 | index comparison |
| Saved panel (S&P 500) | 1 | 6,824 | 2025-07-01 | backtest |
| Saved panel (MidCap 400) | 1 | 2,700 | 2025-07-01 | backtest |
| Saved panel (SmallCap 600) | 1 | 3,265 | 2025-07-01 | backtest |
| Wide screen | 1 | 6,629 | 2026-12-28 | universe and annual facts |
| Wide price summary | 1 | 6,023 | 2026-12-28 | prices for the wide list |
| S&P 500 membership | 1 | 863 | current list | universe and CIK map |
| 13F big-investor summary | 1 | 30 | 2026-09-30 (saved 2026-12-28) | fund holdings and overlap |
| 13F fund overlap | 1 | 33,873 | 2026-09-30 | big-fund stock overlap |
| 13F history (30 managers) | 1 | 184,690 | 2026-09-30 | multi-quarter 13F research |
| Investor forward record | 1 | 230 | 2026-12-28 | forward method record |
| Snapshot ledger | 1 | 1,035 | 2026-12-28 | point-in-time scan record |
| News headline archive | 1 | 3,880 | 2026-12-29 | dated headlines (context only) |
| Wisesheets as-reported facts | 1 | 12,581 | 2026-12-10 | recent as-reported facts |
| Whole-market scan | 1 | 6,540 | 2026-12-26 | whole-market tests and ranks |
| Saved scans | 3 | 3 | 2026-12-28 | scan history and alerts |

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

## What this page does not cover

- SEC company facts cache is not saved in git. A fresh GitHub runner starts with no cache and warms the limit set in the biweekly workflow.
- On-demand caches (single-stock news, Tavily, Gemini briefs, segments) are not bulk data. They are looked up only when you open that stock.
- Macro data (FRED) is fetched live when the page opens; it is not a saved table.
- The safe-buy research check still has no proven edge. Scores and ranks are rankings of today's saved list, not a promise of profit.

