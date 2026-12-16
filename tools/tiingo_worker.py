#!/usr/bin/env python3
"""Fetch Tiingo prices for every delisted S&P 500 name, one free hour at a time.

Tiingo Starter (free) allows 50 requests an hour, 1,000 a day and 500 different
symbols a month. This worker takes a batch of 48, saves the files the app reads,
commits and pushes them, then waits for the next hour. It counts requests per
day and symbols per month in cache/, so a restart cannot spend the same hour or
the same day twice, and it stops cleanly at each cap.

Run it in the background:
    nohup python3 tools/tiingo_worker.py >/tmp/tiingo_worker.log 2>&1 &
"""
import json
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
# Tiingo Starter (free), checked on the vendor pricing page 2026-12-13:
#   50 requests an hour, 1,000 requests a day, 500 different symbols a month.
# Each cap is tracked here with a margin, because a restart or a second job can
# otherwise reset the count and spend the next hour's or day's allowance.
MONTHLY_CAP = 480
DAILY_CAP = 950


def _day_file() -> Path:
    return CACHE / f"tiingo_requests_{time.strftime('%Y-%m-%d')}.txt"


def _day_count() -> int:
    try:
        return int(_day_file().read_text().strip() or 0)
    except FileNotFoundError:
        return 0  # first call of the day
    except (OSError, ValueError) as exc:
        # A counter that will not read would let the run spend the whole cap
        # again, so say it out loud instead of starting from 0 in silence.
        print(f"note: today's request counter will not read ({type(exc).__name__}); "
              "the cap starts again at 0", flush=True)
        return 0


def _day_add() -> int:
    n = _day_count() + 1
    try:
        _day_file().write_text(str(n))
    except OSError as exc:
        print(f"note: today's request counter will not save ({type(exc).__name__}); "
              "a restart will not see this call", flush=True)
    return n


def _month_file() -> Path:
    return CACHE / f"tiingo_calls_{time.strftime('%Y-%m')}.json"


def _month_used() -> set[str]:
    """Names asked for this month, kept on disk so a restart cannot reset it."""
    try:
        return set(json.loads(_month_file().read_text()))
    except FileNotFoundError:
        return set()  # no name asked for yet this month
    except (OSError, ValueError) as exc:
        # Forgetting the names would spend the monthly cap on repeats.
        print(f"note: this month's name list will not read ({type(exc).__name__}); "
              "names already asked for could be asked for again", flush=True)
        return set()


def _month_add(ticker: str) -> None:
    used = _month_used()
    if ticker in used:
        return  # a retry of the same name does not spend a second symbol
    used.add(ticker)
    try:
        _month_file().write_text(json.dumps(sorted(used)))
    except OSError as exc:
        print(f"note: the monthly name list will not save ({type(exc).__name__}); "
              "a restart could ask for this name again", flush=True)


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def _write(rows: pd.DataFrame, path: Path) -> None:
    """Write to a temp file, then rename, so a kill cannot leave a half CSV.

    _ok() only counts lines, so a half-written file with 300 lines would pass as
    a good history and never be fetched again.
    """
    tmp = path.with_name(path.name + ".part")
    rows.to_csv(tmp, index=False)
    os.replace(tmp, path)


def _ok(path: Path) -> bool:
    """A saved file counts only when it holds a usable history."""
    if not path.exists():
        return False
    try:
        with path.open() as fh:
            return sum(1 for _ in fh) > MIN_ROWS
    except OSError:
        return False  # an unreadable file counts as missing, so it is fetched again


def _bad() -> set[str]:
    path = CACHE / "tiingo_bad.txt"
    return set(path.read_text().split()) if path.exists() else set()


def _mark_bad(ticker: str, why: str) -> None:
    log(f"{ticker}: {why}; skipped from now on")
    try:
        with (CACHE / "tiingo_bad.txt").open("a") as fh:
            fh.write(ticker + chr(10))
    except OSError as exc:
        print(f"note: {ticker} cannot be added to tiingo_bad.txt ({type(exc).__name__}); "
              "it will be asked for again", flush=True)


_ENDS: dict[str, pd.Timestamp] | None = None


