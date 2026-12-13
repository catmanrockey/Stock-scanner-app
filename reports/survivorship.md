# What the missing delisted names do to the answer

205 member-years are missing from the panel.
The name left the index part-way through the holding year, so there is no
full-year return for it. Each one is a missing data point, and most delistings
are bad news.

183 of the 205 names do have a saved price file, so this is not
only a price gap. 22 have none.

| Assumption | Method | Basket a year | Average scored member | Spread | Years beaten |
|---|---|---|---|---|---|
| none | App four-signal mix | 19.8% | 15.8% | +4.0 pts | 10/16 |
| none | Piotroski + shareholder yield + low PEG | 17.1% | 12.7% | +4.4 pts | 12/15 |
| none | Earnings yield + low NOA + FCF/assets | 18.3% | 15.3% | +3.0 pts | 12/16 |
| -30% | App four-signal mix | 19.8% | 12.7% | +7.2 pts | 14/16 |
| -30% | Piotroski + shareholder yield + low PEG | 17.1% | 9.4% | +7.7 pts | 13/15 |
| -30% | Earnings yield + low NOA + FCF/assets | 18.3% | 13.1% | +5.3 pts | 15/16 |
| -100% | App four-signal mix | 19.8% | 7.7% | +12.2 pts | 15/16 |
| -100% | Piotroski + shareholder yield + low PEG | 17.1% | 3.7% | +13.4 pts | 15/15 |
| -100% | Earnings yield + low NOA + FCF/assets | 18.3% | 9.4% | +8.9 pts | 16/16 |

The missing rows are 4% of all member-years, so the spread against
the average scored member depends on what those names did. Nobody should quote
that spread as a fact until the rows are filled. A name is counted in one holding
year only: the year it left.

The gap over the index fund is not affected the same way, because the index return
comes from the published factor file, not from our panel. That gap (about +6 points
a year for the four-signal mix) is still an upper bound: the basket can only hold
names that have a price file, so a name that failed and vanished is never bought.

The -30% case is too harsh for the whole set. Most index removals are acquisitions,
which paid a premium. The truth sits between the first row and the middle row.

The fix has two parts. First, tools/build_panel.py now skips a price window that
is more than 20 days short (31 rows, 0.66%), so a short window is never read as a
year in either direction. Those years stay out of the sample until a full-window
price exists. Second, the names
with no file need one: tools/prefetch_tiingo.py fills about 45 names an hour from
Tiingo (about 50 calls an hour, 500 different names a month), and
tools/fetch_delisted.py takes the rest from Yahoo where a ticker still has a
chart. Both save the same file the panel reads.
