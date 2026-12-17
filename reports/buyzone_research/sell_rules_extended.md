# Extended sell rules on the frozen mix

Run 2026-12-17 01:04. Research only. No frozen signal, weight, score, rank, buy-zone test, app file, panel or existing report was changed.

Files:
- `scratch/buyzone_sell_tests.py`
- `reports/buyzone_research/sell_rules_extended.md`

## Method

The buy rule and trade construction are copied from `tools/sell_rules.py` and reuse its functions. The buy rule is the frozen four-signal mix (book/market, gross profit/assets, accruals, Ohlson O), equal weight, pooled ranks. Each July the best fifth of the panel is bought at the first July close and held for up to one year. Only company-years with a complete 12-month panel return are used. The large-panel sample matches the saved sell-rule report (777 trades).

Rules are checked only on the last close of each full month after entry. The entry month is not checked. A stop is a monthly-close rule, so a stock that gaps down through a stop is sold at the gapped close, not at the stop price. A price file that ends early means the company left the index; the trade ends at the last saved price, which is how a real loss shows up. An early exit holds cash at 0% for the rest of the year, so **the 'return a year' column for an early-exit rule is not an annual rate**: compare it with hold at the same exposure, not with a bank account.

Partial trim definition: sell half at the first month-end close after the entry month at or above +25% from entry; the sold half earns 0% cash. The remaining half is held to 12 months or the last saved price. In the stop variant, a fixed -20% stop from entry applies to the whole position before the trim and to the remaining half after the trim, checked at the same monthly closes. Event counts for the trim variants can overlap: a trade can have both a trim and a later stop on the remainder.

## Summary of findings

The extended results confirm the existing liquidity result. None of the fixed stops, trailing stops or profit targets beats holding the same trades for 12 months on any of the three panels. The closest fixed stop is the widest one (-30%), and the damage grows as the stop gets tighter. Profit targets cut winners short. The partial trim at +25% is a partial profit-taking rule, not a stop; it also lowers the average return versus hold because the sold half misses further gains.

The worst-trade column shows the tradeoff: tight stops cut the large-panel worst trade from -63% to -35%, but at the cost of a lower return and many more exits. Mid and small caps show the same pattern; the worst hold trades there are -79% and -90%, and even the broad -30% stop gives up 1-2 points a year. The stop is checked monthly, so gap risk is not capped.

This is a test of price-only exits on 777 large-panel trades. The panels have no intra-year fair value, analyst target, ROIC, Altman or filing-event path. Therefore a fair-value exit, a "+25% over fair value" trim, or a fundamental exit on deteriorating ROIC/Altman was **not** tested here. Nor were fixed holding-period rules other than the 12-month baseline, because the early-exit tests already show the same cash-drag issue.

### Large panel (`panel.csv`)

Panel: 6,824 company-years, 664 names, years 2010-2025. Trades with a saved price: 777 (27-56 a year, 49 on average).

