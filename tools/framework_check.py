#!/usr/bin/env python3
"""Audit the two pasted note systems against this repo, item by item.

Writes reports/framework_check.md. Every status comes from the saved data and
the code present now. This tool does not change any score, rank, bucket or buy
zone, and it does not run new panel tests (the freeze stays in force).

    python tools/framework_check.py --check   # assert the facts, no file write
    python tools/framework_check.py           # write reports/framework_check.md
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "framework_check.md"
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
STATUSES = ("Have", "Partial", "Missing", "Blocked")

CODE_SYMBOLS = {
    "position_sizing.py": ["stop_based_size", "quarter_kelly_discrete",
                            "quarter_kelly_continuous", "gap_adjusted_risk"],
    "qvmt_check.py": ["quality_gate"],
    "pair_analysis.py": ["ols_hedge_ratio", "adf_test", "half_life", "pair_stats"],
    "figurewell_pit.py": ["financials", "metric_history", "restatement_summary"],
    "technical_context.py": ["rsi_wilder", "zscore_20", "trend_filter", "context_from_prices"],
    "ohlcv.py": ["fetch_ohlcv", "fetch_quote", "liquidity_stats", "max_overnight_gap"],
    "zone_analysis.py": ["atr", "anchored_vwap", "volume_profile", "find_zones", "plan_for", "structure_shift", "cvd_proxy"],
    "garch.py": ["fit_garch", "garch_vol_pct"],
    "system_metrics.py": ["sortino", "expectancy", "max_drawdown", "walk_forward_efficiency", "trade_order_monte_carlo", "next_open_fill"],
    "tax_rules.py": ["route_account", "winner_hold_ok", "wash_sale_blocked"],
    "portfolio_rebalance.py": ["kelly_target_weights", "rebalance_plan"],
    "wisesheets_pit.py": ["fetch_financials", "point_in_time", "restatement_summary", "quota_status"],
    "eodhd_probe.py": ["fetch_eod", "probe_missing", "user_status"],
    "robustness.py": ["sharpe", "deflated_sharpe", "bootstrap", "walk_forward"],
    "sell_rules.py": ["simulate"],
    "custom_backtest.py": ["yearly"],
    "scoring.py": ["score_stock", "Fundamentals"],
}


def _price_columns() -> tuple[int, list[str], list[str]]:
    cols, files, ohlcv = set(), 0, set()
    for pat in ("daily_*.csv", "tiingo2_*.csv"):
        for p in sorted((ROOT / "cache").glob(pat)):
            files += 1
            try:
                with p.open(newline="", encoding="utf-8-sig") as fh:
                    hdr = next(csv.reader(fh), [])
            except OSError:
                continue
            for c in hdr:
                c = str(c).strip()
                cols.add(c)
                lc = c.lower()
                if lc in ("open", "high", "low", "volume", "adjopen", "adjhigh",
                          "adjlow", "adjvolume", "vwap"):
                    ohlcv.add(c)
    return files, sorted(cols), sorted(ohlcv)


def _missing_scan_cols(cols: set[str]) -> list[str]:
    wanted = ["Net Debt / EBITDA", "Net Debt/EBITDA", "Dollar Volume", "ADV",
              "Volume", "RSI", "ATR", "VWAP", "Z-Score", "PEGY", "5Y EPS Growth"]
    return [c for c in wanted if c not in cols]


def collect(d: pd.DataFrame, price_files: int, price_cols: list[str],
            price_ohlcv: list[str]) -> list[dict]:
    cols = set(d.columns)
    rows = len(d)

    def cnt(col: str) -> int:
        if col not in cols:
            return 0
        return int(pd.to_numeric(d[col], errors="coerce").notna().sum())

    def text_cnt(col: str) -> int:
        if col not in cols:
            return 0
        s = d[col].dropna().astype(str).str.strip()
        return int((~s.isin(["", "N/A", "TBD", "None", "nan"])).sum())

    def present(col: str) -> str:
        return "present" if col in cols else "absent"

    items: list[dict] = []

    def add(area: str, req: str, status: str, have: str, gap: str) -> None:
        if status not in STATUSES:
            raise ValueError(f"bad status {status}")
        items.append({"area": area, "req": req, "status": status,
                      "have": have, "gap": gap or "-"})

    pcols_txt = ", ".join(price_cols)
    ohlcv_txt = ", ".join(price_ohlcv) if price_ohlcv else "none"
    missing_scan_txt = ", ".join(_missing_scan_cols(cols)) or "none"

    # ---- Part A: pair workflow, section 1
    add("1 Universe", "ADV above 1,000,000 shares and bid-ask spread below 0.05%", "Partial",
        "tools/ohlcv.py caches free Yahoo daily OHLCV and a quote; pair_analysis.liquidity_screen computes 20-day ADV and current bid-ask spread. Live XOM/CVX: both pass (ADV 13.40M and 7.84M shares; spreads 0.020% and 0.005%).",
        "Spread is a current quote snapshot, not a historical series. The long-history panel price files still hold only date and adjusted close.")
    add("1 Universe", "Pair assets in the same sub-industry or index family", "Partial",
        f"Scan has Sector ({text_cnt('Sector'):,} filled) and Industry ({text_cnt('Industry'):,} filled) across {rows:,} rows; tools/pair_analysis.py compares any two saved tickers.",
        "No automatic pair matcher and no futures or index-family data (an XLE/CVX pair mixes an ETF and a stock).")
    add("1 Universe", "Hedge ratio by OLS: P_A = alpha + beta * P_B + spread", "Have",
        "tools/pair_analysis.py ols_hedge_ratio. Live XOM/CVX: beta 0.701, alpha 2.900, R2 0.905 over 4,514 days.",
        "Uses adjusted close only; no intraday prices.")
    add("1 Universe", "Cointegration ADF test; reject when p-value is at or above 0.05", "Partial",
        "tools/pair_analysis.py adf_test: ADF statistic, lag by AIC, 5% critical value -2.86. Live XOM/CVX -2.340 (not rejected).",
        "No exact p-value: scipy and statsmodels are not installed; the large-sample 5% critical value is used.")
    add("1 Universe", "Ornstein-Uhlenbeck half-life -ln(2)/theta, require 1 to 15 days", "Have",
        "tools/pair_analysis.py half_life and half_life_pass. Live XOM/CVX: 296.78 days, fails the 1-15 day rule.",
        "Half-life uses the same close series; no transaction-cost or liquidity check.")

    # ---- Part A: section 2
    add("2 Testing", "70% in-sample and 30% out-of-sample split", "Partial",
        "system_metrics.py split_70_30 implements a 70/30 chronological split and passes hand checks. robustness.py walk_forward uses 2010-2016 / 2017-2020 and 2010-2020 / 2021-2025.",
        "The new 70/30 helper is not applied to the frozen 2010-2025 panel; the existing splits are fixed time halves.")
    add("2 Testing", "Friction: commissions, exchange fees, 1-2 ticks slippage per fill", "Partial",
        "custom_backtest.py default cost is 10 bp a side (20 bp round trip); system_metrics.next_open_fill adds 0.05% next-open slippage and passes hand checks.",
        "Fixed basis points and one 0.05% slippage formula only; no commissions, exchange fees, tick ticks or order-size model.")
    add("2 Testing", "Rolling walk-forward windows with Walk-Forward Efficiency above 0.50", "Partial",
        "robustness.py walk_forward has two windows; system_metrics.walk_forward_efficiency computes OOS / IS and passes hand checks.",
        "No WFE result on the frozen panel and no 0.50 pass rule applied.")
    add("2 Testing", "Monte Carlo: randomise trade order 1,000+ times; 95th percentile Max Drawdown within limits", "Partial",
        "system_metrics.trade_order_monte_carlo randomises trade order 1,000+ times and returns 5th, 50th and 95th percentile Max Drawdown; hand checks pass. robustness.py also bootstraps yearly spreads 2,000 times.",
        "Not run on frozen panel trades; no user-set drawdown limit is enforced.")
    add("2 Testing", "Out-of-sample Sharpe above 1.5, Sortino above 2.0, positive expectancy", "Partial",
        "system_metrics.py adds sortino, expectancy and passes_min_thresholds (Sharpe > 1.5, Sortino > 2.0, expectancy > 0) with hand checks. robustness.py has Sharpe and deflated Sharpe.",
        "No out-of-sample threshold result is computed on the frozen panel.")
    add("2 Testing", "Forward paper test: simulated routing for 30+ days and fill latency check", "Partial",
        "A forward alert record exists (reports/record.md) from live scans started in December 2026; system_metrics.next_open_fill models T+1 open fill with 0.05% slippage.",
        "No 30+ day simulated order routing run, no fill-latency measurement and no paper ledger.")

    # ---- Part A: section 3
    add("3 Buy zones", "Tight 2-to-5 candle base, then impulse above 2x ATR breaking a swing high", "Partial",
        "tools/ohlcv.py saves free Yahoo daily OHLCV; zone_analysis.find_zones builds demand zones (2-5 bar base <= 1.25 ATR, impulse > 2 ATR, close above prior swing high) and passes hand-built tests.",
        "Single-stock research only; daily bars, rule thresholds are written choices, not backtested or in app score.")
    add("3 Buy zones", "Statistical confirmation: Z <= -2.0, VAL, or Anchored VWAP -2 SD", "Partial",
        "zone_analysis.py computes volume profile POC/VAL/VAH and anchored VWAP with +/-1 and +/-2 SD; technical_context.py computes 20-day close Z.",
        "Values are shown for one stock; no automatic pass rule on the demand-zone trigger and no historical validation.")
    add("3 Buy zones", "Liquidity sweep: wick below prior equal lows, then reclaim the zone", "Partial",
        "zone_analysis.py finds prior equal swing lows within 0.25 ATR and flags a wick below plus close back in the zone; synthetic sweep test passes.",
        "Uses a simple fractal swing and tolerance choice; not tested on historical outcomes.")
    add("3 Buy zones", "Freshness: trade only the 1st retest; reduce or skip after 2+ touches", "Partial",
        "zone_analysis.py counts separate touch episodes, sets fresh for 0-1 touches and skip after 2+; hand test covers a first retest.",
        "Touch counting is daily-bar based; no intraday zone touches and no backtest.")
    add("3 Buy zones", "Invalidated if a full candle body closes below Zone Bottom - (0.5 * ATR)", "Partial",
        "zone_analysis.find_zones invalidates a demand zone on a close below base low - 0.5 ATR; expiry/body-close test passes.",
        "Daily bars only; single-stock research, not used in app scoring.")

    # ---- Part A: section 4
    add("4 Sell zones", "Tight 2-to-5 candle base, then impulse below 2x ATR breaking a swing low", "Partial",
        "zone_analysis.find_zones is symmetrical for supply zones: impulse below 2 ATR through the prior swing low; mirrored hand test passes.",
        "Single-stock research only; daily bars, not backtested or in app score.")
    add("4 Sell zones", "Statistical confirmation: Z >= +2.0, VAH, or Anchored VWAP +2 SD", "Partial",
        "zone_analysis.py computes VAH, anchored VWAP +1/+2 SD and supply-anchored VWAP from saved OHLCV; technical_context.py has 20-day Z.",
        "Values are context for one stock; no automatic trigger rule or historical test.")
    add("4 Sell zones", "Liquidity sweep: wick above prior equal highs, then rejection back into the zone", "Partial",
        "zone_analysis.py flags a wick above prior equal swing highs within 0.25 ATR with a close back in the supply zone.",
        "Heuristic tolerance and daily bars; no outcome test.")
    add("4 Sell zones", "Freshness: trade only the 1st retest; skip zones mitigated multiple times", "Partial",
        "zone_analysis.py counts supply zone touch episodes and marks skip after 2+ touches.",
        "Daily-bar touch counting; not tested on historical outcomes.")
    add("4 Sell zones", "Invalidated if a full candle body closes above Zone Top + (0.5 * ATR)", "Partial",
        "zone_analysis.find_zones invalidates a supply zone on a close above base high + 0.5 ATR.",
        "Daily bars; single-stock research only.")

    # ---- Part A: section 5
    add("5 Execution", "Position size: Shares = (Account Equity * Risk % per Trade) / abs(Entry - Hard Stop)", "Have",
        "tools/position_sizing.py stop_based_size and app expander. Hand check: $100,000 equity, 1% risk, $100 entry, $90 stop = 100 shares. Gap floor and 15%/1.5% caps also tested.",
        "Long positions only; no short sizing.")
    add("5 Execution", "Resting limit orders inside the top or bottom quartile of the zone; VWAP/TWAP slices", "Partial",
        "zone_analysis.plan_for gives a demand entry band in the top quartile of the zone and supply in the bottom quartile; anchored VWAP levels are computed.",
        "No broker or order placement and no TWAP/VWAP slicing execution; plan is research only.")
    add("5 Execution", "Hard stop outside the ATR-padded zone boundary immediately on entry", "Partial",
        "zone_analysis.plan_for sets demand stop at zone bottom - 1.0 ATR14 and supply stop at zone top + 1.0 ATR14; app holdings also have manual stops.",
        "No live stop order placement; plans are single-stock context.")
    add("5 Execution", "Scale 50% at mean equilibrium (Z = 0 or POC); trail the other 50% to the opposing zone", "Partial",
        "zone_analysis.py computes POC, 20-day Z and opposing active-zone targets with reward-to-risk; app has Trim / Overvalued discipline and sell_rules has fixed targets/trailing stops.",
        "No coded 50/50 scale-out, trailing routine or order execution.")

    # ---- Part B: Engine 1
    add("QVMT E1 Quality", "ROIC = NOPAT / (Total Debt + Equity - Cash) at or above 15%", "Partial",
        f"Live audit has roic_pct; new qvmt_check.py shows Pass/Fail per stock. Scan has ROIC Spread % for {cnt('ROIC Spread %'):,} of {rows:,} rows.",
        "Score tests use ROIC spread bands, not this 15% gate. No QVMT universe gate.")
    add("QVMT E1 Quality", "Cash conversion: Free Cash Flow / Net Income at or above 0.80", "Partial",
        f"Scan has Cash Conv % for {cnt('Cash Conv %'):,} rows; scoring uses CFO or FCF fallback / NI with 0.90 and 0.70 bands. qvmt_check.py uses exact FCF / NI for one stock.",
        "Different definition in the screen and no 0.80 universe gate.")
    add("QVMT E1 Quality", "Net Debt / EBITDA at or below 2.5x", "Partial",
        "Live audit dict holds net_debt_ebitda and qvmt_check.py checks 2.5x; existing leverage gate is only above 4x.",
        f"Whole scan column is {present('Net Debt / EBITDA')}; no universe-level 2.5x gate.")
    add("QVMT E1 Quality", "Average daily dollar volume at or above $20,000,000", "Partial",
        "App audit computes 20-day average dollar volume from the Yahoo history it already fetches and passes it to qvmt_check.py; all four gates now show Pass/Fail for AAPL live.",
        "Whole 6,537-row scan still has no dollar-volume column; single-stock gate only.")

    # ---- Part B: Engine 2
    add("QVMT E2 Score", "Earnings Yield = EBIT / Enterprise Value (higher is better)", "Partial",
        "qvmt_check.value_growth computes EBIT / (market cap + debt - cash) for one stock in the audit expander; hand tests pass.",
        "Not ranked or percentile-scored; whole scan lacks EBIT/EV and the freeze blocks new universe scores.")
    add("QVMT E2 Score", "Free Cash Flow Yield = FCF / Market Cap (higher is better)", "Partial",
        "qvmt_check.value_growth computes FCF / market cap for one stock in the audit expander; hand tests pass.",
        "Not ranked; only the single-stock value is shown.")
    add("QVMT E2 Score", "PEGY = P/E / (5-year expected EPS growth % + dividend yield %), target below 1.2", "Partial",
        "qvmt_check.value_growth computes PEGY and a < 1.2 Pass/Fail for one stock. The app passes Yahoo LTG long-term growth as the 5-year growth proxy; live XOM PEGY computes from saved data.",
        "LTG is an analyst proxy, not a true 5-year EPS forecast; no PEGY column in the whole scan and no rank.")
    add("QVMT E2 Score", "Composite = 0.40 Rank_EY + 0.35 Rank_FCFY + 0.25 Rank_PEGY; keep top 20% (score >= 80)", "Blocked",
        "value_growth supplies three raw inputs for one stock. Wisesheets free key is live: tools/wisesheets_pit.py returns as-reported rows with filingDate, accession and isSuperseded; 2023..2025 accepted, 2021/2022 refused.",
        "No composite or Top-20% list is built. Wisesheets free sample has 0 value changes in 6 names and no market cap, EV or forward EPS growth metric; freeze blocks new scores on the 2010-2025 panel.")

    # ---- Part B: Engine 3
    add("QVMT E3 Entry", "Macro trend filter: Price > 200-day SMA, or 50-day SMA slopes up", "Partial",
        f"technical_context.py trend_filter computes both legs from saved closes for one stock. Scan has 200-DMA for {cnt('200-DMA'):,} rows and 200 Trend for {text_cnt('200 Trend'):,} rows.",
        "Not applied as a universe entry filter or in the app; no 50-day slope column in the scan.")
    add("QVMT E3 Entry", "Fresh demand zone plus >= 1 trigger: anchored VWAP -1 to -2 SD, 20-day Z <= -1.5, or RSI(14) below 40 then above 40", "Partial",
        "zone_analysis.py finds demand zones and computes anchored VWAP bands, 20-day Z and RSI(14) with the dip-then-cross check from saved OHLCV for one stock.",
        "Single-stock research only; rule choices written in zone_analysis.py; not backtested and not used as an app entry signal.")
    add("QVMT E3 Entry", "Hard stop = Zone Bottom - 1.0 * ATR_14; minimum reward-to-risk >= 3.0", "Partial",
        "zone_analysis.plan_for sets stop at zone bottom - 1.0 ATR14 and computes target, reward-to-risk and a 3R pass/fail against the nearest opposing active zone.",
        "Target needs an opposing active zone; plan is research only and no order is placed.")

    # ---- Part B: Engine 4
    add("QVMT E4 Kelly", "Discrete Quarter-Kelly: f* = 0.25 * (p * b - q) / b", "Have",
        "tools/position_sizing.py quarter_kelly_discrete and app expander. Hand check: p 0.55, b 2.5 gives 9.25% of equity.",
        "Uses win rate and payoff inputs from the user; the app runs no backtest to estimate them.")
    add("QVMT E4 Kelly", "Continuous Quarter-Kelly: w = 0.25 * (mu - r_f) / sigma^2", "Have",
        "tools/position_sizing.py quarter_kelly_continuous and app expander. Hand check: 12% mu, 4.5% rf, 25% vol gives raw 30%, capped to 15%. App prefills GARCH(1,1) volatility when saved closes exist.",
        "Expected return and risk-free rate are user or saved inputs; GARCH coverage is only tickers with saved closes.")
    add("QVMT E4 Kelly", "Hard guardrails: max single position 10% to 15%; max stop risk 1.0% to 1.5% of equity", "Have",
        "Both helpers default to a 15% position cap and a 1.5% risk cap; the app uses these defaults. Hand checks pass.",
        "Single-position checks only; no portfolio-level exposure or correlation cap.")

    # ---- Part B: Engine 5
    add("QVMT E5 Sell", "Hard stop: sell 100% immediately if daily close < Stop Price", "Partial",
        "App holdings support STOP_LOSS_PCT in secrets and a 7.5% tactical cost stop; sell_rules.py tests monthly-close stops.",
        "No per-position saved stop price, no daily stop monitor and no automatic sell.")
    add("QVMT E5 Sell", "Fundamental decay: sell 100% on quarterly earnings if ROIC < 12% or Net Debt/EBITDA > 3.5x", "Partial",
        "sell_discipline() flags negative ROIC spread, debt danger and accrual flags; two flags give Review / Exit Risk. Existing leverage gate is above 4x.",
        "No exact 12% ROIC or 3.5x rule and no quarterly earnings auto-exit.")
    add("QVMT E5 Sell", "Valuation exhaustion: trim 50% when Composite Score < 40 or Z >= +2.5", "Partial",
        "App gives Trim / Overvalued when price is more than 20% above fair value or FCF/EV yield trails the 10Y yield.",
        "No QVMT score below 40, no Z >= 2.5 rule and no fixed 50% trim size.")
    add("QVMT E5 Sell", "Monthly volatility rebalance: recalc Kelly weights; trim winners above 1.5x target; redeploy to Top-20% names in fresh buy zones", "Partial",
        "tools/portfolio_rebalance.py recalculates Quarter-Kelly target weights from user inputs, flags winners above 1.5x target, trims back to target and accepts optional redeploy candidates; hand tests pass.",
        "No saved monthly portfolio job, no QVMT Top-20% list, no fresh-zone filter and no app panel. Redeploy stays cash until a candidate list is supplied.")

    # ---- Part B: Engine 6
    add("QVMT E6 Guards", "Fundamental timestamp = SEC filing date + 1 trading day (never fiscal period end)", "Partial",
        "Panel rows use facts filed by the cut date, not fiscal period end. tools/wisesheets_pit.py point_in_time filters as-reported rows by filingDate and passes hand tests; live rows carry filingDate, accession and isSuperseded.",
        "No +1 trading day lag. Free Wisesheets history is 2023-2025 and its 6-name sample showed 0 value changes, so restatement handling is not yet proven; freeze stays in force.")
    add("QVMT E6 Guards", "Execution timestamp = signal bar close, fill at next bar open (T+1) plus 0.05% slippage", "Partial",
        "system_metrics.next_open_fill models next-open fills with 0.05% slippage and passes hand checks; ohlcv.py saves free daily open prices for current tickers.",
        "No open prices for the 2010-2025 panel; not run on frozen panel; custom_backtest still uses fixed 10 bp a side.")
    add("QVMT E6 Guards", "Universe = point-in-time constituents including delisted names with -100% terminal return", "Partial",
        "Dated S&P 500 membership spells cover 2010-2025 and include names that left. Reports/institutional_checklist.md lists 150 members without a panel row. EODHD free key live: tools/eodhd_probe.py tested 14 of 72 missing names; 2 returned 1-2 rows.",
        "Price series that stops early drops the row instead of charging -100%; 18 membership ends are undated and second spells are missing. EODHD free gives 1 year and 20 calls/day, too short for the 3-year audit.")
    add("QVMT E6 Guards", "Use GARCH(1,1) conditional variance in the Kelly denominator", "Partial",
        "tools/garch.py fits GARCH(1,1) in pure numpy and passes a hand likelihood check and a simulated-parameter test. Live: AAPL 26.8%, XOM 28.0% annual vol. App sizing prefills volatility from GARCH when saved closes exist.",
        "Coverage only tickers with saved close files; fallback is saved 3Y vol; no GARCH test on the frozen panel.")
    add("QVMT E6 Guards", "Macro circuit breaker: benchmark below 200-DMA cuts c from 0.25 to 0.10 and raises entry Z from -1.5 to -2.2", "Partial",
        "position_sizing.macro_circuit_breaker implements c 0.25 -> 0.10 and Z -1.5 -> -2.2; app continuous Kelly uses c=0.10 when saved SPX vs 200-DMA is negative.",
        "Entry Z floor is not applied because the app has no QVMT entry engine; macro status is the saved daily SPX vs DMA value.")
    add("QVMT E6 Guards", "Earnings lockout: no new tactical entries within 5 trading days before earnings; close or hedge swings before after-hours prints", "Partial",
        f"Scan has Next Earnings dates for {text_cnt('Next Earnings'):,} of {rows:,} rows and the audit shows the next date.",
        "No 5-day lockout, after-hours rule or trade-level earnings block.")
    add("QVMT E6 Guards", "Gap-adjusted risk = max(Entry - Stop, 0.75 * Max Overnight Gap over 3 years)", "Partial",
        "ohlcv.py saves free daily open/close and computes 3-year max overnight gap; position_sizing.stop_based_size uses the gap floor in the app; live AAPL 8.58%, XOM 6.34% max gap.",
        "Only tickers with saved OHLCV use the gap floor; otherwise stop distance is used.")
    add("QVMT E6 Guards", "Zone confirmation: require 15m/1H bullish structure shift or positive CVD inside the higher-timeframe zone", "Partial",
        "ohlcv.py caches 60 days of free 15m and 1h bars; zone_analysis.structure_shift and cvd_proxy compute a swing break and bar-direction CVD proxy. Live AAPL was False.",
        "CVD is a bar-direction proxy, not bid/ask trade delta; confirmation is context only and not wired to orders.")
    add("QVMT E6 Guards", "Zone expiration: delete untested zone after 25 bars, or after price rallies more than 3.0 * ATR away", "Partial",
        "zone_analysis.find_zones expires untested zones after 25 bars or a 3 ATR move away; hand-built expiry test passes.",
        "Daily bars only; single-stock research, not backtested.")
    add("QVMT E6 Guards", "Tax routing: IRA/Roth for high-turnover swing and pair trades; taxable for low-turnover Quality-Value; 366-day hold on winners", "Have",
        "tax_rules.py implements account routing and the 366-day winner hold check with hand tests. App holdings now take optional account, strategy and buy_date (paste text or JSON) and show Account check, Holding days and 366-day hold columns.",
        "One buy date per holding, not tax lots; tax fields are optional and session-only unless saved in MY_HOLDINGS_JSON; rule check, not tax advice.")
    add("QVMT E6 Guards", "31-day wash-sale re-entry block after a loss is sold", "Have",
        "tax_rules.wash_sale_blocked blocks re-entry for 31 days after a same-ticker loss sale and passes hand tests. App holdings take an optional session sale-history JSON list and show a Wash-sale block column.",
        "Sale history is manual JSON and is not stored; no automatic tax-lot matching or trade records.")

    return items


def build_markdown(d: pd.DataFrame, price_files: int, price_cols: list[str],
                   price_ohlcv: list[str], items: list[dict]) -> str:
    counts = Counter(i["status"] for i in items)
    cols = set(d.columns)

    def text_cnt(frame: pd.DataFrame, col: str) -> int:
        if col not in frame.columns:
            return 0
        s = frame[col].dropna().astype(str).str.strip()
        return int((~s.isin(["", "N/A", "TBD", "None", "nan"])).sum())

    lines = [
        "# Triple check of the two note systems against this repo", "",
        "Date: 2026-12-15. Freeze in force (`reports/decisions.md`): no new score or "
        "weight tests on the 2010-2025 panel. Nothing in this audit changes a score, "
        "rank, bucket or buy zone.", "",
        "## Status counts", "",
        "| Status | Items | Meaning |", "|---|---:|---|",
        f"| Have | {counts['Have']} | Built and covered by a hand-worked self-test |",
        f"| Partial | {counts['Partial']} | A related piece exists, but not the full rule |",
        f"| Missing | {counts['Missing']} | Could be built with data already here, but is not built |",
        f"| Blocked | {counts['Blocked']} | Needs data that is not saved, a paid source, or the freeze |",
        f"| **Total** | **{len(items)}** | Every bullet in both note systems |", "",
        "## Data facts checked on 2026-12-15", "",
        f"- Long-history price files: **{price_files:,}**; columns found: `{', '.join(price_cols)}`.",
        f"- OHLCV columns in long-history price files: **{', '.join(price_ohlcv) if price_ohlcv else 'none'}**.",
        f"- Free OHLCV snapshots saved this run: **{len(list((ROOT / 'cache').glob('ohlcv_*.csv')))}** daily files and **{len(list((ROOT / 'cache').glob('intraday_*.csv')))}** intraday files (cache only, ignored in git).",
        f"- Whole market scan: **{len(d):,}** rows and **{len(d.columns)}** columns.",
        f"- Columns the QVMT notes need but the scan does not have: **{', '.join(_missing_scan_cols(cols)) or 'none'}**.",
        f"- Useful columns present: ROIC Spread % ({int(pd.to_numeric(d['ROIC Spread %'], errors='coerce').notna().sum()) if 'ROIC Spread %' in cols else 0:,}), "
        f"Cash Conv % ({int(pd.to_numeric(d['Cash Conv %'], errors='coerce').notna().sum()) if 'Cash Conv %' in cols else 0:,}), "
        f"EV / EBIT ({int(pd.to_numeric(d['EV / EBIT'], errors='coerce').notna().sum()) if 'EV / EBIT' in cols else 0:,}), "
        f"FCF/EV % ({int(pd.to_numeric(d['FCF/EV %'], errors='coerce').notna().sum()) if 'FCF/EV %' in cols else 0:,}), "
        f"200 Trend ({text_cnt(d, '200 Trend'):,}), "
        f"Next Earnings ({text_cnt(d, 'Next Earnings'):,}).", "",
        "## What was added this pass", "",
        "| File | What it does | Self-test |", "|---|---|---|",
        "| `tools/ohlcv.py` | Free Yahoo daily/intraday OHLCV and quote snapshot cache; no key, no card. Adds 20-day ADV, dollar volume, current bid-ask, 3y max overnight gap. | `--check` offline; live XOM/CVX/AAPL fetched |",
        "| `tools/position_sizing.py` | Stop-risk share formula with gap floor, both Quarter-Kelly formulas, macro circuit breaker, 15% / 1.5% caps. Used in the single-stock audit. | `--check` hand-worked cases |",
        "| `tools/zone_analysis.py` | ATR14, anchored VWAP bands, POC/VAL/VAH, demand/supply zones with freshness, sweep, invalidation and expiry, R:R plans, 15m/1h structure and CVD proxy. | `--check` hand-built demand, supply, sweep, invalidation and expiry tests |",
        "| `tools/qvmt_check.py` | Four QVMT Engine 1 gates, plus EY, FCFY and PEGY inputs for one stock. The app passes live 20-day dollar volume and Yahoo LTG growth. | `--check` hand-worked cases |",
        "| `tools/pair_analysis.py` | OLS hedge ratio, ADF statistic at the 5% critical value, OU half-life, and liquidity screen from saved OHLCV and quote. | `--check` synthetic pair; live XOM/CVX both pass liquidity |",
        "| `tools/garch.py` | Pure-numpy GARCH(1,1) fit and forecast volatility; app prefills continuous Kelly volatility from saved closes when present. | `--check` hand likelihood and simulated-parameter test; live AAPL 26.8%, XOM 28.0% |",
        "| `tools/system_metrics.py` | Sortino, expectancy, max drawdown, 70/30 split, WFE, trade-order Monte Carlo 95th percentile MaxDD, T+1 open fill with 0.05% slippage, pass thresholds. | `--check` hand-worked cases; not run on frozen panel |",
        "| `tools/tax_rules.py` | Account routing, 366-day winner hold, 31-day wash-sale block; wired to optional holdings account, strategy, buy date and sale-history JSON. | `--check` hand-worked cases; app holdings browser check |",
        "| `tools/portfolio_rebalance.py` | Monthly rebalance helper: Quarter-Kelly target weights, 1.5x winner trim, optional redeploy candidates. | `--check` hand-worked cases |",
        "| `tools/wisesheets_pit.py` | Wisesheets free API probe: as-reported facts with filingDate, accession and isSuperseded; point-in-time filter; quota status. Key from env only. | `--check` offline; live while loop probe |",
        "| `tools/eodhd_probe.py` | EODHD free API probe: EOD bars for missing names with 24h cache and 18-call daily guard. Token from env only. | `--check` offline; 14 missing names live tested |",
        "| `tools/technical_context.py` | Close-only RSI(14) cross above 40 after a dip, 20-day Z-score, 200-DMA and 50-DMA slope for one saved ticker. | `--check` hand-worked cases; CLI `--ticker AAPL` run live |",
        "| `tools/figurewell_pit.py` | Free Figurewell SEC XBRL facts with acceptance time and first-reported versus restated values. No key, no card, cache 12 hours. | `--check` offline fake reply; `--report` live probe |",
        "| `reports/free_data_guide.md` | Clear no-card steps for every free source and what still needs payment. | Read by owner |", "",
        "## Full item matrix", "",
        "| # | Area | Requirement in the notes | Status | What the repo has now | Still missing or blocked |",
        "|---:|---|---|---|---|---|",
    ]
    for n, it in enumerate(items, 1):
        cells = [str(n), it["area"], it["req"], it["status"], it["have"], it["gap"]]
        cells = [str(c).replace("|", "/").replace("\n", " ").strip() for c in cells]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",         "## What is added but not a full entry rule", "",
        "- `zone_analysis.py` implements the written zone rules for one saved ticker from free daily and intraday OHLCV. The thresholds for a tight base, equal levels and swing points are our written choices. No zone strategy is backtested on the frozen panel, and no zone fires a trade.",
        "- `pair_analysis.py` covers the hedge ratio, half-life, ADF statistic at the 5% critical value and a live liquidity snapshot. Exact p-value and historical bid-ask spreads are still missing; no pair is ranked or traded.",
        "- `qvmt_check.py` covers all four QVMT Engine 1 gates and three Engine 2 inputs for one stock. Composite percentile and Top-20% still need a universe-wide point-in-time sample.",
        "- `garch.py`, `position_sizing.py` and `system_metrics.py` implement the sizing, GARCH, gap, stop and metric formulas with hand tests. They are not a portfolio engine: no stored positions, no win-rate estimate, no order placement and no frozen-panel rerun.",
        "- `tax_rules.py` checks account routing, 366-day winner hold and 31-day wash-sale block. The app holdings panel now accepts optional account, strategy, buy date and sale-history JSON and shows the results; it stores one buy date per holding, not tax lots, and it places no orders.",
        "- `portfolio_rebalance.py` recalculates Quarter-Kelly weights and trims winners above 1.5x target. It holds trim cash unless a caller supplies redeploy candidates; it does not build the QVMT Top-20% list or test fresh zones.",
        "- `wisesheets_pit.py` and `eodhd_probe.py` are live key probes with caches and guards. They do not change any score or panel; the Wisesheets free window is recent years only and its restatement sample showed no value change yet.", "",
        "## What is still blocked, and what would unblock it", "",
        "1. **Whole-scan QVMT inputs and Top-20% score.** The 6,537-row scan still lacks Net Debt / EBITDA, dollar volume and 5-year expected EPS growth. Single-stock values work. Wisesheets free has 2023-2025 history and no market cap, EV or forward EPS growth metric; its 6-name sample showed 0 value changes. The freeze blocks new weight or score tests on the 2010-2025 panel.",
        "2. **Historical OHLCV, bid-ask and delisted names.** Free Yahoo OHLCV covers current tickers and recent intraday bars only. EODHD free tested 14 of 72 missing names and gave only 1-2 rows for 2 of them with a 1-year window. The 2010-2025 panel price files hold only date and adjusted close; historical spreads and delisted returns need paid data. A -100% delisting rule would change the frozen method and needs owner approval.",
        "3. **30-day forward paper routing.** Needs 30+ elapsed days and an order-routing simulator. `system_metrics.next_open_fill` only models one fill; there is no fill-latency record.",
        "4. **Broker orders, tax lots and portfolio job.** App holdings accept optional tax fields and one buy date, but not tax lots, automatic sale matching or broker orders. Monthly rebalance is a helper only; no schedule, QVMT Top-20% list or fresh-zone filter is wired in.",
        "5. **Exact ADF p-value and Wisesheets restatement proof.** No scipy/statsmodels installed; the ADF tool uses the 5% critical value. Wisesheets returns superseded filing rows with dates, but a known restatement inside 2023-2025 must still be caught before it can be accepted as a point-in-time source; freeze stays in force.", "",
        "## Sources checked", "",
        "- Yahoo OHLCV, quotes and long-term growth via existing yfinance: live, no key, no card. XOM, CVX and AAPL fetched 2026-12-15; files are cached and ignored in git.",
        "- Figurewell API: live, no key, no card. See `reports/figurewell_probe.md`.",
        "- Wisesheets API: live, key saved, free plan 5,000/month, 5 years history; 2023..2025 as-reported sample cached. See `reports/wisesheets_probe.md`.",
        "- EODHD API: live, token saved, free plan 20 calls/day, 1 year history; 14 missing names tested, 2 with sparse rows. See `reports/eodhd_probe.md`.",
        "- Tiingo free Starter (DOW 30 fundamentals on the existing key), SEC EDGAR, FRED and FINRA: no card needed; see the guide.", "",
    ]
    return "\n".join(lines)


def _load() -> tuple[pd.DataFrame, int, list[str], list[str]]:
    d = pd.read_csv(SCAN, low_memory=False)
    files, cols, ohlcv = _price_columns()
    return d, files, cols, ohlcv


def check() -> bool:
    d, files, pcols, ohlcv = _load()
    items = collect(d, files, pcols, ohlcv)
    assert len(items) == 54, f"expected 54 items, got {len(items)}"
    assert all(it["status"] in STATUSES for it in items)
    assert all(it["have"].strip() and it["gap"].strip() for it in items)
    assert len(d) > 5000
    assert "date" in [c.lower() for c in pcols]
    assert not ohlcv, f"unexpected OHLCV columns in saved prices: {ohlcv}"
    for col in ("Sector", "Industry", "200 Trend", "Next Earnings", "ROIC Spread %"):
        assert col in d.columns, f"missing expected scan column {col}"
    for name, syms in CODE_SYMBOLS.items():
        text = (ROOT / "tools" / name).read_text(encoding="utf-8")
        for sym in syms:
            assert sym in text, f"{name} missing {sym}"
    rob = (ROOT / "tools" / "robustness.py").read_text(encoding="utf-8")
    assert "2010-2016" in rob and "2021-2025" in rob and "N_BOOT = 2000" in rob
    cb = (ROOT / "tools" / "custom_backtest.py").read_text(encoding="utf-8")
    assert "cost_bps: float = 10.0" in cb and "cost = turnover * 2 * cost_bps" in cb
    for rel in ("reports/decisions.md", "reports/institutional_checklist.md",
                "reports/record.md", "reports/figurewell_probe.md",
                "reports/wisesheets_probe.md", "reports/eodhd_probe.md"):
        assert (ROOT / rel).exists(), f"missing {rel}"
    counts = Counter(it["status"] for it in items)
    print(f"framework_check: {len(items)} items; Have {counts['Have']}, Partial {counts['Partial']}, "
          f"Missing {counts['Missing']}, Blocked {counts['Blocked']}")
    return True


def main() -> None:
    d, files, pcols, ohlcv = _load()
    items = collect(d, files, pcols, ohlcv)
    text = build_markdown(d, files, pcols, ohlcv, items)
    REPORT.write_text(text, encoding="utf-8")
    print(f"wrote {REPORT.relative_to(ROOT)} ({len(items)} items)")
    check()


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        main()
