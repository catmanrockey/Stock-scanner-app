# Tiingo: are we still pulling?

> **Historical measurement.** This snapshot was measured 2026-12-13. The schedule changed on 2026-12-15: `.github/workflows/backfill-prices.yml` now runs days 1-10 at 05:05 UTC, one batch of 48 symbols a day (480 a month, under the 500-symbol cap). See `reports/update_plan.md` for the current schedule.

Measured 2026-12-13 from the files the worker keeps in `cache/`.

## Short answer

**Yes, the worker is still pulling. We are not near the monthly cap.**

| Cap | Limit | Used | Left |
|---|---|---|---|
| Different symbols this month (2026-12) | 500 | **96** | 404 |
| Requests today (2026-12-13) | 1,000 | **96** (`cache/tiingo_requests_2026-12-13.txt`) | 904 |
| Requests this hour | 50 | stops on the first 429 | - |

The worker is `tools/tiingo_worker.py`. At the time of this measurement the
workflow `.github/workflows/backfill-prices.yml` ran it every hour from `main`.
Each run
takes up to 48 names, saves the files, commits them and pushes. Three of every
four slots go to a name with no price file at all.

## Where it stands

- **396 of 873 delisted names** still have no Tiingo file (`cache/TIINGO_PROGRESS.txt`,
  last written 2026-12-13 19:35).
- **67 names answer 404** and are in `cache/tiingo_bad.txt`. They are never asked
  for again.
- At 48 names an hour and 396 left, about **9 more hourly runs** would use the
  rest of the queue, but the monthly cap of 500 different symbols allows about
  **400 more this month**. The daily cap of 1,000 requests is the tighter one: the
  worker stops cleanly at each cap and starts again in the next hour or month.

## A guard added today

A ticker is reused after a company leaves. The worker used to save whatever
Tiingo returned, so BBBY, CSRA, NFX and others arrived as a different company
under the same symbol. Now a file whose first row is **after the last day of
membership** is refused and the ticker goes to `cache/tiingo_bad.txt` with that
reason. A file that starts inside the spell is kept; the panel cuts it at the
last membership day when it builds a row.

The old files stay on disk. They do no harm: `tools/build_panel.py` cuts every
series at the member's last day, so a later company's prices cannot fill a
12-month window. Cutting the files on disk was tried and undone: it also cut
names that left and rejoined (AA, ALK, AIV), because their membership file holds
only the first spell.
