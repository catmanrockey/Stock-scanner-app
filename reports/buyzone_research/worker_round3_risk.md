# Worker report: risk, sizing, staged entry and exit layer

Date: 2026-12-29. Worker: **risk** (round three). Research only.

This report does NOT change the frozen score, weights, ranks, bucket, buy-zone
rule, alerts, app, panels, `reports/decisions.md` or the frozen record. No
production file was edited. Every result below is exploratory, in-sample on
2010-2025 saved data unless split into train/test, and is **not** a proven
edge or investment advice.

Files written:

- `scratch/worker_round3_risk/run_risk.py` — portfolio simulator, 14
  pre-registered rules, `--check` self-test.
- `scratch/worker_round3_risk/sensitivity.py` — cost, vol-target, position-cap
  and blind-stagger control runs.
- `scratch/worker_round3_risk/snapshot.py` — descriptive current-snapshot
  risk notes.
- `scratch/worker_round3_risk/portfolio_results.csv` — all primary rules x 3
  universes x full/train/test.
- `scratch/worker_round3_risk/annual_returns.csv` — one row per rule,
  universe and entry year.
- `scratch/worker_round3_risk/sensitivity.csv` — 28 sensitivity rows.
- `scratch/worker_round3_risk/snapshot_buyzone_risk.csv`,
  `snapshot_examples_risk.csv`, `snapshot_out.txt`.
- This report.

## 1. Bottom line

1. **No risk algorithm beats the equal-weight baseline return in large caps.**
   Every large-cap rule that de-risks or stages entry earns less compound
   return because it holds cash at 0% or cuts exposure. Mid and small caps
   differ by at most about 0.5 pp (for example `R3` mid 14.17% vs baseline
   13.70%, `C4` mid 14.21% vs 13.70%, `R3` small 18.43% vs 18.32%), which is
   noise, not a reliable return gain. Do not present these as return boosters.
2. **Inverse-volatility position sizing is the clearest risk-adjusted
   improvement.** Weight each name by `1 / 1-year volatility`, cap each at 10%,
   stay fully invested, and review yearly. Large-cap CAGR falls from 16.9% to
   15.6%, but annual volatility falls from 19.5% to 16.0%, worst entry year
   improves from -6.2% to -4.2%, positive years rise from 14/16 to 15/16, and
   return/volatility rises from 0.87 to 0.97. Mid caps have the same CAGR
   (13.7% vs 13.7%) with lower volatility (20.5% vs 23.3%); small caps give up
   2.2 points of CAGR but cut volatility from 29.3% to 25.0%. The gain is
   robust to position caps from 5% to 15% and costs from 0.1% to 0.5% a side.
3. **A portfolio volatility target is a risk-control tool, not a return
   tool.** Scaling total exposure to a 12% ex-ante annual volatility (126-day
   covariance, no leverage, rest in cash) cuts large-cap CAGR to 10.2%, but
   cuts volatility to 10.1% and max drawdown from -34.7% to -26.4%.
   Inverse-vol plus a 12% target gives 10.3% CAGR, 9.3% volatility,
   return/volatility 1.11 and large-cap 15/16 positive years. At a 15% target
   the same combo gives 11.9% CAGR, 10.9% volatility and 1.09 return/volatility.
   Absolute return is still below baseline. Choose a target only for the risk
   level you want.
4. **Staged entry helps drawdowns mostly by holding cash, not by timing.**
   Buying 50% at entry and 50% after three months only if price is above its
   200-day average (R4) lowers large-cap max drawdown from -34.7% to -26.6%,
   but CAGR drops from 16.9% to 12.9% and average invested capital is 72%. A
   blind 50/50 time-stagger control (buy the second half after three months
   with no trend test) has higher CAGR (15.5%) and similar return/volatility
   (0.94 vs 0.92). The 200-day condition did not add clear value over just
   averaging in. The dip-plus-confirmation stage (R5) holds only 53% invested
   on average and earns 8.9% CAGR; it is mostly a cash strategy.
5. **Hard 200-day trend exits and a 20% portfolio drawdown stop hurt returns
   badly in this sample.** Monthly close below 200DMA (exit next close) cuts
   large-cap CAGR to 7.4%, and a 20% portfolio drawdown stop cuts CAGR to
   14.8% while raising worst-year loss to -17.4%; both missed rebounds after
   selling. The two-month confirmation exit is less bad (11.2% CAGR, -19.0%
   max drawdown) but still worse than baseline risk-adjusted return.
