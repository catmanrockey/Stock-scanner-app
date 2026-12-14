#!/usr/bin/env python3
"""Download FINRA short interest and keep a small table in data/.

FINRA publishes a file twice a month, on the 15th and the last business day.
Each file is about 2.7 MB and covers every listed stock. We keep four numbers
per stock per date: shares sold short, days to cover, the change, and the
settlement date. The raw file is not kept.

Usage:
    python3 tools/fetch_short_interest.py          # everything since 2017
    python3 tools/fetch_short_interest.py 2026     # only this year
    python3 tools/fetch_short_interest.py --clean  # clean the saved file, no download

A stored change above 1,000% is impossible. It is a share count multiplied by
100, or a mistyped field. Such a value is rebuilt from the two share counts
when that gives a number inside the cap, and left empty when it does not.
"""
import io
import os
import sys
import time
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from source_inventory import save_csv  # writes through .part, then renames

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "short_interest.csv.gz"
BASE = "https://cdn.finra.org/equity/otcmarket/biweekly/shrt{stamp}.csv"
AGENT = "Mozilla/5.0 (stock-scanner research)"
COLS = ["symbolCode", "currentShortPositionQuantity", "daysToCoverQuantity",
        "changePercent", "settlementDate"]
# A half-month change in short interest is never above this. WCVC 2020-01-15
# stored 1,048,616,500%, which is its own share count times 100.
CHANGE_CAP = 1000.0


def fix_change(d: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean an impossible change_pct. Return the frame and what moved.

    FINRA's changePercent compares a report with the one before it. Our saved
    rows skip a report when the position is under 50,000 shares, so the row
    before in the file is not always the report before in time. The stored
    value is therefore kept unless it is impossible: only above 1,000% is it
    rebuilt from the two share counts, and only when that gives a value inside
    the cap. Anything else becomes empty rather than a fake number.
    """
    d = d.sort_values(["ticker", "settlement"]).copy()
    prev = d.groupby("ticker")["short_shares"].shift(1)
    calc = (d["short_shares"] / prev - 1.0) * 100.0
    bad = pd.to_numeric(d["change_pct"], errors="coerce").abs() > CHANGE_CAP
    use = bad & prev.notna() & (prev > 0) & (calc.abs() <= CHANGE_CAP)
    out = {"rebuilt": int(use.sum()), "blanked": int((bad & ~use).sum())}
    d.loc[use, "change_pct"] = calc[use]
    d.loc[bad & ~use, "change_pct"] = float("nan")
    return d, out


def clean_saved(path: Path = OUT) -> int:
    """Apply the change_pct rule to the saved file, with an atomic write."""
    d = pd.read_csv(path)
    before = len(d)
    d, out = fix_change(d)
    tmp = path.with_name(path.name + ".part")
    d.to_csv(tmp, index=False, compression="gzip")
    os.replace(tmp, path)
    print(f"{before:,} rows before and after. change_pct rebuilt from the share "
          f"counts on {out['rebuilt']:,} rows, set empty on {out['blanked']:,} rows.")
    return 0


def settlement_dates(start_year: int):
    """The 15th and the last weekday of each month."""
    for y in range(start_year, date.today().year + 1):
        for m in range(1, 13):
            for d in (weekday_on_or_before(date(y, m, 15)), last_weekday(y, m)):
                if d <= date.today():
                    yield d


def weekday_on_or_before(d: date) -> date:
    """FINRA moves a weekend date back to the Friday before it."""
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def last_weekday(y: int, m: int) -> date:
    d = date(y + (m == 12), (m % 12) + 1, 1) - timedelta(days=1)
    while d.weekday() > 4:
        d -= timedelta(days=1)
    return d


def one_file(day: date) -> pd.DataFrame | None:
    stamp = day.strftime("%Y%m%d")
    req = urllib.request.Request(BASE.format(stamp=stamp), headers={"User-Agent": AGENT})
    try:
        raw = urllib.request.urlopen(req, timeout=120).read()
    except Exception as exc:
        # The caller skips this date, so without a line here a missing report
        # looks like a date FINRA never published.
        print(f"note: {stamp} report did not download ({type(exc).__name__})", flush=True)
        return None
    try:
        d = pd.read_csv(io.BytesIO(raw), sep="|", usecols=COLS, dtype=str,
                        engine="python", on_bad_lines="skip")
    except Exception as exc:
        print(f"note: {stamp} report is not the expected table ({type(exc).__name__})",
              flush=True)
        return None
    d.columns = ["ticker", "short_shares", "days_to_cover", "change_pct", "settlement"]
    d["ticker"] = d["ticker"].str.strip('"').str.upper().str.replace(".", "-", regex=False)
    for c in ("short_shares", "days_to_cover", "change_pct"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["settlement"] = d["settlement"].str.strip('"')
    d = d.dropna(subset=["short_shares"])
    # Drop tiny and empty short positions: they are noise and they bloat the file.
    return d[(d["short_shares"] >= 50_000) & (d["days_to_cover"] >= 0.5)]


def main() -> None:
    if "--clean" in sys.argv[1:]:
        sys.exit(clean_saved())
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 2017
    old = pd.read_csv(OUT) if OUT.exists() else pd.DataFrame(columns=["ticker", "settlement"])
    have = set(old["settlement"].astype(str)) if not old.empty else set()
    parts = [old] if not old.empty else []
    for day in settlement_dates(start):
        stamp = day.strftime("%Y-%m-%d")
        if stamp in have:
            continue
        d = one_file(day)
        # A short or empty file is a broken download, not a real report.
        if d is None or len(d) < 1000:
            continue
        parts.append(d)
        have.add(stamp)
        OUT.parent.mkdir(parents=True, exist_ok=True)
        allrows = pd.concat(parts, ignore_index=True).drop_duplicates(["ticker", "settlement"])
        allrows, fixed = fix_change(allrows)
        save_csv(allrows.sort_values(["settlement", "ticker"]), OUT, index=False,
                 compression="gzip")
        print(f"{stamp}: {len(d)} rows", flush=True)
        if fixed["rebuilt"] or fixed["blanked"]:
            print(f"  change_pct rebuilt on {fixed['rebuilt']} rows, set empty on "
                  f"{fixed['blanked']} rows", flush=True)
        time.sleep(0.5)
    total = pd.read_csv(OUT)
    print(f"saved {len(total)} rows, {total.ticker.nunique()} tickers, "
          f"{total.settlement.min()} to {total.settlement.max()}", flush=True)


if __name__ == "__main__":
    import sys as _sys
    # A bare --help used to crash on int("--help").
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
