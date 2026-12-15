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

Only the close is read. The archive serves a split-adjusted close; this tool does
not prove that, so tools/data_check.py tests every written series for split
steps and single-day jumps and reports what it finds.

The wide screen needs a price for every ticker the SEC list holds, not only for
the index members. Ten thousand small files would be a heavier download than the
archive itself, so the wide path keeps one parquet file: the last year of closes
for every ticker the archive and the SEC list share (`data/wide_prices.parquet`).
That file is large and stays out of git, so the import also writes a small
summary beside it (`data/wide_prices_summary.csv`): the last close and the 12-1
momentum of each ticker. Add the summary to the repo once, and every later build
reads the prices without a new upload, because a hosted app clears its own disk
when it reboots.

Usage:
    python3 tools/import_stooq_bulk.py /path/to/d_us_txt.zip --dry-run
    python3 tools/import_stooq_bulk.py /path/to/d_us_txt.zip
    python3 tools/import_stooq_bulk.py /path/to/d_us_txt.zip --wide
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
REPORT = ROOT / "reports" / "stooq_import.md"
MIN_ROWS = 60
# The wide screen keeps one file for every ticker, not one file a ticker.
WIDE_PRICES = ROOT / "data" / "wide_prices.parquet"
WIDE_ROWS = 400          # about a year and a half of sessions
SEC_MAP = CACHE / "company_tickers.json"


def have() -> set[str]:
    """Tickers that already have a price file, from any of the five sources."""
    names = []
    for prefix in ("daily", "tiingo2", "wiki", "nasdaq", "td"):
        names += glob.glob(str(CACHE / f"{prefix}_*.csv"))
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


def archive_entries(source):
    """Yield (stem, bytes) one text file at a time, from a ZIP, ZIP bytes or a folder.

    One at a time matters: the whole US archive is near 2 GB unpacked, and a dict
    of every file would fill the memory of a small server.
    """
    if hasattr(source, "read"):
        # A Streamlit upload is already a file object in memory. Read it where it
        # lies: a second copy of a 0.6 GB archive costs another 0.6 GB of memory.
        source.seek(0)
        with zipfile.ZipFile(source) as z:
            for name in z.namelist():
                if name.lower().endswith(".txt"):
                    yield Path(name).stem.upper().replace(".US", ""), z.read(name)
        return
    if isinstance(source, (bytes, bytearray)):
        z = zipfile.ZipFile(io.BytesIO(source))
        for name in z.namelist():
            if name.lower().endswith(".txt"):
                yield Path(name).stem.upper().replace(".US", ""), z.read(name)
        return
    path = Path(source)
    if path.is_file() and zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if name.lower().endswith(".txt"):
                    yield Path(name).stem.upper().replace(".US", ""), z.read(name)
        return
    if path.is_dir():
        for f in sorted(path.glob("*.txt")):
            yield f.stem.upper().replace(".US", ""), f.read_bytes()


def sec_tickers() -> set[str]:
    """Every ticker in the SEC map, plus every index member we know."""
    out: set[str] = set()
    try:
        raw = json.loads(SEC_MAP.read_text())
        out |= {str(r.get("ticker", "")).strip().upper() for r in raw.values()}
    except (OSError, ValueError):
        pass
    for path in (MEMBERSHIP, ROOT / "data" / "sp400_membership.csv",
                 ROOT / "data" / "sp600_membership.csv"):
        try:
            out |= set(pd.read_csv(path, dtype=str)["ticker"].str.upper())
        except (OSError, KeyError, ValueError):
            pass
    return {t for t in out if t}