6. **Conviction (score-rank) weighting does not help; trimming winners above
   1.5x target weight gives a small risk reduction; the multi-layer combos
   become too conservative.** Large-cap max position cap 10% and 1.5x trim
   lower volatility slightly at about 1 point of CAGR. The full combos
   (inverse-vol + vol target + trend exit) end near 4.4% or 3.9% CAGR with
   7.2% or 5.2% annual volatility and only 40% or 28% invested. Do not stack
   all layers.
7. **Costs and sample limits matter.** At 0.5% per side, the baseline pays
   about 1.1 points a year in costs (CAGR 16.9% vs 18.1% at zero cost). The
   zero-cost baseline matches the saved `reports/sell_rules.md` hold rule
   (+18.0%), so the simulator is consistent with the earlier work.
8. **Thesis/valuation exits cannot be tested with saved data.** There is no
   historical fair-value, analyst-target or frozen-status path. Do not claim
   those exits were backtested. Section 6 gives a forward test design.

## 2. What was already tested (not repeated here)

`reports/buyzone_research/WHAT_WE_TRIED.md` was read in full. Prior work
already tested fixed stops (-7.5% to -30%), trailing stops (-10% to -30%),
profit targets (+20% to +50%), half-trim at +25%, 3/6/9-month time exits, and
combined stop/target rules on the same frozen-mix trades
(`reports/buyzone_research/sell_rules_extended.md`). None beat hold. Those
results are cited, not repeated.

Prior workers also tested static price caps, off-high filters, 200DMA and
momentum **as buy selection gates**, hard AND-gate composites, 13F/news/
insider/short signals, and snapshot analyst ceilings. This worker tests a
different layer: **portfolio construction and path management after an entry
signal** (weights, staging, exits, rebalancing, drawdown control, costs).

## 3. Proxy, data and test design

There is no historical frozen buy-zone path in the saved data. The proxy
entry is the same one used by `tools/sell_rules.py` and the extended sell-rule
report:

- Each July, take the best fifth of the saved annual panel by the frozen
  four-signal mix (book/market + gross profit/assets + accruals + Ohlson O,
  equal-weight pooled percentile ranks, clipped inputs as in `sell_rules.py`).
- Buy at the first July close and hold for up to 12 months.
- Only trades with at least 252 trading days of saved history before entry
  are in the risk sample (needed for 1-year volatility and 200DMA). This
  leaves **765 large-cap trades (2010-2025, 16 cohorts), 300 mid-cap trades
  (2012-2025, 14 cohorts) and 337 small-cap trades (2012-2025, 14 cohorts)**.
  The full sell-rule large sample is 777 trades; the 12 omitted have too
  little pre-entry history. All rules use the same risk sample so differences
  are due to the rules, not the names.
- Prices are saved daily adjusted closes (`cache/daily_*.csv` and
  `cache/tiingo2_*.csv`, via `sell_rules.load_prices`). Close-only: no
  intraday, volume, open or high/low.
- **Execution rule:** first tranche at the first July close. All other signals
  (staged adds, trims, trend exits, drawdown control) are observed at a close
  and executed at the **next** close. This avoids lookahead and is conservative
  compared with trading at the signal close.
- **Costs:** 0.5% on every buy and every sell (1.0% round trip), deducted from
  the traded amount. Cash earns 0%. Sensitivity runs use 0.0%, 0.1% and 0.25%
  per side. Taxes are not modeled.
- **Metrics:** annual cohort return; CAGR is the compound annual growth of
  those 16 (or 14) cohort returns. Volatility is the standard deviation of
  annual returns. "Sharpe-like" = CAGR / annual volatility with a 0% cash rate
  (not a true Sharpe; no risk-free adjustment). Max drawdown is from the
  chained daily equity curve. Turnover is buy plus sell notional divided by
  starting equity per cohort; cost is average cost drag in points per year.
- **Train/test:** train entry years <= 2017, test entry years >= 2018. All
  primary rules were fixed before looking at results. No threshold was tuned
  on the test period.
