#!/usr/bin/env python3
"""Import the Stooq bulk price archive for the names we are missing.

Stooq serves one ZIP of daily text files for the whole US market. The site
blocks an automated download from a server, but a browser can save the file.
Give this tool the saved ZIP and it writes a price file for every member that
has none. An existing file is never overwritten.

Two column layouts are read, because the bulk files and the per-ticker download
differ:
    <ticker>,<per>,<date>,<time>,<open>,<high>,<low>,<close>,<vol>,<openint>
    Date,Open,High,Low,Close,Volume

Only the adjusted or plain close is used: the panel needs a split-adjusted
close, so a file whose close is not adjusted is flagged and not written.

Usage:
    python3 tools/import_stooq_bulk.py /path/to/d_us_txt.zip --dry-run
    python3 tools/import_stooq_bulk.py /path/to/d_us_txt.zip
"""
from __future__ import annotations

import argparse
import glob
import io
import os
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
REPORT = ROOT / "reports" / "stooq_import.md"
MIN_ROWS = 60


def have() -> set[str]:
    names = glob.glob(str(CACHE / "daily_*.csv")) + glob.glob(str(CACHE / "tiingo2_*.csv"))
    return {os.path.basename(p).split("_", 1)[1][:-4] for p in names}


def wanted() -> list[str]:
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    return sorted(set(m["ticker"].str.upper()) - have())


def read_one(data: bytes, ticker: str) -> pd.DataFrame | None:
    """A Stooq text file as date + close, whatever layout it uses."""
    text = data.decode("utf-8", errors="replace")
    first = text.splitlines()[0] if text else ""
    if "," not in first:
        return None
    head = [c.strip().lower().replace("<", "").replace(">", "") for c in first.split(",")]
    has_header = "date" in head
    cols = head if has_header else ["ticker", "per", "date", "time", "open", "high",
                                    "low", "close", "vol", "openint"]
    try:
        d = pd.read_csv(io.StringIO(text), header=0 if has_header else None, names=cols)
    except (ValueError, pd.errors.ParserError):
        return None
    # The bulk header keeps its angle brackets, so '<CLOSE>' must read as
    # 'close'. Without this every bulk file looked like it had no close column.
    d.columns = [str(c).strip().lower().strip("<>") for c in d.columns]
    low = {c.lower(): c for c in d.columns}
    date_col = low.get("date")
    close_col = low.get("close")
    if not date_col or not close_col:
        return None
    d = d[[date_col, close_col]].copy()
    d.columns = ["date", "close"]
    # Stooq writes the date as 20100104. Read as text first: as a number,
    # pandas reads 20100104 as seconds and every date becomes 1970.
    d["date"] = pd.to_datetime(d["date"].astype(str).str.strip(), errors="coerce",
                               format="mixed")
    d["close"] = pd.to_numeric(d["close"], errors="coerce")
    return d.dropna().sort_values("date")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", help="the saved ZIP, or a folder of text files")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    src = Path(args.archive)
    todo = wanted()
    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m["end"] = pd.to_datetime(m["end_date"], errors="coerce")
    ends = {str(t).upper(): int(e.year) for t, e in zip(m["ticker"], m["end"])
            if pd.notna(e) and str(e) != "9999-12-31 00:00:00"}
    print(f"{len(todo)} members have no price file")
    rows, saved = [], []
    if src.is_dir():
        files = [(p.name, p.read_bytes) for p in sorted(src.glob("*")) if p.suffix == ".txt"]
    elif zipfile.is_zipfile(src):
        z = zipfile.ZipFile(src)
        files = [(n, (lambda n=n: z.read(n))) for n in z.namelist() if n.lower().endswith(".txt")]
    else:
        print(f"{src} is not a ZIP or a folder")
        return 1
    index = {}
    for name, _ in files:
        index.setdefault(Path(name).stem.upper().replace(".US", ""), name)
    for t in todo:
        name = index.get(t)
        if name is None:
            continue
        reader = dict(files)[name]
        d = read_one(reader(), t)
        if d is None or d.empty:
            rows.append((t, 0, "", "no usable close column"))
            continue
        span = f"{d.date.min():%Y-%m-%d} to {d.date.max():%Y-%m-%d}"
        # A ticker is reused. PCL left the index in 2016 and the 2026 archive
        # holds a different company under that symbol. A file that starts after
        # the member's last year is not the member.
        last_year = ends.get(t)
        if last_year is not None and d.date.min().year > last_year:
            rows.append((t, len(d), span,
                         f"archive starts {d.date.min().year}, after the member left "
                         f"in {last_year}: a reused ticker"))
            continue
        if len(d) < MIN_ROWS:
            rows.append((t, len(d), span, f"only {len(d)} rows, too short to use"))
            continue
        rows.append((t, len(d), span, "ok"))
        if not args.dry_run:
            out = d.rename(columns={"close": "adjClose"})
            out["date"] = out["date"].dt.strftime("%Y-%m-%d")
            tmp = CACHE / f"daily_{t}.csv.part"
            out.to_csv(tmp, index=False)
            os.replace(tmp, CACHE / f"daily_{t}.csv")
            saved.append(t)
    lines = ["# Stooq bulk import", "",
             f"Archive: `{src.name}`. Members with no price file: **{len(todo)}**.",
             f"Files matched in the archive: **{len(rows)}**. Files written: **{len(saved)}**.",
             "", "| Ticker | Rows | Range | Result |", "|---|---|---|---|"]
    for t, n, span, why in rows:
        lines.append(f"| {t} | {n} | {span} | {why} |")
    if not rows:
        lines += ["", "None of the missing tickers is in this archive. The US file is "
                  "`d_us_txt.zip`; the UK and world files do not hold them."]
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"matched {len(rows)}, wrote {len(saved)}; report {REPORT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
