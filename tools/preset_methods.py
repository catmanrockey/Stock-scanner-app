#!/usr/bin/env python3
"""Test a short, chosen-in-advance list of methods instead of searching the whole grid.

A wide search can find an 8-point spread by luck. A narrow list, fixed before
the test, keeps the bar for "not luck" reachable. The six methods here are the
standard published ones, not the winners of a search.

Each method holds the best fifth for one year, equal weight, and pays 10 basis
points a side on the names that change. The report gives two after-cost
measures, because they answer two questions: the mean of the yearly spreads
(each year weighted the same) and the compounded spread over all years (the
one every other report uses). They differ by a few tenths of a point, so both
are printed, the column names say which is which, and the gap is measured in
the report. It also gives the years
beaten, a t statistic over the yearly spreads and a p value adjusted for the
six tests.

Usage:
    python3 tools/preset_methods.py
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from signals import FROZEN_MIX

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "preset_methods.md"

BM, EY, GPA = "book/market", "earnings yield", "gross profit/assets"
PIO, ACC, OHL = "Piotroski", "accruals", "Ohlson O"

PRESETS = [
    ("Book/market only", {BM: 1.0}),
    ("Book/market + gross profit/assets", {BM: 1.0, GPA: 1.0}),
    ("Book/market + earnings yield", {BM: 1.0, EY: 1.0}),
    ("Piotroski + book/market", {PIO: 1.0, BM: 1.0}),
    # The frozen method, from the one shared table.
    ("Book/market + gross profit/assets + accruals + Ohlson O", dict(FROZEN_MIX)),
    ("Six-signal app mix", {BM: 1.0, EY: 1.0, PIO: 1.0, ACC: 1.0, GPA: 1.0, OHL: 1.0}),
]


def load_method_search():
    spec = importlib.util.spec_from_file_location("method_search", ROOT / "tools" / "method_search.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def yearly_net(rows, spread_bps: float) -> list[float]:
    """After-cost spread for each year, in fraction points."""
    return [r[1] - r[2] - (r[4] * 2 * spread_bps / 10000.0) for r in rows]


def t_stat(series: list[float]) -> tuple[float, float]:
    a = np.asarray(series, dtype=float)
    if len(a) < 3 or a.std(ddof=1) == 0:
        return 0.0, 1.0
    t = a.mean() / (a.std(ddof=1) / np.sqrt(len(a)))
    # One-sided normal p: how often a true zero would reach this t or more.
    from math import erfc, sqrt
    p = 0.5 * erfc(t / sqrt(2))
    return float(t), float(p)


def searched_methods() -> int:
    """How many methods the search tried, read from its own table.

    -1 means the table is missing or empty, and the caller must then say that
    the correction could not be made. It used to return 0, which reads as "no
    methods were tried" and leaves every p untouched by the correction.
    """
    path = ROOT / "reports" / "factor_lab.csv"
    try:
        return len(pd.read_csv(path))
    except Exception:
        return -1


def _frozen_line(df: pd.DataFrame) -> str:
    """The frozen mix's own p pair, read from this run's table.

    The sentence used to hard-code 0.039 and 0.050, so a rebuilt table with a
    different p sat beside a sentence that denied it.
    """
    name = "Book/market + gross profit/assets + accruals + Ohlson O"
    row = df[df["method"] == name]
    if row.empty:
        return "read the p column beside each spread"
    r = row.iloc[0]
    return (f"the frozen four-signal mix is {r.p:.3f} by the normal curve and "
            f"{r.p_t:.3f} by exact t ({r.p_adj:.3f} after six tests)")


def main() -> None:
    ms = load_method_search()
    d = ms.load(ms.PANEL)
    missing = set().union(*[set(w) for _, w in PRESETS]) - set(ms.SIGNALS)
    if missing:
        raise SystemExit(f"unknown signal column(s): {sorted(missing)}")

    out = []
    for name, weights in PRESETS:
        rows, skipped = ms.yearly(d, ms.score_frame(d, weights))
        if not rows:
            continue
        net = yearly_net(rows, ms.SPREAD_BPS)
        before = ms.stats(rows, skipped)
        t, p = t_stat(net)
        # Same statistic, exact Student-t tail. The normal curve is a little
        # generous with 16 years, so both numbers are written down.
        try:
            from custom_backtest import t_p_one_sided
            p_t = t_p_one_sided(t, max(len(net) - 1, 1))
        except Exception:
            p_t = float("nan")
        out.append({
            "method": name,
            "net_spread": float(np.mean(net) * 100),
            "all_years": before["net_spread"],
            "beat": before["beat_net"],
            "years": before["years"],
            "turnover": before["turnover"],
            "t": t,
            "p": p,
            "p_t": p_t,
            # Correct the exact-t p, not the normal one. The report tells a
            # reader to trust the exact column, so the corrected figure has to
            # come from the same number. The normal p is smaller, so this is the
            # conservative choice and it changes no verdict.
            "p_adj": min(1.0, (p_t if np.isfinite(p_t) else p) * len(PRESETS)),
        })

    df = pd.DataFrame(out).sort_values("t", ascending=False)
    best = df.iloc[0]
    lines = [
        "# Six methods chosen in advance",
        f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Generated by "
        "tools/preset_methods.py; do not edit by hand.",
        "",
        f"Tested on {len(d):,} company-years over {d.ticker.nunique()} names, 2010-2025.",
        "Best fifth, equal weight, one year, 10 basis points a side on names that change.",
        "",
        "p is one-sided. The normal curve is a little generous with few years, so the "
        "exact t value is shown beside it.",
        "",
        "| Method | Mean yearly spread after costs | Compounded, all years | Years beaten | "
        "Turnover | t | p (normal) | p exact t | p after 6 tests (exact t) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in df.iterrows():
        lines.append(
            f"| {r.method} | {r.net_spread:+.1f} pts | {r.all_years:+.1f} pts | "
            f"{r.beat}/{r.years} | {r.turnover:.0f}% | {r.t:+.2f} | {r.p:.3f} | "
            f"{r.p_t:.3f} | {r.p_adj:.3f} |")
    searched = searched_methods()
    # Name the spread that is actually the largest, and the one with the best t.
    # A hard-coded sentence said the four-signal mix had the weaker t while the
    # table showed it had the strongest, so the text contradicted the numbers.
    widest = df.sort_values("all_years", ascending=False).iloc[0]
    lines += [
        "",
        f"Steadiest on this short list (highest t): **{best.method}**, "
        f"{best.net_spread:+.1f} points of mean yearly spread after costs "
        f"({best.all_years:+.1f} compounded), t {best.t:+.2f}, "
        f"p {best.p:.3f} by the normal curve and {best.p_t:.3f} by exact t, which becomes "
                    f"{best.p_adj:.3f} after six tests (the exact-t figure corrected).",
        "",
        (f"The widest compounded spread is the same method, **{widest.method}** at "
         f"{widest.all_years:+.1f} points: on this short list the steadiest row and the "
         f"widest row are the same row. Its mean year and its compounded figure differ by "
         f"{best.net_spread - best.all_years:.1f} points." if widest.method == best.method else
         f"Highest t is not the same as the widest spread: the best t is **{best.method}** "
         f"at {best.all_years:+.1f} points compounded, while the widest is "
         f"**{widest.method}** at {widest.all_years:+.1f}."),
        "",
        "A p after correction above 0.05 means the result could be luck even on this "
        + (f"short list. Six tests is a far lower bar than the {searched:,}-method grid, but the "
           if searched > 0 else
           "short list. The search table could not be read, so the size of the full grid is "
           "not known here. ")
        + "bar still has to be cleared, not assumed. Read the exact t column before you call "
        "any row significant: " + _frozen_line(df) + ".",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print(df.round(3).to_string(index=False))
    print(f"\nwrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
