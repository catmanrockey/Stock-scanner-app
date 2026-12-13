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
MIN_ROWS = 60  # the price loaders drop anything shorter, so a shorter file is useless


def _write(rows: pd.DataFrame, path: Path) -> None:
    """Write to a temp file, then rename.

    A kill in the middle of a write must not leave a half CSV. A half file that
    is longer than MIN_ROWS would be read as real prices for ever, because every
    downloader skips a name it thinks it already has.
    """
    tmp = path.with_name(path.name + ".part")
    rows.to_csv(tmp, index=False)
    os.replace(tmp, path)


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

    def usable(ticker: str) -> bool:
        """A short file is not a saved history; fetch it again."""
        path = cache / f"tiingo2_{ticker}.csv"
        try:
            return path.exists() and sum(1 for _ in path.open()) > MIN_ROWS
        except OSError:
            return False  # an unreadable file counts as missing, so it is fetched again

    todo = [t for t in delisted["ticker"].str.upper() if not usable(t)]
    print(f"{len(delisted)} delisted names, {len(delisted) - len(todo)} already saved, "
          f"{len(todo)} to fetch")

    saved = calls = 0
    for ticker in todo:
        # The free plan counts calls, not files, so every request is counted,
        # including one that returns an error or no rows.
        if calls >= args.limit:
            print("Reached --limit. Run again in the next hour.")
            break
        calls += 1
        try:
            r = requests.get(
                f"https://api.tiingo.com/tiingo/daily/{ticker}/prices",
                headers={"Authorization": f"Token {key}"},
                params={"startDate": args.start},
                timeout=25,
            )
        except requests.RequestException as exc:
            print(f"skip {ticker}: {type(exc).__name__}")
            time.sleep(2)
            continue
        if r.status_code == 429:
            print("Tiingo hour used up. Run again in the next hour.")
            break
        if r.status_code != 200:
            print(f"skip {ticker}: HTTP {r.status_code}")
            time.sleep(2)
            continue
        try:
            payload = r.json()
        except ValueError:
            # An error page is not a price series, and must never be saved.
            print(f"skip {ticker}: reply is not JSON")
            time.sleep(2)
            continue
        rows = pd.DataFrame(payload)
        if rows.empty or not set(COLUMNS) <= set(rows.columns):
            print(f"skip {ticker}: no price rows")
            time.sleep(2)
            continue
        if len(rows) <= MIN_ROWS:
            print(f"skip {ticker}: only {len(rows)} rows")
            time.sleep(2)
            continue
        _write(rows[COLUMNS], cache / f"tiingo2_{ticker}.csv")
        saved += 1
        print(f"saved {ticker}: {len(rows)} rows")
        time.sleep(2)

    print(f"\n{calls} calls, saved {saved} files. Commit the cache/ folder to keep them.")


if __name__ == "__main__":
    main()
