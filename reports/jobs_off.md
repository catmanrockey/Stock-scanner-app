# Which data jobs are off

Written 2026-12-14. This page is the one place to look before turning a job back
on.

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
| Weekday Stock Scanner Alerts (`scheduled_scan.yml`) | Runs three weekday scans of the index and sends the alerts | Off since 2026-12-13. It also passes `TIINGO_API_KEY` to the app, so it spends Tiingo symbols | Uncomment the three cron lines under `on:` |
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
3. Leave the weekday scans off until the price gap is closed. They need the
   price files, not the other way round.
