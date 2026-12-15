# Update plan: every source, its limit, and when it runs

Written 2026-12-15 by the schedule worker. This page says what updates, how
often, and how close each job comes to the free limit of its source.
`reports/jobs_off.md` says which jobs are on and which are off.

## Rules this plan follows

1. **One writer at a time.** Every workflow that commits to `main` uses the
   same concurrency group, `repo-write`, with `cancel-in-progress: false`. A
   second job waits in line. It does not push over the first one.
2. **No two jobs start in the same slot.** Times are UTC. GitHub can start a
   cron a few minutes late, so the plan leaves gaps between jobs, and the write
   group handles the rare case where a slow job runs into the next one.
3. **Free limits keep a margin.** The Tiingo job stops at 480 symbols a month (vendor
   limit: 500). Twelve Data asks for 150 calls on a run day (limit: 800 a day,
   8 a minute). The SEC jobs stay under 10 requests a second.
4. **Unknown limits are treated as tight.** Yahoo/yfinance and the Nasdaq page
   publish no quota. They run once a week or once a month, not every hour.
5. **Jobs that spend no limited quota still run.** Database checks, the free
   price archive and the S&P 500 list update on their own regular schedule.

## The schedule (all times UTC)

| When (UTC) | Job (workflow file) | How often | Source it reads | Timeout |
|---|---|---|---|---|
| Daily 03:15 | Nightly data check (`data-check.yml`) | Every day | Saved files only (page check blocks the network) | 25 min |
| Daily 06:20 | Update filings and prices data (`update-data.yml`) | Every day | SEC insider ZIPs, FINRA short interest, Ken French factors | 80 min |
| Mon, Wed, Fri 08:00 | Update Twelve Data prices (`update-twelvedata.yml`) | 3 days a week | Twelve Data, 150 names a run | 40 min |
| Mon 14:30, 17:00, 19:30 | Weekly Stock Scanner Alerts (`scheduled_scan.yml`) | Mondays, 3 slices | Yahoo + SEC through the scan path | 55 min each |
| Wed 22:30 | Update prices (`update-prices.yml`) | Weekly | Yahoo/yfinance, about 1,472 saved daily files | 50 min |
| Sat 04:00 | Refresh research (`refresh_research.yml`) | Weekly | SEC XBRL frames + saved files | 120 min |
| First Sat 07:00 | Whole Market Deep Scan (`whole_market_scan.yml`) | Monthly | Yahoo + SEC, 6,609 names in 12 slices | 120 min a slice + 20 min merge |
| First Wed 02:00 | Update Nasdaq prices (`update-nasdaq.yml`) | Monthly | Nasdaq, all saved Nasdaq files | 45 min |
| Days 1-10, 05:05 | Backfill prices (`backfill-prices.yml`) | Each month, 10 days | Tiingo, one batch of 48 symbols a day | 20 min |
| First Fri 23:00 | Refresh wide screen prices (`refresh-wide-prices.yml`, new) | Monthly | Yahoo spark (6,609 tickers) + SEC frames | 30 min |
| Sun 04:10 | Free S&P 500 price archive (`free-price-archive.yml`) | Weekly | Public GitHub dataset | 30 min |
| Sun 05:40 | Refresh saved prices for the names you use (`refresh-small-prices.yml`) | Weekly | Yahoo spark, a few hundred names | 20 min |
| Sun 09:00 | Update S&P 500 list (`update-membership.yml`) | Weekly | Wikipedia + SEC ticker map | 20 min |

### How the week lines up

- **Every day:** 03:15 data check (ends by 03:40 at the latest), 06:20 data job
  (usually a few minutes). Monday, Wednesday and Friday the Twelve Data job
  starts at 08:00, after the daily data job's worst-case end (07:40).
- **Monday:** 08:00 Twelve Data, then the three scan slices at 14:30, 17:00 and
  19:30. Each scan has about two hours before the next.
- **Wednesday:** 02:00 Nasdaq on the first Wednesday only, 03:15 data check,
  08:00 Twelve Data, 22:30 the weekly price refresh. No two share an hour.
- **First Friday:** 23:00 wide screen refresh. It finishes in the night, hours
  before the whole-market scan on the first Saturday at 07:00.
- **Saturday:** 03:15 data check, 04:00 research rebuild (ends by 06:00 at the
  latest), 06:20 daily data job, then 07:00 the whole-market scan on the first
  Saturday only.
- **Sunday:** 03:15 data check, 04:10 free archive (ends by 04:40), 05:40 small
  price refresh (ends by 06:00), 06:20 daily data job (ends by 07:40 at the
  latest), 09:00 S&P 500 list.
- **Days 1-10:** 05:05 Tiingo backfill (a batch of 48 takes about 2-5 minutes,
  worst case 05:25), before the 06:20 daily job.

