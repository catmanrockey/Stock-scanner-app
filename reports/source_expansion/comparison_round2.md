# Source comparison, round 2

Date: 2026-12-29. Independent comparison of the six source-expansion reports,
one more web search pass, and a Gemini review. Research only. No production
file, workflow, key, score, rank, or frozen rule was changed. No account was
created and no plan was bought.

Files written by this worker:

- `reports/source_expansion/comparison_round2.md` (this report)
- `scratch/src_compare2/gemini_review.py` (key read from env only)
- `scratch/src_compare2/gemini_review.json` and `.txt` (AI response, no key)

## 1. Bottom line

- The repo already has a broad core: SEC filings/facts, Yahoo, Tiingo, Nasdaq,
  Twelve Data, FINRA short interest, insider Form 4, factors, membership,
  13F latest quarter, whole-market scan, fundamental panels, FRED, Tavily,
  Gemini, and several free API keys.
- The best **new free** sources are real: SEC Form 13F Data Sets (all-manager
  history from 2013), SEC EDGAR Full-Text Search (filings since 2001), Google
  News RSS (dated headlines), FINRA Reg SHO daily short volume, and (for
  healthcare) ClinicalTrials.gov/openFDA. These close event/research gaps and
  can build a dated forward archive now. They do **not** give 2010-2025
  point-in-time fundamentals, analyst targets, or news sentiment.
- The one paid source that most clearly closes the main 2010-2025 backtest gap
  is **Sharadar SF1 at about $39/month** (as-reported fundamentals, delisted
  names, events/actions; personal-use licence only). Cheaper existing-key
  upgrades are Tiingo fundamentals ($9.99-$49.99/month add-on) or FMP Ultimate
  ($99/month annual) if 13F/news/transcripts are wanted. Nothing was bought.
- **Only GEMINI_API_KEY is present as an AI key.** No OpenAI, Anthropic, Groq,
  or Mistral key name exists in this environment. Gemini worked through the
  fallback model `gemini-flash-lite-latest`; `gemini-3.1-flash-lite` returned
  HTTP 503. Other AI keys must be saved in Freebuff project secrets if wanted.
- The new two-week workflow and orchestrator are built but not yet merged or
  wired to the new free source tools. Existing daily/weekly/monthly workflows
  already update more often than every two weeks; the biweekly job is the full
  sweep, and free news/event fetchers still need to be added to its step list.
- The frozen safe-buy rule still has **no proven replacement**. The near-high
  veto is a useful research guard, not a proven rule. Do not change frozen
  scores/status/ranks/alerts from this work.

## 2. Comparison matrix (deduplicated)

Status legend: **live** = worker made a real request on 2026-12-29 (or earlier
repo probe noted); **web** = official page read, not live-tested; **missing** =
key not present.

### 2.1 Existing keys and what they actually give