def import_wide(source, path: Path = WIDE_PRICES, dry_run: bool = False) -> dict:
    """Write data/wide_prices.parquet: last year of closes for every ticker we list.

    A ticker missing from the archive is left out, and so is a file with fewer than
    MIN_ROWS rows: a short file cannot give 12-1 momentum. Nothing is invented and
    no existing per-ticker file is touched.
    """
    wanted = sec_tickers()
    frames, seen = [], 0
    for sym, data in archive_entries(source):
        seen += 1
        if sym not in wanted:
            continue
        d = read_one(data, sym)
        if d is None:
            continue
        # A zero or negative close is not a price. Drop it before it is saved.
        d = d[d["close"] > 0]
        if len(d) < MIN_ROWS:
            continue
        # The parquet uses the column name of the per-ticker cache, so the wide
        # reader finds 'adjClose' and not 'close'.
        frames.append(d.tail(WIDE_ROWS).rename(columns={"close": "adjClose"})
                      .assign(ticker=sym))
    got = {"files": seen, "tickers": len(frames),
           "rows": int(sum(len(f) for f in frames)), "path": str(path), "written": False}
    if frames and not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        # A ticker the archive holds is replaced by the archive's closes. Every
        # other ticker keeps the closes it already had: a Stooq run after an
        # online fetch must not throw that fetch away.
        got_syms = {str(f["ticker"].iloc[0]) for f in frames}
        old = None
        if path.exists():
            try:
                old = pd.read_parquet(path)
                old = old[~old["ticker"].isin(list(got_syms))]
                if "source" not in old.columns:
                    old["source"] = "stooq"
            except (OSError, ValueError, KeyError):
                old = None
        if old is not None and not old.empty:
            frames = frames + [old]
        tmp = path.with_suffix(".parquet.part")
        pd.concat(frames, ignore_index=True).to_parquet(tmp, index=False)
        os.replace(tmp, path)
        got["written"] = True
        # The parquet is too big for git and the app disk is cleared on a reboot.
        # The small summary beside it is the file that keeps the prices.
        try:
            if str(ROOT / "tools") not in sys.path:
                sys.path.insert(0, str(ROOT / "tools"))
            import wide_screen
            got["summary"] = wide_screen.save_summary()
        except Exception as exc:              # the closes are written; report the rest
            got["summary"] = {"tickers": 0, "written": False,
                              "error": f"{type(exc).__name__}: {exc}"}
    return got


def wide_report(got: dict, src: str) -> None:
    """One short page for the wide import, in the same style as the member report."""
    out = ROOT / "reports" / "wide_prices.md"
    lines = ["# Prices for the wide screen", "",
             f"Archive: `{src}`. Text files read: **{got['files']:,}**.",
             f"Tickers kept: **{got['tickers']:,}**. Closes written: **{got['rows']:,}**.",
             f"File: `{Path(got['path']).relative_to(ROOT)}` (last {WIDE_ROWS} sessions a "
             "ticker).", ""]
    saved = got.get("summary") or {}
    if saved.get("written"):
        lines += [f"Saved prices: **{saved['tickers']:,}** tickers in "
                  f"`{Path(saved['path']).relative_to(ROOT)}`. Add this small file to the "
                  "repo, and a later build reads the prices after a reboot without a "
                  "new upload."]
    elif saved:
        lines += [f"The small summary file was not written: {saved.get('error', 'no closes to save')}"]
    if not got["tickers"]:
        lines.append("No ticker in the archive is in the SEC list. Check that the file is "
                     "`d_us_txt.zip` and not the UK or world archive.")
    out.write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", help="the saved ZIP, or a folder of text files")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--wide", action="store_true",
                    help="write data/wide_prices.parquet for every listed ticker")
    args = ap.parse_args()
    src = Path(args.archive)
    if args.wide:
        got = import_wide(src, dry_run=args.dry_run)
        wide_report(got, src.name)
        print(f"read {got['files']:,} files, kept {got['tickers']:,} tickers, "
              f"{got['rows']:,} closes; written: {got['written']}")
        summary = got.get("summary") or {}
        if summary.get("written"):
            print(f"saved {summary['tickers']:,} prices in {summary['path']}")
        elif summary:
            print(f"no saved prices: {summary.get('error', 'no closes to save')}")
        return 0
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
