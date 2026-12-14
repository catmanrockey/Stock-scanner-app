# What the missing delisted names do to the answer

277 member-years are missing from the panel.
The name left the index part-way through the holding year, so there is no
full-year return for it. Each one is a missing data point, and most delistings
are bad news.

252 of the 277 member-years do have a saved price file, so this
is not only a price gap. 25 have none. (A member-year is one name in one
holding year, so a name can appear in two of them.)

| Assumption | Method | Basket a year | Average scored member | Spread | Years beaten |
|---|---|---|---|---|---|
| none | App four-signal mix | 17.7% | 15.2% | +2.5 pts | 8/16 |
| none | Piotroski + shareholder yield + low PEG | 15.4% | 14.1% | +1.3 pts | 11/16 |
| none | Earnings yield + low NOA + FCF/assets | 17.2% | 14.8% | +2.3 pts | 13/16 |
| -30% | App four-signal mix | 17.7% | 12.3% | +5.4 pts | 13/16 |
| -30% | Piotroski + shareholder yield + low PEG | 15.4% | 10.6% | +4.8 pts | 14/16 |
| -30% | Earnings yield + low NOA + FCF/assets | 17.2% | 12.8% | +4.3 pts | 15/16 |
| -100% | App four-signal mix | 17.7% | 7.7% | +10.0 pts | 14/16 |
| -100% | Piotroski + shareholder yield + low PEG | 15.4% | 5.0% | +10.4 pts | 14/16 |
| -100% | Earnings yield + low NOA + FCF/assets | 17.2% | 9.6% | +7.6 pts | 16/16 |

The missing rows are 4% of all member-years, so the spread against
the average scored member depends on what those names did. Nobody should quote
that spread as a fact until the rows are filled. A name is counted in one holding
year only: the year it left.

The gap over the index fund is not affected the same way, because the index return
comes from the published factor file, not from our panel. That gap (+3.6 points a year for the four-signal mix, from reports/factor_lab.md) is still an upper bound: the basket can only hold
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
