#!/usr/bin/env python3
"""Measure how much the missing delisted price files flatter the result.

A member that left the index during the year and has no price file is dropped
from the panel. Dropping it also drops its bad year, so the average member looks
better and so does anything measured against it.

This tool puts those rows back with three honest assumptions and shows the
result under each:

    none   - the row stays missing (the current reports)
    -30%   - the usual delisting return for a name that fails (Shumway)
    -100%  - every missing name went to zero (the worst case)

Usage:
    python3 tools/survivorship.py
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "survivorship.md"
MEMBERSHIP = ROOT / "sp500_membership.csv"

METHODS = {
    "App four-signal mix": {"book/market": 1.0, "gross profit/assets": 1.0,
                            "accruals": 1.0, "Ohlson O": 1.0},
    "Piotroski + shareholder yield + low PEG": {"Piotroski": 1.0,
                                                "shareholder yield": 1.0,
                                                "low PEG": 1.0},
    "Earnings yield + low NOA + FCF/assets": {"earnings yield": 1.0,
                                              "low net operating assets": 1.0,
                                              "free cash flow/assets": 1.0},
}
ASSUMPTIONS = {"none": None, "-30%": -0.30, "-100%": -1.00}


def growth(values) -> float:
    v = [1.0 + x for x in values]
    return float(np.prod(v) ** (1 / len(v)) - 1)


def missing_rows(d: pd.DataFrame, members: pd.DataFrame) -> dict[int, int]:
    """{year: how many members delisted in that year and have no panel row}."""
    out = {}
    for y in sorted(d.year.unique()):
        cut = pd.Timestamp(year=int(y), month=7, day=1)
        nxt = pd.Timestamp(year=int(y) + 1, month=7, day=1)
        live = members[(members.start <= cut) & (members.end >= cut)]
        # Left the index during this holding year, so its return belongs here.
        gone = live[(live.end < nxt + pd.Timedelta(days=370))]
        have = set(d.loc[d.year == y, "ticker"].str.upper())
        out[int(y)] = int(sum(1 for t in gone.ticker.str.upper() if t not in have))
    return out


def main() -> None:
    spec = importlib.util.spec_from_file_location("ms", ROOT / "tools" / "method_search.py")
    ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    d = ms.load(ms.PANEL)

    m = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    m = m[m["end_date"].str.slice(0, 4).astype(int) < 2100].copy()
    m["start"] = pd.to_datetime(m.start_date, errors="coerce")
    m["end"] = pd.to_datetime(m.end_date, errors="coerce")
    m = m.dropna(subset=["start", "end"])
    missing = missing_rows(d, m)
    total_missing = sum(missing.values())

    lines = ["# What the missing delisted names do to the answer", "",
             f"{total_missing} member-years that could have been scored belong to a name that",
             f"left the index and has no",
             "price file. Each one is a missing data point, and most delistings are bad news.",
             "",
             "| Assumption | Method | Basket a year | Average member | Spread | Years beaten |",
             "|---|---|---|---|---|---|"]
    for label, ret in ASSUMPTIONS.items():
        for name, w in METHODS.items():
            rows, _ = ms.yearly(d, ms.score_frame(d, w))
            if not rows:
                continue
            basket, univ = [], []
            for y, b, u, k, turn in rows:
                extra = missing.get(int(y), 0) if ret is not None else 0
                n_rows = int((d.year == y).sum())
                if extra and n_rows + extra > 0:
                    u = ((1 + u) * n_rows + (1 + ret) * extra) / (n_rows + extra) - 1
                    u = float(u)
                basket.append(b - turn * 2 * ms.SPREAD_BPS / 10000.0)
                univ.append(u)
            bg, ug = growth(basket), growth(univ)
            beat = sum(1 for b, u in zip(basket, univ) if b > u)
            lines.append(f"| {label} | {name} | {bg * 100:.1f}% | {ug * 100:.1f}% | "
                         f"{(bg - ug) * 100:+.1f} pts | {beat}/{len(basket)} |")

    share = total_missing / max(len(d) + total_missing, 1)
    lines += ["",
              f"The missing rows are {share * 100:.0f}% of all member-years, so the spread against",
              "the average member depends heavily on what those names did. Nobody should quote",
              "that spread as a fact until the rows are filled.",
              "",
              "The gap over the index fund is not affected the same way, because the index return",
              "comes from the published factor file, not from our panel. That gap (about +6 points",
              "a year for the four-signal mix) is still an upper bound: the basket can only hold",
              "names that have a price file, so a name that failed and vanished is never bought.",
              "",
              "The -30% case is too harsh for the whole set. Most index removals are acquisitions,",
              "which paid a premium. The truth sits between the first row and the middle row.",
              "",
              "The fix is real prices. tools/prefetch_tiingo.py fills about 45 names an hour from",
              "Tiingo, and tools/fetch_delisted.py takes the rest from Yahoo where a ticker still",
              "has a chart. Both save the same file the panel reads. The hourly GitHub job",
              "`backfill-prices.yml` runs the Tiingo fill with no laptop open.",
              ]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
