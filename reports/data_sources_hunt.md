# Data source hunt: where else can the missing names come from?

Checked 2026-12-15 by the source-hunt workers and the tests below.

## Short answer

- **41 of the 113 missing names are not a data source gap.** The app skips them
  with the partnership name filter (`is_partnership_entity`,
  `android_scanner_app.py` line 2050). 40 of them have a Yahoo price and 3 years
  of history today.
- **72 names have no Yahoo quote or history.** 33 are another line (warrant,
  unit, preferred, or OTC foreign line) of a company already in the scan. 39
  are unique companies or shells, mostly OTC, non-traded REITs, SPAC lines, or
  pending listings.
- **No new free source without a key worked from this server for those 72.**
  The old no-key sites block automated reads: Stooq, OTC Markets, Macrotrends
  and MarketWatch returned blocks or a JavaScript challenge. Nasdaq's public
  API only covers Nasdaq/NYSE listed names. StockAnalysis has a few OTC pages
  but no API and its terms ban automated reads.
- **Tiingo, already in the project, is the best free-key fit.** Its Starter
  plan lists all OTC groups. In a test of the 39 unique names, 17 exist in
  Tiingo's list and 5 have at least 60 price rows.
- **Massive/Polygon was tested live on 2026-12-15 and adds almost nothing.**
  The key works like Stocks Basic. Across 7 sampled days it showed 6 of the 72
  no-quote names, all OTC warrants already in the scan, and 0 of the 39 unique
  names. It holds `ETpI` (the ET preferred line) with 488 daily rows. EODHD Free
  was not tested (no key).

## New keys checked on 2026-12-15

| Key | Result | Help for the 72 missing names? |
| --- | --- | --- |
| `FMP_API_KEY` | Works for listed stocks: quote, analyst estimates, price target and rating for AAPL and MSFT. OTC/special symbols (`ROSS`) answer HTTP 402; the old `/api/v3/quote` is closed. | No |
| `ALPHAVANTAGE_API_KEY` | Works: `GLOBAL_QUOTE` for ROSS, MSFT and AAPL; `EARNINGS` for MSFT. A burst of calls returned the free-plan pacing message after about 5 calls. | No (short free history) |
| `BUSINESSQUANT_API_KEY` | Works, but the free plan reply says `plan_required` and gives only an AAPL preview. | No |
| `TAVILY_API_KEY` | Replaced 2026-12-15. Live search HTTP 200; usage says 1 of 1,000 credits used. Local December count reset from 950 to 1. | No price data (research text only) |
| `GEMINI_API_KEY` | Works (model list returns HTTP 200; now used for the optional AI filing brief in single-stock lookup). | No; AI text only, not a score |
| `KAGGLE_USERNAME` + `KAGGLE_KEY` | Works (dataset list HTTP 200); 603 price files already imported. | Already used |

## The 113 missing names in three groups

| Group | Names | What blocks them | What can fix it |
| --- | ---: | --- | --- |
| Skipped by the partnership name filter | 41 | The audit returns nothing when the Yahoo name matches LP, MLP, limited partnership, or royalty trust. 40 have a Yahoo quote and full 3-year history; ET-PI has 1 day; AMJB is an ETN with JPMorgan's CIK and should stay out. | A product decision and a small code change. No new source. Up to 40 more names. |
| No Yahoo quote, another line of a company already in the scan | 33 | Warrants, units, preferreds, and OTC foreign lines share a CIK with a company already audited under another ticker. | A label in the wide list. Do not map a warrant to the common stock. |
| No Yahoo quote, unique CIK | 39 | Mostly OTC names, non-traded REITs, SPAC lines, and pending listings. 69 of the 72 no-quote names have 10-K, 10-Q, or 20-F filings. | A new quote source that covers OTC; Tiingo gave usable rows for 5 of the 39 in the test. |

