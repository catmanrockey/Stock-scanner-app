# What the missing delisted names do to the answer

187 member-years are missing from the panel.
The name left the index part-way through the holding year, so there is no
full-year return for it. Each one is a missing data point, and most delistings
are bad news.

167 of the 187 member-years do have a saved price file, so this
is not only a price gap. 20 have none. (A member-year is one name in one
holding year, so a name can appear in two of them.)

| Assumption | Method | Basket a year | Average scored member | Spread | Years beaten |
|---|---|---|---|---|---|
| none | App four-signal mix | 17.8% | 15.1% | +2.7 pts | 8/16 |
| none | Piotroski + shareholder yield + low PEG | 14.8% | 14.2% | +0.5 pts | 10/16 |
| none | Earnings yield + low NOA + FCF/assets | 16.6% | 14.7% | +2.0 pts | 13/16 |
| -30% | App four-signal mix | 17.8% | 13.0% | +4.8 pts | 12/16 |
| -30% | Piotroski + shareholder yield + low PEG | 14.8% | 11.6% | +3.1 pts | 12/16 |
| -30% | Earnings yield + low NOA + FCF/assets | 16.6% | 13.2% | +3.4 pts | 15/16 |
| -100% | App four-signal mix | 17.8% | 9.6% | +8.2 pts | 14/16 |
| -100% | Piotroski + shareholder yield + low PEG | 14.8% | 7.5% | +7.3 pts | 14/16 |
| -100% | Earnings yield + low NOA + FCF/assets | 16.6% | 10.8% | +5.8 pts | 15/16 |

The missing rows are 3% of all member-years, so the spread against
the average scored member depends on what those names did. Nobody should quote
that spread as a fact until the rows are filled. A name is counted in one holding
year only: the year it left.

The gap over the index fund is not affected the same way, because the index return
comes from the published factor file, not from our panel. That gap (about +5.7 points
a year for the four-signal mix) is still an upper bound: the basket can only hold
names that have a price file, so a name that failed and vanished is never bought.

The -30% case is probably too harsh for the whole set. The membership list does
not say why each name left. A takeover usually pays a premium, so the truth sits
between the first row and the middle row; treat the middle row as a range, not a number.

The fix has two parts. First, the builder now drops a row whose price window stops
early, which is why these rows are missing (a part-year return would need a rule
for the stub, and that rule is not written). Second, the names
with no file need one: tools/prefetch_tiingo.py runs on Tiingo, which allows 50
calls an hour and 500 different names a month, so a run saves about 16 to 17 names,
and tools/fetch_delisted.py takes the rest from Yahoo where a ticker still has a
chart. Both save the same file the panel reads.
