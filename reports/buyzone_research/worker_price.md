# Price and technical safe-buy research (worker_price)

Date: 2026-12-29. Research only. No frozen score, weight, rank, buy-zone rule, alert, app file or `reports/decisions.md` was changed.

Files:
- `scratch/worker_price/build_panel.py` builds the month-end price panel.
- `scratch/worker_price/analyze.py` tests 24 methods and writes the CSV tables.
- `scratch/worker_price/snapshot.py` applies the methods to the current example names.
- `scratch/worker_price/*.csv`, `price_panel.parquet` are the saved tables.

## 1. Bottom line

- A price-only cap near the 52-week high is not enough by itself. 90% and 85% caps alone do not beat the average stock after the first 10-20% pullback. Deep drawdowns (70% cap) have high raw returns but high risk and weak excess return.
- Adding a trend filter is the most promising price-only finding. The best candidates are `high85_trend200_mom` (15% off 52W high, price above 200-day average, positive 12-1 momentum), `high80_trend200` (20% off high, above 200-day average), and `high85_golden` (15% off high, above 200-day average, 50-day above 200-day average). They improve raw 12-month excess return by about +2.9 to +6.1 points and beat the baseline in both time halves, but the November-cohort t-stat is only 1.2 to 1.7 and 10-11 of 16 years are positive. They are candidates for an overlay, not proven rules.
- `vol_scaled_trend` has the highest November cohort excess (+7.9 points, t 1.78, 11/16 years) but only 2,020 signals (about 11 per month) and weak recent/late period performance. It needs more testing.
- The price data cannot prove a new rule by itself: there is no historical fair value, safe buy, or quality field. A price cap can only be an extra condition on top of the frozen fair-value buy zone. It should be allowed to say NO SAFE BUY when the price is above the cap or the trend filter fails.
- On the current examples, `high85_trend200_mom` sets BBY safe buy at $91.41 (price $92.65, 13.8% off its 52W high), so it says **NO SAFE BUY** for BBY. It triggers only HRB ($49.87) and SAIC ($150.08) among the eight examples. `high80_trend200` and `vol_scaled_trend` say NO SAFE BUY or WAIT for all eight.

## 2. Data and limits

- Daily/Tiingo saved price files: 1,738 tickers with at least 260 rows, month-end panel 2010-01-29 to 2025-11-28, 267,296 rows. Files have adjusted close only (no volume, open, high or low).
- Forward returns are month-end close to 1, 3, 6 and 12 months later, using the first trading day on or after the target date (within 10 days). The 12-month sample has 265,260 observations. Each month has overlapping 12-month windows; the November cohort (one observation per ticker per year, 2010-2025, 16 years) is the non-overlapping check.
- Universe labels come from the saved large (`panel.csv`), mid (`panel_mid.csv`) and small (`panel_sp600.csv`) ticker lists; names outside those panels are `other`. This is a current-membership proxy, not a point-in-time universe.
- `data/wide_prices.parquet` covers 2024-11-19 to 2026-12-15 and is too short for the 52-week and 200-day study. A proxy 6-month check using a 126-day high and 100-day average on tickers with at least 150 rows is shown in section 7; it is not proof.
- Excess return = stock forward return minus the equal-weight average of all panel stocks in the same calendar month. Raw mean excess of all observations is 0 by construction. Winsorised excess clips the pooled 1st/99th percentiles of excess return; the all-observation winsorised mean is -3.3% because the right tail is clipped. For the November cohort, the all-observation winsorised mean is -1.4% (t -3.12), so compare method values with -1.4%, not with zero.
- No transaction costs, taxes or slippage were added; adjusted close includes dividends and splits. Returns are right-skewed: the 12-month worst observation is about -100%, and 10th percentile returns are shown next to means.
- 24 methods were tested on the same data. Multiple testing raises the chance that the best row is lucky. The best November t-stat is 1.78, below the t > 3.0 hurdle used in earlier buy-zone research. Treat all results as candidates, not a validated rule.

## 3. Methods tested (24)

Each method defines a dollar safe-buy price. A buy trigger is `price <= safe_buy` plus any listed filter. `NO SAFE BUY` means the price is above the cap; `WAIT` means the cap is met but the filter fails. Missing data never triggers.

