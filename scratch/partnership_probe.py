#!/usr/bin/env python3
"""Scratch probe: run the audit for the 41 partnership-skipped names.

Loads only the function part of android_scanner_app.py (everything before the
UI section) so Streamlit does not draw a page. The partnership skip is turned
off in memory only; no repo file is changed. Output: scratch/partnership_raw.json
"""
import datetime
import json
import os
import re
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

RAW = ROOT / "scratch" / "partnership_raw.json"
LIMIT = int(os.environ.get("PROBE_LIMIT", "0") or 0)
ONLY = [t.strip().upper() for t in os.environ.get("PROBE_ONLY", "").split(",") if t.strip()]

src = (ROOT / "android_scanner_app.py").read_text()
marker = "# 8. MAIN MOBILE APP INTERFACE"
idx = src.index(marker)
prefix = src[:idx]
# Drop the two command-line hooks in the prefix so nothing runs on import.
prefix = prefix.replace('if "--scheduled" in sys.argv:\n    run_scheduled_headless()\n    sys.exit(0)\n', '')
prefix = prefix.replace('if "--whole-market" in sys.argv:\n    run_whole_market_headless()\n    sys.exit(0)\n', '')

ns = {"__name__": "audit_probe", "__file__": str(ROOT / "android_scanner_app.py")}
sys.argv = ["partnership_probe.py"]
t0 = time.time()
exec(compile(prefix, str(ROOT / "android_scanner_app.py"), "exec"), ns)
print(f"[load] function section loaded in {time.time()-t0:.1f}s", flush=True)

# In-memory only: turn the partnership name filter off.
ns["is_partnership_entity"] = lambda *a, **k: False

import whole_market as wm  # noqa: E402

uni = wm.universe()
cik_map = ns["load_sec_cik_map"]()
meta_map = {}
for _, r in uni.iterrows():
    sym = str(r["ticker"])
    meta_map[sym] = {"Company": str(r.get("name") or sym), "Sector": "", "Industry": "", "Country": "United States"}
    cik = str(r.get("cik") or "").strip()
    if cik:
        try:
            cik_map[sym] = str(int(float(cik))).zfill(10)
        except ValueError:
            pass

listed = json.loads((ROOT / "scratch" / "listed_probe.json").read_text())
names = [r["t"] for r in listed]
if ONLY:
    names = [t for t in names if t in ONLY]
if LIMIT:
    names = names[:LIMIT]

done = {}
if RAW.exists():
    try:
        done = json.loads(RAW.read_text())
    except Exception:
        done = {}

audit = ns["_cached_audit_ticker"]
audit = getattr(audit, "__wrapped__", audit)


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (int, str, bool)) or o is None:
        return o
    try:
        f = float(o)
        if f != f or f in (float("inf"), float("-inf")):
            return None
        return f
    except Exception:
        return str(o)


for i, sym in enumerate(names, 1):
    if sym in done and done[sym].get("_ok") is not None:
        continue
    meta = meta_map.get(sym, {})
    cik = cik_map.get(sym, "")
    started = time.time()
    res = None
    err = ""
    try:
        res = audit(sym, cik, meta.get("Company", ""), meta.get("Sector", ""),
                    meta.get("Industry", ""), meta.get("Country", ""),
                    ns["SCORING_VERSION"])
    except Exception as exc:
        err = f"{type(exc).__name__}: {exc}"
    took = time.time() - started
    if res is None:
        done[sym] = {"_ok": False, "_err": err, "_cik": cik, "_seconds": round(took, 1)}
        print(f"[{i}/{len(names)}] {sym}: NONE ({took:.0f}s) {err}", flush=True)
    else:
        rec = clean(res)
        rec.pop("_ret_tail", None)
        rec["_ok"] = True
        rec["_err"] = err
        rec["_cik"] = cik
        rec["_seconds"] = round(took, 1)
        done[sym] = rec
        tb = res.get("Test Breakdown", {})
        filled = sum(1 for v in tb.values() if v is not None)
        passed = sum(1 for v in tb.values() if v is not None and v >= 1)
        print(f"[{i}/{len(names)}] {sym}: score={res.get('Composite Score')} tests={filled}/16 pass={passed} "
              f"status={res.get('Status')} ({took:.0f}s)", flush=True)
    RAW.write_text(json.dumps(done, indent=1))
    time.sleep(0.15)

print(f"done: {sum(1 for v in done.values() if v.get('_ok'))} audited, "
      f"{sum(1 for v in done.values() if not v.get('_ok'))} none", flush=True)
