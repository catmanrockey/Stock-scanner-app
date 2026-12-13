> **Frozen snapshot, 2026-12-12.** This search was run before the panel rebuilds, the last of them on 2026-12-13 11:50 (the signal-band repair), and the method is now frozen (reports/decisions.md). Its numbers are kept as the record of what the search saw. The current headline numbers are in reports/factor_lab.md and data/figures.json.
>
> Two searches, two counts. This file holds the 63 core subsets and the 410 random mixes that beat zero after costs. The `2,062 methods` in decisions.md is the separate grid in reports/factor_lab.md, not this run. The mixes that failed this run are not saved, so the true number of methods tried on this panel is larger than either count alone.

# Method search

Updated 2026-12-12 22:20:29.

Held: best fifth of the scan for one year, equal weight, yearly rebalance.
Costs: 10 basis points a side on the names that change, so turnover x 20 bp.
Ranked by the weaker half of the sample, so one hot stretch cannot win.
Years skipped for a basket under 8 names: 1.

| Method | Spread before | Spread after | Turnover a year | Names replaced | Years beaten (after) | 2010-17 | 2018-25 |
|---|---|---|---|---|---|---|---|
| book/market(2) + Piotroski(0.5) + accruals(1) | +4.9% | +4.8% | 49% | 382 | 12/16 | +4.3% | +5.3% |
| accruals(2) + shareholder yield(1) | +4.4% | +4.3% | 58% | 495 | 12/16 | +3.8% | +4.7% |
| shareholder yield(1) + momentum(0.5) + Ohlson O(0.5) + gross profit/assets(1) + low PEG(1) | +4.4% | +4.3% | 74% | 209 | 10/15 | +3.8% | +4.7% |
| ROA(1) + low volatility(1) + gross profit/assets(1.5) + low PEG(1.5) + earnings yield(1.5) | +4.4% | +4.3% | 71% | 212 | 10/15 | +3.7% | +4.8% |
| book/market + earnings yield + Piotroski + accruals | +3.8% | +3.7% | 60% | 462 | 11/16 | +3.9% | +3.6% |
| shareholder yield(1) + low PEG(1.5) + earnings yield(0.5) + Ohlson O(0.5) + gross profit/assets(2) | +4.0% | +3.8% | 73% | 205 | 12/15 | +4.1% | +3.5% |
| book/market + earnings yield + gross profit/assets | +3.9% | +3.8% | 43% | 225 | 11/16 | +4.2% | +3.5% |
| book/market(1.5) + momentum(0.5) + accruals(1.5) + gross profit/assets(1) + Ohlson O(1) | +3.7% | +3.6% | 48% | 240 | 13/16 | +3.4% | +3.9% |
| shareholder yield(0.5) + accruals(2) + Piotroski(0.5) | +3.6% | +3.5% | 60% | 490 | 11/16 | +3.7% | +3.4% |
| shareholder yield(1) + accruals(2) + Ohlson O(0.5) | +4.4% | +4.2% | 59% | 420 | 11/16 | +3.4% | +5.1% |
| near 52w high(0.5) + shareholder yield(0.5) + earnings yield(2) + gross profit/assets(1) + low PEG(1) | +4.4% | +4.3% | 71% | 204 | 10/15 | +3.3% | +5.1% |
| low PEG(1) + shareholder yield(1) | +4.1% | +3.9% | 87% | 392 | 12/16 | +3.3% | +4.5% |
| ROA(0.5) + gross profit/assets(1) + earnings yield(0.5) + book/market(1) | +3.6% | +3.5% | 44% | 229 | 10/16 | +3.2% | +3.7% |
| book/market(1) + Ohlson O(2) + shareholder yield(2) + gross profit/assets(2) + ROA(1) | +3.5% | +3.4% | 45% | 220 | 12/16 | +3.2% | +3.6% |
| gross profit/assets(1.5) + Ohlson O(1) + shareholder yield(2) | +3.3% | +3.2% | 50% | 258 | 11/16 | +3.2% | +3.2% |

## Ten best after costs

| Method | Spread after | Spread before | Cost paid | Years beaten (after) |
|---|---|---|---|---|
| book/market(2) + Piotroski(0.5) + accruals(1) | +4.8% | +4.9% | 0.1 pts | 12/16 |
| book/market + gross profit/assets + accruals + Ohlson O | +4.5% | +4.6% | 0.1 pts | 10/16 |
| ROA(1) + low PEG(1) + gross profit/assets(0.5) + accruals(0.5) + shareholder yield(1) + earnings yield(1) | +4.5% | +4.6% | 0.1 pts | 10/15 |
| accruals(1) + book/market(2) | +4.4% | +4.5% | 0.1 pts | 11/16 |
| ROA(1) + low volatility(1) + gross profit/assets(1.5) + low PEG(1.5) + earnings yield(1.5) | +4.3% | +4.4% | 0.1 pts | 10/15 |
| near 52w high(0.5) + shareholder yield(0.5) + earnings yield(2) + gross profit/assets(1) + low PEG(1) | +4.3% | +4.4% | 0.1 pts | 10/15 |
| shareholder yield(1) + momentum(0.5) + Ohlson O(0.5) + gross profit/assets(1) + low PEG(1) | +4.3% | +4.4% | 0.1 pts | 10/15 |
| accruals(2) + shareholder yield(1) | +4.3% | +4.4% | 0.1 pts | 12/16 |
| shareholder yield(1) + accruals(2) + Ohlson O(0.5) | +4.2% | +4.4% | 0.1 pts | 11/16 |
| book/market + earnings yield + gross profit/assets + accruals | +4.0% | +4.1% | 0.1 pts | 12/16 |

Best method after costs: book/market(2) + Piotroski(0.5) + accruals(1).

Spread +4.8 points a year after costs (+4.9 before), turnover 49% a year, 382 names replaced over 16 years, 12 of 16 years beaten. A spread is the basket's yearly rate minus the average member's; the first table prints it with a % sign, but it is a difference in points, not a percent.

Shuffle test over 200 runs: the same ranking on scrambled returns reached +4.8 points or better in 0 of 200 runs. Lower is better; under 5% means the edge is unlikely to be chance. A raw 0 of 200 cannot be shown as p = 0, so the code now adds one to both sides and reports 0.005.

This p is not corrected, and the file does not hold the number of tries. It has 473 rows (468 different mixes: 5 random draws repeated), and every random mix that failed is absent, so the true count is higher. Multiplying 0.005 by the 1,263 tries of the default run (63 subsets + 3 rounds of 400) gives a corrected p of 1.00, which is the honest reading at this search size.
