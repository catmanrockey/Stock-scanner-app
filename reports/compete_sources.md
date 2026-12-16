# Competing with big-firm screeners: what is now built, and which sources close the gap

Date: 2026-12-15. Status: freeze still in force (`reports/decisions.md`). Nothing
on this page adds a new score test or changes the frozen method.

## 1. What changed today

All of these are shown as context or research. None changes a score, rank,
bucket or buy zone.

| Change | Where | What it does |
| --- | --- | --- |
| Saved free market signals | `tools/market_signals.py`, single-stock audit | Reads saved FINRA short interest and SEC Form 4 monthly buys/sells. Shows source dates, short shares, days to cover, change, buys, sells and net. Missing data stays missing. |
| AI filing brief | `tools/gemini_brief.py`, single-stock audit | Optional button summarizes the latest SEC 8-K or filing. For 8-K it adds the 99.1 press-release exhibit, so it sees the real numbers. Facts only, cached 24 hours, labelled AI text, not a score. |
| High-yield spread | Macro panel | FRED `BAMLH0A0HYM2` (ICE BofA US High Yield OAS) shown with date and 1-month change. Context only; not in the regime call or cash cushion. |
| FRED VIX fallback | Macro panel | If Yahoo has no VIX, reads FRED `VIXCLS` and shows the source. |
| Source-map fix | `tools/source_coverage.py` | `Short % Float` and `Insider Signal` now point to `data/...`, not the wrong `cache/...` path. |
| New self-tests | `tools/data_check.py` | `market_signals --check` and `gemini_brief --check` run in the daily math checks. |

Live checks run today:

- **FRED HY OAS:** 3.85% on 2026-12-14, change +0.62 pt vs one month before
  (3.80% on 2026-12-11 in the first pull).
- **FRED VIXCLS:** 24.61 on 2026-12-14, change +5.31 pt vs one month before.
- **FINRA short interest file:** latest settlement 2026-11-30, 1,849,900 rows.
  Example AAPL: 164,838,306 shares, days to cover 3.5, change +14.9%.
- **SEC Form 4 monthly file:** latest month 2026-09, 320,250 rows. Example AAPL:
  no buys; sells $115.3M by 8 insiders over the 6 months to 2026-09.
- **Gemini filing brief:** live request to the Apple 8-K filed 2026-11-02
  (`aapl-20261102.htm` plus exhibit 99.1) returned numbers from the filing:
  revenue $114.5B, EPS $2.10, dividend $0.27, cash $36.3B, term debt $78.1B,
  and the stated risk list. Model `gemini-3.1-flash-lite`; 24-hour cache worked.
- **Browser check (port 3002):** the macro panel shows the FRED high-yield
  spread with its date; the single-stock lookup for AAPL shows the saved FINRA
  short-interest and SEC Form 4 lines; clicking the Gemini button brought up a
  brief of the Apple 8-K filed 2026-11-09 ($7.5B senior notes, seven series,
  rates and maturities). The lookup result stayed on screen after the click.

## 2. Where we still stand against big-firm screeners

We do **not** match Bloomberg, FactSet, LSEG or Capital IQ. They sell
point-in-time fundamentals, consensus estimate history, transcripts, options
and ownership feeds that cost thousands of dollars a year. Our goal is to match
the useful part of Koyfin, TIKR, Finviz, Fiscal.ai and Zacks at near-zero cost.

**Already strong and free:**
- 6,537 of 6,609 US names audited, with entity types separated (5,438
  corporations, 44 partnerships, 67 funds, 986 secondary lines, 2 uncertain).
- 16 transparent tests from SEC XBRL, 20 investor-style screens, a separate
  partnership board with 4 valid tests and no buy zone.
- Saved FINRA short interest, SEC Form 4 monthly, SEC 13F overlap, SEC 8-K red
  flags, FRED macro data, VIX/HYG/IEF credit ratio, SEC EDGAR filings.
- A forward record and a written freeze that stops us from fooling ourselves
  with new backtests on the same 2010-2025 data.

**Still missing, and what can close it:**

