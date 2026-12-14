#!/usr/bin/env python3
"""Build the S&P MidCap 400 membership list and its price files.

Why: data/panel.csv covers only the S&P 500. Any method we found there was found
on that one universe. The mid-cap index is a second, largely separate set of
companies, so a method that also works here was not just fitted to the 500.

Membership is rebuilt backwards from today's list. Wikipedia keeps a dated log of
each name added and removed, so a name that left in 2016 goes back in with an end
date of 2016 and a start date of the floor (the first date the log covers).

Usage:
    python3 tools/fetch_midcap.py membership      # write data/sp400_membership.csv
    python3 tools/fetch_midcap.py prices          # download missing price files
    python3 tools/fetch_midcap.py prices 50       # stop after 50 saves
"""
import argparse
import datetime as dt
import time
from pathlib import Path

import pandas as pd
import requests

from source_inventory import save_csv  # writes through .part, then renames

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
OUT = ROOT / "data" / "sp400_membership.csv"
PAGE = "https://en.wikipedia.org/wiki/List_of_S%26P_400_companies"
CONTACT = "rockeysmith90@gmail.com"
UA = {"User-Agent": f"Mozilla/5.0 StockScanner {CONTACT}"}
FLOOR = pd.Timestamp("2012-01-13")
TODAY = pd.Timestamp(dt.date.today())


def wiki_tables() -> tuple[pd.DataFrame, pd.DataFrame]:
    headers = {"User-Agent": f"StockScanner/1.0 ({CONTACT})"}
    tables = pd.read_html(PAGE, storage_options=headers)
    current = tables[0].copy()
    changes = tables[1].copy()
    # The change log has a two-row header: ('Date','Date'), ('Added','Ticker') and so on.
    changes.columns = [c[0] if (isinstance(c, tuple) and c[0] == c[1])
                       else (f"{c[0]} {c[1]}" if isinstance(c, tuple) else c)
                       for c in changes.columns]
    # The first row repeats the header inside the body.
    changes = changes[changes["Date"].astype(str).str.strip() != "Date"].reset_index(drop=True)
    return current, changes


def spells(changes: pd.DataFrame, current: set[str]) -> dict[str, list[tuple[str, str]]]:
    """{ticker: [(start, end), ...]} from the dated change log."""
    events: dict[str, list[tuple[pd.Timestamp, str]]] = {}
    for _, row in changes.iterrows():
        day = pd.to_datetime(row.get("Date"), errors="coerce")
        if pd.isna(day):
            continue
        for col, kind in (("Added Ticker", "add"), ("Removed Ticker", "remove")):
            val = str(row.get(col, "") or "").strip().upper()
            if val and val != "NAN":
                events.setdefault(val, []).append((day, kind))

    out: dict[str, list[tuple[str, str]]] = {}
    for ticker, evs in events.items():
        evs = sorted(evs)
        stack: list[pd.Timestamp] = []
        found: list[tuple[pd.Timestamp, pd.Timestamp]] = []
        for day, kind in evs:
            if kind == "add":
                stack.append(day)
            elif kind == "remove":
                start = stack.pop() if stack else FLOOR
                found.append((start, day))
        for start in stack:                      # still open
            if ticker in current:
                found.append((start, pd.Timestamp("9999-12-31")))
        if not found and ticker in current:
            found.append((FLOOR, pd.Timestamp("9999-12-31")))
        if found:
            out[ticker] = [(s.date().isoformat(), e.date().isoformat())
                           for s, e in sorted(found)]

    # A current member with no event was in the index before the log starts.
    for ticker in current:
        out.setdefault(ticker, [("2012-01-13", "9999-12-31")])
    return out


def cik_map() -> dict[str, str]:
    url = "https://www.sec.gov/files/company_tickers.json"
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    data = r.json()
    return {str(v["ticker"]).upper(): str(v["cik_str"]) for v in data.values()}