| Source | Key | Status | Real plan / limit | Data it adds | Gap it closes | Priority |
|---|---|---|---|---|---|---|
| FMP | `FMP_API_KEY` | live | Free 250/day; quote, estimates, targets, ratings work; news HTTP 402 | Analyst snapshot and quote cross-check; paid plan adds statements, news, 13F, transcripts | No bulk history on free | B/C |
| EODHD | `EODHD_API_TOKEN` | live | Free 20/day, 1 year | Recent EOD prices only | Little; not a history fix | D |
| Alpha Vantage | `ALPHAVANTAGE_API_KEY` | live | Free 25/day, 100 bars | Quote and earnings-surprise check | Little; no bulk history | D |
| Tiingo | `TIINGO_API_KEY` | live | Free Starter 500 symbols/mo, 50/hr, 1,000/day, 1GB; paid fundamentals add-on | Clean prices, delisted backfill; paid as-reported fundamentals | Delisted prices; PIT fundamentals if paid | A/B/C |
| Twelve Data | `TWELVEDATA_API_KEY` | live | Basic 8/min, 800/day | Fourth price cross-check | Already covered | Keep |
| Wisesheets | `WISESHEETS_API_KEY` | live | Free 5,000/mo, 200/min, 5 years; as-reported 2023-2025 tested | As-reported facts, restatement flags | Recent PIT checks, not 2010-2025 | A (recent facts) |
| Business Quant | `BUSINESSQUANT_API_KEY` | live | Current key Free: AAPL preview only; Pro $29/mo, Max $69/mo annual | Full API adds statements, estimates, 13F, transcripts, Congress | Best existing-key upgrade if paid | C |
| Massive | `MASSIVE_API_KEY` | live | Basic: reference works, ~2y prices, 5/min | Identifier checks, recent OTC sweep | Small | Keep |
| Kaggle | `KAGGLE_KEY` (+ username) | live | Free account; API works | Dataset downloads; old WIKI archive already imported | Archive backup only | D |
| Tavily | `TAVILY_API_KEY` | live | 2 searches worked; app budget showed 949 credits left; probe calls were not written to budget file | News snippets with dates, analyst-target snippets without dates | News context, forward archive | A (small budget) |
| Gemini | `GEMINI_API_KEY` | live | Fallback `gemini-flash-lite-latest` worked; first model 503 | Filing/news summaries, comparison text | Text research only; not data truth | A (bounded use) |
| Finnhub | `FINNHUB_API_KEY` | missing | App already supports it | Free tier: 1 year company news, recommendations, insider, earnings | Cheap news/analyst/insider layer | B |

### 2.2 Free new sources (web-verified or worker-tested)

| Source | Status | What it gives | Limits / rules | Gap it closes | Priority |
|---|---|---|---|---|---|
| SEC Form 13F Data Sets | web + SEC readme | All-manager 13F history, May 2013 to 2026; quarterly ZIPs ~82-104 MB; 7 TSV tables | Free, no key; SEC User-Agent; 10 req/s; grouped by filing date; amendments/units traps | Multi-quarter/all-manager 13F history | A (selective) |
| SEC EDGAR Full-Text Search | web + live probe | Full text of filings since 2001; JSON at `efts.sec.gov/LATEST/search-index` | Free, User-Agent required; up to 100 hits/page, 10,000 cap; undocumented; filters q/forms/ciks/dates | Dated risk/event search | A (optional) |
| Google News RSS | live probe | Up to 100 dated headlines, source, link | Free, no key; per-ticker query; dedupe and cache | Dated news archive now | A |
| FINRA Reg SHO daily short volume | live probe | Daily short volume for prior trading day | Free; ~0.5 MB/day; current day sometimes 403 | Short-pressure warning | A (optional) |
| ClinicalTrials.gov v2 / openFDA | live probe | Trial and drug-event dates/titles | Free; limit to healthcare names to stay small | Healthcare catalyst risk | Optional |
| SEC company facts / frames | existing | XBRL facts | Free, User-Agent | Already used | Keep |
| FRED | existing | Macro and credit spreads | Free | Already used | Keep |
| House Stock Watcher | blocked | Congress trades | 403 AccessDenied | Not usable | D |
| Kalshi / Polymarket | live probe | Event odds | Free endpoints | Macro context only; no direct single-stock signal | D |
| Greenhouse jobs / BLS / Wikimedia | live probe | Job posts, macro, pageviews | Free but noisy or redundant | Low value; FRED already covers macro | D |

### 2.3 Paid and new-account candidates (web-read only)

