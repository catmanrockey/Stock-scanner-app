#!/usr/bin/env python3
"""Download a daily price file for every member of an index list.

The mid-cap fetcher is tied to the S&P 400 list. This one takes any membership
file with a `ticker` column, so the S&P 600 list can use the same Yahoo source
and the same 1 request a second pace.

    python tools/fetch_index_prices.py data/sp600_membership.csv 300

The second number is the most names to try. A name that Yahoo does not know is
counted and skipped, never written as an empty file.
"""
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import fetch_midcap as fm  # noqa: E402
from source_inventory import save_csv  # noqa: E402  writes through .part

CACHE = ROOT / "cache"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    members = Path(sys.argv[1])
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 6
    m = pd.read_csv(members, dtype=str).fillna("")
    tickers = sorted({str(t).upper() for t in m["ticker"] if str(t).strip()})
    todo = [t for t in tickers if not fm.have(t)]
    print(f"{len(tickers)} tickers, {len(todo)} without a price file", flush=True)
    saved = miss = 0
    for t in todo[:limit]:
        df = fm.yahoo(t)
        if df is None or df.empty:
            miss += 1
            print(f"{t:6s} no data", flush=True)
            continue
        out = df.copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        save_csv(out, CACHE / f"daily_{t}.csv", index=False)
        saved += 1
        print(f"{t:6s} saved {len(df)} days", flush=True)
        time.sleep(1.0)  # one request a second keeps Yahoo from blocking us
    print(f"\n{saved} saved, {miss} with no data, {len(todo) - saved - miss} not tried")
    return 0


if __name__ == "__main__":
    import sys as _sys
    # A bare --help used to be read as the members path and crash.
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    raise SystemExit(main())
