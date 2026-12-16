"""Is the panel a fair slice of the index?

The panel held 518 of 801 S&P 500 names. Some of the names it did not hold are
long members: KO, XOM, PFE, BAC. A ranking test on a panel like that can be
right about the panel and wrong about the index.

This tool measures the gap with prices only, which cost nothing and need no
network: for each July, take every live member, read the 12-month return from
the cached daily price files, and compare the members that have a panel row
with the members that do not. If the two groups return the same on average, the
panel is a fair sample in that year. If they differ, the record is a record of
the names the panel kept, and the report must say so.

Usage:
    python3 tools/membership_bias.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"

import sys
sys.path.insert(0, str(ROOT / "tools"))
from build_panel import read_membership, price_series, apply_holding_map, window_covered  # same dates, same prices

MIN_GROUP = 10          # fewer than this many names in a group is too noisy to compare


def at(s: pd.Series, day: pd.Timestamp) -> float:
    """The close on the last trading day at or before `day`."""
    if s is None:
        return float("nan")
    part = s[s.index <= day]
    return float(part.iloc[-1]) if len(part) else float("nan")


def main() -> None:
    panel = pd.read_csv(ROOT / "data" / "panel.csv")
    mid_panel = pd.read_csv(ROOT / "data" / "panel_mid.csv")
    sets = [("S&P 500", ROOT / "sp500_membership.csv", panel, ROOT / "data" / "panel.csv"),
            ("S&P 400", ROOT / "data" / "sp400_membership.csv", mid_panel,
             ROOT / "data" / "panel_mid.csv")]

    lines = ["# Is the panel a fair slice of the index?", "",
             "Prices only, 12-month return from 1 July to 1 July, no costs.",
             "`In panel` means the name has a row in the saved panel that year.",
             f"Only years with at least {MIN_GROUP} priced names in both groups are shown, and a name "
             "whose price series does not cover the full 12 months is left out of both columns.", ""]
    verdicts = []
    for label, mem_path, _p, panel_path in sets:
        members = apply_holding_map(read_membership(mem_path))
        panel_df = pd.read_csv(panel_path)
        lines += [f"## {label}", "",
                  "| Year | Live members | In panel | Return, in panel | Return, not in panel | "
                  "Gap |", "|---|---|---|---|---|---|"]
        gaps = []
        skipped = 0
        cache: dict[str, pd.Series | None] = {}
        for year in range(2010, 2026):
            day = pd.Timestamp(year=year, month=7, day=1)
            nxt = day + pd.DateOffset(years=1)
            live = members[(members["start"] <= day) & (members["end"] >= day)]
            have = set(panel_df.loc[panel_df["year"] == year, "ticker"].str.upper())
            a, b = [], []
            for ticker in live["ticker"].str.upper():
                if ticker not in cache:
                    cache[ticker] = price_series(ticker)
                s = cache[ticker]
                if s is None or s.empty or not window_covered(s.index[-1], nxt):
                    continue
                p0, p1 = at(s, day), at(s, nxt)
                if not (np.isfinite(p0) and np.isfinite(p1) and p0 > 0):
                    continue
                (a if ticker in have else b).append(p1 / p0 - 1.0)
            if len(a) < MIN_GROUP or len(b) < MIN_GROUP:
                skipped += 1
                continue
            ma, mb = float(np.mean(a)), float(np.mean(b))
            gaps.append(ma - mb)
            lines.append(f"| {year} | {len(live)} | {len(a)} | {ma * 100:+.1f}% | "
                         f"{mb * 100:+.1f}% | {(ma - mb) * 100:+.1f} pts |")
        if gaps:
            m = float(np.mean(gaps))
            verdicts.append((label, m, len(gaps)))
            years_word = "year" if len(gaps) == 1 else "years"
            lines += ["", f"Average gap over {len(gaps)} {years_word}: {m * 100:+.1f} points a year. "
                          "A positive number means the panel holds the better-returning "
                          "members.", ""]
        if skipped:
            lines += [f"{skipped} year(s) skipped because one group had fewer than {MIN_GROUP} "
                      "priced names with a full 12-month window.", ""]

    lines += ["## Reading", ""]
    for label, m, n in verdicts:
        if n < 5:
            lines.append(f"- {label}: only {n} year(s) had enough priced names in both groups; "
                         f"the gap is {m * 100:+.1f} points a year, which is too few years to "
                         "call the panel a fair sample.")
        elif abs(m) < 0.01:
            lines.append(f"- {label}: the gap is small ({m * 100:+.1f} points a year over "
                         f"{n} year{'s' if n != 1 else ''}), so the panel is close to the "
                         "index in these years.")
        else:
            direction = "more" if m > 0 else "less"
            lines.append(f"- {label}: the panel's names returned {m * 100:+.1f} points a year "
                         f"{direction} than the members it left out, over {n} "
                         f"year{'s' if n != 1 else ''}. The ranking record describes the "
                         "names the panel kept, not the whole index.")
    lines += ["",
              "This test cannot say which way a *signal* is biased, because it has no",
              "fundamentals for the missing names. It says only that the panel and the",
              "index do not hold the same names, and by how much their returns differ.", ""]
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "membership_bias.md").write_text("\n".join(lines) + "\n")
    print(f"wrote reports/membership_bias.md ({len(verdicts)} indices)")
    for label, m, n in verdicts:
        print(f"{label}: panel minus missing = {m * 100:+.1f} pts a year over {n} years")


if __name__ == "__main__":
    main()
