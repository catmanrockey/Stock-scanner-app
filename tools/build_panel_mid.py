#!/usr/bin/env python3
"""Build data/panel_mid.csv: one row per company-year, for every S&P 400 member.

The same sample as data/panel.csv (the S&P 500), for the MidCap 400, so a method
can be tested on a second, smaller universe. Every rule is shared with
tools/build_panel.py; this wrapper only replaces the membership list, the output
file, and forces the facts-layer path (--facts hf) so the MidCap panel uses the
same point-in-time facts, share-date split factors, shares_chg and shares_date
columns as the main panel.

A price file that stops more than 20 days before the year end is skipped, because
a part-year is not a 12-month return.

Usage:
    python3 tools/build_panel_mid.py              # years 2010-2025
    python3 tools/build_panel_mid.py --years 2014 2016
    python3 tools/build_panel_mid.py --limit 40   # first 40 names, quick check
    python3 tools/build_panel_mid.py --no-write   # print the summary only
    python3 tools/build_panel_mid.py --repair     # apply the signal bands, no network
    python3 tools/build_panel_mid.py --check      # hand-worked cases, no data
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# One rule set for both builders. The math, the price window and the filing
# frames live in build_panel.py; a fix there reaches both panels at once.
from build_panel import (  # noqa: E402
    DURATION,
    INSTANT,
    SHARES_TAG,
    fill_derived,
    f_score,
    frame,
    guard_signal,
    merged,
    ohlson,
    pick,
    price_series,
    price_signals,
    ratio,
    repair_panel,
    repair_panel_windows,
    window_covered,
    yr_growth,
)

ROOT = Path(__file__).resolve().parent.parent
MEMBERSHIP = ROOT / "data" / "sp400_membership.csv"
OUT = ROOT / "data" / "panel_mid.csv"

FIRST_YEAR, LAST_YEAR = 2010, 2025


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (ticker, year), first one kept."""
    if df.empty:
        return df
    return df.drop_duplicates(["ticker", "year"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=(FIRST_YEAR, LAST_YEAR))
    ap.add_argument("--limit", type=int, default=0, help="first N members only")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--repair", action="store_true",
                    help="apply the signal bands and drop part-year rows, then stop")
    args = ap.parse_args()
    if args.repair:
        repair_panel(OUT)
        repair_panel_windows(OUT)
        return

    import build_panel

    new_argv = [sys.argv[0], "--facts", "hf", "--members", str(MEMBERSHIP),
                "--out", str(OUT), "--years", str(args.years[0]), str(args.years[1])]
    if args.limit:
        new_argv += ["--limit", str(args.limit)]
    if args.no_write:
        new_argv.append("--no-write")
    old_argv = sys.argv
    sys.argv = new_argv
    try:
        build_panel.main()
    finally:
        sys.argv = old_argv


