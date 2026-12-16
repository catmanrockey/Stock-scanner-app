"""Exact-dated index membership: S&P 500, 400 and 600 change logs.

Our membership files carry start and end dates that the project never checked
against a source. This tool builds the event log from the free, CC-BY Zenodo
record 7789601 (Shvets), which has one row per add and per remove with a date,
and it compares our saved dates with those events.

The event log is a source of dates, not a new index list: a name stays in our
membership files until someone decides to change them. That is why this tool
writes data/membership_changes.csv and reports/membership_check.md and stops.

Usage:
    python3 tools/fetch_membership_changes.py                 # parse the XLSX already in /tmp/spidx
    python3 tools/fetch_membership_changes.py --download      # fetch the three files first
    python3 tools/fetch_membership_changes.py --check         # compare only, no rewrite
"""
from __future__ import annotations

import argparse
import datetime
import os
import urllib.parse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = Path("/tmp/spidx")
OUT_CSV = ROOT / "data" / "membership_changes.csv"
REPORT = ROOT / "reports" / "membership_check.md"

BASE = "https://zenodo.org/api/records/7789601/files/{}/content"

# (our index label, saved membership file, XLSX name, sheet, layout)
SOURCES = [
    ("S&P 500", ROOT / "sp500_membership.csv",
     "S&P 500 Composition Changes 1970 - 2023.xlsx", "Component Changes",
     {"add_name": 0, "add_ticker": 1, "rem_name": 3, "rem_ticker": 4, "date": 6}),
    ("S&P 400", ROOT / "data" / "sp400_membership.csv",
     "S&P MidCap 400 Component Changes 1995 - 2022.xlsx", "S&P MidCap 400 Changes",
     {"add_name": 1, "add_ticker": 0, "rem_name": 4, "rem_ticker": 3, "date": 6}),
    ("S&P 600", ROOT / "data" / "sp600_membership.csv",
     "S&P SmallCap 600 Component Changes 1997 - 2022.xlsx", "S&P SmallCap 600 Changes",
     {"add_name": 1, "add_ticker": 0, "rem_name": 4, "rem_ticker": 3, "date": 6}),
]


def download(force: bool = False) -> None:
    import requests
    RAW.mkdir(parents=True, exist_ok=True)
    for _label, _mem, name, _sheet, _cols in SOURCES:
        path = RAW / name.replace(" ", "_")
        if path.exists() and not force:
            print(f"have {path.name} ({path.stat().st_size / 1e6:.1f} MB)")
            continue
        url = BASE.format(urllib.parse.quote(name))
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        path.write_bytes(r.content)
        print(f"got {path.name} ({len(r.content) / 1e6:.1f} MB)")


def _ticker(v) -> str:
    """A ticker cell, or an empty string for the '-' the sheets use for none."""
    s = "" if pd.isna(v) else str(v).strip().upper()
    return "" if s in ("-", "", "NAN") else s


def _name(v) -> str:
    s = "" if pd.isna(v) else str(v).strip()
    return "" if s in ("-", "") else s


def parse_one(index: str, name: str, sheet: str, cols: dict) -> pd.DataFrame:
    path = RAW / name.replace(" ", "_")
    if not path.exists():
        raise SystemExit(f"missing {path}; run with --download")
    d = pd.read_excel(path, sheet_name=sheet, header=1)
    rows = []
    for _, r in d.iterrows():
        day = pd.to_datetime(r.iloc[cols["date"]], errors="coerce")
        if pd.isna(day):
            continue
        add_t, rem_t = _ticker(r.iloc[cols["add_ticker"]]), _ticker(r.iloc[cols["rem_ticker"]])
        if add_t:
            rows.append({"index": index, "date": day.date().isoformat(), "ticker": add_t,
                         "company": _name(r.iloc[cols["add_name"]]), "action": "add"})
        if rem_t:
            rows.append({"index": index, "date": day.date().isoformat(), "ticker": rem_t,
                         "company": _name(r.iloc[cols["rem_name"]]), "action": "remove"})
    return pd.DataFrame(rows)


