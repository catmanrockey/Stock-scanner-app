# S&P 500 start dates from the archive

Source: `github.com/Johnbrick123/sp500-data`, membership intervals.

Rows in `sp500_membership.csv`: 861 (after the duplicate-row cleanup on 2026-12-16; it was 881).
Rows whose start date changed in the archive pass: **435**.
Moved by more than a year: **256**.
Largest move: **17094 days**.

| Ticker | Old start | New start | End | Days |
|---|---|---|---|---|
| HWM | 2016-10-21 | 1970-01-02 | 9999-12-31 | -17094 |
| CMS | 1957-03-04 | 1999-05-03 | 9999-12-31 | +15400 |
| HIG | 1957-03-04 | 1995-12-20 | 9999-12-31 | +14170 |
| D | 2016-11-30 | 1983-06-02 | 9999-12-31 | -12235 |
| TXN | 2001-03-12 | 1970-01-02 | 9999-12-31 | -11392 |
| BKR | 2017-07-07 | 1987-04-24 | 9999-12-31 | -11032 |
| ROK | 2000-03-12 | 1970-01-02 | 9999-12-31 | -11027 |
| CCK | 2000-01-01 | 1970-01-02 | 2000-12-05 | -10956 |
| CPB | 2000-01-01 | 1970-01-02 | 2026-06-22 | -10956 |
| BEAM | 2000-01-01 | 1970-01-02 | 2014-05-01 | -10956 |
| RTN | 2000-01-01 | 1970-01-02 | 2020-04-06 | -10956 |
| SGP | 2000-01-01 | 1970-01-02 | 2009-11-03 | -10956 |
| XRX | 2000-01-01 | 1970-01-02 | 2021-03-22 | -10956 |
| SUN | 2000-01-01 | 1970-01-02 | 2012-10-10 | -10956 |
| PBI | 2000-01-01 | 1970-01-02 | 2017-03-01 | -10956 |
| HNZ | 2000-01-01 | 1970-01-02 | 2013-06-06 | -10956 |
| AVP | 2000-01-01 | 1970-01-02 | 2015-03-23 | -10956 |
| GT | 2000-01-01 | 1970-01-02 | 2019-02-27 | -10956 |
| K | 2000-01-01 | 1970-01-02 | 2025-12-11 | -10956 |
| JCP | 2000-01-01 | 1970-01-02 | 2013-12-02 | -10956 |
| WHR | 2000-01-01 | 1970-01-02 | 2024-03-18 | -10956 |
| MDP | 2000-01-01 | 1970-01-02 | 2011-01-03 | -10956 |
| GR | 2000-01-01 | 1970-01-02 | 2012-07-31 | -10956 |
| ITT | 2000-01-01 | 1970-01-02 | 2011-10-31 | -10956 |
| MRO | 2000-01-01 | 1970-01-02 | 2024-11-26 | -10956 |

The remaining rows moved by less than a year, or matched a spell with the same dates.

## Duplicate and stale rows removed on 2026-12-16

Twenty old-ticker rows were removed because a current or successor ticker row
already covered the same company spell: ACT, BHI, CCR, CDAY, COG, DLPH, FB, FLT,
HRS, JEC, JOYG, KORS, LUK, PCLN, RE, SATS, TSO, UA-C, WLP and WLTW. Three dead
companies were given their real end dates instead of the build-day stamp:
BUD 2008-11-18, FSR 2001-02-26 and NCC 2008-12-31.

After this cleanup, no row ends on 2026-12-12, within 2010-2025 no two
non-class share rows overlap on the same company CIK (pre-2010 MRK/SGP and
KFT/KRFT boundary exceptions remain), and the July member counts for 2010-2025 are
484, 488, 490, 490, 494, 499, 501, 500, 503, 505, 504, 504, 501, 501, 502 and
503. The 2019 count is **505**; it was 524. The 2010-2013 counts below 500 are
missing old members, not duplicates.
