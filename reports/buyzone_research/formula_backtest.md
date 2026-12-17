# Proxy backtest of the candidate refined buy zone

Research only, 2026-12-16. No frozen signal, weight, score, rank, buy-zone test, report, panel or app file was changed.

Script: `scratch/buyzone_formula_backtest.py`

## Short answer

The saved data can test **proxies** for the candidate gates, not the exact formula. The candidate uses fair value, safe buy, analyst target, quality score and point-in-time high from the data start; the 2010-2025 panels do not hold those fields.

On the common price sample, the results do **not** justify replacing the frozen mix or adding a universal gate:

- **Quality above the yearly median** is the only gate with a positive mean spread in all three universes, but it is below the baseline in large caps and makes the worst-year loss worse in every universe.
- **Price at least 30% below its high since data start** has the strongest mean spreads in all three universes, but only 9 large-cap, 6 mid-cap and 6 small-cap years pass the 8-name floor. It also makes the worst-year loss worse in large and mid caps.
- **Value, trend, not-falling-knife and 10%-below-data-start-high gates** do not improve returns consistently across the three universes.
- **Deep drawdown recovery** (`drawdown >= 20%` and price above the 200-day average) cannot be tested: the eligible pool is only 3.9-6.7 names a year, below the 8-name floor.
- No gate reduces the worst-year loss consistently across all three universes. Most gates make it worse because they shrink the basket to roughly 9-24 names.

## 1. Data and method

Panels loaded with `tools/method_search.load`, the same cleaning as the frozen research:

| Universe | Panel rows | Panel tickers | Years | Rows with price features | Tickers with price | Common price sample |
|---|---:|---:|---|---:|---:|---:|
| Large (`panel.csv`) | 6,824 | 664 | 2010-2025 | 6,728 | 653 | 6,721 rows, 653 tickers |
| Mid (`panel_mid.csv`) | 2,700 | 472 | 2012-2025 | 2,560 | 424 | 2,556 rows, 424 tickers |
| Small (`panel_sp600.csv`) | 3,265 | 414 | 2011-2025 | 3,198 | 410 | 3,188 rows, 409 tickers |

Price features come from `cache/daily_*.csv` and `cache/tiingo2_*.csv`. For each panel row (about 1 July each year), the script uses the last trading day on or before the panel date, within 14 calendar days. It computes only past data: drawdown from the 252-day high (`dd52`), distance from the expanding high since data start (`dist_ath`), price versus the 200-day average (`px_vs_200`), 12-1 price momentum, and 1-year volatility.

Rules:

- Each signal is percentile-ranked **inside each year**.
- The frozen mix is book/market + gross profit/assets + accruals + Ohlson O, equal weight.
- The basket is the top fifth of eligible names, equal weight, held one year.
- Cost is 10 bp a side. The first year is a full build.
- A year needs at least 8 holdings. The benchmark is the average eligible name in the same year.
- The common price sample is used for all candidate-gate tests, so the baseline is recomputed on the same rows.
- `Worst` is the worst-year basket return after cost. `1st/2nd` is the compounded spread in 2010-2017 and 2018-2025 (or the shorter available halves). `p` is the one-sided normal p on yearly spreads, unadjusted for multiple testing.

### Proxy definitions

| Candidate idea | Proxy in this test |
|---|---|
| Quality gate | Equal-weight yearly percentile of gross profit/assets, accruals (lower is better), Ohlson O (lower is better), Piotroski and ROIC; gate = at or above the yearly median. |
| Value / margin-of-safety proxy | Equal-weight yearly percentile of book/market, earnings yield, free cash flow/assets and shareholder yield; gate = at or above the yearly median. This is a cheapness proxy, not fair value minus a margin of safety. |
| Trend / falling-knife filter | `not falling knife` = not (price below 70% of 200-DMA and 12-1 momentum below -20%). `above 200-DMA` = price above the 200-day average. |
| Historical-ceiling proxy | `below data-start high by >=10%` or `>=30%` = price at least that far below its expanding high since data start. This is a price proxy, not the candidate's safe-buy-versus-data-start-high cap. |
| Deep drawdown recovery | Drawdown from 52-week high >=20% and price above the 200-day average (the best price-only candidate in `price_history.md`). |