def compare(events: pd.DataFrame) -> list[str]:
    """For each event, does a saved membership row start or end on that date?

    A match within 10 days counts as the same event: the sources sometimes
    announce a change a few days before it takes effect, and one of the two
    dates can be the announcement.
    """
    lines = ["# Membership dates: exact or approximate?", "",
             "Source of the events: Zenodo record 7789601, CC-BY-4.0 (Shvets),",
             "S&P 500 changes 1970-2023, S&P 400 and 600 changes 1995/1997-2022.",
             "A saved date within 10 days of the event date counts as a match.", ""]
    for index, mem_path, _name, _sheet, _cols in SOURCES:
        if not mem_path.exists():
            lines += [f"## {index}", "", f"No saved file at {mem_path.name}.", ""]
            continue
        m = pd.read_csv(mem_path, dtype=str).fillna("")
        m["start"] = pd.to_datetime(m["start_date"], errors="coerce")
        m["end"] = pd.to_datetime(m["end_date"].replace("9999-12-31", "2100-01-01"),
                                  errors="coerce")
        ev = events[events["index"] == index].copy()
        ev["day"] = pd.to_datetime(ev["date"], errors="coerce")
        # A 600-style snapshot with no start dates can never match an event, so
        # say that instead of printing 0% as a date error.
        if m["start"].isna().all():
            lines += [f"## {index}", "",
                      f"Our {mem_path.name} holds {len(m)} names and no start dates at all: it is a "
                      "current snapshot, not history. It cannot match an event date, so this "
                      "check says nothing about the 600 here.", ""]
            continue
        stats = {}
        for action, col in (("add", "start"), ("remove", "end")):
            part = ev[ev["action"] == action]
            hit = miss = absent = 0
            for _, e in part.iterrows():
                rows = m[m["ticker"].str.upper() == e["ticker"]]
                if rows.empty:
                    absent += 1
                    continue
                gap = (rows[col] - e["day"]).abs().dt.days.min()
                if pd.notna(gap) and gap <= 10:
                    hit += 1
                else:
                    miss += 1
            stats[action] = (len(part), hit, miss, absent)
        lines += [f"## {index}", "",
                  "| Action | Events | Saved date matches | Date differs | Ticker not in our file |",
                  "|---|---|---|---|---|"]
        for action in ("add", "remove"):
            n, hit, miss, absent = stats[action]
            lines.append(f"| {action} | {n} | {hit} | {miss} | {absent} |")
        total = sum(v[0] for v in stats.values())
        good = sum(v[1] for v in stats.values())
        share = good / total * 100 if total else 0.0
        lines += ["", f"{good:,} of {total:,} dated events ({share:.0f}%) match a saved date.",
                  ""]
    lines += ["## Reading", "",
              "Where the saved date differs, our membership file is approximate for that name.",
              "The event log is kept in data/membership_changes.csv so a later step can use the",
              "exact dates instead of rewriting them from memory.", ""]
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.download:
        download()
    if not args.check:
        frames = [parse_one(index, name, sheet, cols)
                  for index, _mem, name, sheet, cols in SOURCES]
        events = pd.concat(frames, ignore_index=True)
        events["ticker"] = events["ticker"].str.replace(r"\s+", "", regex=True)
        events = events.drop_duplicates(["index", "date", "ticker", "action"])
        events = events.sort_values(["index", "date", "ticker"])
        OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
        tmp = OUT_CSV.with_name(OUT_CSV.name + ".part")
        events.to_csv(tmp, index=False)
        os.replace(tmp, OUT_CSV)
        print(f"wrote {OUT_CSV.relative_to(ROOT)}: {len(events):,} events")
        print(events.groupby(["index", "action"]).size().to_string())
        print(events.groupby("index")["date"].agg(["min", "max"]).to_string())
        print(f"built {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC")
    else:
        events = pd.read_csv(OUT_CSV)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(compare(events)) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
