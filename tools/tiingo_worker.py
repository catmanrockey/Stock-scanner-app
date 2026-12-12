#!/usr/bin/env python3
"""Fetch Tiingo prices for every delisted S&P 500 name, one free hour at a time.

Free Tiingo allows about 50 calls an hour. This worker takes a batch, saves
the files the app reads, commits and pushes them, then waits for the next
hour. It stops when every name from the membership file is saved.

Run it in the background:
    nohup python3 tools/tiingo_worker.py >/tmp/tiingo_worker.log 2>&1 &
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
CSV = ROOT / "sp500_membership.csv"
COLUMNS = ["date", "adjClose", "close", "splitFactor"]
BATCH = 48
HOUR = 3600
MAX_PASSES = 24


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def todo() -> list[str]:
    members = pd.read_csv(CSV, dtype=str).fillna("")
    delisted = members[(members["end_date"] != "9999-12-31") & (members["ticker"] != "")]
    return [t for t in delisted["ticker"].str.upper()
            if not (CACHE / f"tiingo2_{t}.csv").exists()]


def save_batch(key: str) -> int:
    saved = 0
    for ticker in todo():
        if saved >= BATCH:
            break
        try:
            r = requests.get(
                f"https://api.tiingo.com/tiingo/daily/{ticker}/prices",
                headers={"Authorization": f"Token {key}"},
                params={"startDate": "2010-01-01"}, timeout=25)
        except requests.RequestException as exc:
            log(f"{ticker}: {exc}")
            time.sleep(5)
            continue
        if r.status_code == 429:
            if "monthly" in r.text.lower():
                log("monthly symbol limit reached; stopping")
                return -2
            log("hour used up")
            return -1
        if r.status_code != 200:
            log(f"{ticker}: HTTP {r.status_code}")
            saved += 1
            time.sleep(2)
            continue
        rows = pd.DataFrame(r.json())
        if rows.empty or not set(COLUMNS) <= set(rows.columns):
            log(f"{ticker}: no rows")
            continue
        rows[COLUMNS].to_csv(CACHE / f"tiingo2_{ticker}.csv", index=False)
        saved += 1
        log(f"saved {ticker} ({len(rows)} rows)")
        time.sleep(2)
    return saved


def publish() -> None:
    """Commit and push the new price files, so they survive a restart."""
    try:
        subprocess.run(["git", "add", "cache"], cwd=ROOT, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT)
        if diff.returncode == 0:
            return
        subprocess.run(["git", "-c", "user.name=catmanrockey",
                        "-c", "user.email=rockeysmith90@gmail.com",
                        "commit", "-q", "-m",
                        "Save a batch of delisted-company prices (worker)\n\n"
                        "Fetched one free Tiingo hour at a time. The app reads these files "
                        "before it calls the API, so a saved price is never fetched twice.\n\n"
                        "🤖 Generated with Codebuff\n"
                        "Co-Authored-By: Codebuff <noreply@codebuff.com>"],
                       cwd=ROOT, check=True)
        subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=ROOT, check=True)
        log("pushed")
    except subprocess.CalledProcessError as exc:
        log(f"publish failed: {exc}")


def main() -> None:
    key = os.environ.get("TIINGO_API_KEY", "").strip()
    if not key:
        sys.exit("TIINGO_API_KEY is not set")
    CACHE.mkdir(parents=True, exist_ok=True)
    for pass_no in range(1, MAX_PASSES + 1):
        left = todo()
        log(f"pass {pass_no}: {len(left)} names left")
        if not left:
            log("all done")
            return
        saved = save_batch(key)
        if saved > 0:
            publish()
        left = todo()
        (ROOT / "cache" / "TIINGO_PROGRESS.txt").write_text(
            f"{time.strftime('%Y-%m-%d %H:%M:%S')} saved={len(left) and 373 - len(left)} left={len(left)}\n")
        if not left:
            log("all done")
            return
        wait = HOUR if saved < BATCH else 60
        log(f"{len(left)} left, sleeping {wait}s")
        time.sleep(wait)
    log("stopped after the pass limit")


if __name__ == "__main__":
    main()
