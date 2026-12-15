# Index scan and forward record: partnership leak check

Checked 2026-12-15. Read-only. No tracked file was changed.

## Bottom line

- **No partnership leak in the saved index scans, the scan log, the alert
  scorecard, the sell log or the investor forward record.** Every name that
  matched a partnership/fund/trust pattern is a corporation or a REIT.
- **The forward record has no entity column.** `cache/scan_log.csv` holds only
  `Date, Rank, Ticker, Composite Score, Price, Bucket, Status, ...`. It has no
  Company, CIK or entity type. So a leak could not be seen after the fact.
- **The filter is name-only and can still miss a partnership.** The 11 known
  whole-market leaks come from Yahoo truncating "LP". The index path uses the
  same Yahoo short name at `android_scanner_app.py:2050`, and the Finviz path
  uses the Finviz company name at `:1583`. No leak is in the saved data today,
  but the code has the same weakness.

## What was checked

| File | Rows | Partnership hits |
| --- | ---: | ---: |
| `cache/scans/2026-12-13_041311_manual.csv.gz` | 25 | 0 |
| `cache/scans/2026-12-15_034413_slot1.csv.gz` | 505 | 0 |
| `cache/scan_log.csv` | 1,124 rows, 851 tickers, 3 days (2026-12-12 to 15) | 0 |
| `reports/alerts.csv` | 6 score rows, no tickers | 0 |
| `reports/alerts.md` | 69 buy alerts, 3 sell alerts, no tickers | 0 |
| `cache/sell_log.csv` | 3 rows (JPM, AAPL) | 0 |
| `data/investor_forward.csv` | 100 rows, 2026-12-15 | 0 |

The 11 known whole-market leaks (EPD, PAA, KRP, RSTRF, GHI, NEN, BNO, USO,
UNL, USL, UNG) are **not** in `cache/scan_log.csv`, the saved index scans or the
investor forward record.

## Name-pattern hits are all corporations or REITs

A pattern for LP, MLP, LLC, partners, trust, fund, ETF, ETN, units, preferred
and series matched 12 rows in the 505-row scan and 12 tickers in the scan log.
All are ordinary companies:

| Ticker | Company | Why it matched |
| --- | --- | --- |
| APAM | Artisan Partners Asset Management Inc. | "Partners" in the name |
| NTRS | Northern Trust Corporation | "Trust" in the name |
| PNFP | Pinnacle Financial Partners, Inc. | "Partners" in the name |
| VRTS | Virtus Investment Partners, Inc. | "Partners" in the name |
| CPT, BXMT, DLR, LXP, ESS, FCPT, MPT, NXRT, FRT | REITs (Camden, Blackstone Mortgage, Digital Realty, LXP, Essex, Four Corners, Medical Properties, NexPoint, Federal Realty) | "Trust" in the REIT name |

`data/sp600_membership.csv` has 20 name-pattern hits (AAT, ABR, ADAM, AKR,
APAM, BXMT, CSR, EPRT, FBRT, FCPT, GRBK, LXP, MPT, NXRT, PEB, PFBC, PJT, PMT,
ROAD, VRTS). All are corporations or REITs. `sp500_membership.csv` and
`data/sp400_membership.csv` have no name column, so they were checked through
the SEC registrant names below.

## SEC registrant names with LP or LLC are converted corporations

The SEC registrant name is not the current tax form. These scan-log names carry
an LP or LLC registrant name but are corporations today:

| Ticker | SEC registrant name | Current company |
| --- | --- | --- |
| ARES | ARES MANAGEMENT LP | Ares Management Corp |
| BR | BSG LLC | Broadridge Financial Solutions, Inc. |
| CC | CHEMOURS COMPANY, LLC | Chemours Co |
| CG | CARLYLE GROUP L.P. | Carlyle Group Inc. |
| GEV | GE VERNOVA LLC | GE Vernova Inc. |
| HCC | WARRIOR MET COAL, LLC | Warrior Met Coal, Inc. |
| HONA | HONEYWELL AEROSPACE LLC | Honeywell Aerospace Inc. |
| KKR | KKR & CO. L.P. | KKR & Co. Inc. |
| NATL | NCR ATMCO, LLC | NCR Atleos Corp |

