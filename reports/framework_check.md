# Triple check of the two note systems against this repo

Date: 2026-12-15. Freeze in force (`reports/decisions.md`): no new score or weight tests on the 2010-2025 panel. Nothing in this audit changes a score, rank, bucket or buy zone.

## Status counts

| Status | Items | Meaning |
|---|---:|---|
| Have | 6 | Built and covered by a hand-worked self-test |
| Partial | 24 | A related piece exists, but not the full rule |
| Missing | 5 | Could be built with data already here, but is not built |
| Blocked | 19 | Needs data that is not saved, a paid source, or the freeze |
| **Total** | **54** | Every bullet in both note systems |

## Data facts checked on 2026-12-15

- Saved price files: **1,947**; columns found: `adjClose, close, date, splitFactor`.
- OHLCV columns in saved price files: **none**.
- Whole market scan: **6,537** rows and **125** columns.
- Columns the QVMT notes need but the scan does not have: **Net Debt / EBITDA, Net Debt/EBITDA, Dollar Volume, ADV, Volume, RSI, ATR, VWAP, Z-Score, PEGY, 5Y EPS Growth**.
- Useful columns present: ROIC Spread % (6,213), Cash Conv % (2,289), EV / EBIT (2,459), FCF/EV % (6,172), 200 Trend (6,537), Next Earnings (3,744).

## What was added this pass

| File | What it does | Self-test |
|---|---|---|
| `tools/position_sizing.py` | Stop-risk share formula, discrete and continuous Quarter-Kelly, gap-adjusted risk, 15% / 1.5% caps. Used in the single-stock audit expander. | `--check` hand-worked cases |
| `tools/qvmt_check.py` | Four QVMT Engine 1 quality gates for one stock, using saved audit fields; dollar volume stays Unknown. Shown in the single-stock audit expander. | `--check` hand-worked cases |
| `tools/pair_analysis.py` | OLS hedge ratio, ADF statistic at the 5% critical value, OU half-life, 1-15 day rule. No score, no backtest. | `--check` synthetic pair; CLI `--a XOM --b CVX` run live |
| `tools/figurewell_pit.py` | Free Figurewell SEC XBRL facts with acceptance time and first-reported versus restated values. No key, no card, cache 12 hours. | `--check` offline fake reply; `--report` live probe |
| `tools/technical_context.py` | Close-only RSI(14) cross above 40 after a dip, 20-day Z-score, 200-DMA and 50-DMA slope for one saved ticker. | `--check` hand-worked cases; CLI `--ticker AAPL` run live |
| `reports/free_data_guide.md` | Clear no-card steps for every free source and what still needs payment. | Read by owner |

## Full item matrix

