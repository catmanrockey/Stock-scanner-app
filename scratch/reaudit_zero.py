"""Re-audit corporation rows whose saved price rounded to zero.

Usage: python scratch/reaudit_zero.py <chunk> <of>
Writes scratch/reaudit_zero_<chunk>.csv from fresh audits of its share.
"""
import argparse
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
    scan = pd.read_csv(wm.OUT, keep_default_na=False, na_values=[""])
    px = pd.to_numeric(scan["Price"], errors="coerce")
    zero = scan[(scan["Entity Type"] == "Corporation") & (px <= 0)]["Ticker"].astype(str).tolist()
    zero = [t for i, t in enumerate(zero) if i % args.of == args.chunk]
    uni = wm.universe()
    cik_map = {}
    meta_map = {}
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
    import android_scanner_app as app  # heavy import after paths are set
    rows, failed = [], []
    started = time.time()
    for i, sym in enumerate(zero, 1):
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
        if i % 10 == 0 or i == len(zero):
            print(f"chunk {args.chunk}: {i}/{len(zero)} audited={len(rows)} "
                  f"failed={len(failed)} {time.time() - started:.0f}s", flush=True)
    frame = wm.flatten(rows)
    out = ROOT / "scratch" / f"reaudit_zero_{args.chunk}.csv"
    frame.to_csv(out, index=False)
    print(f"wrote {out.name}: {len(frame)} rows, failed={failed}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
