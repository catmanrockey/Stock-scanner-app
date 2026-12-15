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
    add("1 Universe", "ADV above 1,000,000 shares and bid-ask spread below 0.05%", "Blocked",
        f"{price_files:,} saved price files hold only {pcols_txt}; OHLCV columns found: {ohlcv_txt}.",
        "No volume, bid or ask in saved data, so this liquidity screen cannot be run.")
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
        "robustness.py walk_forward uses 2010-2016 train / 2017-2020 test and 2010-2020 train / 2021-2025 test.",
        "No 70/30 split; existing splits are fixed time halves and walk-forward windows.")
    add("2 Testing", "Friction: commissions, exchange fees, 1-2 ticks slippage per fill", "Partial",
        "custom_backtest.py default cost is 10 bp a side, so 20 bp a round trip; sensitivity.py has a cost ladder.",
        "Fixed basis points only; no commissions, exchange fees, tick slippage, order size or fill model.")
    add("2 Testing", "Rolling walk-forward windows with Walk-Forward Efficiency above 0.50", "Partial",
        "robustness.py walk_forward has two windows and reports train and test spreads; published record is 0 of 2 passed.",
        "No Walk-Forward Efficiency metric or 0.50 threshold is computed.")
    add("2 Testing", "Monte Carlo: randomise trade order 1,000+ times; 95th percentile Max Drawdown within limits", "Partial",
        "robustness.py bootstrap resamples the 16 yearly spreads 2,000 times and reports the 5-95 interval of compounded spread.",
        "No trade-order randomisation, no Max Drawdown calculation and no 95th percentile drawdown limit.")
    add("2 Testing", "Out-of-sample Sharpe above 1.5, Sortino above 2.0, positive expectancy", "Missing",
        "robustness.py computes Sharpe and deflated Sharpe. custom_backtest.py reports spread and beat rates.",
        "No Sortino, no expectancy and no 1.5 / 2.0 pass thresholds.")
    add("2 Testing", "Forward paper test: simulated routing for 30+ days and fill latency check", "Partial",
        "A forward alert record exists (reports/record.md) from live scans started in December 2026.",
        "No 30+ day simulated order routing, no fill model and no fill-latency measurement.")

    # ---- Part A: section 3
    add("3 Buy zones", "Tight 2-to-5 candle base, then impulse above 2x ATR breaking a swing high", "Blocked",
        f"Saved price files have no open, high, low or volume ({price_files:,} files; columns {pcols_txt}).",
        "No candles or ATR in saved data. App buy zone is a fair-value Safe Buy, not a candle demand zone.")
    add("3 Buy zones", "Statistical confirmation: Z <= -2.0, VAL, or Anchored VWAP -2 SD", "Blocked",
        "technical_context.py computes a 20-day close Z-score for one stock; investor_methods.py has a cross-sectional z-score.",
        "Cannot test the note's Z <= -2.0, VAL or anchored VWAP -2 SD inside a zone; no volume, OHLC or intraday data.")
    add("3 Buy zones", "Liquidity sweep: wick below prior equal lows, then reclaim the zone", "Blocked",
        "No wick, intraday or low-price data is saved.",
        "Cannot detect equal lows, sweeps or reclaims.")
    add("3 Buy zones", "Freshness: trade only the 1st retest; reduce or skip after 2+ touches", "Blocked",
        "No zone or touch history is saved.",
        "Needs OHLC or intraday data to count zone touches.")
    add("3 Buy zones", "Invalidated if a full candle body closes below Zone Bottom - (0.5 * ATR)", "Blocked",
        "No OHLC or ATR saved.",
        "Cannot compute zone bottom, ATR or body close invalidation.")

    # ---- Part A: section 4
    add("4 Sell zones", "Tight 2-to-5 candle base, then impulse below 2x ATR breaking a swing low", "Blocked",
        "No OHLC or volume saved; app sell discipline uses fundamentals and fair value, not supply zones.",
        "Needs candles and ATR.")
    add("4 Sell zones", "Statistical confirmation: Z >= +2.0, VAH, or Anchored VWAP +2 SD", "Blocked",
        "No time-series Z, volume profile, VAH or anchored VWAP.",
        "Needs volume and intraday or OHLC data.")
    add("4 Sell zones", "Liquidity sweep: wick above prior equal highs, then rejection back into the zone", "Blocked",
        "No high or wick data saved.",
        "Cannot detect equal highs, sweeps or rejection.")
    add("4 Sell zones", "Freshness: trade only the 1st retest; skip zones mitigated multiple times", "Blocked",
        "No zone or touch history saved.",
        "Needs OHLC or intraday data to count touches.")
    add("4 Sell zones", "Invalidated if a full candle body closes above Zone Top + (0.5 * ATR)", "Blocked",
        "No OHLC or ATR saved.",
        "Cannot compute zone top, ATR or body close invalidation.")

    # ---- Part A: section 5
    add("5 Execution", "Position size: Shares = (Account Equity * Risk % per Trade) / abs(Entry - Hard Stop)", "Have",
        "tools/position_sizing.py stop_based_size and the single-stock audit expander. Hand check: $100,000 equity, 1% risk, $100 entry, $90 stop = 100 shares.",
        "Long positions only; no short sizing.")
    add("5 Execution", "Resting limit orders inside the top or bottom quartile of the zone; VWAP/TWAP slices", "Missing",
        "No broker or order-routing code. App shows saved prices and a valuation buy zone only.",
        "No zone quartile, VWAP/TWAP, volume or broker integration.")
    add("5 Execution", "Hard stop outside the ATR-padded zone boundary immediately on entry", "Partial",
        "Position sizing accepts a stop price; app holdings have a manual STOP_LOSS_PCT and a 7.5% tactical cost stop.",
        "No ATR-padded zone boundary and no live stop order placement.")
    add("5 Execution", "Scale 50% at mean equilibrium (Z = 0 or POC); trail the other 50% to the opposing zone", "Partial",
        "App has Trim / Overvalued discipline; sell_rules.py tests fixed targets and trailing stops.",
        "No POC, Z = 0 equilibrium, opposing zone or coded 50/50 scale-out rule.")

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
    add("QVMT E1 Quality", "Average daily dollar volume at or above $20,000,000", "Blocked",
        "qvmt_check.py accepts a dollar volume input and otherwise shows Unknown.",
        "No volume or dollar volume in saved prices or the whole scan; gate cannot be checked.")

    # ---- Part B: Engine 2
    add("QVMT E2 Score", "Earnings Yield = EBIT / Enterprise Value (higher is better)", "Partial",
        f"Scan has EV / EBIT for {cnt('EV / EBIT'):,} rows; the inverse is EBIT / EV. No EBIT / EV column is ranked.",
        "Not ranked, not percentile-scored; missing EBIT or EV keeps it blank.")
    add("QVMT E2 Score", "Free Cash Flow Yield = FCF / Market Cap (higher is better)", "Partial",
        f"Scan has FCF/EV % for {cnt('FCF/EV %'):,} rows; it uses enterprise value, not market cap.",
        "Not FCF / market cap and not ranked.")
    add("QVMT E2 Score", "PEGY = P/E / (5-year expected EPS growth % + dividend yield %), target below 1.2", "Blocked",
        f"Scan has P/E ({cnt('P/E'):,}), Div Yield % ({cnt('Div Yield %'):,}) and EPS Growth % ({cnt('EPS Growth %'):,}) rows.",
        "No 5-year expected EPS growth and no PEGY in saved data; paid estimates are needed.")
    add("QVMT E2 Score", "Composite = 0.40 Rank_EY + 0.35 Rank_FCFY + 0.25 Rank_PEGY; keep top 20% (score >= 80)", "Blocked",
        "No QVMT composite is built; the frozen method uses a different 4-signal mix.",
        "Needs the missing EY, FCFY and PEGY inputs plus a point-in-time panel; the freeze blocks new weight or score tests.")

    # ---- Part B: Engine 3
    add("QVMT E3 Entry", "Macro trend filter: Price > 200-day SMA, or 50-day SMA slopes up", "Partial",
        f"technical_context.py trend_filter computes both legs from saved closes for one stock. Scan has 200-DMA for {cnt('200-DMA'):,} rows and 200 Trend for {text_cnt('200 Trend'):,} rows.",
        "Not applied as a universe entry filter or in the app; no 50-day slope column in the scan.")
    add("QVMT E3 Entry", "Fresh demand zone plus >= 1 trigger: anchored VWAP -1 to -2 SD, 20-day Z <= -1.5, or RSI(14) below 40 then above 40", "Partial",
        "technical_context.py computes 20-day Z (population SD) and RSI(14) dip below 40 then cross above 40 from saved closes for one stock.",
        "Demand zones and anchored VWAP still need OHLC, volume and intraday data; no zone found and no trigger used for entry.")
    add("QVMT E3 Entry", "Hard stop = Zone Bottom - 1.0 * ATR_14; minimum reward-to-risk >= 3.0", "Blocked",
        "No zone bottom or ATR_14 in saved data; app has fair value and stop price but not this formula.",
        "Needs OHLC data for ATR and zones.")

    # ---- Part B: Engine 4
    add("QVMT E4 Kelly", "Discrete Quarter-Kelly: f* = 0.25 * (p * b - q) / b", "Have",
        "tools/position_sizing.py quarter_kelly_discrete and app expander. Hand check: p 0.55, b 2.5 gives 9.25% of equity.",
        "Uses win rate and payoff inputs from the user; the app runs no backtest to estimate them.")
    add("QVMT E4 Kelly", "Continuous Quarter-Kelly: w = 0.25 * (mu - r_f) / sigma^2", "Have",
        "tools/position_sizing.py quarter_kelly_continuous and app expander. Hand check: 12% mu, 4.5% rf, 25% vol gives raw 30%, capped to 15%.",
        "Uses sample variance from the user's volatility input, not GARCH.")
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
    add("QVMT E5 Sell", "Monthly volatility rebalance: recalc Kelly weights; trim winners above 1.5x target; redeploy to Top-20% names in fresh buy zones", "Missing",
        "No monthly rebalance, Kelly target weights or Top-20% QVMT list. Holdings are a user-pasted list.",
        "Needs stored positions, target weights, the QVMT score and zone triggers.")

    # ---- Part B: Engine 6
    add("QVMT E6 Guards", "Fundamental timestamp = SEC filing date + 1 trading day (never fiscal period end)", "Partial",
        "Panel rows use facts filed by the cut date, not fiscal period end. institutional_checklist.md records the one-vintage limit.",
        "No +1 trading day lag and no restated vintages; build_panel.py notes 9.1% of company-years later restated by more than 0.5%.")
    add("QVMT E6 Guards", "Execution timestamp = signal bar close, fill at next bar open (T+1) plus 0.05% slippage", "Blocked",
        "Panel rules use July close and next-year returns; custom_backtest.py uses fixed 10 bp a side (20 bp round trip).",
        "No open or next-bar price saved; no T+1 open fill or 0.05% fill slippage; the freeze blocks new backtests.")
    add("QVMT E6 Guards", "Universe = point-in-time constituents including delisted names with -100% terminal return", "Partial",
        "Dated S&P 500 membership spells cover 2010-2025 and include names that left. Reports/institutional_checklist.md lists 150 members without a panel row.",
        "Price series that stops early drops the row instead of charging -100%; 18 membership ends are undated and second spells are missing.")
    add("QVMT E6 Guards", "Use GARCH(1,1) conditional variance in the Kelly denominator", "Blocked",
        "No GARCH code. .venv has no arch, statsmodels or scipy; continuous Kelly uses the squared input volatility.",
        "Needs a GARCH implementation or library plus a clean daily return history.")
    add("QVMT E6 Guards", "Macro circuit breaker: benchmark below 200-DMA cuts c from 0.25 to 0.10 and raises entry Z from -1.5 to -2.2", "Partial",
        "Macro panel shows SPX vs DMA, VIX, high-yield spread and a cash cushion.",
        "No link from the regime to Kelly c or an entry Z threshold.")
    add("QVMT E6 Guards", "Earnings lockout: no new tactical entries within 5 trading days before earnings; close or hedge swings before after-hours prints", "Partial",
        f"Scan has Next Earnings dates for {text_cnt('Next Earnings'):,} of {rows:,} rows and the audit shows the next date.",
        "No 5-day lockout, after-hours rule or trade-level earnings block.")
    add("QVMT E6 Guards", "Gap-adjusted risk = max(Entry - Stop, 0.75 * Max Overnight Gap over 3 years)", "Partial",
        "tools/position_sizing.py gap_adjusted_risk implements the formula and hand checks pass (entry 100, stop 90, max gap 20 gives 15.0).",
        "No overnight gap history is saved (no open or previous close fields), and the app sizing box uses stop distance.")
    add("QVMT E6 Guards", "Zone confirmation: require 15m/1H bullish structure shift or positive CVD inside the higher-timeframe zone", "Blocked",
        "No intraday bars or cumulative volume delta saved.",
        "Needs intraday OHLCV and volume-delta data.")
    add("QVMT E6 Guards", "Zone expiration: delete untested zone after 25 bars, or after price rallies more than 3.0 * ATR away", "Blocked",
        "No zones, bars or ATR saved in the project data.",
        "Needs OHLCV to track bars since a zone formed and ATR.")
    add("QVMT E6 Guards", "Tax routing: IRA/Roth for high-turnover swing and pair trades; taxable for low-turnover Quality-Value; 366-day hold on winners", "Missing",
        "App holdings store ticker, shares and average cost only; no account type, tax lots or holding period.",
        "No account routing, 366-day hold flag or tax-lot tracking.")
    add("QVMT E6 Guards", "31-day wash-sale re-entry block after a loss is sold", "Missing",
        "No wash-sale tracker or re-entry block.",
        "Needs sale history with loss dates and account type.")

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
        f"- Saved price files: **{price_files:,}**; columns found: `{', '.join(price_cols)}`.",
        f"- OHLCV columns in saved price files: **{', '.join(price_ohlcv) if price_ohlcv else 'none'}**.",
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
        "| `tools/position_sizing.py` | Stop-risk share formula, discrete and continuous Quarter-Kelly, gap-adjusted risk, 15% / 1.5% caps. Used in the single-stock audit expander. | `--check` hand-worked cases |",
        "| `tools/qvmt_check.py` | Four QVMT Engine 1 quality gates for one stock, using saved audit fields; dollar volume stays Unknown. Shown in the single-stock audit expander. | `--check` hand-worked cases |",
        "| `tools/pair_analysis.py` | OLS hedge ratio, ADF statistic at the 5% critical value, OU half-life, 1-15 day rule. No score, no backtest. | `--check` synthetic pair; CLI `--a XOM --b CVX` run live |",
        "| `tools/figurewell_pit.py` | Free Figurewell SEC XBRL facts with acceptance time and first-reported versus restated values. No key, no card, cache 12 hours. | `--check` offline fake reply; `--report` live probe |",
        "| `tools/technical_context.py` | Close-only RSI(14) cross above 40 after a dip, 20-day Z-score, 200-DMA and 50-DMA slope for one saved ticker. | `--check` hand-worked cases; CLI `--ticker AAPL` run live |",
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
        "- `technical_context.py` covers two of the three statistical triggers (20-day Z and RSI(14)) and the macro trend leg, using saved closes. The demand zone, anchored VWAP, VAL/VAH and volume-based triggers still need data that is not saved. These values are context only and do not fire trades.",
        "- `pair_analysis.py` covers the hedge ratio and half-life and gives an ADF statistic at the 5% critical value, but no exact p-value and no liquidity screen. No pair is ranked or traded.",
        "- `qvmt_check.py` covers three of the four QVMT quality gates for one stock. Dollar volume stays Unknown until volume data exists.",
        "- `position_sizing.py` covers both Quarter-Kelly formulas, the stop-risk share formula and the gap-risk formula. The app expander shows them, but it does not estimate win rates, place orders or store positions.", "",
        "## What is blocked, and what would unblock it", "",
        "1. **Volume, bid-ask, OHLC and intraday data.** This blocks the pair liquidity screen, "
        "all candle demand and supply zones, ATR stops, VWAP, VAL/VAH, CVD, 15m/1H confirmation, "
        "zone freshness, zone expiration and gap-adjusted sizing. Free daily OHLCV from Yahoo "
        "or Stooq covers current names only; delisted history is missing. The notes' own screen "
        "also needs live bid-ask, which only a broker feed provides.",
        "2. **Whole-scan Net Debt / EBITDA and dollar volume.** Both are computed for one live "
        "stock in the audit, not saved in the 6,537-row scan. Re-auditing every name would take "
        "a long run and still needs volume data.",
        "3. **Five-year expected EPS growth.** No free source tested gives this for the whole "
        "universe; PEGY and the QVMT composite need it.",
        "4. **Freeze and point-in-time data.** New QVMT weights, rankings, 70/30 tests or "
        "T+1 open fills would be new backtests on the frozen 2010-2025 panel. Figurewell is a "
        "promising free point-in-time source, but coverage and restatement handling need a larger "
        "test before the owner considers lifting the freeze.",
        "5. **GARCH and tax routing.** GARCH is not in `.venv` and needs a clean daily return "
        "series. Tax routing needs account type, tax lots and sale history, which the app does not store.", "",
        "## Sources checked", "",
        "- Figurewell API: live, no key, no card. See `reports/figurewell_probe.md`.",
        "- Wisesheets, EODHD Free: docs checked; accounts need the owner's email. Steps are in `reports/free_data_guide.md`.",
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
                "reports/record.md", "reports/figurewell_probe.md"):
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
