#!/usr/bin/env python3
"""Save the S&P SmallCap 600 members into data/sp600_membership.csv.

The page carries the ticker, the sector and the CIK, so no extra lookup is
needed. The changes table is not used yet; only today's members are written, with
an open end date. That is enough to widen the scan.

Usage:
    python3 tools/fetch_sp600.py            # read the page, write nothing
    python3 tools/fetch_sp600.py --write    # save data/sp600_membership.csv
"""
import argparse
from pathlib import Path

import pandas as pd

from source_inventory import save_csv  # writes through .part, then renames

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sp600_membership.csv"
URL = "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies"
HEADERS = {"User-Agent": "Mozilla/5.0 (stock-scanner research; rockeysmith90@gmail.com)"}


def main(argv: list[str] | None = None) -> None:
    # argparse, so `--help` prints the usage instead of fetching the page and
    # rewriting data/sp600_membership.csv.
    ap = argparse.ArgumentParser(description="Refresh today's S&P 600 list from Wikipedia.",
                                 epilog="Without --write the file is not changed.")
    ap.add_argument("--write", action="store_true", help="write data/sp600_membership.csv")
    args = ap.parse_args(argv)
    tables = pd.read_html(URL, storage_options={"User-Agent": HEADERS["User-Agent"]})
    cur = tables[0]
    rows = []
    for _, r in cur.iterrows():
        t = str(r.get("Symbol", "")).strip().upper().replace(".", "-")
        if not t:
            continue
        cik = str(r.get("CIK", "")).strip()
        rows.append({
            "ticker": t,
            "start_date": "",
            "end_date": "9999-12-31",
            "name": str(r.get("Security", "")).strip(),
            "cik": cik if cik.replace(".0", "").isdigit() else "",
            "sector": str(r.get("GICS Sector", "")).strip(),
            "industry": str(r.get("GICS Sub-Industry", "")).strip(),
        })
    df = pd.DataFrame(rows).drop_duplicates(subset="ticker")
    if not args.write:
        print(f"{len(df)} members, {df.cik.ne('').sum()} with a CIK; dry run, "
              f"{OUT.name} not changed (pass --write to save)")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    save_csv(df, OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(df)} members, {df.cik.ne('').sum()} with a CIK")


if __name__ == "__main__":
    main()
