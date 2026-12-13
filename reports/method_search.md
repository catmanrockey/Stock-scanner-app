> **Frozen snapshot, 2026-12-12.** This search was run before the last two panel rebuilds and the method is now frozen (reports/decisions.md). Its numbers are kept as the record of what the search saw. The current headline numbers are in reports/factor_lab.md and data/figures.json.

# Method search

Updated 2026-12-12 22:20:29.

Held: best fifth of the scan for one year, equal weight, yearly rebalance.
Costs: 10 basis points a side on the names that change, so turnover x 20 bp.
Ranked by the weaker half of the sample, so one hot stretch cannot win.
Years skipped for a basket under 8 names: 1.

| Method | Spread before | Spread after | Turnover a year | Trades | Years beaten (after) | 2010-17 | 2018-25 |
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

Spread +4.8% a year after costs (+4.9% before), turnover 49% a year, 382 trades over 16 years, 12 of 16 years beaten.

Shuffle test over 200 runs: the same ranking on scrambled returns reached +4.8% or better in 0% of runs. Lower is better; under 5% means the edge is unlikely to be chance, but this p-value is not corrected for the 473 methods searched.