## 2. Baseline on full panel and common price sample

| Universe | Full-panel baseline mean / compounded | Common-sample baseline mean / compounded | Common-sample worst year |
|---|---:|---:|---:|
| Large | +3.00 / +2.40 | +3.20 / +2.70 | -3.77 (2021) |
| Mid | +0.00 / -0.40 | +0.40 / +0.10 | -15.10 (2021) |
| Small | -1.00 / -1.20 | -1.40 / -1.70 | -5.44 (2018) |

The full-panel values closely match `panel_analysis.md` (+2.95/+2.40 large, +0.04/-0.40 mid, -0.98/-1.20 small). Requiring price features changes the baseline slightly because 7 large, 48 mid and 4 small tickers have no saved price history. All gate comparisons below use the common sample.

## 3. Results: large caps

`Mean` is the mean yearly spread over the average eligible name after cost, in points. `MeanAll` is the spread over all common-sample members. `Hold` is average holdings.

| Condition | Yrs | Hold | Mean | MeanAll | Comp | Hit% | Worst | Worst yr | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 16 | 48.1 | +3.20 | +3.96 | +2.70 | 56.2 | -3.77 | 2021 | +3.30/+2.10 | 0.067 |
| Frozen + quality > median | 15 | 22.1 | +0.10 | +1.15 | -0.60 | 46.7 | -10.96 | 2021 | +1.10/-2.20 | 0.476 |
| Frozen + value > median | 15 | 19.3 | +1.20 | +1.95 | +0.60 | 46.7 | -10.31 | 2019 | +1.70/-0.30 | 0.276 |
| Frozen + not falling knife | 16 | 47.7 | +2.60 | +3.14 | +2.20 | 50.0 | -3.77 | 2021 | +3.20/+1.20 | 0.116 |
| Frozen + above 200-DMA | 15 | 33.6 | +0.00 | -0.13 | -0.60 | 40.0 | -6.52 | 2018 | -0.40/-0.70 | 0.494 |
| Frozen + not falling knife + value > median | 15 | 19.2 | +1.10 | +1.60 | +0.50 | 40.0 | -10.31 | 2019 | +1.70/-0.40 | 0.324 |
| Frozen + not falling knife + quality > median | 15 | 21.8 | -0.80 | +0.00 | -1.40 | 46.7 | -10.95 | 2021 | +1.10/-3.60 | 0.648 |
| Frozen + above 200-DMA + quality > median | 14 | 15.6 | -2.50 | -1.90 | -3.00 | 50.0 | -13.80 | 2021 | -1.60/-4.40 | 0.885 |
| Frozen + below data-start high by >=10% | 16 | 24.5 | +3.10 | +4.25 | +2.50 | 56.2 | -9.32 | 2015 | +4.10/+1.00 | 0.043 |
| Frozen + below data-start high by >=30% | 9 | 13.3 | +7.60 | +8.68 | +5.70 | 66.7 | -16.05 | 2018 | +11.80/+4.30 | 0.039 |
| Frozen + deep drawdown recovery | 0 | — | — | — | — | — | — | — | — | — |
| Frozen + quality > median + value > median | 15 | 10.9 | -0.80 | +1.15 | -1.40 | 53.3 | -14.86 | 2015 | +0.80/-3.40 | 0.632 |
| Frozen + quality > median + not falling knife + below data-start high >=10% | 11 | 12.2 | -3.40 | -1.68 | -4.10 | 27.3 | -14.70 | 2019 | +2.80/-7.80 | 0.827 |

Large-cap reading:

