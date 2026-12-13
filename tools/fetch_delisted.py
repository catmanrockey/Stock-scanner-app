#!/usr/bin/env python3
"""Fill the price history of delisted S&P 500 members from Yahoo.

The panel can only test a name when it has a price file. A delisted name with no
file is a missing bad year, which pushes the test result up. Yahoo still serves
the chart of many delisted tickers, and it needs no key.

A ticker can be reused by a different company after it leaves the index, so a
series is only kept when its dates fit the membership dates: it must start near
the member start and end near the member end.

Usage:
    python3 tools/fetch_delisted.py            # every missing delisted name
    python3 tools/fetch_delisted.py 20         # stop after 20 saves
    python3 tools/fetch_delisted.py --check    # report only, write nothing
"""
import argparse
import datetime as dt
import os
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def have(ticker: str) -> bool:
    return (CACHE / f"daily_{ticker}.csv").exists() or (CACHE / f"tiingo2_{ticker}.csv").exists()


def _write(frame: pd.DataFrame, path: Path) -> None:
    """Temp file, then rename. A half-written CSV would count as a saved name."""
    tmp = path.with_name(path.name + ".part")
    frame.to_csv(tmp, index=False)
    os.replace(tmp, path)


def yahoo(ticker: str, start: dt.date, end: dt.date) -> pd.DataFrame | None:
    p1 = int(dt.datetime(start.year, 1, 1).timestamp())
    p2 = int(dt.datetime(end.year + 1, 1, 1).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?period1={p1}&period2={p2}&interval=1d&events=div%2Csplits")
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            js = r.json().get("chart", {}).get("result") or []
            if not js:
                return None
            res = js[0]
            stamps = res.get("timestamp") or []
            quote = (res.get("indicators", {}).get("quote") or [{}])[0]
            adj = (res.get("indicators", {}).get("adjclose") or [{}])[0]
            if not stamps:
                return None
            df = pd.DataFrame({
                "date": pd.to_datetime(stamps, unit="s", utc=True).tz_convert(None).normalize(),
                "close": pd.to_numeric(pd.Series(quote.get("close")), errors="coerce"),
                "adjClose": pd.to_numeric(pd.Series(adj.get("adjclose")), errors="coerce"),
            }).dropna()
            return df if len(df) >= 250 else None
        except (requests.RequestException, ValueError):
            time.sleep(3 + attempt * 4)
    return None


def fits(df: pd.DataFrame, start: dt.date, end: dt.date) -> tuple[bool, str]:
    first, last = df["date"].iloc[0].date(), df["date"].iloc[-1].date()
    if first > start + dt.timedelta(days=45):
        return False, f"starts {first}, member from {start}"
    if last < end - dt.timedelta(days=540):
        return False, f"ends {last}, member to {end}"
    if last > end + dt.timedelta(days=45):
        return False, f"ends {last}, after member end {end} (reused ticker?)"
    return True, f"{first} to {last}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("limit", nargs="?", type=int, default=0)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    d = m[m["end_date"].str.slice(0, 4).astype(int) < 2100].copy()
    d["start"] = pd.to_datetime(d["start_date"], errors="coerce")
    d["end"] = pd.to_datetime(d["end_date"], errors="coerce")
    d = d.dropna(subset=["start", "end"])
    d["ticker"] = d["ticker"].str.upper()
    todo = [row for _, row in d.iterrows() if not have(row["ticker"])]

    saved = rejected = 0
    for row in todo:
        if args.limit and saved >= args.limit:
            break
        t = row["ticker"]
        df = yahoo(t, row["start"].date(), row["end"].date())
        if df is None:
            print(f"{t:6s} no data", flush=True)
            rejected += 1
            time.sleep(1.0)
            continue
        ok, why = fits(df, row["start"].date(), row["end"].date())
        if not ok:
            print(f"{t:6s} rejected: {why}", flush=True)
            rejected += 1
            time.sleep(1.0)
            continue
        if not args.check:
            CACHE.mkdir(exist_ok=True)
            out = df.copy()
            out["date"] = out["date"].dt.strftime("%Y-%m-%d")
            _write(out, CACHE / f"daily_{t}.csv")
        saved += 1
        print(f"{t:6s} saved {len(df)} days, {why}", flush=True)
        time.sleep(1.0)

    print(f"\n{saved} saved, {rejected} rejected, {len(todo)} were missing")


if __name__ == "__main__":
    main()
