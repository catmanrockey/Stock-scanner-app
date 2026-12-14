#!/usr/bin/env python3
"""Recover daily prices from the Wayback Machine, one ticker at a time.

Old Yahoo CSV downloads (`ichart.finance.yahoo.com/table.csv?s=TICKER`) are
sometimes archived. Each surviving snapshot covers the date range the person
asked for, so a ticker needs several snapshots to cover a decade. This tool finds
the snapshots, reads each one, and reports how many days it could recover.

It is a *test* and a helper, not part of the nightly build: the yield per name is
unpredictable, and a series stitched from many snapshots must be checked before
the panel uses it.

Usage:
    python3 tools/fetch_wayback_prices.py --test EK ACE CBE
    python3 tools/fetch_wayback_prices.py --ticker ACE --write   # cache/wayback_ACE.csv
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from source_inventory import save_csv, save_text  # atomic writes

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
OUT = CACHE / "wayback_test.json"
HEADERS = {"User-Agent": "StockScanner research (contact: research@example.com)"}
CDX = "https://web.archive.org/cdx/search/cdx"
# The archive asks for polite use. One request a second is its stated limit.
PAUSE = 1.0


def snapshots(ticker: str, limit: int = 40) -> list[tuple[str, str]]:
    """(timestamp, original url) for archived Yahoo CSV downloads of this ticker."""
    q = {"url": "ichart.finance.yahoo.com/table.csv", "matchType": "prefix",
         "filter": f"original:.*s={ticker.lower()}.*", "limit": str(limit),
         "output": "json"}
    try:
        r = requests.get(CDX, params=q, headers=HEADERS, timeout=60)
    except requests.RequestException as exc:
        print(f"{ticker}: CDX failed ({type(exc).__name__})")
        return []
    if r.status_code != 200 or not r.text.strip().startswith("["):
        return []
    try:
        rows = json.loads(r.text)[1:]
    except ValueError:
        return []
    return [(row[1], row[2]) for row in rows if len(row) > 2]


def read_snapshot(ts: str, original: str) -> pd.Series | None:
    """One archived CSV as a close series, or None when the copy is not a CSV."""
    url = f"https://web.archive.org/web/{ts}id_/{original}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=90)
    except requests.RequestException:
        return None
    if r.status_code != 200 or not r.text.lstrip().startswith("Date,"):
        return None
    try:
        d = pd.read_csv(io.StringIO(r.text))
    except (ValueError, pd.errors.ParserError):
        return None
    if "Date" not in d.columns:
        return None
    col = "Adj Close" if "Adj Close" in d.columns else "Close"
    if col not in d.columns:
        return None
    d["Date"] = pd.to_datetime(d["Date"], errors="coerce")
    d[col] = pd.to_numeric(d[col], errors="coerce")
    d = d.dropna(subset=["Date", col])
    return d.set_index("Date")[col] if len(d) else None


def collect(ticker: str) -> tuple[pd.Series | None, list[dict]]:
    parts, log = [], []
    for ts, original in snapshots(ticker):
        s = read_snapshot(ts, original)
        log.append({"timestamp": ts, "url": original, "rows": 0 if s is None else int(len(s)),
                    "start": "" if s is None or s.empty else s.index.min().date().isoformat(),
                    "end": "" if s is None or s.empty else s.index.max().date().isoformat()})
        if s is not None and len(s):
            parts.append(s)
        time.sleep(PAUSE)
    if not parts:
        return None, log
    merged = pd.concat(parts)
    merged = merged[~merged.index.duplicated(keep="last")].sort_index()
    return merged, log


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", nargs="+", default=[])
    ap.add_argument("--ticker", default="")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    tickers = args.test or ([args.ticker] if args.ticker else [])
    if not tickers:
        print("give --test EK ACE CBE")
        return 0
    out = {}
    for t in tickers:
        s, log = collect(t.upper())
        if s is None:
            out[t.upper()] = {"days": 0, "snapshots": log, "usable": False}
            print(f"{t.upper()}: no CSV snapshot")
            continue
        want = s[(s.index >= "2010-01-01") & (s.index <= "2025-12-31")]
        years = want.groupby(want.index.year).size().to_dict()
        out[t.upper()] = {"days": int(len(want)), "first": want.index.min().date().isoformat()
                          if len(want) else "", "last": want.index.max().date().isoformat()
                          if len(want) else "", "by_year": {int(k): int(v) for k, v in years.items()},
                          "snapshots": log, "usable": len(want) >= 60}
        print(f"{t.upper()}: {len(want)} days in 2010-2025 from {len(log)} snapshots, "
              f"years {sorted(years)}")
        if args.write and args.ticker:
            p = CACHE / f"wayback_{t.upper()}.csv"
            save_csv(s.rename("adjClose"), p, index_label="date")
            print(f"wrote {p.name}")
    save_text(json.dumps(out, indent=2) + "\n", OUT)
    print(f"wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