| Source | Price seen | What it adds | Important caveat | Priority |
|---|---|---|---|---|
| Sharadar SF1 | ~$19/$29/$39/mo for 5/10/full years; bundle from $29/mo or $299/yr | As-reported fundamentals back to 1998, delisted, events/actions, insiders, institutional | Personal/internal use only; no public display/redistribution | C — best paid first |
| Tiingo fundamentals add-on | Power $30/mo + $9.99-$49.99/mo for 3/10/20+ years | As-reported fundamentals with filing date | Internal use only; no estimates/transcripts | C |
| FMP Ultimate | $99/mo billed annually ($139 monthly) | Full statements, estimates, news, 13F, transcripts, bulk | Display licence separate; only if one-bundle convenience is worth it | C |
| Business Quant Pro/Max | $29/$69/mo billed annually | Full API, estimates, 13F, transcripts (Max) | Current free key is AAPL-only preview | C |
| sec-api.io | Personal $49/mo or $588/yr | Structured 13F from May 2013, insider, N-PORT, XBRL | Raw SEC data is free; pay for parsing/API | C/D |
| OHLC.io | Free; Developer $49; Pro $149; Commercial $899/mo | Prices/fundamentals with `as_of`; estimates on Pro | Docs say consensus snapshots only began late September 2026; cannot backtest 2010-2025 targets | B/C — flag conflict |
| Eulerpool | Free page says 100k req/mo; analyst page says only 4/16 endpoints free, 1,000 test req | Statements/ratios; analyst estimates on paid | PIT estimate snapshots start Dec 2024; PIT add-on $250/mo; page conflict | C/D |
| SentiSense | Free 1,000 req/mo, preview 11 companies; PRO $6.75 promo/$15 list; display licence from $135/$300/mo | Targets, estimates, insider/institutional/Congress, options, sentiment | Free is preview only; no documented deep PIT history; display rights separate | B/C |
| Estimize | Premium Plus $249/mo; institutional quote | PIT consensus/individual estimates back to 2012 on institutional licence | Too expensive for now; individual plan history/API limits unclear | C — wait |
| Intrinio / Zacks | Enterprise quote; history +$150/mo per year | 20+ years EPS estimates and price targets | Expensive; not sold standalone cheaply | D for now |
| Nasdaq Data Link ZTP | Premium quote | Target price history since 2011, 14,000+ names incl. 7,000+ delisted | Premium login needed; quote not public | C — ask quote |
| MarketNewsAPI | Free 30 days, 50/day; Pro $15/mo | News since 2000 on Pro | Commercial use not included | C (low cost) |
| Finnhub | Free account key missing | 1 year company news, recommendations, insider, earnings surprises | North American news endpoint; free key must be added | B |
| Massive news | Basic 2y, Starter+ full from June 2016 | Ticker news; sentiment insights from July 2024 | Basic key currently 2y only; paid upgrade needed for full history | C |
| newsdata.io | Free 200 credits/day latest 48h; Basic $199.99/mo 6-month archive; Professional $349.99/mo 2-year; Corporate $1,299.99/mo 10-year | Dated news archive with sentiment | Expensive for long archive; display terms unclear | D/C |
| Adanos | Free 30 days; Hobby $29/mo 90 days; Professional $299/mo 365 days | News sentiment/buzz | No multi-year archive | D |
| Marketaux | Free ~25/day (search snippet conflict says 100/day; use 25) | News with sentiment | History depth not documented | D/B |

## 3. Conflicting or weak claims flagged

1. **OHLC.io "15 years of analyst estimates" vs docs.** The pricing/docs
   tables list 15 years for Pro, but the analyst-ratings page says OHLC began
   recording consensus snapshots in late September 2026. Treat historical
   analyst-target coverage as forward-only unless a live test proves otherwise.
2. **Eulerpool pricing conflict.** The pricing page advertises 100,000 free
   requests/month, while the analyst-estimates page says only 4 of 16 endpoints
   are free, 1,000 test requests, and PIT history starts 4 Dec 2024 with a
   $250/month add-on. Do not rely on free PIT estimates.
3. **Business Quant "20Y+ statements / estimates / 13F" vs live key.** The
   live key is on the Free plan and only returns an AAPL preview; MSFT returned
   `plan_required`. Those features need Pro/Max.
4. **FMP free news.** New-source notes imply FMP news may help; the live probe
   returned HTTP 402. FMP quote/estimates/targets/ratings work on free.
5. **Wisesheets history.** Free key works, but tested as-reported range is
   2023-2025 and the free window is 5 years; it is not a 2010-2025 fix.
6. **13F history exists in scratch only.** The audit used six quarter-ends and
   170 filings, but the repo saves only the latest overlap quarter; the
   `13F Overlap` column in `whole_market_scan.csv.gz` is 0% populated. The data
   exists but is not wired into production.
