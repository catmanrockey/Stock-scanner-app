#!/usr/bin/env python3
"""Research probe: can the current FMP key support a refined buy-zone formula?

Read-only. This script does not change the app, scores, panels, or saved scan.
It reads the current whole-market scan, checks whether Fair Value equals the
saved Analyst Target, and tests the three FMP stable endpoints the app already
uses for its live analyst panel.

Never print or write FMP_API_KEY. The key is read from the environment only.

Run:
    .venv/bin/python scratch/buyzone_analyst_probe.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

import pandas as pd

ROOT = "."
SCAN = f"{ROOT}/data/whole_market_scan.csv.gz"
BASE = "https://financialmodelingprep.com/stable"
TIMEOUT = 20

# Three current buy-zone names where Fair Value equals Analyst Target, plus
# seven other buy-zone names for coverage.
SAMPLE = ["EZPW", "FCFS", "EVR", "BBY", "HRB", "AYI", "ADBE", "LOPE", "MCY", "PRDO"]


def fmp_get(endpoint: str, params: dict, key: str) -> tuple[int | None, object, str]:
    """One FMP call. Return (status, parsed data, safe error text)."""
    p = dict(params)
    p["apikey"] = key
    url = f"{BASE}/{endpoint}?{urllib.parse.urlencode(p)}"
    req = urllib.request.Request(url, headers={"User-Agent": "buyzone-research/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status = int(resp.status)
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        body = exc.read().decode("utf-8", "replace")[:1000]
    except Exception as exc:  # do not print URL or query string
        return None, None, f"{type(exc).__name__}"
    safe = body.replace(key, "[redacted]") if key else body
    try:
        data = json.loads(safe)
    except Exception:
        return status, None, safe[:200]
    if isinstance(data, dict):
        msg = data.get("Error Message") or data.get("message") or data.get("error") or ""
        if status != 200 or msg:
            return status, data, str(msg)[:240]
    return status, data, ""


def num(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def main() -> None:
    key = os.environ.get("FMP_API_KEY", "").strip()
    print("FMP_API_KEY set:", bool(key))

    scan = pd.read_csv(SCAN, dtype={"Ticker": str}, keep_default_na=False, na_values=[""])
    scan["_status"] = scan["Status"].astype(str).str.strip().str.upper()
    buy = scan[scan["_status"].eq("IN BUY ZONE")].copy()
    fv = pd.to_numeric(buy["Fair Value"], errors="coerce")
    at = pd.to_numeric(buy["Analyst Target"], errors="coerce")
    both = fv.notna() & at.notna()
    eq = (fv - at).abs().le(0.01) & both
    print(f"buy-zone rows: {len(buy)}")
    print(f"buy-zone rows with both Fair Value and Analyst Target: {int(both.sum())}")
    print(f"buy-zone rows where Fair Value == Analyst Target (1 cent): {int(eq.sum())}")
    if eq.any():
        print("equal names:", ", ".join(buy.loc[eq, "Ticker"].astype(str).tolist()))

    fv_all = pd.to_numeric(scan["Fair Value"], errors="coerce")
    at_all = pd.to_numeric(scan["Analyst Target"], errors="coerce")
    both_all = fv_all.notna() & at_all.notna()
    eq_all = (fv_all - at_all).abs().le(0.01) & both_all
    near_all = (fv_all / at_all - 1).abs().le(0.02) & both_all
    print(f"all scan rows with both: {int(both_all.sum())}")
    print(f"all rows Fair Value == Analyst Target (1 cent): {int(eq_all.sum())}")
    print(f"all rows within 2%: {int(near_all.sum())}")

    if not key:
        print("No FMP key; API probe skipped.")
        return

    rows = {r["Ticker"]: r for _, r in buy.iterrows()}
    sample = [t for t in SAMPLE if t in rows]
    for t in buy["Ticker"].astype(str):
        if len(sample) >= 10:
            break
        if t not in sample:
            sample.append(t)

    calls = 0
    status_counts: dict[int | None, int] = {}
    results = []
    for ticker in sample:
        r = rows[ticker]
        saved_target = num(r.get("Analyst Target"))
        saved_fv = num(r.get("Fair Value"))
        rec = {"ticker": ticker, "saved_target": saved_target, "saved_fv": saved_fv,
               "target": None, "estimates": None, "rating": None, "notes": []}
        for endpoint, params, kind in (
            ("analyst-estimates", {"symbol": ticker, "period": "annual", "limit": 8}, "estimates"),
            ("price-target-consensus", {"symbol": ticker}, "target"),
            ("ratings-historical", {"symbol": ticker, "limit": 1}, "rating"),
        ):
            status, data, err = fmp_get(endpoint, params, key)
            calls += 1
            status_counts[status] = status_counts.get(status, 0) + 1
            if status != 200 or err:
                rec["notes"].append(f"{kind}: HTTP {status} {err}".strip())
                continue
            if kind == "target":
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    t = data[0]
                    rec["target"] = {
                        "consensus": num(t.get("targetConsensus")),
                        "median": num(t.get("targetMedian")),
                        "high": num(t.get("targetHigh")),
                        "low": num(t.get("targetLow")),
                        "keys": sorted(t.keys()),
                    }
                else:
                    rec["notes"].append("target: empty")
            elif kind == "estimates":
                if isinstance(data, list) and data:
                    today = dt.date.today().isoformat()
                    future = sorted([e for e in data if isinstance(e, dict)
                                     and str(e.get("date", ""))[:10] > today],
                                    key=lambda e: str(e.get("date", "")))
                    rec["estimates"] = {
                        "rows": len(data),
                        "future": len(future),
                        "first_date": str(future[0].get("date", ""))[:10] if future else "",
                        "eps_avg": num(future[0].get("epsAvg")) if future else float("nan"),
                        "num_analysts_eps": num(future[0].get("numAnalystsEps")) if future else float("nan"),
                        "rev_avg": num(future[0].get("revenueAvg")) if future else float("nan"),
                        "keys": sorted(future[0].keys()) if future else [],
                    }
                else:
                    rec["notes"].append("estimates: empty")
            else:
                if isinstance(data, list) and data and isinstance(data[0], dict):
                    r0 = data[0]
                    rec["rating"] = {
                        "rating": r0.get("rating") or r0.get("ratingRecommendation") or "",
                        "date": str(r0.get("date", "")),
                        "keys": sorted(r0.keys()),
                    }
                else:
                    rec["notes"].append("rating: empty")
            time.sleep(0.12)
        results.append(rec)

    print(f"\nAPI calls attempted: {calls}")
    print("status counts:", {str(k): v for k, v in sorted(status_counts.items(), key=lambda x: str(x[0]))})
    print("\nTicker | saved target | FMP consensus | diff % | estimates future | EPS avg | analysts | rating")
    for rec in results:
        t = rec["target"] or {}
        e = rec["estimates"] or {}
        rt = rec["rating"] or {}
        cons = t.get("consensus")
        diff = ((cons / rec["saved_target"] - 1) * 100) if (cons and rec["saved_target"]) else float("nan")
        print(f"{rec['ticker']:5s} | {rec['saved_target']:>12.2f} | {cons if cons is not None else float('nan'):>13.2f} | "
              f"{diff:>6.1f}% | {e.get('future', '-')} | {e.get('eps_avg', float('nan')):>9.2f} | "
              f"{e.get('num_analysts_eps', float('nan')):>8.0f} | {rt.get('rating', '')}")
        if rec["notes"]:
            print("      notes:", "; ".join(rec["notes"]))

    # Print field names once for the first successful record, so the report can
    # name the real fields without dumping the key or the whole payload.
    for rec in results:
        if rec["target"] or rec["estimates"] or rec["rating"]:
            print("\nfield names (first non-empty):")
            print(" target:", (rec["target"] or {}).get("keys"))
            print(" estimates:", (rec["estimates"] or {}).get("keys"))
            print(" rating:", (rec["rating"] or {}).get("keys"))
            break


if __name__ == "__main__":
    main()