| Method | Rule |
|---|---|
| `high90` | safe = 90% of 52W high (buy at least 10% off high) |
| `high85` | safe = 85% of 52W high (buy at least 15% off high) |
| `high80` | safe = 80% of 52W high (buy at least 20% off high) |
| `high75` | safe = 75% of 52W high (buy at least 25% off high) |
| `high70` | safe = 70% of 52W high (buy at least 30% off high) |
| `dma200_90` | safe = 90% of 200-day average |
| `dma200_85` | safe = 85% of 200-day average |
| `hist80` | safe = 80% of highest saved close |
| `hist70` | safe = 70% of highest saved close |
| `vol_scaled` | required discount = clip(0.75 x 1Y vol, 10%, 40%); safe = 52W high x (1 - discount) |
| `vol_scaled_trend` | volatility-scaled cap AND price above 200-day average |
| `high80_trend200` | 20% off high AND above 200-day average |
| `high85_trend200` | 15% off high AND above 200-day average |
| `high80_mom_pos` | 20% off high AND positive 12-1 momentum |
| `high85_trend200_mom` | 15% off high, above 200DMA, positive 12-1 momentum |
| `high85_rsi40` | 15% off high AND RSI(14) < 40 |
| `high80_rsi40` | 20% off high AND RSI(14) < 40 |
| `high85_golden` | 15% off high, above 200DMA, 50DMA > 200DMA |
| `low_rebound` | safe = 110% of 52W low; needs >=25% off 52W high and price at least 5% above 52W low |
| `high85_market` | 15% off high AND market above 10-month average |
| `high80_market` | 20% off high AND market above 10-month average |
| `combo_caps` | safe = min(85% of 52W high, 95% of 200DMA) |
| `high80_lowvol_above200` | 20% off high, above 200DMA, lower-half volatility |
| `high85_52wlow_check` | 15% off high but NOT within 10% of 52W low |

## 4. Main 12-month results

Sorted by raw 12-month mean excess return (stock minus same-month universe average). `Signals/mo` is the average number of stocks triggering per month across 191 months (overlapping 12-month outcomes). `Nov excess(w)` and `t` use the non-overlapping November cohort. `Pos yrs` is positive November years out of 16. `Early` and `Late` are the average November yearly mean excess in 2010-2017 and 2018-2025.