- **Sizing:**
  - equal weight = `1 / N` each.
  - inverse vol = `(1 / 1Y vol) / sum`, capped at 10% per name with
    redistribution; cash if the caps sum below 100% (only with very few
    names).
  - conviction tilt = within-cohort score rank linearly scaled to weights
    from 1 to 2, then the same 10% cap.
  - volatility target = estimate 126-day covariance of selected daily returns
    before entry, scale total weights to `min(1, target / ex-ante portfolio
    volatility)`, no leverage; rest in cash. Missing covariance fails closed
    to cash.
  - staged trend = 50% at entry; 50% at first trading date >= entry + 3
    calendar months only if close > 200DMA that day, executed next close;
    otherwise that half stays in cash for the rest of the 12 months.
  - staged dip+confirmation = 50% at entry; 50% at the first month-end in the
    first 9 full months where close <= 90% of entry price **and** close >
    200DMA, executed next close; otherwise cash.
  - trend exit = at each month-end after the entry month, if close < 200DMA,
    sell the name at the next close and hold cash to the end of the cohort.
    Two-month version needs two consecutive month-end closes below 200DMA.
  - trim winners = at each month-end, if current weight > 1.5x the name's
    entry target weight, trim back to target at the next close; proceeds stay
    in cash. No adds.
  - drawdown control = daily check of portfolio equity against its running
    peak; if drawdown <= -20%, sell all at the next close and hold cash to
    the end of the cohort.

### Pre-registered primary rules (14)

| Rule | Sizing | Entry | Exit / rebalance |
|---|---|---|---|
| `B0_equal_hold` | equal | 100% at entry | hold 12 months |
| `R1_inverse_vol_hold` | inverse 1Y vol, 10% cap | 100% at entry | hold |
| `R2_vol_target12_equal` | equal scaled to 12% ex-ante vol | 100% at entry | hold |
| `R3_conviction_tilt_hold` | score-rank 1..2, 10% cap | 100% at entry | hold |
| `R4_staged_trend_50_50` | equal | 50% entry, 50% at +3m if >200DMA | hold |
| `R5_staged_dip_confirm` | equal | 50% entry, 50% if <=-10% and >200DMA | hold |
| `R6_trend_exit_200dma` | equal | 100% at entry | month-end <200DMA -> cash |
| `R7_trend_exit_2m` | equal | 100% at entry | 2 month-ends <200DMA -> cash |
| `R8_trim_winners_1p5x` | equal | 100% at entry | month-end trim >1.5x target |
| `R9_dd_control_20` | equal | 100% at entry | portfolio DD <=-20% -> cash |
| `C1_invvol_voltarget12` | inverse vol then 12% vol target | 100% at entry | hold |
| `C2_invvol_voltarget12_trend` | C1 | 100% at entry | R6 trend exit |
| `C3_staged_trend_voltarget12_trend` | equal + 12% vol target | R4 staged | R6 trend exit |
| `C4_conviction_invvol_hold` | score rank 1..2 divided by 1Y vol, 10% cap | 100% at entry | hold |

Post-hoc sensitivity adds a blind 50/50 time-stagger control
(`R4c_staged_time_control`: second half bought at +3m regardless of trend),
cost variants, vol-target variants (10/12/15/18%) and position-cap variants
(5/10/15%). These are labeled sensitivity, not primary selection rules.

## 4. Main results

### 4.1 Large-cap full period (2010-2025, 765 trades)

CAGR / vol / max DD / worst entry year / return-vol ratio / avg invested.
Costs 0.5% per side.

