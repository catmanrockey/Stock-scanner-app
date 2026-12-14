#!/usr/bin/env python3
"""Build an annual facts table from the SEC quarterly data sets (DERA).

`tools/dera_import.py` reads one quarter for one company. This tool reads many
quarters for a list of companies and writes `cache/dera_annual.csv`, which
`tools/facts_sources.py` uses as its last source: only for a company-year that
the Hugging Face extract, companyfacts and the frames cache all miss. That is
the case for a CIK whose `companyfacts` file answers 404.

Why a separate file: the data sets are 4 to 5 GB in total. A quarter is
downloaded, filtered to the wanted CIKs, and dropped, so the disk cost stays
small and the result is one small table that a rebuild can read offline.

Two limits, both measured in reports/dera.md:

* the series starts at 2009 Q2, so a 10-K filed in 2008 is not in any set;
* `num.txt` loses the XBRL context, so one tag can appear once per segment.
  The tool keeps the largest absolute value for the period, which matched the
  company's own facts file on 45 of 57 values (79%). Every value from here is
  therefore marked unverified, and it never replaces a value from another
  source.

Usage:
    python tools/dera_build.py --missing-facts      # CIKs with no facts file
    python tools/dera_build.py --cik 918160 --cik 39911
    python tools/dera_build.py --missing-facts --dry-run
"""
from __future__ import annotations

import argparse
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DERA = CACHE / "dera"
OUT = CACHE / "dera_annual.csv"
BASE = "https://www.sec.gov/files/dera/data/financial-statement-data-sets"
UA = "Stock Scanner research rockeysmith90@gmail.com"
FIRST_QUARTER = (2009, 2)
LAST_QUARTER = (2026, 3)

