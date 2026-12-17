#!/usr/bin/env python3
"""Demand and supply zones from saved free daily OHLCV, for one ticker.

It implements the note rules with simple, written choices:
  * ATR(14): Wilder true range average.
  * Tight base: 2 to 5 bars whose full high-low range is at most 1.25 ATR.
  * Impulse: the next bar's range is more than 2.0 ATR and its close breaks the
    latest confirmed prior swing high (demand) or swing low (supply).
  * Zone bounds: the base low and base high.
  * Freshness: count separate touch episodes. First retest = touch 1; a zone
    with 2 or more touches is marked skip.
  * Invalidation: a full close below base low - 0.5 ATR (demand), or above
    base high + 0.5 ATR (supply).
  * Expiry: untested 25 bars after the impulse, or price moves 3.0 ATR away
    from the zone before the first touch.
  * Liquidity sweep: a wick through prior equal swing lows/highs (within
    0.25 ATR) that closes back inside the zone.
  * Entry plan: demand entry in the top quartile of the zone, stop at the
    bottom minus 1.0 ATR, target at the nearest opposing active zone. Supply is
    the mirror. Minimum reward-to-risk is 3.0. Long sizing is the app's only
    sizing path; supply plans are context for exits.

This is single-stock research from a free saved snapshot. It does not run on the
frozen 2010-2025 panel, is not in any score, and does not place orders.

    python tools/ohlcv.py --ticker AAPL --fetch --intraday 60m
    python tools/zone_analysis.py --ticker AAPL
    python tools/zone_analysis.py --check
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd

from technical_context import rsi_wilder, trend_filter, zscore_20


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Wilder ATR: simple average of the first `period` true ranges, then
    ATR_t = (ATR_{t-1} * (period - 1) + TR_t) / period."""
    d = df.copy()
    h, l, c = d["high"].astype(float), d["low"].astype(float), d["close"].astype(float)
    prev = c.shift(1)
    tr = pd.concat([h - l, (h - prev).abs(), (l - prev).abs()], axis=1).max(axis=1)
    out = pd.Series(np.nan, index=tr.index, dtype=float)
    if len(tr) < period or period < 1:
        return out
    avg = float(tr.iloc[:period].mean())
    out.iloc[period - 1] = avg
    for i in range(period, len(tr)):
        avg = (avg * (period - 1) + float(tr.iloc[i])) / period
        out.iloc[i] = avg
    return out


def swings(df: pd.DataFrame, left: int = 2, right: int = 2) -> dict:
    """Confirmed fractal swing highs and lows."""
    d = df.reset_index(drop=True)
    highs, lows = [], []
    h, l = d["high"].astype(float).values, d["low"].astype(float).values
    for i in range(left, len(d) - right):
        win_h = h[i - left:i + right + 1]
        if h[i] == win_h.max() and (win_h == h[i]).sum() == 1:
            highs.append({"index": i, "date": str(d["datetime"].iloc[i])[:10], "price": float(h[i])})
        win_l = l[i - left:i + right + 1]
        if l[i] == win_l.min() and (win_l == l[i]).sum() == 1:
            lows.append({"index": i, "date": str(d["datetime"].iloc[i])[:10], "price": float(l[i])})
    return {"highs": highs, "lows": lows}


def anchored_vwap(df: pd.DataFrame, anchor_index: int | None = None) -> dict:
    """VWAP and one/two standard-deviation bands from an anchor bar."""
    d = df.reset_index(drop=True)
    if d.empty:
        return {"ok": False, "error": "No bars."}
    if anchor_index is None:
        sw = swings(d)
        anchor_index = sw["lows"][-1]["index"] if sw["lows"] else max(0, len(d) - 60)
    anchor_index = max(0, min(int(anchor_index), len(d) - 1))
    w = d.iloc[anchor_index:]
    tp = (w["high"].astype(float) + w["low"].astype(float) + w["close"].astype(float)) / 3.0
    vol = w["volume"].astype(float).fillna(0.0)
    total = float(vol.sum())
    if total <= 0:
        return {"ok": False, "error": "No volume after the anchor."}
    vwap = float((tp * vol).sum() / total)
    sd = float(math.sqrt(max(0.0, ((tp - vwap) ** 2 * vol).sum() / total)))
    return {"ok": True, "anchor_date": str(d["datetime"].iloc[anchor_index])[:10],
            "anchor_index": anchor_index, "vwap": vwap, "sd": sd,
            "minus_2sd": vwap - 2.0 * sd, "minus_1sd": vwap - sd,
            "plus_1sd": vwap + sd, "plus_2sd": vwap + 2.0 * sd, "error": ""}


