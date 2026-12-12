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
MIN_ROWS = 60  # the price loaders drop anything shorter, so a shorter file is useless


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _ok(path: Path) -> bool:
    """A saved file counts only when it holds a usable history."""
    if not path.exists():
        return False
    try:
        with path.open() as fh:
            return sum(1 for _ in fh) > MIN_ROWS
    except OSError:
        return False


def _bad() -> set[str]:
    path = CACHE / "tiingo_bad.txt"
    return set(path.read_text().split()) if path.exists() else set()


def _mark_bad(ticker: str, why: str) -> None:
    log(f"{ticker}: {why}; skipped from now on")
    try:
        with (CACHE / "tiingo_bad.txt").open("a") as fh:
            fh.write(ticker + chr(10))
    except OSError:
        pass


def delisted_names() -> list[str]:
    members = pd.read_csv(CSV, dtype=str).fillna("")
    delisted = members[(members["end_date"] != "9999-12-31") & (members["ticker"] != "")]
    return list(delisted["ticker"].str.upper())


def live_names() -> list[str]:
    """Names that still trade, so a second source can check the Yahoo file."""
    members = pd.read_csv(CSV, dtype=str).fillna("")
    live = members[members["end_date"] == "9999-12-31"]["ticker"].str.upper()
    weight: dict[str, int] = {}
    panel = ROOT / "data" / "panel.csv"
    if panel.exists():
        weight = pd.read_csv(panel).groupby("ticker").size().to_dict()
    out = [t for t in sorted(set(live))
           if t and (CACHE / f"daily_{t}.csv").exists()]
    # The names with the most years in the panel are the ones worth a check first.
    return sorted(out, key=lambda t: -weight.get(t, 0))


def todo() -> list[str]:
    """Every name still missing a Tiingo file: delisted first, then live."""
    bad = _bad()
    return ([t for t in delisted_names() if t not in bad and not _ok(CACHE / f"tiingo2_{t}.csv")]
            + [t for t in live_names() if t not in bad and not _ok(CACHE / f"tiingo2_{t}.csv")])


def next_batch() -> list[str]:
    """Keep three of every four slots for a name that has no price at all."""
    bad = _bad()
    gone = [t for t in delisted_names() if t not in bad and not _ok(CACHE / f"tiingo2_{t}.csv")]
    live = [t for t in live_names() if t not in bad and not _ok(CACHE / f"tiingo2_{t}.csv")]
    room = max(0, BATCH - min(len(live), BATCH // 4))
    out = gone[:room] + live[: BATCH - len(gone[:room])]
    return out or gone[:BATCH]


def save_batch(key: str) -> int:
    saved = 0
    for ticker in next_batch():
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
            # Do not retry a dead ticker on every pass: it would block the queue.
            _mark_bad(ticker, f"HTTP {r.status_code}")
            saved += 1
            time.sleep(2)
            continue
        rows = pd.DataFrame(r.json())
        if rows.empty or not set(COLUMNS) <= set(rows.columns):
            _mark_bad(ticker, "no rows")
            saved += 1
            time.sleep(2)
            continue
        if len(rows) <= MIN_ROWS:
            _mark_bad(ticker, f"only {len(rows)} rows")
            saved += 1
            time.sleep(2)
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
        # Push the branch we are on. Writing straight to main from any branch
        # would publish half-finished work. A scheduled run checks out a detached
        # HEAD, so fall back to the branch the remote points at.
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"],
                                cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if branch in ("", "HEAD"):
            branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "origin/HEAD"],
                                    cwd=ROOT, capture_output=True, text=True).stdout.strip()
            branch = branch.replace("origin/", "") or "main"
        try:
            subprocess.run(["git", "push", "-q", "origin", f"HEAD:{branch}"],
                           cwd=ROOT, check=True)
            log(f"pushed to {branch}")
        except subprocess.CalledProcessError:
            # No GitHub credential in this shell. The files are committed, so a
            # push from a machine that has one saves the whole batch.
            log(f"saved locally; no push credential ({branch})")
    except subprocess.CalledProcessError as exc:
        log(f"publish failed: {exc}")


def main() -> None:
    key = os.environ.get("TIINGO_API_KEY", "").strip()
    if not key:
        sys.exit("TIINGO_API_KEY is not set")
    # --once takes a single batch and stops. The hourly GitHub job uses it, so the
    # work runs where a push credential already exists.
    once = "--once" in sys.argv[1:]
    CACHE.mkdir(parents=True, exist_ok=True)
    total = len(delisted_names()) + len(live_names())
    for pass_no in range(1, (1 if once else MAX_PASSES) + 1):
        left = todo()
        left_delisted = len(delisted_names())
        log(f"pass {pass_no}: {len(left)} names left"
            f" ({len([t for t in left if t in set(delisted_names())])} delisted)")
        if not left:
            log("all done")
            return
        saved = save_batch(key)
        if saved < 0:
            # A run that fetched nothing must not look like a normal green run.
            msg = ("Tiingo monthly symbol limit reached" if saved == -2
                   else "Tiingo hourly limit already used; nothing fetched this run")
            log(msg)
            if os.environ.get("GITHUB_ACTIONS"):
                # A green run must mean prices were saved. A run that fetched
                # nothing says so in red, with the reason.
                print(f"::error::{msg}")
                if saved < 0:
                    sys.exit(1)
        if saved > 0:
            publish()
        left = todo()
        (ROOT / "cache" / "TIINGO_PROGRESS.txt").write_text(
            f"{time.strftime('%Y-%m-%d %H:%M:%S')} left={len(left)} of {total}\n")
        if not left:
            log("all done")
            return
        if once:
            log(f"one batch done, not saving the rest now, {len(left)} left")
            return
        wait = HOUR if saved < BATCH else 60
        log(f"{len(left)} left, sleeping {wait}s")
        time.sleep(wait)
    log("stopped after the pass limit")


if __name__ == "__main__":
    main()