| # | Area | Requirement in the notes | Status | What the repo has now | Still missing or blocked |
|---:|---|---|---|---|---|
| 1 | 1 Universe | ADV above 1,000,000 shares and bid-ask spread below 0.05% | Blocked | 1,947 saved price files hold only adjClose, close, date, splitFactor; OHLCV columns found: none. | No volume, bid or ask in saved data, so this liquidity screen cannot be run. |
| 2 | 1 Universe | Pair assets in the same sub-industry or index family | Partial | Scan has Sector (6,537 filled) and Industry (6,537 filled) across 6,537 rows; tools/pair_analysis.py compares any two saved tickers. | No automatic pair matcher and no futures or index-family data (an XLE/CVX pair mixes an ETF and a stock). |
| 3 | 1 Universe | Hedge ratio by OLS: P_A = alpha + beta * P_B + spread | Have | tools/pair_analysis.py ols_hedge_ratio. Live XOM/CVX: beta 0.701, alpha 2.900, R2 0.905 over 4,514 days. | Uses adjusted close only; no intraday prices. |
| 4 | 1 Universe | Cointegration ADF test; reject when p-value is at or above 0.05 | Partial | tools/pair_analysis.py adf_test: ADF statistic, lag by AIC, 5% critical value -2.86. Live XOM/CVX -2.340 (not rejected). | No exact p-value: scipy and statsmodels are not installed; the large-sample 5% critical value is used. |
| 5 | 1 Universe | Ornstein-Uhlenbeck half-life -ln(2)/theta, require 1 to 15 days | Have | tools/pair_analysis.py half_life and half_life_pass. Live XOM/CVX: 296.78 days, fails the 1-15 day rule. | Half-life uses the same close series; no transaction-cost or liquidity check. |
| 6 | 2 Testing | 70% in-sample and 30% out-of-sample split | Partial | robustness.py walk_forward uses 2010-2016 train / 2017-2020 test and 2010-2020 train / 2021-2025 test. | No 70/30 split; existing splits are fixed time halves and walk-forward windows. |
| 7 | 2 Testing | Friction: commissions, exchange fees, 1-2 ticks slippage per fill | Partial | custom_backtest.py default cost is 10 bp a side, so 20 bp a round trip; sensitivity.py has a cost ladder. | Fixed basis points only; no commissions, exchange fees, tick slippage, order size or fill model. |
| 8 | 2 Testing | Rolling walk-forward windows with Walk-Forward Efficiency above 0.50 | Partial | robustness.py walk_forward has two windows and reports train and test spreads; published record is 0 of 2 passed. | No Walk-Forward Efficiency metric or 0.50 threshold is computed. |
| 9 | 2 Testing | Monte Carlo: randomise trade order 1,000+ times; 95th percentile Max Drawdown within limits | Partial | robustness.py bootstrap resamples the 16 yearly spreads 2,000 times and reports the 5-95 interval of compounded spread. | No trade-order randomisation, no Max Drawdown calculation and no 95th percentile drawdown limit. |
| 10 | 2 Testing | Out-of-sample Sharpe above 1.5, Sortino above 2.0, positive expectancy | Missing | robustness.py computes Sharpe and deflated Sharpe. custom_backtest.py reports spread and beat rates. | No Sortino, no expectancy and no 1.5 / 2.0 pass thresholds. |
| 11 | 2 Testing | Forward paper test: simulated routing for 30+ days and fill latency check | Partial | A forward alert record exists (reports/record.md) from live scans started in December 2026. | No 30+ day simulated order routing, no fill model and no fill-latency measurement. |
| 12 | 3 Buy zones | Tight 2-to-5 candle base, then impulse above 2x ATR breaking a swing high | Blocked | Saved price files have no open, high, low or volume (1,947 files; columns adjClose, close, date, splitFactor). | No candles or ATR in saved data. App buy zone is a fair-value Safe Buy, not a candle demand zone. |
| 13 | 3 Buy zones | Statistical confirmation: Z <= -2.0, VAL, or Anchored VWAP -2 SD | Blocked | technical_context.py computes a 20-day close Z-score for one stock; investor_methods.py has a cross-sectional z-score. | Cannot test the note's Z <= -2.0, VAL or anchored VWAP -2 SD inside a zone; no volume, OHLC or intraday data. |
| 14 | 3 Buy zones | Liquidity sweep: wick below prior equal lows, then reclaim the zone | Blocked | No wick, intraday or low-price data is saved. | Cannot detect equal lows, sweeps or reclaims. |
| 15 | 3 Buy zones | Freshness: trade only the 1st retest; reduce or skip after 2+ touches | Blocked | No zone or touch history is saved. | Needs OHLC or intraday data to count zone touches. |
| 16 | 3 Buy zones | Invalidated if a full candle body closes below Zone Bottom - (0.5 * ATR) | Blocked | No OHLC or ATR saved. | Cannot compute zone bottom, ATR or body close invalidation. |
| 17 | 4 Sell zones | Tight 2-to-5 candle base, then impulse below 2x ATR breaking a swing low | Blocked | No OHLC or volume saved; app sell discipline uses fundamentals and fair value, not supply zones. | Needs candles and ATR. |
| 18 | 4 Sell zones | Statistical confirmation: Z >= +2.0, VAH, or Anchored VWAP +2 SD | Blocked | No time-series Z, volume profile, VAH or anchored VWAP. | Needs volume and intraday or OHLC data. |
| 19 | 4 Sell zones | Liquidity sweep: wick above prior equal highs, then rejection back into the zone | Blocked | No high or wick data saved. | Cannot detect equal highs, sweeps or rejection. |
| 20 | 4 Sell zones | Freshness: trade only the 1st retest; skip zones mitigated multiple times | Blocked | No zone or touch history saved. | Needs OHLC or intraday data to count touches. |
| 21 | 4 Sell zones | Invalidated if a full candle body closes above Zone Top + (0.5 * ATR) | Blocked | No OHLC or ATR saved. | Cannot compute zone top, ATR or body close invalidation. |
| 22 | 5 Execution | Position size: Shares = (Account Equity * Risk % per Trade) / abs(Entry - Hard Stop) | Have | tools/position_sizing.py stop_based_size and the single-stock audit expander. Hand check: $100,000 equity, 1% risk, $100 entry, $90 stop = 100 shares. | Long positions only; no short sizing. |
| 23 | 5 Execution | Resting limit orders inside the top or bottom quartile of the zone; VWAP/TWAP slices | Missing | No broker or order-routing code. App shows saved prices and a valuation buy zone only. | No zone quartile, VWAP/TWAP, volume or broker integration. |
| 24 | 5 Execution | Hard stop outside the ATR-padded zone boundary immediately on entry | Partial | Position sizing accepts a stop price; app holdings have a manual STOP_LOSS_PCT and a 7.5% tactical cost stop. | No ATR-padded zone boundary and no live stop order placement. |
| 25 | 5 Execution | Scale 50% at mean equilibrium (Z = 0 or POC); trail the other 50% to the opposing zone | Partial | App has Trim / Overvalued discipline; sell_rules.py tests fixed targets and trailing stops. | No POC, Z = 0 equilibrium, opposing zone or coded 50/50 scale-out rule. |
| 26 | QVMT E1 Quality | ROIC = NOPAT / (Total Debt + Equity - Cash) at or above 15% | Partial | Live audit has roic_pct; new qvmt_check.py shows Pass/Fail per stock. Scan has ROIC Spread % for 6,213 of 6,537 rows. | Score tests use ROIC spread bands, not this 15% gate. No QVMT universe gate. |
| 27 | QVMT E1 Quality | Cash conversion: Free Cash Flow / Net Income at or above 0.80 | Partial | Scan has Cash Conv % for 2,289 rows; scoring uses CFO or FCF fallback / NI with 0.90 and 0.70 bands. qvmt_check.py uses exact FCF / NI for one stock. | Different definition in the screen and no 0.80 universe gate. |
| 28 | QVMT E1 Quality | Net Debt / EBITDA at or below 2.5x | Partial | Live audit dict holds net_debt_ebitda and qvmt_check.py checks 2.5x; existing leverage gate is only above 4x. | Whole scan column is absent; no universe-level 2.5x gate. |
| 29 | QVMT E1 Quality | Average daily dollar volume at or above $20,000,000 | Blocked | qvmt_check.py accepts a dollar volume input and otherwise shows Unknown. | No volume or dollar volume in saved prices or the whole scan; gate cannot be checked. |
| 30 | QVMT E2 Score | Earnings Yield = EBIT / Enterprise Value (higher is better) | Partial | Scan has EV / EBIT for 2,459 rows; the inverse is EBIT / EV. No EBIT / EV column is ranked. | Not ranked, not percentile-scored; missing EBIT or EV keeps it blank. |
| 31 | QVMT E2 Score | Free Cash Flow Yield = FCF / Market Cap (higher is better) | Partial | Scan has FCF/EV % for 6,172 rows; it uses enterprise value, not market cap. | Not FCF / market cap and not ranked. |
| 32 | QVMT E2 Score | PEGY = P/E / (5-year expected EPS growth % + dividend yield %), target below 1.2 | Blocked | Scan has P/E (3,700), Div Yield % (2,103) and EPS Growth % (2,799) rows. | No 5-year expected EPS growth and no PEGY in saved data; paid estimates are needed. |
| 33 | QVMT E2 Score | Composite = 0.40 Rank_EY + 0.35 Rank_FCFY + 0.25 Rank_PEGY; keep top 20% (score >= 80) | Blocked | No QVMT composite is built; the frozen method uses a different 4-signal mix. | Needs the missing EY, FCFY and PEGY inputs plus a point-in-time panel; the freeze blocks new weight or score tests. |
| 34 | QVMT E3 Entry | Macro trend filter: Price > 200-day SMA, or 50-day SMA slopes up | Partial | technical_context.py trend_filter computes both legs from saved closes for one stock. Scan has 200-DMA for 6,015 rows and 200 Trend for 6,537 rows. | Not applied as a universe entry filter or in the app; no 50-day slope column in the scan. |
| 35 | QVMT E3 Entry | Fresh demand zone plus >= 1 trigger: anchored VWAP -1 to -2 SD, 20-day Z <= -1.5, or RSI(14) below 40 then above 40 | Partial | technical_context.py computes 20-day Z (population SD) and RSI(14) dip below 40 then cross above 40 from saved closes for one stock. | Demand zones and anchored VWAP still need OHLC, volume and intraday data; no zone found and no trigger used for entry. |
| 36 | QVMT E3 Entry | Hard stop = Zone Bottom - 1.0 * ATR_14; minimum reward-to-risk >= 3.0 | Blocked | No zone bottom or ATR_14 in saved data; app has fair value and stop price but not this formula. | Needs OHLC data for ATR and zones. |
| 37 | QVMT E4 Kelly | Discrete Quarter-Kelly: f* = 0.25 * (p * b - q) / b | Have | tools/position_sizing.py quarter_kelly_discrete and app expander. Hand check: p 0.55, b 2.5 gives 9.25% of equity. | Uses win rate and payoff inputs from the user; the app runs no backtest to estimate them. |
| 38 | QVMT E4 Kelly | Continuous Quarter-Kelly: w = 0.25 * (mu - r_f) / sigma^2 | Have | tools/position_sizing.py quarter_kelly_continuous and app expander. Hand check: 12% mu, 4.5% rf, 25% vol gives raw 30%, capped to 15%. | Uses sample variance from the user's volatility input, not GARCH. |
| 39 | QVMT E4 Kelly | Hard guardrails: max single position 10% to 15%; max stop risk 1.0% to 1.5% of equity | Have | Both helpers default to a 15% position cap and a 1.5% risk cap; the app uses these defaults. Hand checks pass. | Single-position checks only; no portfolio-level exposure or correlation cap. |
| 40 | QVMT E5 Sell | Hard stop: sell 100% immediately if daily close < Stop Price | Partial | App holdings support STOP_LOSS_PCT in secrets and a 7.5% tactical cost stop; sell_rules.py tests monthly-close stops. | No per-position saved stop price, no daily stop monitor and no automatic sell. |
| 41 | QVMT E5 Sell | Fundamental decay: sell 100% on quarterly earnings if ROIC < 12% or Net Debt/EBITDA > 3.5x | Partial | sell_discipline() flags negative ROIC spread, debt danger and accrual flags; two flags give Review / Exit Risk. Existing leverage gate is above 4x. | No exact 12% ROIC or 3.5x rule and no quarterly earnings auto-exit. |
| 42 | QVMT E5 Sell | Valuation exhaustion: trim 50% when Composite Score < 40 or Z >= +2.5 | Partial | App gives Trim / Overvalued when price is more than 20% above fair value or FCF/EV yield trails the 10Y yield. | No QVMT score below 40, no Z >= 2.5 rule and no fixed 50% trim size. |
| 43 | QVMT E5 Sell | Monthly volatility rebalance: recalc Kelly weights; trim winners above 1.5x target; redeploy to Top-20% names in fresh buy zones | Missing | No monthly rebalance, Kelly target weights or Top-20% QVMT list. Holdings are a user-pasted list. | Needs stored positions, target weights, the QVMT score and zone triggers. |
| 44 | QVMT E6 Guards | Fundamental timestamp = SEC filing date + 1 trading day (never fiscal period end) | Partial | Panel rows use facts filed by the cut date, not fiscal period end. institutional_checklist.md records the one-vintage limit. | No +1 trading day lag and no restated vintages; build_panel.py notes 9.1% of company-years later restated by more than 0.5%. |
| 45 | QVMT E6 Guards | Execution timestamp = signal bar close, fill at next bar open (T+1) plus 0.05% slippage | Blocked | Panel rules use July close and next-year returns; custom_backtest.py uses fixed 10 bp a side (20 bp round trip). | No open or next-bar price saved; no T+1 open fill or 0.05% fill slippage; the freeze blocks new backtests. |
| 46 | QVMT E6 Guards | Universe = point-in-time constituents including delisted names with -100% terminal return | Partial | Dated S&P 500 membership spells cover 2010-2025 and include names that left. Reports/institutional_checklist.md lists 150 members without a panel row. | Price series that stops early drops the row instead of charging -100%; 18 membership ends are undated and second spells are missing. |
| 47 | QVMT E6 Guards | Use GARCH(1,1) conditional variance in the Kelly denominator | Blocked | No GARCH code. .venv has no arch, statsmodels or scipy; continuous Kelly uses the squared input volatility. | Needs a GARCH implementation or library plus a clean daily return history. |
| 48 | QVMT E6 Guards | Macro circuit breaker: benchmark below 200-DMA cuts c from 0.25 to 0.10 and raises entry Z from -1.5 to -2.2 | Partial | Macro panel shows SPX vs DMA, VIX, high-yield spread and a cash cushion. | No link from the regime to Kelly c or an entry Z threshold. |
| 49 | QVMT E6 Guards | Earnings lockout: no new tactical entries within 5 trading days before earnings; close or hedge swings before after-hours prints | Partial | Scan has Next Earnings dates for 3,744 of 6,537 rows and the audit shows the next date. | No 5-day lockout, after-hours rule or trade-level earnings block. |
| 50 | QVMT E6 Guards | Gap-adjusted risk = max(Entry - Stop, 0.75 * Max Overnight Gap over 3 years) | Partial | tools/position_sizing.py gap_adjusted_risk implements the formula and hand checks pass (entry 100, stop 90, max gap 20 gives 15.0). | No overnight gap history is saved (no open or previous close fields), and the app sizing box uses stop distance. |
| 51 | QVMT E6 Guards | Zone confirmation: require 15m/1H bullish structure shift or positive CVD inside the higher-timeframe zone | Blocked | No intraday bars or cumulative volume delta saved. | Needs intraday OHLCV and volume-delta data. |
| 52 | QVMT E6 Guards | Zone expiration: delete untested zone after 25 bars, or after price rallies more than 3.0 * ATR away | Blocked | No zones, bars or ATR saved in the project data. | Needs OHLCV to track bars since a zone formed and ATR. |
| 53 | QVMT E6 Guards | Tax routing: IRA/Roth for high-turnover swing and pair trades; taxable for low-turnover Quality-Value; 366-day hold on winners | Missing | App holdings store ticker, shares and average cost only; no account type, tax lots or holding period. | No account routing, 366-day hold flag or tax-lot tracking. |
| 54 | QVMT E6 Guards | 31-day wash-sale re-entry block after a loss is sold | Missing | No wash-sale tracker or re-entry block. | Needs sale history with loss dates and account type. |

