#!/usr/bin/env python3
"""Three tests an institution would run before it trusts the frozen mix.

1. A cost ladder: 0, 6, 10, 20, 40 and 60 basis points a side. AQR measured
   6.4 bp a side for US large-cap momentum, so 10 bp was already generous.
2. A size floor: the same method on names worth at least $500m and $2bn at the
   cut date. A small name is harder to trade than a large one.
3. A delisting bound: 150 members have no row. A name with no price cannot be
   picked, so the pick side is unaffected. The equal-weight member average is
   affected: it leaves the missing names out. The bound adds them back to that
   average at 0% and at -30% (CRSP's fallback for a New York exit) and shows how
   far the gap moves.

    python tools/sensitivity.py

Writes reports/sensitivity.md and reports/sensitivity.csv.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "sensitivity.md"
CSV = ROOT / "reports" / "sensitivity.csv"

COSTS = [0.0, 6.0, 10.0, 20.0, 40.0, 60.0]
FLOORS = [("all names", 0.0), ("$500m or more", 500e6), ("$2bn or more", 2e9)]
HAIRCUT = -0.30


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(ms, signals, d, cost_bps: float) -> dict | None:
    old = ms.SPREAD_BPS
    ms.SPREAD_BPS = cost_bps
    try:
        rows, skipped = ms.yearly(d, ms.score_frame(d, signals.FROZEN_MIX))
        st = ms.stats(rows, skipped)
    finally:
        ms.SPREAD_BPS = old
    if not st:
        return None
    return {"spread": st["net_spread"], "before": st["spread"], "beat": st["beat_net"],
            "years": st["years"], "turnover": st["turnover"], "rows": rows}


def market_cap(d: pd.DataFrame, bp) -> pd.Series:
    """Price at the cut date times split-adjusted shares, per row."""
    cache: dict[str, pd.Series | None] = {}
    out = []
    for t, day, shares in zip(d["ticker"], pd.to_datetime(d["date"]), d["shares_as_filed"]):
        if t not in cache:
            cache[t] = bp.price_series(str(t))
        s = cache[t]
        if s is None or pd.isna(shares):
            out.append(np.nan)
            continue
        # The last close on or before the cut date, which is the price the panel
        # itself uses. This read the first close on or AFTER it, so a name could
        # be sized on a price up to ten days later: a small look-ahead.
        window = s.loc[day - pd.Timedelta(days=10):day]
        out.append(float(window.iloc[-1]) * float(shares) if len(window) else np.nan)
    return pd.Series(out, index=d.index)


def delisting_bounds(rows, panel: pd.DataFrame, members: pd.DataFrame) -> list[dict]:
    """The gap when the missing names go back into the member average.

    A name with no price file cannot be picked, so only the benchmark moves. The
    missing name is added at 0% (it did about as well as the average) and at
    -30% (a bad exit). The member count is the panel's own size for the year,
    so a name that is missing is added to that count, not to the fifth.
    """
    m = members.copy()
    per_year = {}
    for y in sorted(panel["year"].unique()):
        day = pd.Timestamp(year=int(y), month=7, day=1)
        nxt = day + pd.DateOffset(years=1)
        # Only the names that left during this window are a survivorship test. A
        # member that is still in the index but lacks a row is a filing gap, not
        # a company that vanished.
        left = m[(m["end"] >= day) & (m["end"] < nxt) & (m["end"].dt.year < 9000)]
        have = set(panel.loc[panel["year"] == y, "ticker"].str.upper())
        gone = set(left["ticker"].str.upper()) - have
        per_year[int(y)] = (len(gone), len(have))
    out = []
    for label, ret in (("0% (average year)", 0.0), ("-30% (bad exit)", HAIRCUT)):
        picks, universe = [], []
        for r in rows:
            y, top, bot, k, turn = r
            miss, n = per_year.get(int(y), (0, 0))
            if miss and n:
                bot = (bot * n + ret * miss) / (n + miss)
            picks.append(top - turn * 2 * 10.0 / 10000.0)
            universe.append(bot)
        growth = lambda xs: float(np.prod([1 + x for x in xs]) ** (1 / len(xs)) - 1)
        out.append({"where": label, "spread": (growth(picks) - growth(universe)) * 100})
    return out


def _check() -> int:
    """Hand-worked cases for the price basis and the delisting arithmetic.

    No panel and no files: a fake price source stands in for build_panel.
    """
    fails: list[str] = []

    class FakeBP:
        @staticmethod
        def price_series(t):
            # No close on the cut date, one three days later. A market cap read
            # from the later price is a look-ahead, so the answer must be NaN.
            return pd.Series([10.0], index=[pd.Timestamp("2019-07-04")])

    d = pd.DataFrame({"ticker": ["X"], "date": ["2019-07-01"], "shares_as_filed": [2.0]})
    got = float(market_cap(d, FakeBP).iloc[0])
    if not np.isnan(got):
        fails.append(f"market cap used a price after the cut date: {got}")

    # One name in the panel, one that left with no row. At a 0% year the
    # benchmark becomes the mean of 10% and 0%, so the gap is 5.0 points.
    rows = [(2010, 0.10, 0.10, 10, 0.0)]
    panel = pd.DataFrame({"ticker": ["X"], "year": [2010]})
    members = pd.DataFrame({"ticker": ["X", "Y"],
                            "end": [pd.Timestamp("2026-01-01"), pd.Timestamp("2010-09-01")]})
    bounds = {b["where"]: b["spread"] for b in delisting_bounds(rows, panel, members)}
    want = {"0% (average year)": 5.0, "-30% (bad exit)": 20.0}
    for label, w in want.items():
        if abs(bounds.get(label, np.nan) - w) > 1e-9:
            fails.append(f"delisting bound {label}: got {bounds.get(label)}, want {w}")

    for f in fails:
        print("FAIL", f)
    print(f"sensitivity_check: {'PASS' if not fails else 'FAIL'} ({len(fails)} failed)")
    return 0 if not fails else 1


def main() -> int:
    ms = load("method_search")
    signals = load("signals")
    bp = load("build_panel")
    d = ms.load(ms.PANEL)
    lines = ["# Sensitivity of the frozen mix",
             f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Generated by "
             "tools/sensitivity.py; do not edit by hand.", "",
             "Measured on `data/panel.csv` with `FROZEN_MIX`, never re-optimised. "
             "A number that only works at one cost or one size is not a result.", ""]

    base = run(ms, signals, d, 10.0)
    lines += ["## 1. Cost ladder", "",
              "| Cost a side | Spread a year | Years beaten | Turnover |",
              "|---|---|---|---|"]
    ladder = []
    for c in COSTS:
        r = run(ms, signals, d, c)
        if not r:
            continue
        ladder.append({"cost_bps": c, **{k: r[k] for k in ("spread", "beat", "turnover")}})
        mark = " **<- the record**" if c == 10.0 else ""
        lines.append(f"| {c:.0f} bp | {r['spread']:+.1f} pts | {r['beat']}/{r['years']} | "
                     f"{r['turnover']:.0f}% |{mark}")
    lines += ["", "AQR's live momentum cost 6.4 bp a side for US large cap and 18.3 bp "
              "for small cap. The record charges 10 bp a side, 20 bp for a round trip, "
              "which sits between the two.", ""]

    lines += ["## 2. Size floor", "",
              "Market cap at the cut date: the close then times the split-adjusted share "
              "count. Every row below pays **10 bp a side, the same charge as the record**, "
              "so the floor rows are comparable with the ladder above. Dollar volume cannot "
              "be tested: the Yahoo price files hold no volume column, and the Tiingo files "
              "hold volume only for the names that have one.", "",
              "| Floor | Rows | Names | Spread a year | Years beaten |",
              "|---|---|---|---|---|"]
    cap = market_cap(d, bp)
    size_rows = []
    for label, floor in FLOORS:
        sub = d if floor == 0 else d[cap >= floor]
        r = run(ms, signals, sub, 10.0)
        if not r:
            continue
        size_rows.append({"floor": label, "rows": len(sub), "names": sub["ticker"].nunique(),
                          "spread": r["spread"], "beat": r["beat"], "years": r["years"]})
        lines.append(f"| {label} | {len(sub):,} | {sub['ticker'].nunique()} | "
                     f"{r['spread']:+.1f} pts | {r['beat']}/{r['years']} |")
    unknown = int(cap.isna().sum())
    lines += ["", f"{unknown:,} rows have no market cap (no price at the cut date), so a "
              "floor drops them as well.", ""]

    members = bp.read_membership(ROOT / "sp500_membership.csv")
    # Count the delisted members with no row, instead of typing "150" into the
    # sentence: the panel is rebuilt and the typed number goes stale.
    gone_members = sorted(set(members.loc[members["end"].dt.year < 9000, "ticker"].str.upper())
                          - set(d["ticker"].str.upper()))
    lines += ["## 3. Delisting bound", "",
              f"{len(gone_members)} members have no row. A name with no price cannot be "
              "picked, so the pick side does not change. The equal-weight member average "
              "is missing them, and that average is the benchmark, so the gap is too kind "
              "if the missing names did badly. This puts each one back at two rates:", "",
              "| Missing name's year | Spread a year, 10 bp |",
              "|---|---|"]
    bounds = delisting_bounds(base["rows"], d, members)
    for b in bounds:
        lines.append(f"| {b['where']} | {b['spread']:+.1f} pts |")
    lines += ["", f"As measured, with the missing names left out: **{base['spread']:+.1f} pts**, "
              f"{base['beat']}/{base['years']} years.", ""]

    # Build the three verdict lines from the tables. The old text said "half the
    # edge is gone by 60 bp" while 81% of it was still there, and called two
    # equal floor rows "not in order".
    zero = next((r for r in ladder if r["cost_bps"] == COSTS[0]), None)
    top = ladder[-1] if ladder else None
    cost_line = "- Cost: the ladder did not run."
    if zero and top and zero["spread"]:
        cost_line = (f"- Cost: at {top['cost_bps']:.0f} bp a side the gap is {top['spread']:+.1f} "
                     f"points, {top['spread'] / zero['spread'] * 100:.0f}% of the "
                     f"{zero['spread']:+.1f} it shows with no cost, and it stays positive.")
    floors = {r["floor"]: r["spread"] for r in size_rows}
    small, big = floors.get("$500m or more"), floors.get("$2bn or more")
    if small is None or big is None:
        size_line = "- Size: a floor row did not run."
    elif round(big, 1) > round(small, 1):
        size_line = (f"- Size: the $2bn floor scores {big:+.1f} against {small:+.1f} at $500m, "
                     "so the wider floor raises the gap. That is what a thinner sample does, "
                     "and it is a warning, not a result.")
    else:
        size_line = (f"- Size: the $2bn floor gives the same gap as the $500m one "
                     f"({big:+.1f} against {small:+.1f}), so the result is not built on the "
                     "smaller names.")
    lines += ["## What the three tests say", "",
              cost_line, size_line,
              f"- Delisting: if the {len(gone_members)} missing names had bad years, the "
              "published gap is too low, not too high. The bound shows by how much. This is "
              "the widest uncertainty in the project and a paid archive is the only way to "
              "close it.", ""]

    REPORT.write_text("\n".join(lines) + "\n")
    pd.DataFrame(ladder).to_csv(CSV, index=False)
    print(f"base {base['spread']:+.1f} pts at 10 bp a side; wrote {REPORT.name} and {CSV.name}")
    return 0


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    if "--check" in sys.argv:
        raise SystemExit(_check())
    raise SystemExit(main())
