#!/usr/bin/env python3
"""Download recent daily prices from Twelve Data into cache/td_<TICKER>.csv.

Twelve Data is the fourth price source. Its free plan allows 800 calls a day and
8 a minute, and the history on that plan is short, so this script is a check on
recent prices, not a backtest source.

Usage:
    python3 tools/fetch_twelvedata.py          # every live member that is missing
    python3 tools/fetch_twelvedata.py 50       # just the first 50 missing
    python3 tools/fetch_twelvedata.py refresh  # download the saved names again

The key comes from the environment as TWELVEDATA_API_KEY. The script never
prints it.
"""
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERS = ROOT / "sp500_membership.csv"
URL = "https://api.twelvedata.com/time_series"
OPEN = "9999-12-31"
MIN_ROWS = 60
GAP = 8          # seconds between calls: the free plan allows 8 a minute


def members() -> list[str]:
    d = pd.read_csv(MEMBERS, dtype=str).fillna("")
    live = d[d["end_date"] == OPEN]["ticker"].str.upper()
    return sorted({t for t in live if t})


def fetch(key: str, ticker: str) -> tuple[str, pd.DataFrame | None]:
    """Returns (status, prices). Status is 'ok', 'skip' or 'stop'."""
    try:
        r = requests.get(URL, params={"symbol": ticker.replace("-", "."),
                                      "interval": "1day", "outputsize": 5000,
                                      "apikey": key}, timeout=30)
    except requests.RequestException as exc:
        # The caller counts a skip but prints nothing, so name the name and why.
        print(f"skip {ticker}: {type(exc).__name__}", flush=True)
        return "skip", None
    try:
        body = r.json()
    except ValueError:
        print(f"skip {ticker}: reply is not JSON", flush=True)
        return "skip", None
    if isinstance(body, dict) and str(body.get("status")) == "error":
        code = body.get("code")
        if code in (429,) or "limit" in str(body.get("message", "")).lower():
            print(f"Twelve Data limit: {body.get('message')}", flush=True)
            return "stop", None
        if code in (404,) or "not found" in str(body.get("message", "")).lower():
            return "skip", None
        print(f"{ticker}: {body.get('message')}", flush=True)
        return "skip", None
    values = (body or {}).get("values") or []
    if not values:
        return "skip", None
    d = pd.DataFrame(values)
    if not {"datetime", "close"} <= set(d.columns):
        return "skip", None
    d["date"] = pd.to_datetime(d["datetime"], errors="coerce")
    d["close"] = pd.to_numeric(d["close"], errors="coerce")
    d = d.dropna(subset=["date", "close"]).sort_values("date")
    return "ok", d[["date", "close"]].reset_index(drop=True)


def main() -> None:
    key = os.environ.get("TWELVEDATA_API_KEY", "").strip()
    if not key:
        sys.exit("TWELVEDATA_API_KEY is not set.")
    words = [a for a in sys.argv[1:] if not a.isdigit()]
    refresh = any(w in {"refresh", "--refresh"} for w in words)
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    limit = numbers[0] if numbers else 10 ** 6
    names = members()
    if refresh:
        # Fill missing names first, then refresh the oldest saved files first.
        # This rotates the whole table over a few runs instead of refreshing
        # the same first N names every time.
        missing = [t for t in names if not (CACHE / f"td_{t}.csv").exists()]
        saved = sorted((t for t in names if (CACHE / f"td_{t}.csv").exists()),
                       key=lambda t: (CACHE / f"td_{t}.csv").stat().st_mtime)
        todo = (missing + saved)[:limit]
    else:
        todo = [t for t in names if not (CACHE / f"td_{t}.csv").exists()][:limit]
    print(f"{len(todo)} to fetch of {len(names)} live members", flush=True)
    saved = 0
    for ticker in todo:
        status, d = fetch(key, ticker)
        if status == "stop":
            break
        if status == "ok" and d is not None and len(d) > MIN_ROWS:
            tmp = CACHE / f"td_{ticker}.csv.part"
            d.to_csv(tmp, index=False)
            os.replace(tmp, CACHE / f"td_{ticker}.csv")
            saved += 1
            if saved % 20 == 0:
                print(f"saved {saved}: {ticker} ({len(d)} rows)", flush=True)
        elif status == "ok":
            print(f"short series {ticker}", flush=True)
        time.sleep(GAP)
    print(f"finished, {saved} saved", flush=True)


if __name__ == "__main__":
    main()