| Method | Signals/mo | 12m N | Mean 12m | Median 12m | Mean excess | Nov excess(w) | Nov t | Pos yrs | Early | Late |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `dma200_85` | 145.4 | 27,432 | +52.2% | +18.7% | +22.9% | +2.6% | 1.16 | 10/16 | +5.5% | -0.4% |
| `high80_rsi40` | 115.5 | 21,863 | +43.2% | +13.5% | +19.4% | -0.1% | -0.04 | 9/16 | +2.1% | -2.4% |
| `high70` | 201.7 | 38,101 | +46.4% | +17.4% | +18.4% | +2.3% | 1.26 | 10/16 | +3.0% | +1.5% |
| `high85_rsi40` | 149.3 | 28,282 | +36.7% | +13.0% | +13.7% | -0.5% | -0.21 | 9/16 | +1.5% | -2.6% |
| `dma200_90` | 224.3 | 42,400 | +40.3% | +16.3% | +13.2% | +1.4% | 0.83 | 11/16 | +2.9% | -0.1% |
| `high75` | 276.9 | 52,375 | +39.1% | +16.1% | +12.2% | +1.1% | 0.75 | 10/16 | +2.3% | -0.0% |
| `low_rebound` | 57.1 | 10,826 | +31.3% | +11.2% | +11.7% | -2.1% | -0.89 | 4/16 | +2.9% | -7.2% |
| `vol_scaled` | 255.8 | 48,382 | +34.3% | +12.2% | +11.4% | +0.5% | 0.26 | 8/16 | +1.3% | -0.3% |
| `hist70` | 384.9 | 72,658 | +33.1% | +13.2% | +8.7% | -0.5% | -0.37 | 7/16 | -0.8% | -0.3% |
| `high80_market` | 261.9 | 49,569 | +32.1% | +13.2% | +8.5% | +1.0% | 0.76 | 7/12 | +1.3% | +0.5% |
| `high80` | 375.8 | 71,184 | +33.4% | +14.9% | +7.7% | +0.2% | 0.15 | 9/16 | +1.2% | -0.8% |
| `combo_caps` | 323.8 | 61,314 | +32.8% | +14.4% | +7.3% | -1.4% | -0.92 | 8/16 | +0.5% | -3.2% |
| `vol_scaled_trend` | 10.7 | 2,020 | +27.9% | +8.6% | +6.9% | +7.9% | 1.78 | 11/16 | +14.1% | +1.7% |
| `high85_trend200_mom` | 46.2 | 8,781 | +27.1% | +11.5% | +6.1% | +4.3% | 1.20 | 10/16 | +3.5% | +5.2% |
| `high85_52wlow_check` | 356.1 | 67,512 | +32.0% | +15.5% | +5.3% | +0.7% | 0.80 | 9/16 | +1.5% | +0.0% |
| `high80_trend200` | 52.0 | 9,853 | +29.7% | +14.6% | +5.2% | +3.3% | 1.65 | 11/16 | +2.3% | +4.3% |
| `high85_market` | 366.8 | 69,500 | +27.4% | +12.5% | +4.8% | +0.1% | 0.09 | 6/12 | +0.8% | -0.9% |
| `high85` | 508.6 | 96,409 | +28.9% | +13.9% | +4.5% | -0.4% | -0.38 | 8/16 | +0.8% | -1.6% |
| `hist80` | 565.6 | 106,978 | +28.0% | +13.0% | +4.4% | -1.2% | -1.12 | 7/16 | -0.8% | -1.6% |
| `high85_golden` | 71.5 | 13,583 | +25.8% | +13.6% | +2.9% | +3.9% | 1.45 | 11/16 | +3.1% | +4.6% |
| `high90` | 687.1 | 130,311 | +25.2% | +13.1% | +2.3% | -0.9% | -0.99 | 8/16 | -0.1% | -1.7% |
| `high80_mom_pos` | 94.7 | 18,016 | +25.7% | +13.7% | +2.0% | +2.8% | 1.11 | 7/16 | +2.5% | +3.1% |
| `high85_trend200` | 103.1 | 19,559 | +25.2% | +13.6% | +2.0% | +3.3% | 2.06 | 9/16 | +4.0% | +2.6% |
| `high80_lowvol_above200` | 3.9 | 751 | +16.0% | +14.2% | -15.1% | -7.4% | -2.26 | 2/9 | -3.0% | -9.6% |

Baseline all observations: 12m mean +19.8%, median +11.8%, mean excess 0.0%, hit rate 66.1%, 10th percentile -26.2%, November cohort excess(w) -1.4% (t -3.12), 11/16 positive years.

Reading the table:
- `high90`, `high85`, `high80`, `high75`, `high70` (no trend filter) have positive raw mean excess for deeper discounts, but their November excess is weak (t below 1.3) and risk rises (10th percentile about -31% to -41%, about 26% to 36% of signals see a 30%+ drawdown within the next year).
- `high85_trend200_mom`, `high80_trend200`, `high85_golden` have smaller samples (`Signals/mo` about 46, 52 and 72) and positive early and late halves. Their raw mean excess is +2.9% to +6.1%, and their November excess is +3.3% to +4.3% versus baseline -1.4%. The t-stat is 1.2 to 1.7, so this is suggestive, not proven.
- `vol_scaled_trend` has the strongest November excess (+7.9%, t 1.78) but only about 11 signals per month and only 2,020 12-month observations. The early period has very few November signals (42 early vs 200 late in the Nov cohort), so the t-stat is fragile.
- `high80_lowvol_above200` has only 752 signals and poor results (see CSV); `low_rebound` has 10,826 signals but mixed results and negative recent half.

## 5. Multi-horizon check (top candidates)