## What is added but not a full entry rule

- `technical_context.py` covers two of the three statistical triggers (20-day Z and RSI(14)) and the macro trend leg, using saved closes. The demand zone, anchored VWAP, VAL/VAH and volume-based triggers still need data that is not saved. These values are context only and do not fire trades.
- `pair_analysis.py` covers the hedge ratio and half-life and gives an ADF statistic at the 5% critical value, but no exact p-value and no liquidity screen. No pair is ranked or traded.
- `qvmt_check.py` covers three of the four QVMT quality gates for one stock. Dollar volume stays Unknown until volume data exists.
- `position_sizing.py` covers both Quarter-Kelly formulas, the stop-risk share formula and the gap-risk formula. The app expander shows them, but it does not estimate win rates, place orders or store positions.

## What is blocked, and what would unblock it

1. **Volume, bid-ask, OHLC and intraday data.** This blocks the pair liquidity screen, all candle demand and supply zones, ATR stops, VWAP, VAL/VAH, CVD, 15m/1H confirmation, zone freshness, zone expiration and gap-adjusted sizing. Free daily OHLCV from Yahoo or Stooq covers current names only; delisted history is missing. The notes' own screen also needs live bid-ask, which only a broker feed provides.
2. **Whole-scan Net Debt / EBITDA and dollar volume.** Both are computed for one live stock in the audit, not saved in the 6,537-row scan. Re-auditing every name would take a long run and still needs volume data.
3. **Five-year expected EPS growth.** No free source tested gives this for the whole universe; PEGY and the QVMT composite need it.
4. **Freeze and point-in-time data.** New QVMT weights, rankings, 70/30 tests or T+1 open fills would be new backtests on the frozen 2010-2025 panel. Figurewell is a promising free point-in-time source, but coverage and restatement handling need a larger test before the owner considers lifting the freeze.
5. **GARCH and tax routing.** GARCH is not in `.venv` and needs a clean daily return series. Tax routing needs account type, tax lots and sale history, which the app does not store.

## Sources checked

- Figurewell API: live, no key, no card. See `reports/figurewell_probe.md`.
- Wisesheets, EODHD Free: docs checked; accounts need the owner's email. Steps are in `reports/free_data_guide.md`.
- Tiingo free Starter (DOW 30 fundamentals on the existing key), SEC EDGAR, FRED and FINRA: no card needed; see the guide.