def volume_profile(df: pd.DataFrame, lookback: int = 60, bins: int = 24,
                   value_area: float = 0.70) -> dict:
    """Typical-price-binned volume profile: POC, value area low and high."""
    d = df.tail(int(lookback)).reset_index(drop=True)
    if len(d) < 2:
        return {"ok": False, "error": "Need at least 2 bars."}
    if int(bins) < 1:
        return {"ok": False, "error": "Need at least one bin."}
    tp = ((d["high"].astype(float) + d["low"].astype(float) + d["close"].astype(float)) / 3.0).values
    vol = d["volume"].astype(float).fillna(0.0).values
    if vol.sum() <= 0:
        return {"ok": False, "error": "No volume in the window."}
    lo, hi = float(tp.min()), float(tp.max())
    if hi <= lo:
        return {"ok": False, "error": "Price range is zero."}
    edges = np.linspace(lo, hi, int(bins) + 1)
    # digitize returns 1..bins for values inside the range; subtract one once
    # and clip to 0..bins-1. The extra clip at 1 shifted every value down a bin.
    idx = np.clip(np.digitize(tp, edges) - 1, 0, int(bins) - 1)
    by_bin = np.zeros(int(bins), dtype=float)
    for i, v in zip(idx, vol):
        by_bin[int(i)] += float(v)
    poc_i = int(np.argmax(by_bin))
    chosen = {poc_i}
    covered = by_bin[poc_i]
    target = value_area * float(by_bin.sum())
    while covered < target and len(chosen) < int(bins):
        left_i, right_i = min(chosen) - 1, max(chosen) + 1
        lv = by_bin[left_i] if left_i >= 0 else -1.0
        rv = by_bin[right_i] if right_i < int(bins) else -1.0
        if lv < 0 and rv < 0:
            break
        pick = left_i if lv >= rv else right_i
        chosen.add(pick)
        covered += by_bin[pick]
    return {
        "ok": True, "poc": float((edges[poc_i] + edges[poc_i + 1]) / 2.0),
        "val": float(edges[min(chosen)]), "vah": float(edges[max(chosen) + 1]),
        "lookback": int(len(d)), "bins": int(bins), "value_area": float(value_area),
        "note": "Volume binned by typical price; 70% value area.",
    }


def equal_level(swing_list: list[dict], atr_value: float, tol_mult: float = 0.25) -> dict | None:
    """Most recent pair of swing prices within tol_mult * ATR of each other."""
    if len(swing_list) < 2 or not math.isfinite(atr_value) or atr_value <= 0:
        return None
    tol = tol_mult * atr_value
    recent = swing_list[-12:]
    found = None
    for i in range(len(recent)):
        for j in range(i + 1, len(recent)):
            a, b = recent[i], recent[j]
            if abs(float(a["price"]) - float(b["price"])) <= tol:
                found = {"level": (float(a["price"]) + float(b["price"])) / 2.0,
                         "date_1": a["date"], "date_2": b["date"],
                         "index_2": int(b["index"])}
    return found


