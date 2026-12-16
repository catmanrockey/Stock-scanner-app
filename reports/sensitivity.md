# Sensitivity of the frozen mix

Measured on `data/panel.csv` with `FROZEN_MIX`, never re-optimised. A number that only works at one cost or one size is not a result.

## 1. Cost ladder

| Cost a side | Spread a year | Years beaten | Turnover |
|---|---|---|---|
| 0 bp | +2.6 pts | 9/16 | 45% |
| 6 bp | +2.6 pts | 9/16 | 45% |
| 10 bp | +2.5 pts | 9/16 | 45% | **<- the record**
| 20 bp | +2.4 pts | 9/16 | 45% |
| 40 bp | +2.3 pts | 9/16 | 45% |
| 60 bp | +2.1 pts | 9/16 | 45% |

AQR's live momentum cost 6.4 bp a side for US large cap and 18.3 bp for small cap. The record charges 10 bp a side, 20 bp for a round trip, which sits between the two.

## 2. Size floor

Market cap at the cut date: the price then times the split-adjusted share count. Dollar volume cannot be tested: the Yahoo price files hold no volume column, and the Tiingo files hold volume only for the names that have one. All three size tests use the record's 10 bp a side, so the all-names row matches the record.

| Floor | Rows | Names | Spread a year | Years beaten |
|---|---|---|---|---|
| all names | 6,824 | 664 | +2.5 pts | 9/16 |
| $500m or more | 6,751 | 662 | +2.5 pts | 9/16 |
| $2bn or more | 6,725 | 661 | +2.4 pts | 9/16 |

0 rows have no market cap, so every row enters a floor test; rows below the floor are dropped.

## 3. Delisting bound

114 members have no row in any year. A name with no price cannot be picked, so the pick side does not change. The equal-weight member average is missing them, and that average is the benchmark, so the gap is too kind if the missing names did badly. Separately from those no-row names, this adds each member-year in which a name left the index and has no panel row for that year: 280 missing exit-years across 280 names. 4 of the 114 names with no row never left during a sample window and are not added (ERIE, SKYD, STZ, TSN). They stay outside the bound. Each added exit-year is put back at two rates:

| Missing exit-year | Spread a year, 10 bp |
|---|---|
| 0% (average year) | +3.5 pts |
| -30% (bad exit) | +5.5 pts |

As measured, with the missing names left out: **+2.5 pts**, 9/16 years.

## What the three tests say

- Cost: the gap runs from +2.6 pts at no cost to +2.1 pts at 60 bp a side; read the table for the full ladder.
- Size: the $500m floor keeps +2.5 pts and the $2bn floor keeps +2.4 pts, against +2.5 for all names; read the table for how thin the sample gets.
- Delisting: if the 280 missing exit-years had bad returns, the published gap is too low, not too high. The bound shows by how much for exits; 4 no-row names that never left are outside it. This is the widest uncertainty in the project and a paid archive is the only way to close it.

