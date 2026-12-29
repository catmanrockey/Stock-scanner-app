# Unconventional and news sources: live probe report

Date: 2026-12-29. Worker: unconventional/news source testing. Research only.
No production code, existing report, frozen rule, or data file was edited.
No key value was printed, logged, or saved.

Files written:

- `scratch/src_unconventional/test_tavily.py`
- `scratch/src_unconventional/tavily_results.json`
- `scratch/src_unconventional/test_public_sources.py`
- `scratch/src_unconventional/public_source_checks.json`
- `scratch/src_unconventional/public_source_retest.json`
- `reports/source_expansion/unconventional.md`

## 1. Bottom line

- **Tavily works** with the saved `TAVILY_API_KEY`. Two small live searches for
  Best Buy (BBY) returned HTTP 200 in under one second each, with 5 results
  each. One finance search found analyst-target snippets (WSJ showed a $105
  target from $110; Yahoo/Simply Wall St showed a $72.50 fair-value anchor).
  The finance topic returned **no `published_date`**; the news topic returned
  dates for all 5 results. Results are snippets, not verified facts.
- **Tavily has no usage field or rate-limit header in the response** in this
  test. The app budget file showed `1 of 950` credits used before these two
  calls (949 left, cap is 950 of the 1,000 monthly allowance). These two probe
  calls were **not** recorded in `data/tavily_usage.json` because this worker
  did not touch production data. The parent should expect about 3 credits used
  if it continues from the saved budget file. The biweekly job must use
  `tools/tavily_budget.py` before and after each call.