| Rule | CAGR | Vol | Max DD | Worst yr | R/V | Invested | Turnover | Cost/yr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `B0_equal_hold` | 16.9% | 19.5% | -34.7% | -6.2% | 0.87 | 100% | 2.19 | 1.09% |
| `R1_inverse_vol_hold` | 15.6% | 16.0% | -34.4% | -4.2% | 0.97 | 100% | 2.17 | 1.09% |
| `R2_vol_target12_equal` | 10.2% | 10.1% | -26.4% | -5.3% | 1.01 | 74% | 1.57 | 0.78% |
| `R3_conviction_tilt_hold` | 16.6% | 19.9% | -35.3% | -6.7% | 0.83 | 100% | 2.19 | 1.09% |
| `R4_staged_trend_50_50` | 12.9% | 14.0% | -26.6% | -5.3% | 0.92 | 72% | 1.71 | 0.85% |
| `R5_staged_dip_confirm` | 8.9% | 9.7% | -18.8% | -2.4% | 0.91 | 53% | 1.15 | 0.57% |
| `R6_trend_exit_200dma` | 7.4% | 12.3% | -19.5% | -7.4% | 0.60 | 50% | 2.09 | 1.04% |
| `R7_trend_exit_2m` | 11.2% | 16.3% | -19.0% | -8.2% | 0.69 | 68% | 2.13 | 1.06% |
| `R8_trim_winners_1p5x` | 16.0% | 17.9% | -34.4% | -5.2% | 0.89 | 99% | 2.18 | 1.09% |
| `R9_dd_control_20` | 14.8% | 21.6% | -31.0% | -17.4% | 0.68 | 95% | 2.17 | 1.09% |
| `C1_invvol_voltarget12` | 10.3% | 9.3% | -27.6% | -3.8% | 1.11 | 78% | 1.66 | 0.83% |
| `C2_invvol_voltarget12_trend` | 4.5% | 7.2% | -16.2% | -7.4% | 0.62 | 40% | 1.60 | 0.80% |
| `C3_staged_trend_voltarget12_trend` | 3.9% | 5.2% | -9.2% | -2.8% | 0.75 | 28% | 1.12 | 0.56% |
| `C4_conviction_invvol_hold` | 15.4% | 16.6% | -34.8% | -4.4% | 0.92 | 100% | 2.17 | 1.09% |

Baseline worst year is 2021 (-6.2%). Positive years: baseline 14/16, inverse
vol 15/16, C1 15/16. The baseline's 16.9% CAGR with 0.5% costs matches the
saved no-cost hold rule (+18.0%) after adding back about 1.1 points of cost.

### 4.2 Cross-universe check (full period)

Each cell is CAGR / volatility / max drawdown / return-vol ratio. Large:
2010-2025. Mid and small: 2012-2025.

| Rule | Large | Mid | Small |
|---|---|---|---|
| `B0_equal_hold` | 16.9 / 19.5 / -34.7 / 0.87 | 13.7 / 23.3 / -46.5 / 0.59 | 18.3 / 29.3 / -44.3 / 0.63 |
| `R1_inverse_vol_hold` | 15.6 / 16.0 / -34.4 / 0.97 | 13.7 / 20.5 / -45.0 / 0.67 | 16.1 / 25.0 / -41.8 / 0.65 |
| `R2_vol_target12_equal` | 10.2 / 10.1 / -26.4 / 1.01 | 7.0 / 11.0 / -29.4 / 0.63 | 8.4 / 10.2 / -30.2 / 0.82 |
| `R4_staged_trend_50_50` | 12.9 / 14.0 / -26.6 / 0.92 | 11.3 / 17.3 / -34.1 / 0.65 | 13.1 / 21.2 / -31.7 / 0.62 |
| `R5_staged_dip_confirm` | 8.9 / 9.7 / -18.8 / 0.91 | 7.8 / 11.7 / -26.6 / 0.66 | 10.5 / 15.2 / -23.9 / 0.69 |
| `R6_trend_exit_200dma` | 7.4 / 12.3 / -19.5 / 0.60 | 6.4 / 14.3 / -22.6 / 0.45 | 7.6 / 16.3 / -20.0 / 0.46 |
| `R7_trend_exit_2m` | 11.2 / 16.3 / -19.0 / 0.69 | 10.1 / 18.3 / -25.7 / 0.55 | 10.1 / 20.7 / -23.9 / 0.49 |
| `R8_trim_winners_1p5x` | 16.0 / 17.9 / -34.4 / 0.89 | 13.0 / 21.9 / -44.6 / 0.59 | 17.3 / 25.8 / -41.1 / 0.67 |
| `R9_dd_control_20` | 14.8 / 21.6 / -31.0 / 0.68 | 8.1 / 27.2 / -32.0 / 0.30 | 15.2 / 31.7 / -33.1 / 0.48 |
| `C1_invvol_voltarget12` | 10.3 / 9.3 / -27.6 / 1.11 | 7.9 / 11.3 / -29.5 / 0.70 | 8.0 / 10.3 / -29.5 / 0.77 |
| `C4_conviction_invvol_hold` | 15.4 / 16.6 / -34.8 / 0.92 | 14.2 / 21.5 / -45.8 / 0.66 | 16.3 / 25.4 / -41.3 / 0.64 |