The filter is also not consistent in the other direction. These 11 wide-list
names match the same LP pattern but are already in the scan: BNO, EPD, GHI,
KRP, NEN, PAA, RSTRF, UNG, UNL, USL, USO. Their Yahoo short names lack or
truncate "LP". So the caption "Excludes K-1 Partnerships" is not exact in
either direction.

## Live tests on the missing names

### Tiingo Starter (existing key)

We tested the 39 unique-CIK names with no Yahoo quote. Each name used one
monthly symbol.

| Result | Names | Detail |
| --- | ---: | --- |
| Found in Tiingo | 17 | 6 returned price rows since 2025-01-01; 11 returned no rows |
| At least 60 price rows | 5 | BSTT 485, CPTKW 432, GCGJ 345, HGIT 163, ROSS 485 |
| Fewer than 60 rows | 1 | TEGO 42 |
| Not found | 22 | HTTP 404 or no ticker in the reply |

Tiingo usage after the test: **180 of 480** symbols this month. The 39 names
are now counted for December. The test used normal request limits (about 1.5
seconds between names). The audit reads prices from Yahoo only today, so using
these 5 names needs a price fallback in the audit, not just a download.

### Twelve Data Basic (existing key)

We tested 10 names (8 seconds between calls, inside the 8-a-minute limit):

| Ticker | Result |
| --- | --- |
| ET, AB, MPLX, BSM, CQP, UGA, VPRB | Full daily history; last date 2026-12-14 |
| ALDWF, BBAAY, ZARE | No data |

All 7 names with data are partnership names skipped by the filter. VPRB is
also in that group ("VPR Brands, LP."). This sample added no new name from the
72 no-quote group. Twelve Data's Basic plan says OTC needs an add-on.

### SEC EDGAR (existing source)

Company facts and submissions returned HTTP 200 for all 12 sampled names.
SEC has facts for 69 of the 72 no-quote names. It has no prices. The project
already uses this source.

### Other no-key and free datasets

| Source | What the test found | Verdict |
| --- | --- | --- |
| Hugging Face AmirTrader/YahooFinance (per-ticker Parquet, MIT) | Only 1 of the 72 no-quote names has a file: ET-PI | Small gain, no new company |
| JANalytics/us-stock-universe (daily CSV) | 4 missing names match: HESM, PAGP, SGU, SPH. All 4 are partnership names skipped by the filter. Fundamentals and reference only. | Good reference, not a price fix |
| Quant-Lodge/ticker-reference-data | Holds ticker changes, halts, units/warrants, float | Useful reference; no prices checked |
| HexQuant/Stocks-Daily-Price on Hugging Face | 495 MB dataset; row-level check not done | Unclear provenance; not a first choice |
| Kaggle OTC dataset, 1962 to 2024 | Ends May 2024, 703 OTC names | Too old for current prices |
| Nasdaq Trader symbol files, SEC company_tickers_exchange | Current listed symbols and exchange map | Reference only; no OTC master |

## Free or low-cost price sources, ranked

| Source | Coverage | Free limit | Tested here? | Notes |
| --- | --- | --- | --- | --- |
| Tiingo Starter | US stocks, ETFs, OTC all groups | 500 symbols a month, 50 calls an hour, 1,000 a day, 1 GB a month | Yes, 39 names | Best fit. Personal/internal use only. Already integrated. |
| Massive / Polygon Stocks Basic | US stocks with OTC flag on grouped daily | 5 calls a minute; end-of-day only; 2 years history | Yes, 55 calls on 2026-12-15 | One grouped call a day sweeps all OTC rows (`include_otc=true`). It showed 0 of the 39 unique no-quote names on 7 sampled days; the 6 hits were OTC warrants already in the scan. Personal use only; no snapshot on Basic. |
| EODHD Free | US exchanges plus OTCM codes | 20 calls a day; 1 year history | No, no key | Personal use only; no fundamentals on free. |
| FMP Basic | 70,000+ securities | 250 calls a day; 5 years | Yes, 2026-12-15 | Key works for listed names (AAPL, MSFT: quote, estimates, target, ratings). OTC/special symbols such as ROSS answer HTTP 402, and the old `/api/v3` quote endpoint is closed. Adds no missing names. Public display banned without a licence. |
| Alpha Vantage Free | Global symbols | 25 calls a day; latest 100 bars | Yes, 2026-12-15 | Key works: `GLOBAL_QUOTE` returned ROSS $11.08 and MSFT, and `EARNINGS` returned MSFT rows. Limit seen: 5 calls a minute. Free daily history is short (100 bars), so it cannot give the 3-year history the audit needs. Personal use. |
| Marketstack Free | Includes PINK and OTCQB | 100 requests a month; 1 year | No, no key | One-time backfill only; non-commercial. |
| Nasdaq Data Link / OTC Markets files | Official OTC history | Paid | No | Not a free option. |
| Stooq, OTC Markets site, Macrotrends, MarketWatch | Some OTC pages | No key | Yes | All blocked automated reads from this server. |