| Exit rule | Return a year (then cash) | Avg/trade | vs hold | Worst trade | Trades | Stops | Targets | Trims | Delisted | Best entry year | Worst entry year |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| hold 12 months | +18.0% | +18.8% | +0.0% | -63% | 777 | 0 | 0 | 0 | 0 | 2020 (+58.4%) | 2021 (-5.3%) |
| trailing stop -30% | +17.1% | +17.9% | -1.0% | -67% | 777 | 145 | 0 | 0 | 0 | 2020 (+56.1%) | 2021 (-2.5%) |
| stop -30% | +17.1% | +17.8% | -1.0% | -71% | 777 | 95 | 0 | 0 | 0 | 2020 (+56.0%) | 2021 (-3.8%) |
| stop -25% | +16.9% | +17.7% | -1.1% | -67% | 777 | 136 | 0 | 0 | 0 | 2020 (+54.7%) | 2021 (-3.0%) |
| trailing stop -25% | +16.9% | +17.5% | -1.2% | -67% | 777 | 207 | 0 | 0 | 0 | 2020 (+55.0%) | 2019 (-0.6%) |
| stop -20% | +16.7% | +17.4% | -1.4% | -67% | 777 | 185 | 0 | 0 | 0 | 2020 (+53.9%) | 2021 (-2.8%) |
| trailing stop -20% | +16.0% | +16.7% | -2.0% | -42% | 777 | 304 | 0 | 0 | 0 | 2020 (+54.1%) | 2019 (-1.6%) |
| stop -15% | +15.3% | +15.9% | -2.7% | -40% | 777 | 259 | 0 | 0 | 0 | 2025 (+51.8%) | 2015 (-3.8%) |
| trim half at +25% | +14.8% | +15.0% | -3.2% | -63% | 777 | 0 | 0 | 364 | 0 | 2020 (+43.9%) | 2015 (-1.1%) |
| target +50% | +14.8% | +14.8% | -3.3% | -63% | 777 | 0 | 152 | 0 | 0 | 2020 (+42.6%) | 2015 (-1.8%) |
| stop -10% | +14.2% | +14.7% | -3.8% | -35% | 777 | 353 | 0 | 0 | 0 | 2025 (+46.6%) | 2015 (-5.6%) |
| trailing stop -15% | +13.7% | +14.0% | -4.4% | -35% | 777 | 435 | 0 | 0 | 0 | 2010 (+46.3%) | 2018 (-4.4%) |
| trim half at +25% / stop -20% on remainder | +13.4% | +13.7% | -4.6% | -67% | 777 | 185 | 0 | 353 | 0 | 2020 (+40.0%) | 2015 (-2.8%) |
| stop -7.5% | +13.4% | +14.0% | -4.6% | -35% | 777 | 398 | 0 | 0 | 0 | 2025 (+46.9%) | 2015 (-4.7%) |
| target +30% | +12.3% | +12.3% | -5.7% | -63% | 777 | 0 | 314 | 0 | 0 | 2020 (+32.9%) | 2015 (-2.2%) |
| trailing stop -10% | +11.6% | +11.7% | -6.4% | -35% | 777 | 578 | 0 | 0 | 0 | 2010 (+45.1%) | 2015 (-7.6%) |
| target +25% | +11.3% | +11.2% | -6.7% | -63% | 777 | 0 | 364 | 0 | 0 | 2020 (+29.4%) | 2015 (-2.1%) |
| stop -20% / target +30% | +11.0% | +10.9% | -7.1% | -67% | 777 | 183 | 307 | 0 | 0 | 2020 (+29.5%) | 2015 (-3.8%) |
| target +20% | +10.1% | +10.0% | -7.9% | -63% | 777 | 0 | 435 | 0 | 0 | 2020 (+24.9%) | 2015 (-2.8%) |

### Mid panel (`panel_mid.csv`)

Panel: 2,700 company-years, 472 names, years 2012-2025. Trades with a saved price: 300 (15-28 a year, 21 on average).

