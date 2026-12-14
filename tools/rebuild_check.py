"""Is the rebuilt panel the same panel?

The rebuild reads the merged facts layer (filed dates, one fiscal period per
row) instead of the SEC frames. It should change the numbers for the better, not
by accident. This tool puts the old panel and a rebuilt one side by side on the
rows both hold and prints:

* how many rows each has, and how many they share;
* the median and 90th percentile absolute change of the four frozen signals;
* the frozen spread of each panel, on the same rows, so the comparison is not
  a comparison of two different name sets.

Usage:
    python3 tools/rebuild_check.py /tmp/panel_test.csv
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import method_search as ms          # noqa: E402  the scoring the record uses
from signals import FROZEN_MIX      # noqa: E402

OLD = ROOT / "data" / "panel.csv"
OUT = ROOT / "reports" / "rebuild_check.md"
SIGNALS = ["bm", "gpa", "accruals", "ohlson"]


def prep(d: pd.DataFrame) -> pd.DataFrame:
    """The cleaning method_search.load applies, so both panels are scored alike."""
    d = d.copy()
    if "bm" in d:
        d.loc[d["bm"] > 20.0, "bm"] = np.nan
    for col, (lo, hi) in ms.CLIP.items():
        if col in d:
            d[col] = d[col].clip(lo, hi)
    return d


def _label(path: Path) -> str:
    """A path under the repo as a short relative name, so the report is portable."""
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except (ValueError, OSError):
        return str(path)


def frozen_spread(d: pd.DataFrame, floor: int | None = None) -> dict | None:
    """The frozen spread, with the record's 8-name floor unless one is given."""
    p = prep(d)
    rows, skipped = ms.yearly(p, ms.score_frame(p, FROZEN_MIX),
                              **({} if floor is None else {"min_holdings": floor}))
    return ms.stats(rows, skipped) if rows else None


def main() -> None:
    # The default was /tmp/panel_test.csv, a scratch file that only existed on
    # the day this tool was written, so the tool crashed on every later run.
    # The old frames panel is the useful comparison and it is in the repo.
    ap = argparse.ArgumentParser()
    ap.add_argument("panel", nargs="?", default="",
                    help="the new panel; default data/panel_frames.csv")
    args = ap.parse_args()
    new_path = Path(args.panel) if args.panel else ROOT / "data" / "panel_frames.csv"
    if not new_path.exists():
        raise SystemExit(f"no panel at {new_path}: give a path")
    old = pd.read_csv(OLD)
    new = pd.read_csv(new_path)
    old["ticker"] = old["ticker"].str.upper()
    new["ticker"] = new["ticker"].str.upper()
    key = ["ticker", "year"]
    both = old.merge(new, on=key, suffixes=("_old", "_new"))
    lines = ["# Rebuild check: merged facts layer against the saved panel", "",
             f"Old panel: `{OLD.relative_to(ROOT)}`, {len(old):,} rows, "
             f"{old['ticker'].nunique()} names.",
             f"Other panel: `{_label(new_path)}`, {len(new):,} rows, "
             f"{new['ticker'].nunique()} names.",
             f"Rows both hold: {len(both):,}.", ""]

    if len(both) == 0:
        lines += ["No row is in both panels, so nothing can be compared.", ""]
    else:
        lines += ["## The four frozen signals on the shared rows", "",
                  "| Signal | Median change | 90th percentile change | Rows compared |",
                  "|---|---|---|---|"]
        for s in SIGNALS:
            a, b = both.get(f"{s}_old"), both.get(f"{s}_new")
            if a is None or b is None:
                lines.append(f"| {s} | not in both files | - | - |")
                continue
            diff = (b - a).abs().dropna()
            if diff.empty:
                lines.append(f"| {s} | no row has both values | - | 0 |")
                continue
            lines.append(f"| {s} | {diff.median():.4f} | {diff.quantile(0.9):.4f} | {len(diff):,} |")
        lines.append("")

        # Same rows for both panels: the spread difference is then the data,
        # not the name set.
        keep = both[key].copy()
        old_same = prep(old).merge(keep, on=key)
        new_same = prep(new).merge(keep, on=key)
        so, sn = frozen_spread(old_same), frozen_spread(new_same)
        note = ("The record holds at least 8 names a year. "
                if so and sn else
                "The shared rows are too few for the record's 8-name floor, so the "
                "two spreads below use a 2-name floor. This is a comparison, not a "
                "record number. ")
        if not (so and sn):
            so, sn = frozen_spread(old_same, 2), frozen_spread(new_same, 2)
        lines += ["## The frozen mix on the shared rows only", "", note, "",
                  "| Panel | Spread a year after costs | Years beaten | Years |",
                  "|---|---|---|---|"]
        for label, st in (("Saved panel", so), ("Rebuilt panel", sn)):
            if st:
                lines.append(f"| {label} | {st['net_spread']:+.1f} pts | "
                             f"{st['beat_net']}/{st['years']} | {st['years']} |")
            else:
                lines.append(f"| {label} | not scorable | - | 0 |")
        if so and sn:
            d = sn["net_spread"] - so["net_spread"]
            lines += ["", f"The rebuild moves the frozen spread by {d:+.2f} points a year on "
                          f"the same rows. A move near zero means the new source agrees with "
                          f"the old one; a large move needs an explanation before the records "
                          f"are regenerated."]
        lines.append("")

    # A "lost names" list is not printed here: on a --limit run it would compare
    # 40 names with all 518, and read as 501 lost names. The builder prints the
    # count it skipped; this tool compares rows it has.

    for col in ("facts_source", "shares_basis"):
        if col in new:
            counts = new[col].fillna("").value_counts().head(8)
            lines += [f"## `{col}` in the new panel", ""]
            lines += [f"- {k or '(empty)'}: {v:,}" for k, v in counts.items()]
            lines.append("")
    if "shares_basis" in new and set(new["shares_basis"].dropna()) == {"as_filed"}:
        lines += ["The share count is as filed and the price is split-adjusted, exactly as in "
                  "the saved panel. The old panel carries the same mismatch, so the comparison "
                  "is fair; a later step needs split factors to remove it.", ""]

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
