#!/usr/bin/env python3
"""Find a CIK for the S&P 500 membership rows that have none.

The membership file keeps a ticker and two dates, not a company name. The name
comes from data/index_names.csv, which was read from the index page of each era.
The match is made on that name against SEC's full CIK list, not on today's
ticker: today's ticker file has no entry for a delisted name, and where it does
have one it can point at a new holding company (XOM).

A proposed CIK is kept only when a filing by that company covers the years the
company was in the index. The check reads cache/facts_<cik>.json when it is on
disk; otherwise it asks SEC for companyfacts once and keeps the answer in
/tmp/cikfill/. Nothing is written to sp500_membership.csv.

Usage:
    python3 tools/fill_ciks.py            # write cache/cik_fill_new.csv
    python3 tools/fill_ciks.py --selfcheck
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = Path("/tmp/cikfill")
UA = {"User-Agent": "StockScanner research@example.com"}
OUT = ROOT / "cache" / "cik_fill_new.csv"

# Words that say what a company is, not which one it is. They are dropped
# before two names are compared.
NOISE = {
    "inc", "incorporated", "corp", "corporation", "co", "company", "the",
    "ltd", "limited", "plc", "llc", "lp", "group", "class", "a", "b", "c",
    "new", "com", "intl", "international", "sa", "nv", "ag", "trust", "&",
}
# A state suffix is dropped too, but only from a name that has another word in
# it: "CA, INC." is the company, "/DE/" is where it was registered.
STATES = {"de", "md", "pa", "ny", "nj", "oh", "il", "tx", "ca", "va", "wa",
          "mn", "mo", "ga", "fl", "nc", "wi", "ma", "mi", "ct", "or"}


def norm(name: str) -> str:
    s = name.lower().replace("&", " and ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    words = [w for w in s.split() if w not in NOISE]
    if len(words) > 1:
        words = [w for w in words if w not in STATES]
    return " ".join(words)


def load_lookup() -> dict[str, list[tuple[int, str]]]:
    """{normalised name: [(cik, name as filed)]} from SEC's full CIK list."""
    path = RAW / "cik-lookup-data.txt"
    out: dict[str, list[tuple[int, str]]] = {}
    with path.open(errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split(":")
            if len(parts) < 3 or not parts[1].strip().isdigit():
                continue
            name, cik = parts[0], int(parts[1])
            out.setdefault(norm(name), []).append((cik, name))
    return out


def load_tickers() -> dict[str, tuple[int, str]]:
    path = RAW / "company_tickers_exchange.json"
    data = json.loads(path.read_text())
    out = {}
    for cik, name, ticker, _exchange in data.get("data", []):
        out[str(ticker).upper()] = (int(cik), name)
    return out


def _years(cik: int) -> tuple[int, int] | None:
    """First and last year that this CIK filed facts, or None when it has none."""
    path = ROOT / "cache" / f"facts_{cik:010d}.json"
    if not path.exists():
        path = RAW / f"facts_{cik:010d}.json"
        if not path.exists():
            time.sleep(0.15)
            try:
                r = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json",
                                 headers=UA, timeout=40)
            except requests.RequestException:
                return None
            if r.status_code != 200:
                return None
            path.write_text(r.text)
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    got = []
    for tax in ("us-gaap", "dei"):
        for node in ((data.get("facts") or {}).get(tax) or {}).values():
            for unit in (node.get("units") or {}).values():
                for row in unit:
                    end = str(row.get("end") or "")
                    if len(end) >= 4 and end[:4].isdigit():
                        got.append(int(end[:4]))
    if not got:
        return None
    return min(got), max(got)


