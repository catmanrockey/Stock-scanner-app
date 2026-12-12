#!/usr/bin/env python3
"""Save Tiingo prices for delisted S&P 500 names into cache/.

Each file it writes is the same file the app reads, so a saved price is
never fetched again. Commit the cache/ folder to GitHub: the app and both
of us then use the same copy, and it survives an app restart.

Free Tiingo allows about 50 calls an hour. Run this script once an hour
until it says nothing is left to fetch.

Usage:
    TIINGO_API_KEY=... python tools/prefetch_tiingo.py
    TIINGO_API_KEY=... python tools/prefetch_tiingo.py --limit 45
"""
import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

COLUMNS = ["date", "adjClose", "close", "splitFactor"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="sp500_membership.csv")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--limit", type=int, default=45, help="stop after this many calls")
    ap.add_argument("--start", default="2010-01-01")
    args = ap.parse_args()

    key = os.environ.get("TIINGO_API_KEY", "").strip()
    if not key:
        sys.exit("Set TIINGO_API_KEY first.")

    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)

    members = pd.read_csv(args.csv, dtype=str).fillna("")
    delisted = members[(members["end_date"] != "9999-12-31") & (members["ticker"] != "")]
    todo = [t for t in delisted["ticker"].str.upper()
            if not (cache / f"tiingo2_{t}.csv").exists()]
    print(f"{len(delisted)} delisted names, {len(delisted) - len(todo)} already saved, "
          f"{len(todo)} to fetch")

    saved = 0
    for ticker in todo:
        if saved >= args.limit:
            print("Reached --limit. Run again in the next hour.")
            break
        r = requests.get(
            f"https://api.tiingo.com/tiingo/daily/{ticker}/prices",
            headers={"Authorization": f"Token {key}"},
            params={"startDate": args.start},
            timeout=25,
        )
        if r.status_code == 429:
            print("Tiingo hour used up. Run again in the next hour.")
            break
        if r.status_code != 200:
            print(f"skip {ticker}: HTTP {r.status_code}")
            saved += 1
            try:
                time.sleep(2)
            except KeyboardInterrupt:
                break
            continue
        rows = pd.DataFrame(r.json())
        if rows.empty or not set(COLUMNS) <= set(rows.columns):
            print(f"skip {ticker}: no price rows")
            continue
        rows[COLUMNS].to_csv(cache / f"tiingo2_{ticker}.csv", index=False)
        saved += 1
        print(f"saved {ticker}: {len(rows)} rows")
        time.sleep(2)

    print(f"\nSaved {saved} files. Commit the cache/ folder to keep them.")


if __name__ == "__main__":
    main()