The same pattern holds in all three universes: inverse-vol sizing improves
return/volatility and lowers volatility, vol targeting lowers CAGR and
drawdown, hard trend exits and drawdown control lose the most return. Mid
and small caps are noisier: baseline worst years are -15.2% (mid) and -7.4%
(small); mid has only 14 cohorts and 6 train years.

### 4.3 Train (<=2017) vs test (>=2018)

Each cell is CAGR / volatility / max drawdown / return-vol ratio for the
large-cap panel.

| Rule | Train 2010-2017 | Test 2018-2025 |
|---|---|---|
| `B0_equal_hold` | 19.3 / 14.9 / -21.6 / 1.30 | 14.5 / 24.2 / -34.7 / 0.60 |
| `R1_inverse_vol_hold` | 18.6 / 13.0 / -20.5 / 1.44 | 12.6 / 19.1 / -34.4 / 0.66 |
| `R2_vol_target12_equal` | 14.4 / 9.9 / -20.0 / 1.45 | 6.1 / 8.8 / -26.4 / 0.69 |
| `R4_staged_trend_50_50` | 14.7 / 10.5 / -13.6 / 1.40 | 11.1 / 17.4 / -26.6 / 0.64 |
| `R5_staged_dip_confirm` | 10.0 / 7.5 / -11.3 / 1.33 | 7.8 / 12.0 / -18.8 / 0.65 |
| `R6_trend_exit_200dma` | 7.7 / 10.4 / -19.5 / 0.74 | 7.1 / 14.7 / -17.6 / 0.49 |
| `R7_trend_exit_2m` | 13.0 / 16.0 / -18.8 / 0.81 | 9.5 / 17.5 / -19.0 / 0.54 |
| `R8_trim_winners_1p5x` | 19.0 / 14.8 / -21.4 / 1.28 | 13.1 / 21.3 / -34.4 / 0.61 |
| `R9_dd_control_20` | 19.3 / 14.9 / -21.6 / 1.30 | 10.4 / 27.4 / -31.0 / 0.38 |
| `C1_invvol_voltarget12` | 14.9 / 9.2 / -19.6 / 1.61 | 5.9 / 7.2 / -27.6 / 0.82 |
| `C4_conviction_invvol_hold` | 18.5 / 14.0 / -21.3 / 1.32 | 12.3 / 19.5 / -34.8 / 0.63 |

R1, R2, R4, R5, C1 and C4 improved return/volatility vs baseline in both
large-cap halves; the trend exits R6/R7 and drawdown stop R9 did not. **None
beat baseline CAGR in either half.** The test period has about 24% baseline
volatility vs 15% in train, so risk reduction shows more in drawdown and
volatility than in return.

Paired annual differences vs baseline (mean pp per year, paired t, 16 large
years / 14 mid / 14 small):

| Rule | Large | Mid | Small |
|---|---|---|---|
| `R1_inverse_vol_hold` | -1.7 (t -1.68) | -0.4 (t -0.32) | -2.8 (t -1.82) |
| `R2_vol_target12_equal` | -7.7 (t -2.44) | -8.3 (t -1.95) | -12.3 (t -2.10) |
| `R4_staged_trend_50_50` | -4.7 (t -3.08) | -3.3 (t -1.92) | -6.4 (t -2.83) |
| `R6_trend_exit_200dma` | -10.3 (t -3.60) | -8.4 (t -3.05) | -12.5 (t -3.00) |
| `R8_trim_winners_1p5x` | -1.1 (t -1.22) | -1.0 (t -1.76) | -1.5 (t -1.45) |
| `C1_invvol_voltarget12` | -7.7 (t -2.24) | -7.3 (t -1.62) | -12.7 (t -2.12) |
| `C4_conviction_invvol_hold` | -1.9 (t -1.83) | +0.2 (t +0.22) | -2.5 (t -1.74) |

These are small samples of annual differences; they are descriptive, not a
significance test of a new strategy. No rule shows a reliable return gain.

### 4.4 Blind time-stagger control vs trend-confirmed staging