When a job does run long, `repo-write` makes the next job wait; the next job
does not start a second writer.

## Sources and limits

| Source | What it gives | Job(s) | Limit used | Spend per run | Headroom | Reset rule |
|---|---|---|---|---|---|---|
| SEC EDGAR (companyfacts, submissions, XBRL frames, insider ZIPs) | Filings, yearly and quarterly facts, insider trades | `scheduled_scan`, `whole_market_scan`, `refresh_research`, `update-data` | Fair access: max 10 requests a second, with a User-Agent that names a contact | `sec_get` paces calls; a chain job runs one SEC job at a time | Well under 10/s | No monthly cap |
| FINRA short interest | Shares sold short twice a month | `update-data` | Public files, two new files a month | One check a day; a file downloads only when it is new | None | Files appear on the 15th and the last business day |
| Ken French Data Library | Fama-French factors | `update-data` | Public CSV ZIPs, monthly update | One small download a day | None | Monthly |
| Wikipedia | S&P 500 list | `update-membership` | Public page; no quota published | One page read a week | None | Weekly is enough |
| GitHub public dataset `Johnbrick123/sp500-data` | S&P 500 daily prices since 1968 | `free-price-archive` | No key. GitHub API: 60 calls an hour without a token | 1 release call + 4 file downloads a week | 59 calls an hour | New release when the owner publishes |
| Yahoo Finance / yfinance (history, quotes, spark endpoint) | Live quotes, 3-year history, wide-screen closes | `scheduled_scan`, `update-prices`, `refresh-small-prices`, `whole_market_scan`, `refresh-wide-prices`; on demand in the app | No published quota. Treated as unknown and kept low | Weekly: one 1,472-file refresh, one few-hundred-name refresh; Monday: 3 scan slices; monthly: 6,609-name deep scan and 331 spark calls | One heavy job a week, not daily | None |
| Nasdaq quote page | 15 years of daily closes, a cross-check source | `update-nasdaq` | No key. The script waits 1 second between calls and stops after 3 refusals | All saved Nasdaq files once a month (about 10-15 minutes) | 1 second a request | None |
| Tiingo Starter | Delisted-name daily prices | `backfill-prices` | **500 unique symbols a month, 50 requests an hour, 1,000 a day, 1 GB a month** ([Tiingo limits](https://www.tiingo.com/llms-full.txt), [pricing](https://www.tiingo.com/about/pricing)) | 48 symbols a run, once a day for days 1-10 = **480 a month** | 20 symbols a month, 2 requests an hour | Hourly; daily at midnight EST; symbols and bandwidth on the 1st at midnight EST |
| Twelve Data Basic | Recent daily closes, a cross-check table | `update-twelvedata` | **8 credits a minute, 800 credits a day** ([pricing](https://twelvedata.com/pricing), [trial details](https://support.twelvedata.com/en/articles/5335783-trial)) | 150 calls a run, Mon/Wed/Fri = 150 of 800 a day | 650 calls a day; the script waits 8 seconds a call | Daily at midnight UTC |
| Alpha Vantage | Optional single-lookup estimate source | App only, on demand | Free plan: 25 requests a day (reported, not used by any job) | Only when the owner enters a key and uses the lookup | None | Daily |
| Tavily | Missing-data web research in one lookup | App only, on demand | Free plan: **1,000 credits a month** ([pricing](https://www.tavily.com/pricing), [FAQ](https://docs.tavily.com/faq/faq)) | Only when the owner presses the lookup; answers are cached 24 hours | Budget guard in `tools/tavily_budget.py` | **First day of each month**, whatever the signup date |
| Finnhub | Optional estimate source | App only, on demand | Free plan: 60 calls a minute (reported) | Only when a key is set and the lookup runs | None | Per minute |
| FMP | Optional estimate source | App only, on demand | Free plan: unknown — kept conservative, no job | Only when a key is set and the lookup runs | None | Unknown |
| FRED, US Treasury, World Bank | Macro inputs shown at the top of the app | App only, on page load | No key; no quota published | Small CSV/JSON reads when a page loads | None | Per source |

Licence notes: the Tiingo Starter and Twelve Data Basic plans are for personal
or internal use only. The Twelve Data files are a check table and are not shown
as a displayed price to other users. Keep that rule if a public view is added.

## What changed on 2026-12-15

- **Turned ON, with a steady schedule:** `backfill-prices` (days 1-10 at 05:05),
  `update-twelvedata` (Mon/Wed/Fri 08:00), `update-prices` (Wed 22:30 weekly),
  `update-nasdaq` (first Wednesday 02:00), `update-membership` (Sun 09:00),
  `refresh_research` (Sat 04:00). All six keep `workflow_dispatch`.
- **New:** `refresh-wide-prices.yml` runs on the first Friday at 23:00 UTC and
  once by hand. It fetches all wide prices with the free Yahoo spark endpoint
  and rebuilds `data/wide_screen.csv`, then commits the summary, the screen and
  the two reports.
- **Moved:** `refresh-small-prices` from Saturday 06:20 to Sunday 05:40. Its old
  slot shared the exact minute with the daily `update-data` job at 06:20.
- **Changed command:** `update-nasdaq` now runs `tools/fetch_nasdaq.py refresh`
  so the saved files pick up splits and corrections, not only new members.
- **Not changed:** `whole_market_scan.yml`, `data-check.yml`, `scheduled_scan.yml`
  and `free-price-archive.yml` keep their times. `whole_market_scan.yml` also has
  a push trigger on its own file, so editing it would start an extra full scan.
- **Missing-name retry:** `WHOLE_MARKET_MISSING=1 python android_scanner_app.py
  --whole-market` audits only the names with no saved row and writes each filled
  row into the slice part that owns its ticker, so a later full scan replaces it
  in place. `tools/whole_market.py --missing` lists the gaps. On 2026-12-15 this
  retry raised coverage from 6,494 to 6,496 of 6,609 names: AEAE was added and
  NA (Nano Labs) returned, after a reader fix that had treated the ticker "NA"
  as a missing value. The 113 still missing gave no quote (mostly foreign OTC
  tickers) or are partnerships the scan skips.

## Tavily: ready when the credits come back

- Tavily is **not** on a cron. The app calls it only from the Instant
  Single-Stock Lookup when a key and missing inputs are present, and it keeps
  each answer in `cache/tavily_<id>.json` for 24 hours, so a repeat lookup
  spends no credit.
- The free plan has 1,000 credits a month and they reset on the **first day of
  the month**, whatever the signup date. When the credits are gone, requests
  stop until the reset; nothing bills the owner on the free plan.
- `tools/tavily_budget.py` is in place and the app uses it in the lookup: it
  records only the credits Tavily reports, shows "Tavily monthly budget: ..."
  with the reset date, pauses when the month is full, and resumes on the 1st
  with no code change. `reports/tavily_budget.md` holds the plan and the tests.
- December 2026 is marked used up in `data/tavily_usage.json` (950 of 950 used),
  so the app skips Tavily requests until 2027-01-01 (UTC). On that day the month
  key changes, the count starts at 0, and the first lookup works again.
- To be ready on the 1st: keep the `TAVILY_API_KEY` secret in Streamlit Cloud
  (it is not needed in any GitHub job), leave the daily cache in place, and
  confirm the first lookup of the month shows the credits used and the
  remaining count.

## Other shared limits

- **GitHub Actions minutes.** The Free plan gives 2,000 minutes a month for a
  private repository (public repositories are free). We could not confirm from
  this workspace whether the repository is public or private. The heavy jobs
  are therefore weekly or monthly, not daily: the monthly whole-market scan (12
  slices) is the largest one. Check the Actions usage page after the first month
  of this schedule; if minutes run short, lower the whole-market slice count or
  turn the weekly weekly price refresh off by hand first.
- **GitHub API without a token.** 60 requests an hour. Only `free-price-archive`
  calls it, once a week.

## Follow-ups that need a tool change (not done by this worker)

1. FIXED 2026-12-15: `tools/fetch_twelvedata.py refresh` now takes missing
   names first, then the oldest saved files first, and the workflow runs it as
   `refresh 150`. Each run fills gaps, then rotates the table.
2. FIXED 2026-12-15: `tools/build_panel.py` reads `SEC_CONTACT_EMAIL` for its
   SEC User-Agent, and `refresh_research.yml` passes the secret to the rebuild.
3. `tools/fetch_nasdaq.py` with `refresh` and a limit would also take the first
   N names, not a rotation. The workflow calls it with no limit, so every saved
   file is refreshed each month.
4. Once the Tiingo queue is empty, the monthly job prints "all done" and spends
   nothing. That is expected; no setting needs to change.

## Sources checked

- Tiingo plan limits and reset rules: https://www.tiingo.com/llms-full.txt and
  https://www.tiingo.com/about/pricing (checked 2026-12-15).
- Twelve Data plan limits: https://twelvedata.com/pricing and
  https://support.twelvedata.com/en/articles/5335783-trial (checked 2026-12-15).
- Tavily credits and reset: https://www.tavily.com/pricing and
  https://docs.tavily.com/faq/faq (checked 2026-12-15).
- Alpha Vantage and Finnhub free limits: public comparison dated 2026-12-03;
  marked as reported, and no scheduled job uses either.
- SEC fair access: SEC developer guidance, max 10 requests a second with a
  contact User-Agent.
