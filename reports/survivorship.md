# What the missing delisted names do to the answer

467 member-years belong to a name that left the index and has no
price file. Each one is a missing data point, and most delistings are bad news.

| Assumption | Method | Basket a year | Average member | Spread | Years beaten |
|---|---|---|---|---|---|
| none | App four-signal mix | 20.5% | 16.0% | +4.5 pts | 10/16 |
| none | Piotroski + shareholder yield + low PEG | 17.7% | 13.0% | +4.7 pts | 12/15 |
| none | Earnings yield + low NOA + FCF/assets | 18.8% | 15.5% | +3.4 pts | 13/16 |
| -30% | App four-signal mix | 20.5% | 11.7% | +8.8 pts | 14/16 |
| -30% | Piotroski + shareholder yield + low PEG | 17.7% | 9.0% | +8.7 pts | 13/15 |
| -30% | Earnings yield + low NOA + FCF/assets | 18.8% | 11.2% | +7.6 pts | 15/16 |
| -100% | App four-signal mix | 20.5% | 4.9% | +15.6 pts | 16/16 |
| -100% | Piotroski + shareholder yield + low PEG | 17.7% | 2.4% | +15.3 pts | 15/15 |
| -100% | Earnings yield + low NOA + FCF/assets | 18.8% | 4.4% | +14.4 pts | 16/16 |

The missing rows are 9% of all member-years, so the spread against
the average member depends heavily on what those names did. Nobody should quote
that spread as a fact until the rows are filled.

The gap over the index fund is not affected the same way, because the index return
comes from the published factor file, not from our panel. That gap (about +6 points
a year for the four-signal mix) is still an upper bound: the basket can only hold
names that have a price file, so a name that failed and vanished is never bought.

The -30% case is too harsh for the whole set. Most index removals are acquisitions,
which paid a premium. The truth sits between the first row and the middle row.

The fix is real prices. tools/prefetch_tiingo.py fills about 45 names an hour from
Tiingo, and tools/fetch_delisted.py takes the rest from Yahoo where a ticker still
has a chart. Both save the same file the panel reads. The hourly GitHub job
`backfill-prices.yml` runs the Tiingo fill with no laptop open.
