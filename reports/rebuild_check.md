# Rebuild check: the merged facts panel against the old frames panel

> **Historical record.** Written 2026-12-13 for the 6,880-row merged panel. The current panel, rebuilt 2026-12-16 after the share-count and membership fixes, has 6,824 rows and 664 names; see `reports/pit_rebuild_check.md` for the current checks.

Every number on this page comes from `data/panel.csv`, the run logs of the
commands that made it, or the old panel in commit `dbba931`. The old panel is
called "frames panel" below because it was built from the SEC frames endpoint.

## 1. What was slow, and what it costs now

`tools/facts_sources.annual_facts` cost about **0.9 s per call**. The full build
asks for about 8,000 company-years, so it took over an hour and was killed twice.

Three causes, now fixed:

| Cause | Fix | Effect |
|---|---|---|
| The 5M-row extract was filtered per tag on every field, and the per-company cache held only 40 companies | one numpy array per company and tag, sorted by filing date; a backwards scan takes the last value filed per period end | the filter is about 20 us instead of about 2 ms |
| SEC `companyfacts` files (3.8 MB each) were parsed whole and only 8 were kept | each file is parsed once into only the tags this project reads, as arrays, about 100 KB | 1,500 fit in memory, so no re-parse between years |
| The empty frames folder was checked twice per tag | asked once per process | thousands of filesystem calls removed |

Measured after the change: **42 ms per call** (120 calls in 5.08 s, 40 companies x
3 years), against about 900 ms before. A cold call adds 8.4 s to load the
parquet, once.

## 2. The run

`python tools/build_panel.py --facts hf` on 2026-12-13. The final run took about
8 minutes and used no network. It reads three sources: the Hugging Face facts
extract, the cached SEC companyfacts files, and the statements table.

## 3. What the merged panel holds

| | Frames panel (commit `dbba931`) | Merged panel (now `data/panel.csv`) |
|---|---|---|
| Rows | 4,700 | **6,880** |
| Names | 518 | **669** |
| 2010 rows | 198 | 301 |
| 2015 rows | 289 | 407 |
| 2020 rows | 337 | 466 |
| 2025 rows | 362 | 471 |

Share counts are on the price basis in 6,809 rows (`split_adjusted`) and as
filed in 71, where no split factor exists. The basis is written in every row.

## 4. Which source supplied each row

| Source | Rows |
|---|---|
| Hugging Face extract (every row, at least one field) | 6,593 |
| ... and SEC companyfacts for a field the extract lacks | 5,555 |
| ... and the statements table for revenue, cost or a share count | 268 |
| ... and nothing else (`hf` only) | 8 |
| SEC frames | 4,249 |

**The frames count is a known limit, not a fix.** The frames endpoint returns the
value of record today, so a field that comes from it is a mild look-ahead: the
row is stamped with the cut date, not with the day that value became public. The
frames cache on this machine holds 769 tag files, so the source was on for this
build and for the one before it (4,182 rows). `tools/facts_sources.py` reads
frames last, field by field, so most rows take only one or two fields from it.
Closing it means emptying `/tmp/panel_frames` and rebuilding, which needs about
25 minutes for the panel and the report chain.

## 5. Mixed periods: 1,212 rows (17.6%)

A row is labelled `mixed` when at least one field comes from an instant that is
not the year end. Two rules cut this from 42% of rows to 18.8%:

- a source that has the year end is preferred over one that has only quarters;
- a value at the year end is never replaced by a higher-ranked tag that has only
  another period. Before this rule, `LongTermDebt` (a 2012 value) replaced a
  correct 2017 year-end debt for Seagate.

The core fields (`assets`, `rev`, `ni`, `equity`) share one period end. A row is
still counted when one line item is off, so 17.6% is an upper bound.

## 6. Gross profit: empty in 2,494 rows (36.2%), and why

Gross profit is the input to two of the frozen signals, so the gap matters. It
was 42% before this round. Four fills are now tried, in order: the gross profit
tag, revenue minus cost of revenue, gross profit plus cost (to get revenue), and
the statements table.

The rest is structural, not missing data:

| Sector | Rows | No gross profit | Share |
|---|---|---|---|
| Financials | 1,020 | 880 | 86.3% |
| Utilities | 399 | 325 | 81.5% |
| Real Estate | 336 | 216 | 64.3% |
| All other sectors | 5,069 | 1,139 | 22.5% |

A bank has no cost of revenue, so it has no gross profit. Setting gross profit
equal to revenue would give every bank a 100% margin and put it at the top of a
gross-profit rank. That number would be made up, so the field stays empty and the
sector is named here instead.

## 7. The frozen mix on each panel

Best fifth, equal weight, one year, 10 basis points a side, name floor 8.

| Panel | Spread after costs | Years beaten |
|---|---|---|
| Frames panel | +4.30 points | 11 of 16 |
| Merged panel | **+2.5 points** | 8 of 16 |

The merged panel is wider (151 more names) and pairs each balance sheet with its
own year end, which removes look-ahead. The lower spread is the honest number on
the better data. `reports/record.md` carries the full record and the checks that
fail.

## 8. What this is not

- It is not a proven edge. The deflated Sharpe fails and 2 of 5 checks pass.
- The S&P 400 panel and the S&P 600 list were not rebuilt.
- The frames source was not exercised: the cache is empty, and the build never
  touched the network.

## 9. Data pulled in this round

- **268 SEC companyfacts files.** 325 panel names had no cached filing file; 268
  downloaded, 57 answered 404. One free request each. `tools/fetch_companyfacts.py`
  does this and skips a name it already holds.
- **17 membership CIKs repaired.** Those 17 rows pointed at CIKs that do not
  exist at the SEC, so no facts could ever load. Each new CIK was checked: it has
  filings from 2002-2009 onward and its name matches the company. The old and new
  numbers are in `data/cik_history.csv`. Three more candidates were rejected:
  Navient (only 2024 data), Sara Lee (the ticker now maps to Superplanet) and TMC
  (dates after 2033), so those rows are left alone.
- **57 CIKs still have no facts.** 20 of them map to a live ticker, and 17 of
  those 20 passed the check above. The rest need a name match, not a ticker match.

Re-run:

    python tools/build_panel.py --facts hf        # writes data/panel.csv
    python tools/record_report.py                 # then rebuild the reports

There is one panel file. The build used to write `data/panel_hf.csv` and a
hand-run `cp` copied it to `data/panel.csv`; the two files were byte-identical
and both were committed, so the second copy is gone. `data/panel_frames.csv` is
the older frames panel, kept because this page compares against it.
