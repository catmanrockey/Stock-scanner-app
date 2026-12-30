#!/usr/bin/env python3
"""Measure how much the missing delisted price files flatter the result.

A member that left the index part-way through the year has no full-year row in
the panel, so it is dropped. Dropping it also drops its bad year, so the average
member looks better and so does anything measured against it. Most of these
names do have prices; the row is missing because the year is not complete.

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

from signals import FROZEN_MIX

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "survivorship.md"
MEMBERSHIP = ROOT / "sp500_membership.csv"

METHODS = {
    # The frozen method, from the one shared table.
    "App four-signal mix": dict(FROZEN_MIX),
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


def missing_rows(d: pd.DataFrame, members: pd.DataFrame) -> dict[int, list[str]]:
    """{year: tickers that left during that holding year with no panel row}.

    The holding year runs from 1 July to the next 1 July, so a name belongs to
    exactly one year: the year it left. A member must be in the index on the cut
    date (a stub spell between two cuts is not a member-year), and a company
    counts as present when any of its tickers has a panel row for that year (UA
    and UAA share one CIK; TYC maps to JCI after the 2016 merger).
    """
    cik_of: dict[str, int] = {}
    for t, c in zip(members["ticker"].astype(str).str.upper(), members["cik"]):
        if pd.notna(c):
            cik_of.setdefault(t, int(c))
    out = {}
    for y in sorted(d.year.unique()):
        cut = pd.Timestamp(year=int(y), month=7, day=1)
        nxt = pd.Timestamp(year=int(y) + 1, month=7, day=1)
        live = members[(members["start"] <= cut) & (members["end"] >= cut)]
        # Left the index during this holding year, so its return belongs here.
        gone = live[(live["end"] < nxt) & (live["end"].dt.year < 9000)]
        have = set(d.loc[d.year == y, "ticker"].str.upper())
        have_c = {cik_of.get(t) for t in have} - {None}
        miss = []
        for t in gone["ticker"].str.upper():
            if t in have:
                continue
            c = cik_of.get(t)
            if c is not None and c in have_c:
                continue
            miss.append(t)
        out[int(y)] = miss
    return out


def main() -> None:
    spec = importlib.util.spec_from_file_location("ms", ROOT / "tools" / "method_search.py")
    ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    d = ms.load(ms.PANEL)

    bp_spec = importlib.util.spec_from_file_location("bp", ROOT / "tools" / "build_panel.py")
    bp = importlib.util.module_from_spec(bp_spec)
    bp_spec.loader.exec_module(bp)
    # The same membership frame the panel build reads: holding CIKs fixed and a
    # renamed ticker stopped at its change date.
    m = bp.apply_holding_map(bp.read_membership(MEMBERSHIP))
    missing = missing_rows(d, m)
    total_missing = sum(len(v) for v in missing.values())
    # Many of these names do have a price file; the row is missing because the
    # year is not complete. That changes what the fix is, so count it.
    with_file = sum(1 for names in missing.values() for t in names
                    if any(ms.ROOT.glob(f"cache/*_{t}.csv")))
    no_file = total_missing - with_file

    lines = ["# What the missing delisted names do to the answer", "",
             f"{total_missing} member-years are missing from the panel.",
             "The name left the index part-way through the holding year, so there is no",
             "full-year return for it. Each one is a missing data point, and most delistings",
             "are bad news.",
             "",
             f"{with_file} of the {total_missing} member-years do have a saved price file, so this",
             f"is not only a price gap. {no_file} have none. (A member-year is one name in one",
             "holding year; a name is counted once.)",
             "",
             "| Assumption | Method | Basket a year | Average scored member | Spread | Years beaten |",
             "|---|---|---|---|---|---|"]
    results = {name: ms.yearly(d, ms.score_frame(d, w))[0] for name, w in METHODS.items()}
    scored = {name: ms.score_frame(d, w) for name, w in METHODS.items()}
    for label, ret in ASSUMPTIONS.items():
        for name, rows in results.items():
            if not rows:
                continue
            # How many names the member mean was taken over. It must be the
            # scored names, not every panel row: the average is over names with
            # all signals, and weighting it by the larger count overstates the
            # missing names.
            count = scored[name].notna().groupby(d["year"]).sum()
            basket, univ = [], []
            for y, b, u, k, turn in rows:
                extra = len(missing.get(int(y), [])) if ret is not None else 0
                n_rows = int(count.get(int(y), 0))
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
              "the average scored member depends on what those names did. Nobody should quote",
              "that spread as a fact until the rows are filled. A name is counted in one holding",
              "year only: the year it left.",
              "",
              "The gap over the index fund is not affected the same way, because the index return",
              "comes from the published factor file, not from our panel. That gap (see",
              "reports/factor_lab.md) is still an upper bound: the basket can only hold",
              "names that have a price file, so a name that failed and vanished is never bought.",
              "",
              "The -30% case is probably too harsh for the whole set. The membership list does",
              "not say why each name left. A takeover usually pays a premium, so the truth sits",
              "between the first row and the middle row; treat the middle row as a range, not a number.",
              "",
              "The fix has two parts. First, the builder now drops a row whose price window stops",
              "early, which is why these rows are missing (a part-year return would need a rule",
              "for the stub, and that rule is not written). Second, the names",
              "with no file need one: tools/prefetch_tiingo.py runs on Tiingo, which allows 50",
              "calls an hour and 500 different names a month, so a run saves about 16 to 17 names,",
              "and tools/fetch_delisted.py takes the rest from Yahoo where a ticker still has a",
              "chart. Both save the same file the panel reads.",
              ]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    main()
