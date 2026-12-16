# Look-ahead test on the frozen mix

Run 2026-12-16 05:39. Read 648 cached filing files (0 unreadable). No network.

## First filing against latest filing (look-ahead only)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 5,903 | 0.000 | 0.000 | 2% |
| gross profit/assets | 2,424 | 0.000 | 0.008 | 6% |
| accruals | 6,613 | 0.000 | 0.002 | 2% |
| Ohlson O | 3,226 | 0.000 | 0.054 | 16% |

## First filing against the panel (look-ahead plus fiscal pairing)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 5,827 | 0.005 | 0.267 | 31% |
| gross profit/assets | 2,424 | 0.000 | 0.000 | 1% |
| accruals | 6,614 | 0.000 | 0.004 | 2% |
| Ohlson O | 3,227 | 0.000 | 0.040 | 16% |

## The frozen mix on the same rows

1,251 rows where all three sets have all four signals, 172 names. Yearly best fifth, equal weight, 10 basis points a side on names that change.

| Signal set | Spread after costs | Years beaten | Years used | Turnover |
|---|---|---|---|---|
| pit | +7.98 pts | 11/15 | 15 | 46% |
| latest | +8.21 pts | 11/15 | 15 | 45% |
| panel | +2.48 pts | 8/15 | 15 | 44% |

## Verdict

Look-ahead moves the frozen spread by 0.23 points a year (+8.21 with the newest filings, +7.98 with the first filing). Less than the 0.3-point bar, so the bias is small on this sample.

Read the three columns against each other, not against the full-panel record in reports/record.md. This table holds only names whose four inputs are tagged and whose price file reaches the cut-off, so it is a subset, not the whole index.

Against the panel as saved, the first-filing rebuild differs by 5.50 points. That number carries two changes at once: the look-ahead and the period pairing, because the panel pairs a balance sheet from one date with an income statement from another for non-December filers.

## Check: December filers only

4,869 rows end on 31 December, so the frame date and the filing date are the same period. The panel and the latest-filing rebuild should agree here.

| Signal | Rows | Median gap | 90th percentile |
|---|---|---|---|
| book/market | 4,340 | 0.006 | 0.290 |
| gross profit/assets | 1,398 | 0.000 | 0.013 |
| accruals | 4,862 | 0.000 | 0.008 |
| Ohlson O | 2,266 | 0.001 | 0.048 |

The largest median gap is 0.006 and the 90th percentile reaches 0.29. The December-filer check does not agree exactly, so do not read the gap as only non-December period mixing.

## Limits

- This reads 648 cached filing files, not the whole index. Only 172 names produce a complete frozen-mix row, because a gross profit or a current ratio has to be tagged as well.
- The price and the forward return are held fixed, so the comparison shows the filing change alone.
- A fiscal year whose 10-K came more than 120 days after the year end is left out of the first-filing set, because a screen could not have read it.
- Restatements filed inside the 120 days count as the first filing. That window is wider than the 60 days a large accelerated filer has.

