#!/usr/bin/env python3
"""Research-only probe for the refined buy-zone formula.

This is a strict overlay: it only labels rows that are already exactly
"IN BUY ZONE" under the frozen rule. It never opens a new name and never raises
the old safe buy. It uses scan price for the decision and saved daily history
only for the highest saved close, the 52-week-high reconciliation and a price
reconciliation note.

The scoring rules live in tools/refined_buyzone.py so the probe and the detail
view cannot drift apart.

Run:
    .venv/bin/python scratch/buyzone_recommended_probe.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import refined_buyzone as rb  # noqa: E402
import stock_changes as sc  # noqa: E402

SCAN = ROOT / "data" / "whole_market_scan.csv.gz"


def num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def history_info(row) -> dict:
    """Saved-history details. Never used as the decision price."""
    ticker = str(row.get("Ticker", "") or "")
    out = {
        "ok": False,
        "history_high": float("nan"),
        "history_high_date": "",
        "first_date": "",
        "latest_date": "",
        "latest_close": float("nan"),
        "rows": 0,
        "history_rows": 0,
        "years": 0.0,
        "high_52": float("nan"),
    }
    try:
        ch = sc.build_changes(
            ticker,
            str(row.get("CIK") or ""),
            allow_network=False,
            safe_buy=num(row.get("Safe Buy / Stop")),
        )
        pc = ch.get("price") or {}
        if pc.get("ok"):
            years = 0.0
            first_date = str(pc.get("first_date") or "")
            latest_date = str(pc.get("latest_date") or "")
            if first_date and latest_date:
                try:
                    days = (pd.Timestamp(latest_date) - pd.Timestamp(first_date)).days
                    years = max(0.0, days / 365.25)
                except Exception:
                    years = 0.0
            rows = int(pc.get("history_rows") or 0)
            out.update({
                "ok": True,
                "history_high": num(pc.get("history_high")),
                "history_high_date": str(pc.get("history_high_date") or ""),
                "first_date": first_date,
                "latest_date": latest_date,
                "latest_close": num(pc.get("latest_close")),
                "rows": rows,
                "history_rows": rows,
                "years": years,
                "high_52": num(pc.get("high_52")),
            })
    except Exception:
        pass
    return out


def decide(row) -> dict:
    hist = history_info(row)
    result = rb.evaluate(row, history=hist)
    notes = "; ".join(
        f"{r['check']} ({r['effect']:+d})" for r in result["reasons"][:8]
    )
    if result["guard_bound"]:
        notes = (notes + "; " if notes else "") + "capped at frozen safe buy"
    high = result["highest_saved_close"]
    return {
        "Ticker": result["ticker"],
        "OldStatus": result["old_status"],
        "Conf": round(result["confidence"], 0),
        "Price": round(num(row.get("Price")), 2) if math.isfinite(num(row.get("Price"))) else None,
        "OldSafe": round(result["old_safe"], 2) if math.isfinite(result["old_safe"]) else None,
        "NewSafe": round(result["refined_safe"], 2) if math.isfinite(result["refined_safe"]) else None,
        "HistHigh": round(high, 2) if math.isfinite(high) else None,
        "HistStart": result["history_start"],
        "Rows": result["history_rows"],
        "PriceGap%": (round(result["price_gap_pct"], 1)
                      if math.isfinite(result["price_gap_pct"]) else None),
        "HiGap%": (round(result["high_gap_pct"], 1)
                   if math.isfinite(result["high_gap_pct"]) else None),
        "Status": result["display_label"],
        "Notes": notes,
    }


def main() -> None:
    d = pd.read_csv(
        SCAN,
        dtype={"Ticker": str},
        keep_default_na=False,
        na_values=[""],
        low_memory=False,
    )
    buy = d[d["Status"].astype(str).str.strip().eq("IN BUY ZONE")].copy()
    rows = [decide(row) for _, row in buy.iterrows()]
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    print("\nStatus counts:")
    print(out["Status"].value_counts().to_string())
    print("\nEZPW detail:")
    ez = out[out["Ticker"] == "EZPW"]
    if len(ez):
        print(ez.to_string(index=False))
    print("\nWatch-risk names that the first draft opened:")
    watch = d[d["Ticker"].astype(str).isin(["JLL", "CI", "CVS"])]
    for _, row in watch.iterrows():
        r = decide(row)
        print(r["Ticker"], r["Status"], "|", r["Notes"][:160])


if __name__ == "__main__":
    main()
