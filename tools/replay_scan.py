#!/usr/bin/env python3
"""Replay the most recent scan against the saved price files.

The scanner stores the price it saw and the status it gave for each name. This
script reads that day back from the saved files only (no network) and checks:

  - names whose saved price differs from the saved price file by more than 1%
  - names with no price file at all
  - names whose price file is more than 3 calendar days before the scan day (a
    file without a price near the scan day cannot confirm a live price; 3 days
    allows for a weekend or a holiday)
  - how many names carry each Status

It writes reports/replay.md and exits 1 when more than 2% of the names disagree,
so a broken price feed or a look-ahead mistake shows up as a red run. It prints
WARN when fewer than half of the day's names have a price row within 3 days,
because a stale cache cannot confirm a live price.

Usage:
    python3 tools/replay_scan.py
"""
import sys
from pathlib import Path

import pandas as pd

from quality_status import apply_quality_status, enrich_from_archive

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SCAN_LOG = CACHE / "scan_log.csv"
REPORT = ROOT / "reports" / "replay.md"
TOLERANCE = 0.01      # 1% of the saved price
MAX_BAD_SHARE = 0.02  # 2% of the day's names
STALE_DAYS = 3        # weekend/holiday gap still lets a Friday close confirm a Monday scan
SOURCES = [("daily", "adjClose"), ("tiingo2", "adjClose"),
           ("nasdaq", "close"), ("td", "close")]


def price_files(ticker: str) -> list[tuple[Path, str]]:
    """Every saved source for this ticker, not just the first one on disk."""
    return [(CACHE / f"{prefix}_{ticker}.csv", col) for prefix, col in SOURCES
            if (CACHE / f"{prefix}_{ticker}.csv").exists()]


def last_price(path: Path, col: str, day: pd.Timestamp) -> tuple[float, pd.Timestamp] | None:
    try:
        d = pd.read_csv(path)
    except Exception as exc:
        # A row with no price must not look like a name that did not trade.
        print(f"note: {path.name} will not read as prices ({type(exc).__name__})", flush=True)
        return None
    if "date" not in d.columns or col not in d.columns:
        return None
    dates = pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None)
    s = pd.Series(pd.to_numeric(d[col], errors="coerce").values, index=dates).dropna()
    s = s[s.index <= day].sort_index()
    if s.empty:
        return None
    return float(s.iloc[-1]), s.index[-1]


def main() -> None:
    if not SCAN_LOG.exists():
        sys.exit("No cache/scan_log.csv to replay.")
    log = pd.read_csv(SCAN_LOG, dtype={"Date": str},
                      keep_default_na=False, na_values=[""])
    if log.empty or "Date" not in log.columns:
        sys.exit("The scan log is empty.")
    day_txt = str(log["Date"].astype(str).max())
    day = pd.Timestamp(day_txt)
    today = log[log["Date"].astype(str) == day_txt].copy()
    # Status counts use the same quality, risk and price guard as the app.
    today = apply_quality_status(enrich_from_archive(today))
    total = len(today)

    disagree, missing, stale = [], [], []
    for _, row in today.iterrows():
        ticker = str(row["Ticker"]).upper()
        saved = pd.to_numeric(pd.Series([row.get("Price")]), errors="coerce").iloc[0]
        found = price_files(ticker)
        if not found:
            missing.append(ticker)
            continue
        # A daily file can be stale while a Tiingo or Nasdaq file is fresh.
        # Take the newest row on or before the scan day across all sources.
        best = None
        for path, col in found:
            got = last_price(path, col, day)
            if got is not None and (best is None or got[1] > best[0][1]):
                best = (got, path)
        if best is None:
            missing.append(ticker)
            continue
        (price, when), path = best
        if (day - when).days > STALE_DAYS:
            stale.append((ticker, when.date().isoformat(), round(price, 2)))
            continue
        if pd.notna(saved) and saved > 0:
            gap = abs(price - saved) / saved
            if gap > TOLERANCE:
                disagree.append((ticker, round(float(saved), 2), round(price, 2),
                                 f"{gap * 100:.1f}%", path.name))

    bad = len(disagree)
    share = (bad / total) if total else 0.0
    checked = total - len(missing) - len(stale)
    checked_share = (checked / total) if total else 0.0
    status = today["Status"].astype(str).value_counts() if "Status" in today.columns else pd.Series(dtype=int)

    lines = [f"# Scan replay, {day_txt}", "",
             f"Names on the day: {total}. Price checked against the saved price files: "
             f"{checked}. Disagreements over 1%: {bad} ({share * 100:.1f}%).", ""]
    if total and checked_share < 0.5:
        lines += [f"**WARN:** only {checked:,} of {total:,} names ({checked_share * 100:.0f}%) "
                  f"have a price row within {STALE_DAYS} days of the scan day. Refresh the "
                  "price files before using this replay as price evidence.", ""]
    lines += ["## Status counts (after the current quality, risk and price guard)", "",
              "| Status | Names |", "|---|---|"]
    lines += [f"| {k} | {int(v)} |" for k, v in status.items()]
    lines += ["", "## Price disagreements", ""]
    if disagree:
        lines += ["| Ticker | Saved price | Price file | Gap | File |", "|---|---|---|---|---|"]
        lines += [f"| {t} | {a:.2f} | {b:.2f} | {g} | {f} |" for t, a, b, g, f in disagree]
    else:
        lines.append("None. Every saved price matches its price file within 1%.")
    lines += ["", "## No price file", ""]
    lines.append(", ".join(sorted(missing)) if missing else "None.")
    lines += ["", f"## Price file more than {STALE_DAYS} days before the scan day", ""]
    if stale:
        lines += [f"- {t}: last row {d} at {p:.2f}" for t, d, p in sorted(stale)]
    else:
        lines.append("None.")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")

    verdict = "FAIL" if share > MAX_BAD_SHARE else ("WARN" if total and checked_share < 0.5 else "PASS")
    print(f"[{verdict}] replay {day_txt}: {total} names, {bad} price disagreements "
          f"({share * 100:.1f}%), {len(missing)} without a price file, "
          f"{len(stale)} with a stale file, {checked} checked. Wrote {REPORT.relative_to(ROOT)}.")
    if share > MAX_BAD_SHARE:
        sys.exit(1)


if __name__ == "__main__":
    main()
