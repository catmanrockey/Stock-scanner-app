#!/usr/bin/env python3
"""One entry point for every data file the app keeps in this repo.

Each source runs on its own. A failure in one source is logged and the other
sources still run, so a nightly job never loses the whole night to one bad
feed. The script always exits 0 unless you pass --strict.

Usage:
    python3 tools/refresh_sources.py filings     # insider, short interest, factors
    python3 tools/refresh_sources.py prices      # daily price files in cache/
    python3 tools/refresh_sources.py membership  # S&P 500 list from Wikipedia
    python3 tools/refresh_sources.py prune       # drop old SEC and search caches
    python3 tools/refresh_sources.py stamp       # write data/last_update.txt
    python3 tools/refresh_sources.py all
"""
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = ROOT / "cache"
STAMP = DATA / "last_update.txt"
PY = sys.executable

results: list[tuple[str, str, str]] = []


def log(name: str, status: str, detail: str = "") -> None:
    """Print one line per source, so the GitHub log shows exactly what happened."""
    results.append((name, status, detail))
    print(f"[{status}] {name}" + (f": {detail}" if detail else ""), flush=True)


def run(script: str, args: list[str] | None = None, timeout: int = 1500) -> tuple[bool, str]:
    """Run one fetcher as a separate process and keep its last lines for the log."""
    cmd = [PY, str(ROOT / "tools" / script)] + (args or [])
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"timeout after {timeout}s"
    tail = (p.stdout or "").strip().splitlines()[-1:] or [""]
    if p.returncode != 0:
        err = (p.stderr or "").strip().splitlines()[-1:] or ["no message"]
        return False, f"exit {p.returncode}: {err[0][:200]}"
    return True, tail[0][:200]


def last_date() -> dict:
    """The newest date in each saved table, for the stamp line."""
    out = {}
    try:
        f = pd.read_csv(DATA / "factors.csv", usecols=["yyyymm"])
        out["factors"] = f"{int(f['yyyymm'].iloc[-1]) // 100:04d}-{int(f['yyyymm'].iloc[-1]) % 100:02d}"
    except FileNotFoundError:
        pass  # a fresh clone has no saved table yet, so the stamp line stays short
    except Exception as exc:
        print(f"note: data/factors.csv will not read: {type(exc).__name__}", flush=True)
    for key, name, col in (("insider", "insider_monthly.csv.gz", "month"),
                           ("short interest", "short_interest.csv.gz", "settlement")):
        try:
            d = pd.read_csv(DATA / name, usecols=[col])
            out[key] = str(d[col].max())[:10]
        except FileNotFoundError:
            pass  # no saved table yet, so the stamp line stays short
        except Exception as exc:
            print(f"note: data/{name} will not read: {type(exc).__name__}", flush=True)
    # Read the last date inside the files, not the file time: a fresh clone sets
    # every file time to today, which would always print today's date.
    dates = [_last_date(p) for p in CACHE.glob("daily_*.csv")]
    dates = [d for d in dates if d]
    if dates:
        out["prices"] = max(dates)
    return out


def _last_date(path: Path) -> str | None:
    """The last date in a price file, read from its tail."""
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 4096))
            rows = fh.read().decode("utf-8", "ignore").strip().splitlines()
        return rows[-1].split(",")[0][:10] if rows else None
    except OSError:
        return None


def filings() -> None:
    for name, script, args in (
        ("insider trades", "fetch_insider.py", ["2010"]),
        ("short interest", "fetch_short_interest.py", ["2017"]),
        ("factors", "fetch_factors.py", []),
    ):
        ok, detail = run(script, args)
        log(name, "OK" if ok else "FAIL", detail)


def prices() -> None:
    ok, detail = run("fetch_prices.py", ["refresh"], timeout=2400)
    if not ok and "yfinance" in detail.lower():
        log("prices", "SKIP", "yfinance is not installed")
        return
    log("prices", "OK" if ok else "FAIL", detail)


def membership() -> None:
    # --write is required: with no flag the refresher only reports the change.
    ok, detail = run("fetch_membership.py", ["--write"])
    log("S&P 500 list", "OK" if ok else "FAIL", detail)


def prune(days: int = 30) -> None:
    """Remove old cached SEC filings and search results so they are fetched fresh."""
    now = time.time()
    cut_sec = now - days * 86400
    cut_web = now - 2 * 86400
    gone = 0
    for p in CACHE.glob("facts_*.json"):
        # A file can vanish between the glob and the stat (another job, a manual
        # clean-up). That must not stop the prune and the stamp that follows it.
        try:
            old = p.stat().st_mtime < cut_sec
        except OSError:
            continue
        if old:
            p.unlink()
            gone += 1
            # The sidecar stamp says when the file was fetched. Left behind it is
            # a date with no data, which a reader cannot tell from a real cache.
            stamp = Path(str(p) + ".date")
            try:
                stamp.unlink()
            except OSError:
                pass
    # *.part is a half-written file from a killed fetch: never data, always safe
    # to remove.
    for pat in ("tavily_*.json", "*.tmp", "*.part"):
        for p in CACHE.glob(pat):
            try:
                old = p.stat().st_mtime < cut_web
            except OSError:
                continue
            if old:
                p.unlink()
                gone += 1
    log("cache prune", "OK", f"{gone} old files removed")


def stamp() -> None:
    """One line for the whole run, so the app shows when data was last checked."""
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [f"{k} {v}" for k, v in last_date().items()]
    line = f"Last data check: {when}"
    if parts:
        line += " (" + ", ".join(parts) + ")"
    DATA.mkdir(parents=True, exist_ok=True)
    STAMP.write_text(line + "\n")
    log("stamp", "OK", line)


def main() -> None:
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    steps = {"filings": filings, "prices": prices, "membership": membership,
             "prune": prune, "stamp": stamp}
    if what == "all":
        for fn in (filings, prices, membership, prune, stamp):
            fn()
    elif what in steps:
        steps[what]()
    else:
        print(f"unknown step {what!r}; use one of {', '.join(steps)} or all")
        sys.exit(2)
    bad = [r for r in results if r[1] == "FAIL"]
    print(f"done: {len(results) - len(bad)} ok, {len(bad)} failed", flush=True)
    if results and len(bad) == len(results):
        # One source may fail for a night. Every source failing is a broken feed,
        # and a green run would hide it.
        print("every source failed", flush=True)
        sys.exit(1)
    if bad and "--strict" in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
