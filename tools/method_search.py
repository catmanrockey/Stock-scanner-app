#!/usr/bin/env python3
"""Search for screening methods that beat the index, honestly.

The script ranks stocks with a mix of signals and holds the best fifth for a
year. It requires every surviving method to beat the average stock in both
halves of the sample, then runs a shuffle test to show how much of the result
could be luck. Results are written and refreshed in reports/method_search.md.

Costs: every yearly rebalance sells the names that left the basket and buys the
names that joined. Each side pays 10 basis points (a large-cap spread). A name
that stays in the basket pays nothing, so the charge is the turnover times 20
basis points. The report shows the spread before and after that charge.

Usage:
    python3 tools/method_search.py                 # quick pass, about a minute
    python3 tools/method_search.py --loops 40      # keep searching, write often
"""
import argparse
import itertools
import json
import random
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
REPORT = ROOT / "reports" / "method_search.md"

DECISIONS = ROOT / "reports" / "decisions.md"
FORCED = False


def freeze_guard(force: bool) -> bool:
    """True when a new search must stop.

    The search is frozen because 2,062 methods were tried and none survived the
    correction for that many tries. Removing reports/decisions.md lifts the freeze.
    """
    if force or not DECISIONS.exists():
        return False
    print("STOP: the search is frozen. reports/decisions.md holds the frozen method and "
          "the conditions that lift the freeze.\n"
          "Run with --force only to re-check an existing result, not to hunt for a new one.")
    return True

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
    "momentum 12-1": ("mom12_1", True),
    "one-month reversal": ("rev1m", False),
    "MAX lottery": ("max_ret", False),
    "low asset growth": ("asset_growth", False),
    "low net operating assets": ("noa", False),
    "low share issuance": ("shares_chg", False),
    "cash flow/assets": ("cfo_a", True),
    "free cash flow/assets": ("fcf_a", True),
    "ROIC": ("roic", True),
    "gross margin": ("gp_margin", True),
    "Altman Z": ("altman", True),
}
# Units in data/panel.csv: book/market, gross profit/assets, accruals, ROA and
# momentum are ratios; earnings yield and shareholder yield are percent.
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "sy": (-20, 20),
        "accruals": (-1, 1), "mom12_1": (-0.9, 5.0), "rev1m": (-0.6, 1.0),
        "max_ret": (0, 0.5), "asset_growth": (-0.9, 3.0), "noa": (-3, 3),
        "shares_chg": (-0.9, 1.0), "cfo_a": (-1, 1), "fcf_a": (-1, 1),
        "roic": (-2, 3), "gp_margin": (-1, 1), "altman": (-20, 20)}

SPREAD_BPS = 10.0        # one side, one large-cap name
MIN_HOLDINGS = 8         # a basket thinner than this is not a test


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


def yearly(d: pd.DataFrame, score: pd.Series, frac: float = 0.2,
           min_holdings: int = MIN_HOLDINGS):
    """(one row per year, years skipped for a thin basket).

    A row is (year, basket return, universe return, holdings, turnover). Twelve
    percent of the basket replaced counts as 12% turnover; the first year is a
    full build, so its turnover is 1.0.
    """
    tmp = d.assign(_s=score)
    out = []
    skipped = 0
    prev: set = set()
    for y in sorted(tmp["year"].unique()):
        g = tmp[tmp["year"] == y]
        g = g[g["_s"].notna()]
        if len(g) < 8:
            skipped += 1
            continue
        k = max(2, int(len(g) * frac))
        if k < min_holdings:
            skipped += 1
            continue
        pick = g.nlargest(k, "_s")
        held = set(pick["ticker"].astype(str)) if "ticker" in pick.columns else set(pick.index)
        turnover = 1.0 if not prev else 1.0 - len(held & prev) / max(len(held), 1)
        prev = held
        out.append((int(y), float(pick.fwd.mean()), float(g.fwd.mean()), int(len(pick)),
                    float(turnover)))
    return out, skipped


def _growth(returns: list[float]) -> float:
    return float(np.prod([1 + r for r in returns]) ** (1 / len(returns)) - 1)


def stats(rows, skipped: int = 0):
    if not rows:
        return None
    gross = _growth([r[1] for r in rows])
    univ = _growth([r[2] for r in rows])
    charge = [r[4] * 2 * SPREAD_BPS / 10000.0 for r in rows]
    net_rows = [r[1] - c for r, c in zip(rows, charge)]
    net = _growth(net_rows)
    beat = sum(1 for r in rows if r[1] > r[2])
    beat_net = sum(1 for r, n in zip(rows, net_rows) if n > r[2])
    first = [r for r in rows if r[0] <= 2017]
    second = [r for r in rows if r[0] >= 2018]

    def sp(part, after: bool):
        if not part:
            return 0.0
        pick = [r[1] - (r[4] * 2 * SPREAD_BPS / 10000.0 if after else 0.0) for r in part]
        return (_growth(pick) - _growth([r[2] for r in part])) * 100

    return {
        "cagr": gross * 100, "universe": univ * 100, "spread": (gross - univ) * 100,
        "net_cagr": net * 100, "net_spread": (net - univ) * 100,
        "turnover": float(np.mean([r[4] for r in rows])) * 100,
        "trades": int(sum(round(r[4] * r[3]) for r in rows)),
        "beat": beat, "beat_net": beat_net, "years": len(rows), "skipped": skipped,
        "first": sp(first, False), "second": sp(second, False),
        "first_net": sp(first, True), "second_net": sp(second, True),
        "worst_half": min(sp(first, False), sp(second, False)),
        "worst_half_net": min(sp(first, True), sp(second, True)),
    }