| Gap | Free / cheap close | What it unlocks | Limits |
| --- | --- | --- | --- |
| Point-in-time fundamentals (the freeze key) | **Sharadar SF1** ($19/mo 5 years, $39/mo full history, reported) or **Tiingo Fundamentals** ($9.99/mo 3 years + $30 base) | As-reported numbers, filing-date history, delisted names; lets us measure and later test without lookahead | Paid; Sharadar is listed-company focused; Tiingo covers 20-F/40-F and limited 6-K |
| Point-in-time checks for free | SEC companyfacts carry `filed` and `filingDate`; **Figurewell** free API, no key and no card (100 calls/day), live-tested with `tools/figurewell_pit.py` | Live probe: AAPL 2025-10-30 returned only filings accepted by that date; first-reported vs latest values per period | SEC latest tags are restated; vendor is new and needs a larger coverage and restatement test; own ledger needs two years |
| As-reported API trial | **Wisesheets** free 5,000 calls/month, `asReported=true` | Restatement proof passed inside 2023-2025: 10 names, 40 changed values; +1 trading-day as-of filter built | Free history only 2023-2025; no market cap, EV or forward EPS growth; cannot cover the 2010-2025 panel |
| 72 names with no quote | **EODHD Free** live 2026-12-15: 20 calls/day, 1 year history; 14 missing names tested, 2 returned 1-2 rows (FSTWF, ICRL); Tiingo already gave usable rows for 5 (BSTT, CPTKW, GCGJ, HGIT, ROSS) | Up to 5 names now with a Tiingo price fallback; more with EODHD paid | EODHD free history is too short for the 3-year audit; no free source fills all 72 |
| Daily short / borrow data | **FINRA** twice-monthly free (already saved); **ORTEX** Basic $49/mo, Advanced $149/mo reported | Daily short interest estimates, PIT history, options | FINRA lags about 8 business days; ORTEX is a paid add-on |
| Transcripts and filing reading | SEC 8-K exhibits free + Gemini briefing now built; **Fiscal.ai Pro** ~$39/mo reported for transcripts | Faster research; search inside filings | Live call audio and full transcript archives are paid; AI text is not a score |
| Consensus estimates | FMP free key gives current estimates, targets, ratings for listed names (250 calls/day); no PIT history | Context panel today | OTC blocked; no revision history; no PIT |
| Institutional ownership detail | SEC 13F data sets (quarterly, free) | Full 13F holdings and changes, better than only 7 superinvestors | Parsing work; quarterly lag |
| Alt data | UN Comtrade, World Flows (free/broad) | Watch only | Slow and not company-specific enough for a first build |

Prices in this table are reported figures from the earlier vendor research in
`reports/next_steps_brainstorm.md`, not quotes. Check the vendor page before
paying.

## 3. Sources, links and exact next tests

### Tier 1: free, already tested or already in the repo

| Source | Link | Used for | Tested today |
| --- | --- | --- | --- |
| SEC EDGAR companyfacts / submissions | https://data.sec.gov/ | Financial tests, 8-K flags, filing links | Yes, Apple 8-K and exhibit 99.1 |
| SEC 8-K exhibits and index JSON | https://www.sec.gov/Archives/edgar/ | Filing brief text and source link | Yes |
| FINRA Equity Short Interest | https://www.finra.org/finra-data/browse-catalog/equity-short-interest | Short interest, days to cover | Saved file latest 2026-11-30 |
| SEC Form 4 data | https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets | Insider buys and sells | Saved file latest 2026-09 |
| SEC 13F data sets | https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets | Institutional ownership | Existing superinvestor overlap |
| FRED high-yield spread | https://fred.stlouisfed.org/series/BAMLH0A0HYM2 | Credit stress context | Yes, 3.80% 2026-12-11 |
| FRED VIX | https://fred.stlouisfed.org/series/VIXCLS | VIX fallback | Yes, 24.61 2026-12-14 |
| ZipLime Hugging Face facts | https://huggingface.co/datasets/ZipLime/company-fundamentals (per repo report) | Point-in-time extract already read | Existing `cache/hf_slim.parquet` |

### Tier 2: paid under about $50 a month (owner buys, then we test)

1. **Sharadar SF1** — https://sharadar.com/fundamentals and
   https://sharadar.com/docs/fundamentals
   - Reported cost: $19/mo for 5 years, $39/mo for full history.
   - Best fit for the freeze: as-reported fields tied to the SEC filing date,
     plus delisted names.
   - 30-day test: load 100 companies across 2015-2025, compare revenue, net
     income, assets and equity with our SEC-first-filed values; count gaps and
     restatement differences. Do not change any score during the test.
   - If coverage is good, use it to re-run the frozen method on true PIT data
     and then ask the owner whether the freeze lifts.

