#!/usr/bin/env python3
"""Fill delisted member prices from a free survivorship-free S&P 500 archive.

Source: github.com/Johnbrick123/sp500-data, release snapshot. The prices file
holds every S&P 500 member that the archive could find, back to 1968, with the
split history checked against known corporate actions.

Two traps this tool handles:
  * a ticker is clipped to the membership spell, so data from a later company
    that reused the symbol can never enter the row;
  * a series must start near the member start and hold at least 250 rows inside
    the spell, or it is skipped.

Usage:
    python3 tools/fetch_sp500data.py /path/to/prices.parquet
    python3 tools/fetch_sp500data.py https://github.com/.../prices.parquet
"""
import argparse
import io
from pathlib import Path

import pandas as pd
import requests

from source_inventory import save_csv  # writes through .part, then renames

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
MIN_ROWS = 250


def have(ticker: str) -> bool:
    return (CACHE / f"daily_{ticker}.csv").exists() or (CACHE / f"tiingo2_{ticker}.csv").exists()


def load(path_or_url: str) -> pd.DataFrame:
    if path_or_url.startswith("http"):
        r = requests.get(path_or_url, timeout=300)
        r.raise_for_status()
        return pd.read_parquet(io.BytesIO(r.content),
                               columns=["date", "ticker", "close", "adj_close"])
    return pd.read_parquet(path_or_url, columns=["date", "ticker", "close", "adj_close"])


def main(argv: list[str] | None = None) -> None:
    # argparse, so `--help` prints the usage instead of trying to read a parquet
    # file named "--help".
    ap = argparse.ArgumentParser(
        description="Write a price file for each delisted S&P 500 member from a "
                    "saved sp500-data parquet file.")
    ap.add_argument("prices", help="path to the saved parquet file")
    args = ap.parse_args(argv)
    prices = load(args.prices)

    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m = m[m["end_date"].str.slice(0, 4).astype(int) < 2100].copy()
    m["start"] = pd.to_datetime(m["start_date"], errors="coerce")
    m["end"] = pd.to_datetime(m["end_date"], errors="coerce")
    m["ticker"] = m["ticker"].str.upper()

    saved = skipped = 0
    for _, row in m.dropna(subset=["start", "end"]).iterrows():
        t = row["ticker"]
        if have(t):
            continue
        g = prices[prices["ticker"] == t]
        if g.empty:
            skipped += 1
            continue
        # Clip to the membership spell: this kills reused symbols and keeps the
        # rows the panel can actually use.
        lo, hi = row["start"] - pd.Timedelta(days=10), row["end"] + pd.Timedelta(days=20)
        g = g[(g["date"] >= lo) & (g["date"] <= hi)].sort_values("date")
        if len(g) < MIN_ROWS:
            skipped += 1
            continue
        if g["date"].iloc[0] > row["start"] + pd.Timedelta(days=60):
            skipped += 1
            continue
        out = pd.DataFrame({
            "date": g["date"].dt.strftime("%Y-%m-%d"),
            "close": g["close"],
            "adjClose": g["adj_close"].where(g["adj_close"].notna(), g["close"]),
        }).dropna().drop_duplicates(subset="date")
        if len(out) < MIN_ROWS:
            skipped += 1
            continue
        save_csv(out, CACHE / f"daily_{t}.csv", index=False)
        saved += 1
        print(f"{t:6s} saved {len(out)} days, {out.date.iloc[0]} to {out.date.iloc[-1]}", flush=True)

    print(f"\n{saved} saved, {skipped} skipped")


if __name__ == "__main__":
    main()
