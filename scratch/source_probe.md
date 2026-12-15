# Source probe for the 113 missing whole-market names

Run 2026-12-15 from the workspace, no API keys, no signups, about 1 request a second.
No files outside `scratch/` were changed. Raw results: `scratch/probe_raw.json`,
`scratch/probe_pages.json`, `scratch/probe_more.json`.

Sample: 12 names with mixed status: ET, ARLP, BSM, CQP, UGA, AB, CORE, ALDWF, BBAAY,
ZARE, VPRB, SEQC. Also 8 no-price names on stockanalysis.com: SGST, QFNHF, FVGPY,
ZHIHF, KNIH, LGSP, PMVC, ROSS. Plus AMJB and FGPR.

## Headline findings

1. **The 41 missing names that already have a price are not a data gap.**
   They are skipped on purpose by `is_partnership_entity()` in
   `android_scanner_app.py` (line 2050; pattern at line 220):
   - 38 match the name pattern in `data/wide_screen.csv` (ET, MPLX, ARLP, BSM, CQP, ...).
   - FGPR: Yahoo `info` name is "Ferrellgas Partners, L.P." → skipped.
   - AMJB: Yahoo `info` name is "Alerian MLP Index ETN" → contains `MLP` → skipped.
   - CORE is the only one with a price that is not skipped: Yahoo returns no quote
     (`quoteType NONE`, 404). Its price in `wide_screen.csv` came from `wiki`.
   So 40 of 41 need a policy decision on partnerships/notes, not a new source.
   The full 113 contains 42 names matching the LP pattern by name alone, and the
   scan also skips the other 72 as "no audit" when no quote exists.

2. **The 72 with no price are mostly OTC, warrants, SPAC shells, non-traded REITs,
   or foreign/private names.** SEC filings exist for most of them (sample below),
   but a current free quote is the missing piece. Of the 8 extra OTC names probed
   on stockanalysis.com, none had a page (all 404).

3. **SEC EDGAR is the strongest working source** (already used by the project):
   companyfacts and submissions returned 200 for all 12 sampled names. It gives
   facts and form history, not a price.

4. **Yahoo's chart JSON endpoint works for 9 of 12** (including ET on TXSE, UGA on
   NYSEArca, VPRB on OTCQB). It is the same provider as yfinance, not a new one.
   yfinance itself works for ET, ARLP, BSM, AMJB, FGPR now; 0 rows for CORE.

5. **Blocked from this server:** Stooq (JS anti-bot page), OTC Markets (403 /
   "Temporarily Unavailable"), Macrotrends (403), MarketWatch (401 captcha).

6. **Nasdaq API works only for Nasdaq/NYSE listed names** (ARLP, BSM, CQP, AB).
   It says "Symbol not exists" for ET (TXSE), UGA (NYSEArca ETF), OTC and
   non-listed names. No gain over Yahoo for the missing list.

## Source verdict (ranked)

| Rank | Source | Status on sample | Adds coverage? | Verdict |
| ---: | --- | --- | --- | --- |
| 1 | SEC companyfacts + submissions (data.sec.gov) | 12/12 HTTP 200 | Fundamentals yes; price no | Use as the facts source for missing names. Same rules as now: User-Agent with contact, under 10 req/s |
| 2 | Yahoo chart JSON (`query1.finance.yahoo.com/v8/finance/chart/...`) | 9/12 HTTP 200 (7 sample + AMJB/FGPR) | Price yes for 40 skipped names; no for CORE/ALDWF/BBAAY/ZARE/SEQC | Same provider as yfinance; no new quota, but direct endpoint works when yfinance `info` is empty |
| 3 | stockanalysis.com HTML pages | 8/18 HTTP 200 (ET, ARLP, UGA, CORE, VPRB, ALDWF, FGPR, AMJB); 10/18 HTTP 404 | Small: OTC pages for VPRB, ALDWF, FGPR, AMJB | No official free API; pages are scrapeable HTML; licence not checked. Not recommended for a scheduled job |
| 4 | Nasdaq API (`api.nasdaq.com/api/quote/...`) | 4/12 HTTP 200 (ARLP, BSM, CQP, AB); 8/12 "Symbol not exists" | No new names beyond Yahoo | Optional cross-check only; excludes ETFs, TXSE, OTC |
| 5 | Stooq per-ticker CSV | 0/12 CSV; 12/12 HTTP 200 with 796-byte JS challenge | No | Blocked for server use; matches existing note |
| 6 | OTC Markets web/API | Web 403; backend 200 "Temporarily Unavailable" | No | Not usable as-is; would need a browser or different endpoint |
| 7 | Macrotrends / MarketWatch | 403 / 401 captcha | No | Blocked |

## Per-ticker probe (main sample)

Legend: `S` = Stooq CSV, `N` = Nasdaq info+historical, `F` = SEC companyfacts,
`U` = SEC submissions, `Y` = Yahoo chart. HTTP status in brackets; "facts" is the
tag count from companyfacts; "forms" is what the recent filings show.

