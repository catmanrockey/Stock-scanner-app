"""Re-audit corporation rows with the old fake 9.99 debt/equity sentinel.

Usage: python scratch/reaudit_sentinel.py <chunk> <of>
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
    de = pd.to_numeric(scan.get("Debt / Equity"), errors="coerce")
    pick = scan.loc[(scan["Entity Type"] == "Corporation")
                    & (de.round(4) == 9.99), "Ticker"].astype(str).tolist()
    pick = [t for i, t in enumerate(pick) if i % args.of == args.chunk]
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
    out = ROOT / "scratch" / f"reaudit_sentinel_{args.chunk}.csv"
    wm.flatten(rows).to_csv(out, index=False)
    print(f"wrote {out.name}: {len(rows)} rows, failed={failed}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