2. **Tiingo Fundamentals** — https://www.tiingo.com/products/fundamentals
   - Reported cost: $9.99/mo for 3 years plus $30 base; `asReported=true`.
   - Existing `TIINGO_API_KEY` works for prices but is not confirmed for
     fundamentals.
   - 30-day test: same 100-company comparison, with focus on 20-F filers and
     OTC names; also use the 5 known Tiingo price rows to test an audit price
     fallback (read-only, no score change).

3. **Wisesheets** — https://www.wisesheets.io/
   - Free key saved and live-tested 2026-12-15: `/v1/me/` shows 5,000 requests/month, 200/minute, 5 years history. `asReported=true` returns raw XBRL facts with `filingDate`, `accession` and `isSuperseded`. See `reports/wisesheets_probe.md` and `tools/wisesheets_pit.py`.
   - Limit: the free window accepts `2023..2025` and refuses 2021/2022. A 10-name sample gave 520 rows, 282 superseded rows and **40 changed values** in TKO, WDC, GE and DD. `point_in_time` adds one trading day; TKO revenue for 2024 returns $2.804B as of 2025-03-01 and $4.884B as of 2026-03-01. The free window is still too short for the 2010-2025 panel, and the metric catalog has no market cap, EV or forward EPS growth; freeze stays in force.

4. **CyberMax / Figurewell SEC XBRL** - live, no key, no card. Free API
   100 calls/day per IP, 10/minute; helper `tools/figurewell_pit.py` caches
   12 hours. See `reports/free_data_guide.md` and `reports/figurewell_probe.md`.
   - Live probe on 2026-12-15: AAPL as_of 2025-10-30 returned only filings
     accepted by that date. AAPL, MGM and IRM quarterly revenue showed 0
     restatements in the last 12 quarters, so restatement detection still needs
     a known-restatement sample.
   - 30-day test: pick 20 known restatements from `reports/point_in_time.md`
     (MGM, IRM, VZ, MSI, VRSN, DXCM) and check that the as-of endpoint returns
     the first-filed value on the old date and the restated value later.

5. **EODHD Free** — https://eodhd.com/pricing
   - Token saved and live-tested 2026-12-15: free plan, 20 calls/day, 1 year history. See `reports/eodhd_probe.md` and `tools/eodhd_probe.py`.
   - 14 of 72 missing names tested; 2 returned 1-2 rows (FSTWF, ICRL), 12 returned no rows or 404; 15 calls used on the test. Free history is too short for the 3-year audit; if coverage is wide, price the paid plan before using it.

### Tier 3: specialist add-ons, not first buys

- **ORTEX** short interest and options: https://docs.ortex.com/docs/dataset-short-interest
- **Fiscal.ai** as-reported data and transcripts: https://fiscal.ai/pricing
- **Koyfin** research dashboards: https://www.koyfin.com/pricing
- **TIKR** research: https://www.tikr.com/pricing
- **Finviz Elite** short/insider screen: https://finviz.com/elite

These are useful for reading and cross-checks. They do not solve the freeze key
as directly as Sharadar SF1 or Tiingo Fundamentals, and several ban API access
or public display of their data.

## 4. The 72-name gap, counted again

`whole_market.missing_names()` still returns **72** tickers with no saved row.
A rough name check (not an entity ruling) splits them as follows:

| Group | Count | Examples | Can a free source fill it? |
| --- | ---: | --- | --- |
| OTC, foreign or small corporations | 48 | BBAAY (Alibaba ADR line), CWLXF (C21 Investments), FSTWF (FST Corp), CORE (Core Specialty Insurance), non-traded REITs BSTT, HGIT, ICRL, PRXA, SGST, ZARE | Mostly no. Tiingo had usable rows for BSTT and ROSS; EODHD Free tested 14 missing names and gave 1-2 rows for FSTWF and ICRL only, with a 1-year window. |
| Warrant, unit, right, preferred or secondary line | 15 | APLR, CPTKW, EPDU, IHETW, PAAPU, SESCW, TDDWW, VRMWW | Should stay out of the corporate scan. These are not new companies. |
| SPAC, blank check or shell | 8 | ALDWF, ALSWF, CLRWF, CMCWF, CTSWF, HSPRF, PMVC | No operating history to audit; keep out until they have a deal and a full year of numbers. |
| Fund | 1 | PGIM Private Credit Fund | Not a corporation; belongs with funds, not the 16-test scan. |

