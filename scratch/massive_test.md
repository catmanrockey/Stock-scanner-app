# Massive (Polygon) live test with MASSIVE_API_KEY

Tested 2026-12-15 from this workspace. Key was read from the environment only and
never printed or saved. About 55 API calls, spaced 12.3 seconds apart (4.9 calls
a minute). No 429 rate-limit reply was seen. Raw replies are in
`scratch/massive_test.json`.

## Bottom line

- The `MASSIVE_API_KEY` works. Both `api.massive.com` and `api.polygon.io` answer
  HTTP 200. Responses carry `x-polygon-cluster-name`; the API is Polygon under
  its new name.
- The key behaves like **Stocks Basic**: grouped daily works with
  `include_otc=true`, history stops about two years back, snapshot is refused
  (403), and a past-date request is refused (403).
- **Massive adds almost nothing for the 72 no-quote names.** Across 7 sampled
  trading days from 2025-01-02 to 2026-12-11, only **6 of the 72** ever appear in
  grouped daily with OTC on, and all 6 are OTC **warrants** (ALSWF, CTSWF, SHAZW,
  TICAW, TOGIW, VRMWW). All 6 are in the 33 duplicate-CIK group. **0 of the 39
  unique-CIK names** appear on any sampled day.
- **Tiingo is better than Massive for these names.** For the same 6 names Tiingo
  returned usable daily rows earlier; Massive returns only trade prints, so
  thinly traded OTC names show 0 to 48 rows in two years:
  - BSTT: Tiingo 485 rows, Massive **0**
  - CPTKW: Tiingo 432 rows, Massive **48**
  - GCGJ: Tiingo 345 rows, Massive **0**
  - HGIT: Tiingo 163 rows, Massive **1**
  - ROSS: Tiingo 485 rows, Massive **ticker not found (404)**
  - TEGO: Tiingo 42 rows, Massive **0**
- One real gain for the partnership group: the preferred line `ET-PI` (Yahoo has
  1 row) is on Massive as **`ETpI`** with **488 daily rows** from 2025-01-02 to
  2026-12-11. Massive writes preferred classes with a lower-case `p`
  (`ETpI`), not a hyphen (`ET-PI`), so `DLNG-PA`, `NGL-PB`, `NGL-PC` were refused
  as invalid tickers and were not retried in `p` form.

## Plan limits seen in replies

| Test | Call | Reply |
| --- | --- | --- |
| Grouped daily, 2026-12-11, no OTC | `/v2/aggs/grouped/locale/us/market/stocks/2026-12-11` | 200, 12,658 rows |
| Grouped daily, 2026-12-11, `include_otc=true` | same with `include_otc=true` | 200, 16,872 rows (4,214 extra OTC tickers) |
| Old grouped date, 2024-12-16, OTC | same | 200, 15,391 rows |
| Older grouped date, 2024-12-11, OTC | same | **403 NOT_AUTHORIZED** "past historical entitlements" |
| Snapshot, `ZARE` | `/v2/snapshot/locale/us/markets/stocks/tickers` | **403 NOT_AUTHORIZED** "not entitled to this data" |
| Batch ticker details, `ticker=ZARE,BSTT,APLR` | `/v3/reference/tickers` | **400** "Invalid ticker parameter" (one ticker a call) |
| Ticker details, one ticker | `/v3/reference/tickers/{t}` | 200 for valid tickers; 404 for ROSS, CORE, FFLY |
| Daily range, OTC ticker with `include_otc=true` | `/v2/aggs/ticker/{t}/range/1/day/2025-01-01/2026-12-11` | 200 with rows or 200 with 0 rows |
| Rate limit | 12.3 s spacing, about 55 calls | no 429 |

History window seen: 2024-12-16 gave 200, 2024-12-11 gave 403. So the key holds
about 2 years of history, matching the Stocks Basic plan. The previous
2026-12-12 grouped call returned 0 rows because that date was a Saturday.

## The 72 no-quote names on Massive

### Grouped daily with OTC, 7 sampled trading days

