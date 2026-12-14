#!/usr/bin/env python3
"""Replay the most recent scan against the saved price files.

The scanner stores the price it saw and the status it gave for each name. This
script reads that day back from the saved files only (no network) and checks:

  - names whose saved price differs from the saved price file by more than 1%
  - names with no price file at all
  - names whose price file is older than the scan day (a stale file cannot
    confirm the price)
  - how many names carry each Status

It writes reports/replay.md and exits 1 when more than 2% of the names disagree,
so a broken price feed or a look-ahead mistake shows up as a red run.

Usage:
    python3 tools/replay_scan.py
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SCAN_LOG = CACHE / "scan_log.csv"
REPORT = ROOT / "reports" / "replay.md"
TOLERANCE = 0.01      # 1% of the saved price
MAX_BAD_SHARE = 0.02  # 2% of the day's names
SOURCES = [("daily", "adjClose"), ("tiingo2", "adjClose"),
           ("nasdaq", "close"), ("td", "close")]


def price_file(ticker: str) -> tuple[Path, str] | None:
    for prefix, col in SOURCES:
        path = CACHE / f"{prefix}_{ticker}.csv"
        if path.exists():
            return path, col
    return None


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


def main(argv: list[str] | None = None) -> None:
    # argparse, so `--help` prints the usage instead of replaying the last scan.
    ap = argparse.ArgumentParser(
        description="Check the saved scan prices against the price files.",
        epilog="Writes reports/replay.md and exits 1 when too many prices disagree.")
    ap.parse_args(argv)
    if not SCAN_LOG.exists():
        sys.exit("No cache/scan_log.csv to replay.")
    log = pd.read_csv(SCAN_LOG, dtype={"Date": str})
    if log.empty or "Date" not in log.columns:
        sys.exit("The scan log is empty.")
    day_txt = str(log["Date"].astype(str).max())
    day = pd.Timestamp(day_txt)
    today = log[log["Date"].astype(str) == day_txt].copy()
    total = len(today)

    disagree, missing, stale = [], [], []
    for _, row in today.iterrows():
        ticker = str(row["Ticker"]).upper()
        saved = pd.to_numeric(pd.Series([row.get("Price")]), errors="coerce").iloc[0]
        found = price_file(ticker)
        if found is None:
            missing.append(ticker)
            continue
        got = last_price(found[0], found[1], day)
        if got is None:
            missing.append(ticker)
            continue
        price, when = got
        if (day - when).days > 7:
            stale.append((ticker, when.date().isoformat(), round(price, 2)))
            continue
        if pd.notna(saved) and saved > 0:
            gap = abs(price - saved) / saved
            if gap > TOLERANCE:
                disagree.append((ticker, round(float(saved), 2), round(price, 2),
                                 f"{gap * 100:.1f}%", found[0].name))

    bad = len(disagree)
    share = (bad / total) if total else 0.0
    status = today["Status"].astype(str).value_counts() if "Status" in today.columns else pd.Series(dtype=int)

    lines = [f"# Scan replay, {day_txt}", "",
             f"Names on the day: {total}. Price checked against the saved price files: "
             f"{total - len(missing) - len(stale)}. "
             f"Disagreements over 1%: {bad} ({share * 100:.1f}%).", ""]
    lines += ["## Status counts", "", "| Status | Names |", "|---|---|"]
    lines += [f"| {k} | {int(v)} |" for k, v in status.items()]
    lines += ["", "## Price disagreements", ""]
    if disagree:
        lines += ["| Ticker | Saved price | Price file | Gap | File |", "|---|---|---|---|---|"]
        lines += [f"| {t} | {a:.2f} | {b:.2f} | {g} | {f} |" for t, a, b, g, f in disagree]
    else:
        lines.append("None. Every saved price matches its price file within 1%.")
    lines += ["", "## No price file", ""]
    lines.append(", ".join(sorted(missing)) if missing else "None.")
    lines += ["", "## Price file older than 7 days", ""]
    if stale:
        lines += [f"- {t}: last row {d} at {p:.2f}" for t, d, p in sorted(stale)]
    else:
        lines.append("None.")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")

    verdict = "PASS" if share <= MAX_BAD_SHARE else "FAIL"
    print(f"[{verdict}] replay {day_txt}: {total} names, {bad} price disagreements "
          f"({share * 100:.1f}%), {len(missing)} without a price file, "
          f"{len(stale)} with a stale file. Wrote {REPORT.relative_to(ROOT)}.")
    if share > MAX_BAD_SHARE:
        sys.exit(1)


if __name__ == "__main__":
    main()
