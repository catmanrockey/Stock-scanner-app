# The whole-market deep scan

Built 2026-12-15T09:24:31Z by `tools/whole_market.py --merge`.

`data/whole_market_scan.csv.gz` holds **6,496 names** from the wide list of **6,609** tickers. **113** names have no saved audit. A name that failed or gave no audit is counted as missing and is never given a score.

This is the same 16-test audit as the index scan, run over every ticker in `data/wide_screen.csv`, one slice at a time, by the GitHub job **Whole Market Deep Scan**. Each slice saves what it finishes, so a failed or timed-out slice keeps the names it already audited. When a slice saved nothing in this run, its row below is the last part saved for that slice, and the Saved column tells its date. A name with no audit either failed to give a quote or a filing, or is a partnership the scan skips.

The app shows the test and method leaders from this file in the **Whole Market Deep Scan** section. It is a ranking of today's free-data list. The tested evidence comes from the S&P 500 and mid-cap lists (see `reports/record.md`); a high rank here is not a proven edge.

## Slices

| Slice | Audited | Of | Failed | Finished | Saved |
| ---: | ---: | ---: | ---: | --- | --- |
| 1 | 543 | 551 | 8 | yes | 2026-12-15T05:05:01Z |
| 2 | 538 | 551 | 13 | yes | 2026-12-15T05:07:21Z |
| 3 | 540 | 551 | 11 | yes | 2026-12-15T05:03:57Z |
| 4 | 540 | 551 | 11 | yes | 2026-12-15T05:02:22Z |
| 5 | 541 | 551 | 10 | yes | 2026-12-15T05:03:03Z |
| 6 | 540 | 551 | 11 | yes | 2026-12-15T05:04:23Z |
| 7 | 538 | 551 | 13 | yes | 2026-12-15T05:01:19Z |
| 8 | 546 | 551 | 5 | yes | 2026-12-15T05:02:23Z |
| 9 | 540 | 551 | 11 | yes | 2026-12-15T05:02:48Z |
| 10 | 544 | 550 | 6 | yes | 2026-12-15T05:04:58Z |
| 11 | 544 | 550 | 6 | yes | 2026-12-15T05:04:14Z |
| 12 | 542 | 550 | 8 | yes | 2026-12-15T09:22:55Z |

## Coverage

| Item | Count |
| --- | ---: |
| Names in the wide list | 6,609 |
| Names audited | 6,496 |
| Missing (no audit saved) | 113 |
| In buy zone | 170 |
| Median composite score | 24.7 |

First missing names: AB, AERGP, ALDWF, ALSWF, AMJB, APLR, ARLP, BBAAY, BSM, BSTT, BYOP, CAPL, CLRWF, CMCWF, CORE, CPLX, CPTKW, CQP, CTSWF, CWLXF, DKL, DLNG, DLNG-PA, DMLP, EPDU, ESBA, ET, ET-PI, FFLY, FGPR ...

The test points are saved as 16 columns named `Test: <test name>` (0, 1 or 2; blank when the test had no evidence). A blank cell is a gap in the free data, not a zero.
