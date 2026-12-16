#!/usr/bin/env python3
"""Save total B-equivalent share counts from a company's 10-K cover page.

A cover-page share tag reports one class only. Berkshire Hathaway is the clear
case: `dei:EntityCommonStockSharesOutstanding` reports Class A shares, and the
companyfacts basic weighted tag reports Class B shares. Market value needs both
classes. Each 10-K cover page states the shares of Class A and Class B common
stock outstanding, so this tool reads that page and saves the total on a Class B
equivalent basis: Class A x 1,500 + Class B.

The saved file is `data/multiclass_shares.csv`. Every row carries the filing
date and the SEC URL, so a reader can check the number at its source.

Usage:
    python3 tools/fetch_multiclass_shares.py            # fetch and write the file
    python3 tools/fetch_multiclass_shares.py --check    # check the saved file
"""
from __future__ import annotations

import argparse
import html
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "multiclass_shares.csv"
HEADERS = {"User-Agent": "StockScanner research@example.com"}

# Only companies whose 10-K cover page splits the count by class are listed.
# The ratio is the number of Class B shares one Class A share can convert into.
CLASS_COMPANIES = [
    {"cik": 1067983, "ticker": "BRK-B", "ratio": 1500},
]
FIRST_FILING = "2010-01-01"
LAST_FILING = "2025-12-31"
PHRASE = re.compile(
    r"Indicate(?: the)? number of shares outstanding of each of the "
    r"Registrant.{0,100}?classes of common stock[:：]?(.{0,900})", re.I)


def _text(raw: str) -> str:
    """The cover text with tags removed and every kind of space made plain."""
    plain = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    return re.sub(r"\s+", " ", plain)


def _count(segment: str, cls: str) -> int | None:
    m = re.search(rf"Class\s*{cls}\s+common\s+stock.{{0,200}}?([\d,]{{3,}})\s*shares",
                  segment, re.I)
    if not m:
        return None
    return int(m.group(1).replace(",", ""))


def parse_cover(raw: str, filed: str) -> dict | None:
    """Class A and Class B counts from one 10-K cover page."""
    m = PHRASE.search(_text(raw))
    if not m:
        return None
    segment = m.group(1)
    a, b = _count(segment, "A"), _count(segment, "B")
    if a is None or b is None:
        return None
    return {"class_a": a, "class_b": b, "filed": filed}


def _filings(cik: int) -> list[tuple[str, str, str]]:
    """10-K filing date, accession and primary document from SEC submissions."""
    out: list[tuple[str, str, str]] = []
    urls = [f"https://data.sec.gov/submissions/CIK{cik:010d}.json"]
    first = requests.get(urls[0], headers=HEADERS, timeout=30)
    first.raise_for_status()
    data = first.json()
    blocks = [data.get("filings", {}).get("recent", {})]
    for extra in data.get("filings", {}).get("files", []):
        if extra.get("name"):
            urls.append(f"https://data.sec.gov/submissions/{extra['name']}")
    for url in urls[1:]:
        time.sleep(0.15)
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        blocks.append(r.json().get("filings", {}).get("recent", r.json()))
    for block in blocks:
        for form, date, acc, doc in zip(block.get("form", []),
                                        block.get("filingDate", []),
                                        block.get("accessionNumber", []),
                                        block.get("primaryDocument", [])):
            if form == "10-K" and FIRST_FILING <= date <= LAST_FILING:
                out.append((date, acc, doc))
    return sorted(set(out))


def fetch() -> pd.DataFrame:
    rows = []
    for big in CLASS_COMPANIES:
        cik = int(big["cik"])
        filings = _filings(cik)
        if not filings:
            print(f"{big['ticker']}: no 10-K filings found", flush=True)
            continue
        for date, acc, doc in filings:
            url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/"
                   f"{acc.replace('-', '')}/{doc}")
            time.sleep(0.15)
            r = requests.get(url, headers=HEADERS, timeout=60)
            if r.status_code != 200:
                print(f"{big['ticker']} {date}: HTTP {r.status_code}", flush=True)
                continue
            got = parse_cover(r.text, date)
            if got is None:
                print(f"{big['ticker']} {date}: no class counts on cover", flush=True)
                continue
            fy = int(date[:4]) - 1
            rows.append({
                "cik": cik,
                "ticker": big["ticker"],
                "fiscal_year": fy,
                "period_end": f"{fy}-12-31",
                "filed": date,
                "class_a": got["class_a"],
                "class_b": got["class_b"],
                "a_to_b": int(big["ratio"]),
                "b_equivalent": got["class_a"] * int(big["ratio"]) + got["class_b"],
                "accession": acc,
                "source_url": url,
            })
            print(f"{big['ticker']} FY{fy}: A {got['class_a']:,} x {big['ratio']} "
                  f"+ B {got['class_b']:,} = {rows[-1]['b_equivalent']:,}", flush=True)
    return pd.DataFrame(rows).sort_values(["cik", "fiscal_year"]).reset_index(drop=True)


def check(path: Path = OUT) -> int:
    """Offline checks on the saved table."""
    fails: list[str] = []
    if not path.exists():
        print(f"multiclass check: FAIL - {path.relative_to(ROOT)} is missing")
        return 1
    d = pd.read_csv(path)
    need = {"cik", "ticker", "fiscal_year", "period_end", "filed", "class_a",
            "class_b", "a_to_b", "b_equivalent", "accession", "source_url"}
    if not need <= set(d.columns):
        print(f"multiclass check: FAIL - missing columns {sorted(need - set(d.columns))}")
        return 1
    if d.duplicated(["cik", "fiscal_year"]).any():
        fails.append("duplicate (cik, fiscal_year) rows")
    calc = pd.to_numeric(d["class_a"], errors="coerce") * pd.to_numeric(
        d["a_to_b"], errors="coerce") + pd.to_numeric(d["class_b"], errors="coerce")
    bad = d[pd.to_numeric(d["b_equivalent"], errors="coerce").ne(calc)]
    if len(bad):
        fails.append(f"{len(bad)} rows where b_equivalent != class_a * a_to_b + class_b")
    if (pd.to_numeric(d["class_a"], errors="coerce") <= 0).any() or (
            pd.to_numeric(d["class_b"], errors="coerce") <= 0).any():
        fails.append("non-positive class count")
    filed = pd.to_datetime(d["filed"], errors="coerce")
    if filed.isna().any() or (filed > pd.Timestamp.today()).any():
        fails.append("unreadable or future filing date")
    # One row per panel year for BRK-B, 2010-2025, and the known endpoints.
    brk = d[d["ticker"].astype(str).str.upper() == "BRK-B"].set_index("fiscal_year")
    for fy in range(2009, 2025):
        if fy not in brk.index:
            fails.append(f"BRK-B FY{fy} is missing")
    for fy, want in ((2009, 2_469_995_921), (2010, 2_472_771_685),
                     (2024, 2_157_335_139)):
        got = brk.loc[fy, "b_equivalent"] if fy in brk.index else None
        if got != want:
            fails.append(f"BRK-B FY{fy} b_equivalent is {got}, not {want}")
    if fails:
        for f in fails:
            print(f"  FAIL: {f}")
        print(f"multiclass check: FAIL ({len(fails)})")
        return 1
    print(f"multiclass check: PASS ({len(d)} rows, {d.cik.nunique()} companies)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="check the saved file only")
    args = ap.parse_args()
    if args.check:
        return check()
    d = fetch()
    if d.empty:
        print("no rows fetched; saved file left unchanged")
        return 1
    d.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(d)} rows")
    return check(OUT)


if __name__ == "__main__":
    raise SystemExit(main())
