# Rebuild check: the new facts layer against the saved panel

Every number on this page comes from `data/panel.csv`, `data/panel_hf.csv` or the
run log of the command that made it. The saved panel was not touched.

## 1. What was slow, and what it costs now

`tools/facts_sources.annual_facts` cost about **0.9 s per call**. The full build
asks for about 8,000 company-years, so it took over an hour and was killed twice.

Three causes, now fixed:

| Cause | Fix | Effect |
|---|---|---|
| The 5M-row extract was filtered per tag on every field, and the per-company cache held only 40 companies | one numpy array per company and tag, sorted by filing date; a backwards scan takes the last value filed per period end | the filter is about 20 us instead of about 2 ms |
| SEC `companyfacts` files (3.8 MB each) were parsed whole and only 8 were kept | each file is parsed once into only the tags this project reads, as arrays, about 100 KB | hundreds fit in memory, no re-parse |
| The empty frames folder was checked twice per tag | asked once per process | thousands of filesystem calls removed |

Measured after the change: **42 ms per call** (120 calls in 5.08 s, 40 companies x
3 years), against about 900 ms before. A cold call adds 8.4 s to load the
parquet, once.

## 2. The run

`python tools/build_panel.py --facts hf` on 2026-12-13:

- total wall time **404 s (6 min 44 s)**;
- seconds per year: 2011 6, 2012 8, 2013 9, 2014 10, 2015 12, 2016 15, 2017 16,
  2018 17, 2019 17, 2020 21, 2021 54, 2022 29, 2023 33, 2024 33, 2025 61;
- median 17 s per year, slowest 61 s (2025, when the most names are live);
- 1,576 company-years skipped for missing data, 80 of them because the price
  file stopped before the member left.

## 3. What the new panel holds

| | Saved panel | New panel |
|---|---|---|
| Rows | 4,700 | **6,639** |
| Names | 518 | **638** |
| 2010 rows | 198 | 248 |
| 2015 rows | 289 | 393 |
| 2020 rows | 337 | 452 |
| 2025 rows | 362 | 481 |

121 names are new (ABNB, ACN, AES, AKAM, ALGN ...), and one is gone: CHK, which
now files as EXE.

Share counts are on the price basis in 6,614 rows (`split_adjusted`) and as
filed in 25, where no split factor exists. The basis is written in every row.

## 4. Which source supplied each row

| Source | Rows |
|---|---|
| Hugging Face extract (all rows, at least one field) | 6,639 |
| ... and SEC companyfacts for a field the extract lacks | 5,313 |
| ... and the wide table for a share count | 1,292 |
| ... and nothing else (`hf` only) | 19 |
| SEC frames | 0 (the cache is empty on this machine, so that path was not exercised) |

## 5. Mixed periods: 2,786 rows (42%)

A row is labelled `mixed` when at least one field comes from an instant that is
not the year end. This is a field-level label, not a broken balance sheet: the
core fields (`assets`, `rev`, `ni`, `equity`) share one period end, and one or
two debt or equity tags carry a different one.

Examples: AIG 2010 (`debt_cur`), AIZ 2010 (`equity`), CCE 2010 (`debt`,
`debt_cur`). The label counts the row even when the stray field is one line item,
so 42% is an upper bound on how much the row-level pairing is off.

## 6. How far the signals moved on rows both panels hold

4,606 (ticker, year) rows are in both files.

| Signal | Rows compared | Median absolute change | 90th percentile | Share that moved more than 0.02 |
|---|---|---|---|---|
| book/market | 4,315 | 0.0054 | 0.29 | 33% |
| gross profit/assets | 2,798 | 0.0011 | 0.057 | 23% |
| accruals | 4,595 | 0.000004 | 0.018 | 9% |
| Ohlson O | 3,848 | 0.0026 | 0.52 | 40% |

No row changed the sign of book/market. The large 90th percentile for Ohlson O
and book/market comes from rows where the old panel used a December balance
sheet for a company with a different year end.

## 7. The frozen mix on each panel

Best fifth, equal weight, one year, 10 basis points a side, name floor 8. The
floor never binds: a fifth of 366 to 481 names is 73 to 96 names.

| Panel | Spread after costs | Years beaten | Turnover | Names swapped |
|---|---|---|---|---|
| Saved (`data/panel.csv`) | +4.30 points | 11 of 16 | 47.0% | 247 |
| New (`data/panel_hf.csv`) | **+3.13 points** | 10 of 16 | 45.4% | 304 |

The gap is 1.17 points. Part of it is the wider panel: with 121 more names the
average member is a different set, and 2,786 rows now carry at least one field
from a different period end than the old build used.

## 8. What this is not

- It is not a record number. The new panel is bigger but still a subset of the
  S&P 500, and the S&P 400 and 600 panels were not rebuilt.
- `gross profit/assets` is empty in 2,772 of 6,639 rows (42%), because many
  companies do not tag gross profit and the revenue-minus-cost fill needs both
  tags. One of the four frozen signals is therefore thinner than the others.
- The frames source was not exercised: the cache is empty, and the build never
  touched the network.

Re-run:

    python tools/build_panel.py --facts hf        # writes data/panel_hf.csv