- The frozen baseline remains the best mean and compounded spread in this table.
- The quality gate is below the baseline and its worst-year loss is much worse (-10.96% vs -3.77%).
- `below data-start high by >=30%` has a higher mean (+7.60) and compounded spread (+5.70), but only 9 years pass the floor and the worst-year loss is -16.05%. The result is driven partly by 2025 (+36.5 points) and 2020 (+12.6 points).
- `below data-start high by >=10%` is close to the baseline on mean (+3.10 vs +3.20) but has a worse worst-year loss (-9.32% vs -3.77%).
- Deep drawdown recovery has only 71 eligible rows across 13 years, averaging 5.5 names a year, so it fails the 8-name floor.

## 4. Results: mid caps

| Condition | Yrs | Hold | Mean | MeanAll | Comp | Hit% | Worst | Worst yr | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 14 | 22.4 | +0.40 | +1.78 | +0.10 | 42.9 | -15.10 | 2021 | -0.20/+0.20 | 0.425 |
| Frozen + quality > median | 14 | 10.8 | +4.70 | +4.87 | +3.30 | 64.3 | -15.41 | 2021 | +1.80/+4.40 | 0.104 |
| Frozen + value > median | 14 | 9.3 | +0.70 | +1.11 | -0.70 | 35.7 | -21.90 | 2021 | +1.10/-2.00 | 0.441 |
| Frozen + not falling knife | 14 | 22.0 | +0.50 | +1.31 | +0.30 | 42.9 | -15.10 | 2021 | +1.10/-0.20 | 0.401 |
| Frozen + above 200-DMA | 13 | 14.5 | +0.10 | +1.23 | +0.20 | 30.8 | -17.59 | 2021 | +4.40/-3.20 | 0.488 |
| Frozen + not falling knife + value > median | 14 | 9.0 | -0.10 | +0.21 | -1.00 | 42.9 | -21.92 | 2021 | +0.40/-2.00 | 0.509 |
| Frozen + not falling knife + quality > median | 14 | 10.4 | +4.80 | +4.61 | +3.60 | 71.4 | -15.41 | 2021 | +3.50/+3.70 | 0.092 |
| Frozen + above 200-DMA + quality > median | 4 | 9.2 | -0.70 | +0.08 | -1.20 | 25.0 | -21.49 | 2021 | +5.00/-5.70 | 0.564 |
| Frozen + below data-start high by >=10% | 12 | 15.8 | -0.70 | +0.36 | -1.70 | 33.3 | -16.38 | 2021 | -4.90/-0.10 | 0.593 |
| Frozen + below data-start high by >=30% | 6 | 10.7 | +15.00 | +15.21 | +11.70 | 50.0 | -14.87 | 2019 | — | 0.070 |
| Frozen + deep drawdown recovery | 0 | — | — | — | — | — | — | — | — | — |
| Frozen + quality > median + value > median | 0 | — | — | — | — | — | — | — | — | — |
| Frozen + quality > median + not falling knife + below data-start high >=10% | 5 | 8.4 | +13.30 | +10.25 | +12.00 | 100.0 | +10.85 | 2024 | — | 0.005 |

Mid-cap reading:

- The quality gate is the only broad gate that clearly beats the baseline: mean +4.70 vs +0.40, compounded +3.30 vs +0.10, hit rate 64.3% vs 42.9%. Both halves improve.
- It is not a risk reduction: the worst-year loss is slightly worse (-15.41% vs -15.10%), and the basket holds about 11 names.
- `below data-start high by >=30%` has a very high mean (+15.00) but only 6 years pass the floor. It is driven by 2025 (+62.7 points) and 2020 (+20.2 points). That is too thin to trust.
- `quality + not falling knife + below data-start high >=10%` has 5 testable years and an unadjusted p of 0.005, but the 8.4-name basket and 5-year sample make it fragile, not a proven rule.
- Deep drawdown recovery averages 3.9 names a year; quality + value averages 28.6 eligible rows a year and often fewer than 8 holdings, so both fail the floor.