def find_zones(df: pd.DataFrame, max_zones: int = 20, base_min: int = 2,
               base_max: int = 5, tight_atr: float = 1.25,
               impulse_atr: float = 2.0, expiry_bars: int = 25,
               rally_atr: float = 3.0, invalidation_atr: float = 0.5) -> list[dict]:
    d = df.reset_index(drop=True)
    if len(d) < 30:
        return []
    d["atr14"] = atr(d, 14)
    sw = swings(d)
    zones = []
    for base_end in range(base_min, len(d) - 1):
        atr_b = float(d["atr14"].iloc[base_end])
        if not math.isfinite(atr_b) or atr_b <= 0:
            continue
        for k in range(base_max, base_min - 1, -1):
            start = base_end - k + 1
            if start < 1:
                continue
            base = d.iloc[start:base_end + 1]
            base_low, base_high = float(base["low"].min()), float(base["high"].max())
            if (not math.isfinite(base_low) or not math.isfinite(base_high)
                    or base_low <= 0 or (base_high - base_low) > tight_atr * atr_b):
                continue
            imp = d.iloc[base_end + 1]
            imp_range = float(imp["high"] - imp["low"])
            if not math.isfinite(imp_range) or imp_range <= impulse_atr * atr_b:
                continue
            prior_highs = [s for s in sw["highs"] if s["index"] + 2 <= start]
            prior_lows = [s for s in sw["lows"] if s["index"] + 2 <= start]
            demand = (float(imp["close"]) > float(imp["open"])
                      and bool(prior_highs) and float(imp["close"]) > float(prior_highs[-1]["price"]))
            supply = (float(imp["close"]) < float(imp["open"])
                      and bool(prior_lows) and float(imp["close"]) < float(prior_lows[-1]["price"]))
            if not (demand or supply):
                continue
            kind = "demand" if demand else "supply"
            eq = equal_level(prior_lows if demand else prior_highs, atr_b)
            touches, in_touch = 0, False
            first_touch_date, last_touch_date = "", ""
            sweep, invalidated, expired = False, False, False
            invalidation_date, expiration_reason = "", ""
            in_zone_now = False
            for j in range(base_end + 2, len(d)):
                row = d.iloc[j]
                o, h, l, c = (float(row["open"]), float(row["high"]),
                              float(row["low"]), float(row["close"]))
                bars_since = j - (base_end + 1)
                if demand and c < base_low - invalidation_atr * atr_b:
                    invalidated, invalidation_date = True, str(row["datetime"])[:10]
                    break
                if supply and c > base_high + invalidation_atr * atr_b:
                    invalidated, invalidation_date = True, str(row["datetime"])[:10]
                    break
                overlap = (l <= base_high and h >= base_low)
                if overlap:
                    in_zone_now = True
                    last_touch_date = str(row["datetime"])[:10]
                    if not in_touch:
                        touches += 1
                        if not first_touch_date:
                            first_touch_date = str(row["datetime"])[:10]
                        in_touch = True
                    if eq is not None:
                        level = float(eq["level"])
                        if demand and l < level and c > level and c >= base_low:
                            sweep = True
                        if supply and h > level and c < level and c <= base_high:
                            sweep = True
                else:
                    in_touch = False
                    in_zone_now = False
                if touches == 0 and bars_since > expiry_bars:
                    expired, expiration_reason = True, "untested after 25 bars"
                    break
                if touches == 0 and demand and h > base_high + rally_atr * atr_b:
                    expired, expiration_reason = True, "rallied more than 3 ATR away"
                    break
                if touches == 0 and supply and l < base_low - rally_atr * atr_b:
                    expired, expiration_reason = True, "fell more than 3 ATR away"
                    break
            active = not invalidated and not expired
            zones.append({
                "type": kind, "bottom": round(base_low, 4), "top": round(base_high, 4),
                "base_bars": int(k), "base_start": str(d["datetime"].iloc[start])[:10],
                "base_end": str(d["datetime"].iloc[base_end])[:10],
                "impulse_date": str(d["datetime"].iloc[base_end + 1])[:10],
                "created_index": int(base_end), "impulse_index": int(base_end + 1),
                "atr_at_creation": round(atr_b, 4), "impulse_atr": round(imp_range / atr_b, 2),
                "touches": int(touches), "fresh": bool(active and touches <= 1),
                "virgin": bool(active and touches == 0), "in_zone_now": bool(active and in_zone_now),
                "first_touch": first_touch_date, "last_touch": last_touch_date,
                "sweep": bool(sweep),
                "prior_equal_level": round(float(eq["level"]), 4) if eq else None,
                "invalidated": bool(invalidated), "invalidation_date": invalidation_date,
                "expired": bool(expired), "expiration_reason": expiration_reason,
                "active": bool(active),
            })
            break  # longest base first for this impulse
    zones.sort(key=lambda z: z["created_index"])
    return zones[-int(max_zones):]


