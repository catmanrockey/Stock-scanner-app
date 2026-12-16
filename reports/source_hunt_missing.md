# Missing-name source hunt

Run 2026-12-15 by the missing-name worker. This is research only: no app, tool or
shared report changed, no score/rank/buy zone changed, and no secret value is
written here.

Sources checked first: `reports/compete_sources.md`, `reports/missing_reasons.md`,
`reports/eodhd_probe.md`, `reports/data_sources_hunt.md`, `tools/whole_market.py`,
`tools/missing_prices.py`, `tools/eodhd_probe.py` and the saved probes in
`scratch/` (`why_failed.md`, `sec_72.json`, `tiingo_test.json`).

## Short answer

- `whole_market.missing_names()` still returns **72 tickers** with no saved audit.
- The 72 are **not 72 missing companies**. **33** are another line for a CIK
  already in the scan (warrant, unit, preferred, ADR/foreign or secondary line).
  Only **39 CIKs** are unique to the missing list.
- Of the 39 unique CIKs, only **22** are operating OTC/foreign corporations with
  10-K/10-Q/20-F filings. The other **17** are 5 non-traded REITs, 3 fund or
  partnership-like issuers, 3 SPAC/blank-check/warrant lines and 6
  pending/thin/deregistered issuers. The rough "24 non-corporate" count in
  `compete_sources.md` is too low because it does not separate the 33
  duplicate-CIK lines.
- **0 of 72** can be filled by the current Yahoo-only audit path. A small sample
  of 5 missing tickers confirmed 0 Yahoo history rows.
- **Tiingo is the one free existing key that has usable prices.** Of the 5 names
  with at least 60 rows, only **GCGJ** is a clear new operating corporation with
  long history (642 rows from 2022-03-08). **BSTT** has 860 rows from 2023-07-05
  but is a non-traded REIT. **CPTKW** is a SPAC warrant and **ROSS** is a SPAC
  Class A line. **HGIT** (163 rows) and **TEGO** (42 rows) are too short.
- So with a Tiingo price fallback: **1 clear new operating corporation** can be
  added (`GCGJ`), or **2** if non-traded REITs are allowed (`BSTT`). The other
  rows are non-corporate and should be labelled, not audited as new companies.
- EODHD Free now has **18 of 20** daily calls used on 2026-12-15 (15 before this
  worker + 3 new). Two calls remain. No more EODHD calls were made.
- SEC has facts for **69 of 72** missing names; 3 have no 10-K/10-Q/20-F yet
  (`CORE`, `NYO`, `SKG`). SEC is a facts source only, not a price source.

## Better classification of the 72 names

Counts are from `data/wide_screen.csv`, `data/whole_market_scan.csv.gz`,
`scratch/sec_72.json` and fresh SEC submissions checks.

| Group | Count | Tickers | What it means |
| --- | ---: | --- | --- |
| Secondary line; CIK already in the scan | 33 | AERGP, ALDWF, ALSWF, BBAAY, CLRWF, CMCWF, CTSWF, EPDU, FGRS, FIISP, FSTWF, FVGPY, HCIIP, HSPRF, ICRL, IHETW, INVLQ, KPHMW, NOTEW, NWSLL, PAAPU, PCTBP, PMVC, QFNHF, QSP, SBXWF, SESCW, SHAZW, TDDWW, TICAW, TOGIW, VRMWW, ZHIHF | Another line of the same company already in the scan. Label or dedupe; do not map a warrant/preferred to the common stock. |
| Non-traded REIT, unique CIK | 5 | BSTT, HGIT, PRXA, SGST, ZARE | SEC SIC 6798; 10-K/10-Q filers, OTC/non-traded. NAV may be in filings, but there is no active exchange quote. |
| Fund / partnership-like, unique CIK | 3 | PGIM, XAEIU, RWDMU | PGIM Private Credit Fund; AEI Income & Growth Fund XXII LP; Redwood Mortgage Investors IX (real-estate/mortgage fund-like, ticker ends U). |
| SPAC / blank check / warrant, unique CIK | 3 | CPTKW, ROSS, YTFD | CPTKW is a Crown PropTech warrant (SEC ticker maps to CRWPF OTC); ROSS is BPGC Acquisition Corp. (former Ross Acquisition Corp II, SIC 6770 Blank Checks); YTFD is Yale Transaction Finders, SIC 6770 Blank Checks. |
| Pending / thin / deregistered, unique CIK | 6 | CORE, NYO, SKG, FFLY, GOTV, SEQC | CORE has S-1/DRS only; NYO and SKG have F-4 only; FFLY and GOTV have one 10-Q and no 10-K; SEQC has one 10-Q and a 15-15D deregistration. |
| Operating OTC/foreign corporation, unique CIK | 22 | APLR, BYOP, CPLX, CWLXF, GCGJ, GLEI, GPOD, HAMVF, ILXP, KBGHF, KNIH, LGSP, LLPS, MRCL, ODRS, PVIT, RMGL, SCVE, TEGO, TPTI, TVCN, WNHK | Real operating companies with filings, but no Yahoo quote. These are the names a new OTC price source could actually add. |
| **Total** | **72** | | **39 unique CIKs; 22 operating corporations; 17 unique-CIK non-operating/pending; 33 secondary lines.** |

