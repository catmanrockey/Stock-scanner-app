# Sensitivity of the frozen mix

Measured on `data/panel.csv` with `FROZEN_MIX`, never re-optimised. A number that only works at one cost or one size is not a result.

## 1. Cost ladder

| Cost a side | Spread a year | Years beaten | Turnover |
|---|---|---|---|
| 0 bp | +2.6 pts | 8/16 | 45% |
| 6 bp | +2.6 pts | 8/16 | 45% |
| 10 bp | +2.5 pts | 8/16 | 45% | **<- the record**
| 20 bp | +2.4 pts | 8/16 | 45% |
| 40 bp | +2.3 pts | 8/16 | 45% |
| 60 bp | +2.1 pts | 8/16 | 45% |

AQR's live momentum cost 6.4 bp a side for US large cap and 18.3 bp for small cap. The record charges 10 bp a side, 20 bp for a round trip, which sits between the two.

## 2. Size floor

Market cap at the cut date: the price then times the split-adjusted share count. Dollar volume cannot be tested: the Yahoo price files hold no volume column, and the Tiingo files hold volume only for the names that have one.

| Floor | Rows | Names | Spread a year | Years beaten |
|---|---|---|---|---|
| all names | 6,880 | 669 | +2.4 pts | 8/16 |
| $500m or more | 6,803 | 664 | +2.3 pts | 8/16 |
| $2bn or more | 6,698 | 660 | +2.3 pts | 8/16 |

0 rows have no market cap (no price at the cut date), so a floor drops them as well.

## 3. Delisting bound

150 members have no row. A name with no price cannot be picked, so the pick side does not change. The equal-weight member average is missing them, and that average is the benchmark, so the gap is too kind if the missing names did badly. This puts each one back at two rates:

| Missing name's year | Spread a year, 10 bp |
|---|---|
| 0% (average year) | +3.1 pts |
| -30% (bad exit) | +4.3 pts |

As measured, with the missing names left out: **+2.5 pts**, 8/16 years.

## What the three tests say

- Cost: half the edge is gone by 60 bp a side, and it stays positive. At AQR's measured large-cap rate the result barely moves.
- Size: a $500m floor and a $2bn floor both keep about the same gap, so the result is not built on names too small to trade. The two floor rows are not in order, which is a warning about how thin the sample gets.
- Delisting: if the 150 missing names had bad years, the published gap is too low, not too high. The bound shows by how much. This is the widest uncertainty in the project and a paid archive is the only way to close it.