| Exit rule | Return a year (then cash) | Avg/trade | vs hold | Worst trade | Trades | Stops | Targets | Trims | Delisted | Best entry year | Worst entry year |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| hold 12 months | +14.8% | +17.2% | +0.0% | -79% | 300 | 0 | 0 | 0 | 0 | 2020 (+73.9%) | 2021 (-14.3%) |
| stop -30% | +13.8% | +16.2% | -1.0% | -60% | 300 | 56 | 0 | 0 | 0 | 2020 (+73.9%) | 2019 (-13.8%) |
| stop -25% | +13.8% | +16.1% | -1.1% | -59% | 300 | 75 | 0 | 0 | 0 | 2020 (+72.6%) | 2019 (-16.3%) |
| trailing stop -30% | +13.3% | +15.8% | -1.5% | -60% | 300 | 82 | 0 | 0 | 0 | 2020 (+72.4%) | 2019 (-19.6%) |
| stop -15% | +13.3% | +15.4% | -1.6% | -46% | 300 | 119 | 0 | 0 | 0 | 2020 (+69.1%) | 2019 (-12.2%) |
| stop -20% | +13.2% | +15.5% | -1.6% | -59% | 300 | 96 | 0 | 0 | 0 | 2020 (+71.0%) | 2019 (-16.4%) |
| trailing stop -25% | +12.7% | +15.2% | -2.1% | -59% | 300 | 118 | 0 | 0 | 0 | 2020 (+72.4%) | 2019 (-20.9%) |
| stop -10% | +12.3% | +14.2% | -2.6% | -43% | 300 | 155 | 0 | 0 | 0 | 2020 (+64.1%) | 2019 (-12.2%) |
| trailing stop -20% | +12.0% | +14.0% | -2.9% | -59% | 300 | 159 | 0 | 0 | 0 | 2020 (+65.2%) | 2019 (-17.3%) |
| trim half at +25% | +11.8% | +13.0% | -3.1% | -79% | 300 | 0 | 0 | 141 | 0 | 2020 (+51.9%) | 2021 (-13.0%) |
| trailing stop -15% | +11.7% | +13.4% | -3.1% | -43% | 300 | 188 | 0 | 0 | 0 | 2020 (+59.7%) | 2015 (-9.8%) |
| stop -7.5% | +11.5% | +13.2% | -3.3% | -43% | 300 | 177 | 0 | 0 | 0 | 2020 (+59.6%) | 2019 (-11.2%) |
| target +50% | +10.9% | +11.7% | -4.0% | -79% | 300 | 0 | 59 | 0 | 0 | 2020 (+43.3%) | 2021 (-12.7%) |
| trim half at +25% / stop -20% on remainder | +10.0% | +11.3% | -4.8% | -59% | 300 | 96 | 0 | 135 | 0 | 2020 (+49.0%) | 2019 (-14.4%) |
| trailing stop -10% | +9.7% | +10.6% | -5.2% | -41% | 300 | 243 | 0 | 0 | 0 | 2020 (+37.9%) | 2015 (-11.0%) |
| target +30% | +8.8% | +9.3% | -6.0% | -79% | 300 | 0 | 119 | 0 | 0 | 2020 (+31.3%) | 2021 (-10.8%) |
| target +25% | +8.4% | +8.8% | -6.4% | -79% | 300 | 0 | 141 | 0 | 0 | 2020 (+30.0%) | 2021 (-11.6%) |
| target +20% | +7.7% | +8.3% | -7.1% | -79% | 300 | 0 | 162 | 0 | 0 | 2020 (+28.9%) | 2018 (-8.1%) |
| stop -20% / target +30% | +6.9% | +7.4% | -7.9% | -59% | 300 | 94 | 115 | 0 | 0 | 2020 (+28.3%) | 2019 (-18.5%) |

### Small panel (`panel_sp600.csv`)

Panel: 3,265 company-years, 414 names, years 2011-2025. Trades with a saved price: 347 (8-33 a year, 23 on average).

| Exit rule | Return a year (then cash) | Avg/trade | vs hold | Worst trade | Trades | Stops | Targets | Trims | Delisted | Best entry year | Worst entry year |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| hold 12 months | +18.3% | +22.8% | +0.0% | -90% | 347 | 0 | 0 | 0 | 0 | 2020 (+103.2%) | 2015 (-8.1%) |
| stop -30% | +16.3% | +21.5% | -1.9% | -67% | 347 | 66 | 0 | 0 | 0 | 2020 (+98.4%) | 2011 (-9.0%) |
| stop -25% | +15.3% | +20.4% | -3.0% | -67% | 347 | 94 | 0 | 0 | 0 | 2020 (+95.3%) | 2018 (-8.6%) |
| trailing stop -30% | +14.9% | +19.8% | -3.4% | -67% | 347 | 99 | 0 | 0 | 0 | 2020 (+98.0%) | 2011 (-9.0%) |
| trim half at +25% | +14.8% | +17.4% | -3.4% | -90% | 347 | 0 | 0 | 173 | 0 | 2020 (+71.0%) | 2015 (-6.9%) |
| stop -20% | +14.3% | +19.2% | -4.0% | -50% | 347 | 125 | 0 | 0 | 0 | 2020 (+95.5%) | 2018 (-11.2%) |
| target +50% | +14.0% | +15.7% | -4.2% | -90% | 347 | 0 | 95 | 0 | 0 | 2020 (+48.9%) | 2015 (-8.1%) |
| trailing stop -25% | +13.4% | +18.5% | -4.9% | -67% | 347 | 148 | 0 | 0 | 0 | 2020 (+95.2%) | 2019 (-15.7%) |
| stop -15% | +12.8% | +17.2% | -5.5% | -50% | 347 | 160 | 0 | 0 | 0 | 2020 (+77.5%) | 2018 (-10.8%) |
| trailing stop -20% | +11.7% | +16.5% | -6.6% | -50% | 347 | 195 | 0 | 0 | 0 | 2020 (+91.7%) | 2018 (-13.0%) |
| target +30% | +11.4% | +12.4% | -6.9% | -90% | 347 | 0 | 153 | 0 | 0 | 2020 (+39.4%) | 2015 (-6.2%) |
| stop -10% | +11.2% | +15.1% | -7.0% | -50% | 347 | 194 | 0 | 0 | 0 | 2020 (+62.4%) | 2011 (-12.5%) |
| stop -7.5% | +11.0% | +15.2% | -7.3% | -50% | 347 | 204 | 0 | 0 | 0 | 2020 (+63.4%) | 2011 (-14.6%) |
| target +25% | +11.0% | +11.9% | -7.3% | -90% | 347 | 0 | 173 | 0 | 0 | 2020 (+38.9%) | 2015 (-5.8%) |
| trim half at +25% / stop -20% on remainder | +11.0% | +13.9% | -7.3% | -50% | 347 | 125 | 0 | 162 | 0 | 2020 (+63.1%) | 2018 (-6.6%) |
| trailing stop -15% | +10.3% | +14.2% | -7.9% | -50% | 347 | 252 | 0 | 0 | 0 | 2020 (+70.6%) | 2018 (-12.8%) |
| target +20% | +10.0% | +10.7% | -8.3% | -90% | 347 | 0 | 194 | 0 | 0 | 2020 (+35.1%) | 2015 (-7.1%) |
| stop -20% / target +30% | +7.7% | +9.1% | -10.6% | -50% | 347 | 118 | 145 | 0 | 0 | 2020 (+31.6%) | 2021 (-5.3%) |
| trailing stop -10% | +7.4% | +10.3% | -10.9% | -49% | 347 | 305 | 0 | 0 | 0 | 2025 (+43.8%) | 2011 (-11.8%) |

