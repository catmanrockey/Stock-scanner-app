#!/usr/bin/env python3
"""Replace the approximate S&P 500 start dates with dated ones.

`sp500_membership.csv` was built from pages of each era, and a name that joined
before 2000 usually carries 2000-01-01 as its start. That is why the data check
finds 495 to 525 members a July instead of 500 to 505.

The free archive `github.com/Johnbrick123/sp500-data` holds a point-in-time
member list since 1970 and spells per ticker. This tool matches each of our rows
to a spell with the same ticker and the same end date, and takes the archive's
start date. A row with no close match is left alone, and the CIK is never
touched. The old file is kept as data/sp500_membership_before_snapshot.csv.

Usage:
    python3 tools/membership_from_snapshot.py --dry-run
    python3 tools/membership_from_snapshot.py
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("SP500DATA_DIR", "/tmp/sp500data"))
MEMBERSHIP = ROOT / "sp500_membership.csv"
BACKUP = ROOT / "data" / "sp500_membership_before_snapshot.csv"
REPORT = ROOT / "reports" / "membership_dates.md"
# An end date this far from the archive's is a different spell, not the same one
# with a paperwork lag.
MATCH_DAYS = 31


def intervals() -> pd.DataFrame:
    d = pd.read_parquet(SRC / "membership_intervals.parquet")
    d["ticker"] = d["ticker"].astype(str).str.upper().str.split("-").str[0]
    d["start"] = pd.to_datetime(d["start"])
    d["end"] = pd.to_datetime(d["end"]).fillna(pd.Timestamp("9999-12-31"))
    return d


def merge(m: pd.DataFrame, iv: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = []
    for i, r in m.iterrows():
        t = str(r["ticker"]).upper()
        if not t:
            continue
        s = pd.Timestamp(r["start_date"])
        e = pd.Timestamp(r["end_date"])
        cand = iv[(iv["ticker"] == t) & ((iv["end"] - e).abs().dt.days <= MATCH_DAYS)]
        if cand.empty:
            continue
        # The closest end wins when a ticker had several spells.
        pick = cand.iloc[((cand["end"] - e).abs().dt.days).argsort().iloc[:1]].iloc[0]
        new_start = pick["start"]
        if s != new_start:
            rows.append({"ticker": t, "old_start": s.date().isoformat(),
                         "new_start": new_start.date().isoformat(),
                         "end": e.date().isoformat(),
                         "days_moved": (new_start - s).days})
            m.at[i, "start_date"] = new_start.date().isoformat()
    return m, pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="count the changes, do not write")
    args = ap.parse_args()
    iv = intervals()
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    before = m.copy()
    m, changed = merge(m, iv)
    if not args.dry_run and len(changed):
        BACKUP.parent.mkdir(exist_ok=True)
        before.to_csv(BACKUP, index=False)
        m.to_csv(MEMBERSHIP, index=False)
    moved = changed["days_moved"].abs()
    lines = ["# S&P 500 start dates from the archive", "",
             "Source: `github.com/Johnbrick123/sp500-data`, membership intervals.",
             "", f"Rows in `sp500_membership.csv`: {len(m)}.",
             f"Rows whose start date changed: **{len(changed)}**.",
             f"Moved by more than a year: **{int((moved > 365).sum())}**.",
             f"Largest move: **{int(moved.max()) if len(moved) else 0} days**.",
             ""]
    if len(changed):
        lines += ["| Ticker | Old start | New start | End | Days |", "|---|---|---|---|---|"]
                # the biggest moves first: they are the ones that change membership
        for _, r in changed.reindex(moved.sort_values(ascending=False).index).head(25).iterrows():
            lines.append(f"| {r.ticker} | {r.old_start} | {r.new_start} | {r.end} | "
                         f"{r.days_moved:+d} |")
        lines += ["", "The remaining rows moved by less than a year, or matched a spell "
                  "with the same dates."]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"{len(changed)} rows changed, {int((moved > 365).sum())} by more than a year, "
          f"largest {int(moved.max()) if len(moved) else 0} days; wrote {REPORT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