No price file exists in `cache/` for any of the 72. Earlier live tests in
`reports/data_sources_hunt.md` already showed FMP blocks OTC, Alpha Vantage free
history is too short, Massive/Polygon Basic has 0 of the 39 unique names, and
Twelve Data Basic has no data for the sampled OTC names. The remaining honest
choice is to leave them out, label them as missing, and only add the 5 Tiingo
names if an audit price fallback is written and checked.

## 5. 90-day plan that respects the freeze

**Now (done today):** free context in the app (FINRA short, SEC Form 4, FRED HY
OAS, FRED VIX fallback, AI filing brief), source-map fix, self-tests. No score
changes.

**Days 1-30 — build the free point-in-time ledger and proof**
1. Save an append-only snapshot on every audit row: `ticker`, `cik`, `as_of`,
   `filed_date`, `accession`, `source`, `value`. This starts today and costs no
   vendor fee. It is the seed of a real point-in-time record.
2. Add a script that checks 20 known restatements against CyberMax/Figurewell
   and SEC first-filed values. Report the miss rate; do not touch scores.
3. Use the SEC 13F data sets to add full institutional ownership change as a
   context panel (separate from the 16 tests).
4. Label the 72 missing tickers: 33 are duplicate-CIK lines, 39 CIKs are
   unique, 22 are operating OTC/foreign corporations and 17 are non-traded
   REITs, funds, SPAC/warrant lines or pending/thin issuers. See
   `reports/missing_names_classified.md` and `tools/missing_names_classify.py`.
5. Owner decides whether to trial Sharadar SF1 or Tiingo Fundamentals. Add the
   key as a project secret only; never write it to a file or chat. The free
   ZipLime facts layer is already on disk and should be tested first.

**Days 31-60 — PIT trial and research depth**
1. The panel was rebuilt on 2026-12-16 with the free ZipLime facts layer and
   cached companyfacts, with no SEC frames: 6,824 rows and 664 tickers. OI
   2011-2015 is dropped because its only cached count was a 100-share
   placeholder. The membership cleanup removed 20 duplicate old-ticker rows, so
   39 duplicate company-years also left the panel. The share-count unit guard gives 0 rows outside 2 million-50
   billion and 0 rows above 1e12 shares. BRK-B 2010-2025 uses the official 10-K
   cover totals from `data/multiclass_shares.csv` (2.470 billion in 2010 to
   2.157 billion in 2025). Placeholders of 1, 100 and 1,000 no longer scale to
   1 billion shares. Checked split factors in `data/split_overrides.csv` fix
   CRM, NBR, MAT, TAP, JCP, CMCSK and NABL, and the lookup matches the company
   CIK. The frozen record was recomputed on the corrected panel. See
   `reports/pit_rebuild_check.md`.
2. The freeze stays in force. Do not add signals, weights, scores, ranks or
   buy-zone tests. Companyfacts still supplies most rows, so this is not a
   clean point-in-time source. The owner decides whether the freeze lifts.
3. Add an estimate context panel using the saved FMP key for listed names, with
   as-of date and source; do not feed it into the 16-test score. Free FMP is
   limited to 250 symbols a day and has no 2010-2025 history.
4. Expand the filing brief to compare the last two 10-Q or 10-K filings on
   request (still AI text, still not a score).

**Days 61-90 — proof and product**
1. Keep the forward record running. Do not add new method tests before two full
   years of forward results or an accepted PIT source.
2. Add "why this score" links with source and filing dates on every audit row.
3. Add alerts for new buy-zone entry, gate added and new 8-K red flag.
4. Review vendor licences before any public display of paid or free-key data.

## 6. What money should buy first

Free first: finish the ZipLime/companyfacts PIT rebuild, use the WIKI mirror for
old prices through 2018-03, and use full-history Yahoo for current names. For
2018-2025 delisted prices, a **Mostly Right free account** (25,000 rows/month)
is the cheapest test; **MarketParquet at $79 once** or **StockDataArchive at $99
once** is the low-cost complete archive. If the owner will spend a monthly fee,
**Sharadar SF1 at $19/mo** is the most direct path to point-in-time fundamentals
for the freeze; **Tiingo Fundamentals at $9.99/mo + $30 base** is the cheaper
first trial and is already connected to an existing Tiingo key. Run the
100-company test on one of them before paying for anything else. ORTEX, Fiscal.ai
and Koyfin are useful later; they do not lift the freeze.