"Non-corporate / not a new operating company" has two useful counts:

- **50 of 72** if you count secondary lines plus unique-CIK non-operating/pending
  issuers (33 + 5 + 3 + 3 + 6).
- **17 of 72** if you count only unique-CIK issuers that are not operating
  corporations (5 REITs + 3 funds + 3 SPAC/warrant + 6 pending/thin).
- The old rough split (48 OTC/corporation, 15 warrant/unit/right, 8 SPAC/shell,
  1 fund) overlapped groups and hid the 33 duplicate-CIK lines. Use the table
  above for the missing count instead.

Note: REITs are corporations for tax law, but these five are non-traded REITs;
their OTC "price" is not a liquid exchange price. The app should decide whether
they belong in the corporate audit or in a separate non-traded/fund label.

## Tickers tested and results

### New live probes on 2026-12-15

| Ticker | Source | Result |
| --- | --- | --- |
| ZARE | Yahoo yfinance | 0 rows; quoteType NONE |
| AERGP | Yahoo yfinance | 0 rows; no quote |
| APLR | Yahoo yfinance | 0 rows; quoteType NONE |
| GPOD | Yahoo yfinance | 0 rows; quoteType NONE |
| ROSS | Yahoo yfinance | 0 rows; quoteType NONE |
| ZARE, APLR | Stooq quote CSV | HTTP 404; no data |
| ZARE, APLR | OTC Markets page | HTTP 403 Access Denied on `/stock/<ticker>/overview` |
| ZARE | OTC Markets API URLs | HTTP 200 HTML SPA shell, not JSON quote data; no bypass tried |
| ZARE, APLR | Nasdaq public API | `Symbol not exists` |
| ZARE, APLR | Alpha Vantage `GLOBAL_QUOTE` | HTTP 200, empty Global Quote; no price |
| APLR, SGST | Twelve Data `time_series` | HTTP 404 invalid symbol |
| PRXA | Twelve Data `time_series` | HTTP 404: symbol needs Pro or Venture plan; paid gate, not used |
| ROSS | FMP stable quote | HTTP 402 subscription/special endpoint; no quote |
| ZARE, APLR | Yahoo chart API | HTTP 429 from this server |
| ZARE, APLR, GPOD | EODHD Free `eod` (`limit=5`) | HTTP 404 for all 3; no rows |
| ZARE, GCGJ, BSTT | SEC submissions / companyfacts | Submissions 200; companyfacts 200 with 492, 160 and 381 us-gaap tags |
| ZARE, GCGJ, APLR, ROSS, BSTT | SEC ticker/exchange map | 200; all map to OTC except ROSS (exchange blank) |
| BSTT | Tiingo prices from 2019-01-01 | 200; 860 rows; 2023-07-05 to 2026-12-14; last close $0.13; non-traded REIT |
| CPTKW | Tiingo prices from 2019-01-01 | 200; 1,374 rows; 2021-03-30 to 2026-12-08; last close $0.0699; warrant |
| GCGJ | Tiingo prices from 2019-01-01 | 200; 642 rows; 2022-03-08 to 2026-12-14; last close $0.52; operating OTC corp |
| HGIT | Tiingo prices from 2019-01-01 | 200; 163 rows; 2026-04-23 to 2026-12-14; last close $5.50; too short |
| ROSS | Tiingo prices from 2019-01-01 | 200; 1,407 rows; 2021-05-03 to 2026-12-14; last close $11.08; SPAC Class A |
| TEGO | Tiingo prices from 2019-01-01 | 200; 42 rows; 2026-10-15 to 2026-12-14; last close $0.4724; too short |

### Earlier saved probes used for counts (not re-spent today)

| Source | Coverage | Result |
| --- | --- | --- |
| Yahoo yfinance | All 72 missing names in `scratch/probe_72.py` | 72/72 no quote/history (69 "may be delisted"; 3 "possibly delisted") |
| Tiingo Starter | All 39 unique-CIK names in `scratch/tiingo_test.json` | 17 found, 22 not found; 6 had rows (5 had at least 60 rows + TEGO 42) |
| EODHD Free | 14 names before this worker (plus 3 new above = 17) | Only FSTWF (2 rows) and ICRL (1 row); both duplicate-CIK/secondary lines; no new company |
| Massive/Polygon Basic | 39 unique-CIK names | 0 of 39 unique names; 6 OTC warrants already in scan |
| Twelve Data Basic | 10 names (8 new + 2 listed) | 0 new missing names; OTC needs add-on |
| Alpha Vantage Free | ROSS, MSFT, AAPL in earlier probe | ROSS quote $11.08 exists; only latest quote, no 3-year history |
| FMP Basic | Listed names + ROSS earlier | Works for listed names; OTC/special symbols blocked with HTTP 402 |
| SEC EDGAR | All 72 | 69 of 72 have 10-K/10-Q/20-F; 20 have a delist/deregistration form; no prices |
| Hugging Face / Kaggle | Earlier probes | Only ET-PI overlap; Kaggle OTC dataset ends May 2024; not a current price fix |

