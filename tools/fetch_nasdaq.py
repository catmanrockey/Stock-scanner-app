#!/usr/bin/env python3
"""Download daily prices from Nasdaq into cache/nasdaq_<TICKER>.csv.

This is a third price source, next to Yahoo and Tiingo. It needs no key and it
goes back about 15 years. The close is adjusted for splits but not for
dividends, which makes it the right check on the Tiingo close.

Nasdaq only lists names that still trade, so delisted names come from Tiingo.

Usage:
    python3 tools/fetch_nasdaq.py           # every live member that is missing
    python3 tools/fetch_nasdaq.py 50        # just the first 50 missing
    python3 tools/fetch_nasdaq.py refresh   # download the saved names again

The site asks for a browser user agent and it is a public page, so the script
waits one second between calls and stops on the first block.
"""
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from source_inventory import save_csv  # writes through .part, then renames

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERS = ROOT / "sp500_membership.csv"
OPEN = "9999-12-31"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
MIN_ROWS = 60
TICKER = re.compile(r"^[A-Z][A-Z0-9]{0,5}([.\-][A-Z])?$")


def members() -> list[str]:
    d = pd.read_csv(MEMBERS, dtype=str).fillna("")
    live = d[d["end_date"] == OPEN]["ticker"].str.upper()
    return sorted({t for t in live if t})


def bad() -> set[str]:
    """Tickers the site returned nothing for. A killed append can leave a part
    word (`AB` from `ABC`), so only a ticker-shaped line counts."""
    path = CACHE / "nasdaq_bad.txt"
    if not path.exists():
        return set()
    return {w for w in path.read_text().split() if TICKER.fullmatch(w)}


def mark_bad(ticker: str) -> None:
    with (CACHE / "nasdaq_bad.txt").open("a") as fh:
        fh.write(ticker + chr(10))


def fetch(ticker: str) -> pd.DataFrame | None:
    # Nasdaq writes share classes with a dot: BF-B is BF.B there.
    sym = ticker.replace("-", ".")
    url = (f"https://api.nasdaq.com/api/quote/{sym}/historical"
           f"?assetclass=stocks&fromdate=2010-01-01&limit=9999&offset=0")
    r = requests.get(url, headers={"User-Agent": UA, "Accept": "application/json"},
                     timeout=25)
    if r.status_code != 200:
        return None
    rows = ((r.json() or {}).get("data") or {}).get("tradesTable", {}).get("rows") or []
    if not rows:
        return None
    d = pd.DataFrame(rows)
    if not {"date", "close"} <= set(d.columns):
        return None
    for c in ("close", "volume"):
        if c in d.columns:
            d[c] = (d[c].astype(str).str.replace(r"[$,]", "", regex=True)
                    .replace("", "nan").astype(float))
    d["date"] = pd.to_datetime(d["date"], format="%m/%d/%Y", errors="coerce")
    d = d.dropna(subset=["date", "close"]).sort_values("date")
    keep = [c for c in ("date", "close", "volume") if c in d.columns]
    return d[keep].reset_index(drop=True)


def main() -> None:
    words = [a for a in sys.argv[1:] if not a.isdigit()]
    refresh = any(w in {"refresh", "--refresh"} for w in words)
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    limit = numbers[0] if numbers else 10 ** 6
    skip = bad()
    if refresh:
        todo = [t for t in members() if (CACHE / f"nasdaq_{t}.csv").exists()][:limit]
    else:
        todo = [t for t in members()
                if t not in skip and not (CACHE / f"nasdaq_{t}.csv").exists()][:limit]
    print(f"{len(todo)} to fetch of {len(members())} live members", flush=True)

    saved = 0
    blocks = 0
    for ticker in todo:
        d = None
        blocked = False
        for attempt in (1, 2):
            try:
                d = fetch(ticker)
                blocks = 0
                break
            except requests.RequestException as exc:
                print(f"fail {ticker}: {type(exc).__name__}", flush=True)
                time.sleep(8)
                break
            except ValueError:
                # A short block clears with a pause; retry once, then move on.
                if attempt == 1:
                    time.sleep(20)
                    continue
                blocked = True
                blocks += 1
                print(f"blocked at {ticker} ({blocks} in a row)", flush=True)
                if blocks >= 3:
                    print("site is refusing requests; stopping for now", flush=True)
                    return
        if blocked:
            # A block says nothing about the name, so do not blacklist it.
            time.sleep(10)
            continue
        if d is None or len(d) <= MIN_ROWS:
            print(f"no usable rows {ticker}", flush=True)
            mark_bad(ticker)
        else:
            # A kill between the first byte and the last must not leave a short
            # CSV that every later run reads as a finished history.
            save_csv(d, CACHE / f"nasdaq_{ticker}.csv", index=False)
            saved += 1
            if saved % 25 == 0:
                print(f"saved {saved}: {ticker} ({len(d)} rows)", flush=True)
        time.sleep(1.0)
    print(f"finished, {saved} saved", flush=True)


if __name__ == "__main__":
    import sys as _sys
    # A bare --help used to start the fetch and read "--help" as a count.
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