def plan_for(zone: dict, opposing: dict | None, atr_value: float) -> dict:
    """Entry band, hard stop, target, reward-to-risk from one zone."""
    bottom, top = float(zone["bottom"]), float(zone["top"])
    a = float(atr_value)
    if not math.isfinite(a) or a <= 0:
        return {"ok": False, "error": "ATR is missing."}
    demand = zone["type"] == "demand"
    width = top - bottom
    if demand:
        entry_low, entry_high = top - 0.25 * width, top
        stop = bottom - 1.0 * a
    else:
        entry_low, entry_high = bottom, bottom + 0.25 * width
        stop = top + 1.0 * a
    entry = (entry_low + entry_high) / 2.0
    if not math.isfinite(stop) or stop <= 0:
        return {"ok": False, "error": "Stop price is zero or below."}
    target = float("nan")
    if opposing and opposing.get("type") != zone["type"]:
        target = float(opposing["bottom"]) if demand else float(opposing["top"])
    risk = (entry - stop) if demand else (stop - entry)
    reward = (target - entry) if demand else (entry - target)
    rr = (reward / risk) if (math.isfinite(reward) and risk > 0 and math.isfinite(target)) else float("nan")
    if demand and math.isfinite(target) and target <= entry:
        rr = float("nan")
    if not demand and math.isfinite(target) and target >= entry:
        rr = float("nan")
    return {
        "ok": True, "type": zone["type"], "entry_low": round(entry_low, 4),
        "entry_high": round(entry_high, 4), "entry_mid": round(entry, 4),
        "hard_stop": round(stop, 4), "target": round(target, 4) if math.isfinite(target) else float("nan"),
        "risk_per_share": round(risk, 4),
        "reward_risk": round(rr, 2) if math.isfinite(rr) else float("nan"),
        "passes_2r": bool(math.isfinite(rr) and rr >= 2.0),
        "passes_3r": bool(math.isfinite(rr) and rr >= 3.0),
        "target_source": "nearest opposing active zone" if opposing else "no opposing zone",
        "error": "",
    }


def structure_shift(df_intraday: pd.DataFrame, lookback: int = 40, pivot: int = 2) -> dict:
    """Bullish or bearish break of the latest confirmed swing in recent bars."""
    d = df_intraday.tail(max(20, int(lookback))).reset_index(drop=True)
    if len(d) < 8:
        return {"ok": False, "error": "Need at least 8 intraday bars."}
    sw = swings(d, pivot, pivot)
    last_close = float(d["close"].iloc[-1])
    bullish = False
    bearish = False
    if sw["highs"]:
        h = sw["highs"][-1]
        bullish = bool(h["index"] < len(d) - 1 and last_close > float(h["price"]))
    if sw["lows"]:
        l = sw["lows"][-1]
        bearish = bool(l["index"] < len(d) - 1 and last_close < float(l["price"]))
    return {"ok": True, "bullish_shift": bullish, "bearish_shift": bearish,
            "last_close": last_close, "error": ""}


