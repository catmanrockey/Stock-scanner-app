#!/usr/bin/env python3
"""Read one company-year from the SEC financial statement data sets (DERA).

The SEC publishes a ZIP for every quarter since 2009 Q2 holding every XBRL
filing submitted that quarter: `sub.txt` lists the submissions, `num.txt` holds
every tagged number. It is public domain, needs no account, and it covers filers
whose `companyfacts` file is missing, because it keeps the filings themselves.

    python tools/dera_import.py --quarter 2011q1 --cik 31235

A filing lands in the quarter it was *submitted*, so a December year end with a
10-K filed in February is in the next year's Q1. The tool picks the 10-K inside
the quarter you name and prints the annual values with the filing date.

Tags used, in order, so a company that reports one of the common variants is
still read: Assets, Revenues (Revenues / RevenueFromContractWithCustomerExcludingAssessedTax
/ SalesRevenueNet), NetIncomeLoss, and CommonStockSharesOutstanding.
"""
import argparse
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache" / "dera"
BASE = "https://www.sec.gov/files/dera/data/financial-statement-data-sets"
UA = "Stock Scanner research rockeysmith90@gmail.com"

ASSETS = ["Assets"]
REV = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
       "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"]
NI = ["NetIncomeLoss", "ProfitLoss"]
SHARES = ["CommonStockSharesOutstanding", "EntityCommonStockSharesOutstanding"]


def quarter_zip(quarter: str) -> Path:
    """The saved ZIP for a quarter, or download it. 2009q2 is the first one."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{quarter}.zip"
    if path.exists() and zipfile.is_zipfile(path):
        return path
    import requests
    url = f"{BASE}/{quarter}.zip"
    print(f"downloading {url}", flush=True)
    r = requests.get(url, headers={"User-Agent": UA}, timeout=240)
    if r.status_code != 200 or not r.content.startswith(b"PK"):
        raise SystemExit(f"{quarter}: no data set at that address ({r.status_code}, "
                         f"{len(r.content)} bytes). The first quarter is 2009q2.")
    path.write_bytes(r.content)
    time.sleep(0.2)
    return path


def read_quarter(quarter: str) -> tuple[pd.DataFrame, zipfile.ZipFile]:
    z = zipfile.ZipFile(quarter_zip(quarter))
    sub = pd.read_csv(z.open("sub.txt"), sep="\t", dtype=str, low_memory=False)
    return sub, z


def annual_values(quarter: str, cik: int, fy: int | None = None) -> dict:
    sub, z = read_quarter(quarter)
    rows = sub[(sub["cik"] == str(cik)) & sub["form"].isin(["10-K", "10-K/A"])]
    if fy:
        rows = rows[rows["fy"] == str(fy)]
    if rows.empty:
        return {"cik": cik, "quarter": quarter, "found": False}
    row = rows.sort_values("filed").iloc[-1]
    adsh = row["adsh"]
    num = pd.read_csv(z.open("num.txt"), sep="\t", dtype=str, low_memory=False,
                      usecols=["adsh", "tag", "coreg", "ddate", "qtrs", "uom", "value"])
    num = num[num["adsh"] == adsh]
    period = str(row["period"])

    def pick(tags: list[str], qtrs: str, uom: str | None = None) -> tuple[float | None, str]:
        """The consolidated value for this period, not a segment or a prior year.

        num.txt holds every context: the same tag appears for the year end, for
        the year before, for each segment, and in several units. Apple's FY2011
        total assets read as 3.8 bn until the date, the unit and the empty
        co-registrant column were all required.
        """
        part = num[num["tag"].isin(tags) & (num["qtrs"] == qtrs)
                   & (num["ddate"] == period) & (num["coreg"].fillna("") == "")]
        if uom:
            part = part[part["uom"] == uom]
        if part.empty:
            return None, ""
        for tag in tags:  # keep the tag order: the first name wins
            hit = part[part["tag"] == tag].copy()
            if hit.empty:
                continue
            hit["v"] = pd.to_numeric(hit["value"], errors="coerce")
            hit = hit[hit["v"].notna()]
            if hit.empty:
                continue
            # The data set loses the context, so one tag can appear once per
            # segment: Apple's FY2011 "Assets" appears eight times for the same
            # date, from 0.8 bn to 116.4 bn. The consolidated total is the
            # largest figure of the group, so take the one with the largest
            # absolute value and keep its sign.
            best = hit.loc[hit["v"].abs().idxmax()]
            return float(best["v"]), tag
        return None, ""

    def pick_shares() -> tuple[float | None, str]:
        """A cover share count is dated near the cover, not at the period end.

        It therefore cannot use the exact-period rule in `pick`; take the first
        listed tag with a numeric share row and keep that filing's latest date.
        """
        part = num[num["tag"].isin(SHARES) & (num["qtrs"] == "0")
                   & (num["uom"] == "shares") & (num["coreg"].fillna("") == "")]
        if part.empty:
            return None, ""
        for tag in SHARES:
            hit = part[part["tag"] == tag].copy()
            if hit.empty:
                continue
            hit["v"] = pd.to_numeric(hit["value"], errors="coerce")
            hit = hit[hit["v"].notna()]
            if hit.empty:
                continue
            hit = hit.sort_values(["ddate", "v"])
            best = hit.iloc[-1]
            return float(best["v"]), tag
        return None, ""

    assets, a_tag = pick(ASSETS, "0", "USD")
    rev, r_tag = pick(REV, "4", "USD")
    ni, n_tag = pick(NI, "4", "USD")
    shares, s_tag = pick_shares()
    return {
        "cik": cik, "quarter": quarter, "found": True,
        "name": row.get("name", ""), "form": row.get("form", ""),
        "period": row.get("period", ""), "fy": row.get("fy", ""),
        "filed": row.get("filed", ""), "adsh": adsh,
        "assets": assets, "assets_tag": a_tag,
        "rev": rev, "rev_tag": r_tag,
        "ni": ni, "ni_tag": n_tag,
        "shares": shares, "shares_tag": s_tag,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quarter", required=True, help="for example 2011q1")
    ap.add_argument("--cik", type=int, required=True)
    ap.add_argument("--fy", type=int, default=0)
    args = ap.parse_args()
    v = annual_values(args.quarter, args.cik, args.fy or None)
    if not v["found"]:
        print(f"CIK {v['cik']}: no 10-K in {v['quarter']}")
        return 1
    print(f"{v['name']} (CIK {v['cik']}), {v['form']} for period {v['period']}, "
          f"filed {v['filed']}")
    for k, tag in (("assets", "assets_tag"), ("rev", "rev_tag"),
                   ("ni", "ni_tag"), ("shares", "shares_tag")):
        val = v[k]
        text = f"{val:,.0f}" if val is not None else "not tagged"
        print(f"  {k:7s} {text:>20s}  {v[tag]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
