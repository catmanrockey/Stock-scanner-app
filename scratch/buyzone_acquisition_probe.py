#!/usr/bin/env python3
"""Small read-only probe: can Tiingo return 20-year daily history?

Tests at most five tickers with one request each. It does not save raw prices,
does not bulk-download, and never prints or writes TIINGO_API_KEY.

Run:
    .venv/bin/python scratch/buyzone_acquisition_probe.py
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
TICKERS = ["AAPL", "GE", "WBA", "RAD", "XLNX"]
START = "2005-01-01"


def num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if pd.notna(v) else float("nan")


def probe(ticker: str, key: str) -> dict:
    row = {
        "Ticker": ticker,
        "Status": "",
        "Rows": 0,
        "First": "",
        "Last": "",
        "Years": 0.0,
        "Has_adjClose": False,
        "Saved_File": "",
        "Saved_First": "",
        "Saved_Last": "",
        "Saved_Rows": 0,
    }
    saved = ROOT / "cache" / f"tiingo2_{ticker}.csv"
    if saved.exists():
        try:
            s = pd.read_csv(saved)
            if len(s) and "date" in s.columns:
                dt = pd.to_datetime(s["date"], errors="coerce").dropna()
                row.update({
                    "Saved_File": saved.name,
                    "Saved_First": dt.min().date().isoformat() if len(dt) else "",
                    "Saved_Last": dt.max().date().isoformat() if len(dt) else "",
                    "Saved_Rows": int(len(s)),
                })
        except Exception:
            pass
    try:
        r = requests.get(
            f"https://api.tiingo.com/tiingo/daily/{ticker}/prices",
            headers={"Authorization": f"Token {key}"},
            params={"startDate": START},
            timeout=30,
        )
    except requests.RequestException as exc:
        row["Status"] = f"network {type(exc).__name__}"
        return row
    if r.status_code == 429:
        row["Status"] = "HTTP 429 rate limit"
        return row
    if r.status_code != 200:
        detail = ""
        try:
            payload = r.json()
            detail = str(payload.get("detail", ""))[:100] if isinstance(payload, dict) else ""
        except Exception:
            pass
        row["Status"] = f"HTTP {r.status_code}" + (f" {detail}" if detail else "")
        return row
    try:
        payload = r.json()
    except ValueError:
        row["Status"] = "reply not JSON"
        return row
    if not isinstance(payload, list) or not payload:
        row["Status"] = "empty or error payload"
        return row
    d = pd.DataFrame(payload)
    if "date" not in d.columns:
        row["Status"] = "no date column"
        return row
    dt = pd.to_datetime(d["date"], errors="coerce").dropna()
    row["Rows"] = int(len(d))
    row["First"] = dt.min().date().isoformat() if len(dt) else ""
    row["Last"] = dt.max().date().isoformat() if len(dt) else ""
    if len(dt):
        row["Years"] = round((dt.max() - dt.min()).days / 365.25, 2)
    row["Has_adjClose"] = "adjClose" in d.columns
    row["Status"] = "OK"
    return row


def main() -> None:
    key = os.environ.get("TIINGO_API_KEY", "").strip()
    if not key:
        print("TIINGO_API_KEY is not set. Probe skipped.")
        return
    rows = []
    for i, ticker in enumerate(TICKERS):
        rows.append(probe(ticker, key))
        if i < len(TICKERS) - 1:
            time.sleep(1.2)
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