def cvd_proxy(df_intraday: pd.DataFrame, lookback: int = 20) -> dict:
    """Bar-direction volume delta proxy, positive if recent buying dominates.

    Intraday bars carry no bid/ask trade direction, so this is a proxy:
    up bars add volume, down bars subtract volume, doji bars add zero.
    """
    d = df_intraday.tail(max(5, int(lookback))).reset_index(drop=True)
    if len(d) < 2:
        return {"ok": False, "error": "Need at least 2 bars."}
    vol = pd.to_numeric(d["volume"], errors="coerce").fillna(0.0)
    delta = np.where(d["close"] > d["open"], vol,
                     np.where(d["close"] < d["open"], -vol, 0.0))
    change = float(np.sum(delta))
    return {"ok": True, "cvd_proxy": change, "positive": bool(change > 0),
            "bars": int(len(d)), "note": "Bar-direction volume proxy, not bid/ask CVD.", "error": ""}


def intraday_confirmation(ticker: str, cache_dir=None) -> dict:
    from ohlcv import load_intraday
    out = {"ok": True, "timeframes": {}, "confirmed": False,
           "note": "Requires 15m/1H saved bars. Uses structure break or positive CVD proxy."}
    for iv in ("1h", "15m"):
        d = load_intraday(ticker, iv, cache_dir)
        if d is None or len(d) < 8:
            out["timeframes"][iv] = {"ok": False, "error": "No saved bars."}
            continue
        st = structure_shift(d)
        cv = cvd_proxy(d)
        tf = {"ok": bool(st.get("ok") and cv.get("ok")),
              "structure": st, "cvd": cv,
              "bullish": bool(st.get("bullish_shift") or cv.get("positive"))}
        out["timeframes"][iv] = tf
        if tf["ok"] and tf["bullish"]:
            out["confirmed"] = True
    out["ok"] = any(tf.get("ok") for tf in out["timeframes"].values())
    return out


def snapshot(ticker: str, cache_dir=None) -> dict:
    from ohlcv import load_daily, max_overnight_gap
    t = str(ticker or "").strip().upper().replace(".", "-")
    d = load_daily(t, cache_dir)
    if d is None or len(d) < 60:
        return {"ok": False, "ticker": t,
                "error": "No saved daily OHLCV. Run tools/ohlcv.py --ticker TICKER --fetch."}
    d = d.reset_index(drop=True)
    closes = d["close"].astype(float)
    a_series = atr(d, 14)
    last_atr = float(a_series.iloc[-1])
    sw = swings(d)
    demand_anchor = sw["lows"][-1]["index"] if sw["lows"] else None
    supply_anchor = sw["highs"][-1]["index"] if sw["highs"] else None
    vwap_d = anchored_vwap(d, demand_anchor)
    vwap_s = anchored_vwap(d, supply_anchor)
    vp = volume_profile(d, lookback=60, bins=24)
    z20 = zscore_20(closes, 20)
    rsi = rsi_wilder(closes, 14)
    rsi_last = float(rsi.iloc[-1]) if len(rsi) and pd.notna(rsi.iloc[-1]) else float("nan")
    cross = None
    try:
        from technical_context import rsi_cross_above_40
        cross = rsi_cross_above_40(closes, 14, 10)
    except Exception:
        cross = {}
    zones = find_zones(d)
    active = [z for z in zones if z["active"]]
    demand = [z for z in active if z["type"] == "demand"]
    supply = [z for z in active if z["type"] == "supply"]
    fresh_active = [x for x in active if x["touches"] <= 1]
    fresh_demand = [x for x in fresh_active if x["type"] == "demand"]
    fresh_supply = [x for x in fresh_active if x["type"] == "supply"]
    plans = []
    for z in fresh_demand[-2:] + fresh_supply[-2:]:
        if z["type"] == "demand":
            opps = [s for s in supply if s["bottom"] > z["top"]]
            opp = min(opps, key=lambda s: s["bottom"]) if opps else None
        else:
            opps = [s for s in demand if s["top"] < z["bottom"]]
            opp = max(opps, key=lambda s: s["top"]) if opps else None
        plans.append({"zone": z, "plan": plan_for(z, opp, last_atr)})
    gap = max_overnight_gap(d, 3)
    last = d.iloc[-1]
    return {
        "ok": True, "ticker": t, "date": str(last["datetime"])[:10],
        "close": round(float(last["close"]), 4), "atr14": round(last_atr, 4) if math.isfinite(last_atr) else float("nan"),
        "rsi14": round(rsi_last, 2) if math.isfinite(rsi_last) else float("nan"),
        "rsi_cross_above_40_recent": bool(cross.get("crossed_recent")) if isinstance(cross, dict) else False,
        "zscore20": round(z20, 3) if math.isfinite(z20) else float("nan"),
        "zscore20_at_or_below_minus_1_5": bool(math.isfinite(z20) and z20 <= -1.5),
        "trend": trend_filter(closes),
        "anchored_vwap_demand": vwap_d, "anchored_vwap_supply": vwap_s,
        "volume_profile": vp, "gap": gap,
        "zones": zones, "plans": plans,
        "intraday": intraday_confirmation(t, cache_dir),
        "note": "Single-stock research from saved daily OHLCV. Not backtested, not in any score.",
    }


