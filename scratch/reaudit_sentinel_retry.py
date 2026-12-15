"""Retry only sentinel corporation rows not yet re-audited.

Usage: python scratch/reaudit_sentinel_retry.py <chunk> <of>
"""
import argparse
import glob
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import whole_market as wm  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("chunk", type=int)
    ap.add_argument("of", type=int)
    args = ap.parse_args()
    # A fresh project-local yfinance cache avoids the stale global cookie that
    # made getcrumb answer HTTP 429 after the first burst.
    import yfinance as yf
    yf.set_tz_cache_location(str(ROOT / "scratch" / f"yf_cache_{args.chunk}"))
    scan = pd.read_csv(wm.OUT, keep_default_na=False, na_values=[""])
    de = pd.to_numeric(scan.get("Debt / Equity"), errors="coerce")
    sentinel = scan.loc[(scan["Entity Type"] == "Corporation")
                        & (de.round(4) == 9.99), "Ticker"].astype(str).tolist()
    done = set()
    for f in glob.glob(str(ROOT / "scratch" / "reaudit_sentinel_[0-9]*.csv")):
        try:
            done.update(pd.read_csv(f, usecols=["Ticker"], dtype=str)["Ticker"].str.upper())
        except (OSError, ValueError, KeyError):
            pass
    pick = [t for t in sentinel if t.upper() not in done]
    pick = [t for i, t in enumerate(pick) if i % args.of == args.chunk]
    print(f"retry chunk {args.chunk}: {len(pick)} of {len(sentinel)} sentinel rows", flush=True)
    uni = wm.universe()
    cik_map, meta_map = {}, {}
    for _, r in uni.iterrows():
        sym = str(r["ticker"]).upper()
        cik = str(r.get("cik") or "").strip()
        meta_map[sym] = {"Company": str(r.get("name") or sym), "Sector": "",
                         "Industry": "", "Country": "United States"}
        if cik:
            try:
                cik_map[sym] = str(int(float(cik))).zfill(10)
            except ValueError:
                pass
    import android_scanner_app as app
    rows, failed = [], []
    started = time.time()
    for i, sym in enumerate(pick, 1):
        try:
            res = app.analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True,
                                            allow_partnership=True)
        except Exception as exc:
            print("ERR", sym, exc, flush=True)
            res = None
        if res:
            rows.append(res)
        else:
            failed.append(sym)
        if i % 15 == 0 or i == len(pick):
            print(f"chunk {args.chunk}: {i}/{len(pick)} audited={len(rows)} "
                  f"failed={len(failed)} {time.time() - started:.0f}s", flush=True)
            # Save partial results as we go so a restart keeps progress.
            if rows:
                wm.flatten(rows).to_csv(ROOT / "scratch" / f"reaudit_sentinel_retry_{args.chunk}.csv", index=False)
    print(f"retry {args.chunk} failed={failed}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
