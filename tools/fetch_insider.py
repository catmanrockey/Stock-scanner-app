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
    python3 tools/fetch_insider.py --clean    # clean the saved file, no download

The saved summary has two rules a new quarter obeys and --clean applies to the
file already on disk: an issuer symbol must be ticker-shaped, and one month
total above $5B for one insider row is a parse error, not a trade.
"""
import io
import os
import re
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
# A ticker is letters, digits, and at most one class suffix: BRK-B, BF-B.
# Anything else (a quote, a bracket, "$AVISTA2", a company name) can never join
# to a price file, so it is not a stock the scanner can use.
TICKER = re.compile(r"^[A-Z][A-Z0-9]{0,5}([.\-][A-Z])?$")
# One insider, one month. A total above this is a share count multiplied by the
# wrong unit, not money that changed hands (NGBL 2016-09 read $50.6B).
MAX_INSIDER_DOLLARS = 5e9


def clean_symbol(series: pd.Series) -> pd.Series:
    """Keep a ticker-shaped issuer symbol. An empty string marks one to drop."""
    s = (series.fillna("").astype(str).str.upper()
         .str.replace(".", "-", regex=False).str.strip()
         .str.strip("\"'()[]$ ").str.replace(" ", "", regex=False))
    return s.where(s.str.match(TICKER), "")


def guard_totals(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Replace an impossible month total with an empty cell. Return the count."""
    moved = 0
    for col in ("buy_dollars", "sell_dollars"):
        if col in df.columns:
            over = pd.to_numeric(df[col], errors="coerce") > MAX_INSIDER_DOLLARS
            moved += int(over.sum())
            if over.any():
                df.loc[over, col] = float("nan")
    return df, moved


def clean_saved(path: Path = OUT) -> int:
    """Apply the symbol rule and the dollar guard to the saved summary.

    A full download is 66 quarterly ZIPs, so the file on disk is cleaned with
    the same two rules a new run uses. The write is atomic, so a kill cannot
    leave a half file that the next run would treat as real months.
    """
    df = pd.read_csv(path)
    before, tickers = len(df), df["ticker"].nunique()
    df["ticker"] = clean_symbol(df["ticker"])
    # "NONE" is ticker-shaped but is the SEC's word for a missing symbol, so a
    # new run drops it as well.
    drops = int(((df["ticker"] == "") | (df["ticker"] == "NONE")).sum())
    df = df[(df["ticker"] != "") & (df["ticker"] != "NONE")]
    # Two spellings of one symbol ("AAVL" and AAVL) become one ticker, so the
    # rows have to become one row: same company, same month. The dollar totals
    # and the buyer and seller counts add up; the CIK is the same on both.
    money = [c for c in ("buy_dollars", "n_buyers", "sell_dollars", "n_sellers") if c in df.columns]
    dups = int(df.duplicated(["ticker", "month"]).sum())
    if dups:
        agg = {c: "sum" for c in money}
        if "cik" in df.columns:
            agg["cik"] = "first"
        df = df.groupby(["ticker", "month"], as_index=False).agg(agg)
    df, moved = guard_totals(df)
    tmp = path.with_name(path.name + ".part")
    df.sort_values(["ticker", "month"]).to_csv(tmp, index=False, compression="gzip")
    os.replace(tmp, path)
    print(f"{before:,} rows and {tickers:,} tickers before; {len(df):,} rows and "
          f"{df['ticker'].nunique():,} tickers after. {drops:,} rows dropped for a "
          f"symbol that is not a ticker (or is NONE), {moved:,} month totals above "
          f"${MAX_INSIDER_DOLLARS / 1e9:.0f}B set empty, {dups:,} rows merged into a "
          "ticker and month that already had a row.")
    return 0



def quarters(start: int):
    """Completed calendar quarters from `start` through the latest one."""
    today = pd.Timestamp.today()
    last_year = int(today.year)
    last_q = (int(today.month) - 1) // 3
    if last_q == 0:
        last_year -= 1
        last_q = 4
    for y in range(start, last_year + 1):
        for q in range(1, 5):
            if y == last_year and q > last_q:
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
    tr["ticker"] = clean_symbol(tr["ISSUERTRADINGSYMBOL"])
    bad_symbol = int((tr["ticker"] == "").sum())
    tr = tr[(tr["ticker"] != "") & (tr["ticker"] != "NONE")]
    buys = tr[tr["TRANS_CODE"] == "P"].groupby(["ticker", "month"]).agg(
        buy_dollars=("dollars", "sum"), n_buyers=("RPTOWNERCIK", "nunique"))
    sells = tr[tr["TRANS_CODE"] == "S"].groupby(["ticker", "month"]).agg(
        sell_dollars=("dollars", "sum"), n_sellers=("RPTOWNERCIK", "nunique"))
    cik = tr.groupby(["ticker", "month"])["ISSUERCIK"].first().rename("cik")
    out = buys.join(sells, how="outer").join(cik, how="outer").fillna(0).reset_index()
    if bad_symbol:
        print(f"  {y}q{q}: {bad_symbol} trades dropped for a symbol that is not a "
              f"ticker", flush=True)
    return guard_totals(out)[0]


def main() -> None:
    if "--clean" in sys.argv[1:]:
        sys.exit(clean_saved())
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
        # Not published yet, a failed download, or a broken zip: do not mark it
        # done, or the hole becomes permanent.
        if d is None or len(d) < 100:
            print(f"{y}q{q}: no usable data yet, will retry next run", flush=True)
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
            allrows, moved = guard_totals(allrows)
            if moved:
                print(f"  {moved} month totals above ${MAX_INSIDER_DOLLARS / 1e9:.0f}B "
                      f"set empty", flush=True)
            tmp = OUT.with_name(OUT.name + ".part")
            allrows.sort_values(["ticker", "month"]).to_csv(tmp, index=False, compression="gzip")
            os.replace(tmp, OUT)
        time.sleep(0.3)
    if not OUT.exists():
        print("no insider report saved", flush=True)
        return
    total = pd.read_csv(OUT)
    print(f"saved {len(total)} rows, {total.ticker.nunique()} tickers, "
          f"{total.month.min()} to {total.month.max()}", flush=True)


if __name__ == "__main__":
    main()