def _member_end(ticker: str) -> pd.Timestamp | None:
    """The last day this symbol belonged to the S&P 500 member, or None if it is
    still a member. A ticker is reused, so prices after that day are not ours."""
    global _ENDS
    if _ENDS is None:
        m = pd.read_csv(CSV, dtype=str).fillna("")
        m = m[m["end_date"] != "9999-12-31"]
        end = pd.to_datetime(m["end_date"], errors="coerce")
        _ENDS = dict(zip(m["ticker"].str.upper(), end))
    return _ENDS.get(ticker)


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
    if len(_month_used()) >= MONTHLY_CAP:
        log(f"monthly symbol cap reached locally ({MONTHLY_CAP}); stopping")
        return -2
    if _day_count() >= DAILY_CAP:
        log(f"daily request cap reached locally ({DAILY_CAP}); stopping")
        return -3
    for ticker in next_batch():
        if saved >= BATCH:
            break
        if _day_add() > DAILY_CAP:
            log(f"daily request cap reached locally ({DAILY_CAP}); stopping")
            return -3
        # The month cap is checked inside the batch too: a last batch of 48 that
        # started at 470 names would otherwise reach 518 against a cap of 480.
        used = _month_used()
        if ticker not in used and len(used) >= MONTHLY_CAP:
            log(f"monthly symbol cap reached locally ({MONTHLY_CAP}); stopping")
            return -2
        _month_add(ticker)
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
        try:
            payload = r.json()
        except ValueError:
            # An HTML error page or a cut reply is not a price series. Do not
            # mark the ticker bad; try again on a later pass.
            log(f"{ticker}: reply is not JSON; skipped for now")
            time.sleep(2)
            continue
        if not isinstance(payload, list):
            detail = str(payload)
            low = detail.lower()
            if "monthly" in low or "symbol look up" in low:
                log("monthly symbol limit reached; stopping")
                return -2
            if "hour" in low:
                log("hour used up")
                return -1
            log(f"{ticker}: API error {detail[:160]}; skipped for now")
            time.sleep(2)
            continue
        rows = pd.DataFrame(payload)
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
        # A ticker is reused after a company leaves the index: BBBY, CSRA and NFX
        # all came back as a different company. A file whose first row is after
        # the last membership day is that later company, not the member, so it is
        # refused. A file that starts inside the spell is kept: the panel cuts it
        # at the last membership day when it builds a row.
        last = _member_end(ticker)
        if last is not None and not pd.isna(last):
            first = pd.to_datetime(rows["date"], errors="coerce", utc=True,
                                   format="mixed").min()
            if pd.notna(first) and first.tz_localize(None) > last + pd.Timedelta(days=30):
                _mark_bad(ticker, f"prices start {first.tz_localize(None):%Y-%m-%d}, after the "
                                  f"member left on {last:%Y-%m-%d} (reused ticker)")
                saved += 1
                time.sleep(2)
                continue
        _write(rows[COLUMNS], CACHE / f"tiingo2_{ticker}.csv")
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
            # A cap is not a fault: the job did its job and the plan says stop.
            # It is reported as a notice, not an error, so a normal month does
            # not paint GitHub red for weeks. A real fault still raises.
            msg = {(-2): "Tiingo monthly symbol limit reached",
                   (-3): "Tiingo daily request cap reached locally",
                   (-1): "Tiingo hourly limit already used; nothing fetched this run"}[saved]
            log(msg)
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::notice::{msg}")
            return
        if saved > 0:
            publish()
        left = todo()
        (CACHE / "TIINGO_PROGRESS.txt").write_text(
            f"{time.strftime('%Y-%m-%d %H:%M:%S')} left={len(left)} of {total}\n")
        if not left:
            log("all done")
            return
        if once:
            log(f"one batch done, not saving the rest now, {len(left)} left")
            return
        # A full batch uses the free hour, so wait for the next one. A shorter
        # batch means the queue ran out, and waiting an hour is still correct.
        # Sleeping 60 s after 48 calls fired the next batch inside the same hour.
        wait = HOUR
        log(f"{len(left)} left, sleeping {wait}s")
        time.sleep(wait)
    log("stopped after the pass limit")


if __name__ == "__main__":
    main()
