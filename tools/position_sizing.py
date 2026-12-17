#!/usr/bin/env python3
"""Position sizing and Quarter-Kelly calculators from the notes.

These are pure formulas with hand-worked checks. They are context tools and
do not change any score, rank, bucket or buy zone.

    python tools/position_sizing.py --check
"""
from __future__ import annotations

import math
import sys

MAX_POSITION_PCT = 15.0   # hard cap in the notes: 10% to 15% of equity
MAX_RISK_PCT = 1.5        # hard cap in the notes: 1.0% to 1.5% per trade


def _finite(x) -> bool:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return False
    return math.isfinite(v)


def stop_based_size(equity, risk_pct, entry, stop,
                    max_weight_pct: float = MAX_POSITION_PCT,
                    max_risk_pct: float = MAX_RISK_PCT,
                    max_gap_pct: float | None = None) -> dict:
    """Shares from risk per trade, with the notes' hard guardrails.

    Formula: Shares = (Account Equity * Risk % per Trade) / |Entry - Stop|.
    Long positions only: the stop must be below the entry price.
    Risk above max_risk_pct is cut to max_risk_pct; position value above
    max_weight_pct of equity is cut to that cap.
    When max_gap_pct is given, risk per share is the larger of the stop
    distance and 0.75 * max_gap_pct% * entry (the notes' overnight-gap floor).
    """
    vals = (equity, risk_pct, entry, stop, max_weight_pct, max_risk_pct)
    if not all(_finite(v) for v in vals):
        return {"ok": False, "error": "All inputs must be numbers."}
    equity, risk_pct, entry, stop = map(float, (equity, risk_pct, entry, stop))
    max_weight_pct, max_risk_pct = float(max_weight_pct), float(max_risk_pct)
    if equity <= 0:
        return {"ok": False, "error": "Account equity must be above zero."}
    if entry <= 0 or stop <= 0:
        return {"ok": False, "error": "Entry and stop must be above zero."}
    if stop >= entry:
        return {"ok": False, "error": "Stop must be below entry for a long position."}
    if risk_pct <= 0:
        return {"ok": False, "error": "Risk per trade must be above zero."}
    if max_weight_pct <= 0 or max_risk_pct <= 0:
        return {"ok": False, "error": "Caps must be above zero."}

    capped_risk = risk_pct > max_risk_pct + 1e-12
    used_risk = min(risk_pct, max_risk_pct)
    budget = equity * used_risk / 100.0
    per_share = entry - stop
    gap_floor = 0.0
    if max_gap_pct is not None and _finite(max_gap_pct) and float(max_gap_pct) >= 0:
        gap_floor = 0.75 * float(max_gap_pct) / 100.0 * entry
    effective_risk = max(per_share, gap_floor)
    used_gap = gap_floor > per_share + 1e-12
    raw_shares = budget / effective_risk
    max_value = equity * max_weight_pct / 100.0
    max_shares = max_value / entry
    shares = int(math.floor(min(raw_shares, max_shares) + 1e-9))
    shares = max(0, shares)
    position_value = shares * entry
    risk_dollars = shares * effective_risk
    capped_position = raw_shares > max_shares + 1e-9
    notes = []
    if capped_risk:
        notes.append(f"Risk per trade cut from {risk_pct:.2f}% to {max_risk_pct:.2f}%.")
    if capped_position:
        notes.append(f"Position cut to the {max_weight_pct:.1f}% equity cap.")
    if used_gap:
        notes.append(f"Gap floor raised risk per share from ${per_share:.2f} to ${effective_risk:.2f}.")
    if shares == 0:
        notes.append("Budget is below one whole share at this price.")
    return {
        "ok": True, "shares": shares, "position_value": round(position_value, 2),
        "weight_pct": round(position_value / equity * 100.0, 2) if equity else 0.0,
        "risk_dollars": round(risk_dollars, 2),
        "risk_pct_actual": round(risk_dollars / equity * 100.0, 3) if equity else 0.0,
        "risk_per_share": round(effective_risk, 4),
        "stop_distance": round(per_share, 4),
        "gap_floor_per_share": round(gap_floor, 4), "used_gap": bool(used_gap),
        "raw_shares": round(raw_shares, 2),
        "raw_risk_pct": round(risk_pct, 2),
        "used_risk_pct": round(used_risk, 2),
        "capped_risk": capped_risk, "capped_position": capped_position,
        "notes": notes, "error": "",
    }