FORMS = {"10-K", "10-K/A", "10-K405", "10-KT", "20-F", "20-F/A"}
# field: (tags in order of preference, quarters of the period, unit)
# A balance sheet fact has qtrs 0; an income or cash flow fact has qtrs 4.
FIELDS: dict[str, tuple[list[str], str, str]] = {
    "assets": (["Assets"], "0", "USD"),
    "curr_a": (["AssetsCurrent"], "0", "USD"),
    "curr_l": (["LiabilitiesCurrent"], "0", "USD"),
    "liab": (["Liabilities"], "0", "USD"),
    "equity": (["StockholdersEquity",
                "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
               "0", "USD"),
    "cash": (["CashAndCashEquivalentsAtCarryingValue",
              "CashCashEquivalentsAndShortTermInvestments"], "0", "USD"),
    "re_earn": (["RetainedEarningsAccumulatedDeficit"], "0", "USD"),
    "debt": (["LongTermDebtNoncurrent", "LongTermDebt"], "0", "USD"),
    "debt_cur": (["LongTermDebtCurrent", "DebtCurrent"], "0", "USD"),
    "rev": (["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
             "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
            "4", "USD"),
    "cost": (["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"], "4", "USD"),
    "gp": (["GrossProfit"], "4", "USD"),
    "ebit": (["OperatingIncomeLoss"], "4", "USD"),
    "ni": (["NetIncomeLoss", "ProfitLoss"], "4", "USD"),
    "cfo": (["NetCashProvidedByUsedInOperatingActivities"], "4", "USD"),
    "tax": (["IncomeTaxExpenseBenefit"], "4", "USD"),
    "capex": (["PaymentsToAcquirePropertyPlantAndEquipment"], "4", "USD"),
    "bb": (["PaymentsForRepurchaseOfCommonStock"], "4", "USD"),
    "div": (["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"], "4", "USD"),
}
# The cover share count is dated at the cover date, not at the year end, so it
# is read on its own rule: any date inside the filing, the latest one wins.
SHARES = ["EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"]


def quarters(y0: int, q0: int, y1: int, q1: int) -> list[str]:
    out = []
    y, q = y0, q0
    while (y, q) <= (y1, q1):
        out.append(f"{y}q{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return out


def quarter_zip(quarter: str) -> Path | None:
    """The saved ZIP for a quarter, or download it. None when it does not exist."""
    DERA.mkdir(parents=True, exist_ok=True)
    path = DERA / f"{quarter}.zip"
    if path.exists() and zipfile.is_zipfile(path):
        return path
    import requests
    r = requests.get(f"{BASE}/{quarter}.zip", headers={"User-Agent": UA}, timeout=240)
    if r.status_code != 200 or not r.content.startswith(b"PK"):
        print(f"{quarter}: no data set ({r.status_code})", flush=True)
        return None
    path.write_bytes(r.content)
    return path


def pick(num: pd.DataFrame, tags: list[str], qtrs: str, unit: str,
         period: str) -> tuple[float, str] | tuple[None, str]:
    """The consolidated value for one period, or (None, "").

    A tag can appear once per segment for the same date without its context, so
    the largest absolute value is taken and its sign kept. That is a heuristic:
    79% exact against companyfacts, which is why the caller marks every value
    unverified.
    """
    part = num[(num["qtrs"] == qtrs) & (num["ddate"] == period)
               & (num["uom"] == unit) & (num["coreg"].fillna("") == "")]
    if part.empty:
        return None, ""
    for tag in tags:
        hit = part[part["tag"] == tag]
        if hit.empty:
            continue
        vals = pd.to_numeric(hit["value"], errors="coerce").dropna()
        if vals.empty:
            continue
        i = vals.abs().idxmax()
        return float(vals.loc[i]), tag
    return None, ""


def shares_of(num: pd.DataFrame) -> tuple[float | None, str]:
    """The cover share count: the latest date in this filing wins."""
    part = num[(num["tag"].isin(SHARES)) & (num["uom"] == "shares")
               & (num["coreg"].fillna("") == "")]
    if part.empty:
        return None, ""
    part = part.assign(v=pd.to_numeric(part["value"], errors="coerce")).dropna(subset=["v"])
    if part.empty:
        return None, ""
    part = part.sort_values(["ddate", "v"])
    last = part.iloc[-1]
    return float(last["v"]), str(last["tag"])


def one_quarter(quarter: str, wanted: set[int], keep_zip: bool) -> list[dict]:
    path = quarter_zip(quarter)
    if path is None:
        return []
    out: list[dict] = []
    with zipfile.ZipFile(path) as z:
        sub = pd.read_csv(z.open("sub.txt"), sep="\t", dtype=str, low_memory=False)
        sub = sub[sub["form"].isin(FORMS)]
        sub = sub[pd.to_numeric(sub["cik"], errors="coerce").isin(wanted)]
        if sub.empty:
            return []
        num = pd.read_csv(z.open("num.txt"), sep="\t", dtype=str, low_memory=False,
                          usecols=["adsh", "tag", "coreg", "ddate", "qtrs", "uom", "value"])
        for _, row in sub.iterrows():
            mine = num[num["adsh"] == row["adsh"]]
            if mine.empty:
                continue
            period = str(row.get("period"))
            rec = {"cik": int(row["cik"]), "period_end": period,
                   "filed": row.get("filed"), "form": row.get("form"),
                   "name": row.get("name"), "adsh": row["adsh"]}
            for field, (tags, qtrs, unit) in FIELDS.items():
                val, tag = pick(mine, tags, qtrs, unit, period)
                rec[field] = np.nan if val is None else val
                rec[f"{field}_tag"] = tag
            sh, sh_tag = shares_of(mine)
            rec["shares"] = np.nan if sh is None else sh
            rec["shares_tag"] = sh_tag
            out.append(rec)
    if not keep_zip:
        path.unlink(missing_ok=True)
    return out


def missing_ciks() -> list[int]:
    """Member CIKs with no companyfacts file, plus the holding-map replacements."""
    have = {p.name[6:16] for p in CACHE.glob("facts_*.json")}
    ciks: set[int] = set()
    for name in ("sp500_membership.csv", "data/sp400_membership.csv",
                 "data/sp600_membership.csv", "data/sp600_membership_pit.csv"):
        path = ROOT / name
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype=str).fillna("")
        if "cik" not in d.columns:
            continue
        for c in pd.to_numeric(d["cik"], errors="coerce").dropna():
            if f"{int(c):010d}" not in have:
                ciks.add(int(c))
    return sorted(ciks)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cik", type=int, action="append", default=[])
    ap.add_argument("--missing-facts", action="store_true",
                    help="every member CIK that has no cache/facts_*.json")
    ap.add_argument("--years", nargs=2, type=int, default=(2010, 2026),
                    help="first and last filing year to read")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", default="",
                    help="write here instead of cache/dera_annual.csv (for a test)")
    ap.add_argument("--keep-zip", action="store_true",
                    help="keep each quarter ZIP in cache/dera (about 4 GB in total)")
    args = ap.parse_args()

    wanted = set(args.cik)
    if args.missing_facts:
        wanted |= set(missing_ciks())
    if not wanted:
        print("nothing to do: give --cik or --missing-facts")
        return 1
    qs = quarters(args.years[0], 1, args.years[1], 4)
    print(f"{len(wanted)} CIKs, {len(qs)} quarters ({qs[0]} to {qs[-1]})", flush=True)
    if args.dry_run:
        print("dry run: no download")
        return 0

    rows: list[dict] = []
    for i, q in enumerate(qs, 1):
        got = one_quarter(q, wanted, args.keep_zip)
        rows += got
        if got or i % 10 == 0:
            print(f"{q}: {len(got)} annual reports, {len(rows)} rows so far", flush=True)
        time.sleep(0.15)                  # SEC asks for 10 requests a second at most
    if not rows:
        print("no annual report found for these CIKs")
        return 1
    d = pd.DataFrame(rows)
    # One row per company-year: the last filing on or before the cut wins, which
    # is the same rule the other sources use. An amended 10-K replaces the first.
    d = d.sort_values(["cik", "period_end", "filed"])
    d = d.drop_duplicates(["cik", "period_end"], keep="last")
    # The data sets write a date as 20120930. A CSV of that number reads back as
    # an integer, and `to_datetime` on an integer reads it as seconds, so every
    # date became 1970 and no row ever paired with a year. Write ISO dates.
    for col in ("period_end", "filed"):
        d[col] = pd.to_datetime(d[col].astype(str), format="%Y%m%d", errors="coerce")
        d[col] = d[col].dt.date.astype(str)
    d = d.dropna(subset=["period_end", "filed"])
    out = Path(args.out) if args.out else OUT
    # A run over a short year range would otherwise replace the full table with
    # a smaller one. Keep the rows the new run does not cover, and let the new
    # row win where both have the same company-year.
    if out.exists() and not args.out:
        try:
            old = pd.read_csv(out, dtype={"period_end": str, "filed": str})
            if len(d) < len(old):
                found = len(d)
                both = pd.concat([old, d], ignore_index=True)
                d = (both.drop_duplicates(["cik", "period_end"], keep="last")
                     .sort_values(["cik", "period_end"]))
                print(f"this run found {found:,} rows against {len(old):,} saved; "
                      f"kept both: {len(d):,} rows", flush=True)
        except (OSError, ValueError, KeyError) as exc:
            print(f"saved table not read for the merge ({type(exc).__name__})", flush=True)
    d.to_csv(out, index=False)
    print(f"wrote {out}: {len(d)} company-years, "
          f"{d['cik'].nunique()} CIKs, {d['period_end'].min()} to {d['period_end'].max()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
