#!/usr/bin/env python3
"""Scratch simulation: where the 41 partnership-skipped names would land if added.

Loads the function part of the app in memory, flattens the scratch audit rows the
same way tools/whole_market.py does, merges them with the saved whole-market scan
in memory only, and reports:
  - multi-test winners (passed >= 1), positions and counts in top 25 / top 100
  - per-test passers: passed counts before/after, top-N places taken
  - 18 leader-test blocks (leader_tables) and investor-method screens: names in
    the top N
Nothing is written to the repo. Output: scratch/partnership_sim.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

src = (ROOT / "android_scanner_app.py").read_text()
prefix = src[:src.index("# 8. MAIN MOBILE APP INTERFACE")]
prefix = prefix.replace('if "--scheduled" in sys.argv:\n    run_scheduled_headless()\n    sys.exit(0)\n', '')
prefix = prefix.replace('if "--whole-market" in sys.argv:\n    run_whole_market_headless()\n    sys.exit(0)\n', '')
ns = {"__name__": "sim_probe", "__file__": str(ROOT / "android_scanner_app.py")}
sys.argv = ["sim_add_partnerships.py"]
exec(compile(prefix, str(ROOT / "android_scanner_app.py"), "exec"), ns)

import numpy as np
import pandas as pd
import whole_market as wm

raw = json.loads((ROOT / "scratch" / "partnership_raw.json").read_text())
rows = [r for k, r in raw.items() if r.get("_ok")]
new = wm.flatten(rows)
new["Ticker"] = new["Ticker"].fillna("").astype(str).str.upper()
new = new[new["Ticker"].isin(raw.keys())].reset_index(drop=True)
partners = new["Ticker"].tolist()

old = pd.read_csv(ROOT / "data" / "whole_market_scan.csv.gz", dtype={"Ticker": str},
                  keep_default_na=False, na_values=[""])
print("old scan:", old.shape, "new rows:", new.shape)
missing_cols = [c for c in ["Composite Score", "Inst Pts (/20)", "ROIC Spread %",
                            "Shareholder Yield %", "FCF/EV %", "Cash Conv %", "Ohlson O",
                            "Altman Z", "GP/Assets %", "12-1M Mom %", "3Y Vol %",
                            "52W Pos %", "Asset Gr %", "F-Score (0-9)", "P/B", "P/E"]
                if c not in new.columns and c not in old.columns]
print("missing cols in both:", missing_cols)
# Add any row column the old scan has but new lacks (should be none).
for c in ["Inst Pts (/20)", "ROIC Spread %"]:
    if c not in new.columns:
        new[c] = np.nan
    if c not in old.columns:
        old[c] = np.nan

test_names = wm.TEST_NAMES
test_cols = [f"Test: {t}" for t in test_names]
for c in test_cols:
    for df in (old, new):
        if c not in df.columns:
            df[c] = np.nan

comb = pd.concat([old, new], ignore_index=True, sort=False)
comb["Ticker"] = comb["Ticker"].astype(str).str.upper()
for c in ["Composite Score", "Inst Pts (/20)", "ROIC Spread %"]:
    comb[c] = pd.to_numeric(comb[c], errors="coerce")
for c in test_cols:
    comb[c] = pd.to_numeric(comb[c], errors="coerce")

out = {}


def multi_block(frame, label):
    pts = frame[test_cols].apply(pd.to_numeric, errors="coerce")
    passed = pts.ge(1).sum(axis=1)
    scored = pts.notna().sum(axis=1)
    keep = passed >= 2
    d = frame.loc[keep, ["Ticker", "Composite Score"]].copy()
    d["_passed"] = passed[keep].astype(int)
    d["_scored"] = scored[keep].astype(int)
    d = d.sort_values(["_passed", "Composite Score"], ascending=[False, False],
                      na_position="last").reset_index(drop=True)
    d.insert(0, "rank", range(1, len(d) + 1))
    d["is_partner"] = d["Ticker"].isin(partners)
    return d


old_m = multi_block(old, "old")
comb_m = multi_block(comb, "combined")
# Where each partner ranks inside the combined multi list.
p_rows = comb_m[comb_m["is_partner"]]
top = {}
for n in (10, 25, 50, 100, 200):
    top[str(n)] = {
        "partner_rows": int((p_rows["rank"] <= n).sum()),
        "of_top": int(min(n, len(comb_m))),
        "first_ranks": p_rows.head(20)[["rank", "Ticker", "_passed", "_scored", "Composite Score"]].to_dict("records"),
    }
print("\n=== MULTI-TEST WINNERS (passed >= 1, at least 2) ===")
print("old count:", int((old_m["_passed"] >= 2).sum()), "old top passed:", int(old_m["_passed"].max()))
print("old distribution >=12:", int((old_m["_passed"] >= 12).sum()),
      ">=13:", int((old_m["_passed"] >= 13).sum()), ">=14:", int((old_m["_passed"] >= 14).sum()))
print("old top 15:\n", old_m.head(15)[["rank", "Ticker", "_passed", "_scored", "Composite Score"]].to_string(index=False))
print("combined count:", len(comb_m), "partners >=2 passes:", len(p_rows))
print("partners in top 100:", int((p_rows["rank"] <= 100).sum()), "in top 25:", int((p_rows["rank"] <= 25).sum()))
print(p_rows[["rank", "Ticker", "_passed", "_scored", "Composite Score"]].to_string(index=False))
out["multi"] = {"old_count": int(len(old_m)), "old_max_passed": int(old_m["_passed"].max()),
               "old_ge13": int((old_m["_passed"] >= 13).sum()), "old_ge14": int((old_m["_passed"] >= 14).sum()),
               "old_top15": old_m.head(15).to_dict("records"),
               "combined_count": int(len(comb_m)), "partner_rows": int(len(p_rows)),
               "partner_in_top": {k: v["partner_rows"] for k, v in top.items()},
               "partners": p_rows[["rank", "Ticker", "_passed", "_scored", "Composite Score"]].to_dict("records")}

print("\n=== PER-TEST PASS COUNTS AND TOP-N PLACES ===")
pt = {}
for t in test_names:
    c = f"Test: {t}"
    o_pts = old[c]
    n_pts = new[c]
    comb_pts = comb[c]
    o_pass = int((o_pts >= 1).sum())
    n_pass = int((n_pts >= 1).sum())
    o_scored = int(o_pts.notna().sum())
    n_scored = int(n_pts.notna().sum())
    # app's sort: Test Pts desc, Composite Score desc, Inst Pts (/20) desc, ROIC Spread % desc
    tmp = comb[["Ticker", "Composite Score", "Inst Pts (/20)", "ROIC Spread %"]].copy()
    tmp["Test Pts"] = comb_pts
    passers = tmp[tmp["Test Pts"] >= 1].sort_values(
        by=["Test Pts", "Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
        ascending=[False, False, False, False]).reset_index(drop=True)
    passers["is_partner"] = passers["Ticker"].isin(set(partners))
    # partner rows can include duplicate tickers? no; old has one row per ticker
    top25 = int(passers.head(25)["is_partner"].sum())
    top100 = int(passers.head(100)["is_partner"].sum())
    first_rank = int(passers.index[passers["is_partner"]].min() + 1) if passers["is_partner"].any() else None
    pt[t] = {"old_passed": o_pass, "new_passed": n_pass, "old_scored": o_scored, "new_scored": n_scored,
             "partner_in_top25": top25, "partner_in_top100": top100, "first_partner_rank": first_rank,
             "top10": passers.head(10)[["Ticker", "Test Pts", "Composite Score", "is_partner"]].to_dict("records"),
             "partner_top100_tickers": passers.head(100).loc[passers.head(100)["is_partner"], "Ticker"].tolist()}
    print(f"{t:15s} passed {o_pass:4d} -> {n_pass:4d} (+{n_pass-o_pass:2d})  scored {o_scored:4d} -> {n_scored:4d}  "
          f"top25 {top25:2d}  top100 {top100:2d}  first@{first_rank}")
out["per_test"] = pt

print("\n=== LEADER TESTS (18 blocks, top_n=25) ===")
# whole_market_leaders uses n = max(3, top_n). top_n in the page select is likely 100 default or 25.
lt = {}
for top_n in (25, 100):
    try:
        per_test, board, counts = ns["leader_tables"](comb, top_n=top_n)
    except Exception as exc:
        print("leader_tables failed:", type(exc).__name__, exc)
        break
    blocks = {}
    for block in per_test:
        r = block.get("rows")
        tick = r["Ticker"].astype(str).str.upper().tolist() if r is not None and not r.empty and "Ticker" in r.columns else []
        blocks[block.get("name") or block.get("test") or "?"] = [t for t in tick if t in set(partners)]
    lt[str(top_n)] = blocks
    print(f"top_n={top_n}: blocks={len(per_test)}, partner names in blocks:")
    for k, v in blocks.items():
        if v:
            print(f"   {k}: {v}")
out["leader_tests"] = lt

print("\n=== INVESTOR METHODS (top_n=25) ===")
im_res = {}
try:
    im = ns["_helper"]("investor_methods")
    if im is not None:
        for m in im.METHODS:
            func = im.EVALUATORS.get(m.get("func") or "")
            if func is None:
                continue
            try:
                t = func(comb)
            except Exception as exc:
                im_res[m["name"]] = {"error": f"{type(exc).__name__}: {exc}"}
                continue
            if t is None or t.empty or "Ticker" not in t.columns:
                im_res[m["name"]] = {"scored": 0, "pass": 0, "partner_top25": [], "partner_pass": 0}
                continue
            if "Scored" in t.columns:
                t = t[t["Scored"].fillna(False).astype(bool)]
            pcount = int((t["Ticker"].astype(str).str.upper().isin(set(partners))).sum()) if "Ticker" in t.columns else 0
            tp = t[t["Ticker"].astype(str).str.upper().isin(set(partners))] if "Ticker" in t.columns else t.iloc[0:0]
            showing = t.head(25)
            partner_top = [x for x in showing["Ticker"].astype(str).str.upper().tolist() if x in set(partners)] if "Ticker" in showing.columns else []
            passed = (int(t["Pass"].fillna(False).astype(bool).sum()) if "Pass" in t.columns else 0)
            im_res[m["name"]] = {"scored": int(len(t)), "passed": passed,
                                 "partner_rows_scored": pcount,
                                 "partner_rows_passed": int(tp["Pass"].fillna(False).astype(bool).sum()) if "Pass" in tp.columns else 0,
                                 "partner_in_top25": partner_top,
                                 "partner_first_rank": (int(t.reset_index(drop=True).index[t.reset_index(drop=True)["Ticker"].astype(str).str.upper().isin(set(partners))].min() + 1)
                                                        if pcount else None)}
    else:
        print("investor_methods helper not loaded")
except Exception as exc:
    print("investor methods failed:", type(exc).__name__, exc)
out["investor_methods"] = im_res
for k, v in im_res.items():
    if v.get("partner_rows_scored") or v.get("partner_in_top25"):
        print(f"   {k}: scored={v.get('scored')} passed={v.get('passed')} partner_scored={v.get('partner_rows_scored')} "
              f"partner_passed={v.get('partner_rows_passed')} first_rank={v.get('partner_first_rank')} top25={v.get('partner_in_top25')}")

(ROOT / "scratch" / "partnership_sim.json").write_text(json.dumps(out, indent=1, default=str))
print("\nsaved scratch/partnership_sim.json")
