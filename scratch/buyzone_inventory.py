#!/usr/bin/env python3
"""Inventory the saved data for a 20-year buy-zone study.

Read-only. Prints a plain-text summary. Does not write data or change frozen files.
Run: .venv/bin/python scratch/buyzone_inventory.py
"""
from __future__ import annotations

import csv
import glob
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CACHE = ROOT / "cache"


def _date_range(series) -> tuple[str, str, int]:
    s = pd.to_datetime(series, errors="coerce")
    ok = s.dropna()
    if ok.empty:
        return "", "", 0
    return str(ok.min().date()), str(ok.max().date()), int(ok.nunique())


def _csv_date_scan(pattern: str, prefix: str) -> dict:
    files = sorted(glob.glob(str(CACHE / pattern)))
    rows = 0
    firsts, lasts = [], []
    per_file = []
    for path in files:
        try:
            name = Path(path).name
            ticker = name[len(prefix) + 1:-4].upper()
            with open(path, newline="", encoding="utf-8", errors="replace") as fh:
                r = csv.reader(fh)
                header = next(r, None)
                if not header:
                    continue
                first = None
                last = None
                n = 0
                for row in r:
                    if not row:
                        continue
                    n += 1
                    if first is None:
                        first = row[0]
                    last = row[0]
            if n:
                rows += n
                firsts.append(first[:10])
                lasts.append(last[:10])
                per_file.append((ticker, n, first[:10], last[:10]))
        except Exception:
            continue
    return {
        "files": len(files),
        "rows": rows,
        "first_min": min(firsts) if firsts else "",
        "last_max": max(lasts) if lasts else "",
        "per_file": per_file,
    }


def _full_span(per_file: list[tuple[str, int, str, str]], start: str, end: str) -> set[str]:
    return {t for t, _n, f, l in per_file if f and l and f <= start and l >= end}


def _panel(path: Path) -> dict:
    if not path.exists():
        return {"exists": False}
    d = pd.read_csv(path)
    out = {
        "exists": True,
        "rows": int(len(d)),
        "tickers": int(d["ticker"].nunique()) if "ticker" in d else 0,
        "years": sorted(int(x) for x in d["year"].dropna().unique()) if "year" in d else [],
        "date_min": str(pd.to_datetime(d["date"], errors="coerce").min().date()) if "date" in d else "",
        "date_max": str(pd.to_datetime(d["date"], errors="coerce").max().date()) if "date" in d else "",
        "columns": list(d.columns),
        "missing_pct": {c: round(float(d[c].isna().mean() * 100), 1) for c in d.columns},
        "fwd": {
            "n": int(pd.to_numeric(d["fwd"], errors="coerce").notna().sum()) if "fwd" in d else 0,
            "mean_pct": round(float(pd.to_numeric(d["fwd"], errors="coerce").mean() * 100), 2) if "fwd" in d else None,
            "median_pct": round(float(pd.to_numeric(d["fwd"], errors="coerce").median() * 100), 2) if "fwd" in d else None,
            "min_pct": round(float(pd.to_numeric(d["fwd"], errors="coerce").min() * 100), 2) if "fwd" in d else None,
            "max_pct": round(float(pd.to_numeric(d["fwd"], errors="coerce").max() * 100), 2) if "fwd" in d else None,
        },
    }
    if "ticker" in d and "year" in d:
        out["duplicate_ticker_year"] = int(d.duplicated(["ticker", "year"]).sum())
    return out


def _simple_csv(path: Path, date_col: str | None = None, ticker_col: str | None = None) -> dict:
    if not path.exists():
        return {"exists": False}
    d = pd.read_csv(path)
    out = {"exists": True, "rows": int(len(d)), "columns": list(d.columns)}
    if ticker_col and ticker_col in d:
        out["tickers"] = int(d[ticker_col].nunique())
    if date_col and date_col in d:
        out["date_min"], out["date_max"], out["dates"] = _date_range(d[date_col])
    out["missing_pct"] = {c: round(float(d[c].isna().mean() * 100), 1) for c in d.columns}
    return out


