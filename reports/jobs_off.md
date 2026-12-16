# Which data jobs are on, and which are off

Written 2026-12-14. Updated 2026-12-15: the weekday price jobs are back on, each
with a steady schedule that stays inside its free limit. This page says what is
on and why it is safe. `reports/update_plan.md` holds the full source limits,
the UTC timetable and the collision checks.

## Jobs that are OFF

None. Every job has a regular schedule and stays inside its source's free limit.

The old reason for the off list was the free Tiingo plan: 500 different symbols
a month, and that count was used up. Tiingo resets it on the first day of each
month at midnight EST, so `backfill-prices.yml` runs on days 1-10 at 05:05 UTC
and takes one batch of 48 symbols a day: 480 symbols a month against the vendor
cap of 500. The worker stops by itself at 480 or on a 429 from Tiingo.

## Jobs that are ON

| Job (workflow file) | When (UTC) | What it does | Limit and headroom |
|---|---|---|---|
| Nightly data check (`data-check.yml`) | Daily 03:15 | Runs `tools/data_check.py` and fails when the report holds a FAIL line | Reads saved files; the page check blocks the network. Spends no data-source quota |
| Update filings and prices data (`update-data.yml`) | Daily 06:20 | Adds new SEC insider ZIPs, FINRA short interest and Ken French factor months, prunes old cache, stamps the time | Public files, no key. The runs wait 0.3-0.5 s between calls |
| Update Twelve Data prices (`update-twelvedata.yml`) | Mon, Wed, Fri 08:00 | Refreshes 150 saved S&P 500 names with recent closes from a fourth source: names with no `td` file first, then the oldest saved files | 150 calls of the 800 a day free plan, with 8 seconds between calls (under 8 a minute). Is not used by Tiingo |
| Weekly Stock Scanner Alerts (`scheduled_scan.yml`) | Mon 14:30, 17:00, 19:30 | Runs three S&P 500 + mid + small-cap scans that cover the list once a week, sends alerts, records the investor method paper picks, scores alerts, refreshes saved prices for the names used, saves the files | Reads Yahoo and SEC only. Spends no Tiingo symbol |
| Update prices (`update-prices.yml`) | Wed 22:30 | Refreshes the saved Yahoo daily price files (about 1,472 names) after the US close | yfinance publishes no quota. Weekly, not daily, to keep the free endpoint at peace |
| Refresh research (`refresh_research.yml`) | Sat 04:00 | Rebuilds the panels, the research reports, the record and the figure file, then runs the data check | Reads saved files and the local HF facts layer for the S&P 500 (no SEC frames); the S&P 400 builder keeps its existing SEC frames path. No key, no paid quota. Re-checks the frozen results, no new weight hunt |
| Whole Market Deep Scan (`whole_market_scan.yml`) | First Saturday 07:00 | Runs the 16-test deep audit over every ticker in the wide list (6,609 names) in 12 slices, then merges the parts into `data/whole_market_scan.csv.gz` for the app. A retry mode (`WHOLE_MARKET_MISSING=1`) audits only the names with no saved row | Reads Yahoo and SEC only. Each slice saves its part every 25 names. Not edited on 2026-12-15: its push trigger would start an extra scan |
| Update Nasdaq prices (`update-nasdaq.yml`) | First Wednesday 02:00 | Refreshes the saved Nasdaq files (a cross-check source) | No key. Waits 1 second a call and stops after 3 refusals |
| Backfill prices (`backfill-prices.yml`) | Days 1-10, 05:05 | Fetches one batch of 48 delisted-name price files a day from Tiingo | 50 an hour, 1,000 a day, 500 symbols a month. This job: 48 a day, 480 a month, tracked in `cache/tiingo_calls_<month>.json` |
| Refresh wide screen prices (`refresh-wide-prices.yml`) | First Friday 23:00 | Fetches saved prices for every ticker in the wide list (free Yahoo spark), rebuilds the wide screen, commits the summary, the screen and the two reports | No key. One run a month, a few minutes |
| Free S&P 500 price archive (`free-price-archive.yml`) | Sun 04:10 | Fills missing S&P 500 price files from a public GitHub dataset and cross-checks the saved files | No key, not Tiingo |
| Refresh saved prices for the names you use (`refresh-small-prices.yml`) | Sun 05:40 | Refreshes the saved price rows for the newest scan, holdings and watchlist names | No key. Moved from Saturday 06:20, which was the exact minute of the daily `update-data` job |
| Update S&P 500 list (`update-membership.yml`) | Sun 09:00 | Reads the S&P 500 list and the SEC ticker map, closes rows of companies that left | Wikipedia + SEC ticker map. No key, no paid quota |

Every job keeps `workflow_dispatch`, so any of them can still be run by hand
from the Actions tab. No job was deleted. Every job that writes to `main` uses
the same concurrency group, `repo-write`, so two jobs queue instead of pushing
over each other.

## When the Tiingo limit comes back

The old hand steps were: wait for the next month, run
`tools/prefetch_tiingo.py --limit 45`, then turn the hourly job back on. The
schedule now does this on its own: days 1-10 at 05:05 UTC, one batch of 48 a day.
If the owner wants it faster, run `tools/prefetch_tiingo.py --limit 45` by hand
on a day in that window; it uses the same counters as the worker, so the two
cannot spend past the cap together.

## Fixed on 2026-12-15

- `tools/fetch_twelvedata.py refresh` now takes names with no `td` file first,
  then the oldest saved files first, so each run fills gaps and then rotates
  through the table.
- `tools/build_panel.py` reads `SEC_CONTACT_EMAIL` for its SEC User-Agent, and
  `refresh_research.yml` passes the secret to the rebuild.

## Not fixed here (needs a tool change)

- `tools/fetch_nasdaq.py` in `refresh` mode with a limit would take the first N
  saved names. The workflow runs it with no limit, so all saved files refresh.
