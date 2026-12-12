#!/usr/bin/env python3
"""Download SEC insider transactions and keep a small monthly summary.

The SEC publishes one ZIP per calendar quarter with every Form 3, 4 and 5
filed. Each ZIP is about 14 MB and holds millions of rows, so we keep only
what the scanner needs: per stock and per month, the dollars bought and sold
in the open market (codes P and S), and how many different insiders took part.

The raw ZIP is deleted after each quarter. The summary lands in
data/insider_monthly.csv.gz, which is small enough to keep in the repo.

Usage:
    python3 tools/fetch_insider.py            # 2010 to now
    python3 tools/fetch_insider.py 2015       # only quarters from 2015
"""
import io
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "insider_monthly.csv.gz"
BASES = [
    "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/",
    "https://sec.gov/files/datastandardsinnovation/data/insider-transactions-data-sets/",
]
AGENT = "stock-scanner research rockeysmith90@gmail.com"
COLS = ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES",
        "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD"]


def quarters(start: int):
    for y in range(start, 2027):
        for q in range(1, 5):
            if y == 2026 and q > 3:
                return
            yield y, q


def one_quarter(y: int, q: int) -> pd.DataFrame | None:
    raw = None
    for base in BASES:
        req = urllib.request.Request(f"{base}{y}q{q}_form345.zip",
                                     headers={"User-Agent": AGENT})
        try:
            raw = urllib.request.urlopen(req, timeout=180).read()
            break
        except Exception as exc:
            last = getattr(exc, "code", type(exc).__name__)
    if raw is None:
        print(f"skip {y}q{q}: {last}", flush=True)
        return None
    zf = zipfile.ZipFile(io.BytesIO(raw))
    sub = pd.read_csv(zf.open("SUBMISSION.tsv"), sep="\t", dtype=str,
                      usecols=["ACCESSION_NUMBER", "ISSUERTRADINGSYMBOL", "ISSUERCIK"],
                      on_bad_lines="skip")
    tr = pd.read_csv(zf.open("NONDERIV_TRANS.tsv"), sep="\t", dtype=str,
                     usecols=COLS, on_bad_lines="skip")
    own = pd.read_csv(zf.open("REPORTINGOWNER.tsv"), sep="\t", dtype=str,
                      usecols=["ACCESSION_NUMBER", "RPTOWNERCIK"], on_bad_lines="skip")
    tr = tr[tr["TRANS_CODE"].isin(["P", "S"])]
    if tr.empty:
        return None
    tr = tr.merge(sub, on="ACCESSION_NUMBER", how="inner")
    tr = tr.merge(own.drop_duplicates("ACCESSION_NUMBER"), on="ACCESSION_NUMBER", how="left")
    tr["TRANS_SHARES"] = pd.to_numeric(tr["TRANS_SHARES"], errors="coerce")
    tr["TRANS_PRICEPERSHARE"] = pd.to_numeric(tr["TRANS_PRICEPERSHARE"], errors="coerce")
    tr["dollars"] = tr["TRANS_SHARES"] * tr["TRANS_PRICEPERSHARE"]
    tr["date"] = pd.to_datetime(tr["TRANS_DATE"], format="%d-%b-%Y", errors="coerce")
    tr = tr.dropna(subset=["date", "dollars"])
    # Guard against malformed filings: a single insider trade above two billion
    # dollars, or an absurd price, is a data error, not a trade.
    tr = tr[(tr["dollars"] > 1) & (tr["dollars"] < 2e9)]
    tr = tr[(tr["TRANS_PRICEPERSHARE"] > 0.01) & (tr["TRANS_PRICEPERSHARE"] < 1e4)
            & (tr["TRANS_SHARES"] > 0) & (tr["TRANS_SHARES"] < 1e9)]
    tr["month"] = tr["date"].dt.strftime("%Y-%m")
    # A few filings carry a mistyped date far in the future. Drop them.
    tr = tr[tr["date"] <= pd.Timestamp.today()]
    tr["ticker"] = tr["ISSUERTRADINGSYMBOL"].fillna("").str.upper().str.replace(".", "-", regex=False)
    tr = tr[(tr["ticker"] != "") & (tr["ticker"] != "NONE")]
    buys = tr[tr["TRANS_CODE"] == "P"].groupby(["ticker", "month"]).agg(
        buy_dollars=("dollars", "sum"), n_buyers=("RPTOWNERCIK", "nunique"))
    sells = tr[tr["TRANS_CODE"] == "S"].groupby(["ticker", "month"]).agg(
        sell_dollars=("dollars", "sum"), n_sellers=("RPTOWNERCIK", "nunique"))
    cik = tr.groupby(["ticker", "month"])["ISSUERCIK"].first().rename("cik")
    out = buys.join(sells, how="outer").join(cik, how="outer").fillna(0).reset_index()
    return out


def main() -> None:
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 2010
    marker = ROOT / "data" / "insider_done.txt"
    done = set(marker.read_text().split()) if marker.exists() else set()
    parts = []
    if OUT.exists():
        parts.append(pd.read_csv(OUT))
    for y, q in quarters(start):
        if f"{y}q{q}" in done:
            continue
        d = one_quarter(y, q)
        if d is None or d.empty:
            # Not published yet, or the download failed. Do not mark it done:
            # a marker written here makes the hole permanent.
            print(f"{y}q{q}: no data yet, will retry next run", flush=True)
            time.sleep(0.3)
            continue
        parts.append(d)
        print(f"{y}q{q}: {len(d)} rows", flush=True)
        marker.parent.mkdir(parents=True, exist_ok=True)
        with marker.open("a") as fh:
            fh.write(f"{y}q{q}\n")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        if parts:
            allrows = pd.concat(parts, ignore_index=True).drop_duplicates(["ticker", "month"], keep="last")
            allrows.sort_values(["ticker", "month"]).to_csv(OUT, index=False, compression="gzip")
        time.sleep(0.3)
    total = pd.read_csv(OUT)
    print(f"saved {len(total)} rows, {total.ticker.nunique()} tickers, "
          f"{total.month.min()} to {total.month.max()}", flush=True)


if __name__ == "__main__":
    main()
