#!/usr/bin/env python3
"""Fill a blank in data/wide_screen.csv from the SEC companyfacts file.

The wide screen is built from the SEC XBRL frames endpoint. That endpoint groups
filers by calendar period, so a company is missing from it when its fiscal year
end sits outside the period, or when it files a tag the frames pass does not ask
for. The companyfacts file holds every tag a filer ever reported, one file a
company.

This tool reads the screen, finds the rows with a gap in a field the screen
shows, asks companyfacts for each one, and keeps the annual value it finds. It
never overwrites a value the screen already has.

Rules, the same as the build:
    A duration value (revenue, net income, operating cash flow) is the latest
    annual figure whose own year ends in CY2025, filed on a 10-K, 20-F or 40-F.
    A balance (assets, liabilities, equity) is the value whose own end date is
    within 45 days of that year end.
    A share count is a dei fact, matched within 200 days of the year end,
    because it is dated at the filing cover.
    A bank's interest income is not revenue, so it is never used as revenue.

Output: data/wide_facts_extra.csv, one row a value (ticker, cik, field, value,
end, tag, taxonomy, form). It is small and stays in git, so a later build of the
screen reads it with no network.

Usage:
    python3 tools/facts_fallback.py --plan           # how many CIKs are left
    python3 tools/facts_fallback.py --limit 600      # fetch the next 600 CIKs
    python3 tools/facts_fallback.py --report         # what the file holds
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCREEN = ROOT / "data" / "wide_screen.csv"
OUT = ROOT / "data" / "wide_facts_extra.csv"
RAW = Path("/tmp/wide_facts")
YEAR = "2025"
MATCH_DAYS, SHARE_DAYS = 45, 200
FIELDS = ["revenue", "ni", "ocf", "assets", "liab", "equity", "shares"]

# Each list is read in order: the first tag that holds a value for the company
# wins. Only total figures are here, never a part of a total.
TAGS = {
    "us-gaap": {
        "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                    "RevenueFromContractWithCustomerIncludingAssessedTax",
                    "SalesRevenueNet", "SalesRevenueGoodsNet",
                    "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue"],
        "ni": ["NetIncomeLoss", "ProfitLoss"],
        "ocf": ["NetCashProvidedByUsedInOperatingActivities",
                "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
        "assets": ["Assets"],
        "liab": ["Liabilities"],
        "equity": ["StockholdersEquity",
                   "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    },
    "ifrs-full": {
        "revenue": ["Revenue", "RevenueFromContractsWithCustomers"],
        "ni": ["ProfitLoss", "ProfitLossAttributableToOwnersOfParent"],
        "ocf": ["CashFlowsFromUsedInOperatingActivities"],
        "assets": ["Assets"],
        "liab": ["Liabilities"],
        "equity": ["Equity", "EquityAttributableToOwnersOfParent"],
    },
}
SHARES = {"dei": ["EntityCommonStockSharesOutstanding"]}
FORMS = ("10-K", "20-F", "40-F")
HEADERS = {"User-Agent": "stock research tool contact@example.com",
           "Accept-Encoding": "gzip"}


def screen() -> pd.DataFrame:
    return pd.read_csv(SCREEN, dtype={"ticker": str}, low_memory=False,
                       keep_default_na=False, na_values=[""])


def wanted(d: pd.DataFrame) -> pd.DataFrame:
    """The rows with a gap the companyfacts file could fill."""
    # The saved screen exposes derived fields as well as the raw ones. A
    # company with revenue and shares but no net income has blank net_margin
    # and accruals, so test those columns too instead of skipping the company.
    cols = ("revenue", "ni", "ocf", "assets", "equity", "shares",
            "net_margin", "roe", "accruals", "liab_equity")
    gap = d[[c for c in cols if c in d]].isna().any(axis=1)
    out = d[gap & d["cik"].notna() & d["ticker"].notna()].copy()
    out["cik"] = out["cik"].astype(int)
    out["ticker"] = out["ticker"].astype(str).str.upper()
    return out


def done() -> set[str]:
    """{(ticker, field)} already in the output file."""
    if not OUT.exists():
        return set()
    old = pd.read_csv(OUT, dtype={"ticker": str}, keep_default_na=False, na_values=[""])
    return set(zip(old["ticker"].str.upper(), old["field"]))


def asked(cik: int) -> bool:
    """True when this company has already been requested, so a run moves forward."""
    return (RAW / f"{cik}.json.gz").exists() or (RAW / f"{cik}.missing").exists()


def fetch(cik: int) -> dict | None:
    """The companyfacts JSON for one CIK, gzip on disk so a rerun reads it."""
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f"{cik}.json.gz"
    if path.exists():
        try:
            with gzip.open(path, "rt") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            path.unlink()
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
            with gzip.open(path, "wb") as fh:
                fh.write(raw)
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                (RAW / f"{cik}.missing").touch()
                return None
            time.sleep(1 + attempt * 2)
        except Exception:
            time.sleep(1 + attempt * 2)
    return None


def annual(unit_rows: list[dict]) -> dict[str, dict]:
    """{end date: row} for the annual filings of one tag, newest last."""
    out = {}
    for row in unit_rows:
        if row.get("form") not in FORMS or not row.get("end"):
            continue
        start, end = row.get("start"), row.get("end")
        if end[:4] != YEAR:
            continue
        if start:                       # a duration needs about a year
            days = (pd.Timestamp(end) - pd.Timestamp(start)).days
            if not 300 <= days <= 400:
                continue
        out[str(end)] = row
    return out


def nearest(unit_rows: list[dict], target: str, days: int) -> dict | None:
    if not target:
        return None
    try:
        want = pd.Timestamp(target)
    except (TypeError, ValueError):
        return None
    best, best_gap = None, None
    for row in unit_rows:
        if not row.get("end") or row.get("form") not in FORMS or "val" not in row:
            continue
        try:
            gap = abs((pd.Timestamp(row["end"]) - want).days)
        except (TypeError, ValueError):
            continue
        if best_gap is None or gap < best_gap:
            best, best_gap = row, gap
    return best if best is not None and best_gap <= days else None


def extract(d: dict) -> dict[str, tuple[float, str, str, str]]:
    """{field: (value, end, tag, form)} that this company facts file holds."""
    facts = d.get("facts", {})
    found: dict[str, tuple[float, str, str, str]] = {}
    anchor = ""
    for field in ("revenue", "ni", "ocf"):
        for ns, table in TAGS.items():
            for tag in table[field]:
                got = facts.get(ns, {}).get(tag)
                if not got:
                    continue
                for unit_rows in got.get("units", {}).values():
                    rows = annual(unit_rows)
                    if not rows:
                        continue
                    end = max(rows)
                    row = rows[end]
                    found[field] = (float(row["val"]), end, tag, row.get("form", ""))
                    anchor = anchor or end
                    break
                if field in found:
                    break
            if field in found:
                break
    for field in ("assets", "liab", "equity"):
        for ns, table in TAGS.items():
            for tag in table[field]:
                got = facts.get(ns, {}).get(tag)
                if not got:
                    continue
                for unit_rows in got.get("units", {}).values():
                    row = nearest(unit_rows, anchor, MATCH_DAYS)
                    if row is not None:
                        found[field] = (float(row["val"]), str(row["end"]), tag,
                                        row.get("form", ""))
                        break
                if field in found:
                    break
            if field in found:
                break
    for ns, tags in SHARES.items():
        for tag in tags:
            got = facts.get(ns, {}).get(tag)
            if not got:
                continue
            for unit_rows in got.get("units", {}).values():
                row = nearest(unit_rows, anchor, SHARE_DAYS)
                if row is not None:
                    found["shares"] = (float(row["val"]), str(row["end"]), tag,
                                       row.get("form", ""))
                    break
            if "shares" in found:
                break
    return found


def run(limit: int) -> int:
    d = wanted(screen())
    have = done()
    todo = [r for _, r in d.iterrows()
            if any((r["ticker"].upper(), f) not in have for f in FIELDS)]
    # One row a ticker: two share classes share a CIK and a facts file.
    seen: dict[int, dict] = {}
    for r in todo:
        seen.setdefault(int(r["cik"]), r)
    queue = [(cik, r) for cik, r in seen.items() if not asked(cik)][:limit]
    print(f"{len(d):,} rows have a gap, {len(seen):,} companies to ask, "
          f"{len(queue):,} this run", flush=True)
    rows, hits = [], 0
    for i, (cik, r) in enumerate(queue, 1):
        data = fetch(cik)
        if data is not None:
            found = extract(data)
            for field, (value, end, tag, form) in found.items():
                rows.append({"ticker": r["ticker"].upper(), "cik": cik, "field": field,
                             "value": value, "end": end, "tag": tag, "form": form})
            hits += 1 if found else 0
        if i % 100 == 0:
            print(f"  {i} of {len(queue)} asked, {hits} with a value, "
                  f"{time.time():.0f}", flush=True)
            save(rows)
    save(rows)
    print(f"done: {len(queue)} asked, {hits} saved something, {len(rows)} values",
          flush=True)
    return 0


def save(new: list[dict]) -> None:
    if not new:
        return
    fresh = pd.DataFrame(new).drop_duplicates(["ticker", "field"], keep="last")
    if OUT.exists():
        old = pd.read_csv(OUT, dtype={"ticker": str}, keep_default_na=False, na_values=[""])
        fresh = pd.concat([old, fresh]).drop_duplicates(["ticker", "field"], keep="last")
    fresh = fresh.sort_values(["ticker", "field"])
    fresh.to_csv(OUT, index=False)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(fresh):,} values", flush=True)


def report() -> int:
    if not OUT.exists():
        print("no values yet")
        return 1
    d = pd.read_csv(OUT, dtype={"ticker": str}, keep_default_na=False, na_values=[""])
    print(f"{len(d):,} values for {d['ticker'].nunique():,} tickers")
    print(d["field"].value_counts().to_string())
    print(d["tag"].value_counts().head(15).to_string())
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=500, help="companies to ask this run")
    ap.add_argument("--plan", action="store_true", help="count what is left, no network")
    ap.add_argument("--report", action="store_true", help="describe the saved values")
    args = ap.parse_args()
    if args.report:
        return report()
    if args.plan:
        d = wanted(screen())
        have = done()
        left = {int(r["cik"]) for _, r in d.iterrows()
                if not asked(int(r["cik"]))
                and any((r["ticker"].upper(), f) not in have for f in FIELDS)}
        print(f"{len(d):,} rows have a gap in {len(FIELDS)} fields; "
              f"{len(left):,} companies are not asked yet")
        return 0
    return run(args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