def quarter_kelly_discrete(win_rate, payoff, fraction: float = 0.25,
                           max_weight_pct: float = MAX_POSITION_PCT) -> dict:
    """Quarter-Kelly from a win rate (0-1) and average win / average loss ratio.

    Formula: f* = fraction * (p * b - q) / b, where q = 1 - p.
    A negative edge gives 0, never a short position. The result is capped at
    max_weight_pct of equity.
    """
    if not all(_finite(v) for v in (win_rate, payoff, fraction)):
        return {"ok": False, "error": "Inputs must be numbers."}
    p, b, c = map(float, (win_rate, payoff, fraction))
    if not 0 <= p <= 1:
        return {"ok": False, "error": "Win rate must be between 0 and 1."}
    if b <= 0:
        return {"ok": False, "error": "Payoff ratio must be above zero."}
    if c <= 0:
        return {"ok": False, "error": "Fraction must be above zero."}
    q = 1.0 - p
    edge = p * b - q
    raw = 0.0 if edge <= 0 else c * edge / b
    raw_pct = raw * 100.0
    cap = float(max_weight_pct) if max_weight_pct is not None and _finite(max_weight_pct) else None
    weight_pct = min(raw_pct, cap) if cap is not None else raw_pct
    return {"ok": True, "raw_weight_pct": round(raw_pct, 3),
            "weight_pct": round(max(0.0, weight_pct), 3),
            "capped": cap is not None and raw_pct > cap + 1e-12,
            "edge": round(edge, 4), "error": ""}


def quarter_kelly_continuous(expected_return, risk_free, volatility,
                             fraction: float = 0.25,
                             max_weight_pct: float = MAX_POSITION_PCT) -> dict:
    """Quarter-Kelly weight for continuous returns (all rates are decimals).

    Formula: w = fraction * (mu - r_f) / sigma^2.
    Negative excess return gives 0. The weight is capped at max_weight_pct.
    """
    if not all(_finite(v) for v in (expected_return, risk_free, volatility, fraction)):
        return {"ok": False, "error": "Inputs must be numbers."}
    mu, rf, sigma, c = map(float, (expected_return, risk_free, volatility, fraction))
    if sigma <= 0:
        return {"ok": False, "error": "Volatility must be above zero."}
    if c <= 0:
        return {"ok": False, "error": "Fraction must be above zero."}
    var = sigma * sigma
    raw = c * (mu - rf) / var
    raw = max(0.0, raw)
    raw_pct = raw * 100.0
    cap = float(max_weight_pct) if max_weight_pct is not None and _finite(max_weight_pct) else None
    weight_pct = min(raw_pct, cap) if cap is not None else raw_pct
    return {"ok": True, "raw_weight_pct": round(raw_pct, 3),
            "weight_pct": round(max(0.0, weight_pct), 3),
            "capped": cap is not None and raw_pct > cap + 1e-12,
            "variance": round(var, 6), "error": ""}


def gap_adjusted_risk(entry, stop, max_gap_3yr) -> dict:
    """Risk per share with the notes' overnight-gap floor.

    Risk_Per_Share = max(Entry - Stop, 0.75 * Max_Overnight_Gap_3Yr).
    When no gap history is available, the stop distance is used and the gap
    floor is marked as not applied.
    """
    if not all(_finite(v) for v in (entry, stop)):
        return {"ok": False, "error": "Entry and stop must be numbers."}
    entry, stop = float(entry), float(stop)
    if entry <= 0 or stop <= 0 or stop >= entry:
        return {"ok": False, "error": "Stop must be below a positive entry."}
    base = entry - stop
    if not _finite(max_gap_3yr) or float(max_gap_3yr) < 0:
        return {"ok": True, "base_risk": round(base, 4), "gap_floor": None,
                "risk_per_share": round(base, 4), "used_gap": False,
                "note": "Max overnight gap is not available; stop distance used.", "error": ""}
    gap_floor = 0.75 * float(max_gap_3yr)
    risk = max(base, gap_floor)
    return {"ok": True, "base_risk": round(base, 4),
            "gap_floor": round(gap_floor, 4), "risk_per_share": round(risk, 4),
            "used_gap": gap_floor > base + 1e-12,
            "note": "Gap floor is larger than the stop distance." if gap_floor > base + 1e-12 else "",
            "error": ""}


def macro_circuit_breaker(benchmark_above_200dma) -> dict:
    """Notes' macro circuit breaker: below 200-DMA cuts c=0.25 to 0.10 and Z to -2.2."""
    if benchmark_above_200dma is None or not _finite(benchmark_above_200dma):
        return {"ok": True, "known": False, "below_200dma": None,
                "kelly_fraction": 0.25, "min_entry_z": -1.5,
                "note": "Benchmark 200-DMA status unknown; base Quarter-Kelly kept."}
    below = not bool(benchmark_above_200dma)
    return {"ok": True, "known": True, "below_200dma": bool(below),
            "kelly_fraction": 0.10 if below else 0.25,
            "min_entry_z": -2.2 if below else -1.5,
            "note": ("Benchmark below 200-DMA: c cut to 0.10 and entry Z floor raised to -2.2."
                     if below else "Benchmark above 200-DMA: c stays 0.25 and entry Z floor -1.5.")}


