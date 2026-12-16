#!/usr/bin/env python3
"""Import the free WIKI price archive from Nasdaq Data Link.

The WIKI table is frozen at 2018-03-27 and holds 3,199 US tickers back to 1962,
including about 728 companies that later left the market. Yahoo, Nasdaq and
Tiingo cannot give us those names, so this is the only free source for a
delisted name before 2018.

The key comes from the environment as `NASDAQ_DATA_LINK_KEY` (`QUANDL_API_KEY`
also works). The script never prints it, never writes it, and refuses to run
without it.

Two routes:
    --export    one call for the whole table, about 650 MB in a ZIP
    --tickers   one call per ticker, for a short list

A price file is written as `cache/wiki_<TICKER>.csv` with the columns
`date,close,adjClose`. `tools/build_panel.py` reads that name after the Yahoo
and Tiingo files, so an existing better series still wins.

The table is frozen at 2018-03-27, so every file ends there. A ticker that was
reused after a company left can hold the later company's prices. The panel cuts
every series at the member's last day, so a later price cannot fill an earlier
row, but a reused name is still a name to check by hand.

Usage:
    python3 tools/import_wiki.py --export --dry-run
    python3 tools/import_wiki.py --export
    python3 tools/import_wiki.py --tickers AET,AKS,CBE
"""
from __future__ import annotations

import argparse
import io
import os
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
REPORT = ROOT / "reports" / "wiki_import.md"
API = "https://data.nasdaq.com/api/v3"
LISTS = ("sp500_membership.csv", "data/sp400_membership.csv",
         "data/sp600_membership.csv", "data/sp600_membership_pit.csv")
MIN_ROWS = 60


def key() -> str:
    for name in ("NASDAQ_DATA_LINK_KEY", "NASDAQ_DATA_LINK_API_KEY", "QUANDL_API_KEY"):
        got = os.environ.get(name, "").strip()
        if got:
            return got
    raise SystemExit("no key: save NASDAQ_DATA_LINK_KEY in Settings → Project "
                     "settings → Secrets, then open a new message")


def members() -> set[str]:
    out: set[str] = set()
    for name in LISTS:
        path = ROOT / name
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype=str).fillna("")
        for col in ("ticker", "symbol"):
            if col in d.columns:
                out |= set(d[col].str.upper().str.strip()) - {""}
    return out


def have(ticker: str) -> bool:
    return any((CACHE / f"{p}_{ticker}.csv").exists()
               for p in ("daily", "tiingo2", "nasdaq", "td", "wiki"))


def clean(d: pd.DataFrame) -> pd.DataFrame:
    """A WIKI frame as date, close, adjClose, in one order."""
    ren = {c: "close" for c in d.columns if str(c).strip().lower() in ("close", "close_last")}
    ren.update({c: "adjClose" for c in d.columns
                if str(c).strip().lower() in ("adj_close", "adj. close", "adjclose")})
    d = d.rename(columns=ren)
    if "adjClose" not in d.columns:
        return pd.DataFrame()
    d = d[[c for c in ("date", "close", "adjClose") if c in d.columns]].copy()
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    for c in ("close", "adjClose"):
        if c in d.columns:
            d[c] = pd.to_numeric(d[c], errors="coerce")
    return d.dropna(subset=["date", "adjClose"]).sort_values("date")


def save(ticker: str, d: pd.DataFrame, overwrite: bool = False) -> bool:
    """Write one price file. A series shorter than 60 rows is refused."""
    ticker = ticker.upper().replace(".", "-")
    if len(d) < MIN_ROWS:
        return False
    path = CACHE / f"wiki_{ticker}.csv"
    if path.exists() and not overwrite:
        return False
    tmp = path.with_name(path.name + ".part")
    d.to_csv(tmp, index=False)
    os.replace(tmp, path)
    return True


