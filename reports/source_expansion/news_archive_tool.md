# News/event archive refresh tool

Date: 2026-12-29. New files only; no existing app, workflow, report or frozen
rule was edited. Nothing was committed. No key value was printed or saved.

## Files

- `tools/fetch_news_archive.py` — new refresh tool.
- `scratch/src_news_build/news_sample.csv.gz` — small Google News live test
  (3 tickers, 30 rows, about 6 KB).
- `scratch/src_news_build/news_sec_sample.csv.gz` — live test with Google News
  plus one optional SEC full-text query.
- `scratch/src_news_build/news_tavily_sample.csv.gz` — live test with one
  explicit Tavily basic search.
- `scratch/src_news_build/step_config.json` — ready-to-paste step config.
- No final `data/news_archive.csv.gz` was created yet. The first
  `--refresh` run will create it.

## Archive schema

Gzip CSV with 7 columns:

| Column | Meaning |
|---|---|
| `ticker` | Normalised ticker (uppercase, `.` changed to `-`) |
| `published` | Publication date `YYYY-MM-DD` in UTC; undated items are dropped |
| `headline` | Cleaned headline/title, max 300 characters |
| `source` | Feed source name (for example CNBC or SEC EDGAR) |
| `url` | Public link to the story or filing |
| `fetched_utc` | When this tool read the source, UTC ISO time |
| `source_type` | `Google News RSS`, `SEC EDGAR full-text`, or `Tavily news` |

Rows are deduped by ticker+URL and by ticker+date+headline. Old rows older than
`--days` (default 180) are dropped, and the archive is capped at 60,000 rows
(default). Writes use a temporary `.part` file and atomic replace.

## What the tool does

### Primary: Google News RSS (free, no key)

- One RSS search per ticker:
  `https://news.google.com/rss/search?q="TICKER" stock&hl=en-US&gl=US&ceid=US:en`.
- Parses title, link, `pubDate` and source; strips the trailing ` - Source`
  suffix from the headline; drops undated items, old items and bad links.
- Sequential requests with `--delay 0.25` seconds, 20 second timeout, and at
  most 2 retries on HTTP 429/5xx or connection errors. A failed ticker is
  skipped and listed in the summary.
- Ticker universe: holdings (`MY_HOLDINGS_JSON`), watchlist
  (`MY_WATCHLIST_JSON`), whole-market `IN BUY ZONE` names, newest saved scan
  `IN BUY ZONE` names, then the newest saved scan names by Rank. Default cap is
  60 tickers (`--limit`). `--tickers` overrides the universe.

### Optional: SEC EDGAR full-text search

- Default off (`--sec-limit 0`). With `--sec-limit N`, it checks the first N
  tickers with one light query per ticker for risk keywords
  (`going concern`, `material weakness`, `restatement`, `impairment`), using
  the saved ticker-to-CIK map and SEC User-Agent with `SEC_CONTACT_EMAIL`.
- Saves filing links and dates as `SEC EDGAR full-text` rows. It does not
  download or analyse full filing text. Live test on BBY returned one valid
  filing row.

### Optional: Tavily news

- Default off (`--tavily-calls 0`). With a positive cap, it reads
  `TAVILY_API_KEY` from the environment only, checks `tools/tavily_budget.py`
  before each basic search, records reported credits if present, and marks the
  budget exhausted on HTTP 432/433. It never prints or saves the key.
- Live test with `--tavily-calls 1` made one search and added 7 dated BBY rows.
  That test did not add a usage count to `data/tavily_usage.json` because the
  reply did not carry a credit count; check the budget file after any Tavily
  run.

## CLI

```bash
python tools/fetch_news_archive.py --check
python tools/fetch_news_archive.py --dry-run
python tools/fetch_news_archive.py --refresh
python tools/fetch_news_archive.py --refresh --tickers BBY,HRB,PRDO
python tools/fetch_news_archive.py --refresh --limit 60 --days 180
python tools/fetch_news_archive.py --refresh --sec-limit 3
python tools/fetch_news_archive.py --refresh --tavily-calls 5
```

Other flags: `--out PATH`, `--per-ticker N`, `--max-rows N`, `--delay SEC`,
`--sec-keywords "a,b"`.

## Test results

- `python -m py_compile tools/fetch_news_archive.py` — passed.
- `python tools/fetch_news_archive.py --check` — passed: RSS parse, date
  filter, dedupe, merge, ticker normalisation, SEC response shape.
- `--dry-run --limit 10` — listed BBY, HRB, EZPW, ADBE, LOPE, MCY, PRDO, FCFS,
  UNH, ACN.
- Live Google News test with `--tickers BBY,HRB,PRDO --per-ticker 10`:
  asked 3, answered 3, 30 rows, 0 errors. A second run with the same tickers
  kept the archive at 30 rows (dedupe worked).
- Live optional SEC test with `--tickers BBY --sec-limit 1`: 90 Google rows
  plus 1 SEC row, 0 errors.
- Live optional Tavily test with `--tickers BBY --tavily-calls 1`: 1 call,
  7 rows, no key printed.

## Runtime estimate

For 60 tickers sequentially: about 60 × (0.3-0.8 s request + 0.25 s delay) =
35-65 seconds normally; add a few minutes if many retries. SEC adds about 1-2
seconds per ticker; Tavily adds about 1-2 seconds per call. The suggested step
timeout is 600-900 seconds.

## Step config for `data/biweekly_refresh_steps.json`

This file is owned by the refresh-build worker, so it was not edited here. Add:

```json
[
  {
    "id": "news_archive",
    "source": "Google News RSS (optional SEC full-text and Tavily)",
    "phase": "data",
    "script": "tools/fetch_news_archive.py",
    "args": ["--refresh", "--limit", "60", "--days", "180",
             "--sec-limit", "0", "--tavily-calls", "0"],
    "timeout": 900,
    "optional": true
  }
]
```

The workflow already passes `TAVILY_API_KEY`, `SEC_CONTACT_EMAIL`,
`MY_HOLDINGS_JSON`, and `MY_WATCHLIST_JSON` to the data job. Enable
`--sec-limit 3` or `--tavily-calls 5` later only after checking cost and value;
Tavily credits are limited to about 950 a month in the budget helper.

## App integration note

The app currently shows live Yahoo headlines from `tools/news_links.py` and does
not read this archive. Recommended next step: show archive rows as a labelled
research/news-history panel (not scoring input) and forward-test them. A
headline is not a fact about the company and must not change the frozen score,
rank, buy zone, or alerts.

## Limitations

- Google News RSS titles can include promotional or syndicated pages (Yahoo
  Finance quote pages, old articles); the archive keeps headlines only, not
  article text or sentiment.
- Google News links are redirect URLs. No article body is saved.
- Public endpoints can block or rate-limit the GitHub runner; the tool skips
  failures and keeps old rows.
- SEC full-text search returns filing metadata/links, not a parsed risk score;
  its query syntax may need adjustment if SEC changes the endpoint.
- Tavily usage may not be reported in every reply, so the budget file can
  undercount.
- Backtesting needs a forward archive built over time; this tool does not
  create historical news before the first run.