def main() -> None:
    print("=== CACHE PRICE FILES ===")
    daily = _csv_date_scan("daily_*.csv", "daily")
    tiingo = _csv_date_scan("tiingo2_*.csv", "tiingo2")
    for name, info in (("daily_*.csv", daily), ("tiingo2_*.csv", tiingo)):
        print(f"{name}: files={info['files']:,} rows={info['rows']:,} "
              f"first_min={info['first_min']} last_max={info['last_max']}")
        if info["per_file"]:
            lens = [x[1] for x in info["per_file"]]
            print(f"  rows/file: min={min(lens):,} median={int(np.median(lens)):,} max={max(lens):,}")
            starts = [x[2] for x in info["per_file"]]
            ends = [x[3] for x in info["per_file"]]
            print(f"  files starting <= 2005-12-31: {sum(1 for x in starts if x <= '2005-12-31'):,}")
            print(f"  files ending >= 2025-12-31: {sum(1 for x in ends if x >= '2025-12-31'):,}")
            print(f"  files with >= 5,000 rows: {sum(1 for x in lens if x >= 5000):,}")
    print("\n=== WIDE PRICES PARQUET ===")
    wp = pd.read_parquet(DATA / "wide_prices.parquet")
    wp["date"] = pd.to_datetime(wp["date"], errors="coerce")
    print(f"rows={len(wp):,} tickers={wp['ticker'].nunique():,} "
          f"date_min={wp['date'].min().date()} date_max={wp['date'].max().date()}")
    print("sources:", wp["source"].value_counts(dropna=False).to_dict())
    print("missing_pct:", {c: round(float(wp[c].isna().mean() * 100), 1) for c in wp.columns})
    per_t = wp.groupby("ticker")["date"].agg(["count", "min", "max"])
    print(f"rows/ticker: min={int(per_t['count'].min()):,} median={int(per_t['count'].median()):,} max={int(per_t['count'].max()):,}")
    print(f"tickers with >= 5,000 rows: {int((per_t['count'] >= 5000).sum()):,}")
    print(f"tickers with date_min <= 2005-12-31: {int((per_t['min'] <= pd.Timestamp('2005-12-31')).sum()):,}")
    print(f"tickers with date_max >= 2025-12-31: {int((per_t['max'] >= pd.Timestamp('2025-12-31')).sum()):,}")

    print("\n=== COVERAGE / SURVIVORSHIP ===")
    daily_set = {t for t, _n, _f, _l in daily["per_file"]}
    tiingo_set = {t for t, _n, _f, _l in tiingo["per_file"]}
    long_set = daily_set | tiingo_set
    wide_set = set(wp["ticker"].astype(str).str.upper())
    panel_head = pd.read_csv(DATA / "panel.csv", usecols=["ticker"])
    panel_set = set(panel_head["ticker"].astype(str).str.upper())
    scan_head = pd.read_csv(DATA / "whole_market_scan.csv.gz", usecols=["Ticker"])
    scan_set = set(scan_head["Ticker"].astype(str).str.upper())
    print(f"daily={len(daily_set):,} tiingo={len(tiingo_set):,} union={len(long_set):,} overlap={len(daily_set & tiingo_set):,}")
    print(f"wide={len(wide_set):,} wide & long={len(wide_set & long_set):,} wide only={len(wide_set - long_set):,}")
    print(f"panel={len(panel_set):,} panel with long={len(panel_set & long_set):,} panel with wide={len(panel_set & wide_set):,}")
    print(f"whole_market={len(scan_set):,} with long={len(scan_set & long_set):,} with wide={len(scan_set & wide_set):,}")
    for label, a, b in (("full 2010-2025", "2010-01-04", "2025-12-31"),
                        ("full 2015-2025", "2015-01-01", "2025-12-31"),
                        ("full 2005-2025", "2005-01-01", "2025-12-31")):
        print(f"{label}: daily={len(_full_span(daily['per_file'], a, b)):,} "
              f"tiingo={len(_full_span(tiingo['per_file'], a, b)):,} "
              f"union={len(_full_span(daily['per_file'], a, b) | _full_span(tiingo['per_file'], a, b)):,}")
    for rel in ("sp500_membership.csv", "data/sp500_membership_before_snapshot.csv",
                "data/sp400_membership.csv", "data/sp600_membership_pit.csv"):
        d = pd.read_csv(ROOT / rel)
        d["ticker"] = d["ticker"].astype(str).str.upper()
        end = pd.to_datetime(d["end_date"], errors="coerce")
        closed = set(d.loc[end < pd.Timestamp("9999-01-01"), "ticker"])
        print(f"{rel}: tickers={d['ticker'].nunique():,} closed={len(closed):,} "
              f"closed_with_long={len(closed & long_set):,} closed_with_wide={len(closed & wide_set):,}")
    full2010 = _full_span(daily["per_file"], "2010-01-04", "2025-12-31") | _full_span(tiingo["per_file"], "2010-01-04", "2025-12-31")
    print(f"panel={len(panel_set):,} with 2010-2025 full price={len(panel_set & full2010):,}")
    mem = pd.read_csv(DATA / "sp500_membership_before_snapshot.csv")
    mem["ticker"] = mem["ticker"].astype(str).str.upper()
    end = pd.to_datetime(mem["end_date"], errors="coerce")
    closed = set(mem.loc[end < pd.Timestamp("9999-01-01"), "ticker"])
    open_ = set(mem.loc[~(end < pd.Timestamp("9999-01-01")), "ticker"])
    print(f"panel closed={len(panel_set & closed):,} closed_with_long={len((panel_set & closed) & long_set):,} "
          f"open={len(panel_set & open_):,} open_with_long={len((panel_set & open_) & long_set):,} "
          f"sp500_members_missing_from_panel={len(set(mem['ticker']) - panel_set):,}")

    print("\n=== PANELS ===")
    for name in ("panel.csv", "panel_mid.csv", "panel_sp600.csv", "panel_frames.csv"):
        p = _panel(DATA / name)
        if not p.get("exists"):
            print(name, "MISSING")
            continue
        print(f"{name}: rows={p['rows']:,} tickers={p['tickers']:,} years={p['years'][0] if p['years'] else ''}-{p['years'][-1] if p['years'] else ''} "
              f"dates={p['date_min']}..{p['date_max']} dup_ticker_year={p.get('duplicate_ticker_year', 0)}")
        print(f"  fwd: {p['fwd']}")
        print(f"  missing_pct: {p['missing_pct']}")

    print("\n=== WHOLE MARKET SCAN ===")
    wm = pd.read_csv(DATA / "whole_market_scan.csv.gz", low_memory=False)
    print(f"rows={len(wm):,} tickers={wm['Ticker'].nunique():,} columns={len(wm.columns)}")
    print("status:", wm["Status"].fillna("").astype(str).str.strip().value_counts().head(15).to_dict())
    print("bucket:", wm["Bucket"].fillna("").astype(str).str.strip().value_counts().head(15).to_dict())
    for c in ("Price", "Fair Value", "Analyst Target", "Safe Buy / Stop", "52W High", "52W Low",
              "200-DMA", "52W Pos %", "Quality Score", "Quality Gate", "CIK", "Latest Filing Date"):
        if c in wm:
            if c in ("Quality Gate", "CIK", "Latest Filing Date"):
                print(f"  {c}: nonblank={int(wm[c].notna().sum()):,} unique={wm[c].nunique(dropna=True):,}")
            else:
                s = pd.to_numeric(wm[c], errors="coerce")
                print(f"  {c}: nonnull={int(s.notna().sum()):,} min={s.min()} max={s.max()}")
    print("status all:", wm["Status"].fillna("").astype(str).str.strip().value_counts().to_dict())
    print("IN BUY ZONE rows:", int((wm["Status"].astype(str).str.strip() == "IN BUY ZONE").sum()))
    print("last_update.txt:", (DATA / "last_update.txt").read_text(errors="replace").strip() if (DATA / "last_update.txt").exists() else "")
    parts = sorted(glob.glob(str(DATA / "whole_market" / "parts" / "part_*.csv.gz")))
    part_rows = 0
    for p in parts:
        try:
            part_rows += len(pd.read_csv(p, usecols=["Ticker"]))
        except Exception:
            pass
    print(f"whole_market parts: files={len(parts)} rows={part_rows:,}")

    print("\n=== FACTORS / INSIDER / SHORT ===")
    f = pd.read_csv(DATA / "factors.csv")
    print(f"factors: rows={len(f):,} yyyymm={f['yyyymm'].min()}..{f['yyyymm'].max()} missing_pct={ {c: round(float(f[c].isna().mean()*100),1) for c in f.columns} }")
    print("factor nonnull ranges:", {c: (str(f.loc[f[c].notna(), 'yyyymm'].min()), str(f.loc[f[c].notna(), 'yyyymm'].max())) for c in f.columns if c != 'yyyymm'})
    ins = pd.read_csv(DATA / "insider_monthly.csv.gz")
    print(f"insider_monthly: rows={len(ins):,} tickers={ins['ticker'].nunique():,} month={ins['month'].min()}..{ins['month'].max()} missing_pct={ {c: round(float(ins[c].isna().mean()*100),1) for c in ins.columns} }")
    si = pd.read_csv(DATA / "short_interest.csv.gz")
    print(f"short_interest: rows={len(si):,} tickers={si['ticker'].nunique():,} settlement={si['settlement'].min()}..{si['settlement'].max()} missing_pct={ {c: round(float(si[c].isna().mean()*100),1) for c in si.columns} }")

    print("\n=== MEMBERSHIP / IDENTITY ===")
    for rel in ("sp500_membership.csv", "sp500_membership_since2019.csv",
                "data/sp500_membership_before_snapshot.csv", "data/sp400_membership.csv",
                "data/sp600_membership.csv", "data/sp600_membership_pit.csv",
                "data/membership_changes.csv"):
        p = ROOT / rel
        if not p.exists():
            print(rel, "MISSING")
            continue
        d = pd.read_csv(p)
        tick = "ticker" if "ticker" in d else ("Ticker" if "Ticker" in d else None)
        date_cols = [c for c in ("start_date", "end_date", "date") if c in d]
        info = {"rows": len(d), "tickers": int(d[tick].nunique()) if tick else None}
        for c in date_cols:
            s = pd.to_datetime(d[c], errors="coerce")
            info[c] = f"{s.min().date() if s.notna().any() else ''}..{s.max().date() if s.notna().any() else ''} (blank={int(s.isna().sum())})"
        print(f"{rel}: {info}")

    print("\n=== OTHER DATA FILES ===")
    for rel, date_col, ticker_col in (
        ("data/wide_prices_summary.csv", "as_of", "ticker"),
        ("data/wide_screen.csv", "as_of", "ticker"),
        ("data/wide_facts_extra.csv", "end", "ticker"),
        ("data/investor_forward.csv", "Date", "Ticker"),
        ("data/snapshot_ledger.csv.gz", "known_at", "ticker"),
        ("data/missing_names_classified.csv", None, "ticker"),
    ):
        p = ROOT / rel
        if not p.exists():
            print(rel, "MISSING")
            continue
        d = pd.read_csv(p)
        out = {"rows": len(d), "tickers": int(d[ticker_col].nunique()) if ticker_col and ticker_col in d else None}
        if date_col and date_col in d:
            out["date_min"], out["date_max"], out["dates"] = _date_range(d[date_col])
        print(f"{rel}: {out}")
    print("missing_names categories:", pd.read_csv(DATA / "missing_names_classified.csv")["category"].value_counts().to_dict())
    for rel, col in (("data/wide_screen.csv", "as_of"), ("data/wide_prices_summary.csv", "as_of")):
        s = pd.to_datetime(pd.read_csv(ROOT / rel, usecols=[col])[col], errors="coerce")
        print(f"{rel} dates: {s.nunique()} unique, {s.min().date()}..{s.max().date()}, top={s.value_counts().head(5).to_dict()}")

    print("\n=== CACHE OTHER ===")
    facts = glob.glob(str(CACHE / "facts_*.json"))
    subs = glob.glob(str(CACHE / "CIK*-submissions-*.json"))
    print(f"facts_*.json: {len(facts):,} files, {sum(os.path.getsize(p) for p in facts)/1e6:.1f} MB")
    print(f"CIK*-submissions-*.json: {len(subs):,} files, {sum(os.path.getsize(p) for p in subs)/1e6:.1f} MB")
    prefixes = Counter()
    for p in glob.glob(str(CACHE / "*")):
        if os.path.isfile(p):
            name = os.path.basename(p)
            prefixes[name.split("_")[0].split("-")[0]] += 1
    print("cache top-level prefixes:", prefixes.most_common(15))
    print("cache/paper files:", len(glob.glob(str(CACHE / "paper" / "*"))))


if __name__ == "__main__":
    main()