def evaluate(d: pd.DataFrame, weights: dict, min_holdings: int = MIN_HOLDINGS):
    rows, skipped = yearly(d, score_frame(d, weights), min_holdings=min_holdings)
    return stats(rows, skipped)


def permutation_null(d: pd.DataFrame, weights: dict, runs: int, rng) -> np.ndarray:
    """Shuffle next-year returns, keep the ranking. How big is the net spread by luck?"""
    spread = np.zeros(runs)
    base = d.copy()
    for i in range(runs):
        base["fwd"] = rng.permutation(base["fwd"].values)
        rows, skipped = yearly(base, score_frame(base, weights))
        s = stats(rows, skipped)
        spread[i] = s["net_spread"] if s else 0.0
    return spread


def write_report(rows: list[dict], extra: str = "") -> None:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(RESULTS, index=False)
    top = sorted(rows, key=lambda r: r["worst_half_net"], reverse=True)[:15]
    skipped = max((r.get("skipped", 0) for r in rows), default=0)
    lines = ["# Method search", "",
             f"Updated {time.strftime('%Y-%m-%d %H:%M:%S')}.", "",
             *(["**Run under --force.** The search is frozen; see reports/decisions.md.",
                ""] if FORCED else []),
             "Held: best fifth of the scan for one year, equal weight, yearly rebalance.",
             "Costs: 10 basis points a side on the names that change, so turnover x 20 bp.",
             "Ranked by the weaker half of the sample, so one hot stretch cannot win.",
             f"Years skipped for a basket under {MIN_HOLDINGS} names: {skipped}.",
             "",
             "| Method | Spread before | Spread after | Turnover a year | Trades | Years beaten (after) | 2010-17 | 2018-25 |",
             "|---|---|---|---|---|---|---|---|"]
    for r in top:
        lines.append(f"| {r['method']} | {r['spread']:+.1f}% | {r['net_spread']:+.1f}% | "
                     f"{r['turnover']:.0f}% | {r['trades']} | {r['beat_net']}/{r['years']} | "
                     f"{r['first_net']:+.1f}% | {r['second_net']:+.1f}% |")
    lines += ["", "## Ten best after costs", "",
              "| Method | Spread after | Spread before | Cost paid | Years beaten (after) |",
              "|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["net_spread"], reverse=True)[:10]:
        paid = r["spread"] - r["net_spread"]
        lines.append(f"| {r['method']} | {r['net_spread']:+.1f}% | {r['spread']:+.1f}% | "
                     f"{paid:.1f} pts | {r['beat_net']}/{r['years']} |")
    lines += ["", extra]
    REPORT.write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loops", type=int, default=3, help="random-weight rounds")
    ap.add_argument("--draws", type=int, default=400, help="random weight vectors per round")
    ap.add_argument("--seed", type=int, default=7, help="random seed, change it for a new search")
    ap.add_argument("--force", action="store_true", help="run even though the search is frozen")
    args = ap.parse_args()
    global FORCED
    FORCED = bool(args.force)
    if freeze_guard(args.force):
        sys.exit(2)
    d = load(PANEL)
    rng = np.random.default_rng(args.seed)
    random.seed(args.seed)
    rows = []

    # 1. every subset of the six core signals, equal weight
    core = ["book/market", "earnings yield", "gross profit/assets", "Piotroski",
            "accruals", "Ohlson O"]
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
            if s and s["worst_half_net"] > 0:
                label = " + ".join(f"{k}({v:g})" for k, v in weights.items())
                rows.append({**s, "method": label, "kind": "random"})
        write_report(rows, f"Random round {loop + 1} of {args.loops} finished.")

    # 2. how much of the best result is luck?
    best = max(rows, key=lambda r: r["worst_half_net"])
    weights = {}
    for part in best["method"].split(" + "):
        name = part.split("(")[0]
        if name in SIGNALS:
            weights[name] = float(part.split("(")[1].rstrip(")")) if "(" in part else 1.0
    if len(weights) >= 2:
        null = permutation_null(d, weights, 200, rng)
        p_value = float((null >= best["net_spread"]).mean())
        # The basket guard drops the early years, when the member list was thin.
        # Say what the same method scores on every year, so the guard cannot
        # be mistaken for performance.
        loose = evaluate(d, weights, min_holdings=0)
        guard_note = ""
        if loose and loose["years"] > best["years"]:
            guard_note = (f"On all {loose['years']} years, without the basket guard, this method "
                          f"scored {loose['spread']:+.1f}% before costs and "
                          f"{loose['net_spread']:+.1f}% after. The guard removes the years when "
                          f"the member sample was thin, and that flatters the figure.\n\n")
        extra = (f"Best method after costs: {best['method']}.\n\n"
                 f"Spread {best['net_spread']:+.1f}% a year after costs "
                 f"({best['spread']:+.1f}% before), turnover {best['turnover']:.0f}% a year, "
                 f"{best['trades']} trades over {best['years']} years, "
                 f"{best['beat_net']} of {best['years']} years beaten.\n\n"
                 + guard_note +
                 f"Shuffle test over 200 runs: the same ranking on scrambled returns reached "
                 f"{best['net_spread']:+.1f}% or better in {p_value * 100:.0f}% of runs. "
                 f"Lower is better; under 5% means the edge is unlikely to be chance, but this "
                 f"p-value is not corrected for the {len(rows)} methods searched.")
        write_report(rows, extra)
        (ROOT / "reports" / "method_search.json").write_text(
            json.dumps({"best": best, "p_value": p_value}, indent=2))
    print("done:", len(rows), "methods tested")


if __name__ == "__main__":
    main()