| Method | Horizon | N | Mean fwd | Median fwd | Mean excess | Hit >0 | 10th pct |
|---|---|---:|---:|---:|---:|---:|---:|
| `high85_trend200_mom` | 1m | 8,811 | +2.2% | +1.0% | +0.2% | 53.6% | -14.7% |
| `high85_trend200_mom` | 3m | 8,808 | +7.4% | +3.2% | +1.8% | 56.4% | -22.4% |
| `high85_trend200_mom` | 6m | 8,800 | +14.5% | +6.7% | +2.8% | 58.7% | -29.3% |
| `high85_trend200_mom` | 12m | 8,781 | +27.1% | +11.5% | +6.1% | 60.4% | -39.1% |
| `high80_trend200` | 1m | 9,915 | +2.5% | +1.3% | +0.0% | 54.0% | -15.5% |
| `high80_trend200` | 3m | 9,900 | +8.5% | +4.9% | +2.0% | 57.9% | -24.1% |
| `high80_trend200` | 6m | 9,882 | +16.5% | +8.4% | +3.3% | 60.5% | -30.6% |
| `high80_trend200` | 12m | 9,853 | +29.7% | +14.6% | +5.2% | 62.7% | -39.7% |
| `high85_golden` | 1m | 13,648 | +2.3% | +1.3% | -0.1% | 54.3% | -14.3% |
| `high85_golden` | 3m | 13,638 | +7.5% | +4.3% | +1.0% | 58.2% | -21.8% |
| `high85_golden` | 6m | 13,619 | +14.6% | +7.9% | +1.7% | 61.3% | -27.2% |
| `high85_golden` | 12m | 13,583 | +25.8% | +13.6% | +2.9% | 63.3% | -36.2% |
| `vol_scaled_trend` | 1m | 2,040 | +2.5% | +0.7% | +0.7% | 52.3% | -16.5% |
| `vol_scaled_trend` | 3m | 2,035 | +8.3% | +2.4% | +3.0% | 54.5% | -26.1% |
| `vol_scaled_trend` | 6m | 2,032 | +17.0% | +5.6% | +5.7% | 57.9% | -32.7% |
| `vol_scaled_trend` | 12m | 2,020 | +27.9% | +8.6% | +6.9% | 58.6% | -42.0% |
| `high70` | 1m | 38,479 | +4.0% | +2.1% | +1.3% | 56.0% | -16.0% |
| `high70` | 3m | 38,423 | +9.9% | +4.9% | +3.1% | 58.4% | -25.0% |
| `high70` | 6m | 38,325 | +26.5% | +8.2% | +13.2% | 59.7% | -33.3% |
| `high70` | 12m | 38,101 | +46.4% | +17.4% | +18.4% | 63.5% | -41.4% |

The 3-month and 6-month excess returns are small (about +2 to +3 points) for the trend-filter candidates. The 12-month excess is larger. This is a slow signal, not a short-term timing rule.

## 6. Robustness

Universe breakdown for the top candidates (raw 12-month mean excess; universe baseline is large -2.6%, mid -3.5%, small -2.3%, other +10.9%; all-observation baseline 0.0%):

| Method | Large N | Large excess | Mid N | Mid excess | Small N | Small excess | Other N | Other excess | Sub-$1 excess(w) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `high85_trend200_mom` | 2,359 | +6.2% | 1,569 | +5.0% | 2,251 | +2.1% | 2,602 | +10.2% | +1.0% |
| `high80_trend200` | 2,750 | +5.0% | 1,818 | +1.2% | 2,305 | +1.7% | 2,980 | +10.5% | -0.3% |
| `high85_golden` | 3,928 | +1.4% | 2,556 | +0.6% | 3,305 | +0.7% | 3,794 | +7.9% | -0.8% |
| `vol_scaled_trend` | 651 | -0.4% | 358 | +2.2% | 398 | -3.6% | 613 | +24.2% | -1.0% |
| `high70` | 11,493 | +3.1% | 7,300 | +3.0% | 8,553 | +3.6% | 10,755 | +56.9% | -1.2% |
| `high75` | 16,805 | +0.1% | 10,255 | +0.4% | 11,544 | +2.1% | 13,771 | +44.2% | -2.4% |
| `dma200_85` | 8,764 | +1.7% | 5,364 | +2.7% | 5,879 | +4.2% | 7,425 | +77.5% | -1.5% |
| `high80_rsi40` | 7,556 | -1.9% | 4,341 | +0.1% | 4,673 | +0.4% | 5,293 | +82.2% | -3.0% |