def _toy_df() -> pd.DataFrame:
    """Crafted daily bars with a prior swing high, tight base and demand impulse."""
    rows = []
    # 50 warmup bars in a gentle range with one swing high near 105.
    base = pd.Timestamp("2025-01-01")
    for i in range(60):
        px = 100.0 + (i % 5) * 0.4
        if i == 10:
            px = 106.0  # swing high
        if i == 25:
            px = 94.0   # swing low
        rows.append({"datetime": base + pd.Timedelta(days=i),
                     "open": px, "high": px + 0.6, "low": px - 0.6,
                     "close": px + 0.1, "volume": 1_000_000.0})
    # Tight 3-bar base at 100..100.9 then impulse breaking the 106 high.
    for j in range(3):
        rows.append({"datetime": base + pd.Timedelta(days=60 + j),
                     "open": 100.2, "high": 100.8, "low": 99.9, "close": 100.5,
                     "volume": 900_000.0})
    rows.append({"datetime": base + pd.Timedelta(days=63),
                 "open": 100.6, "high": 109.0, "low": 100.4, "close": 108.5,
                 "volume": 3_000_000.0})
    # First retest into the zone, then leave.
    rows.append({"datetime": base + pd.Timedelta(days=64),
                 "open": 107.0, "high": 107.2, "low": 100.4, "close": 101.0,
                 "volume": 1_500_000.0})
    rows.append({"datetime": base + pd.Timedelta(days=65),
                 "open": 101.0, "high": 104.0, "low": 101.0, "close": 103.5,
                 "volume": 1_200_000.0})
    return pd.DataFrame(rows)