## 5. Results: small caps

| Condition | Yrs | Hold | Mean | MeanAll | Comp | Hit% | Worst | Worst yr | 1st/2nd | p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen mix baseline | 14 | 24.1 | -1.40 | +1.81 | -1.70 | 42.9 | -5.44 | 2018 | -2.00/-1.60 | 0.759 |
| Frozen + quality > median | 14 | 11.6 | +1.70 | +1.18 | -0.30 | 64.3 | -20.89 | 2018 | +2.40/-2.30 | 0.320 |
| Frozen + value > median | 4 | 9.0 | +2.60 | +3.16 | +2.20 | 50.0 | +2.40 | 2024 | — | 0.279 |
| Frozen + not falling knife | 14 | 23.2 | -3.30 | -1.59 | -3.40 | 28.6 | -7.89 | 2024 | -1.70/-4.70 | 0.948 |
| Frozen + above 200-DMA | 13 | 15.2 | -0.70 | -0.49 | -1.00 | 46.2 | -2.16 | 2018 | -2.70/+0.30 | 0.611 |
| Frozen + not falling knife + value > median | 3 | 9.0 | -0.20 | -9.03 | -0.70 | 33.3 | -1.73 | 2024 | — | 0.510 |
| Frozen + not falling knife + quality > median | 14 | 11.4 | +2.10 | +0.52 | +0.20 | 71.4 | -20.89 | 2018 | +2.30/-1.30 | 0.277 |
| Frozen + above 200-DMA + quality > median | 4 | 10.0 | -2.10 | -2.34 | -2.90 | 50.0 | -10.32 | 2021 | +8.90/-5.90 | 0.617 |
| Frozen + below data-start high by >=10% | 13 | 17.8 | -0.10 | +3.97 | -0.60 | 46.2 | -8.08 | 2018 | -0.30/-0.80 | 0.512 |
| Frozen + below data-start high by >=30% | 6 | 15.7 | +0.80 | +12.34 | +0.80 | 66.7 | +2.42 | 2019 | — | 0.444 |
| Frozen + deep drawdown recovery | 0 | — | — | — | — | — | — | — | — | — |
| Frozen + quality > median + value > median | 0 | — | — | — | — | — | — | — | — | — |
| Frozen + quality > median + not falling knife + below data-start high >=10% | 6 | 10.8 | +6.50 | +1.20 | +4.60 | 66.7 | -13.06 | 2024 | — | 0.103 |

Small-cap reading:

- The frozen baseline is negative against eligible names under yearly ranks (-1.40 mean, -1.70 compounded), matching the warning in `reports/sp600.md`.
- The quality gate improves the mean (+1.70 vs -1.40), compounded spread (-0.30 vs -1.70) and hit rate (64.3% vs 42.9%), but the worst-year loss is much worse (-20.89% vs -5.44%).
- `above 200-DMA` improves the worst-year loss (-2.16% vs -5.44%) and mean (-0.70 vs -1.40), but it is still negative and only 13 years pass the floor. It does not work in large or mid caps.
- `below data-start high by >=30%` has a small positive mean (+0.80) on 6 years and a positive worst year (+2.42%), but 2025 is -25.1 points and the sample is thin.
- `value > median` has only 4 testable years. `quality + value` and deep drawdown recovery fail the 8-name floor.

## 6. What the proxy tests say

1. **Quality above median is the only gate with a positive mean in all three universes.** It is clearly helpful in mid caps and modestly helpful in small caps, but it is worse than the baseline in large caps. It also increases the worst-year loss in all three universes. It is a candidate for a narrow, pre-registered follow-up, not a replacement for the frozen mix.

2. **A value/margin-of-safety proxy does not consistently help.** Value above median is worse than baseline in large caps, barely better in mid caps, and testable in only 4 small-cap years. The real candidate uses fair value and a margin of safety, not a value composite; this proxy cannot settle that question.