Raw universe baseline (all observations): large -2.6%, mid -3.5%, small -2.3%, other +10.9%. `high85_trend200_mom`, `high80_trend200` and `high85_golden` beat their own universe baseline in large, mid and small names; `vol_scaled_trend` does not in large or small. Winsorised excess by universe is in `robustness_universe.csv`; it is weaker in mid caps for `high80_trend200` (-3.3%) and for `vol_scaled_trend`, so the edge is not uniform.

High cap sensitivity (no trend filter):

| 52W high cap | N | Mean excess | Hit | Nov excess(w) | Nov t | Pos yrs |
|---:|---:|---:|---:|---:|---:|---:|
| 70.0% | 38,101 | -0.8% | 63.5% | +2.3% | 1.26 | 10/16 |
| 75.0% | 52,375 | -2.1% | 63.7% | +1.1% | 0.75 | 10/16 |
| 77.5% | 61,148 | -2.6% | 64.0% | +0.8% | 0.58 | 10/16 |
| 80.0% | 71,184 | -3.0% | 64.2% | +0.2% | 0.15 | 9/16 |
| 82.5% | 82,877 | -3.3% | 64.4% | -0.4% | -0.35 | 8/16 |
| 85.0% | 96,409 | -3.5% | 64.5% | -0.4% | -0.38 | 8/16 |
| 87.5% | 112,283 | -3.7% | 64.8% | -0.8% | -0.77 | 7/16 |
| 90.0% | 130,311 | -3.7% | 64.9% | -0.9% | -0.99 | 8/16 |
| 92.5% | 151,236 | -3.8% | 65.1% | -1.0% | -1.26 | 8/16 |
| 95.0% | 175,539 | -3.7% | 65.4% | -1.1% | -1.69 | 7/16 |

There is no sharp threshold that proves a safe-buy price. Deeper caps have higher raw returns and higher drawdown risk, and the t-stat never reaches 2.

Year-by-year November winsorised excess for the top candidates:

| Year | high85_trend200_mom | high80_trend200 | high85_golden | vol_scaled_trend | high70 |
|---:|---:|---:|---:|---:|---:|
| 2010 | -8.8% | +7.3% | +1.8% | -2.8% | -12.2% |
| 2011 | +22.7% | -7.5% | +19.7% | +35.2% | +2.1% |
| 2012 | +20.4% | +6.5% | +13.5% | +18.9% | +15.1% |
| 2013 | -10.1% | -5.9% | -12.0% | +12.5% | +6.1% |
| 2014 | -16.2% | -8.6% | -20.4% | -7.9% | -5.5% |
| 2015 | +6.9% | +18.3% | +12.8% | +0.4% | +4.5% |
| 2016 | -0.5% | +2.1% | +2.8% | +51.1% | +8.8% |
| 2017 | +13.3% | +6.2% | +6.4% | +5.0% | +5.1% |
| 2018 | +23.6% | +15.7% | +14.6% | +8.5% | -3.2% |
| 2019 | +24.4% | +12.4% | +15.6% | -18.6% | +6.0% |
| 2020 | +13.0% | +4.9% | -2.3% | +20.7% | +10.0% |
| 2021 | +2.2% | +2.5% | +6.3% | +7.9% | -2.9% |
| 2022 | -12.8% | +5.6% | -0.6% | +9.3% | +4.4% |
| 2023 | +7.9% | +1.4% | +7.2% | -4.0% | -7.8% |
| 2024 | +0.4% | -5.2% | +1.2% | +4.3% | +6.8% |
| 2025 | -17.0% | -2.9% | -4.9% | -14.4% | -1.1% |

## 7. Current example names (whole_market_scan snapshot)

The scan fields `Price`, `52W High`, `52W Low` and `200-DMA` are used for the price levels. Saved price history through 2026-12-11 (or 2026-12-23 for UNH) supplies RSI14, 50-day average and 1Y volatility; the scan's 12-1M momentum is used when present. `Frozen safe` is the frozen `Safe Buy / Stop`.