def self_check() -> bool:
    d = _toy_df()
    a = atr(d, 14)
    assert len(a) == len(d) and pd.notna(a.iloc[-1]) and float(a.iloc[-1]) > 0
    # Exact Wilder check: the first value is the simple mean of the first 14
    # true ranges, and the next is the recursive (previous * 13 + TR) / 14.
    tr_h, tr_l, tr_c = d["high"].astype(float), d["low"].astype(float), d["close"].astype(float)
    tr_want = []
    for i in range(len(d)):
        if i == 0:
            tr_want.append(tr_h.iloc[0] - tr_l.iloc[0])
        else:
            tr_want.append(max(tr_h.iloc[i] - tr_l.iloc[i],
                               abs(tr_h.iloc[i] - tr_c.iloc[i - 1]),
                               abs(tr_l.iloc[i] - tr_c.iloc[i - 1])))
    seed_first = float(np.mean(tr_want[:14]))
    assert abs(float(a.iloc[13]) - seed_first) < 1e-12
    assert abs(float(a.iloc[14]) - ((seed_first * 13 + tr_want[14]) / 14)) < 1e-12
    assert a.iloc[:13].isna().all()
    # Anchored VWAP hand check on two bars.
    two = pd.DataFrame({
        "datetime": pd.to_datetime(["2025-01-01", "2025-01-02"]),
        "high": [11.0, 13.0], "low": [9.0, 11.0], "close": [10.0, 12.0],
        "open": [10.0, 11.0], "volume": [100.0, 300.0],
    })
    vw = anchored_vwap(two, 0)
    # typical prices 10 and 12; weights 100 and 300 -> vwap 11.5; sd = 0.8660254
    assert vw["ok"] and abs(vw["vwap"] - 11.5) < 1e-9
    assert abs(vw["sd"] - math.sqrt(0.75)) < 1e-9
    assert abs(vw["minus_2sd"] - (11.5 - 2 * math.sqrt(0.75))) < 1e-9

    vp = volume_profile(d.tail(40), lookback=40, bins=12)
    assert vp["ok"] and vp["val"] <= vp["poc"] <= vp["vah"]
    # Four equal-width bins: typical prices 10, 20, 30 and 40. The 100-volume
    # bar at 30 must land in bin 3 (center 28.75), not one bin lower.
    vp_test = volume_profile(pd.DataFrame({
        "high": [10.5, 20.5, 30.5, 40.5], "low": [9.5, 19.5, 29.5, 39.5],
        "close": [10.0, 20.0, 30.0, 40.0], "open": [10.0, 20.0, 30.0, 40.0],
        "volume": [1.0, 1.0, 100.0, 1.0],
        "datetime": pd.date_range("2025-01-01", periods=4, freq="D"),
    }), lookback=4, bins=4)
    assert vp_test["ok"] and abs(vp_test["poc"] - 28.75) < 1e-9
    assert abs(vp_test["val"] - 25.0) < 1e-9 and abs(vp_test["vah"] - 32.5) < 1e-9

    zones = find_zones(d)
    assert zones, "toy demand zone was not found"
    z = [x for x in zones if x["type"] == "demand"][0]
    assert abs(z["bottom"] - 99.9) < 1e-9 and abs(z["top"] - 100.8) < 1e-9
    assert z["base_bars"] == 3 and z["touches"] == 1
    assert z["fresh"] and not z["virgin"] and z["active"] and not z["invalidated"]
    assert not z["in_zone_now"]  # the last toy bar is above the zone

    # Sweep: wick under prior equal swing lows (94) and reclaim zone.
    rows = []
    base = pd.Timestamp("2025-01-01")
    for i in range(70):
        px = 100.0 + (i % 5) * 0.4
        if i in (10, 20):
            px = 94.0  # equal lows near swing low tolerance
        if i == 45:
            px = 106.0  # prior swing high
        rows.append({"datetime": base + pd.Timedelta(days=i),
                     "open": px, "high": px + 0.6, "low": px - 0.6,
                     "close": px + 0.1, "volume": 1_000_000.0})
    for j in range(2):
        rows.append({"datetime": base + pd.Timedelta(days=70 + j),
                     "open": 100.2, "high": 100.8, "low": 99.9, "close": 100.5,
                     "volume": 900_000.0})
    rows.append({"datetime": base + pd.Timedelta(days=72),
                 "open": 100.6, "high": 109.0, "low": 100.4, "close": 108.5,
                 "volume": 3_000_000.0})
    rows.append({"datetime": base + pd.Timedelta(days=73),
                 "open": 101.0, "high": 101.5, "low": 93.0, "close": 100.5,
                 "volume": 2_000_000.0})
    d2 = pd.DataFrame(rows)
    z2 = [x for x in find_zones(d2) if x["type"] == "demand"]
    assert z2 and z2[-1]["sweep"] and z2[-1]["prior_equal_level"] is not None

    plan = plan_for(z, {"type": "supply", "bottom": 112.0, "top": 114.0}, float(a.iloc[-1]))
    assert plan["ok"] and plan["hard_stop"] < z["bottom"] and plan["target"] == 112.0
    assert math.isfinite(plan["reward_risk"]) and plan["reward_risk"] > 0

    # Invalidation: body closes under bottom - 0.5 ATR.
    d3 = pd.concat([d, pd.DataFrame([{
        "datetime": pd.Timestamp("2025-01-02") + pd.Timedelta(days=70),
        "open": 101.0, "high": 101.2, "low": 90.0, "close": 92.0, "volume": 1e6}])],
        ignore_index=True)
    z3 = [x for x in find_zones(d3) if x["type"] == "demand" and x["top"] > 100 and x["bottom"] > 99]
    assert any(x["invalidated"] for x in z3)

    # Expiry: no retest for more than 25 bars.
    d4 = d.iloc[:64].copy()
    for j in range(30):
        d4.loc[len(d4)] = {"datetime": pd.Timestamp("2025-03-01") + pd.Timedelta(days=j),
                           "open": 108.0, "high": 109.0, "low": 107.0, "close": 108.5,
                           "volume": 1e6}
    z4 = [x for x in find_zones(d4) if x["type"] == "demand"]
    assert any(x["expired"] and not x["active"] for x in z4)

    # Supply mirror: flip prices around 300 so the same base is a supply zone.
    inv = d.copy()
    for col in ("open", "close"):
        inv[col] = 300.0 - inv[col]
    new_high = 300.0 - inv["low"]
    new_low = 300.0 - inv["high"]
    inv["high"], inv["low"] = new_high, new_low
    sup = [x for x in find_zones(inv) if x["type"] == "supply"]
    assert sup and abs(sup[-1]["bottom"] - (300.0 - 100.8)) < 1e-6
    assert abs(sup[-1]["top"] - (300.0 - 99.9)) < 1e-6

    st = structure_shift(d)
    assert st["ok"] and isinstance(st["bullish_shift"], bool)
    cv = cvd_proxy(d)
    assert cv["ok"] and isinstance(cv["positive"], bool)
    print("zone_analysis: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--ticker" in sys.argv:
        i = sys.argv.index("--ticker")
        tick = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        snap = snapshot(tick)
        if not snap["ok"]:
            print(snap["error"])
            raise SystemExit(1)
        print(f"{snap['ticker']} as of {snap['date']} close {snap['close']} | ATR14 {snap['atr14']} | "
              f"RSI14 {snap['rsi14']} | 20d Z {snap['zscore20']}")
        vp = snap["volume_profile"]
        print(f"Volume profile: POC {vp['poc']:.2f} VAL {vp['val']:.2f} VAH {vp['vah']:.2f}")
        for lab in ("anchored_vwap_demand", "anchored_vwap_supply"):
            v = snap[lab]
            if v.get("ok"):
                print(f"{lab}: anchor {v['anchor_date']} VWAP {v['vwap']:.2f} "
                      f"-2SD {v['minus_2sd']:.2f} +2SD {v['plus_2sd']:.2f}")
        zones = snap["zones"]
        print(f"Zones found: {len(zones)}; active {sum(1 for z in zones if z['active'])}")
        for z in zones[-5:]:
            print(f"  {z['type']} {z['bottom']}..{z['top']} base {z['base_bars']} bars "
                  f"impulse {z['impulse_date']} touches {z['touches']} fresh {z['fresh']} "
                  f"sweep {z['sweep']} invalidated {z['invalidated']} expired {z['expired']}")
        for item in snap["plans"]:
            pl = item["plan"]
            if pl.get("ok"):
                print(f"Plan {pl['type']}: entry {pl['entry_low']}..{pl['entry_high']} "
                      f"stop {pl['hard_stop']} target {pl['target']} R:R {pl['reward_risk']} "
                      f"(3R pass: {pl['passes_3r']})")
        ia = snap["intraday"]
        print(f"Intraday confirmation: {ia['confirmed']} "
              f"(ok {ia['ok']}; {ia['note']})")
        gap = snap["gap"]
        print(f"Max overnight gap 3y: {gap.get('max_gap_pct', 'N/A')}% on {gap.get('date', '')}; "
              f"gap floor 0.75x: "
              f"{(0.75 * gap['max_gap_pct']):.2f}%" if gap.get("ok") else "Max overnight gap: N/A")
    else:
        print(__doc__)
