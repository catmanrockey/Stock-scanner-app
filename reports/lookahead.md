# Look-ahead test on the frozen mix

Run 2026-12-13 14:24. Read 396 cached filing files (0 unreadable). No network.

## First filing against latest filing (look-ahead only)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 3,696 | 0.000 | 0.000 | 2% |
| gross profit/assets | 1,405 | 0.000 | 0.008 | 7% |
| accruals | 3,858 | 0.000 | 0.002 | 2% |
| Ohlson O | 1,921 | 0.000 | 0.043 | 15% |

## First filing against the panel (look-ahead plus fiscal pairing)

| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |
|---|---|---|---|---|
| book/market | 3,671 | 0.003 | 0.047 | 21% |
| gross profit/assets | 1,404 | 0.001 | 0.052 | 23% |
| accruals | 3,858 | 0.001 | 0.015 | 8% |
| Ohlson O | 1,922 | 0.013 | 0.377 | 45% |

## The frozen mix on the same rows

796 rows where all three sets have all four signals, 109 names. Yearly best fifth, equal weight, 10 basis points a side on names that change.

| Signal set | Spread after costs | Years beaten | Years used | Turnover |
|---|---|---|---|---|
| pit | +8.51 pts | 8/12 | 12 | 49% |
| latest | +8.35 pts | 8/12 | 12 | 51% |
| panel | +10.05 pts | 8/12 | 12 | 51% |

## Verdict

Look-ahead moves the frozen spread by 0.16 points a year (+8.35 with the newest filings, +8.51 with the first filing). Less than the 0.3-point bar, so the bias is small on this sample.

Read the three columns against each other, not against the +4.3 in reports/record.md. This table holds only names whose four inputs are tagged and whose price file reaches the cut-off, and that subset earns more than the full panel does.

Against the panel as saved, the first-filing rebuild differs by 1.54 points. That number carries two changes at once: the look-ahead and the period pairing, because the panel pairs a balance sheet from one date with an income statement from another for non-December filers.

## Check: December filers only

2,710 rows end on 31 December, so the frame date and the filing date are the same period. The panel and the latest-filing rebuild should agree here.

| Signal | Rows | Median gap | 90th percentile |
|---|---|---|---|
| book/market | 2,575 | 0.000 | 0.035 |
| gross profit/assets | 722 | 0.000 | 0.000 |
| accruals | 2,708 | 0.000 | 0.007 |
| Ohlson O | 1,252 | 0.001 | 0.036 |

The median gap is zero and the 90th percentile stays at or below 0.04, so the extraction reads the same value the panel holds wherever the two periods line up. The gap against the panel above therefore comes from the non-December filers, not from a reading error.

## Limits

- This reads 396 cached filing files, not the whole index. Only 109 names produce a complete frozen-mix row, because a gross profit or a current ratio has to be tagged as well.
- The price and the forward return are held fixed, so the comparison shows the filing change alone.
- A fiscal year whose 10-K came more than 120 days after the year end is left out of the first-filing set, because a screen could not have read it.
- Restatements filed inside the 120 days count as the first filing. That window is wider than the 60 days a large accelerated filer has.

