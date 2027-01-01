# The whole-market deep scan

Built 2027-01-01T23:55:46Z by `tools/whole_market.py --merge`.

`data/whole_market_scan.csv.gz` holds **6,558 names** from the wide list of **6,635** tickers. **77** names have no saved audit. A name that failed or gave no audit is counted as missing and is never given a score.

This is the same 16-test audit as the index scan, run over every ticker in `data/wide_screen.csv`, one slice at a time, by the GitHub job **Whole Market Deep Scan**. Each slice saves what it finishes, so a failed or timed-out slice keeps the names it already audited. When a slice saved nothing in this run, its row below is the last part saved for that slice, and the Saved column tells its date. A name with no audit has not been tried yet or gave no quote or filing.

Partnerships, funds and secondary lines are flagged in the saved scan. The app keeps them out of the corporate test tables and shows partnerships on their own board. The 16 tests were built for corporations; a partnership score is for reference only.

The `13F Overlap` column comes from `data/smart_money_overlap.csv.gz` and the saved 30-manager summary. It lists the tracked funds that reported a stock or option position. It is display context only and does not change a score, rank or status.

The app shows the test and method leaders from this file in the **Whole Market Deep Scan** section. It is a ranking of today's free-data list. The tested evidence comes from the S&P 500 and mid-cap lists (see `reports/record.md`); a high rank here is not a proven edge.

## Slices

| Slice | Audited | Of | Failed | Finished | Saved |
| ---: | ---: | ---: | ---: | --- | --- |
| 1 | 546 | 553 | 7 | yes | 2027-01-01T08:23:53Z |
| 2 | 546 | 553 | 7 | yes | 2027-01-01T08:18:03Z |
| 3 | 547 | 553 | 6 | yes | 2027-01-01T08:18:23Z |
| 4 | 546 | 553 | 7 | yes | 2027-01-01T08:22:03Z |
| 5 | 547 | 553 | 6 | yes | 2027-01-01T08:19:40Z |
| 6 | 548 | 552 | 4 | yes | 2027-01-01T08:17:07Z |
| 7 | 548 | 552 | 4 | yes | 2027-01-01T08:19:57Z |
| 8 | 543 | 552 | 9 | yes | 2027-01-01T08:22:17Z |
| 9 | 544 | 552 | 8 | yes | 2027-01-01T08:20:38Z |
| 10 | 546 | 552 | 6 | yes | 2027-01-01T08:18:35Z |
| 11 | 548 | 552 | 4 | yes | 2027-01-01T08:22:49Z |
| 12 | 549 | 552 | 3 | yes | 2027-01-01T08:19:46Z |

Of the 77 missing names, **71** failed the audit (no quote or filing) and **6** were added to the wide list after the slices ran and have not been tried yet.

## Coverage

| Item | Count |
| --- | ---: |
| Names in the wide list | 6,635 |
| Names audited | 6,558 |
| Missing (no audit saved) | 77 |
| Failed audit (no quote or filing) | 71 |
| Not yet tried (added after slices ran) | 6 |
| Corporations with enough data | 3,264 |
| Passed 2+ score tests (corporations) | 3,229 |
| In buy zone (corporations) | 21 |
| Median composite score (corporations with enough data) | 37.2 |

First missing names: AERGP, ALDWF, ALSWF, APLR, BBAAY, BSTT, BYOP, CLRWF, CMCWF, CORE, CPLX, CPTKW, CTSWF, CTTH, CWLXF, ELRY, ELRYW, EPDU, FFLY, FGRS, FIISP, FSTWF, FVGPY, GCGJ, GLEI, GOTV, GPOD, HAMVF, HCIIP, HGIT ...

## Entity types

| Type | Names |
| --- | ---: |
| Corporation | 5,456 |
| Partnership | 45 |
| Fund | 67 |
| Preferred/Secondary | 988 |
| Uncertain | 2 |

A corporation enters the corporate tables only with enough scored tests: at least 9, or 8 for a financial corporation (Beneish does not apply to financials, so they keep 15 applicable tests). A row below the floor is marked Low Data and has no buy-zone line.

A partnership keeps only the tests that are valid for it: Momentum, Margin Stab, Low SBC and ROIC Spread. The other 12 are marked not applicable and blank. A fund, preferred line or uncertain line keeps no test. The app shows partnerships on their own board and gives them no buy zone. Corporate score, valuation and advice columns are blank on non-corporation rows.

The test points are saved as 16 columns named `Test: <test name>` (0, 1 or 2; blank when the test had no evidence). `Test Applicable: <name>` marks the tests that apply to the entity, and `Applicable Tests` holds the count. A blank cell is a gap in the free data or a test that does not apply, not a zero.
