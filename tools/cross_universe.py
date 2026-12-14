#!/usr/bin/env python3
"""Put one method on three index universes, side by side.

A method found on the S&P 500 is only evidence if it also holds on a universe it
was not fitted to. This reads the three saved searches (500, 400, 600), picks the
published configurations plus the frozen mix, and prints the spread after costs
and the years beaten on each. It does not run anything: the numbers come from the
factor_lab CSVs, so the table cannot drift from them.

    python tools/cross_universe.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "cross_universe.md"
PANELS = [
    ("S&P 500", ROOT / "reports" / "factor_lab.csv", "data/panel.csv"),
    ("S&P 400", ROOT / "reports" / "factor_lab_mid.csv", "data/panel_mid.csv"),
    ("S&P 600", ROOT / "reports" / "factor_lab_sp600.csv", "data/panel_sp600.csv"),
]
FROZEN = "App four-signal mix"


def main() -> int:
    frames = {}
    sizes = {}
    for name, path, panel in PANELS:
        d = pd.read_csv(path)
        frames[name] = d[d["family"] == "Published configurations"].set_index("label")
        p = ROOT / panel
        if p.exists():
            df = pd.read_csv(p)
            sizes[name] = (len(df), df["ticker"].nunique(), int(df["year"].min()), int(df["year"].max()))
    labels = list(frames["S&P 500"].index)
    # Longest label first keeps the table readable.
    labels.sort(key=lambda s: (s != FROZEN, s))

    lines = ["# One method, three universes", "",
             "Spread after costs a year, top fifth against the average member. Source: "
             "the three saved searches, not a fresh run.", ""]
    if sizes:
        lines += ["| Universe | Rows | Names | Years |", "|---|---|---|---|"]
        for name, (rows, names, y0, y1) in sizes.items():
            lines.append(f"| {name} | {rows:,} | {names} | {y0}-{y1} |")
        lines.append("")
    lines += ["| Method | S&P 500 | S&P 400 | S&P 600 | Universes positive |",
              "|---|---|---|---|---|"]
    rows_for_csv = []
    for label in labels:
        cells = []
        good = 0
        for name, _, _ in PANELS:
            r = frames[name].loc[label] if label in frames[name].index else None
            if r is None:
                cells.append("-")
                continue
            cells.append(f"{r['spread']:+.1f} pts ({int(r['beat'])}/{int(r['years'])})")
            if r["spread"] > 0:
                good += 1
            rows_for_csv.append({"method": label, "universe": name,
                                 "spread": float(r["spread"]), "beat": int(r["beat"]),
                                 "years": int(r["years"]), "t": float(r["t"])})
        mark = " **frozen**" if label == FROZEN else ""
        lines.append(f"| {label}{mark} | " + " | ".join(cells) + f" | {good} of 3 |")

    n = len(labels)
    both = sum(1 for lab in labels
               if all(lab in frames[u].index and frames[u].loc[lab, "spread"] > 0
                      for u, _, _ in PANELS))
    lines += ["", f"**{both} of {n} published configurations are positive on all three "
              "universes.** A method that is positive on one and negative on another is a "
              "large-cap or small-cap effect, not a law of the market.", ""]
    OUT.write_text("\n".join(lines) + "\n")
    pd.DataFrame(rows_for_csv).to_csv(ROOT / "reports" / "cross_universe.csv", index=False)
    print(f"{n} configurations, {both} positive everywhere; wrote {OUT.name}")
    return 0


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    raise SystemExit(main())