If the app is open to the public, check the licence before adding a
personal-use free key. Tiingo, Twelve Data, Polygon, EODHD, FMP, Alpha
Vantage, and Marketstack all limit their free plans to personal or internal
use. The project already marks the Twelve Data table as a check table, not a
displayed price.

## Point-in-time fundamentals sources (for the research freeze)

`reports/decisions.md` says the search freeze lifts with a point-in-time
fundamentals source. The table lists what the workers found. It does not
change the freeze by itself.

| Source | Point-in-time evidence | Cost and limits | Note |
| --- | --- | --- | --- |
| SEC EDGAR companyfacts, submissions, DERA data sets | Facts carry filing and accession dates; DERA is "as filed" | Free, no key, under 10 requests a second | Already in the project. Frames are latest filed, not point-in-time. |
| ZipLime/company-fundamentals on Hugging Face | Raw facts with filed date and a point-in-time config | Free, Apache-2.0, 4.06 GB | The project already reads a ZipLime extract (`cache/hf_slim.parquet`). |
| CyberMax/Figurewell SEC XBRL on Hugging Face + API | As-of endpoints with first-reported and restated values | Free snapshot CC0; API 100 calls a day | New, smaller vendor; verify on restatements and 20-F filers. |
| Tiingo Fundamentals | `asReported=true`; filing-date series | Paid: $9.99 a month for 3 years, plus $30 base | Covers 20-F/40-F and limited 6-K; internal use. |
| Sharadar SF1 | As-reported fields indexed to the SEC filing date | Paid: $19 a month for 5 years, $39 for full history | Established; exchange-listed focus, OTC not promised. |
| Wisesheets | `asReported=true` with filing date | Free 5,000 calls a month | Point-in-time vintaging not documented; must be tested. |
| Intrinio US Fundamentals | Filed-date filters and reported-only endpoints | Paid: $150 a month; 14-day trial | ADR data still marked under construction. |

## What to try next

1. **Decide the partnership rule.** If the scan should include MLPs and other
   partnerships, change the line 2050 skip and run the missing-name retry. That
   can add up to 40 names with no new source. If they must stay out, fix the
   caption and the 11 partnership names that slip through today.
2. **Label the 33 extra lines.** They are not new companies. Keep them out of
   the missing count for the company they belong to.
3. **For the 39 unique names:** Tiingo already has the key and gave usable
   rows for 5. Using them needs an audit price fallback. For more than that,
   the next free-key candidates are Massive/Polygon Basic and EODHD Free, with
   the licence check above.
4. **Keep SEC as the facts source.** It worked for every sampled name.
5. **Review the point-in-time question with the owner.** The project already
   reads ZipLime facts. `reports/decisions.md` holds the freeze rule.

## Files from the hunt

- `scratch/why_failed.md`: full breakdown of the 113 names.
- `scratch/source_probe.md`: live probe of no-key sites.
- `scratch/tiingo_test.json`: Tiingo test on the 39 unique names.
- `scratch/twelvedata_test.json`: Twelve Data test on 10 names.
- `scratch/reference_check.json`: Hugging Face and JANalytics checks.