| Universe | Rule | CAGR | Vol | Max DD | Worst yr | R/V | Invested |
|---|---|---:|---:|---:|---:|---:|---:|
| Large | `R4_staged_trend_50_50` | 12.9% | 14.0% | -26.6% | -5.3% | 0.92 | 72% |
| Large | `R4c_staged_time_control` | 15.5% | 16.5% | -34.9% | -5.5% | 0.94 | 87% |
| Mid | `R4_staged_trend_50_50` | 11.3% | 17.3% | -34.1% | -10.4% | 0.65 | 71% |
| Mid | `R4c_staged_time_control` | 12.5% | 20.0% | -46.6% | -13.8% | 0.62 | 87% |
| Small | `R4_staged_trend_50_50` | 13.1% | 21.2% | -31.7% | -7.5% | 0.62 | 69% |
| Small | `R4c_staged_time_control` | 16.6% | 26.0% | -43.3% | -7.6% | 0.64 | 87% |

The 200-day confirmation avoids some drawdown (large max DD -26.6% vs
-34.9%) but gives up return, and its return/volatility is not better than a
blind stagger in large or small caps. Mid caps favor the trend condition
slightly. This does not prove trend-confirmed staging adds value; it is mostly
a cash-exposure choice.

### 4.5 Sensitivity

Large-cap full-period CAGR / volatility / return-vol ratio:

| Change | Rule | Result |
|---|---|---:|
| Cost 0.0% per side | baseline | 18.1 / 19.7 / 0.92 (matches prior hold 18.0%) |
| Cost 0.1% per side | baseline | 17.8 / 19.7 / 0.91 |
| Cost 0.25% per side | baseline | 17.5 / 19.6 / 0.89 |
| Cost 0.5% per side (primary) | baseline | 16.9 / 19.5 / 0.87 |
| Cost 0.1% per side | R1 inverse vol | 16.5 / 16.1 / 1.02 |
| Cost 0.25% per side | R1 inverse vol | 16.2 / 16.1 / 1.00 |
| Cost 0.5% per side | R1 inverse vol | 15.6 / 16.0 / 0.97 |
| Vol target 10% | R2 equal | 8.8 / 8.9 / 0.99 |
| Vol target 12% (primary) | R2 equal | 10.2 / 10.1 / 1.01 |
| Vol target 15% | R2 equal | 12.0 / 11.9 / 1.00 |
| Vol target 18% | R2 equal | 13.3 / 13.6 / 0.98 |
| Vol target 10% | C1 inverse-vol + target | 8.9 / 8.1 / 1.09 |
| Vol target 12% (primary) | C1 | 10.3 / 9.3 / 1.11 |
| Vol target 15% | C1 | 11.9 / 10.9 / 1.09 |
| Vol target 18% | C1 | 13.0 / 12.1 / 1.08 |
| Position cap 5% | R1 | 15.5 / 15.8 / 0.98 |
| Position cap 10% (primary) | R1 | 15.6 / 16.0 / 0.97 |
| Position cap 15% | R1 | 15.6 / 16.0 / 0.97 |

Cost level shifts levels but not the ranking. Lower vol targets cut both
return and volatility; the return/volatility ratio stays near 1.0-1.1. A 10%
or 15% position cap changes little because the portfolios hold many names.

## 5. Current snapshot (descriptive only, 2026-12-28 scan)

The whole-market scan has 18 `IN BUY ZONE` rows. Using scan fields only:

- **5 of 18 are above their 200-day average:** ACN, BBY, HRB, SAIC, UHS.
- **13 of 18 are below:** ADBE, BRC, ENS, EVR, EZPW, FCFS, HAL, LOPE, MAT,
  MCY, MLI, PRDO, UNH.
- Among the eight familiar examples: BBY, HRB, SAIC are above 200DMA; PRDO,
  UNH, EVR, BRC, MLI are below.
- An illustrative inverse-vol weight using the scan's **3-year** volatility
  as a proxy (not the tested 1-year volatility; no covariance available in
  one scan) ranges from **4.9% to 6.9%** per name; the 10% cap does not bind
  with 18 names. All 18 have 3Y volatility between 28.1% and 39.7%, which is
  high; a volatility target would scale total equity exposure down.
- Under staged-trend entry or trend-exit rules, the 13 below-200DMA names
  would need a WAIT or first-tranche-only note. **Do not turn this into an
  automatic sell signal:** the historical tests above show 200DMA exits hurt
  returns. It is context, not a rule.
- Frozen `Safe Buy / Stop` prices are unchanged. BBY still shows its frozen
  $95.10; this report does not raise or lower it.

## 6. What was not tested / cannot be tested with saved data