def stop_price_hit(close, stop_price) -> dict:
    """Sell 100% when the close is below the hard stop price (long only).

    The QVMT sell note says: sell 100% if daily close < Stop Price. This helper
    applies that rule to one supplied close; it does not place an order.
    """
    if not all(_finite(v) for v in (close, stop_price)):
        return {"ok": False, "error": "Close and stop price must be numbers."}
    c, s = float(close), float(stop_price)
    if c <= 0 or s <= 0:
        return {"ok": False, "error": "Close and stop price must be above zero."}
    hit = c < s
    return {"ok": True, "triggered": bool(hit), "close": c, "stop_price": s,
            "action": "Sell 100%" if hit else "Hold",
            "rule": "Sell 100% if daily close < Stop Price.", "error": ""}


def self_check() -> bool:
    a = stop_based_size(100000, 1.0, 100, 90)
    assert a["ok"] and a["shares"] == 100 and a["weight_pct"] == 10.0
    assert a["risk_dollars"] == 1000.0 and not a["capped_risk"] and not a["capped_position"]

    b = stop_based_size(100000, 2.0, 100, 90)
    assert b["ok"] and b["capped_risk"] and b["used_risk_pct"] == 1.5
    assert b["shares"] == 150 and b["weight_pct"] == 15.0

    c = stop_based_size(100000, 1.0, 100, 99.5)
    assert c["ok"] and c["capped_position"] and c["shares"] == 150
    assert c["weight_pct"] == 15.0 and c["risk_dollars"] == 75.0

    bad = stop_based_size(100000, 1.0, 100, 105)
    assert not bad["ok"] and "below entry" in bad["error"]
    assert not stop_based_size(0, 1, 100, 90)["ok"]

    k = quarter_kelly_discrete(0.55, 2.5)
    assert k["ok"] and abs(k["raw_weight_pct"] - 9.25) < 1e-9 and not k["capped"]
    assert quarter_kelly_discrete(0.5, 1.0)["weight_pct"] == 0.0
    kc = quarter_kelly_discrete(0.90, 5.0)
    assert kc["capped"] and kc["weight_pct"] == 15.0
    assert not quarter_kelly_discrete(1.2, 2.0)["ok"]

    cont = quarter_kelly_continuous(0.12, 0.045, 0.25)
    assert cont["ok"] and abs(cont["raw_weight_pct"] - 30.0) < 1e-9 and cont["capped"]
    assert cont["weight_pct"] == 15.0
    assert quarter_kelly_continuous(0.03, 0.045, 0.25)["weight_pct"] == 0.0
    assert not quarter_kelly_continuous(0.1, 0.04, 0.0)["ok"]

    gp = stop_based_size(100000, 1.0, 100, 99, max_gap_pct=5.0)
    assert gp["ok"] and gp["used_gap"] and gp["gap_floor_per_share"] == 3.75
    assert gp["risk_per_share"] == 3.75 and gp["shares"] == 150
    assert not stop_based_size(100000, 1.0, 100, 99)["used_gap"]
    cb_off = macro_circuit_breaker(True)
    cb_on = macro_circuit_breaker(False)
    cb_unknown = macro_circuit_breaker(None)
    assert cb_off["kelly_fraction"] == 0.25 and cb_off["min_entry_z"] == -1.5
    assert cb_on["kelly_fraction"] == 0.10 and cb_on["min_entry_z"] == -2.2
    assert not cb_unknown["known"] and cb_unknown["kelly_fraction"] == 0.25
    cb_nan = macro_circuit_breaker(float("nan"))
    assert not cb_nan["known"] and cb_nan["below_200dma"] is None

    g = gap_adjusted_risk(100, 90, 20)
    assert g["ok"] and g["risk_per_share"] == 15.0 and g["used_gap"]
    assert gap_adjusted_risk(100, 90, 8)["risk_per_share"] == 10.0
    assert gap_adjusted_risk(100, 90, float("nan"))["risk_per_share"] == 10.0

    sh = stop_price_hit(89.99, 90.0)
    assert sh["ok"] and sh["triggered"] and sh["action"] == "Sell 100%"
    assert not stop_price_hit(90.0, 90.0)["triggered"]
    assert not stop_price_hit(95.0, 90.0)["triggered"]
    assert not stop_price_hit(0, 90.0)["ok"] and not stop_price_hit(95.0, "bad")["ok"]
    print("position_sizing: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
