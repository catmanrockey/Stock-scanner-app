# Why the 113 missing names failed the whole-market audit

Measured 2026-12-15 against `data/wide_screen.csv`, `data/whole_market_scan.csv.gz`,
`logs/whole_market_retry.log`, live yfinance (1.8.0), and SEC submissions /
companyfacts / `company_tickers_exchange.json`. No app, tool, data, report or
workflow file was changed.

## Bottom line

- **41 of 113** do not fail data fetch at all. yfinance gives a price and 3 years
  of history for 40 of them. They are dropped by the **K-1 partnership name
  filter**: `if is_partnership_entity(name, industry): return None` at
  `android_scanner_app.py:2050`. All 41 get `lp_flag = True` from Yahoo's
  `shortName` / `industry`.
- **72 of 113** fail inside yfinance before that filter: no quote and no history
  (`69` say "No data found, symbol may be delisted"; `3` say "possibly delisted;
  no price data found"). All 72 are OTC or unlisted in the SEC ticker map:
  **60 OTC, 12 blank exchange, 0 NYSE/Nasdaq**.
  **33 of the 72 are secondary tickers (or another class/line) of a CIK that
  already has a ticker in the saved scan.** The other **39** have no other ticker
  in the scan.
- **No simple symbol-format change fixes a new company.** Tested hyphen/preferred
  /warrant forms gave nothing except that the real primary tickers of the 33
  duplicate CIKs work (FIGR, NWS, NWSA, TDW, ALDF) and those companies are
  already in the scan under those symbols.
- **Separate inconsistency found:** 11 wide-list names that match the same LP
  pattern are already in the scan (EPD, PAA, KRP, BNO, UNG, USO, UNL, USL, GHI,
  NEN, RSTRF), because Yahoo's `shortName` for them lacks `LP` or is truncated
  (`Enterprise Products Partners L.`, `Plains All American Pipeline, L`,
  `Kimbell Royalty Partners`, `United States Oil Fund`, etc.). The caption
  "Excludes K-1 Partnerships" is therefore not true today in either direction.

## Cause 1: the partnership skip (41 names)

The audit path is `run_whole_market_headless` -> `analyze_single_ticker` ->
`_cached_audit_ticker` (`android_scanner_app.py:1998`). The checks that can
return `None` at the top are:

- line 2032-2033: no price and no history (`if not price ... if hist.empty: return None`)
- line 2050: `if is_partnership_entity(name, industry): return None`

For these 41 names yfinance prints no error in `logs/whole_market_retry.log`;
`tk.info` and `tk.history(period="3y")` succeed, so they reach line 2050 and are
dropped there.

Live probe (`scratch/probe_listed.py`, output `scratch/listed_probe.json`):
**41 of 41 have `lp_flag = True`**.

| Ticker | Yahoo shortName | quoteType | 3y history rows | Flagged LP |
|---|---|---|---:|---|
| ET | Energy Transfer LP | EQUITY | 751 | yes |
| MPLX | MPLX LP | EQUITY | 751 | yes |
| BSM | Black Stone Minerals, L.P. | EQUITY | 751 | yes |
| CQP | Cheniere Energy Partners, LP | EQUITY | 751 | yes |
| UGA | United States Gasoline Fund LP | ETF | 751 | yes |
| FGPR | Ferrellgas Partners, L.P. | EQUITY | 751 | yes |
| AMJB | Alerian MLP Index ETN | ETF | 723 | yes (false positive) |
| ET-PI | Energy Transfer L.P. Series I F | EQUITY | 1 | yes |

- 40 of the 41 have a price and 723-751 history rows.
- **ET-PI** has only 1 row of history (and no price in `wide_screen.csv`), so even
  without the LP filter it would produce a thin audit.
- **AMJB** is not a partnership. It is a JPMorgan Alerian MLP Index ETN
  (`quoteType = ETF`). It matches the pattern on the word `MLP` in its name. Its
  CIK is JPMorgan Chase (`19617`), which is already audited as **JPM**; using
  JPM's 10-K for an ETN would be wrong, so keeping AMJB out is right, but for a
  different reason than the caption says.

SEC data is not the blocker for the listed names:
- ET: 15 `10-K` filings in submissions, companyfacts GET works (HTTP 200,
  5,084,305 bytes).
- MPLX: 10 `10-K`s. BSM: 11. CQP: 19. UGA: 18. FGPR: 31.
- ALDWF/ZARE also have SEC filings (see below).

### Inconsistency: 11 LP-pattern names already in the scan

`Company` names in `data/whole_market_scan.csv.gz` that match the same pattern:
BNO, EPD, GHI, KRP, NEN, PAA, RSTRF, UNG, UNL, USL, USO.
Examples: EPD (Enterprise Products Partners, score 70.1), KRP (Kimbell Royalty
Partners, score 53.0). They pass because Yahoo's `shortName` does not match the
regex (e.g. `Enterprise Products Partners L.`, `Plains All American Pipeline, L`,
`Kimbell Royalty Partners`, `United States Oil Fund LP` is `United States Oil
Fund`). The filter therefore **skips 41 LP names and admits 11 other LP/fund
names**. That is a caption/consistency bug, not a quote problem.

## Cause 2: yfinance has no quote or history (72 names)

Probe `scratch/probe_72.py` -> `scratch/sec_72.json`.

| Item | Count |
|---|---:|
| Failed in yfinance ("No data found, symbol may be delisted") | 69 |
| Failed in yfinance ("possibly delisted; no price data found") | 3 (NYO, SKG, QSP) |
| SEC exchange now: OTC | 60 |
| SEC exchange now: blank/none | 12 |
| SEC exchange now: NYSE or Nasdaq | 0 |
| Same CIK has another ticker already in the scan | 33 |
| Unique CIK, no other ticker in scan | 39 |
| Has 10-K, 10-Q or 20-F filings | 69 of 72 |
| Has a delist/deregistration form (25-NSE, 15-15D, 15-12G) | 20 |
| Warrants or units (ticker ending W/U, heuristic) | 14 |
| Preferred-like (ticker ending P, heuristic) | 8 |
| Foreign/OTC style ticker ending F/Y | 16 |
| 20-F filers | 7 |

The 3 with no 10-K/10-Q/20-F are pending filings: CORE (`S-1`, `DRS`), NYO
(`F-4`), SKG (`F-4`).

Tested 8 names live (`scratch/probe_why.py`):

| Ticker | wide price | yfinance result | SEC result | Cause |
|---|---:|---|---|---|
| ET | 18.73 | shortName Energy Transfer LP, price 18.73, 751 hist rows | 10-K x15, companyfacts 200 | partnership skip |
| MPLX | 56.64 | shortName MPLX LP, price 56.64, 751 hist rows | 10-K x10 | partnership skip |
| BSM | 13.00 | shortName Black Stone Minerals, L.P., 751 hist rows | 10-K x11 | partnership skip |
| CQP | 59.36 | shortName Cheniere Energy Partners, LP, 751 hist rows | 10-K x19 | partnership skip |
| UGA | 110.20 | shortName United States Gasoline Fund LP, quoteType ETF, 751 hist rows | 10-K x18 | partnership skip |
| ALDWF | none | quoteType NONE, no info price, 0 hist rows; yfinance error | 10-Q/8-K etc, 25-NSE, companyfacts 200 | no Yahoo quote (OTC) |
| ZARE | none | quoteType NONE, no info price, 0 hist rows; yfinance error | 10-K x13, 10-Q, companyfacts 200 | no Yahoo quote (non-traded REIT, OTC) |
| SEQC | none | yfinance 404, 0 hist rows | 10-Q, 15-15D, no 10-K | no Yahoo quote (deregistered/OTC) |

`CORE` is a special case: it has a wide price of 20.90 (`sources = wiki`) but
yfinance has no quote/history (`quoteType NONE`), and its SEC filings are only
`S-1` / `DRS` (no 10-K, 10-Q or 20-F). It cannot be audited until it lists and
files statements.

### The 33 duplicate-CIK tickers (already covered by another ticker in the scan)

AERGP, ALDWF, ALSWF, BBAAY, CLRWF, CMCWF, CTSWF, EPDU, FGRS, FIISP, FSTWF, FVGPY,
HCIIP, HSPRF, ICRL, IHETW, INVLQ, KPHMW, NOTEW, NWSLL, PAAPU, PCTBP, PMVC, QFNHF,
QSP, SBXWF, SESCW, SHAZW, TDDWW, TICAW, TOGIW, VRMWW, ZHIHF.

Examples: BBAAY -> BABA (NYSE), FVGPY -> FINV (NYSE), ZHIHF -> ZH (NYSE),
KPHMW -> KPRX (Nasdaq), IHETW -> IHRT (Nasdaq), QFNHF -> QFIN (Nasdaq),
NWSLL -> NWS/NWSA (Nasdaq), FGRS -> FIGR (Nasdaq), EPDU -> EPD (NYSE),
TDDWW -> TDW (NYSE; TDDWW is an OTC warrant). Many are warrants, units,
preferred lines, or OTC foreign lines of a company already in the scan; mapping
them to the common ticker would duplicate that company and would be wrong for a
warrant or preferred.

### The 39 unique-CIK tickers (no other ticker in the scan)

APLR, BSTT, BYOP, CORE, CPLX, CPTKW, CWLXF, FFLY, GCGJ, GLEI, GOTV, GPOD, HAMVF,
HGIT, ILXP, KBGHF, KNIH, LGSP, LLPS, MRCL, NYO, ODRS, PGIM, PRXA, PVIT, RMGL,
ROSS, RWDMU, SCVE, SEQC, SGST, SKG, TEGO, TPTI, TVCN, WNHK, XAEIU, YTFD, ZARE.

These are mostly OTC shells, non-traded REITs/funds (BSTT, HGIT, PGIM, PRXA,
SGST, ZARE), SPAC warrants/units (CPTKW, RWDMU,
XAEIU), foreign OTC lines (CWLXF, HAMVF, KBGHF), pending listings (CORE, NYO,
SKG, FFLY), and delisted/deregistered names (SEQC). A new quote source that
covers OTC is needed for any real tradable names among them; no symbol change
fixes them from Yahoo.

## Symbol-format tests (no broad fix)

- `ET-PA`, `ET-PB`: no Yahoo quote (ET's preferred is `ET-PI`, which does exist
  with 1 history row).
- `DLNG-PA`, `NGL-PB`, `NGL-PC`: already the right hyphen format; yfinance works
  (751 rows) and only the partnership filter drops them.
- `HCII-P`, `HCII-PA`, `PCT-P`, `PCT-PB`, `PCTB-P`, `FISI-P`, `AERG-P`,
  `ALDF-W`, `ALDF-WS`, `TDW-W`, `TDW-WS`, `EPDU-P`, `EPD-PA`, `DLNG-P`: no Yahoo
  quote.
- Working alternate primary tickers found by SEC CIK map: FIGR, NWS, NWSA, TDW,
  ALDF. All except ALDF are already in the scan; ALDF is the common stock of
  Aldel (its 1-day history is too short), while ALDWF is an OTC warrant line.
- No tested format change adds a new company to the scan.

## Count: fixable by code/format vs needs a new source

| Group | Names | What it needs |
|---|---:|---|
| Skipped by partnership rule | 41 | Policy/code change only (remove or gate the skip). 40 have full yfinance quote+history; ET-PI has 1 day; AMJB is an ETN/JPM duplicate and should stay out. |
| yfinance no quote, duplicate CIK | 33 | No new company; already covered under another ticker. A data-quality fix can label or dedupe these; do **not** map warrants/preferreds to the common ticker. |
| yfinance no quote, unique CIK | 39 | New quote source for OTC/unlisted securities, or leave missing. 0 fixed by symbol format. |
| Total | 113 | Up to 40 more audits from a partnership policy change; 0 more companies from code/format fix without it. |

## Smallest safe fix proposal (not applied)

1. **Decide the partnership policy first.** It is a product rule, not a bug.
   - If the goal is every stock, change the line-2050 skip to an opt-in (for
     example an environment flag used by the whole-market job, default off), rerun
     `WHOLE_MARKET_MISSING=1`, and check ET, MPLX and one fund end to end. Expect
     K-1 issuers to show blank/mixed corporate tests; the score must not pretend
     those figures are corporate.
   - If K-1 partnerships must stay out, keep the skip and fix the wording plus the
     11 names that slip through (below). That path adds 0 names.
2. **Fix the inconsistent K-1 filter separately.** Do not use a bare name regex
   on Yahoo's `shortName` as the only test: it skips 41 LP titles and admits 11
   LP/fund names already in the scan (EPD, PAA, KRP, BNO, UNG, USO, UNL, USL, GHI,
   NEN, RSTRF). AMJB is an ETN whose CIK is JPMorgan (already scanned as JPM);
   excluding it is right, but the caption "Excludes K-1 Partnerships" should not
   rely on the word `MLP` in an ETN name. Whatever rule is chosen, apply it the
   same way to the wide universe before the scan.
3. **Do not spend code on symbol reformatting for the 72.** 33 are duplicate CIK
   lines; 39 have no Yahoo quote and mostly are OTC/non-traded/warrant-like. Label
   secondary lines by CIK in the wide list (or exclude non-primary lines) so
   "missing" does not count the same company several times, and handle the 39
   unique CIKs through a new OTC-capable quote source if the source hunt finds
   one.
4. **CORE** needs nothing now: it has only an S-1 and no Yahoo quote; audit it
   after it lists and files statements.