def _check() -> int:
    """Hand-worked cases for the shared rules and the two MidCap differences.

    No file, network or scan is needed. Run: python tools/build_panel_mid.py --check
    """
    import math

    fails: list[str] = []

    def same(label, got, want, tol=1e-9):
        def missing(v):
            return v is None or v is pd.NaT or (isinstance(v, float) and v != v)

        if missing(want):
            ok = missing(got)
        elif isinstance(want, (int, float)) and not isinstance(want, bool):
            ok = (not missing(got)) and abs(float(got) - float(want)) <= tol
        else:
            ok = got == want
        if not ok:
            fails.append(f"{label}: got {got!r}, want {want!r}")

    def panel(values):
        return {k: {1: v} for k, v in values.items()}

    # Nine signals. ROA 5.0% -> 8.3%, margin 30% -> 34.6%, turnover 2.0 -> 2.17,
    # debt/assets 0.40 -> 0.33, current ratio 2.0 -> 2.5, no new shares.
    base_cur = dict(ni=10, assets=120, cfo=12, debt=40, curr_a=50, curr_l=20,
                    shares=100, gp=90, rev=260)
    base_prev = dict(ni=5, assets=100, cfo=6, debt=40, curr_a=40, curr_l=20,
                     shares=100, gp=60, rev=200)
    same("F-score 9/9", f_score(panel(base_cur), panel(base_prev), 1), 9.0)
    # Sales +30%, gross profit +17%: the margin falls to 23.3%, so signal 8 fails.
    same("F-score margin trap",
         f_score(panel({**base_cur, "gp": 70, "rev": 300}), panel(base_prev), 1), 8.0)
    # Assets double, profit stays 10: ROA 5.0% against 5.0% is no improvement.
    same("F-score ROA trap",
         f_score(panel({**base_cur, "assets": 200, "rev": 420, "gp": 150}),
                 panel(base_prev), 1), 8.0)
    same("F-score thin data",
         f_score(panel(dict(ni=10, assets=120)), panel(dict(ni=5, assets=100)), 1), None)
    # Equal leverage (0.30 both years) is not a decrease, so that check must
    # fail and the other eight pass: 8 of 9.
    same("F-score equal leverage",
         f_score(panel({**base_cur, "debt": 36}), panel({**base_prev, "debt": 30}), 1), 8.0)

    # Ohlson O by hand: assets 1,000, liabilities 600, working capital 100,
    # net income 50 (40 last year), cash flow 80.
    o = ohlson(panel(dict(assets=1000, liab=600, curr_a=300, curr_l=200, ni=50, cfo=80)),
               panel(dict(ni=40)), 1)
    want = (-1.32 - 0.407 * math.log(1000 / 1e6) + 6.03 * 0.6 - 1.43 * 0.1
            + 0.0757 * (200 / 300) - 2.37 * 0.05 - 1.83 * (80 / 600) - 0.521 * (10 / 90))
    same("Ohlson O", o, want, tol=1e-6)

    # The price window. A full year is used; 78 days short is not.
    nxt = pd.Timestamp("2022-07-01")
    same("window full", window_covered(pd.Timestamp("2022-06-30"), nxt), True)
    same("window 19 days short", window_covered(pd.Timestamp("2022-06-12"), nxt), True)
    same("window 78 days short", window_covered(pd.Timestamp("2022-04-14"), nxt), False)
    same("window no date", window_covered(pd.NaT, nxt), False)

    # A series that ends on the cut-off day must not book a 0% year: it has no
    # later price at all. 100 -> 110 over the year is a +10% return.
    day = pd.Timestamp("2021-07-01")
    cut_only = pd.Series(100.0, index=pd.date_range("2020-06-01", "2021-07-01", freq="D"))
    full = pd.Series([100.0 if d <= day else 110.0
                      for d in pd.date_range("2020-06-01", "2022-06-30", freq="D")],
                     index=pd.date_range("2020-06-01", "2022-06-30", freq="D"))
    sig_cut = price_signals(cut_only, day, pd.Timestamp("2022-07-01"))
    sig_full = price_signals(full, day, pd.Timestamp("2022-07-01"))
    same("series ending on the cut-off gives no return", sig_cut["fwd"], None)
    same("series ending on the cut-off has no last date", sig_cut["last"], None)
    same("full year 100 -> 110", sig_full["fwd"], 0.10, tol=1e-9)
    same("full year last date", sig_full["last"], pd.Timestamp("2022-06-30"))

    # Two ways into one year must not double the weight.
    dup = pd.DataFrame({"ticker": ["AA", "AA", "BB"], "year": [2021, 2021, 2021],
                        "fwd": [0.1, 0.2, 0.3]})
    same("duplicate rows dropped", float(len(dedupe(dup))), 2.0)
    same("first row kept", float(dedupe(dup)["fwd"].iloc[0]), 0.1, tol=1e-12)

    # The MidCap file obeys the same band table as the S&P 500 file.
    same("band drops a 9x margin", guard_signal("gp_margin", 9.57), None)
    same("band clips a low noa", guard_signal("noa", -7.0), -3.0)

    for line in fails:
        print("FAIL", line)
    total = 16
    print(f"panel_mid_check: {'PASS' if not fails else 'FAIL'} ({total - len(fails)} of {total})")
    return 0 if not fails else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(_check())
    main()
