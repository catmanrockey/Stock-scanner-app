> **Historical record.** This file describes the build of 2026-12-13 before the panel repair, and the faults found in the documents then. Most of them are fixed now. Read reports/audit.md and reports/record.md for the current state.

# Docs audit: every number against its own data

Checked 2026-12-13, before the panel repair. The panel this audit used:
`data/panel.csv` **4,702 rows / 518 names** (2010-2025); `data/panel_mid.csv`
**2,553 rows / 421 names** (2012-2025). Both have since been rebuilt, to
4,700 / 518 and 2,572 / 428.

Method: read each report, then compare every performance number with the CSV or
tool next to it (`reports/factor_lab.csv`, `method_search.csv`, `joint_test.csv`,
`joint_test_both.csv`, `sell_rules.csv`) and with the current panel. Also counted
the current six-signal coverage (2,680 rows) and the panel overlap (96 tickers).

Nothing in this file was edited. No README exists in the repo.

## High: wrong, contradictory, or false as written

| File:line | Claim | What the data says | Fix |
|---|---|---|---|
| audit.md:37 | Sector-neutral ranking: "+3.2% whole index against -2.7% best sector version… loses by 5.8 points" | sector_test.md:15 reports +0.1 whole index and +0.6 for the sector version. No CSV holds +3.2/-2.7. The two reports contradict each other | Rerun `tools/sector_test.py` and quote one number, or delete the row |
| robustness.md:26 | "Walk-forward: **passes**. … beat the average member by -4.6 and +2.6" | A -4.6 loss is not a pass. Line 23 of the same file says "Failed: deflated, walk_forward" | Say: 2017-2020 failed (-4.6), 2021-2025 passed (+2.6) |
| data_check.md:11 | "19 **live** names have no price for 45+ days (BIG 2013, CCE 2016, ENDP 2017, ESV 2016)" | All four examples are delisted members. `tools/data_check.py:97` sets `live = src == "yahoo"`, so every file saved from the new archives counts as live | Test the membership end date, not the file name, and say "delisted names with an early last price" |
| joint_test.md:12-58 | Two ten-row tables and "2061 methods" | Ran on the 4,553-row panel. Its four-signal 2018-25 value is -0.1 (joint_test.csv), while factor_lab.md now reports +5.0 gross for the same years. The measure differs (net vs gross), but 5 points is too wide to publish without a rerun | Rerun `tools/joint_test.py` on today's panel before anyone quotes it |

## Medium: stale by one panel rebuild

| File:line | Claim | Current value | Fix |
|---|---|---|---|
| audit.md:26 | "Captions … now quote 4,553 company-years and the measured 8.2 / 5.0 point results" | Captions still say 4,553 (app lines 989, 4441, 5008, 6742) but quote 4.5 points, not 8.2/5.0 | Update the sentence: 4,702 company-years, 3.9 and 3.5 points |
| audit.md:40 | "all six signals on 2,572 rows" | 2,680 rows | Change the number |
| audit.md:108 | "Best of 2,062 tests: Piotroski + shareholder yield + low PEG, +4.7, t 3.44, p 0.507" | Best triple is now book/market + accruals + low NOA at +4.6; the trio is +4.3 with p 1.000 after correction | Rerun and replace both |
| audit.md:109 | "Four of five turned negative: -1.8, -0.1, -1.2, -0.4" | factor_lab.md holdout now reads -1.8, -0.8, -1.0, +0.6, -2.3 | Replace the list |
| audit.md:116 | "Piotroski trio (+5.2 then +4.7)" | +5.3 then +3.8 | Replace |
| robustness.md:3 | "Run … on 4,553 company-years, 488 names" | 4,702 / 518. All numbers in the file, including the 73% deflated result, come from the old panel | Rerun `tools/robustness.py` |
| method_search.md | No panel size; "Updated 2026-12-12 22:20"; best method +4.8 | The search predates two panel rebuilds. The same four-signal mix reads +3.9 in factor_lab.md | Add a header line and rerun |
| method_search.md:33 | "book/market + gross profit/assets + accruals + Ohlson O +4.5" | 3.9 | Same rerun |
| sector_test.md:3,6 | "4,553 rows over 488 names"; "2,467 of 2,572 scored" | 4,702 / 518; 2,680 scored | Rerun `tools/sector_test.py` |
| preset_methods.md:3,8 | "4,553 company-years over 488 names"; four-signal +5.2 / +4.5 | 4,702 / 518; +3.9 | Rerun `tools/preset_methods.py` |
| out_of_universe.md:6 | "Only 88 tickers appear in both panels" | 96 | Change the number |
| out_of_universe.md:17-22 | S&P 500 column: 2.8, 4.5, 3.2, 4.7, 1.7, 0.0 | 2.7, 3.9, 3.5, 4.3, 1.4, -0.3 | Replace the column from factor_lab.md |
| out_of_universe.md:26 | "fell from +4.5 to +0.9; the trio from +4.7 to +1.3" | +3.9 and +4.3 | Replace |
| joint_test.md:4 | "only 88 tickers appear in both panels" | 96 | Replace |
| factor_lab.md:107-108 | "145 of the 379 delisted members … have no price file" | 60 of 379 | Replace |
| factor_lab.md:107 | "the gap is about -1% (reports/factor_check.md)" | factor_check.md is 2010-2024 on the old panel and names no method | Rerun `tools/factor_check.py` or drop the parenthetical |
| factor_check.md:3 | "Years: 15 (2010-2024). Strategy +17.8% an a year" | No method named, no panel size, old panel, one year short of the others | Add the method and panel, rerun |
| survivorship.md:23 | "about +6 points a year for the four-signal mix" | +5.6 | Replace |
| survivorship.md:30-33 | "prefetch_tiingo.py fills about 45 names an hour … Yahoo takes the rest" | Measured: about 16 saved per hourly run, and the free plan stops at 500 unique names a month. Yahoo filled 2 of 142 | Say 16-17 a run, note the monthly cap, and add `tools/fetch_sp500data.py` |
| sell_rules.md | "Trades: 638", no panel size | Built on the 4,553-row panel | Add the panel line and rerun |