## Exact fill count

- **Rows added to the saved scan today:** 0.
- **Filled by current Yahoo-only audit path:** 0 of 72.
- **Clear new operating corporation fillable with a Tiingo price fallback:** **1**
  (`GCGJ`; 642 rows from 2022-03-08, last close $0.52).
- **Additional long-history name if non-traded REITs are allowed:** **1**
  (`BSTT`; 860 rows from 2023-07-05, last close $0.13).
- **Names with any Tiingo price rows:** **6** (`BSTT`, `CPTKW`, `GCGJ`, `HGIT`,
  `ROSS`, `TEGO`), but 4 are non-corporate/too-short for the 16-test audit:
  `CPTKW` warrant, `ROSS` SPAC, `HGIT` 163 rows, `TEGO` 42 rows.
- **Names with at least 60 Tiingo rows:** **5** (`BSTT`, `CPTKW`, `GCGJ`,
  `HGIT`, `ROSS`); only `GCGJ` is a clear operating corporation.
- **Non-corporate / not a new operating company:** **50 of 72** (33 secondary
  lines + 17 unique-CIK non-operating/pending). **22 of 72** are operating
  OTC/foreign corporations with filings.
- **No paid source was bought or queried to bypass a gate.** EODHD still has
  2 free calls left today.

## Unconventional and gray ideas checked

| Idea | Result | Decision |
| --- | --- | --- |
| SEC as-reported filings and DERA data sets for facts | Free and already used; fresh companyfacts checks 200 for ZARE, GCGJ, BSTT | Use as facts source; no prices. |
| Non-traded REIT NAV in 10-Q/10-K for BSTT, HGIT, PRXA, SGST, ZARE | NAV is an accounting value, not a daily market price | Could show as a separate "non-traded NAV" note; do not feed into momentum/vol or treat as a quote. |
| SPAC trust value in 10-Q for CPTKW, ROSS and other SPAC lines | Trust value is not an operating-company price | Keep SPAC/warrant lines out of the corporate audit; label them. |
| OTC Markets page or hidden API | Page returns 403; API paths return an HTML shell; automated terms unclear | Not used; no login/CAPTCHA/paywall bypass. |
| StockAnalysis, Macrotrends, MarketWatch | Earlier probe showed blocks/JS challenge and terms ban automated reads | Not used. |
| Stooq, Nasdaq public API | Stooq 404; Nasdaq says symbol not exists for OTC names | Not used. |
| Free datasets on Hugging Face/Kaggle | Earlier probe: old cutoffs or no coverage of these names | Not used as a fill; could check a future updated snapshot. |
| Tiingo Starter OTC coverage | Works for 5 names with at least 60 rows, 6 with any rows | Best free path; personal/internal licence; needs a price fallback in the audit (code change outside this report). |
| CIK-based dedupe/label | 33 of 72 share a CIK with a scanned ticker | Best data-quality fix: label secondary lines, report missing by unique CIK, and audit only the 22 operating OTC corporations (plus the 5 REITs only if policy allows). |

## What I recommend next

1. **Fix the count first, not the source.** Label or hide the 33 duplicate-CIK
   lines, funds, SPACs, pending and non-traded names. Then the gap is **22
   unique operating OTC/foreign corporations**, not 72.
2. **Build a Tiingo price fallback for the audit.** Use it for `GCGJ` first
   (642 rows from 2022-03-08, existing key, no paid upgrade). Add `BSTT` only if
   non-traded REITs are accepted. Do not audit `CPTKW`, `ROSS`, `HGIT` or
   `TEGO` as full companies yet.
3. **Keep SEC for fundamentals.** 69 of 72 have filings; `GCGJ`, `ZARE` and
   `BSTT` returned facts today. `CORE`, `NYO` and `SKG` cannot be audited until
   they file full statements.
4. **Do not spend on OTC scraping or gray sources.** OTC Markets, Stooq and
   Nasdaq did not give automated data; paywall/login bypass was not attempted.
   A paid OTC feed or a licence for public display is a later buying decision.

## Limits

- This worker did not edit `tools/`, the app or `data/whole_market_scan.csv.gz`;
  the Tiingo fallback is a recommendation, not wired in.
- Tiingo's long-history rows from 2019 were tested on the 6 names that had rows.
  The other 33 unique-CIK names were tested earlier only since 2025-01-01; a
  name with 0 rows then is unlikely to have older rows, but a full 2019 refresh
  was not run for all 39 because it would spend symbol quota/time for little
  expected gain.
- Classification of pending/thin issuers uses SEC SIC descriptions and recent
  forms; `FFLY`, `GOTV` and `SEQC` are grouped as pending/thin rather than legal
  entity-type rulings.
