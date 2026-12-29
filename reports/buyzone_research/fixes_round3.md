# Round-three data and tool fixes

Date: 2026-12-29. Worker `fix`. No frozen score, weight, rank, bucket, buy-zone
rule, alert, `reports/decisions.md` or app file was changed. All existing
uncommitted changes from the previous round were left in place.

## 1. Bottom line

- Fixed the **15 active membership CIKs** that were wrong: 14 in
  `data/sp400_membership.csv` and 1 in `data/sp600_membership.csv`. SEC
  submissions confirmed the current registrant for each one. For S&P 600,
  **595 of 603** active rows match the saved SEC ticker map; eight tickers
  are absent from the saved map, and six of those were verified by SEC
  submissions. `HLX` and `INDV` need current-membership review after 2026
  corporate actions (see section 2.1).
- Also fixed **7 historical S&P 400 rows** where the saved CIK had no filing in
  the membership spell and the current SEC registrant matched the company.
- Left **10 historical S&P 400 rows** unchanged because the saved CIK is a
  predecessor or the ticker was reused (for example CPWR is Compuware in the
  saved row, but the SEC ticker map now points CPWR at Ocean Thermal Energy).
- Updated the two membership builders so the next refresh keeps these fixes:
  `tools/fetch_midcap.py` prefers the current SEC CIK for open spells,
  preserves old CIKs for unchanged historical spells, cleans Wikipedia
  footnote tickers, and refuses a broken membership page. `tools/fetch_sp600.py`
  uses the SEC CIK when known, cleans footnotes, and refuses an abnormal list.
- Added three safe biweekly data steps: `sp400_membership`,
  `sp600_membership` and `wide_facts_extra`. The data phase now plans 21 steps
  (was 18). No paid API is used.
- Did **not** patch the XOM row in `data/whole_market_scan.csv.gz` or
  `data/whole_market/status.json`. Left `panel_sp600.csv` without a scheduled
  rebuild because no safe builder exists yet. Reasons are in section 5.

## 2. Membership CIK fixes

### Active rows fixed (15 total)

Verified against `cache/company_tickers.json` and SEC submissions
(`https://data.sec.gov/submissions/CIK##########.json`). In each case the old
CIK belonged to a predecessor, a subsidiary, or an unrelated company:

| File | Ticker | Old CIK (old entity) | New CIK (current entity) |
|---|---|---:|---|
| sp400 | AN | 766916 (BP AMOCO CO) | 350698 (AUTONATION, INC.) |
| sp400 | ANF | 1848 (ABERCROMBIE & FITCH CO) | 1018840 (ABERCROMBIE & FITCH CO /DE/) |
| sp400 | CCK | 878204 (CROWN GROUP INC) | 1219601 (CROWN HOLDINGS, INC.) |
| sp400 | FTI | 1135152 (FMC TECHNOLOGIES INC) | 1681459 (TechnipFMC plc) |
| sp400 | GHC | 716314 (GRAHAM CORP, ticker GHM) | 104889 (Graham Holdings Co) |
| sp400 | GME | 1360490 (GameStop (LP), LLC) | 1326380 (GameStop Corp.) |
| sp400 | MAT | 1284721 (MATTEL INC) | 63276 (MATTEL INC /DE/) |
| sp400 | NOV | 1391774 (NOV HOLDINGS LLC) | 1021860 (NOV Inc.) |
| sp400 | RIG | 1278664 (TRANSOCEAN HOLDINGS INC) | 1451505 (Transocean Ltd.) |
| sp400 | UNM | 795581 (UNUM CORP) | 5513 (Unum Group) |
| sp400 | VFC | 1498546 (VF Holding Corp.) | 103379 (V F CORP) |
| sp400 | VNO | 1040765 (VORNADO REALTY LP) | 899689 (VORNADO REALTY TRUST) |
| sp400 | WHR | 1170279 (WHIRLPOOL CORP) | 106640 (WHIRLPOOL CORP /DE/) |
| sp400 | ZION | 1642140 (Zions Bancorporation old) | 109380 (ZIONS BANCORPORATION, NATIONAL ASSOCIATION /UT/) |
| sp600 | SUPN | 1356576 (SUPERNUS PHARMACEUTICALS, INC.) | 1625297 (Supernus, Inc.) |

