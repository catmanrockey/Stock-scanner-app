> **Historical record.** This file describes the build on 2026-12-12 and the faults found in the data then. Most of them are fixed now. Read reports/audit.md and reports/record.md for the current state.

# Data and research tool audit

Run 2026-12-13 01:35 by a separate auditor. No existing file was changed.

Numbers below are what I saw when I ran the tools, not what the reports claim.

## Summary

| # | Severity | Where | Finding | Evidence |
|---|---|---|---|---|
| 1 | High | tools/fetch_membership.py:101 | A name whose ticker kept its original join date is stored only as its old, closed spell. The live row is dropped. | Today's page has 503 names, the file has 502 live. The missing one is **T**. Its row says 1983-11-30 to 2005-11-18, and data/panel.csv has **0** rows for T. |
| 2 | Medium | tools/build_panel.py:195-196 | A price series that ends exactly on 1 July gives a forward return of exactly 0.0 instead of "no data". | **2 rows**: CPGX 2016 and GAS 2016. Both were bought out at that cut-off. |
| 3 | Medium | tools/survivorship.py | 423 member-years still have no price file, 9% of the panel. | The report says 423 and the panel holds 4,702 rows: consistent. 60 delisted tickers remain (ABK, LEH, FNM, FRE, YHOO). No free source covers them. |
| 4 | Low | data/panel.csv | 8 rows show a forward return above 300%. The largest is WDC 2025 at +840%. | cache/daily_WDC.csv goes 63.61 on 2025-07-01 to 597.86 on 2026-07-01. One source only. |
| 5 | Low | tools/data_check.py:115 | The label "live names have no price" is wrong for delisted tickers. | It lists BIG, CCE, ENDP, ESV, all of which are closed spells in sp500_membership.csv. |
| 6 | Low | cache | 4 files where adjusted and raw close differ by more than 50x. | CHK, MI, NBR, STI. These are reverse splits. |
| 7 | Low | data/sp400_membership.csv | One ticker keeps a dot: MOG.A. The S&P 500 list converts dots to dashes and this one does not. | 1 row. A price fetch for "MOG.A" returns nothing; "MOG-A" is the symbol Yahoo serves. |
| 8 | Info | reports | Reports match the files they describe. | factor_lab.md and .csv both hold 2,062 tests on 4,702 rows over 518 names. Two runs of factor_lab.py gave the same CSV checksum, 9485ec200. joint_test.md matches joint_test.csv: rho +0.02, top label "low PEG + one-month reversal + low net operating assets" 6.8 to 2.8. |

## Look-ahead check: none found

- The cut-off is `day = 2020-07-01` style, `nxt = day + 1 year` (build_panel.py:324-325).
- `start`, `prior`, `window` and `month_ago` all use `s.loc[:day]`, so they stop at the cut-off (build_panel.py:192-200).
- `mom`, `prox`, `vol`, `mom12_1`, `rev1m` and `max_ret` are built from that window only (182-207).
- `fwd` is `s.loc[day:next_day]`, the last close on or before the next cut-off (195-196).
- Fundamentals come from the `CY{year-1}` frames: the calendar-year figures, filed by about February, six months before the July test date.

The only weakness is item 2 above: the forward window includes the cut-off day.

## Units and signs

Checked against the CLIP table in tools/method_search.py:50-53 and the panel itself:

| Column | Median | Unit the test assumes | OK |
|---|---|---|---|
| bm | 0.407 | ratio | yes |
| ey | 7.01 | percent | yes |
| gpa | 0.297 | ratio | yes |
| accruals | -0.035 | (net income - cash flow) / assets | yes, higher is worse |
| sy | 4.81 | percent | yes |
| ohlson | -2.08 | score, lower is safer | yes |
| mom12_1 | 0.126 | ratio | yes |
| max_ret | 0.047 | ratio | yes |
| altman | 2.97 | score | yes |

No column is stored with a reversed sign. 87.6% of rows have cash flow above net income, which is normal.

## Reproducibility

- factor_lab.py: run twice, byte-identical CSV (9485ec200b9e). Deterministic.
- method_search.py uses `--seed`, default 7 (line 215).
- robustness.py seeds its generator (line 188).
- No random draw is left unseeded.

## data_check.py

0 fail, 8 warn. The list is in reports/data_check.md. The "members per July: 494 to 524" warn is expected: the index grew and names leave during the year, so a July count of 522 in 2025 against 503 today is normal churn, not a duplicate.

## Fixes I recommend, in order

1. **fetch_membership.py:101.** Keep the open row, not the closed one:
   `out = out.sort_values(["ticker", "start_date", "end_date"]).drop_duplicates(["ticker", "start_date"], keep="last")`,
   or drop a closed row when its ticker is on today's page. Then rebuild the panel. T returns to the sample with 16 rows.
2. **build_panel.py:196.** Require a forward price after the cut-off:
   `end = float(later.iloc[-1]) if len(later) > 1 else np.nan`.
3. **data_check.py:115.** Say "names with no price for 45+ days" and join the membership file to label them delisted.
4. **fetch_midcap.py.** Apply the same `clean()` that fetch_membership.py uses, so a dot becomes a dash.
5. Cross-check WDC and the other 7 large moves against Tiingo before anyone quotes them.
6. For the 60 remaining names, the only route left is a paid feed. Nothing free covers a ticker that was reused or delisted before 2010.

## Left undone

I did not test the app itself, only the research side. I did not rebuild the panel after finding item 1, because that changes data the main agent owns.
