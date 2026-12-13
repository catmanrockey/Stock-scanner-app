# Rebuild check: merged facts layer against the saved panel

Old panel: `data/panel.csv`, 4,700 rows, 518 names.
New panel: `/tmp/panel_hf_test.csv`, 290 rows, 21 names.
Rows both hold: 220.

## The four frozen signals on the shared rows

| Signal | Median change | 90th percentile change | Rows compared |
|---|---|---|---|
| bm | 0.0031 | 0.0443 | 212 |
| gpa | 0.0016 | 0.0402 | 130 |
| accruals | 0.0002 | 0.0081 | 220 |
| ohlson | 0.0263 | 0.3839 | 175 |

## The frozen mix on the shared rows only

The shared rows are too few for the record's 8-name floor, so the two spreads below use a 2-name floor. This is a comparison, not a record number. 

| Panel | Spread a year after costs | Years beaten | Years |
|---|---|---|---|
| Saved panel | +1.6 pts | 8/16 | 16 |
| Rebuilt panel | +0.1 pts | 9/16 | 16 |

The rebuild moves the frozen spread by -1.50 points a year on the same rows. A move near zero means the new source agrees with the old one; a large move needs an explanation before the records are regenerated.

## `facts_source` in the new panel

- companyfacts+derived+hf: 145
- companyfacts+hf: 62
- companyfacts+derived+hf+mixed: 55
- companyfacts+hf+mixed: 28

## `shares_basis` in the new panel

- as_filed: 290

The share count is as filed and the price is split-adjusted, exactly as in the saved panel. The old panel carries the same mismatch, so the comparison is fair; a later step needs split factors to remove it.

