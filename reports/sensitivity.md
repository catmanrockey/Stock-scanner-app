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

Market cap at the cut date: the close then times the split-adjusted share count. Every row below pays **10 bp a side, the same charge as the record**, so the floor rows are comparable with the ladder above. Dollar volume cannot be tested: the Yahoo price files hold no volume column, and the Tiingo files hold volume only for the names that have one.

| Floor | Rows | Names | Spread a year | Years beaten |
|---|---|---|---|---|
| all names | 6,880 | 669 | +2.5 pts | 8/16 |
| $500m or more | 6,803 | 664 | +2.4 pts | 8/16 |
| $2bn or more | 6,699 | 660 | +2.4 pts | 8/16 |

0 rows have no market cap (no price at the cut date), so a floor drops them as well.

## 3. Delisting bound

212 members have no row. A name with no price cannot be picked, so the pick side does not change. The equal-weight member average is missing them, and that average is the benchmark, so the gap is too kind if the missing names did badly. This puts each one back at two rates:

| Missing name's year | Spread a year, 10 bp |
|---|---|
| 0% (average year) | +3.1 pts |
| -30% (bad exit) | +4.3 pts |

As measured, with the missing names left out: **+2.5 pts**, 8/16 years.

## What the three tests say

- Cost: at 60 bp a side the gap is +2.1 points, 80% of the +2.6 it shows with no cost, and it stays positive.
- Size: the $2bn floor gives the same gap as the $500m one (+2.4 against +2.4), so the result is not built on the smaller names.
- Delisting: if the 212 missing names had bad years, the published gap is too low, not too high. The bound shows by how much. This is the widest uncertainty in the project and a paid archive is the only way to close it.