def build_membership(write: bool = False) -> None:
    current_tbl, changes = wiki_tables()
    current = {str(t).strip().upper() for t in current_tbl["Symbol"].dropna()}
    found = spells(changes, current)
    ciks = cik_map()

    # The SEC ticker file only lists current filers. A name that left the index and
    # later stopped filing is not in it, but the S&P 500 list we already built has
    # many of the same CIKs, so fill from there before giving up.
    known: dict[str, str] = {}
    sp500 = ROOT / "sp500_membership.csv"
    if sp500.exists():
        old = pd.read_csv(sp500, dtype=str).fillna("")
        for _, r in old.iterrows():
            if r["cik"]:
                known[str(r["ticker"]).upper()] = str(r["cik"])
    ciks.update(known)

    rows = []
    for ticker, sp in found.items():
        for start, end in sp:
            if pd.Timestamp(end) < pd.Timestamp("2012-01-01") and end != "9999-12-31":
                continue
            rows.append({"ticker": ticker, "start_date": start, "end_date": end,
                         "cik": ciks.get(ticker, "")})
    df = pd.DataFrame(rows).sort_values(["ticker", "start_date"]).reset_index(drop=True)
    # Yahoo and the price loader use a dash for a share class (MOG-A), the
    # page uses a dot (MOG.A). Without this the price fetch fails silently.
    df["ticker"] = df["ticker"].str.replace(".", "-", regex=False)
    df = df.drop_duplicates(subset=["ticker", "start_date", "end_date"])
    # Two spells of the same name can overlap when the page records a re-add
    # next to the open row. Merge them, or the panel counts the company twice
    # in the shared years and doubles its weight in every test.
    merged = []
    for ticker, part in df.groupby("ticker", sort=False):
        part = part.sort_values("start_date")
        start, end, cik = None, None, ""
        for _, r in part.iterrows():
            if start is None:
                start, end, cik = r["start_date"], r["end_date"], r["cik"]
            elif pd.Timestamp(r["start_date"]) <= pd.Timestamp(end):
                end = max(end, r["end_date"])
                cik = cik or r["cik"]
            else:
                merged.append({"ticker": ticker, "start_date": start, "end_date": end, "cik": cik})
                start, end, cik = r["start_date"], r["end_date"], r["cik"]
        if start is not None:
            merged.append({"ticker": ticker, "start_date": start, "end_date": end, "cik": cik})
    df = (pd.DataFrame(merged).sort_values(["ticker", "start_date"])
          .reset_index(drop=True))
    no_cik = int((df["cik"] == "").sum())
    if not write:
        print(f"dry run: {len(df)} rows, {df.ticker.nunique()} tickers, {no_cik} rows "
              f"with no CIK; {OUT.name} not changed (pass --write to save)")
    else:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(OUT, index=False)
        print(f"wrote {OUT.relative_to(ROOT)}: {len(df)} rows, {df.ticker.nunique()} "
              f"tickers, {no_cik} rows with no CIK")
    live = df[df["end_date"] == "9999-12-31"]["ticker"].nunique()
    days = pd.to_datetime(changes["Date"], errors="coerce").dropna()
    print(f"{live} of today's members found; changes log "
          f"{days.min().date()} to {days.max().date()}, {len(days)} dated changes")


def have(ticker: str) -> bool:
    return (CACHE / f"daily_{ticker}.csv").exists() or (CACHE / f"tiingo2_{ticker}.csv").exists()


def yahoo(ticker: str) -> pd.DataFrame | None:
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           "?period1=1293840000&period2=1798761600&interval=1d&events=div%2Csplits")
    for attempt in range(3):
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
                             timeout=30)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            res = (r.json().get("chart", {}).get("result") or [None])[0]
            if not res or not res.get("timestamp"):
                return None
            quote = (res.get("indicators", {}).get("quote") or [{}])[0]
            adj = (res.get("indicators", {}).get("adjclose") or [{}])[0]
            df = pd.DataFrame({
                "date": pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert(None).normalize(),
                "close": pd.to_numeric(pd.Series(quote.get("close")), errors="coerce"),
                "adjClose": pd.to_numeric(pd.Series(adj.get("adjclose")), errors="coerce"),
            }).dropna()
            return df if len(df) >= 250 else None
        except (requests.RequestException, ValueError, KeyError):
            time.sleep(3 + 3 * attempt)
    return None


def fetch_prices(limit: int, max_requests: int = 900) -> None:
    m = pd.read_csv(OUT, dtype=str).fillna("")
    tickers = sorted(set(m["ticker"]))
    todo = [t for t in tickers if not have(t)]
    print(f"{len(tickers)} tickers, {len(todo)} without a price file", flush=True)
    saved = miss = 0
    for i, t in enumerate(todo):
        if saved >= limit or i >= max_requests:
            print(f"stopped after {i} requests", flush=True)
            break
        df = yahoo(t)
        if df is None:
            miss += 1
            print(f"{t:6s} no data", flush=True)
        else:
            out = df.copy()
            out["date"] = out["date"].dt.strftime("%Y-%m-%d")
            save_csv(out, CACHE / f"daily_{t}.csv", index=False)
            saved += 1
            print(f"{t:6s} saved {len(df)} days", flush=True)
        time.sleep(1.0)
    print(f"\n{saved} saved, {miss} with no data, {len(todo) - saved - miss} not tried")


def main(argv: list[str] | None = None) -> None:
    # argparse, so `--help` prints the usage instead of rebuilding the MidCap
    # list, which is what a bare `python tools/fetch_midcap.py` used to do.
    ap = argparse.ArgumentParser(
        description="Build the MidCap 400 list backwards, or fetch its prices.",
        epilog="Nothing is done without a command. `membership` writes only with --write.")
    sub = ap.add_subparsers(dest="cmd")
    mem = sub.add_parser("membership", help="rebuild data/sp400_membership.csv")
    mem.add_argument("--write", action="store_true",
                     help="save the list; without it nothing is written")
    price = sub.add_parser("prices", help="fetch price files for the members")
    price.add_argument("limit", nargs="?", type=int, default=10 ** 6,
                       help="stop after N names")
    args = ap.parse_args(argv)
    if args.cmd == "membership":
        build_membership(write=args.write)
    elif args.cmd == "prices":
        fetch_prices(args.limit)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