| Ticker | S | N | F | U | Y |
| --- | --- | --- | --- | --- | --- |
| ET | 200 JS | 200 "Symbol not exists" | 200, 723 tags | 200, 10-K 2026-02-19, 60 recent filings | 200, TXSE, 18.73 |
| ARLP | 200 JS | 200 data | 200, 547 tags | 200, 10-K 2026-02-26 | 200, NasdaqGS, 22.79 |
| BSM | 200 JS | 200 data | 200, 257 tags | 200, 10-K 2026-02-24 | 200, NYSE, 13.00 |
| CQP | 200 JS | 200 data | 200, 312 tags | 200, 10-K 2026-02-26 | 200, NYSE, 59.36 |
| UGA | 200 JS | 200 "Symbol not exists" | 200, 91 tags | 200, 10-K 2026-02-27 | 200, NYSEArca ETF, 110.20 |
| AB | 200 JS | 200 data | 200, 174 tags | 200, 10-K 2026-02-12 | 200, NYSE, 30.32 |
| CORE | 200 JS | 200 "Symbol not exists" | 200, only 5 `ffd` tags | 200, 6 recent filings, no 10-K/20-F/40-F | 404 "No data found" |
| ALDWF | 200 JS | 200 "Symbol not exists" | 200, 57 tags | 200, 10-K 2026-03-25 | 404 "No data found" |
| BBAAY | 200 JS | 200 "Symbol not exists" | 200, 364 tags | 200, latest five are 6-K | 404 "No data found" |
| ZARE | 200 JS | 200 "Symbol not exists" | 200, 497 tags | 200, 10-K 2026-03-06 | 404 "No data found" |
| VPRB | 200 JS | 200 "Symbol not exists" | 200, 428 tags | 200, 10-K 2026-03-31 | 200, OTCQB, 0.105 |
| SEQC | 200 JS | 200 "Symbol not exists" | 200, 164 tags | 200, 23 filings, one 10-Q 2026-08-28 | 404 "No data found" |

`JS` = HTML JavaScript challenge page, not a CSV. Stooq was tried as `t.us` only
(symbols with dots/dashes not reached because all plain symbols were blocked).

## Extra checks (no-price names and special names)

| Ticker | stockanalysis.com | SEC submissions | Yahoo chart | Note |
| --- | --- | --- | --- | --- |
| AMJB | 200, "AMJB ETF Stock Price & Overview" | 200, CIK 19617 JPMorgan; tickers include AMJB, NYSE | 200, NYSEArca ETF, 32.29 | Yahoo info name "Alerian MLP Index ETN" → skipped by `MLP` pattern |
| FGPR | 200, Ferrellgas Partners | 200, CIK 922358, ticker FGPR, exchange OTC | 200, OTCID, 15.71 | Yahoo info name "Ferrellgas Partners, L.P." → skipped by `L.P.` pattern |
| SGST | 404 | 200, ticker SGST, exchange OTC | not tested | OTC, no stockanalysis page |
| QFNHF | 404 | 200, tickers QFIN/QFNHF, exchanges Nasdaq/OTC | not tested | OTC ADR ticker; main line is QFIN |
| FVGPY | 404 | not tested | not tested | OTC ADR, no page |
| ZHIHF | 404 | 200, tickers ZH/ZHIHF, NYSE/OTC | not tested | OTC ADR ticker; main line is ZH |
| KNIH | 404 | not tested | not tested | no page |
| LGSP | 404 | not tested | not tested | no page |
| PMVC | 404 | 200, tickers PMVC/PMVCW, exchange OTC | not tested | OTC SPAC |
| ROSS | 404 | 200, ticker ROSS, exchange blank | not tested | no exchange listed |
| BBAAY | 404 | (above) | 404 | OTC ADR ticker of BABA |
| ZARE | 404 | (above) | 404 | non-traded REIT likely |
| SEQC | 404 | (above) | 404 | only 1 10-Q, likely pre-listing |

Other URLs checked: `stockanalysis.com/quote/txse/ET/` 404 (ET shows at
`/stocks/et/`); `stockanalysis.com/stocks/et/statistics/` 200. OTC Markets:
`www.otcmarkets.com/stock/VPRB/overview` → 403 Access Denied;
`backend.otcmarkets.com/otcapi/stock/trade/inside/VPRB?symbol=VPRB` and
`.../company/profile/VPRB` → 200 HTML "OTC Markets – Temporarily Unavailable".
Macrotrends ET page 403. MarketWatch ET/VPRB 401 captcha.

## yfinance direct check (same VM, same moment)

| Ticker | `Ticker.history(period="1y")` rows | `info` name |
| --- | ---: | --- |
| ET | 251 (5d: 5) | Energy Transfer LP |
| ARLP | 251 (5d: 5) | Alliance Resource Partners |
| BSM | 251 (5d: 5) | Black Stone Minerals |
| AMJB | 251 | Alerian MLP Index ETN (quoteType ETF) |
| FGPR | 251 | Ferrellgas Partners, L.P. |
| CORE | 0 | name None, quoteType NONE |

So yfinance is not rate-limited on these names right now. ET, ARLP, BSM work;
the 40 names are skipped by the partnership/MLP/ETF filter, not by Yahoo.
CORE has no Yahoo quote at all in this run.

## What this means for coverage

- Whole-market audit adds names only if the app stops excluding partnerships or
  someone decides to include MLP-like names. That is a product policy change, not a
  data-source fix. The 16-test audit skips them by design today.
- For the 72 no-price names, there is no working free server-side price source in
  this probe except Yahoo for the subset Yahoo knows (e.g. VPRB, FGPR, AMJB).
  SEC has filings for most names but no price.
- Cleanest next steps: (a) decide whether LP/MLP/ETN names belong in the scan;
  (b) if yes, the audit needs only a facts path for them and a policy for K-1
  data; (c) do not add Stooq/OTC Markets/Macrotrends/MarketWatch as server jobs;
  (d) stockanalysis.com pages are scrapeable for a few OTC names but no official
  API/limits were found and licence is not confirmed.

## Limits of this probe

- Only 12 main names + 10 extra names, not all 113.
- No API keys used; no paid or trial accounts tested (Alpha Vantage, Finnhub, FMP,
  EODHD, Polygon, Twelve Data, Tiingo were out of scope).
- HTML pages were checked for title/status only; no deep parsing of financials.
- Results can change with Yahoo/Nasdaq/OTC Markets block rules.