Tickers, dates, row counts and all non-CIK columns are unchanged from
HEAD (verified column by column). `sp400_membership.csv` stays 988 rows;
`sp600_membership.csv` stays 603 rows.

### Historical rows fixed (7 more)

These saved CIKs had no filings inside the saved membership spell, and the SEC
current registrant for the same ticker had filings there:

| Ticker | Spell | Old CIK | New CIK |
|---|---|---|---:|
| ANF | 2013-12-20..2016-10-03 | 1848 (last filing 2008) | 1018840 |
| BLDR | 2020-08-17..2023-12-18 | 1339450 (last filing 2011) | 1316835 |
| CPRI | 2021-01-07..2026-09-21 | 881601 (last filing 2002) | 1530721 |
| POOL | 2016-01-27..2020-10-07 | 79483 (last filing 2000) | 945841 |
| RIG | 2017-07-26..2020-09-21 | 1278664 (last filing 2004) | 1451505 |
| SEDG | 2019-10-18..2021-12-20 | 1867752 (Cian PLC, wrong company) | 1419612 |
| TRIP | 2019-12-13..2023-09-18 | 1387337 (last filing 2010) | 1526520 |

### Historical rows left unchanged (10 S&P 400)

The remaining mismatches against today's SEC ticker map are not safely
rewritable without checking each old filing:

- `CPWR` 2012-2014: saved 859014 is Compuware, the company in the index then;
  today's ticker CPWR points at Ocean Thermal Energy Corp (827099). Do not
  replace.
- `CZR`, `MKTX`, `NAVI`, `NBR`, `NE`, `OI`, `PRGO`, `SATS`, `XRX`: saved CIKs
  are predecessor/former registrants or the ticker moved to a new holding
  company. Some old CIKs still filed during the spell, so the current ticker
  map is not automatically right for history.

`sp600_membership.csv` has no remaining historical rows. **595 of 603**
active rows match the saved SEC ticker map. Eight active tickers are absent
from the saved map: `ACA, HLX, INDV, ITGR, LXP, PCRX, QRVO, RAMP`. SEC
submissions verified `ACA` (1739445, Arcosa), `ITGR` (1114483, Integer
Holdings), `LXP` (910108, LXP Industrial Trust), `PCRX` (1396814, Pacira),
`QRVO` (1604778, Qorvo) and `RAMP` (733269, LiveRamp). Two need review:

- `HLX` 866829: SEC now shows CIK 866829 as **Hornbeck Offshore Services**
  (ticker `HOS`, formerly Helix Energy Solutions Group). The row still says
  Helix with ticker `HLX`; the ticker/name should be checked against current
  membership before use.
- `INDV` 1625297 and `SUPN` 1625297 share the same CIK after the 2026
  Indivior/Supernus merger (EDGAR name Supernus, Inc.). Two active S&P 600
  rows cannot be treated as separate registrants with the same CIK without
  review.

These two rows were left unchanged rather than guessed. Other duplicate
active CIKs (`CENT/CENTA`, `RUSHA/RUSHB`, `UAA/UA`) are legitimate share
classes.

### Builder changes

- `tools/fetch_midcap.py`:
  - `clean_ticker()` removes Wikipedia footnote and share-class notes and
    validates the ticker shape.
  - Open membership spells use the current SEC ticker-map CIK first, then the
    saved open-row CIK, then the S&P 500 fallback. Closed historical spells
    keep their saved CIK before falling back, so a reused ticker cannot be
    changed to a different company.
  - Refuses to write when the open member count is outside 300-600.
- `tools/fetch_sp600.py`:
  - `clean_ticker()` and `sec_ciks()` (saved `cache/company_tickers.json`, or
    the SEC file if the cache is missing).
  - Uses the SEC CIK over the Wikipedia CIK when the SEC knows the ticker.
  - Refuses to write when the member count is outside 400-1000.

