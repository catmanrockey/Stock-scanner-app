"""Say what a Stooq bulk archive holds that our wide screen does not.

Usage:
    python3 tools/zip_probe.py PATH_TO_ZIP       # or a folder of .txt files
    python3 tools/zip_probe.py PATH_TO_ZIP --csv data/zip_fill.csv

The archive is read one text file at a time, so a 0.6 GB ZIP does not fill the
memory. Nothing in the app data changes. The tool writes:
  - reports/zip_probe.md: counts and dates, each true for the number it quotes
  - optionally a CSV list of the closes the archive holds for our blank cells
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from import_stooq_bulk import archive_entries, read_one  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCREEN = ROOT / "data" / "wide_screen.csv"
SUMMARY = ROOT / "data" / "wide_prices_summary.csv"
REPORT = ROOT / "reports" / "zip_probe.md"
MIN_ROWS = 30      # a file with fewer closes cannot give a momentum figure


def our_rows() -> tuple[pd.DataFrame, dict[str, str]]:
    """The screen rows, and {ticker as the archive may spell it: our ticker}."""
    d = pd.read_csv(SCREEN, dtype={"ticker": str})
    tickers = {str(t).strip().upper() for t in d["ticker"].dropna()}
    # Stooq writes a class share as BRK-B, and some preferreds with a dot.
    alias = {t: t for t in tickers}
    for t in tickers:
        alias.setdefault(t.replace("-", "."), t)
    return d, alias


def write_fills(src: Path, csv: Path) -> int:
    """Add the archive's closes for the listed blank cells to the parquet.

    A ticker that the parquet already holds a close for is skipped, so a fresher
    online price is never replaced by the archive.
    """
    import wide_screen as ws

    want = {str(t).strip().upper()
            for t in pd.read_csv(csv, dtype={"ticker": str})["ticker"].dropna()}
    have: set[str] = set()
    if ws.WIDE_PRICES.exists():
        old = pd.read_parquet(ws.WIDE_PRICES)
        have = {str(t).upper() for t in old["ticker"].dropna()}
    todo = want - have
    frames = []
    for stem, data in archive_entries(src):
        mine = stem if stem in todo else stem.replace(".", "-")
        if mine not in todo:
            continue
        d = read_one(data, stem)
        if d is None or len(d) < MIN_ROWS:
            continue
        d = d.tail(400)
        frames.append(pd.DataFrame({"ticker": mine,
                                    "date": d["date"].dt.strftime("%Y-%m-%d"),
                                    "adjClose": d["close"].to_numpy(),
                                    "source": "stooq_zip"}))
        todo.discard(mine)
    if not frames:
        print("no close added; every listed cell already holds a price")
        return 0
    new = pd.concat(frames, ignore_index=True)
    if ws.WIDE_PRICES.exists():
        keep = pd.read_parquet(ws.WIDE_PRICES)
        keep = keep[~keep["ticker"].isin(new["ticker"].unique())]
        new = pd.concat([keep, new], ignore_index=True)
    tmp = ws.WIDE_PRICES.with_name(ws.WIDE_PRICES.name + ".part")
    new.to_parquet(tmp, index=False)
    tmp.replace(ws.WIDE_PRICES)
    saved = ws.save_summary()
    print(f"added {len(frames)} tickers, {len(new):,} rows in {ws.WIDE_PRICES.name}; "
          f"summary {saved.get('tickers', 0):,} prices")
    print("tickers with no file in the archive:", sorted(todo)[:20])
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: zip_probe.py PATH_TO_ZIP [--csv out.csv]")
        return 2
    src = Path(argv[1])
    if not src.exists():
        print(f"{src} is not here")
        return 2
    csv_out = None
    if "--csv" in argv:
        csv_out = Path(argv[argv.index("--csv") + 1])
    if "--write" in argv:
        if csv_out is None or not csv_out.exists():
            print("--write needs a --csv list from an earlier run")
            return 2
        return write_fills(src, csv_out)

    screen, alias = our_rows()
    priced = {str(t).strip().upper()
              for t in screen.loc[screen["price"].notna(), "ticker"].dropna()}
    blank = {str(t).strip().upper()
             for t in screen.loc[screen["price"].isna(), "ticker"].dropna()}

    our_last: dict[str, pd.Timestamp] = {}
    if SUMMARY.exists():
        s = pd.read_csv(SUMMARY, dtype={"ticker": str})
        s["as_of"] = pd.to_datetime(s["as_of"], errors="coerce")
        our_last = {str(r.ticker).upper(): r.as_of
                    for r in s.itertuples() if pd.notna(r.as_of)}

    files = tickers = 0
    max_date: pd.Timestamp | None = None
    newest_ticker = ""
    filled: dict[str, tuple[pd.Timestamp, float, int]] = {}
    newer: dict[str, tuple[pd.Timestamp, float]] = {}
    older = same = 0
    extra = 0

    for stem, data in archive_entries(src):
        files += 1
        mine = alias.get(stem) or alias.get(stem.replace(".", "-"))
        d = read_one(data, stem)
        if d is None:
            continue
        if mine is None:
            extra += 1
            continue
        tickers += 1
        last = d.iloc[-1]
        date, close = pd.Timestamp(last["date"]), float(last["close"])
        if max_date is None or date > max_date:
            max_date, newest_ticker = date, mine
        if len(d) < MIN_ROWS:
            continue
        if mine in blank:
            filled[mine] = (date, close, len(d))
            continue
        if mine in priced:
            have = our_last.get(mine)
            if have is None or pd.isna(have):
                same += 1
            elif date > have:
                newer[mine] = (date, close)
            else:
                older += 1

    lines = [
        "# Zip probe",
        "",
        f"Source: `{src.name}`",
        "",
        "| Item | Count |",
        "| --- | ---: |",
        f"| Text files read | {files:,} |",
        f"| Files that are one of our {len(screen):,} tickers | {tickers:,} |",
        f"| Files that are not in our screen | {extra:,} |",
        f"| Blank cells the archive can fill | {len(filled):,} |",
        f"| Priced cells where the archive is newer | {len(newer):,} |",
        f"| Priced cells where our close is as new or newer | {older + same:,} |",
        "",
        f"Latest close in the archive: {max_date:%Y-%m-%d} ({newest_ticker})."
        if max_date is not None else "The archive holds no usable file.",
        "",
    ]
    if filled:
        sample = sorted(filled.items())[:15]
        lines += ["## First blank cells the archive can fill", "",
                  "| Ticker | Close | Date | Sessions |", "| --- | ---: | --- | ---: |"]
        lines += [f"| {t} | {c:,.2f} | {d:%Y-%m-%d} | {n} |" for t, (d, c, n) in sample]
        lines.append("")

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    print("\n".join(lines))

    if csv_out is not None and filled:
        pd.DataFrame(
            [{"ticker": t, "date": d.strftime("%Y-%m-%d"), "close": c, "sessions": n}
             for t, (d, c, n) in sorted(filled.items())]
        ).to_csv(csv_out, index=False)
        print(f"wrote {csv_out} with {len(filled):,} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