def propose(row: pd.Series, lookup, tickers) -> dict:
    ticker = str(row["ticker"]).upper()
    name = str(row.get("company") or "").strip()
    start = pd.Timestamp(row["start_date"])
    end = pd.Timestamp(row["end_date"])
    base = {"ticker": ticker, "cik": "", "name_as_filed": name, "cik_name": "",
            "source": "", "confidence": "", "note": ""}
    if not name:
        base["note"] = "no company name for this ticker"
        return base
    key = norm(name)
    words = frozenset(key.split())
    cands: dict[int, tuple[str, str]] = {}
    for cik, filed in lookup.get(key, []):
        cands.setdefault(cik, (filed, "cik-lookup exact name"))
    # The same words in a different order are the same company: "C. R. Bard"
    # is filed as "BARD C R INC /NJ/". A name that contains the whole
    # membership name catches old spellings.
    for other, rows in lookup.items():
        same_words = frozenset(other.split()) == words
        if same_words or (key and (key in other or other in key)
                          and abs(len(other) - len(key)) <= 12):
            for cik, filed in rows:
                cands.setdefault(cik, (filed, "cik-lookup name"))
    today = tickers.get(ticker)
    if today and not cands:
        cands[today[0]] = (today[1], "today's ticker file")
    if not cands:
        base["note"] = "no name match in SEC's CIK list"
        return base
    want_holding = "holding" in name.lower()
    checked = []
    for cik, (filed, how) in list(cands.items())[:80]:
        # A holding company formed later is not the company that was in the
        # index. This is the XOM trap, so it is rejected before any other test.
        if not want_holding and re.search(r"\bholding", filed.lower()):
            continue
        yrs = _years(cik)
        if yrs is None:
            continue
        first, last = yrs
        # A filing that starts after the company left the index, or ends before
        # it joined, is a different company with a similar name.
        if last < start.year or first > end.year:
            continue
        filed_norm = norm(filed)
        # The same words in another order are the same name: "HEINZ H J CO"
        # against "H.J. Heinz Co" scores low letter by letter, high as words.
        sim = (1.0 if frozenset(filed_norm.split()) == words
               else difflib.SequenceMatcher(None, key, filed_norm).ratio())
        if sim < 0.55:          # a different company with a word in common
            continue
        checked.append((sim, cik, filed, how, first, last))
    if not checked:
        base["note"] = f"{len(cands)} name match(es), none filed in {start.year}-{end.year}"
        return base
    checked.sort(key=lambda c: (-c[0], c[1]))
    sim, cik, filed, how, first, last = checked[0]
    base.update({"cik": cik, "cik_name": filed, "source": how, "confidence": "checked",
                 "note": f"facts {first}-{last}; index {start.year}-{end.year}; "
                         f"name {sim:.2f}"
                         + (f"; {len(checked)} candidates" if len(checked) > 1 else "")})
    return base


def _selfcheck() -> int:
    """Offline cases for name cleaning and the filing-date checks."""
    for raw, want in (("C. R. Bard, Inc.", "r bard"), ("CA, Inc.", "ca"),
                      ("Johnson & Johnson", "johnson and johnson"),
                      ("BARD C R INC /NJ/", "bard r")):
        got = norm(raw)
        if got != want:
            print(f"fill_ciks --selfcheck: FAIL {raw!r}: got {got!r}, want {want!r}")
            return 1
    global _years
    old_years = _years
    _years = lambda cik: (1980, 2020) if cik in (123, 456) else None
    try:
        row = pd.Series({"ticker": "XYZ", "company": "Example Corp",
                         "start_date": "2000-01-01", "end_date": "2010-01-01"})
        good = propose(row, {"example": [(123, "EXAMPLE CORP")]}, {})
        if good["cik"] != 123 or good["confidence"] != "checked":
            print("fill_ciks --selfcheck: FAIL a valid company match was not proposed")
            return 1
        hold = propose(row, {"example": [(456, "EXAMPLE HOLDING CORP")]}, {})
        if hold["cik"] != "":
            print("fill_ciks --selfcheck: FAIL a holding company was proposed")
            return 1
        late = propose(pd.Series({"ticker": "XYZ", "company": "Example Corp",
                                  "start_date": "2025-01-01", "end_date": "2026-01-01"}),
                       {"example": [(123, "EXAMPLE CORP")]}, {})
        if late["cik"] != "":
            print("fill_ciks --selfcheck: FAIL filing years outside the index spell were accepted")
            return 1
    finally:
        _years = old_years
    print("fill_ciks --selfcheck: PASS (4 name cases, match, holding and date cases)")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selfcheck", action="store_true")
    args = ap.parse_args(argv)
    if args.selfcheck:
        return _selfcheck()
    members = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
    names = pd.read_csv(ROOT / "data" / "index_names.csv", dtype=str).fillna("")
    # The change log carries a company name for the names the index page lost.
    changes = pd.read_csv(ROOT / "data" / "membership_changes.csv", dtype=str).fillna("")
    if len(changes):
        names = pd.concat([names[names["company"].str.strip() != ""],
                           changes[changes["company"].str.strip() != ""]
                           [names.columns.intersection(changes.columns)]],
                          ignore_index=True)
    names["ticker"] = names["ticker"].str.upper()
    names = names.drop_duplicates("ticker")
    lookup = load_lookup()
    tickers = load_tickers()
    missing = members[members["cik"].str.strip() == ""]
    rows = []
    for _, row in missing.iterrows():
        hint = names[names["ticker"] == str(row["ticker"]).upper()]
        merged = row.to_dict()
        merged["company"] = hint["company"].iloc[0] if len(hint) else ""
        rows.append(propose(pd.Series(merged), lookup, tickers))
    out = pd.DataFrame(rows)
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False)
    good = out[out["cik"].astype(str).str.strip() != ""]
    print(f"{len(out)} rows without a CIK; {len(good)} proposed and checked")
    for _, r in out.iterrows():
        print(f"  {r.ticker:6} {str(r.cik):>10} {r.cik_name[:34]:34} {r.note}")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