- **Thesis or valuation exit** (sell when price > fair value, status leaves
  the buy zone, quality gate fails, or accounting/leverage risk turns red):
  not testable because the saved panels have no historical fair-value,
  analyst-target, quality-status or risk-flag path. Proposed forward rule:
  review a position at each saved scan; if price > frozen Fair Value, or
  frozen status is no longer `IN BUY ZONE`, or `Quality Gate` fails, or a
  hard risk flag turns red, mark it for review/trim. Do not auto-trade and do
  not claim a backtest. Test only after point-in-time history exists.
- **Tax effects:** short-term vs long-term gains, wash sales, lot accounting
  and dividends are not modeled. A monthly or 1.5x trim rule can create
  short-term taxable gains; this is a real cost not in the 0.5% trading cost.
- **Delisted names:** the panel already requires a complete 12-month return;
  delisting coverage is incomplete. A delisted name's price is held flat at
  its last saved close in the simulation, which may understate the final loss.
- **Point-in-time fundamentals:** the annual panel fundamentals may include
  restatements. The buy proxy is not the live frozen rule and not a live
  buy-zone history.
- **Intraday execution/limit orders:** only daily closes are saved. Signals
  execute at the next close. Slippage beyond the flat 0.5% per side is not
  modeled.
- **Regime dependence:** only 16 (large) / 14 (mid, small) cohorts; the test
  period contains the 2018 selloff, 2020 crash and 2022 bear market. Results
  could differ over other cycles. This is not a walk-forward proof of a new
  strategy, and the 14 primary rules x 3 universes plus 28 sensitivity rows
  are many tests; no multiple-testing correction was applied at the portfolio
  level. Treat everything here as exploratory.
- **Leverage:** volatility targeting is capped at 100% exposure. A levered
  version was not tested; leverage would add borrowing costs and gap risk.

## 7. Concrete risk-layer algorithms that could work with value selection

These are research suggestions for a **separate** risk layer beside the frozen
rule. They must never change the frozen score, rank or safe buy, and they are
not proven to add return.

### Algorithm A (recommended first test): inverse-volatility core sizing

- **Formula:** for the names already selected by the value/buy-zone rule,
  `raw_i = 1 / annualized_vol_i` (1-year daily returns, at least 120-252 days
  of history), normalize to 100%, cap each name at 10% of equity and
  redistribute the excess; if caps sum below 100%, hold the rest in cash. No
  leverage. Review/rebalance at the normal annual (or scan) review.
- **Why:** in all three universes it lowered volatility and improved
  return/volatility, with lower worst-year loss. It never touches which names
  are selected or the frozen safe-buy price.
- **Exact evidence:** large 16.9% -> 15.6% CAGR, 19.5% -> 16.0% vol, worst
  -6.2% -> -4.2%, R/V 0.87 -> 0.97; mid 13.7% -> 13.7% CAGR, 23.3% -> 20.5%
  vol, R/V 0.59 -> 0.67; small 18.3% -> 16.1% CAGR, 29.3% -> 25.0% vol,
  R/V 0.63 -> 0.65. Robust to 5-15% caps and 0.1-0.5% costs.
- **What proves it wrong:** inverse-vol underperforms equal weight on
  return/volatility in the forward record, or the risk reduction disappears
  after taxes and real fills, or it depends on one or two years.

### Algorithm B (defensive option): inverse-vol plus a 15% (or 12%) volatility target

- **Formula:** compute Algorithm A weights, estimate 126-day covariance of
  selected daily returns, `exposure = min(1, target_vol / sqrt(w' Σ w))`,
  multiply all weights by exposure, rest in cash. No leverage. Suggested
  starting targets: 15% for a moderate risk cut, 12% for a defensive posture.
- **Why:** if the investor wants a known portfolio risk level, this is a clear
  rule. At 15% target with inverse-vol: large 11.9% CAGR, 10.9% vol, 1.09
  R/V, 88% average invested. At 12%: 10.3% CAGR, 9.3% vol, 1.11 R/V, 78%
  invested. Equal-weight target versions are similar but a little lower R/V.
- **What proves it wrong:** cash drag or frequent exposure changes make the
  realized risk/return worse than simply holding cash/bonds alongside the
  baseline, or the covariance estimate is unstable in forward data.
- **Not recommended as a return booster:** absolute CAGR is much lower than
  baseline. Use only if lower drawdown is the goal.

### Algorithm C (entry-risk option): trend-confirmed half staging