| Ticker | Price | Frozen safe | Frozen safe vs 52W high | Price vs 52W high | 52W high | 200-DMA | 1Y vol | RSI14 | 12-1 mom |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BBY | $92.65 | $95.10 | -11.6% | -13.8% | $107.54 | $80.01 | 39.6% | 43.2 | +49.3% |
| HRB | $48.21 | $71.42 | +21.7% | -17.8% | $58.67 | $41.25 | 49.1% | 51.1 | +26.4% |
| PRDO | $27.77 | $42.07 | +9.3% | -27.9% | $38.50 | $32.22 | 35.5% | 34.2 | +3.5% |
| SAIC | $147.86 | $180.41 | +2.2% | -16.3% | $176.57 | $120.95 | 38.4% | 57.8 | +53.6% |
| BRC | $78.22 | $91.73 | -7.6% | -21.2% | $99.29 | $84.46 | 34.6% | 49.8 | +5.1% |
| UNH | $350.35 | $365.81 | -20.8% | -24.1% | $461.62 | $371.57 | 36.4% | 42.4 | +5.8% |
| EVR | $279.25 | $295.54 | -24.0% | -28.2% | $388.71 | $305.08 | 40.1% | 43.0 | -12.8% |
| MLI | $52.67 | $53.94 | -24.2% | -25.9% | $71.12 | $60.32 | 35.2% | 37.9 | -1.5% |

Method results on these names (safe-buy dollar level and status):

| Ticker | high85_trend200_mom | high80_trend200 | high85_golden | vol_scaled_trend | high70 | high85 (no trend) |
|---|---|---|---|---|---|---|
| BBY | $91.41 — NO SAFE BUY - price above cap | $86.03 — NO SAFE BUY - price above cap | $91.41 — NO SAFE BUY - price above cap | $75.64 — NO SAFE BUY - price above cap | $75.28 — NO SAFE BUY - price above cap | $91.41 — NO SAFE BUY - price above cap |
| HRB | $49.87 — BUY TRIGGER | $46.94 — NO SAFE BUY - price above cap | $49.87 — BUY TRIGGER | $37.05 — NO SAFE BUY - price above cap | $41.07 — NO SAFE BUY - price above cap | $49.87 — BUY TRIGGER |
| PRDO | $32.73 — WAIT - filter fails | $30.80 — WAIT - filter fails | $32.73 — WAIT - filter fails | $28.24 — WAIT - filter fails | $26.95 — NO SAFE BUY - price above cap | $32.73 — BUY TRIGGER |
| SAIC | $150.08 — BUY TRIGGER | $141.26 — NO SAFE BUY - price above cap | $150.08 — BUY TRIGGER | $125.76 — NO SAFE BUY - price above cap | $123.60 — NO SAFE BUY - price above cap | $150.08 — BUY TRIGGER |
| BRC | $84.40 — WAIT - filter fails | $79.43 — WAIT - filter fails | $84.40 — WAIT - filter fails | $73.52 — NO SAFE BUY - price above cap | $69.50 — NO SAFE BUY - price above cap | $84.40 — BUY TRIGGER |
| UNH | $392.38 — WAIT - filter fails | $369.30 — WAIT - filter fails | $392.38 — WAIT - filter fails | $335.58 — NO SAFE BUY - price above cap | $323.13 — NO SAFE BUY - price above cap | $392.38 — BUY TRIGGER |
| EVR | $330.40 — WAIT - filter fails | $310.97 — WAIT - filter fails | $330.40 — WAIT - filter fails | $271.89 — NO SAFE BUY - price above cap | $272.10 — NO SAFE BUY - price above cap | $330.40 — BUY TRIGGER |
| MLI | $60.45 — WAIT - filter fails | $56.90 — WAIT - filter fails | $60.45 — WAIT - filter fails | $52.35 — NO SAFE BUY - price above cap | $49.78 — NO SAFE BUY - price above cap | $60.45 — BUY TRIGGER |

