#!/usr/bin/env python3
"""Monthly volatility rebalance helper for a small holding list.

Recalculates Quarter-Kelly target weights from user inputs, compares current
holding weights with those targets, and flags winners above 1.5 times target.
Cash from trims is held unless a caller passes a list of redeploy candidates.
No QVMT Top-20% list or fresh-zone filter is built here: that list is still
blocked by the freeze and by missing whole-universe inputs.

All inputs are decimals (0.12 = 12%). This is context only: it does not change
any score, rank, bucket, buy zone or frozen panel, and it is not tax advice.

    python tools/portfolio_rebalance.py --check
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from position_sizing import quarter_kelly_continuous  # noqa: E402


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def kelly_target_weights(items, risk_free: float = 0.045, fraction: float = 0.25,
                        cap: float = 0.15) -> dict:
    """Quarter-Kelly weights for each item, scaled to sum at most 1.

    Each item needs ticker, expected_return and volatility as decimals. Negative
    edges get zero. The weights are scaled down together if the sum is above 1;
    the rest is cash.
    """
    rows = []
    raw: dict[str, float] = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        ticker = str(it.get("ticker") or "").strip().upper().replace(".", "-")
        if not ticker:
            continue
        mu = _num(it.get("expected_return"))
        vol = _num(it.get("volatility"))
        got = quarter_kelly_continuous(mu, risk_free, vol, fraction=fraction,
                                       max_weight_pct=cap * 100.0) \
            if math.isfinite(mu) and math.isfinite(vol) else {
                "ok": False, "error": "Expected return or volatility is missing."}
        w = float(got.get("weight_pct", 0.0)) / 100.0 if got.get("ok") else 0.0
        raw[ticker] = max(0.0, w)
        rows.append({"ticker": ticker, "weight_before_scale": raw[ticker],
                     "ok": bool(got.get("ok")),
                     "error": "" if got.get("ok") else got.get("error", "")})
    total = sum(raw.values())
    scale = 1.0 / total if total > 1.0 else 1.0
    weights = {t: round(w * scale, 6) for t, w in raw.items()}
    for r in rows:
        r["target_weight"] = weights.get(r["ticker"], 0.0)
    return {"ok": bool(weights), "weights": weights, "rows": rows,
            "cash_weight": round(1.0 - sum(weights.values()), 6),
            "scaled": bool(scale < 1.0),
            "error": "" if weights else "No valid items."}


def rebalance_plan(current_values, target_weights, candidates=None,
                   multiple: float = 1.5, band: float = 0.02) -> dict:
    """Compare current dollar values with target weights and list trades.

    `current_values` is {ticker: dollar value}. `target_weights` is
    {ticker: weight of total portfolio}. A winner is trimmed when its current
    weight is above `multiple` times its target weight; the trim brings it back
    to target weight. `candidates` is an optional list of tickers that may
    receive trim cash; without it, trim cash stays in cash.
    """
    vals = {}
    for k, v in (current_values or {}).items():
        t = str(k or "").strip().upper().replace(".", "-")
        x = _num(v)
        if t and math.isfinite(x) and x > 0:
            vals[t] = x
    total = sum(vals.values())
    if total <= 0:
        return {"ok": False, "error": "Total holding value must be above zero."}
    tw = {}
    for k, w in (target_weights or {}).items():
        t = str(k or "").strip().upper().replace(".", "-")
        x = _num(w)
        if t and math.isfinite(x) and x > 0:
            tw[t] = x
    sum_tw = sum(tw.values())
    if sum_tw > 1.000001:
        tw = {t: w / sum_tw for t, w in tw.items()}
    rows = []
    trims = {}
    redeploy_cash = 0.0
    for t in sorted(set(vals) | set(tw)):
        cur = vals.get(t, 0.0)
        cur_w = cur / total if total else 0.0
        target = tw.get(t, 0.0)
        target_val = target * total
        diff = target_val - cur
        action = "Hold"
        trim_amt = 0.0
        if target > 0 and cur_w > target * multiple + 1e-12:
            action = "Trim"
            trim_amt = max(0.0, cur - target_val)
            trims[t] = trim_amt
            redeploy_cash += trim_amt
        elif cur > 0 and cur_w > target + band and target > 0:
            action = "Trim to target"
            trim_amt = max(0.0, cur - target_val)
            trims[t] = trim_amt
            redeploy_cash += trim_amt
        elif t not in vals and target > 0:
            action = "Add"
        elif diff > total * band:
            action = "Add"
        elif cur > 0 and target == 0:
            action = "Exit"
            trim_amt = cur
            trims[t] = trim_amt
            redeploy_cash += trim_amt
        rows.append({"ticker": t, "current_value": round(cur, 2),
                     "current_weight": round(cur_w, 6),
                     "target_weight": round(target, 6),
                     "target_value": round(target_val, 2),
                     "trim_amount": round(trim_amt, 2), "action": action})
    add_total = sum(max(0.0, r["target_value"] - r["current_value"])
                    for r in rows if r["action"] == "Add")
    # Trim cash first funds the Add rows needed to reach target weights. Only
    # cash left after those adds is offered to outside candidates; otherwise
    # the same dollar is reported twice, once for a target Add and once for a
    # redeploy candidate.
    spare_cash = max(0.0, redeploy_cash - add_total)
    deploy = []
    if candidates and spare_cash > 0:
        uniq = []
        for c in candidates:
            t = str(c or "").strip().upper().replace(".", "-")
            if t and t not in uniq and t not in vals and t not in tw:
                uniq.append(t)
        if uniq:
            each = spare_cash / len(uniq)
            deploy = [{"ticker": t, "amount": round(each, 2)} for t in uniq]
    return {"ok": True, "total_value": round(total, 2), "rows": rows,
            "trim_total": round(sum(trims.values()), 2),
            "cash_from_trims": round(redeploy_cash, 2),
            "target_add_total": round(add_total, 2),
            "redeploy_cash": round(spare_cash, 2),
            "trim_winners": [t for t in trims],
            "redeploy": deploy,
            "note": ("Trim cash first fills target Add rows; any cash left stays in "
                     "cash unless a candidate list is provided. No QVMT Top-20% list "
                     "or fresh-zone test is done here."),
            "error": ""}


def self_check() -> bool:
    k = kelly_target_weights([
        {"ticker": "AAA", "expected_return": 0.12, "volatility": 0.25},
        {"ticker": "BBB", "expected_return": 0.08, "volatility": 0.20},
        {"ticker": "CCC", "expected_return": 0.15, "volatility": 0.30},
    ], risk_free=0.045)
    assert k["ok"]
    for t in ("AAA", "BBB", "CCC"):
        assert abs(k["weights"][t] - 0.15) < 1e-9, k["weights"]
    assert not k["scaled"] and abs(k["cash_weight"] - 0.55) < 1e-9
    assert len(k["rows"]) == 3 and all(r["ok"] for r in k["rows"])
    many = kelly_target_weights([{"ticker": f"T{i}", "expected_return": 0.20,
                                   "volatility": 0.20} for i in range(8)],
                                risk_free=0.045)
    assert many["ok"] and many["scaled"]
    assert abs(sum(many["weights"].values()) - 1.0) < 1e-6
    assert abs(many["cash_weight"]) < 1e-6

    low = kelly_target_weights([{"ticker": "LOW", "expected_return": 0.02,
                                 "volatility": 0.30}], risk_free=0.045)
    assert low["weights"]["LOW"] == 0.0 and low["cash_weight"] == 1.0
    assert not kelly_target_weights([])["ok"]

    # Current 60/40; target 30/70. AAA is 2x target, so trim it back to 30.
    plan = rebalance_plan({"AAA": 600.0, "BBB": 400.0},
                          {"AAA": 0.30, "BBB": 0.70})
    assert plan["ok"] and plan["total_value"] == 1000.0
    a = next(r for r in plan["rows"] if r["ticker"] == "AAA")
    b = next(r for r in plan["rows"] if r["ticker"] == "BBB")
    assert a["action"] == "Trim" and abs(a["trim_amount"] - 300.0) < 1e-9
    assert b["action"] == "Add" and abs(b["target_value"] - 700.0) < 1e-9
    assert abs(plan["trim_total"] - 300.0) < 1e-9
    assert plan["redeploy"] == []
    with_c = rebalance_plan({"AAA": 600.0, "BBB": 400.0},
                            {"AAA": 0.30, "BBB": 0.70},
                            candidates=["DDD", "EEE", "AAA"])
    # All 300 of trim cash funds BBB's target Add, so nothing is double-spent.
    assert with_c["target_add_total"] == 300.0 and with_c["redeploy_cash"] == 0.0
    assert with_c["redeploy"] == []
    # With spare cash after target Adds, outside candidates split only the spare.
    extra = rebalance_plan({"AAA": 700.0, "CCC": 300.0},
                           {"AAA": 0.25, "BBB": 0.25, "CCC": 0.25},
                           candidates=["DDD", "EEE", "AAA"])
    assert extra["target_add_total"] == 250.0 and extra["redeploy_cash"] == 250.0
    assert [x["ticker"] for x in extra["redeploy"]] == ["DDD", "EEE"]
    assert abs(sum(x["amount"] for x in extra["redeploy"]) - 250.0) < 1e-9

    # Within 1.5x target (45 vs 30) -> not a winner trim; within band -> hold.
    calm = rebalance_plan({"AAA": 450.0, "BBB": 550.0},
                          {"AAA": 0.30, "BBB": 0.70}, band=0.20)
    a2 = next(r for r in calm["rows"] if r["ticker"] == "AAA")
    assert a2["action"] == "Hold" and calm["trim_total"] == 0.0
    assert not rebalance_plan({}, {"AAA": 1.0})["ok"]
    assert not rebalance_plan({"AAA": "bad"}, {"AAA": 1.0})["ok"]
    print("portfolio_rebalance: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
