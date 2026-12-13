# What the missing delisted names do to the answer

421 member-years that could have been scored belong to a name that
left the index and has no
price file. Each one is a missing data point, and most delistings are bad news.

| Assumption | Method | Basket a year | Average member | Spread | Years beaten |
|---|---|---|---|---|---|
| none | App four-signal mix | 19.8% | 15.8% | +4.0 pts | 10/16 |
| none | Piotroski + shareholder yield + low PEG | 17.1% | 12.7% | +4.4 pts | 12/15 |
| none | Earnings yield + low NOA + FCF/assets | 18.3% | 15.3% | +3.0 pts | 12/16 |
| -30% | App four-signal mix | 19.8% | 12.0% | +7.8 pts | 14/16 |
| -30% | Piotroski + shareholder yield + low PEG | 17.1% | 9.3% | +7.8 pts | 13/15 |
| -30% | Earnings yield + low NOA + FCF/assets | 18.3% | 11.6% | +6.7 pts | 15/16 |
| -100% | App four-signal mix | 19.8% | 6.1% | +13.7 pts | 16/16 |
| -100% | Piotroski + shareholder yield + low PEG | 17.1% | 3.5% | +13.5 pts | 15/15 |
| -100% | Earnings yield + low NOA + FCF/assets | 18.3% | 5.7% | +12.6 pts | 16/16 |

The missing rows are 8% of all member-years, so the spread against
the average member depends heavily on what those names did. Nobody should quote
that spread as a fact until the rows are filled.

The gap over the index fund is not affected the same way, because the index return
comes from the published factor file, not from our panel. That gap (about +6 points
a year for the four-signal mix) is still an upper bound: the basket can only hold
names that have a price file, so a name that failed and vanished is never bought.

The -30% case is too harsh for the whole set. Most index removals are acquisitions,
which paid a premium. The truth sits between the first row and the middle row.

The fix is real prices. tools/prefetch_tiingo.py asks for about 45 names an hour,
the free Tiingo limit of about 50 calls; many of those names return nothing, and
the free plan stops at 500 different names a month. tools/fetch_delisted.py takes
the rest from Yahoo where a ticker still has a chart. Both save the same file the
panel reads.

The GitHub job `backfill-prices.yml` can run the Tiingo fill with no laptop open.
Every timed job is off at the moment, so start it by hand in the Actions tab.
