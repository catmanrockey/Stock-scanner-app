#!/usr/bin/env python3
"""Refresh the S&P 500 member lists from Wikipedia.

The scanner's backtest needs to know which stocks were in the index on each
date. Wikipedia keeps the current list; this script adds new members, closes
the rows of companies that left, and fills the CIK from the SEC map.

Guards: the script writes nothing when the web page looks wrong (fewer than
480 names) or when more than 25 names changed at once. That stops a bad page
from wiping good history.

Usage:
    python3 tools/fetch_membership.py
"""
import io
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


def current_members() -> list[str]:
    html = requests.get(WIKI, headers={"User-Agent": UA}, timeout=60).text
    tables = pd.read_html(io.StringIO(html))
    for t in tables:
        for col in ("Symbol", "Ticker symbol", "Ticker"):
            if col in t.columns:
                names = sorted(x for x in clean(t[col]).tolist() if x and x != "NAN")
                if len(names) >= MIN_NAMES:
                    return names
    raise RuntimeError(f"no table with {MIN_NAMES}+ tickers")


def cik_map() -> dict:
    try:
        data = requests.get(SEC_MAP, headers={"User-Agent": SEC_UA}, timeout=60).json()
        d = pd.DataFrame(data.values())
        return dict(zip(clean(d["ticker"]), d["cik_str"].astype("int64")))
    except Exception:
        return {}


def update(path: Path, members: list[str], ciks: dict, today: str) -> str:
    d = pd.read_csv(path)
    d["ticker"] = clean(d["ticker"])
    d["start_date"] = d["start_date"].astype(str)
    d["end_date"] = d["end_date"].astype(str)
    live = set(d.loc[d["end_date"].str.startswith("9999"), "ticker"])
    known = set(d["ticker"])
    names = set(members)

    add = sorted(names - live)
    drop = sorted(live - names)
    if len(add) + len(drop) > MAX:
        raise RuntimeError(f"too many changes at once: +{len(add)} -{len(drop)} (limit {MAX})")
    if DRY:
        print(f"{path.name} would add {add}", flush=True)
        print(f"{path.name} would close {drop}", flush=True)
        return f"{path.name}: dry run, +{len(add)} -{len(drop)}"

    new_rows = [{"ticker": t, "start_date": today, "end_date": OPEN, "cik": ciks.get(t)}
                for t in add if t not in known]
    if new_rows:
        d = pd.concat([d, pd.DataFrame(new_rows)], ignore_index=True)
    if drop:
        mask = d["ticker"].isin(drop) & d["end_date"].str.startswith("9999")
        d.loc[mask, "end_date"] = today
    # A company that left and came back needs a second row, not a rewritten one.
    back = [t for t in add if t in known and t not in live]
    if back:
        d = pd.concat([d, pd.DataFrame([{"ticker": t, "start_date": today, "end_date": OPEN,
                                         "cik": ciks.get(t)} for t in back])], ignore_index=True)
    if new_rows or drop or back:
        d = d.drop_duplicates(["ticker", "start_date"])
        d = d.sort_values(["ticker", "start_date"])
        d.to_csv(path, index=False)
    return f"{path.name}: +{len(add)} -{len(drop)} (now {len(live) + len(add) - len(back):.0f} live)"


def main() -> None:
    members = current_members()
    ciks = cik_map()
    today = date.today().isoformat()
    print(f"{len(members)} names on the page, {len(ciks)} CIKs from the SEC", flush=True)
    for path in FILES:
        if not path.exists():
            print(f"skip {path.name}: not in the repo", flush=True)
            continue
        try:
            print(update(path, members, ciks, today), flush=True)
        except Exception as exc:
            print(f"skip {path.name}: {exc}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"failed: {exc}")
        sys.exit(1)
