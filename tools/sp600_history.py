#!/usr/bin/env python3
"""Rebuild S&P 600 entry and exit dates from the change log.

`data/sp600_membership.csv` is the list as it stands today: every row has no
start date, so the file cannot say who was in the index in, say, 2011. The
change log (`data/membership_changes.csv`) has 3,373 dated add and remove
events for the S&P 600. Replaying them per ticker gives each company's spells
in the index.

The replay keeps the file honest in two ways:
* a remove with no add before it is ignored, so the file does not invent a
  start date;
* a ticker that is still in the index today gets one open spell that ends on
  9999-12-31, which is the same marker the current file uses.

Names come from today's list when the ticker is still there, and from the
change log for a ticker that left. The CIK is only copied from today's list,
because a CIK is not in the log.

Usage:
    python3 tools/sp600_history.py            # dry run: print the summary only
    python3 tools/sp600_history.py --write    # write the file and the summary
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sp600_membership_pit.csv"
OPEN_END = pd.Timestamp("9999-12-31")


def spells(events: pd.DataFrame) -> list[dict]:
    """One row per spell in the index, from the dated add and remove events."""
    rows: list[dict] = []
    for ticker, part in events.groupby("ticker"):
        part = part.sort_values("date")
        start: pd.Timestamp | None = None
        name = ""
        for _, e in part.iterrows():
            day = pd.Timestamp(e["date"])
            if e["action"] == "add":
                if start is None:
                    start, name = day, str(e["company"])
            elif e["action"] == "remove" and start is not None:
                if day > start:
                    rows.append({"ticker": ticker, "start_date": start, "end_date": day,
                                 "name": name})
                start = None
        if start is not None:
            rows.append({"ticker": ticker, "start_date": start, "end_date": OPEN_END,
                         "name": name})
    return rows


def main(argv: list[str] | None = None) -> int:
    # argparse, so `--help` prints the usage instead of replaying the change log
    # and rewriting the dated list.
    ap = argparse.ArgumentParser(
        description="Rebuild the dated S&P 600 list from the change log.",
        epilog="Without --write the dated list is not changed.")
    ap.add_argument("--write", action="store_true",
                    help="write data/sp600_membership_pit.csv")
    args = ap.parse_args(argv)
    changes = pd.read_csv(ROOT / "data" / "membership_changes.csv", dtype=str).fillna("")
    six = changes[changes["index"].str.upper().str.contains("600")].copy()
    six["date"] = pd.to_datetime(six["date"], errors="coerce")
    six = six.dropna(subset=["date", "ticker"])
    six["ticker"] = six["ticker"].str.upper()
    if not len(six):
        print("no S&P 600 rows in the change log")
        return 1
    made = pd.DataFrame(spells(six))
    if not len(made):
        print("the change log has no S&P 600 spell")
        return 1
    made["start_date"] = made["start_date"].dt.date.astype(str)
    made["end_date"] = made["end_date"].dt.date.astype(str)

    now = pd.read_csv(ROOT / "data" / "sp600_membership.csv", dtype=str).fillna("")
    now["ticker"] = now["ticker"].str.upper()
    live = now.set_index("ticker")
    made["name"] = [live["name"].get(t, n) for t, n in zip(made["ticker"], made["name"])]
    made["cik"] = [live["cik"].get(t, "") for t in made["ticker"]]
    made["sector"] = [live["sector"].get(t, "") for t in made["ticker"]]
    made["industry"] = [live["industry"].get(t, "") for t in made["ticker"]]
    made["source"] = "membership_changes.csv replayed"
    out = made.sort_values(["start_date", "ticker"])[
        ["ticker", "start_date", "end_date", "name", "cik", "sector", "industry", "source"]]
    if not args.write:
        print(f"{len(out)} spells for {out['ticker'].nunique()} tickers; dry run, "
              f"{OUT.name} not changed (pass --write to save)")
        return 0
    out.to_csv(OUT, index=False)

    open_rows = out[out["end_date"] == "9999-12-31"]
    print(f"{len(out)} spells for {out['ticker'].nunique()} tickers "
          f"({out['start_date'].min()} to {out['end_date'].max()})")
    print(f"  open spells: {len(open_rows)}; today's file has {len(now)} rows")
    print(f"  with a CIK: {(out['cik'].str.strip() != '').mean() * 100:.0f}%")
    print(f"  shortest spell: "
          f"{(pd.to_datetime(out['end_date'].replace('9999-12-31', pd.Timestamp.today().date().isoformat())) - pd.to_datetime(out['start_date'])).dt.days.min()} days")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