## Cross-panel comparison

Each cell is `return a year (then cash)` for that panel's own frozen-mix trades. Early-exit rows are not annual rates; mid and small panels are separate samples and are not directly comparable in level.

| Exit rule | Large | Mid | Small |
|---|---:|---:|---:|
| hold 12 months | +18.0% | +14.8% | +18.3% |
| stop -7.5% | +13.4% | +11.5% | +11.0% |
| stop -10% | +14.2% | +12.3% | +11.2% |
| stop -20% | +16.7% | +13.2% | +14.3% |
| stop -30% | +17.1% | +13.8% | +16.3% |
| trailing stop -15% | +13.7% | +11.7% | +10.3% |
| trailing stop -25% | +16.9% | +12.7% | +13.4% |
| target +25% | +11.3% | +8.4% | +11.0% |
| target +50% | +14.8% | +10.9% | +14.0% |
| trim half at +25% | +14.8% | +11.8% | +14.8% |
| trim half at +25% / stop -20% on remainder | +13.4% | +10.0% | +11.0% |

## Caveats

- Large panel: 19 rules tested on 777 trades, 2010-2025. Mid panel: 300 trades, 2012-2025. Small panel: 347 trades, 2011-2025.
- The benchmark is the same trade set under hold 12 months. A rule that exits early holds cash at 0% for the rest of the year; it cannot beat hold by sitting in cash unless the held return was negative, and the average trade return is positive.
- 'Best entry year' and 'Worst entry year' are the highest and lowest equal-weight average trade returns by entry year after applying the exit rule. They are not compounded annual portfolio returns.
- Monthly-close stops are not intraday stops. A stock can gap through a stop; it is sold at that month's close, so a stop cannot cap every loss. Delisted names end at the last saved price and can be large losses.
- The sell-rule sample uses panel rows with complete 12-month returns, so a name that delisted before the end of its holding year is already missing from the buy list. The zero delisted-exit count does not mean delisting risk is absent; see `reports/survivorship.md`. The sample is 2010-2025 large, 2012-2025 mid and 2011-2025 small. Costs are not deducted in the saved sell-rule framework; the relative ranking of exits is the point, not the absolute return.
- These tests do not tune the buy rule and do not promote any exit rule. The existing frozen buy/sell discipline is unchanged. The fair-value trim and fundamental stop ideas from the research notes need point-in-time fundamentals and a fair-value path.

## Files written

- `scratch/buyzone_sell_tests.py`
- `reports/buyzone_research/sell_rules_extended.md`