- **Several free public endpoints work and are easy to add.**
  - SEC EDGAR full-text search: 200 JSON, usable for recent 8-K/10-Q wording.
  - SEC company facts: 200 JSON, 2.4 MB for one CIK.
  - FINRA Reg SHO daily short volume: 200 plain text on a past trading day,
    551 KB, header `Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market`.
    Same-day request returned 403 (file not published yet or blocked).
  - Google News RSS: 200 XML, 100 items for a BBY query, 123 KB.
  - ClinicalTrials.gov v2: 200 JSON, studies and next-page token.
  - openFDA drug events: 200 JSON, meta and results.
  - Kalshi and Polymarket public market endpoints: both 200 JSON.
  - Wikimedia pageviews: 200 JSON when the URL includes the `monthly`
    granularity (the first test missed that path part and returned 404).
  - Greenhouse job board: 200 JSON, 198 jobs for one Airbnb board.
  - BLS public API: 200 JSON with the correct series id `LNS14000000`
    (the first test used FRED's `UNRATE` name and BLS said invalid series).
- **One tested source is blocked:** House Stock Watcher S3 JSON returned 403
  `AccessDenied` from this environment. Do not rely on it unless it is tested
  from the GitHub Actions runner.

## 2. Tavily live test

Request: `POST https://api.tavily.com/search`, key sent only in the
`Authorization: Bearer` header, `search_depth: basic`, `max_results: 5`,
`include_answer: false`, `include_raw_content: false`.

| Query | Topic | Status | Time | Results | Dated | Fields returned |
|---|---|---:|---:|---:|---:|---|
| BBY analyst price target guidance buyback news | finance | 200 | 0.96s | 5 | 0/5 | title, url, content, score, id, raw_content |
| BBY layoffs earnings filing risk 2026, last month | news | 200 | 0.72s | 5 | 5/5 | title, url, content, published_date, score, id, raw_content |

What the results contained:

- Finance topic: WSJ BBY page snippet showed an analyst rating and target
  change ("In-Line", $105 was $110, Evercore ISI Group, Dec 21). A Yahoo/Simply
  Wall St article snippet said fair value held at $72.50. A Yahoo quote page
  showed regular market price 94.98 as of 2026-12-28. These are third-party
  snippets and must be checked against the filing or a primary source before
  use. `published_date` was absent for the finance topic.
- News topic: dated pages from AnalystLens (Dec 11), TipRanks risk analysis
  (Dec 18 and Dec 21), Yahoo/Insider Monkey (Dec 1), and Quantisnow (Dec 2).
  Content lengths were 251-1442 characters. One duplicate story appeared under
  two TipRanks URL variants, so a dedupe step is needed.
- No HTTP rate-limit or usage headers were present. The key is valid and the
  endpoint is fast enough for a small biweekly batch.

Recommended use: only **Tavily news topic** for dated headlines, with a small
per-ticker cap, 24-hour cache (already used by the app), and the monthly budget
guard. Do not treat snippets as facts or copy numbers into the scoring model.
Do not query every ticker every run; query the holdings, watchlist, new scan
candidates, and names with missing data.

## 3. Free public endpoint tests

All checks used one GET request each, short timeout, and a contact User-Agent.
Raw results are in `scratch/src_unconventional/public_source_checks.json` and
`public_source_retest.json`.

| Source | Endpoint | Status | What came back | Limits / notes | Usable? |
|---|---|---:|---|---|---|
| SEC EDGAR full-text search | `https://efts.sec.gov/LATEST/search-index?q=%22Best%20Buy%22&forms=8-K` | 200 | JSON, 59,629 bytes; `hits.hits`, `hits.total`, aggregations by form/entity/state/SIC | Free, no key; use a contact User-Agent and stay well under SEC's 10 requests/sec | **Yes** — recent filing mentions for news/risk context |
| SEC company facts | `https://data.sec.gov/api/xbrl/companyfacts/CIK0001177609.json` | 200 | JSON, 2,439,610 bytes; `cik`, `entityName`, `facts.dei/us-gaap/...` | Free, no key; large per company; already used by the app. CIK 1177609 is Five Below, not Best Buy (this was an endpoint check only) | **Yes, existing** — no new value unless we expand coverage |
| FINRA Reg SHO daily short volume | `https://cdn.finra.org/equity/regsho/daily/CNMSshvol20261218.txt` | 200 | Text, 551,184 bytes; header `Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market`, e.g. `20261218|A|292112.65|41|502706.42|B,Q,N` | Free, no key; current-day file returned 403, a past weekday worked. One file per trading day, about 0.5 MB | **Yes, optional** — can fetch the last trade day(s) on a biweekly run |
| Google News RSS | `https://news.google.com/rss/search?q=Best+Buy+stock&hl=en-US&gl=US&ceid=US:en` | 200 | XML RSS, 123,284 bytes, 100 `<item>` entries | Free, no key; headlines and links; no sentiment labels | **Yes** — easy backup/expansion for the news headline panel |
| ClinicalTrials.gov API v2 | `https://clinicaltrials.gov/api/v2/studies?query.term=obesity&pageSize=1` | 200 | JSON, 13,646 bytes; `studies`, `nextPageToken`; protocol and derived sections | Free, no key; query by company/drug terms; only relevant to biotech/pharma | **Conditional** — small healthcare catalyst check |
| openFDA drug events | `https://api.fda.gov/drug/event.json?limit=1` | 200 | JSON, 1,819 bytes; `meta`, `results` with receipt dates and patient/source fields | Free, no key; default rate limits are generous but not unlimited | **Conditional** — healthcare/pharma risk only |
| Kalshi public markets | `https://api.elections.kalshi.com/trade-api/v2/markets?limit=1` | 200 | JSON, 3,411 bytes; `markets` with ticker, close time and price fields, `cursor` | Public, no key for market data; mostly macro/event contracts, not single stocks | **No for safe buy** — optional macro context only |
| Polymarket Gamma markets | `https://gamma-api.polymarket.com/markets?limit=1` | 200 | JSON, 5,886 bytes; list with question, conditionId, slug, prices/fields | Public, no key; event odds, long-shot/noisy, not stock-specific | **No for safe buy** — optional context only |
| Wikimedia pageviews | `https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Best_Buy/monthly/20260101/20261201` | 200 | JSON, 1,785 bytes; `items` with project/article/month/views (e.g. 24,552 views in Jan 2026) | Free, no key; needs exact article mapping; attention proxy only | **Optional, untested** — noisy |
| Greenhouse job board | `https://boards-api.greenhouse.io/v1/boards/airbnb/jobs` | 200 | JSON, 153,439 bytes; 198 jobs with title, location, first_published and URL | Free, no key for public boards; each company needs its board token; company coverage is uneven | **Optional, untested** — hiring/layoff proxy |
| BLS public API | `https://api.bls.gov/publicAPI/v2/timeseries/data/LNS14000000?startyear=2025&endyear=2026` | 200 | JSON, 2,313 bytes; 23 monthly rows (unemployment, Nov 2026 = 4.0) | Free; v2 has a daily query limit without a key; US macro only | **Low value** — FRED is already in the app |
| House Stock Watcher | `https://house-stock-watcher-data.s3-us-west-2.amazonaws.com/data/all_transactions.json` | 403 | XML `AccessDenied` | Blocked from this environment; source is third-party and may be stale | **No** — reject unless a working official/alternative source is verified |

Note on paths tested: the first Wikimedia call omitted `/monthly/` and returned
404; the first BLS call used `UNRATE` (a FRED name) and returned "Invalid
Series"; the retest with the corrected paths worked. The raw first-pass JSON
keeps those original failures so the test is honest.

## 4. Can these improve safe-buy timing?

**No new price-setting evidence came from these probes.** They are news and
catalyst/data signals; none can prove a dollar safe-buy price.

What they can reasonably do, as clearly labelled research guards:

- **SEC full-text search and Google News RSS / Tavily news:** show recent
  filings or dated headlines for a candidate. Use as a *warning panel*, not a
  score input. A recent 8-K or 10-Q warning can say `WAIT - check the filing`.
  News snippets must be verified against the filing and must not set prices.
- **Existing saved event/positioning evidence** (from
  `reports/buyzone_research/worker_news.md`):
  - High days-to-cover top fifth is an avoid signal in 2018-2025
    (large-cap yearly excess -2.82 pp, t = -2.96); 9 of 18 current buy-zone
    rows have days-to-cover > 5.
  - Fresh 10-Q warning: 411 rows in the whole scan, 2 buy-zone rows (UHS, MLI).
  - High-severity 8-K in the last 90 days: 126 rows, 0 buy-zone rows.
  - Analyst-target ceiling is snapshot-only but cuts 14 of 18 buy-zone safe
    prices and puts 8 of 18 prices above the capped price (BBY is one).
  These support a `WAIT`/`NO SAFE BUY` warning, not a higher safe buy.
- **FINRA daily short volume:** could be a crowding warning (high short volume
  ratio), but the saved history has short interest and days-to-cover, not daily
  short volume. **Untested for returns.** Treat as a future caution signal only.
- **ClinicalTrials/openFDA:** relevant only for healthcare/pharma names. Could
  flag trial/regulatory event risk before a buy. **Untested.**
- **Greenhouse jobs/Wikimedia/Kalshi/Polymarket:** too noisy or too indirect for
  a safe-buy price. Keep out of the app unless a specific use case is tested.

No news/sentiment rule can be backtested from the saved data: only 9 cached
news files exist, no historical news archive and no sentiment labels. A
biweekly news refresh will build that archive forward, but it cannot prove a
rule until many months of saved, dated headlines exist.

## 5. Recommended additions to the every-2-weeks refresh

**Add now (low cost, free or already-keyed):**

1. **Google News RSS** for holdings, watchlist and top scan candidates. Free,
   no key, returns up to 100 dated headline items; parse title/link/date/source
   and dedupe. Add to the saved news cache with a timestamp.
2. **SEC EDGAR full-text search** for the current buy-zone and safe-buy names
   (one small query per name or batched by form/date). Use the result links for
   the filing warning panel. Use contact User-Agent and throttle.
3. **Tavily news topic** only, for a small priority list (holdings, watchlist,
   top new candidates), max 1 basic search per name per 14 days, using the
   existing `tools/tavily_budget.py` guard and 24-hour cache. Record credits and
   stop at the monthly cap. Do not use Tavily to fill scoring inputs.

**Add as optional small jobs, clearly labelled untested:**

4. **FINRA Reg SHO** latest completed trading day(s) (fetch the previous 5-10
   trading days around the biweekly run, about 0.5 MB per day). Compute
   `ShortVolume / TotalVolume` and save a small aggregate. Do not block a buy
   until forward-tested.
5. **ClinicalTrials.gov and openFDA** only for tickers in healthcare/pharma
   sectors. Small request count; store study/event dates and titles.
6. **Wikimedia pageviews** only if an article map is built. Skip for now.

**Reject or defer:**

- House Stock Watcher: 403 blocked here; third-party; skip.
- Kalshi and Polymarket: macro/event context only; no direct single-stock
  signal; skip for safe-buy work.
- Greenhouse job boards: token mapping and noise too high; defer unless a
  focused test is done.
- BLS: FRED already supplies macro data; skip as redundant.
- Any paid news/sentiment API not already keyed: do not buy without owner
  approval; the existing keys and free endpoints above cover the first step.

### Key handling for the refresh job

- Read keys only from environment variables or Streamlit secrets. Never echo,
  print, log, write to JSON/report, or put them in a URL.
- SEC requests must send a descriptive `User-Agent` with the contact email
  (`SEC_CONTACT_EMAIL`), never print that email in reports.
- Tavily: read the existing monthly usage file before spending; if exhausted
  (HTTP 432/433 or cap reached), skip quietly and mark the run as skipped.
- Cache every response under `cache/news_*`, `cache/tavily_*`, or the existing
  source cache. Give each source a timeout and let one source fail without
  stopping the others.
- All new sources are **context/warning only** until forward-tested; they must
  not change the frozen score, ranks, buy zone or alerts.

## 6. What remains untested

- Forward returns after news/filing/short-volume warnings: no dated historical
  archive is saved yet.
- Historical point-in-time analyst targets and news sentiment.
- FINRA daily short-volume predictive power (only bi-monthly short interest and
  days-to-cover were tested in `worker_news.md`).
- Whether the blocked House Stock Watcher or another Congress-trade source works
  from the GitHub Actions runner.
- Whether any of these sources should become a proven safe-buy gate; none meets
  the evidence bar yet.