Both scripts were tested to `/tmp` copies with live Wikipedia/SEC data:
`fetch_sp600` wrote 603 rows with 0 active SEC mismatches; `fetch_midcap`
wrote 990 rows with 399 open members and 0 active SEC mismatches, preserving
the saved historical CIKs (blank CIKs fell from 90 to 85 because a few missing
ones were filled). The saved production files were not replaced by the live
rebuild; only the CIK columns were changed.

## 3. Scheduled refresh steps added

In `tools/biweekly_refresh.py` `DATA_STEPS`:

1. `sp400_membership` after the S&P 500 `membership` step:
   `tools/fetch_midcap.py membership`, timeout 900s, optional.
2. `sp600_membership` next:
   `tools/fetch_sp600.py`, timeout 300s, optional.
3. `wide_facts_extra` before `wide_screen`:
   `tools/facts_fallback.py --limit 200`, timeout 1200s, optional. Running it
   before the screen build lets the same run use any newly filled blanks.

Existing step order is preserved. `--dry-run --phase data` plans 21 data
steps (18 before). `--check` passes.

## 4. XOM row and universe status left unchanged

`data/whole_market_scan.csv.gz` still has the old XOM row (CIK 2115436,
`Low Data (8/16 tests)`, old filing URL). The fixed `data/wide_screen.csv`
has XOM CIK 34088 with annual facts. A safe minimal patch would need to rebuild
XOM's scan row, score, tests, filing links and gates; changing only CIK or
company would leave contradictory data and could change frozen status or
ranks. Per the earlier decision, the next normal whole-market scan will read
the fixed wide screen and update it. `data/whole_market/status.json`
(`universe: 6611`) still matches the saved scan's 6,540 audited rows, so it
was left unchanged too.

## 5. `panel_sp600.csv` not scheduled

No safe rebuild was added:

- `tools/build_panel.py --members data/sp600_membership.csv --out
  data/panel_sp600.csv` would use only today's 603 members. The saved
  `sp600_membership.csv` has no start dates, so this would drop delisted names
  and turn a historical panel into a current-members-only survivor panel.
- `data/sp600_membership_pit.csv` has 1,685 spells for 1,625 tickers, but
  1,056 rows have no CIK (`tools/match_sp600_ciks.py` is only a matcher, not a
  verified full fix). Building a panel from it needs verified point-in-time
  CIKs first.
- Needed later: a dedicated small-cap panel builder that uses verified
  point-in-time membership and preserves delisted names, plus a test against
  the saved 3,265-row panel.

## 6. Checks run

- `python -m py_compile tools/fetch_sp600.py tools/fetch_midcap.py tools/biweekly_refresh.py`:
  PASS.
- `python tools/biweekly_refresh.py --check`: PASS.
- `python tools/biweekly_refresh.py --dry-run --phase data`: PASS, 21 data
  steps (sp400/sp600 membership and wide_facts_extra present).
- `python tools/wide_screen.py --check`: PASS (6,629 rows, 6,629 tickers;
  the guard that ignores sp400/sp600 membership CIKs was left in place).
- `python tools/source_coverage.py --check`: PASS (1,472 Yahoo names, 2,010
  SEC files, 6,824 panel rows).
- `python tools/data_check.py`: PASS, 0 fail, 2 known warnings (price
  double-check and panel coverage), 93 PASS lines.
- Membership verification: S&P 400 active rows have 0 mismatches against the
  saved SEC map (399 active rows). S&P 600 has 595 of 603 active rows matching
  the saved map, with eight tickers absent from the map and two (`HLX`, `INDV`)
  needing review as above. Tickers, dates, row counts and non-CIK columns are
  unchanged from HEAD.

## 7. Files changed by this worker

- `data/sp400_membership.csv` — 21 CIK cells fixed (14 active + 7 historical).
- `data/sp600_membership.csv` — 1 CIK cell fixed (SUPN).
- `tools/fetch_midcap.py` — CIK precedence, history preservation, ticker
  cleanup, guard.
- `tools/fetch_sp600.py` — SEC CIK preference, ticker cleanup, guard.
- `tools/biweekly_refresh.py` — three new optional data steps.
- `reports/buyzone_research/fixes_round3.md` — this report.

No other file was intentionally edited. Other modified files in `git status`
belong to earlier work or the other round-three workers.