- **Formula:** at a new buy-zone entry, invest 50% of the intended position;
  invest the other 50% only at the first close at least 3 calendar months
  later if price > 200-day average; otherwise keep that half in cash until the
  next review. Optional deeper stage: second half only if price is at least
  10% below entry AND above 200DMA within the first 9 months.
- **Why:** reduces drawdowns/max loss (large max DD -26.6% vs -34.7%) and
  gives a rule for uncertain entries. But most of the benefit is from holding
  cash: a blind 50/50 time stagger had higher CAGR and similar R/V. Use it for
  behavior/risk control, not as a return edge.
- **What proves it wrong:** forward record shows trend staging no better than
  blind time staggering, or the cash drag costs more than the drawdown saving.

### Algorithm D (optional maintenance): monthly winner trim at 1.5x target

- **Formula:** at each month-end, if a position's weight is above 1.5 times
  its target entry weight, trim it back to target weight; hold proceeds in
  cash. No adds.
- **Why:** small reduction in concentration and volatility (large 19.5% ->
  17.9% vol, R/V 0.87 -> 0.89, CAGR -0.9 pp) with almost no extra turnover;
  modest in mid/small.
- **What proves it wrong:** taxes and bid-ask costs erase the small risk
  benefit, or it cuts winners that keep running.

### Do not use these as hard rules from this study

- **Monthly close below 200DMA exit** (R6): 7.4% CAGR vs 16.9%, whipsaw.
- **Two-month 200DMA exit** (R7): lower drawdown but still below baseline R/V.
- **20% portfolio drawdown stop** (R9): CAGR 14.8%, worst year -17.4%; sells
  near lows and raises volatility.
- **Conviction/score weighting** (R3): no improvement, worse positive-year
  rate (12/16 vs 14/16).
- **Stacking all layers** (C2/C3): ends at 3.9-4.5% CAGR and 28-40% invested;
  too conservative to meet the goal.

### Suggested evidence bar before showing a risk layer as more than research

1. Forward-test Algorithm A and B on real saved scan entries (not the July
   panel proxy) with real fills, costs and taxes.
2. Require improvement in return/volatility and drawdown in both new halves
   and in at least large and mid caps, with the exact pre-registered rules.
3. Keep `NO SAFE BUY`/`WAIT` available; never raise the frozen safe buy.
4. Do not change frozen status, ranks, alerts or `decisions.md` based on this
   report.

## 8. Checks and reproduction

```bash
/tmp/venv/bin/python scratch/worker_round3_risk/run_risk.py --check
/tmp/venv/bin/python scratch/worker_round3_risk/run_risk.py --universes large,mid,small
/tmp/venv/bin/python scratch/worker_round3_risk/sensitivity.py
/tmp/venv/bin/python scratch/worker_round3_risk/snapshot.py
```

- `run_risk.py --check`: PASS (hand-worked weights, cost round trip, staged
  entry and trend-exit cases).
- `run_risk.py --universes large,mid,small`: PASS, wrote
  `portfolio_results.csv` and `annual_returns.csv`.
- `sensitivity.py`: PASS, wrote 28 rows to `sensitivity.csv`.
- `snapshot.py`: PASS, wrote the two snapshot CSVs and `snapshot_out.txt`.
- The zero-cost baseline reproduces the saved 18.0% hold result, a cross-check
  that the simulator's trade construction and returns are consistent with the
  earlier sell-rule work.

## 9. Files and what is left undone

Written:
- `reports/buyzone_research/worker_round3_risk.md`
- `scratch/worker_round3_risk/run_risk.py`
- `scratch/worker_round3_risk/sensitivity.py`
- `scratch/worker_round3_risk/snapshot.py`
- `scratch/worker_round3_risk/portfolio_results.csv`
- `scratch/worker_round3_risk/annual_returns.csv`
- `scratch/worker_round3_risk/sensitivity.csv`
- `scratch/worker_round3_risk/snapshot_buyzone_risk.csv`
- `scratch/worker_round3_risk/snapshot_examples_risk.csv`
- `scratch/worker_round3_risk/snapshot_out.txt`

Not done (needs data or other owners): point-in-time fundamentals, historical
fair-value/status path, survival/delisting returns, tax modeling, and a
forward record with real scan entries. No production files, frozen scores,
ranks, buy-zone rules, alerts, `decisions.md` or existing reports were changed.
