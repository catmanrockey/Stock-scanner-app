# Missing-name classification

Checked 2026-12-29 from saved files only. No price fetch, no EODHD call,
no audit row and no score change. Source: `reports/source_hunt_missing.md`,
`scratch/sec_72.json`, `scratch/tiingo_test.json` and
`data/whole_market_scan.csv.gz`.

## Short answer

`whole_market.missing_names()` returns **89 tickers**, but they are
**not 89 missing companies**. **33**
are another line for a CIK already in the saved scan. Only
**56 CIKs** are unique to the gap. Of those, **21** are
operating OTC/foreign corporations; **35** are non-traded
REITs, funds, SPAC/warrant lines or pending/thin issuers.

| Category | Tickers |
| --- | ---: |
| Secondary line (CIK already in scan) | 33 |
| Non-traded REIT | 5 |
| Fund/Partnership-like | 3 |
| SPAC/Blank check/Warrant | 3 |
| Pending/thin/deregistered | 24 |
| Operating OTC/Foreign corporation | 21 |
| **Total** | **89** |

## Tiingo check

The saved `scratch/tiingo_test.json` probe (since 2025-01-01) has
**345 rows for GCGJ** and **485 rows for BSTT**. The earlier 2019
long-history check in `reports/source_hunt_missing.md` found **642 rows
for GCGJ** from 2022-03-08 and **860 rows for BSTT** from 2023-07-05.

**GCGJ is the only clear operating corporation with long Tiingo history.**
BSTT is a non-traded REIT. CPTKW is a SPAC warrant, ROSS is a SPAC Class A
line, and HGIT and TEGO have too little history for the 16-test audit.

## What to do next

1. Label or hide the 33 duplicate-CIK lines. Do not map a warrant, unit or
   preferred line to the common stock.
2. Report the gap as **21 unique operating OTC/foreign corporations**, not
   89 tickers. Keep the 5 non-traded REITs, 3 funds, 3 SPAC/warrant lines
   and 24 pending/thin issuers in separate labels.
3. Add a Tiingo price fallback for GCGJ first. Add BSTT only if non-traded
   REITs are accepted. Do not audit CPTKW, ROSS, HGIT or TEGO as full
   companies yet.

## Limits

- This is a saved-file classification, not a new price or audit run.
- The 33 duplicate lines are found by matching CIK to the saved scan; the
  35 unique non-operating names use the reviewed lists in the source hunt.
- A future wide list can add a new name. The tool marks an unknown unique
  name as pending and says it needs a manual check; it does not guess.

Files: `data/missing_names_classified.csv` and this report.