3. **The trend and falling-knife filters do not add a reliable edge.** `not falling knife` is close to neutral, and `above 200-DMA` is worse in large and mid caps. It helps the small-cap worst year slightly, but not the mean across universes. The price-history study already found that trend rules are weak on their own.

4. **The historical-ceiling proxy is fragile and is not the actual candidate cap.** Price at least 30% below its high since data start has high mean spreads in all three universes, but only 9/6/6 years pass the floor and the worst-year loss worsens in large and mid caps. The candidate formula's actual check is safe buy versus the high since data start, which needs fair value and safe buy history; this proxy cannot test that check.

5. **Combined gates become too thin.** Adding quality, value and trend together leaves 8-12 holdings in the testable years and often fewer than 8 names. The one impressive mid-cap combination has only 5 years and an unadjusted p of 0.005. With 13 conditions across 3 universes, that is not evidence of a durable edge.

6. **No gate reduces worst-year losses consistently.** The quality gate makes worst-year losses worse in all three universes. Value and data-start-high gates usually make them worse. The only worst-year improvements are narrow: `above 200-DMA` in small caps, `below data-start high by >=30%` in small caps (6 years), and the 5-year mid-cap combo. None is broad enough to change the rule.

## 7. Caveats

- **Proxy, not the real formula.** The panels have no price, fair value, safe buy, analyst target, quality score, buy-zone status or point-in-time high from data start. The exact confidence score and safe-buy cap cannot be computed.
- **No true 20-year test.** The panels cover 2010-2025. Mid starts in 2012 and small in 2011. The common price sample is 14-16 yearly cohorts.
- **Thin baskets.** Gates cut the basket to roughly 9-24 names. The 8-name floor removes some years; a 9- or 10-name yearly basket is noisy.
- **Multiple testing.** We tested 13 conditions across 3 universes without correcting p-values. The best p-values are exploratory. The mid-cap 0.005 on 5 years is a fragile result, not a proven one.
- **Outliers and equal-weight means.** A few extreme forward returns can dominate a small basket. `panel_analysis.md` and `price_history.md` discuss the outlier problem; this script uses the same equal-weight mean as the frozen engine.
- **No intra-year drawdown.** `Worst` is the worst annual basket return after cost, not a peak-to-trough drawdown. The panels have no intra-year path.
- **No taxes or realistic slippage.** Cost is 10 bp a side, as in the frozen research. Small-cap and thin-basket costs are likely higher.
- **Price coverage is incomplete.** 7 large, 48 mid and 4 small panel tickers have no saved price history. The common sample drops them; this can change the baseline.
- **Price features use adjusted closes.** The saved daily/Tiingo files are close-only, with no volume or intraday data. The 200-day average, drawdown and data-start high are computed from adjusted closes.
- **Survivorship and point-in-time limits.** The panels are not a clean point-in-time sample, and the saved price files do not cover every delisted name.

## 8. Recommendation

Keep the frozen mix unchanged. Do not add a universal quality, value, trend or historical-ceiling gate from this proxy test.

If there is a follow-up, pre-register one narrow test before looking at more data:

- **Quality above the yearly median in mid and small caps only**, with the 8-name floor, 10 bp a side, both halves and worst-year loss reported; or
- **Price at least 30% below its high since data start as a separate value-trap test**, with the same sample and a requirement that it not be driven by one year.

Test either one on a new sample (point-in-time fundamentals or forward record), not by tuning thresholds on the same 2010-2025 panel. The exact candidate formula needs historical fair value, analyst targets and point-in-time high from the data starts before it can be tested properly.

## 9. Files

- `scratch/buyzone_formula_backtest.py`: builds the price features, merges the panels and prints every table in this report.
- `reports/buyzone_research/formula_backtest.md`: this report.

Run with:

```bash
.venv/bin/python scratch/buyzone_formula_backtest.py
```
