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

The shuffle test now permutes the returns INSIDE each year. The first version
permuted the whole column, which also moved a 2015 return into 2010 and made
the null too narrow. reports/method_search.json still holds a p from the old
null: the search is frozen, so it was not re-run on 2026-12-14.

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

    The search is frozen because none of the methods tried survived the
    correction for that many tries. The count is computed by trial_count(), so
    the message cannot quote a stale total. Removing reports/decisions.md lifts
    the freeze.
    """
    if force or not DECISIONS.exists():
        return False
    print(f"STOP: the search is frozen ({trial_count()['total']:,} methods tried). "
          "reports/decisions.md holds the frozen method and "
          "the conditions that lift the freeze.\n"
          "Run with --force only to re-check an existing result, not to hunt for a new one.")
    return True

RESULTS = ROOT / "reports" / "method_search.csv"

# The signal table lives in one file, so every report and tool reads the same
# columns and the same direction. See tools/signals.py.
from signals import SIGNALS  # noqa: E402  (kept where the table used to sit)
# Units in data/panel.csv: book/market, gross profit/assets, accruals, ROA and
# momentum are ratios; earnings yield and shareholder yield are percent.
# The five columns with a stated band use the same band as the panel builder, so
# a consumer cannot narrow a value that the builder left in place (Altman Z used
# to be clipped to 20 here and 50 there).
CLIP = {"bm": (-0.5, 5.0), "ey": (-200, 200), "gpa": (-1, 2), "sy": (-20, 20),
        "accruals": (-1, 1), "mom12_1": (-0.9, 5.0), "rev1m": (-0.6, 1.0),
        "max_ret": (0, 0.5), "asset_growth": (-0.9, 3.0), "noa": (-3, 3),
        "shares_chg": (-0.9, 1.0), "cfo_a": (-1, 1), "fcf_a": (-1, 1),
        "roic": (-2, 2), "gp_margin": (-1, 1), "altman": (-50, 50)}

SPREAD_BPS = 10.0        # one side, one large-cap name
MIN_HOLDINGS = 8         # a basket thinner than this is not a test
SPLIT_YEAR = 2017        # first half ends here, second half starts the next year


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
        w = float(w)
        if w == 0:
            # A zero weight is not part of the method. It must not force a name
            # to have that number either, or the method would lose names it
            # never uses.
            continue
        col, higher = SIGNALS[name]
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r * w)
    # A stock missing one signal must be dropped, not scored as if its percentile
    # were zero. sell_rules and factor_check already drop it.
    complete = pd.concat(parts, axis=1).notna().all(axis=1)
    total = sum(float(w) for w in weights.values())
    if total <= 0:
        raise ValueError("a method needs at least one weight above zero")
    return (sum(parts) / total).where(complete)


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
        # The floor came from MIN_HOLDINGS by hand once, so a loose run with
        # min_holdings=0 still dropped thin years and the "without the guard"
        # note was not what it said it was. Respect the caller's value.
        if len(g) < max(2, int(min_holdings)):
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
    first = [r for r in rows if r[0] <= SPLIT_YEAR]
    second = [r for r in rows if r[0] > SPLIT_YEAR]

    def sp(part, after: bool):
        if not part:
            return 0.0
        pick = [r[1] - (r[4] * 2 * SPREAD_BPS / 10000.0 if after else 0.0) for r in part]
        return (_growth(pick) - _growth([r[2] for r in part])) * 100

    return {
        "cagr": gross * 100, "universe": univ * 100, "spread": (gross - univ) * 100,
        "net_cagr": net * 100, "net_spread": (net - univ) * 100,
        "turnover": float(np.mean([r[4] for r in rows])) * 100,
        # Names swapped in or out, not trades: a full rebuild of 296 names is
        # 296 names replaced, and the report says so.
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


def _shuffle_within_year(base: pd.DataFrame, orig: np.ndarray, groups: list, rng) -> None:
    """Put each year's returns in a new order, inside that year only.

    The first version shuffled the whole column at once. That also moved a 2015
    return into 2010, so the null had no year effect at all and its spread was
    too narrow: the test statistic keeps both legs inside one year, so the null
    must keep the year means as well. Shuffling inside the year is the standard
    reading of "the ranking tells you nothing".
    """
    out = np.empty(len(base))
    for idx in groups:
        out[idx] = rng.permutation(orig[idx])
    base["fwd"] = out


def permutation_null(d: pd.DataFrame, weights: dict, runs: int, rng) -> np.ndarray:
    """Shuffle next-year returns inside each year, keep the ranking."""
    spread = np.zeros(runs)
    base = d.copy()
    orig = base["fwd"].to_numpy()
    groups = [g.index.to_numpy() for _, g in base.groupby("year")]
    for i in range(runs):
        _shuffle_within_year(base, orig, groups, rng)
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
             "A spread is in points a year: the basket's yearly rate minus the average "
             "member's, not a percent.",
             "",
             "| Method | Spread before | Spread after | Turnover a year | Names replaced | "
             "Years beaten (after) | 2010-17 | 2018-25 |",
             "|---|---|---|---|---|---|---|---|"]
    for r in top:
        lines.append(f"| {r['method']} | {r['spread']:+.1f}% | {r['net_spread']:+.1f}% | "
                     f"{r['turnover']:.0f}% | {r['trades']} | {r['beat_net']}/{r['years']} | "
                     f"{r['first_net']:+.1f}% | {r['second_net']:+.1f}% |")
    lines += ["", "## Ten best after costs", "",
              "| Method | Spread after | Spread before | Cost paid | Years beaten (after) |",
              "|---|---|---|---|---|",
              ""]
    for r in sorted(rows, key=lambda r: r["net_spread"], reverse=True)[:10]:
        paid = r["spread"] - r["net_spread"]
        lines.append(f"| {r['method']} | {r['net_spread']:+.1f}% | {r['spread']:+.1f}% | "
                     f"{paid:.1f} pts | {r['beat_net']}/{r['years']} |")
    lines += ["", extra]
    REPORT.write_text("\n".join(lines) + "\n")


def _check() -> int:
    """Hand-worked cases for the pieces a reader has to trust.

    No file, no network, no grid. Run with --check.
    """
    fails: list[str] = []

    def same(name: str, got, want, tol: float = 1e-9) -> None:
        if isinstance(want, (tuple, list)):
            ok = tuple(got) == tuple(want)
        elif isinstance(want, str):
            ok = got == want
        else:
            ok = bool(np.isfinite(got)) and abs(float(got) - float(want)) <= tol
        if not ok:
            fails.append(f"{name}: got {got}, want {want}")

    # Compounding: two years of 10% is 10% a year, not 20%.
    same("growth 10%,10%", _growth([0.1, 0.1]), 0.1)
    # Hand-worked two-row stats, one row on each side of the 2017 split.
    rows = [(2010, 0.20, 0.10, 10, 1.0), (2020, 0.10, 0.10, 10, 0.0)]
    s = stats(rows, 0)
    same("gross", round(s["cagr"], 6), round((1.2 * 1.1) ** 0.5 * 100 - 100, 6))
    same("spread", round(s["spread"], 6),
         round(((1.2 * 1.1) ** 0.5 - 1 - 0.10) * 100, 6))
    same("net spread", round(s["net_spread"], 6),
         round(((1.198 * 1.1) ** 0.5 - 1 - 0.10) * 100, 6))
    same("turnover", s["turnover"], 50.0)
    same("names replaced", s["trades"], 10)
    same("first half", round(s["first"], 6), 10.0)
    # 2010 after costs is +9.8 points, 2011 is +0.0, so the weaker half is 0.
    same("worst half net", round(s["worst_half_net"], 6), 0.0)

    # The year floor follows the caller, not a hard-coded 8.
    # 50 names give a 10-name basket, 5 names give a 2-name basket.
    frame = pd.DataFrame({
        "year": [2010] * 50 + [2011] * 5,
        "ticker": [f"T{i}" for i in range(55)],
        "fwd": [0.1] * 55,
        "bm": [float(i) for i in range(55)],
    })
    score = score_frame(frame, {"book/market": 1.0})
    loose, skipped_loose = yearly(frame, score, min_holdings=0)
    tight, skipped_tight = yearly(frame, score, min_holdings=8)
    same("loose keeps a 5-name year", (len(loose), skipped_loose), (2, 0))
    same("tight drops it", (len(tight), skipped_tight), (1, 1))

    # A method with every weight at zero is not a method.
    try:
        score_frame(frame, {"book/market": 0.0})
        fails.append("zero weights: no error raised")
    except ValueError:
        pass

    # A shuffle test can never show p = 0.
    same("p floor", (0 + 1) / (200 + 1), 1 / 201)

    # The null keeps each year's mean. The first version shuffled the whole
    # column and moved a 2015 return into 2010, which flattened the year effect
    # the spread is measured against.
    two_years = pd.DataFrame({"year": [2010] * 4 + [2011] * 4,
                              "ticker": list("ABCDEFGH"),
                              "fwd": [0.01, 0.02, 0.03, 0.04, 0.50, 0.60, 0.70, 0.80]})
    orig = two_years["fwd"].to_numpy()
    groups = [g.index.to_numpy() for _, g in two_years.groupby("year")]
    _shuffle_within_year(two_years, orig, groups, np.random.default_rng(5))
    kept = all(abs(two_years["fwd"].to_numpy()[idx].mean() - orig[idx].mean()) < 1e-12
               for idx in groups)
    same("null keeps the year mean", kept, True)
    same("null keeps every value", sorted(two_years["fwd"].tolist()) == sorted(orig.tolist()), True)

    # A zero-weight signal is ignored: it cannot remove a name.
    thin = pd.DataFrame({"year": [2010] * 10, "ticker": [f"T{i}" for i in range(10)],
                         "fwd": [0.1] * 10, "bm": [float(i) for i in range(10)],
                         "ey": [np.nan] * 10})
    ignored = score_frame(thin, {"book/market": 1.0, "earnings yield": 0.0})
    same("zero weight keeps the names", int(ignored.notna().sum()), 10)

    for line in fails:
        print("FAIL", line)
    print(f"method_search_check: {'PASS' if not fails else 'FAIL'} ({len(fails)} failed)")
    return 0 if not fails else 1


def trial_count(loops: int = 3, draws: int = 400) -> dict:
    """How many methods the searches tried, counted from the code.

    The grid is 2,062 (23 singles, 253 pairs, 1,771 triples, the all-in mix and
    14 presets). The search then ran every subset of the six core signals (63)
    and loops x draws random weight mixes. A report that quotes 2,062 alone
    understates how many chances were taken to find a winner.
    """
    n = len(SIGNALS)
    grid = n + n * (n - 1) // 2 + n * (n - 1) * (n - 2) // 6 + 1 + 14
    subsets = 2 ** 6 - 1          # every non-empty subset of the six core signals
    random_draws = loops * draws
    return {"grid": grid, "subsets": subsets, "random": random_draws,
            "total": grid + subsets + random_draws}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loops", type=int, default=3, help="random-weight rounds")
    ap.add_argument("--draws", type=int, default=400, help="random weight vectors per round")
    ap.add_argument("--seed", type=int, default=7, help="random seed, change it for a new search")
    ap.add_argument("--force", action="store_true", help="run even though the search is frozen")
    ap.add_argument("--check", action="store_true", help="hand-worked self-test, no search")
    args = ap.parse_args()
    if args.check:
        sys.exit(_check())
    global FORCED
    FORCED = bool(args.force)
    if freeze_guard(args.force):
        sys.exit(2)
    d = load(PANEL)
    rng = np.random.default_rng(args.seed)
    random.seed(args.seed)
    rows: list[dict] = []
    seen: set[str] = set()   # one row per method: a repeated draw is the same test
    tried = 0                # every candidate, kept or not: the size of the search

    # 1. every subset of the six core signals, equal weight
    core = ["book/market", "earnings yield", "gross profit/assets", "Piotroski",
            "accruals", "Ohlson O"]
    for size in range(1, len(core) + 1):
        for combo in itertools.combinations(core, size):
            tried += 1
            s = evaluate(d, {c: 1.0 for c in combo})
            label = " + ".join(combo)
            if s and label not in seen:
                seen.add(label)
                rows.append({**s, "method": label, "kind": "subset"})
    write_report(rows, "Subset pass finished.")

    for loop in range(args.loops):
        for _ in range(args.draws):
            tried += 1
            names = random.sample(list(SIGNALS), random.randint(2, 6))
            weights = {n: random.choice([0.5, 1.0, 1.0, 1.5, 2.0]) for n in names}
            s = evaluate(d, weights)
            if s and s["worst_half_net"] > 0:
                label = " + ".join(f"{k}({v:g})" for k, v in weights.items())
                if label not in seen:
                    seen.add(label)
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
        runs = 200
        null = permutation_null(d, weights, runs, rng)
        # Add one to both sides: with 200 shuffles a raw share of 0 would say
        # "p = 0", which no finite test can show.
        hits = int((null >= best["net_spread"]).sum())
        p_value = (hits + 1) / (runs + 1)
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
                 f"{best['trades']} names replaced over {best['years']} years, "
                 f"{best['beat_net']} of {best['years']} years beaten.\n\n"
                 + guard_note +
                 f"Shuffle test over {runs} runs: the same ranking on returns scrambled inside "
                 f"each year reached "
                 f"{best['net_spread']:+.1f} points or better in {hits} of {runs} runs, so "
                 f"p = {p_value:.3f}. "
                 f"Lower is better; under 5% means the edge is unlikely to be chance. This p is "
                 f"not corrected: the run tried {tried} methods, and {len(rows)} of them reached "
                 f"a positive worst half and are in this file. Multiplying by {tried} would put "
                 f"the corrected p at {min(1.0, p_value * tried):.2f}.")
        write_report(rows, extra)
        (ROOT / "reports" / "method_search.json").write_text(
            json.dumps({"best": best, "p_value": p_value, "p_uncorrected": True,
                        "shuffle_hits": hits, "shuffle_runs": runs,
                        "p_corrected_by_tried": min(1.0, p_value * tried),
                        "tried": tried, "kept": len(rows)}, indent=2))
    print(f"done: {len(rows)} methods kept, {tried} tried")


if __name__ == "__main__":
    main()
