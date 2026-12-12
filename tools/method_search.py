#!/usr/bin/env python3
"""Search for screening methods that beat the index, honestly.

The script ranks stocks with a mix of signals and holds the best fifth for a
year. It requires every surviving method to beat the average stock in both
halves of the sample, then runs a shuffle test to show how much of the result
could be luck. Results are written and refreshed in reports/method_search.md.

Usage:
    python3 tools/method_search.py                 # quick pass, about a minute
    python3 tools/method_search.py --loops 40      # keep searching, write often
"""
import argparse
import itertools
import json
import random
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
REPORT = ROOT / "reports" / "method_search.md"
RESULTS = ROOT / "reports" / "method_search.csv"

# name: (column, higher is better)
SIGNALS = {
    "book/market": ("bm", True),
    "earnings yield": ("ey", True),
    "gross profit/assets": ("gpa", True),
    "Piotroski": ("fscore", True),
    "accruals": ("accruals", False),
    "Ohlson O": ("ohlson", False),
    "shareholder yield": ("sy", True),
    "ROA": ("roa", True),
    "momentum": ("mom", True),
    "low PEG": ("peg", False),
    "low volatility": ("vol", False),
    "near 52w high": ("prox", True),
}
# Units in data/panel.csv: book/market, gross profit/assets, accruals, ROA and
# momentum are ratios; earnings yield and shareholder yield are percent.
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "sy": (-20, 20),
        "accruals": (-1, 1)}


def load(path: str | Path) -> pd.DataFrame:
    d = pd.read_csv(path).dropna(subset=["fwd"]).copy()
    # An unapplied split can show book/market in the hundreds. That is a data
    # error, not the cheapest stock: drop the value instead of clipping it to the top.
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in CLIP.items():
        d[col] = d[col].clip(lo, hi)
    return d


def score_frame(d: pd.DataFrame, weights: dict) -> pd.Series:
    """0-100 rank per stock, the mean of the chosen signals' percentiles."""
    parts = []
    for name, w in weights.items():
        col, higher = SIGNALS[name]
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r * w)
    # A stock missing one signal must be dropped, not scored as if its percentile
    # were zero. sell_rules and factor_check already drop it.
    complete = pd.concat(parts, axis=1).notna().all(axis=1)
    return (sum(parts) / sum(weights.values())).where(complete)


def yearly(d: pd.DataFrame, score: pd.Series, frac: float = 0.2):
    tmp = d.assign(_s=score)
    out = []
    for y, g in tmp.groupby("year"):
        g = g[g["_s"].notna()]
        if len(g) < 8:
            continue
        k = max(2, int(len(g) * frac))
        pick = g.nlargest(k, "_s")
        out.append((y, pick.fwd.mean(), g.fwd.mean(), len(pick)))
    return out


def stats(rows):
    if not rows:
        return None
    p = np.prod([1 + r[1] for r in rows]) ** (1 / len(rows)) - 1
    u = np.prod([1 + r[2] for r in rows]) ** (1 / len(rows)) - 1
    beat = sum(1 for r in rows if r[1] > r[2])
    first = [r for r in rows if r[0] <= 2017]
    second = [r for r in rows if r[0] >= 2018]

    def sp(part):
        if not part:
            return 0.0
        a = np.prod([1 + r[1] for r in part]) ** (1 / len(part)) - 1
        b = np.prod([1 + r[2] for r in part]) ** (1 / len(part)) - 1
        return (a - b) * 100

    return {"cagr": p * 100, "universe": u * 100, "spread": (p - u) * 100,
            "beat": beat, "years": len(rows), "first": sp(first), "second": sp(second),
            "worst_half": min(sp(first), sp(second))}


def evaluate(d: pd.DataFrame, weights: dict):
    return stats(yearly(d, score_frame(d, weights)))


def permutation_null(d: pd.DataFrame, weights: dict, runs: int, rng) -> np.ndarray:
    """Shuffle next-year returns, keep the ranking. How big is the spread by luck?"""
    spread = np.zeros(runs)
    base = d.copy()
    for i in range(runs):
        base["fwd"] = rng.permutation(base["fwd"].values)
        s = stats(yearly(base, score_frame(base, weights)))
        spread[i] = s["spread"] if s else 0.0
    return spread


def write_report(rows: list[dict], extra: str = "") -> None:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(RESULTS, index=False)
    top = sorted(rows, key=lambda r: r["worst_half"], reverse=True)[:15]
    lines = ["# Method search", "",
             f"Updated {time.strftime('%Y-%m-%d %H:%M:%S')}.", "",
             "Held: best fifth of the scan for one year, equal weight, no costs.",
             "Ranked by the weaker half of the sample, so one hot stretch cannot win.",
             "", "| Method | Spread a year | Years beaten | 2010-17 | 2018-25 |", "|---|---|---|---|---|"]
    for r in top:
        lines.append(f"| {r['method']} | {r['spread']:+.1f}% | {r['beat']}/{r['years']} | "
                     f"{r['first']:+.1f}% | {r['second']:+.1f}% |")
    lines += ["", extra]
    REPORT.write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loops", type=int, default=3, help="random-weight rounds")
    ap.add_argument("--draws", type=int, default=400, help="random weight vectors per round")
    ap.add_argument("--seed", type=int, default=7, help="random seed, change it for a new search")
    args = ap.parse_args()
    d = load(PANEL)
    rng = np.random.default_rng(args.seed)
    random.seed(args.seed)
    rows = []

    # 1. every subset of the six core signals, equal weight
    core = ["book/market", "earnings yield", "gross profit/assets", "Piotroski", "accruals", "Ohlson O"]
    for size in range(1, len(core) + 1):
        for combo in itertools.combinations(core, size):
            s = evaluate(d, {c: 1.0 for c in combo})
            if s:
                rows.append({**s, "method": " + ".join(combo), "kind": "subset"})
    write_report(rows, "Subset pass finished.")

    for loop in range(args.loops):
        for _ in range(args.draws):
            names = random.sample(list(SIGNALS), random.randint(2, 6))
            weights = {n: random.choice([0.5, 1.0, 1.0, 1.5, 2.0]) for n in names}
            s = evaluate(d, weights)
            if s and s["worst_half"] > 0:
                label = " + ".join(f"{k}({v:g})" for k, v in weights.items())
                rows.append({**s, "method": label, "kind": "random"})
        write_report(rows, f"Random round {loop + 1} of {args.loops} finished.")

    # 2. how much of the best result is luck?
    best = max(rows, key=lambda r: r["worst_half"])
    weights = {}
    for part in best["method"].split(" + "):
        name = part.split("(")[0]
        if name in SIGNALS:
            weights[name] = float(part.split("(")[1].rstrip(")")) if "(" in part else 1.0
    if len(weights) >= 2:
        null = permutation_null(d, weights, 200, rng)
        p_value = float((null >= best["spread"]).mean())
        extra = (f"Best method: {best['method']}.\n\n"
                 f"Shuffle test over 200 runs: the same ranking on scrambled returns reached "
                 f"{best['spread']:+.1f}% or better in {p_value * 100:.0f}% of runs. "
                 f"Lower is better; under 5% means the edge is unlikely to be chance, but this "
                 f"p-value is not corrected for the {len(rows)} methods searched.")
        write_report(rows, extra)
        (ROOT / "reports" / "method_search.json").write_text(
            json.dumps({"best": best, "p_value": p_value}, indent=2))
    print("done:", len(rows), "methods tested")


if __name__ == "__main__":
    main()
