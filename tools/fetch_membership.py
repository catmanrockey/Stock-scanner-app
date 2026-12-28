#!/usr/bin/env python3
"""Refresh the S&P 500 member lists from Wikipedia.

The scanner's backtest needs to know which stocks were in the index on each
date. Wikipedia keeps the current list, with the date each name joined and its
SEC CIK. This script rewrites the open rows of that list from the page, keeps
the closed rows as history, and fills CIKs that are missing.

Guards: the script writes nothing when the web page looks wrong (fewer than
480 names) or when more than 25 names left or joined at once. That stops a bad
page from wiping good history.

Usage:
    python3 tools/fetch_membership.py
    python3 tools/fetch_membership.py --dry-run
"""
import io
import os
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
FILES = [ROOT / "sp500_membership.csv", ROOT / "sp500_membership_since2019.csv"]
WIKI = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
SEC_MAP = "https://www.sec.gov/files/company_tickers.json"
UA = "Mozilla/5.0 (stock-scanner research)"
SEC_UA = "stock-scanner research rockeysmith90@gmail.com"
MIN_NAMES = 480
MAX_CHANGES = 25          # normal weekly churn is 0 to 3 names
OPEN = "9999-12-31"
DRY = "--dry-run" in sys.argv
MAX = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--max=")), MAX_CHANGES)


def clean(series: pd.Series) -> pd.Series:
    """Upper case, dots to dashes, and drop stray spaces or bars like 'ALLE |'."""
    return (series.astype(str).str.strip().str.upper()
            .str.replace(".", "-", regex=False)
            .str.replace(r"[^A-Z0-9\-]", "", regex=True))


def current_members() -> pd.DataFrame:
    """Ticker, date joined and CIK for every name on the page."""
    html = requests.get(WIKI, headers={"User-Agent": UA}, timeout=60).text
    for t in pd.read_html(io.StringIO(html)):
        cols = {c.lower(): c for c in map(str, t.columns)}
        if "symbol" not in cols or "date added" not in cols:
            continue
        d = pd.DataFrame({
            "ticker": clean(t[cols["symbol"]]),
            "start_date": pd.to_datetime(t[cols["date added"]], errors="coerce").dt.strftime("%Y-%m-%d"),
            "cik": pd.to_numeric(t[cols.get("cik")], errors="coerce") if "cik" in cols else pd.NA,
        }).dropna(subset=["start_date"])
        d = d[(d["ticker"] != "") & (d["ticker"] != "NAN")].drop_duplicates("ticker")
        if len(d) >= MIN_NAMES:
            return d
    raise RuntimeError(f"no table with {MIN_NAMES}+ tickers and a date")


def cik_map() -> dict:
    try:
        data = requests.get(SEC_MAP, headers={"User-Agent": SEC_UA}, timeout=60).json()
        d = pd.DataFrame(data.values())
        return dict(zip(clean(d["ticker"]), d["cik_str"].astype("int64")))
    except Exception as exc:
        # An empty map is a real loss: every name without a saved CIK drops out
        # of the filings and the panel, so name the failure instead of hiding it.
        print(f"note: the SEC ticker map did not load ({type(exc).__name__}); "
              "rows keep only the CIK already saved in the file", flush=True)
        return {}


def update(path: Path, page: pd.DataFrame, ciks: dict, today: str) -> str:
    d = pd.read_csv(path, dtype=str).fillna("")
    d["ticker"] = clean(d["ticker"])
    live_before = set(d.loc[d["end_date"].str.startswith("9999"), "ticker"])
    names = set(page["ticker"])
    gone = sorted(live_before - names)
    came = sorted(names - live_before)
    if len(gone) + len(came) > MAX:
        raise RuntimeError(f"too many changes at once: +{len(came)} -{len(gone)} (limit {MAX})")
    if DRY:
        print(f"{path.name} would add {came}", flush=True)
        print(f"{path.name} would close {gone}", flush=True)
        return f"{path.name}: dry run, +{len(came)} -{len(gone)}"

    # Rewrite every open row from the page. The page holds the real date each
    # name joined, so a name that left and came back gets its true start date
    # instead of the day this script first saw it.
    closed = d[d["end_date"] != OPEN].copy()
    open_rows = d[d["end_date"] == OPEN].copy()
    page_ciks = set()
    if "cik" in page.columns:
        page_ciks = {int(x) for x in pd.to_numeric(page["cik"], errors="coerce").dropna()}
    # A company that left the index must keep its history as a closed spell.
    # If the same CIK is still on the page under a new ticker, it is a rename
    # and the page row already represents it, so the old open row is dropped.
    kept_gone = []
    for _, row in open_rows[open_rows["ticker"].isin(gone)].iterrows():
        rcik = pd.to_numeric(pd.Series([row.get("cik")]), errors="coerce").iloc[0]
        if pd.notna(rcik) and int(rcik) in page_ciks:
            continue
        rec = row.to_dict()
        rec["end_date"] = today
        kept_gone.append(rec)
    if kept_gone:
        closed = pd.concat([closed, pd.DataFrame(kept_gone)], ignore_index=True)
    new = page.copy()
    new["end_date"] = OPEN
    if "cik" not in new.columns:
        new["cik"] = pd.NA
    new["cik"] = new["cik"].astype("object")
    # Keep the saved CIK for a name that is already open, even when the page
    # gives another one. The page follows SEC's current ticker file, which can
    # point a long-lived ticker at a new holding company (XOM, 2026). A new
    # name takes the page CIK. Build the map from the same rows, not from the
    # unordered live_before set, or a ticker can inherit another CIK.
    open_mask = d["end_date"].str.startswith("9999")
    saved = dict(zip(d.loc[open_mask, "ticker"], d.loc[open_mask, "cik"]))
    new["cik"] = [str(saved[t]).strip() if str(saved.get(t, "")).strip()
                  else (c if pd.notna(c) and str(c) != "<NA>" else "")
                  for t, c in zip(new["ticker"], new["cik"])]
    out = pd.concat([closed, new], ignore_index=True)
    missing = out["cik"].isna() | (out["cik"].astype(str) == "")
    if missing.any() and ciks:
        out.loc[missing, "cik"] = out.loc[missing, "ticker"].map(ciks)
    # A name that kept its original join date appears twice: once as a closed
    # spell, once as today's open row. Keep the last, which is the open one,
    # or the company looks delisted and drops out of the scan.
    out = out.drop_duplicates(["ticker", "start_date"], keep="last").sort_values(["ticker", "start_date"])
    tmp = path.with_name(path.name + ".part")
    out.to_csv(tmp, index=False)
    os.replace(tmp, path)
    return (f"{path.name}: +{len(came)} -{len(gone)} "
            f"(now {int((out['end_date'] == OPEN).sum())} live, {len(out)} rows)")


def main() -> None:
    page = current_members()
    ciks = cik_map()
    print(f"{len(page)} names on the page, {len(ciks)} CIKs from the SEC", flush=True)
    for path in FILES:
        if not path.exists():
            print(f"skip {path.name}: not in the repo", flush=True)
            continue
        try:
            print(update(path, page, ciks, date.today().isoformat()), flush=True)
        except Exception as exc:
            print(f"skip {path.name}: {exc}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"failed: {exc}")
        sys.exit(1)
