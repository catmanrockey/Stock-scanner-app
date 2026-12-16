#!/usr/bin/env python3
"""Close-only technical context from saved prices, for one stock.

Covers the parts of the QVMT entry notes that need only a daily close:
  * RSI(14), including a dip below 40 and a cross back above 40
  * 20-day Z-score: (Price - SMA_20) / StdDev_20 (population standard deviation)
  * Macro trend filter: Price above 200-day SMA, or 50-day SMA slope up over
    10 sessions

It does not find demand zones, ATR, VAL/VAH, anchored VWAP or CVD: those need
OHLC, volume or intraday data that is not saved. Context only; it does not
change any score, rank, bucket or buy zone.

    python tools/technical_context.py --check
    python tools/technical_context.py --ticker AAPL
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd

from pair_analysis import load_prices


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def sma(close: pd.Series | np.ndarray, window: int) -> pd.Series:
    s = pd.Series(close, dtype=float)
    return s.rolling(window=window, min_periods=window).mean()


def zscore_20(close: pd.Series | np.ndarray, window: int = 20) -> float:
    """Latest 20-day Z-score using population standard deviation."""
    s = pd.Series(close, dtype=float).dropna()
    if len(s) < window:
        return float("nan")
    win = s.iloc[-window:]
    sd = float(win.std(ddof=0))
    if not math.isfinite(sd) or sd <= 0:
        return float("nan")
    return float((win.iloc[-1] - win.mean()) / sd)


def rsi_wilder(close: pd.Series | np.ndarray, period: int = 14) -> pd.Series:
    """Wilder RSI series. Flat series gives 50; no losses gives 100; no gains 0."""
    s = pd.Series(close, dtype=float).reset_index(drop=True)
    out = pd.Series(np.nan, index=s.index, dtype=float)
    if len(s) <= period:
        return out
    delta = s.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta).clip(lower=0.0)
    # Seed with the simple average of the first `period` changes.
    avg_gain = float(gain.iloc[1:period + 1].mean())
    avg_loss = float(loss.iloc[1:period + 1].mean())
    def _value(g: float, l: float) -> float:
        if g <= 0 and l <= 0:
            return 50.0
        if l <= 0:
            return 100.0
        if g <= 0:
            return 0.0
        return 100.0 - 100.0 / (1.0 + g / l)
    out.iloc[period] = _value(avg_gain, avg_loss)
    for i in range(period + 1, len(s)):
        avg_gain = (avg_gain * (period - 1) + float(gain.iloc[i])) / period
        avg_loss = (avg_loss * (period - 1) + float(loss.iloc[i])) / period
        out.iloc[i] = _value(avg_gain, avg_loss)
    return out


def _cross_above_40_from_rsi(rsi_values, lookback: int = 10) -> dict:
    """Find the last bar where RSI moved from <= 40 to > 40 after a dip below 40."""
    r = [float(v) for v in rsi_values]
    n = len(r)
    last_cross = None
    for t in range(1, n):
        if math.isfinite(r[t - 1]) and math.isfinite(r[t]) and r[t - 1] <= 40.0 < r[t]:
            start = max(0, t - int(lookback))
            # Include t-1: a bar that closed below 40 and the next bar above 40
            # is the simplest dip-then-cross pattern.
            if any(math.isfinite(r[j]) and r[j] < 40.0 for j in range(start, t)):
                last_cross = t
    if last_cross is None:
        latest = r[-1] if r else float("nan")
        return {"latest": latest, "crossed_recent": False, "bars_since_cross": None}
    bars_ago = n - 1 - last_cross
    return {"latest": r[-1] if r else float("nan"),
            "crossed_recent": bars_ago < int(lookback), "bars_since_cross": int(bars_ago)}


def rsi_cross_above_40(close: pd.Series | np.ndarray, period: int = 14,
                       lookback: int = 10) -> dict:
    r = rsi_wilder(close, period)
    return _cross_above_40_from_rsi(r.dropna().tolist(), lookback=lookback)


def trend_filter(close: pd.Series | np.ndarray, long_window: int = 200,
                 short_window: int = 50, slope_lookback: int = 10) -> dict:
    """Macro trend filter from the notes: price > 200-DMA OR 50-DMA slope up."""
    s = pd.Series(close, dtype=float).dropna().reset_index(drop=True)
    price = float(s.iloc[-1]) if len(s) else float("nan")
    sma200 = sma(s, long_window)
    sma50 = sma(s, short_window)
    dma200 = float(sma200.iloc[-1]) if len(sma200) else float("nan")
    above_200 = (price > dma200) if (math.isfinite(price) and math.isfinite(dma200)) else None
    slope_up = None
    if len(sma50) > slope_lookback:
        now, then = float(sma50.iloc[-1]), float(sma50.iloc[-1 - slope_lookback])
        if math.isfinite(now) and math.isfinite(then):
            slope_up = bool(now > then)
    checks = [v for v in (above_200, slope_up) if v is not None]
    macro_pass = None if not checks else bool(any(checks))
    return {"price": price, "sma_200": dma200, "above_200": above_200,
            "sma_50": float(sma50.iloc[-1]) if len(sma50) else float("nan"),
            "sma_50_slope_up": slope_up, "macro_trend_pass": macro_pass}


def context_from_prices(prices: pd.Series) -> dict:
    s = pd.Series(prices, dtype=float).dropna().sort_index()
    if len(s) < 30:
        return {"ok": False, "error": "Need at least 30 saved closes."}
    z = zscore_20(s, 20)
    rsi = rsi_wilder(s, 14)
    cross = rsi_cross_above_40(s, 14, 10)
    tr = trend_filter(s)
    return {
        "ok": True, "n": int(len(s)), "date": str(s.index[-1])[:10],
        "price": round(float(s.iloc[-1]), 2),
        "rsi_14": round(float(rsi.iloc[-1]), 2) if pd.notna(rsi.iloc[-1]) else float("nan"),
        "rsi_cross_above_40_recent": bool(cross["crossed_recent"]),
        "rsi_bars_since_cross": cross["bars_since_cross"],
        "zscore_20": round(z, 3) if math.isfinite(z) else float("nan"),
        "zscore_20_at_or_below_minus_1_5": bool(math.isfinite(z) and z <= -1.5),
        "above_200dma": tr["above_200"],
        "sma_50_slope_up": tr["sma_50_slope_up"],
        "macro_trend_pass": tr["macro_trend_pass"],
        "note": "Close-only context from saved adjusted closes. No volume, ATR, zones or VWAP.",
    }


def self_check() -> bool:
    # RSI properties
    up = np.arange(1.0, 40.0)
    down = up[::-1]
    flat = np.ones(40)
    assert abs(float(rsi_wilder(up, 14).iloc[-1]) - 100.0) < 1e-9
    assert abs(float(rsi_wilder(down, 14).iloc[-1]) - 0.0) < 1e-9
    assert abs(float(rsi_wilder(flat, 14).iloc[-1]) - 50.0) < 1e-9
    assert rsi_wilder(up[:10], 14).dropna().empty

    # Hand-worked 20-day Z: 19 zeros and one 10.
    vals = [0.0] * 19 + [10.0]
    want = (10.0 - 0.5) / math.sqrt(4.75)
    assert abs(zscore_20(vals, 20) - want) < 1e-9
    assert not math.isfinite(zscore_20(vals[:19], 20))
    flat_z = zscore_20([5.0] * 20, 20)
    assert not math.isfinite(flat_z)

    # RSI dip below 40 then cross above 40: hand-built RSI path.
    path = [50.0, 35.0, 38.0, 41.0, 42.0]
    c1 = _cross_above_40_from_rsi(path, lookback=10)
    assert c1["crossed_recent"] and c1["bars_since_cross"] == 1
    # Immediate dip and cross on the next bar must count.
    c_imm = _cross_above_40_from_rsi([50.0, 35.0, 41.0], lookback=10)
    assert c_imm["crossed_recent"] and c_imm["bars_since_cross"] == 0
    # Touching 40 but never dipping below it is not a dip.
    c_touch = _cross_above_40_from_rsi([50.0, 40.0, 41.0], lookback=10)
    assert not c_touch["crossed_recent"]
    c2 = _cross_above_40_from_rsi([50.0, 45.0, 42.0, 41.0], lookback=10)
    assert not c2["crossed_recent"]
    c3 = _cross_above_40_from_rsi([50.0, 35.0, 38.0, 41.0, 42.0, 43.0, 44.0, 45.0,
                                    46.0, 47.0, 48.0, 49.0, 50.0, 51.0], lookback=5)
    assert not c3["crossed_recent"] and c3["bars_since_cross"] == 10

    # Trend filter on a smooth rise and fall.
    rise = np.linspace(1.0, 260.0, 260)
    fall = rise[::-1]
    tr_up = trend_filter(rise)
    tr_down = trend_filter(fall)
    assert tr_up["above_200"] is True and tr_up["sma_50_slope_up"] is True
    assert tr_up["macro_trend_pass"] is True
    assert tr_down["above_200"] is False and tr_down["sma_50_slope_up"] is False
    assert tr_down["macro_trend_pass"] is False
    tr_short = trend_filter(rise[:30])
    assert tr_short["above_200"] is None and tr_short["macro_trend_pass"] is None

    # End-to-end on a made-up series with a dip then a turn.
    rng = np.random.default_rng(3)
    x = 100.0 + np.cumsum(rng.normal(0, 1.0, 250))
    idx = pd.date_range("2025-01-01", periods=250, freq="B")
    ctx = context_from_prices(pd.Series(x, index=idx))
    assert ctx["ok"] and ctx["n"] == 250
    assert "Close-only" in ctx["note"]
    assert not context_from_prices(pd.Series(x[:20]))["ok"]
    print("technical_context: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--ticker" in sys.argv:
        i = sys.argv.index("--ticker")
        tick = sys.argv[i + 1].upper() if len(sys.argv) > i + 1 else ""
        p = load_prices(tick)
        if p is None:
            print(f"No usable saved price file for {tick}.")
            raise SystemExit(1)
        ctx = context_from_prices(p)
        if not ctx["ok"]:
            print(ctx["error"])
            raise SystemExit(1)
        print(f"{tick} as of {ctx['date']} ({ctx['n']} closes at {ctx['price']})")
        print(f"RSI(14): {ctx['rsi_14']}; dip below 40 then cross above 40 in last 10 bars: "
              f"{ctx['rsi_cross_above_40_recent']}")
        print(f"20-day Z: {ctx['zscore_20']} (at or below -1.5: {ctx['zscore_20_at_or_below_minus_1_5']})")
        print(f"Above 200-DMA: {ctx['above_200dma']}; 50-DMA slope up: {ctx['sma_50_slope_up']}; "
              f"macro trend filter pass: {ctx['macro_trend_pass']}")
        print(ctx["note"])
    else:
        print(__doc__)