The same 5 of these (ARES, CC, CG, HCC, NATL) are in the 505-row saved scan.
None is a K-1 partnership.

## The partnership tag is not a classifier by itself

`cache/facts_*.json` holds `PartnersCapital` for 50 companies. 14 of them are in
the scan log or a saved scan: RDNT, MAA, VLO, PLD, ARES, FA, BX, KKR, CG, FANG,
REXR, MC, CNM, FUN. All are corporations or REITs. The tag appears for
subsidiaries, UPREIT structures and predecessor entities. `MembersEquity` has
24 files; the 11 in the scan are also corporations or REITs (BXMT, ACI, CVNA,
VICI, GSHD, DT, RSI, GTM, YOU, CRGY, CON). So a tag check alone would give false
positives. Use the SEC entity name, the form type and the quote type together.

## Where the leak can still happen

1. **`_cached_audit_ticker` at `android_scanner_app.py:2050`** filters on the
   Yahoo `shortName` (or the fallback company name). Yahoo truncates "LP" for
   some names, which is exactly how the 11 whole-market names got in.
2. **`discover_market_candidates` at `:1583`** filters on the Finviz `Company`
   text. A truncated Finviz name would pass. The Finviz filters (ROE over 15%,
   debt/equity under 0.6) exclude most MLPs, but not every royalty trust or
   low-debt partnership.
3. **`_sp500_list` fallback at `:1512-1522`** adds the saved S&P membership
   tickers with **no name filter**. S&P methodology excludes LPs, MLPs, LLCs and
   royalty trusts, and the membership files show none, but the code has no
   guard if the file ever holds one.
4. **`log_scan` at `:674-690`** saves only rank, ticker, score, price, bucket,
   status and the target/quality fields. It does not save Company, CIK or entity
   type. The scan archive (`tools/scan_archive.py`) saves the full row, but the
   forward record reads `scan_log.csv`.
5. **`tools/score_alerts.py:104-149`** takes every `IN BUY ZONE` + `Core
   Quality` row as a buy alert, and uses **every ticker in that day's
   `scan_log.csv`** as the benchmark. There is no entity filter.
6. **`tools/investor_forward.py:43-120`** takes the top 5 of every investor
   screen from the newest saved scan, and uses every ticker in the saved scan
   as its universe. There is no entity filter.

## What to add so a leak cannot pass silently

1. Record `Entity Type` (Corporation / Partnership / Fund / Trust / Preferred /
   Duplicate line) at audit time, from the SEC registrant name, the SEC form
   type, the quote type and the CIK. Do not use the Yahoo name alone.
2. Save `Entity Type` and `CIK` in `cache/scan_log.csv` and in the scan archive.
3. In `tools/score_alerts.py`, keep non-corporations out of the buy-alert pool
   and out of the same-day benchmark, or label them and report them separately.
4. In `tools/investor_forward.py`, keep non-corporations out of the picks and
   the universe, or label them.
5. Keep the name filter as a first pass, but make the entity type the final
   rule. Then a truncated Yahoo or Finviz name cannot leak.
6. The 11 whole-market leaks are outside this check. They need the same entity
   flag in `data/whole_market_scan.csv.gz` and the whole-market board.

## Evidence files

- `cache/scans/*.csv.gz`, `cache/scan_log.csv`, `cache/sell_log.csv`
- `reports/alerts.csv`, `reports/alerts.md`
- `data/investor_forward.csv`
- `data/wide_screen.csv` (ticker to CIK and name map)
- `cache/cik-lookup-data.txt` (SEC registrant names)
- `cache/facts_*.json` (tag check)
- `sp500_membership.csv`, `data/sp400_membership.csv`,
  `data/sp600_membership.csv`
