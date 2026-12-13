# Saved scans

Every scan is kept in full under `cache/scans`, one compressed file per run.
The scan log keeps the first row per name and day; this keeps every run, with every number the screen showed. Nothing here is edited or filled in.

1 scan saved, 7 KB in total. Newest: 2026-12-13T04:13:11Z.

| Saved (UTC) | Run | Names | In buy zone | Median score | File |
|---|---|---|---|---|---|
| 2026-12-13T04:13:11Z | manual | 25 | 2 | 42.6 | `2026-12-13_041311_manual.csv.gz` |

Older rows are in `cache/scans/index.csv`. A scan is never overwritten.

The same day appears in three places with three numbers: this archive (25 names,
every run), the scan log (100 names, the first row per name and day) and the
alert log (61 buy and 2 sell alerts over 2 days). They measure different stores,
so the counts are not meant to match.

These files are for reference and for backtests. They are not a promise that a method works: read `reports/record.md` first.
