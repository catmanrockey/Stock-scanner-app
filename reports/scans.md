# Saved scans

Every scan is kept in full under `cache/scans`, one compressed file per run.
The scan log keeps the first row per name and day; this keeps every run, with every number the screen showed. Nothing here is edited or filled in.

3 scans saved, 251 KB in total. Newest: 2026-12-28T23:19:34Z.

| Saved (UTC) | Run | Names | In buy zone (current guard) | Median score | File |
|---|---|---|---|---|---|
| 2026-12-28T23:19:34Z | slot1 | 505 | 4 | 43.7 | `2026-12-28_231934_slot1.csv.gz` |
| 2026-12-15T03:44:13Z | slot1 | 505 | 5 | 42.7 | `2026-12-15_034413_slot1.csv.gz` |
| 2026-12-13T04:13:11Z | manual | 25 | 2 | 42.6 | `2026-12-13_041311_manual.csv.gz` |

Older rows are in `cache/scans/index.csv`. A scan is never overwritten.

These files are for reference and for backtests. They are not a promise that a method works: read `reports/record.md` first.