Key example reading:
- BBY: price $92.65 is 13.8% below its $107.54 52W high. The frozen safe buy $95.10 is only 11.6% below the high and $2.45 above the current price. `high85_trend200_mom` caps it at $91.41 (15% below high), so it says **NO SAFE BUY** at today's price. A 20% cap gives $86.03, also NO SAFE BUY. This directly addresses the near-high complaint.
- HRB: frozen $71.42 is 21.7% ABOVE the 52W high ($58.67). `high85_trend200_mom` sets $49.87; price $48.21 is below it, above the 200-DMA and momentum is positive, so it is a BUY TRIGGER. `high80_trend200` sets $46.94, below price, so NO SAFE BUY. `vol_scaled_trend` sets $37.05, NO SAFE BUY.
- SAIC: frozen $180.41 is 2.2% above the 52W high. `high85_trend200_mom` sets $150.08 and triggers; `high80_trend200` sets $141.26 and says NO SAFE BUY. The current price is 16.3% below its high, so the 15% cap barely passes.
- BRC, UNH, EVR, MLI: price is below the 200-day average. The trend-filtered methods say WAIT even when the price is below their cap. This is the falling-knife guard. `high85` without the trend filter triggers all four, but its backtest excess is weak (November excess -0.4%, t -0.38).
- PRDO: price is below the 200-day average; `high85_trend200_mom` says WAIT, while `high85` triggers at $32.73. The trend guard matters.

## 8. Wide-file recent check and limits

The wide file has at most about 400 rows per ticker and starts mostly in 2025. A proxy 6-month check (126-day high, 100-day average, at least 150 rows before 2025-11-28) gives:

| Proxy method | N | Tickers | Mean 6m | Median 6m | Hit 6m | Mean excess 6m |
|---|---:|---:|---:|---:|---:|---:|
| proxy_high90 | 1,414 | 394 | +30.0% | -21.7% | 29.6% | +11.2% |
| proxy_high85 | 1,259 | 359 | +35.2% | -22.3% | 30.3% | +16.1% |
| proxy_high80 | 1,137 | 335 | +40.4% | -23.3% | 31.0% | +21.4% |

The median 6-month return is negative for every proxy method and the mean is distorted by outliers; the 2-year file does not confirm or reject the 2010-2025 results. Do not use it as out-of-sample proof.

Other limits:
- The historical panel has no fair value, safe buy, quality score, or status fields, so it tests price and trend rules only. It cannot test `safe_buy = min(fair_value x margin, price cap)` directly.
- Price-only rules do not know if a business is deteriorating. A 20-30% drawdown can be a value trap. The existing fundamental gates and refined buy-zone confidence are still needed.
- Daily closes only: no volume, no high/low, no intraday fills. A rule that says buy when the close is below a level assumes a fill near that close.
- Survivorship: 1,738 saved tickers include some delisted names, but many missing names have no files. Results are incomplete for dead companies.
- The November cohort t-stat is a rough 16-year test; stocks inside a year are correlated. It is not a formal panel test with clustered errors.

## 9. Recommendation to the main agent

Do not change the frozen buy-zone rule yet. If a price overlay is shown in the app, test it as a non-scoring column like the existing refined buy zone:

1. Keep frozen `Safe Buy / Stop`, `Status`, ranks and alerts unchanged.
2. Add a research safe-buy cap: `min(frozen_safe, 0.85 x 52W high)`, and require `price > 200DMA` and `12-1 momentum > 0` for a BUY TRIGGER; otherwise show WAIT / NO SAFE BUY.
3. Show the reason (`price above 85% high cap`, `below 200DMA`, `negative momentum`, or `no data`). This gives the user a clear 'no safe buy' answer and removes near-high entries like BBY.
4. Use `high80_trend200` as the stricter alternative: it had 9,853 12-month observations, +5.2 points raw excess, 11/16 positive Nov years, t 1.65, and says NO SAFE BUY or WAIT for all eight current examples. `vol_scaled_trend` has a stronger headline but only 2,020 signals; wait for more data before promoting it.
5. Before promotion, test the combination with the fundamental fair-value/refined buy-zone fields on the current snapshot and on future saved scans; this worker cannot test that joint rule historically.

## 10. Machine output files

- `methods_summary.csv`: all 24 methods, 1/3/6/12-month metrics, cohort metrics, halves.
- `baseline.json`: all-observation baseline.
- `robustness_universe.csv`: sub-$1 and universe splits.
- `sensitivity_high_cap.csv`: cap thresholds 70-95%.
- `wide_recent_check.csv`: recent wide-file proxy check.
- `snapshot_examples.csv`: all method results for the eight example names.
- `analyze_out.txt`, `snapshot_out.txt`: logs.

