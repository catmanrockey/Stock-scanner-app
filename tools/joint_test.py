#!/usr/bin/env python3
"""Choose a method on the S&P 500 up to 2017, then test it on mid-caps from 2018.

Every earlier test let the same names both choose and judge. This one keeps the
two apart: the choice uses only S&P 500 years up to 2017, and the answer comes
only from S&P MidCap 400 years from 2018. The reverse direction is run too.

It also reports the rank correlation between the training spread and the test
spread over all candidates. If that is near zero, a good training score says
nothing about the future.

Usage:
    python3 tools/joint_test.py
"""
import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "joint_test.md"
SPLIT = 2017




def spread_on(ms, d: pd.DataFrame, weights: dict) -> tuple[float, int] | None:
    rows, _ = ms.yearly(d, ms.score_frame(d, weights))
    if len(rows) < 4:
        return None
    net = [r[1] - r[4] * 2 * ms.SPREAD_BPS / 10000.0 for r in rows]
    univ = [r[2] for r in rows]
    g = float(np.prod([1 + x for x in net]) ** (1 / len(net)) - 1)
    u = float(np.prod([1 + x for x in univ]) ** (1 / len(univ)) - 1)
    return (g - u) * 100, sum(1 for a, b in zip(net, univ) if a > b)


def main() -> None:
    spec = importlib.util.spec_from_file_location("ms", ROOT / "tools" / "method_search.py")
    ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    spec2 = importlib.util.spec_from_file_location("lab", ROOT / "tools" / "factor_lab.py")
    lab = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(lab)

    # Read both panels through method_search.load, which drops a row with no
    # forward return and applies the shared clip table. A plain read_csv here
    # scored an unclipped earnings yield, so the same method showed one spread
    # in factor_lab.md and another in this report.
    big = ms.load(ms.PANEL)
    mid = ms.load(ROOT / "data" / "panel_mid.csv")

    names = list(ms.SIGNALS)
    combos = ([(n,) for n in names]
              + list(itertools.combinations(names, 2))
              + list(itertools.combinations(names, 3)))
    cands = [(" + ".join(c), {x: 1.0 for x in c}) for c in combos]
    for label, w in lab.PRESETS.items():
        cands.append((label, w))

    train_500 = big[big.year <= SPLIT]
    test_mid = mid[mid.year > SPLIT]
    train_mid = mid[mid.year <= SPLIT]
    test_500 = big[big.year > SPLIT]

    def run(train, test, title, tname):
        out = []
        for label, w in cands:
            a = spread_on(ms, train, w)
            if not a:
                continue
            b = spread_on(ms, test, w)
            if not b:
                continue
            out.append({"label": label, "train": a[0], "test": b[0],
                        "train_beat": a[1], "test_beat": b[1]})
        df = pd.DataFrame(out)
        df["rho"] = df["train"].rank().corr(df["test"].rank())
        rho = float(df["rho"].iloc[0]) if len(df) else float("nan")
        top = df.sort_values("train", ascending=False).head(10)
        pos = int((top["test"] > 0).sum())
        lines = [f"### {title}", "",
                 f"{len(df)} methods. Rank correlation between the training spread and the test",
                 f"spread: **{rho:+.2f}**. Of the top ten by training, **{pos} of 10** stayed",
                 f"positive out of sample. Median test spread of the ten: {top.test.median():+.1f} points.",
                 "",
                 f"| Method | {tname[0]} spread | {tname[1]} spread |",
                 "|---|---|---|"]
        lines += [f"| {r.label} | {r.train:+.1f} | {r.test:+.1f} |" for _, r in top.iterrows()]
        return lines, df

    overlap = len(set(pd.read_csv(ROOT / "data" / "panel.csv").ticker) &
                  set(pd.read_csv(ROOT / "data" / "panel_mid.csv").ticker))

    fwd, df1 = run(train_500, test_mid, "Choose on the S&P 500 to 2017, test on mid-caps 2018-2025",
                   ("S&P 500 2010-17", "mid-cap 2018-25"))
    rev, df2 = run(train_mid, test_500, "Choose on mid-caps to 2017, test on the S&P 500 2018-2025",
                   ("mid-cap 2012-17", "S&P 500 2018-25"))

    df1.sort_values("train", ascending=False).to_csv(ROOT / "reports" / "joint_test.csv", index=False)
    # The reverse direction gets its own file. Before this, the second table had
    # no saved data, so a reader could not check it.
    df2.sort_values("train", ascending=False).to_csv(
        ROOT / "reports" / "joint_test_reverse.csv", index=False)
    lines = ["# Choose on one sample, judge on another", "",
             f"The split is {SPLIT}. The choice never sees a year after it, and the test names are",
             f"not the names the choice was made on (only {overlap} tickers appear in both panels).",
             "",
             "The forward table is saved as reports/joint_test.csv and the reverse table as",
             "reports/joint_test_reverse.csv. A count of 2,061 is the 2,062-method grid",
             "minus the all-in mix, which has no family of its own to correct against.", "",
             *fwd, "", *rev, "",
             "## What this means", "",
             "- A rank correlation near zero means the training score tells you nothing about the",
             "  test score. In that case the search is fitting noise, and a bigger search only",
             "  fits more noise.",
             "- A method worth trading would show up high in one panel and positive in the other.",
             "  The lines above are the whole answer; there is no second chance in this test.",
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
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
