# Rebuild check: merged facts layer against the saved panel

Old panel: `data/panel.csv`, 6,776 rows, 669 names.
New panel: `/workspace/chats/80c8917edef6a33d1b7bbb56/data/panel_frames.csv`, 4,700 rows, 518 names.
Rows both hold: 4,621.

## The four frozen signals on the shared rows

| Signal | Median change | 90th percentile change | Rows compared |
|---|---|---|---|
| bm | 0.0000 | 0.2438 | 4,337 |
| gpa | 0.0003 | 0.0492 | 2,946 |
| accruals | 0.0000 | 0.0150 | 4,618 |
| ohlson | 0.0001 | 0.3558 | 3,867 |

## The frozen mix on the shared rows only

The record holds at least 8 names a year. 

| Panel | Spread a year after costs | Years beaten | Years |
|---|---|---|---|
| Saved panel | +2.8 pts | 8/16 | 16 |
| Rebuilt panel | +3.9 pts | 11/16 | 16 |

The rebuild moves the frozen spread by +1.05 points a year on the same rows. A move near zero means the new source agrees with the old one; a large move needs an explanation before the records are regenerated.

