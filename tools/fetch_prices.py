#!/usr/bin/env python3
"""Download daily prices for the panel names and keep them in cache/.

Files are skipped when they already exist, so the script resumes. Delisted
names come from Tiingo (cache/tiingo2_<TICKER>.csv); the rest come from
yfinance, which needs no key.

Usage:
    python3 tools/fetch_prices.py            # all panel names
    python3 tools/fetch_prices.py 20         # just the first 20 missing
    python3 tools/fetch_prices.py refresh    # download the names we have again
    python3 tools/fetch_prices.py members    # every listed S&P 500 member

`members` covers the whole current index, so the backtest panel is not limited to
the 140 names that were in the old CSV. Delisted members are left out here: their
history comes from Tiingo, one free hour at a time (tools/tiingo_worker.py).
"""
import os
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
PANEL = ROOT / "data" / "panel.csv"


def have(ticker: str) -> bool:
    return (CACHE / f"daily_{ticker}.csv").exists() or (CACHE / f"tiingo2_{ticker}.csv").exists()


def _write(frame: pd.DataFrame, path: Path) -> None:
    """Temp file, then rename: a kill mid-write must not leave a half CSV that
    every later run treats as a finished price history."""
    tmp = path.with_name(path.name + ".part")
    frame.to_csv(tmp)
    os.replace(tmp, path)


def main() -> None:
    words = [a for a in sys.argv[1:] if not a.isdigit()]
    refresh = any(w in {"refresh", "--refresh"} for w in words)
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    limit = numbers[0] if numbers else 10 ** 6
    if any(w in {"members", "--members"} for w in words):
        members = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
        live = members[members["end_date"] == "9999-12-31"]["ticker"].str.upper()
        tickers = sorted({t for t in live if t})
    else:
        tickers = sorted(pd.read_csv(PANEL)["ticker"].dropna().unique())
    if refresh:
        # yfinance names only: the delisted Tiingo files never change.
        todo = [t for t in tickers if (CACHE / f"daily_{t}.csv").exists()][:limit]
    else:
        todo = [t for t in tickers if not have(t)][:limit]
    print(f"{len(todo)} to fetch of {len(tickers)} panel names", flush=True)
    import yfinance as yf

    done = 0
    for t in todo:
        try:
            h = yf.Ticker(t).history(start="2009-01-01", auto_adjust=True)
            if h is None or h.empty:
                print(f"no rows {t}", flush=True)
                continue
            # A short or broken response must not replace a good file, but a
            # company that listed this year only has a few months so far.
            if len(h) < (200 if refresh else 20):
                print(f"skip {t}: only {len(h)} rows", flush=True)
                continue
            out = h[["Close"]].rename(columns={"Close": "adjClose"})
            out.index = pd.to_datetime(out.index).tz_localize(None)
            out.index.name = "date"
            _write(out, CACHE / f"daily_{t}.csv")
            done += 1
            print(f"saved {t} ({len(out)} rows)", flush=True)
        except Exception as exc:
            print(f"fail {t}: {type(exc).__name__}", flush=True)
        time.sleep(0.5)
    print(f"finished, {done} saved", flush=True)


if __name__ == "__main__":
    import sys as _sys
    # --help used to start a full Yahoo fetch.
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
