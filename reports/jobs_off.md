# Which data jobs are off

Written 2026-12-14. Updated 2026-12-15: the scanner is on again as one weekly
run on Monday, a new weekly job refreshes saved prices for the names used, and
a monthly job runs the 16-test audit over the whole wide list in 12 slices.
This page is the one place to look before turning a job back on.

The reason for most of the off list: the free Tiingo plan counts 500 symbols a
month. That count is used up, so every new Tiingo symbol answers with an error
until the month resets. The yearly price files that are already saved still
work; only new names fail.

A second reason: the weekday scans and the other price feeds spend a free limit
too, and the owner asked to keep those limits until the data work is done.

## Jobs that are OFF

| Job (workflow file) | What it does | Why it is off | How to turn it back on |
|---|---|---|---|
| Backfill prices (`backfill-prices.yml`) | Runs `tools/tiingo_worker.py` every hour and saves one batch of delisted price files | Tiingo monthly symbol limit is used up | Uncomment the `schedule:` lines near the top of the file, or run it by hand from the Actions tab |
| Update Twelve Data prices (`update-twelvedata.yml`) | Fills 150 recent price files a day from the fourth price source | Off since 2026-12-13, to keep the free limit | Uncomment the cron line under `on:` |
| Update prices (`update-prices.yml`) | Refreshes the Yahoo price files for the live names | Off since 2026-12-13, to keep the free limit | Uncomment the cron line under `on:` |
| Update Nasdaq prices (`update-nasdaq.yml`) | Fetches Nasdaq closes, used to check the Yahoo and Tiingo files | Off since 2026-12-13, to keep the free limit | Uncomment the cron line under `on:` |
| Update S&P 500 list (`update-membership.yml`) | Reads the index list from Wikipedia once a week | Off since 2026-12-13, to keep the free limit | Uncomment the cron line under `on:` |
| Refresh research (`refresh_research.yml`) | Re-runs the research reports once a week | Off since 2026-12-13, to keep the free limit | Uncomment the cron line under `on:` |

Every one of these keeps `workflow_dispatch`, so any of them can still be run by
hand from the Actions tab. No job was deleted.

## Jobs that are still ON

| Job (workflow file) | What it does | Why it is safe |
|---|---|---|
| Nightly data check (`data-check.yml`) | Runs `tools/data_check.py` at 03:15 UTC and fails when the report holds a FAIL line | It reads the saved files. It fetches no Tiingo data, so it spends no Tiingo limit |
| Update filings and prices data (`update-data.yml`) | Adds insider filings, short interest and factor months at 06:20 UTC | It runs `refresh_sources.py filings`, `prune` and `stamp` only. No Tiingo step |
| Free S&P 500 price archive (`free-price-archive.yml`) | Fills missing price files from a public GitHub dataset on Sundays | The dataset needs no key and is not Tiingo |
| Weekly Stock Scanner Alerts (`scheduled_scan.yml`) | Runs three Monday scans that cover the whole index once a week, then scores the alerts, records the investor method paper picks, refreshes saved prices for the names used, and saves the files | The scan path reads Yahoo and SEC only. The workflow no longer passes `TIINGO_API_KEY`, so it spends no Tiingo symbol |
| Refresh saved prices for the names you use (`refresh-small-prices.yml`) | Refreshes the saved price rows for the newest scan, holdings and watchlist on Saturdays | The Yahoo spark endpoint needs no key and is not Tiingo. It asks only for a few hundred names |
| Whole Market Deep Scan (`whole_market_scan.yml`) | Runs the 16-test deep audit over every ticker in the wide list in 12 slices on the first Saturday of each month, then merges the parts into `data/whole_market_scan.csv.gz` for the app | It reads Yahoo and SEC only, so it spends no Tiingo symbol. Each slice saves its part every 25 names, so a failed or timed-out slice keeps what it audited |

## The code fix that goes with this

`tools/prefetch_tiingo.py` used to read an error reply as a price table. That
raised an error and killed the run, so every name after the first bad reply was
lost. It also kept asking after the monthly limit was reached, which spent
calls for nothing.

Now it skips a name whose reply is not a price list, and it stops the run at
once when the reply says the monthly symbol limit is reached. The hourly job is
off, so this matters most when the job is turned back on next month.

## When the limit comes back

1. Wait for the next month. Tiingo resets the symbol count on the first day.
2. Run `tools/prefetch_tiingo.py --limit 45` by hand first, and check its last
   line. If it saves files, turn `backfill-prices.yml` back on.
3. The weekly Monday scan stays on: it does not use Tiingo. Only the Tiingo
   backfill waits for the monthly limit to reset.