def export(wanted: set[str], keep_all: bool, dry: bool) -> int:
    """One call for the whole table, then one file per ticker."""
    import requests
    url = f"{API}/datatables/WIKI/PRICES"
    if dry:
        print(f"would ask {url}?qopts.export=true for the whole WIKI table")
        print(f"{len(wanted)} member tickers are wanted, {sum(have(t) for t in wanted)} "
              "of them already have a price file")
        return 0
    r = requests.get(url, params={"qopts.export": "true", "api_key": key()}, timeout=120)
    if r.status_code != 200:
        print(f"export call failed: HTTP {r.status_code}")
        return 1
    link = (((r.json() or {}).get("datatable_bulk_download") or {}).get("file") or {}).get("link")
    if not link:
        print(f"no file link in the answer: {str(r.text)[:300]}")
        return 1
    print("downloading the table export", flush=True)
    blob = requests.get(link, timeout=1800)
    blob.raise_for_status()
    zpath = CACHE / "wiki_prices.zip"
    zpath.write_bytes(blob.content)
    wrote = skipped = 0
    with zipfile.ZipFile(zpath) as z:
        inner = z.namelist()[0]
        with z.open(inner) as fh:
            d = pd.read_csv(io.TextIOWrapper(fh, "utf-8"), low_memory=False)
    d = d.rename(columns={c: str(c).strip().lower().replace(".", "_") for c in d.columns})
    col = next((c for c in ("ticker", "symbol") if c in d.columns), None)
    if col is None:
        print(f"no ticker column: {list(d.columns)[:12]}")
        return 1
    d[col] = d[col].astype(str).str.upper()
    for ticker, g in d.groupby(col, sort=False):
        if not keep_all and ticker not in wanted:
            continue
        if have(ticker) and not keep_all:
            skipped += 1
            continue
        if save(ticker, clean(g)):
            wrote += 1
    print(f"{wrote} files written, {skipped} names already had one")
    return report(wrote, skipped, len(d[col].unique()), "single export call")


def from_zip(zpath: Path, wanted: set[str], keep_all: bool = False) -> int:
    """Write one price file a ticker from a WIKI ZIP already on disk.

    The Kaggle copy of the same table is one 1.8 GB CSV inside a ZIP. It is read
    in chunks, so the memory stays small, and only a wanted ticker is kept.
    """
    wrote = skipped = 0
    seen: set[str] = set()
    frames: dict[str, list[pd.DataFrame]] = {}
    with zipfile.ZipFile(zpath) as z:
        inner = z.namelist()[0]
        with z.open(inner) as fh:
            reader = pd.read_csv(io.TextIOWrapper(fh, "utf-8"), chunksize=1_000_000,
                                 low_memory=False)
            for chunk in reader:
                chunk = chunk.rename(columns={c: str(c).strip().lower().replace(".", "_")
                                              for c in chunk.columns})
                col = next((c for c in ("ticker", "symbol") if c in chunk.columns), None)
                if col is None:
                    print(f"no ticker column: {list(chunk.columns)[:12]}")
                    return 1
                chunk[col] = chunk[col].astype(str).str.upper()
                seen |= set(chunk[col].unique())
                part = chunk if keep_all else chunk[chunk[col].isin(wanted)]
                for ticker, g in part.groupby(col, sort=False):
                    frames.setdefault(ticker, []).append(clean(g))
    for ticker, parts in frames.items():
        d = pd.concat(parts).sort_values("date").drop_duplicates("date", keep="last")
        if have(ticker) and not keep_all:
            skipped += 1
            continue
        if save(ticker, d):
            wrote += 1
    print(f"{wrote} files written, {skipped} names already had one")
    return report(wrote, skipped, len(seen), f"local ZIP {zpath.name}")


def by_ticker(tickers: list[str], overwrite: bool, dry: bool) -> int:
    import requests
    wrote = skipped = 0
    for t in tickers:
        if have(t) and not overwrite:
            skipped += 1
            continue
        sym = t.upper().replace(".", "-")
        if dry:
            print(f"would ask for {sym}")
            continue
        url = f"{API}/datasets/WIKI/{sym}.csv"
        r = requests.get(url, params={"api_key": key(), "order": "asc"}, timeout=120)
        if r.status_code != 200:
            print(f"{sym}: HTTP {r.status_code}")
            continue
        d = clean(pd.read_csv(io.StringIO(r.text)))
        if save(sym, d, overwrite=overwrite):
            wrote += 1
        else:
            print(f"{sym}: no usable series ({len(d)} rows)")
    if not dry:
        print(f"{wrote} files written, {skipped} skipped")
    return 0 if dry else report(wrote, skipped, len(tickers), "one call per ticker")


def report(wrote: int, skipped: int, seen: int, how: str) -> int:
    lines = ["# WIKI price import", "",
             f"Route: {how}. Files: `cache/wiki_<TICKER>.csv`.", "",
             f"- Tickers in the answer: {seen}",
             f"- Files written: {wrote}",
             f"- Members that already had a price file: {skipped}",
             "- The table is frozen at 2018-03-27, so a file ends there. A row "
             "after that date cannot be built from this source.", ""]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", action="store_true", help="one call for the whole table")
    ap.add_argument("--zip", default="", help="read a WIKI ZIP already on disk")
    ap.add_argument("--tickers", default="", help="comma-separated tickers")
    ap.add_argument("--all", action="store_true", help="write every ticker in the export")
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if args.zip:
        return from_zip(Path(args.zip), members(), keep_all=args.all)
    if args.tickers:
        return by_ticker([t.strip() for t in args.tickers.split(",") if t.strip()],
                         args.overwrite, args.dry_run)
    if args.export:
        return export(members(), args.all, args.dry_run)
    print("give --export or --tickers")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
