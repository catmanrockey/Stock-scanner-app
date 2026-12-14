#!/usr/bin/env python3
"""Fetch the SEC companyfacts file for panel names that have none.

The facts layer reads, in order: the Hugging Face extract, a cached
companyfacts file, and the SEC frames cache. The HF extract covers most names,
but it has holes: some companies never tagged a cost of revenue there, so their
gross profit stayed empty. A companyfacts file holds every tag that company
filed, so it fills those holes.

The download is one free request per company. Files are kept in cache/, which
git ignores: they are large and can be fetched again. A date stamp beside each
file lets sec_get reuse it for a week.

Usage:
    python3 tools/fetch_companyfacts.py --missing        # names with no file
    python3 tools/fetch_companyfacts.py --missing --limit 20
    python3 tools/fetch_companyfacts.py --cik 318154      # one company
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from sec_helpers import CACHE_DIR, sec_get  # throttled, retried, cached

MEMBERSHIP = ROOT / "sp500_membership.csv"


def _have(cik: int) -> bool:
    """A file counts when it reads as JSON: a half-written one does not."""
    path = CACHE_DIR / f"facts_{cik:010d}.json"
    if not path.exists():
        return False
    try:
        with path.open() as fh:
            json.load(fh)
    except (OSError, ValueError):
        return False
    return True


def wanted(limit: int = 0) -> list[int]:
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m["cik"] = pd.to_numeric(m["cik"], errors="coerce")
    ciks = sorted({int(c) for c in m["cik"].dropna()})
    todo = [c for c in ciks if not _have(c)]
    return todo[:limit] if limit else todo


def fetch(ciks: list[int]) -> tuple[int, int]:
    got = failed = 0
    for i, cik in enumerate(ciks, 1):
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
        r = sec_get(url, cache_name=f"facts_{cik:010d}.json", timeout=40,
                    max_age_days=7)
        if r is not None and r.status_code == 200:
            got += 1
        else:
            failed += 1
            print(f"{cik}: no file ({'no answer' if r is None else r.status_code})",
                  flush=True)
        if i % 25 == 0:
            print(f"{i} of {len(ciks)} asked, {got} saved, {failed} failed", flush=True)
    return got, failed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--missing", action="store_true",
                    help="panel members with no cached companyfacts file")
    ap.add_argument("--cik", type=int, default=0, help="one CIK")
    ap.add_argument("--limit", type=int, default=0, help="stop after N names")
    args = ap.parse_args()
    ciks = [args.cik] if args.cik else (wanted(args.limit) if args.missing else [])
    if not ciks:
        print("nothing to fetch: give --missing or --cik")
        return 0
    print(f"asking SEC for {len(ciks)} companyfacts files", flush=True)
    got, failed = fetch(ciks)
    print(f"done: {got} saved, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    raise SystemExit(main())