## Low

| File:line | Point |
|---|---|
| audit.md:15 | "Slider now goes to 520" — now 1,600, because the list holds three indices |
| audit.md:45-62 | The "Still open" list numbers 1, 2, 2, 3, 4, 5, 6 (the second 2 is at line 51) |
| replay.md:3 | "Names on the day: 519" — a scan now covers up to 1,500 names, so a replay will not match this |
| alerts.md | Correct, but the 519-row day is the old scan size |
| insider_test.md, short_interest_test.md | No run date and no universe size, so the numbers cannot be reproduced or aged |
| joint_test.md:51 | Missing blank line before "## One more look" merges it with the list above |
| data_check.md:32 | "516 cached companyfacts files, 1 parsed for the balance sheet" — the "1 parsed" looks like the loop stops after the first file |

## Wording that claims more than the data

| File | Text | Honest replacement |
|---|---|---|
| factor_lab.md | "The gap over the index is **real** in this sample" | "The gap is measured in this sample" |
| out_of_universe.md:6 | "close to a clean independent sample" | "96 of 518 names overlap, so it is close to independent" |
| audit.md:80 | "the signals are mainstream and defensible" | Keep, but add "the size of the edge is not established" (it is said elsewhere) |
| method_search.md | "the edge is unlikely to be chance" beside p 0% | Add "not corrected for the 473 methods searched" — it is said in the next sentence, so move it up |

## What is consistent

- `reports/factor_lab.md` matches `reports/factor_lab.csv` row for row, and its
  header (4,702 / 518) matches the panel.
- `reports/survivorship.md`: 423 missing member-years matches the current run and
  the 8% share is right.
- `reports/joint_test.md` matches `joint_test.csv` and `joint_test_both.csv`
  ("350 of 2,061" is exact) — the CSVs are old, the transcription is faithful.
- `reports/alerts.md`, `reports/replay.md` and `reports/data_check.md` state their
  limits clearly. `alerts.md` correctly refuses to score an unfinished window.
- `reports/preset_methods.md` is internally consistent; only its panel vintage is old.

## Order to fix

1. Rerun, in this order: `data_check.py`, `sector_test.py`, `robustness.py`,
   `method_search.py`, `preset_methods.py`, `joint_test.py`, `sell_rules.py`,
   `factor_check.py`. Each writes its own header, which removes most medium rows.
2. Then fix the four high rows by hand: the sector contradiction, the
   walk-forward verdict, the "live names" label in `data_check.py`, and the
   stale joint-test tables.
3. Then update the app captions to 4,702 rows and 3.9 / 3.5 points.