7. **Source freshness report.** `reports/sources.md` lists only 10 sources and
   uses file mtime as "Newest"; it omits 13F, whole-market, wide screen,
   membership, snapshots, investor summaries, news, Tavily, Gemini, FRED,
   segments, alerts and paper records. Real newest dates differ from mtime.
8. **XOM CIK.** `wide_screen.csv` and `whole_market_scan.csv.gz` still show CIK
   2115436 instead of 34088; rank 6,534 / Low Data is wrong.
9. **Biweekly workflow not yet validated with a YAML parser.** Workers ran
   `--check`, `--dry-run`, py_compile and an indentation check, but PyYAML/Ruby
   was not installed. Also `data/biweekly_refresh_steps.json` is still `[]`,
   so the new free source tools are not wired yet.
10. **Tavily budget.** The two live probe searches did not update
    `data/tavily_usage.json`; future budget checks may be off by those two
    credits.

## 4. New search-pass findings and URLs

- SEC Form 13F Data Sets:
  <https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets>
  — "July 2013 - August 2026", quarterly ZIPs (~82-104 MB), seven TSV tables
  (`SUBMISSION`, `COVERPAGE`, `OTHERMANAGER`, `OTHERMANAGER2`, `SIGNATURE`,
  `SUMMARYPAGE`, `INFOTABLE`), updated quarterly. README:
  <https://www.sec.gov/files/form_13f_readme.pdf>. Traps: grouped by filing
  date, amendments can restate or add rows, VALUE units changed from thousands
  to dollars in January 2023. For this repo, parsing only selected managers or
  recent quarters into a compact file is safer than committing raw ZIPs.
- SEC EDGAR Full-Text Search FAQ:
  <https://www.sec.gov/edgar/search/efts-faq.html> — full text since 2001.
  JSON endpoint `https://efts.sec.gov/LATEST/search-index` with `q`, `forms`,
  `ciks` (10 digits), `startdt`, `enddt`, `from`; 100 hits per page; User-Agent
  required; 10 req/s fair-access limit. Undocumented and can change.
- SEC 13F cover/other-manager dataset summary:
  <https://sec-api.io/datasets/form-13f-holdings> (paid alternative from 2013).
- OHLC.io pricing and analyst docs:
  <https://ohlc.io/pricing>, <https://ohlc.io/docs/analyst-estimates>,
  <https://ohlc.io/docs/analyst-ratings>, <https://ohlc.io/data/analyst-ratings>.
  Free 25,000 credits/day, 100 U.S. symbols/day, 5y, personal; Pro $149/mo
  adds 15y statements and estimates, but consensus recording started late
  Sep 2026 per docs.
- Eulerpool analyst estimates:
  <https://eulerpool.com/financial-data-api/analyst-estimates-data> — free
  test limited; PIT snapshots since 4 Dec 2024; +$250/mo on Pro/Startup.
- SentiSense pricing: <https://sentisense.ai/pricing.md> — Free 1,000 req/mo
  preview 11 companies; PRO $6.75 promo/$15 list; data licence from $135 launch.
- Estimize premium/API: <https://estimize.com/premium>,
  <https://www.estimize.com/access/quant> — Premium Plus $249/mo; PIT history
  back to 2012 on institutional daily feed.
- Nasdaq Data Link ZTP target-price history:
  <https://data.nasdaq.com/databases/ZTP> — Jan 2011 to present, 14,000+
  companies including 7,000+ delisted; premium login/quote.
- Intrinio: <https://intrinio.com/products/target-prices> — Zacks targets,
  20+ years, Enterprise only; history +$150/mo per year.
- MarketNewsAPI: <https://marketnewsapi.com/pricing> — free 30 days, Pro
  $15/mo with history since 2000 (no commercial use).
- Massive news history: <https://massive.com/knowledge-base/article/how-far-back-does-massives-news-and-sentiment-data-go>
  — news from 22 June 2016, insights sentiment from 2 July 2024.
- newsdata.io: <https://newsdata.io/llms.txt> — paid archives 6m/2y/10y.
- Adanos: <https://adanos.com/stock-news-sentiment> — 30/90/365-day history.
- Finnhub company news: <https://finnhub.io/docs/api/company-news> — free tier
  1 year of historical news (key still missing).