| Date | Rows in grouped reply | Missing 72 present |
| --- | ---: | --- |
| 2025-01-02 | 14,969 | ALSWF, CTSWF, TOGIW |
| 2025-03-03 | 15,078 | ALSWF, CTSWF, TOGIW |
| 2025-09-02 | 15,575 | TOGIW, VRMWW |
| 2026-03-02 | 16,308 | TOGIW |
| 2026-06-01 | 16,726 | SHAZW, TOGIW |
| 2026-09-01 | 16,517 | TICAW, TOGIW |
| 2026-12-11 | 16,872 | CMCWF, TOGIW |

All 6 tickers that appear are warrants (`type = WARRANT`, OTC Link). None of
the 39 unique-CIK names appears on any sampled day, including the ones Tiingo
covers.

### Ticker details and daily range on the no-quote names

Details were checked for 10 of the 39 unique-CIK names:

| Ticker | Massive reference | Type / market | Daily rows, 2025-01-01 to 2026-12-11 |
| --- | --- | --- | ---: |
| BSTT | found | CS / OTC Link | 0 |
| GCGJ | found | CS / OTC Link | 0 |
| CPTKW | found | WARRANT / OTC Link | 48 (last 2026-12-08) |
| HGIT | found | OS / OTC Link | 1 (2026-04-23) |
| TEGO | found | CS / OTC Link | 0 |
| ZARE | found | CS / OTC Link | 0 |
| GLEI | found | CS / OTC Link | 0 |
| ROSS | **404 not found** | - | not checked |
| CORE | **404 not found** | - | 0 |
| FFLY | **404 not found** | - | 0 |

Range was checked for 20 of the 39 unique-CIK names (the 10 above plus APLR,
BYOP, PGIM, PRXA, SGST, GPOD, HAMVF, KBGHF, KNIH, ODRS, SCVE). Only CPTKW (48
rows) and HGIT (1 row) had any row. All other 18 returned 0 rows. Those 18
include all 11 names where Tiingo found metadata but 0 price rows (APLR, BYOP,
CORE, FFLY, GLEI, GPOD, HAMVF, KBGHF, KNIH, ODRS, SCVE).

19 of the 39 unique-CIK names were not range-tested (CPLX, CWLXF, GOTV, ILXP,
LGSP, LLPS, MRCL, NYO, PVIT, RMGL, RWDMU, SEQC, SKG, TPTI, TVCN, WNHK, XAEIU,
YTFD, and ROSS). Based on the pattern above they are also OTC shells, funds,
warrants or pending listings. A full sweep would cost 19 more range calls (about
4 minutes at the plan rate).

## Spot check: the 41 partnership-skipped names

On 2026-12-11 grouped daily with OTC, **34 of the 41** partnership-skipped names
appear (for example ET and MPLX). The 7 absent names were:

| Ticker | What Massive has |
| --- | --- |
| ESBA | reference OK (UNIT, ARCX); range 437 rows (2025-01-02 to 2026-12-09) |
| OGCP | reference OK (UNIT, ARCX); range 220 rows (2025-01-03 to 2026-12-07) |
| FGPR | reference OK (UNIT, OTC Link); range 455 rows (2025-01-02 to 2026-12-10) |
| ET-PI | invalid with hyphen; `ETpI` exists (PFD): range **488 rows** (2025-01-02 to 2026-12-11) |
| DLNG-PA, NGL-PB, NGL-PC | invalid with hyphen; `p` form not tested |

So for the partnership group, Massive is a useful backup or replacement for
ET-PI history only. Yahoo already gives 40 of the 41 a price and 723 to 751 rows
of history.

## Licence

The licence was not re-verified live in this test. The prior hunt
(`reports/data_sources_hunt.md`) records that the free Stocks Basic plan is for
personal use only and that public display needs a paid licence. Do not show
Massive data to the public until the terms are checked.

## What to do with this

1. Do not add Massive to the scheduled jobs for the 72 missing names. It gives
   fewer rows than Tiingo for the same names, and has a 2-year history cap and a
   5 calls a minute limit.
2. The only live gains seen: ET-PI history via `ETpI` (partnership group) and
   6 OTC warrants in grouped daily (all already covered by another ticker in the
   scan, so not new companies).
3. If Massive is kept at all, it is a cheap one-call-a-day OTC sweep for listed
   names (`grouped daily include_otc=true`, 1 call covers all ~16,900 tickers),
   not a fix for the missing 72.
4. Massive does not change the decision on partnerships or the research freeze.
