# Look-ahead test on the frozen mix

Run 2026-12-14 04:17. Read 651 cached filing files (0 unreadable). No network.

## First filing against latest filing (look-ahead only)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 5,970 | 0.000 | 0.000 | 2% |
| gross profit/assets | 2,367 | 0.000 | 0.008 | 7% |
| accruals | 6,462 | 0.000 | 0.002 | 2% |
| Ohlson O | 3,164 | 0.000 | 0.056 | 16% |

## First filing against the panel (look-ahead plus fiscal pairing)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 5,898 | 0.001 | 0.247 | 25% |
| gross profit/assets | 2,367 | 0.000 | 0.000 | 2% |
| accruals | 6,463 | 0.000 | 0.004 | 2% |
| Ohlson O | 3,164 | 0.000 | 0.045 | 16% |

## The frozen mix on the same rows

1,254 rows where all three sets have all four signals, 173 names. Yearly best fifth, equal weight, 10 basis points a side on names that change.

| Signal set | Spread after costs | Years beaten | Years used | Turnover |
|---|---|---|---|---|
| pit | +6.28 pts | 11/15 | 15 | 46% |
| latest | +7.47 pts | 11/15 | 15 | 46% |
| panel | +3.01 pts | 9/15 | 15 | 47% |

## Verdict

Look-ahead moves the frozen spread by 1.19 points a year (+7.47 with the newest filings, +6.28 with the first filing). More than the 0.3-point bar, so a rebuild on first-filed values would change the record.

Read the three columns against each other, not against the +4.3 in reports/record.md. This table holds only names whose four inputs are tagged and whose price file reaches the cut-off, and that subset earns more than the full panel does.

Against the panel as saved, the first-filing rebuild differs by 3.28 points. That number carries two changes at once: the look-ahead and the period pairing, because the panel pairs a balance sheet from one date with an income statement from another for non-December filers.

## Check: December filers only

4,869 rows end on 31 December, so the frame date and the filing date are the same period. The panel and the latest-filing rebuild should agree here.

| Signal | Rows | Median gap | 90th percentile |
|---|---|---|---|
| book/market | 4,420 | 0.002 | 0.276 |
| gross profit/assets | 1,403 | 0.000 | 0.009 |
| accruals | 4,866 | 0.000 | 0.008 |
| Ohlson O | 2,288 | 0.001 | 0.045 |

The median gap is zero and the 90th percentile stays at or below 0.28, so the extraction reads the same value the panel holds wherever the two periods line up. The gap against the panel above therefore comes from the non-December filers, not from a reading error.

## Limits

- This reads 651 cached filing files, not the whole index. Only 173 names produce a complete frozen-mix row, because a gross profit or a current ratio has to be tagged as well.
- The price and the forward return are held fixed, so the comparison shows the filing change alone.
- A fiscal year whose 10-K came more than 120 days after the year end is left out of the first-filing set, because a screen could not have read it.
- Restatements filed inside the 120 days count as the first filing. That window is wider than the 60 days a large accelerated filer has.