- SEC EFTS parameter checks: <https://www.sec.gov/edgar/search/efts-faq.html>,
  <https://alpha-suite.org/blog/sec-edgar-full-text-search-api>.

## 5. Gemini independent review (AI opinion, not fact)

Gemini (`gemini-flash-lite-latest`) was given a compact summary of the six
reports and the new web findings. Full output:
`scratch/src_compare2/gemini_review.txt`. It said:

- **Biggest weak claims/conflicts:** 13F capability vs saved coverage (scratch
  only, 13F Overlap 0%); Gemini model 503 fallback; OHLC.io 15-year estimates
  vs consensus recording only from late Sep 2026; Eulerpool free-request
  conflict; FMP free news 402; big-investor no-skill result vs automated scan
  pipeline (the last is Gemini's opinion, not established).
- **Implement now:** fix XOM CIK, integrate SEC EDGAR full-text search, deploy
  the biweekly orchestrator, add FINRA Reg SHO and ClinicalTrials/openFDA, and
  persist multi-quarter 13F history outside scratch.
- **Best paid first:** Sharadar SF1 ~$39/month (personal-use caveat; schema work
  needed).
- **Minimum data before changing the frozen safe-buy rule:** multi-year
  point-in-time fundamentals (2010-2025), historical analyst targets, verified
  multi-quarter 13F history.
- **Combine sources without overfitting/leakage:** strict date-bounded
  point-in-time joins (only data published before decision date), plus static
  non-optimized ensemble rules, not a fitted model. Gemini also suggested SEC
  filing "sentiment" and near-high veto as "supported"; the repo evidence calls
  both exploratory, so treat that as opinion.

Agreement: Gemini agrees with the workers on the main gaps, the top free
actions, Sharadar as the best paid first purchase, and no-lookahead joins.
Disagreement: Gemini overstates the near-high veto as "supported" (workers
found only exploratory evidence; 0 strict passes) and introduces generic
"sell-side/news sentiment" weighting that is not built or validated. Its
output is a checklist, not evidence.

## 6. Final action list

### A. Implement now with existing keys and free endpoints

1. Wire the free sources into the new biweekly step list:
   - Google News RSS archive for holdings, watchlist, top scan candidates and
     buy-zone names; save `data/news_archive.csv.gz` with fetched date, ticker,
     headline, source, link, published date. No key.
   - SEC EDGAR full-text risk search for a small watchlist/buy-zone list
     (`going concern`, `material weakness`, `restatement`, `impairment`,
     `guidance`, `layoff`); save dated events; User-Agent and throttle.
   - Optional FINRA Reg SHO daily short-volume aggregate; optional
     ClinicalTrials/openFDA only for healthcare tickers.
   - A small Tavily budget step (1 search per priority ticker per 14 days,
     update `data/tavily_usage.json`, respect the monthly cap).
2. Add a compact 13F history store: use SEC Form 13F datasets for selected
   quarters/managers or extend the existing manager fetcher; keep only mapped
   holdings/trades, never raw 100 MB ZIPs in git. Then fill the `13F Overlap`
   column in whole-market scans.
3. Add a Wisesheets recent as-reported facts refresh with a hard monthly request
   cap (5,000/month; leave at least 1,500 unused) and cache; use for recent
   point-in-time/restatement checks only.
4. Fix the XOM CIK in `wide_screen.csv` and `whole_market_scan.csv.gz` via the
   membership/CIK builder, not by hand-editing one row.
5. Validate `.github/workflows/biweekly_refresh.yml` with a real YAML parser
   and `tools/biweekly_refresh.py --check`; keep the 1st/15th 10:00 UTC cron
   (about every 14-16 days). Pass all optional secret names; missing keys must
   SKIP. Confirm the workflow commits `data/`, `cache/`, `reports/` and that
   Streamlit Cloud auto-redeploy is on (or restart the app after a push).
6. Use Gemini only for bounded, labelled filing/news summaries with caching and
   a daily/run cap; put the working model (`gemini-flash-lite-latest`) first or
   add retry/fallback. Never feed AI output into scores, ranks, or safe buys.
7. Update `reports/sources.md`/`tools/source_coverage.py` to list all 20+
   sources and use the newest date inside each file, not file mtime.

### B. Needs a new free account or key from the user

Add these names in **GitHub → Settings → Secrets and variables → Actions**
(they are not automatically copied from Freebuff secrets):

- `FMP_API_KEY`, `EODHD_API_TOKEN`, `WISESHEETS_API_KEY`,
  `BUSINESSQUANT_API_KEY`, `MASSIVE_API_KEY`, `GEMINI_API_KEY`,
  `ALPHAVANTAGE_API_KEY`, `TAVILY_API_KEY`, `TIINGO_API_KEY`,
  `TWELVEDATA_API_KEY`, `KAGGLE_USERNAME`, `KAGGLE_KEY`.

Optional free accounts worth creating (no card) if the user wants more data:
FINNHUB (free 1-year news/insider/recommendations; add `FINNHUB_API_KEY`),
OHLC.io free (100 U.S. symbols/day, 5 years, personal; add `OHLC_API_KEY` if
we write a fetcher), Eulerpool free (verify actual endpoint limit first),
SentiSense free (preview 11 companies; useful only for forward targets), and
Marketaux free (30 days). Do not create accounts on the user's behalf.

### C. Needs paid approval (do not buy without a clear yes)

1. **Sharadar SF1 ~$39/month full history** — best first paid buy for
   point-in-time fundamentals 2010-2025 and delisted names. Personal licence.
2. **Tiingo fundamentals add-on ~$9.99-$49.99/month + Power $30/month** — good
   if staying with Tiingo; as-reported fundamentals, no estimates.
3. **FMP Ultimate ~$99/month annual** — only if one bundle for news, 13F,
   transcripts and global data is worth it; display licence separate.
4. **Business Quant Max ~$69/month annual** — existing key upgrade for
   estimates/13F/transcripts; currently AAPL-only preview.
5. **Estimize Premium Plus $249/month** (or institutional quote) for
   point-in-time analyst estimates back to 2012; or ask Nasdaq Data Link for a
   ZTP target-price-history quote (2011+, delisted names) / Intrinio Zacks.
6. **sec-api.io $49/month personal** if parsing 13F/N-PORT is too costly;
   **MarketNewsAPI $15/month** for news since 2000; **Massive Starter** for
   news from 2016 if already using Massive.
7. Avoid paying for **OHLC.io Pro $149/month** for historical targets until a
   live test proves pre-2026 consensus snapshots exist; its docs say recording
   started late Sep 2026. Eulerpool PIT add-on $250/month starts Dec 2024.

### D. Drop or defer

- House Stock Watcher (403), Kalshi/Polymarket (macro/event context only),
  Greenhouse job postings (noise/token map), BLS (FRED already used), Wikimedia
  pageviews (thin), scraping paywalled pages, and any paid plan without
  approval. Do not use Tavily/Gemini text as score inputs.

## 7. What is still missing and what to collect forward

Even after all free sources and the existing keys, we still lack:

- True point-in-time fundamentals for 2010-2025 at universe scale (restatement
  bias remains in the current panels).
- Historical analyst targets/estimates before late 2026 (cheap). Only expensive
  vendors (Estimize institutional, Zacks/Intrinio, Nasdaq ZTP quote) offer
  long history.
- A dated historical news/sentiment archive. Start collecting Google News RSS +
  small Tavily + SEC full-text events now every 2 weeks; after 6-12 months it
  becomes a forward-tested dataset.
- Multi-quarter 13F history inside git (currently scratch only) and complete
  delisted-share price coverage.
- ETF N-PORT holdings and historical options/dark-pool data (not free at useful
  scale).

The app can "piece together" a research snapshot from many sources for current
and forward dates (prices + SEC facts + short/insider + 13F + news + macro).
It cannot reconstruct 2010-2025 point-in-time analyst/news truth from free data;
for that, paid data is required. Keep the frozen rule unchanged until a
candidate passes the evidence bar (point-in-time data, both halves, multiple
size universes, enough names, costs, multiple-testing correction, and forward
testing).
