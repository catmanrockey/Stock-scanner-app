#!/usr/bin/env python3
"""Watchlist with target prices, shared by the app and the checks.

A line reads: TICKER target [note]. The target is the price you want to pay.
A name is in the buy zone when its last price is at or below its target.

Usage:
    python3 tools/watchlist.py --check
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

COLUMNS = ["Ticker", "Target", "Price", "As of", "Gap to Target %", "Hit", "Source", "Note"]


def parse_watchlist(text: str) -> tuple[list[dict], list[str]]:
    """Read lines of 'TICKER target [note]'. Returns the rows and the bad lines."""
    rows: list[dict] = []
    bad: list[str] = []
    for line in str(text or "").splitlines():
        clean = line.split("#")[0].strip().replace(",", " ").replace("$", "")
        if not clean:
            continue
        parts = clean.split()
        ticker = parts[0].upper().replace(".", "-") if parts else ""
        try:
            target = float(parts[1])
        except (IndexError, ValueError):
            bad.append(line.strip())
            continue
        if (not ticker or not ticker.replace("-", "").isalnum()
                or not np.isfinite(target) or target <= 0):
            bad.append(line.strip())
            continue
        rows.append({"ticker": ticker, "target": target,
                     "note": " ".join(parts[2:])[:80]})
    return rows, bad


def parse_json(raw: str) -> list[dict]:
    """The watchlist stored in MY_WATCHLIST_JSON, or an empty list."""
    try:
        data = json.loads(raw or "[]")
    except ValueError:
        return []
    if not isinstance(data, list):
        return []
    out: list[dict] = []
    for h in data:
        if not isinstance(h, dict) or not h.get("ticker"):
            continue
        ticker = str(h["ticker"]).upper().replace(".", "-")
        try:
            target = float(h.get("target") or 0)
        except (TypeError, ValueError):
            continue
        if np.isfinite(target) and target > 0 and ticker.replace("-", "").isalnum():
            out.append({"ticker": ticker, "target": target,
                        "note": str(h.get("note") or "")[:80]})
    return out


def dump_json(rows: list[dict]) -> str:
    """A backup this tool and the app can read back."""
    return json.dumps(rows, indent=2) + "\n"


def to_text(rows: list[dict]) -> str:
    """One line a name, in the same form the paste box reads."""
    return "\n".join(
        f"{r['ticker']} {float(r['target']):g}" + (f" {r['note']}" if r.get("note") else "")
        for r in rows)


def check_rows(rows: list[dict], price_lookup) -> pd.DataFrame:
    """One row a name with its price, target, gap and hit flag.

    `price_lookup(ticker)` returns {"price", "as_of", "source"}. A missing price
    is never a hit, and a hit needs the price at or below the target.
    """
    out = []
    for r in rows:
        p = price_lookup(r["ticker"]) or {}
        raw = p.get("price")
        try:
            price = float(raw)
        except (TypeError, ValueError):
            price = np.nan
        if not np.isfinite(price) or price <= 0:
            price = np.nan
        target = float(r["target"])
        gap = (price / target - 1.0) * 100.0 if (np.isfinite(price) and target > 0) else np.nan
        hit = bool(np.isfinite(price) and price <= target)
        out.append({
            "Ticker": str(r["ticker"]).upper(),
            "Target": round(target, 2),
            "Price": round(price, 2) if np.isfinite(price) else np.nan,
            "As of": str(p.get("as_of") or ""),
            "Gap to Target %": round(gap, 1) if np.isfinite(gap) else np.nan,
            "Hit": hit,
            "Source": str(p.get("source") or ""),
            "Note": str(r.get("note") or ""),
        })
    df = pd.DataFrame(out, columns=COLUMNS)
    if not df.empty:
        df = df.sort_values(["Hit", "Ticker"], ascending=[False, True]).reset_index(drop=True)
    return df


def _check() -> int:
    rows, bad = parse_watchlist("aapl 180 buy the dip\nMSFT 0\n# comment\nNVDA 120.5")
    assert [r["ticker"] for r in rows] == ["AAPL", "NVDA"], rows
    assert rows[0]["target"] == 180.0 and rows[0]["note"] == "buy the dip"
    assert rows[1]["target"] == 120.5 and rows[1]["note"] == ""
    assert bad == ["MSFT 0"], bad
    assert parse_json(dump_json(rows)) == rows
    assert to_text(rows).splitlines()[0] == "AAPL 180 buy the dip"
    prices = {"AAPL": {"price": 175.0, "as_of": "2026-12-14", "source": "daily"},
              "NVDA": {"price": 130.0, "as_of": "2026-12-14", "source": "daily"},
              "BAD": {"price": float("nan"), "as_of": "", "source": ""}}
    got = check_rows(rows + [{"ticker": "BAD", "target": 10.0, "note": ""}], lambda t: prices.get(t, {}))
    by = got.set_index("Ticker")
    assert bool(by.at["AAPL", "Hit"]) is True
    assert bool(by.at["NVDA", "Hit"]) is False
    assert bool(by.at["BAD", "Hit"]) is False and not np.isfinite(by.at["BAD", "Gap to Target %"])
    assert by.at["AAPL", "Gap to Target %"] == round((175.0 / 180.0 - 1.0) * 100.0, 1)
    # A price equal to the target is a hit.
    eq = check_rows([{"ticker": "EQ", "target": 50.0, "note": ""}],
                    lambda t: {"price": 50.0, "as_of": "d", "source": "s"})
    assert bool(eq.at[0, "Hit"]) is True
    print("watchlist: PASS (parse, JSON round trip, hit rules, gap math)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="self-test, no files read")
    args = ap.parse_args()
    if args.check:
        return _check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
