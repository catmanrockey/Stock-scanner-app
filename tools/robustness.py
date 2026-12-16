#!/usr/bin/env python3
"""Test whether the research edge is real, or a lucky draw.

The method search tries many weight mixes and keeps the best one by a fixed
rule: the highest of the two weaker 8-year spreads. That search is a lottery
unless the winner survives three checks:

  1. Bootstrap: resample the years with replacement and see how often the
     compounded spread is still above zero.
  2. Deflated Sharpe: the winner's Sharpe, reduced by the number of methods the
     search actually tried (3,325 on the current search; the tool counts it at
     run time and prints the count). Bailey and Lopez de Prado (2014) give the
     formula.
  3. Walk-forward: pick the weights on old years only, then trade the next years
     with those frozen weights. Repeat with a later split.

Two things are checked here that earlier versions of this report did not say:

  * The saved search table (reports/method_search.csv) was built on an older
    panel. Every candidate is recomputed on today's panel, and the winner is
    chosen from that recomputation, not from the saved number.
  * Ranking can be done across all years together (as method_search did) or
    inside each year (what a live screen does). Both are shown, because the
    answer to the walk-forward test depends on which one you use.

The scoring and the yearly hold copy tools/method_search.py, so a spread here
means the same thing as a spread there.

Usage:
    python3 tools/robustness.py
    python3 tools/robustness.py --check     # hand-worked cases only, no data
"""
import sys
import time
from itertools import combinations
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
PANEL = ROOT / "data" / "panel.csv"
RESULTS = ROOT / "reports" / "method_search.csv"
REPORT = ROOT / "reports" / "robustness.md"
CORE = ["book/market", "earnings yield", "gross profit/assets",
        "Piotroski", "accruals", "Ohlson O"]
SIMPLE_PAIR = {"book/market": 1.0, "gross profit/assets": 1.0}
N_BOOT = 2000
SEED = 7
HALF = 2017          # first half ends here, second half starts the year after

# Every signal in the one shared table. A short list here silently dropped 245
# of the 2,062 grid methods from the deflation variance, including all 14
# published configurations, so the bar came out too low.
from signals import SIGNALS as SIGNALS  # noqa: E402
# The same clip table the search uses, so this engine cannot rank a value that
# the search would have clipped.
CLIP = {"bm": (-0.5, 5.0), "ey": (-200, 200), "gpa": (-1, 2), "sy": (-20, 20),
        "accruals": (-1, 1), "noa": (-3, 3), "roic": (-2, 2), "gp_margin": (-1, 1),
        "altman": (-50, 50), "mom12_1": (-0.9, 5.0), "rev1m": (-0.6, 1.0),
        "max_ret": (0, 0.5), "asset_growth": (-0.9, 3.0), "shares_chg": (-0.9, 1.0),
        "cfo_a": (-1, 1), "fcf_a": (-1, 1)}


# ----------------------------------------------------------------- the panel
def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path).dropna(subset=["fwd"]).copy()
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in CLIP.items():
        d[col] = d[col].clip(lo, hi)
    return d


def score_frame(d: pd.DataFrame, weights: dict, by_year: bool = False) -> pd.Series:
    """Weighted mean of rank percentiles, 0 to 1.

    by_year=False ranks every row against every other row in the frame, which is
    what tools/method_search.py does. by_year=True ranks inside each year, which
    is what a screen does: on one day you can only compare the names you see.
    """
    parts = []
    for name, w in weights.items():
        col, higher = SIGNALS[name]
        s = pd.to_numeric(d[col], errors="coerce")
        r = s.groupby(d["year"]).rank(pct=True) if by_year else s.rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r * w)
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
        # The same floor the search uses: a basket under 8 names is not a test.
        # Without it a year could be scored on 6 names here and skipped there.
        if k < 8:
            continue
        pick = g.nlargest(k, "_s")
        out.append((int(y), float(pick.fwd.mean()), float(g.fwd.mean()), len(pick)))
    return out


def _growth(returns) -> float:
    if not len(returns):
        return 0.0
    return float(np.prod([1 + r for r in returns]) ** (1 / len(returns)) - 1)


def half_spread(rows, first: bool) -> float:
    part = [r for r in rows if (r[0] <= HALF if first else r[0] > HALF)]
    if not part:
        return 0.0
    return (_growth([r[1] for r in part]) - _growth([r[2] for r in part])) * 100


def evaluate(d: pd.DataFrame, weights: dict, by_year: bool = False) -> dict:
    """Every number a row needs, from one pass over the years."""
    rows = yearly(d, score_frame(d, weights, by_year=by_year))
    if not rows:
        return {}
    x = pd.Series({r[0]: (r[1] - r[2]) * 100.0 for r in rows}).sort_index()
    first, second = half_spread(rows, True), half_spread(rows, False)
    return {
        "rows": rows, "x": x,
        "cagr": _growth([r[1] for r in rows]) * 100,
        "universe": _growth([r[2] for r in rows]) * 100,
        "spread": (_growth([r[1] for r in rows]) - _growth([r[2] for r in rows])) * 100,
        "beat": sum(1 for r in rows if r[1] > r[2]), "years": len(rows),
        "first": first, "second": second, "worst": min(first, second),
        "mean_year": float(x.mean()),
    }


def spread_stats(rows) -> dict:
    """Compatibility helper: the same numbers from a yearly() result."""
    if not rows:
        return {}
    p, u = _growth([r[1] for r in rows]), _growth([r[2] for r in rows])
    first = [r for r in rows if r[0] <= HALF]
    second = [r for r in rows if r[0] > HALF]

    def sp(part):
        return (_growth([r[1] for r in part]) - _growth([r[2] for r in part])) * 100

    return {"cagr": p * 100, "universe": u * 100, "spread": (p - u) * 100,
            "beat": sum(1 for r in rows if r[1] > r[2]), "years": len(rows),
            "first": sp(first), "second": sp(second),
            "worst": min(sp(first), sp(second))}


def parse_weights(label: str) -> dict:
    """'book/market(2) + Piotroski(0.5)' -> {'book/market': 2.0, ...}"""
    out = {}
    for part in str(label).split(" + "):
        part = part.strip()
        name = part.split("(")[0].strip()
        if name not in SIGNALS:
            continue
        try:
            w = float(part.split("(")[1].rstrip(")"))
        except (IndexError, ValueError):
            w = 1.0
        out[name] = w
    return out


# ------------------------------------------------------------------ statistics
def sharpe(x: pd.Series) -> float:
    sd = x.std(ddof=1) if len(x) > 2 else np.nan
    if not np.isfinite(sd) or sd == 0:
        return float("nan")
    return float(x.mean() / sd)


def deflated_sharpe(sr: float, x: pd.Series, n_trials: int, var_sr: float):
    """Probability the observed Sharpe beats the best of n_trials lucky draws.

    Bailey and Lopez de Prado (2014), "The Deflated Sharpe Ratio". The figure
    is NOT the chance that the true Sharpe is above zero: it is the chance it
    sits above the bar that n_trials zero-skill trials would reach by luck.
    """
    t = len(x)
    if not np.isfinite(sr) or t < 3 or not np.isfinite(var_sr) or var_sr <= 0 or n_trials < 2:
        return float("nan"), float("nan")
    nd = NormalDist()
    gamma = 0.5772156649          # Euler-Mascheroni
    sr0 = np.sqrt(var_sr) * ((1 - gamma) * nd.inv_cdf(1 - 1 / n_trials)
                             + gamma * nd.inv_cdf(1 - 1 / (n_trials * np.e)))
    skew = float(x.skew()) if len(x) > 3 else 0.0
    kurt = float(x.kurt() + 3.0) if len(x) > 3 else 3.0
    denom = np.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr ** 2))
    return float(nd.cdf((sr - sr0) * np.sqrt(t - 1) / denom)), float(sr0)


def bootstrap(x: pd.Series, seed: int, runs: int = N_BOOT):
    """5th and 95th percentile of the COMPOUNDED spread, and the share above 0.

    Resampling the years and averaging would describe the mean year, while the
    table shows a compounded spread. This resamples the years and recompounds,
    so the interval belongs to the number beside it.
    """
    rng = np.random.default_rng(seed)
    draws = rng.choice(x.values, size=(runs, len(x)), replace=True)
    comp = (np.prod(1 + draws / 100.0, axis=1) ** (1.0 / draws.shape[1]) - 1) * 100
    return float(np.percentile(comp, 5)), float(np.percentile(comp, 95)), float((comp > 0).mean())


# ---------------------------------------------------------------- the search
def trial_sharpes(d: pd.DataFrame, labels: list[str]) -> np.ndarray:
    out = []
    for label in labels:
        w = parse_weights(label)
        if not w:
            continue
        e = evaluate(d, w)
        if e and e["years"] >= 5:
            v = sharpe(e["x"])
            if np.isfinite(v):
                out.append(v)
    return np.array(out)


def rebuild_table(d: pd.DataFrame, labels: list[str]) -> pd.DataFrame:
    """Every saved method, recomputed on today's panel."""
    rows = []
    for label in labels:
        w = parse_weights(label)
        if not w:
            continue
        e = evaluate(d, w)
        if not e:
            continue
        rows.append({"method": label, "spread": e["spread"], "first": e["first"],
                     "second": e["second"], "worst": e["worst"]})
    return pd.DataFrame(rows)


def fit_weights(train: pd.DataFrame, by_year: bool = False) -> tuple[dict, float]:
    """Best equal-weight mix on the training years only, by plain spread."""
    best, best_spread = {}, -1e9
    for k in range(1, len(CORE) + 1):
        for combo in combinations(CORE, k):
            w = {c: 1.0 for c in combo}
            e = evaluate(train, w, by_year=by_year)
            if e and e["spread"] > best_spread:
                best, best_spread = w, e["spread"]
    return best, best_spread


def walk_forward(d: pd.DataFrame, by_year: bool = False) -> list[dict]:
    splits = [("2010-2016", 2016, "2017-2020", 2017, 2020),
              ("2010-2020", 2020, "2021-2025", 2021, 2025)]
    out = []
    for train_label, train_end, test_label, test_start, test_end in splits:
        train = d[d["year"] <= train_end]
        test = d[(d["year"] >= test_start) & (d["year"] <= test_end)]
        w, train_spread = fit_weights(train, by_year=by_year)
        e = evaluate(test, w, by_year=by_year)
        out.append({"train": train_label, "test": test_label,
                    "weights": " + ".join(w) or "none",
                    "train_spread": train_spread,
                    "test_spread": e.get("spread", float("nan")),
                    "test_beat": e.get("beat", 0),
                    "test_years": e.get("years", 0),
                    "by_year": by_year})
    return out


# ------------------------------------------------------------------ self test
def _check() -> int:
    """Hand-worked cases. No panel, no network. Exit 1 on any wrong number."""
    fails = []

    def same(label, got, want, tol=1e-9):
        if want is None:
            ok = not np.isfinite(got)
        else:
            ok = np.isfinite(got) and abs(got - want) <= tol
        if not ok:
            fails.append(f"{label}: got {got!r}, want {want!r}")

    # parse_weights
    w = parse_weights("book/market(2) + Piotroski(0.5) + accruals(1)")
    same("parse weights", sum(w.values()), 3.5)
    same("parse weight value", w.get("Piotroski", np.nan), 0.5)

    # Sharpe of a series with mean 2 and sd 1: sd(ddof=1) of [1,2,3] is 1
    same("sharpe [1,2,3]", sharpe(pd.Series([1.0, 2.0, 3.0])), 2.0)

    # Compounded spread of +10% every year for 2 years is +10%, not +20%
    x2 = pd.Series([10.0, 10.0])
    same("bootstrap repeat 5th", bootstrap(x2, SEED)[0], 10.0, 1e-9)
    same("bootstrap repeat share", bootstrap(x2, SEED)[2], 1.0)

    # Bootstrap of +10, -10, +10, -10 resamples the years: every draw is the
    # geometric mean of four picks, so the answer cannot exceed +10%.
    x4 = pd.Series([10.0, -10.0, 10.0, -10.0])
    lo, hi, share = bootstrap(x4, SEED)
    if not (lo <= hi <= 10.0 + 1e-9 and 0 < share < 1):
        fails.append(f"bootstrap bounds: {lo}, {hi}, {share}")

    # Deflated Sharpe, worked by hand: one series, N=2, var=1
    x = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    sr = sharpe(x)
    nd, g = NormalDist(), 0.5772156649
    sr0 = 1.0 * ((1 - g) * nd.inv_cdf(0.5) + g * nd.inv_cdf(1 - 1 / (2 * np.e)))
    sk, ku = x.skew(), x.kurt() + 3
    want = nd.cdf((sr - sr0) * np.sqrt(4) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
    same("deflated hand", deflated_sharpe(sr, x, 2, 1.0)[0], want)
    same("deflated bar", deflated_sharpe(sr, x, 2, 1.0)[1], sr0)
    # More trials cannot raise the score for the same Sharpe.
    if not deflated_sharpe(sr, x, 200, 1.0)[0] < deflated_sharpe(sr, x, 2, 1.0)[0]:
        fails.append("deflated: 200 trials scored better than 2")

    # Halves: the picks make 10% a year, the universe 0%, so the spread is
    # 10 points in both halves (a difference of growth rates, not a growth).
    rows = [(y, 0.10, 0.0, 10) for y in range(2010, 2026)]
    same("first half", half_spread(rows, True), 10.0, 1e-9)
    same("second half", half_spread(rows, False), 10.0, 1e-9)
    # A flat method has no spread, and the two halves must split at 2017/2018.
    same("flat first half", half_spread([(2017, 0.05, 0.05, 10)], True), 0.0, 1e-12)
    same("2017 is not in the second half", half_spread([(2017, 0.05, 0.05, 10)], False), 0.0, 1e-12)
    same("one-sided half is zero, not NaN", half_spread([(2020, 0.1, 0.0, 10)], True), 0.0, 1e-12)

    for f in fails:
        print("FAIL", f)
    print(f"robustness_check: {'PASS' if not fails else 'FAIL'} ({len(fails)} failed)")
    return 1 if fails else 0


# ----------------------------------------------------------------------- main
def main() -> None:
    d = load(PANEL)
    saved = pd.read_csv(RESULTS)
    # Five labels appear twice with identical numbers. They are one method, so
    # they are counted once here, and the count is stated in the report.
    labels = saved["method"].astype(str).drop_duplicates().tolist()
    saved_pick = str(saved.sort_values("worst_half", ascending=False).iloc[0]["method"])

    rebuilt = rebuild_table(d, labels)
    winner = str(rebuilt.sort_values("worst", ascending=False).iloc[0]["method"])

    # How far the saved table has drifted from a recomputation on today's panel.
    saved_unique = saved.drop_duplicates("method")[["method", "spread"]]
    merged = rebuilt.merge(saved_unique.rename(columns={"spread": "saved_spread"}),
                           on="method", how="inner")
    gap = (merged["spread"] - merged["saved_spread"]).abs()
    drift = {"n": int(len(merged)), "close": int((gap <= 0.05).sum()),
             "mean": float(gap.mean()) if len(gap) else float("nan"),
             "worst": float(gap.max()) if len(gap) else float("nan"),
             "moved": int((gap > 0.5).sum())}

    # Every method the project tried is counted in the deflation, not only the
    # ones this script can rebuild: the search that picked the winner looked at
    # the whole grid, so the bar must cover the whole grid.
    n_trials = len(saved)
    # The grid is not the whole search. The subset pass and the random rounds
    # also count, and the deflation bar is wrong if they are left out.
    trial_info: dict = {}
    try:
        import method_search as ms_mod
        trial_info = ms_mod.trial_count()
        n_trials = max(n_trials, trial_info["total"])
    except Exception:
        pass
    try:
        n_trials = max(n_trials, len(pd.read_csv(REPORTS / "factor_lab.csv")))
    except Exception:
        pass
    # Bailey-Lopez de Prado want the spread of Sharpes across the trials that
    # were tried, not across the ones still standing. The saved table dropped
    # every mix whose weaker half was negative, so its spread is too narrow and
    # its deflation bar too low. The grid in factor_lab.csv holds every method,
    # so its spread is the one to use. Both are printed.
    trials = trial_sharpes(d, labels)
    grid_labels: list[str] = []
    try:
        grid_labels = (pd.read_csv(REPORTS / "factor_lab.csv")["label"]
                       .astype(str).drop_duplicates().tolist())
    except Exception as exc:
        print(f"factor_lab.csv not read for the deflation bar: {type(exc).__name__}")
    trials_all = trial_sharpes(d, grid_labels) if grid_labels else trials
    if len(trials_all) <= len(trials):
        trials_all = trials
    var_sr = float(np.var(trials_all, ddof=1)) if len(trials_all) > 2 else float("nan")
    var_kept = float(np.var(trials, ddof=1)) if len(trials) > 2 else float("nan")

    # The name says which search. "Best of the search" meant the 473-row table
    # here and the 2,062-method grid in data/figures.json, so one phrase carried
    # two methods and two numbers.
    # When the recomputation and the saved table pick the same method, one row
    # is enough: two identical rows read as two results.
    if winner == saved_pick:
        cases = [(f"Best of the frozen 473-row table (recomputed; the saved pick agrees)", winner)]
    else:
        cases = [("Best of the frozen 473-row table (recomputed)", winner),
                 ("Saved pick from the table", saved_pick)]
    cases.append(("Simple value pair", "book/market + gross profit/assets"))
    rows_out = []
    for i, (name, label) in enumerate(cases):
        w = parse_weights(label)
        if not w:
            continue
        pooled = evaluate(d, w)
        by_year = evaluate(d, w, by_year=True)
        lo, hi, above = bootstrap(pooled["x"], SEED + i)
        sr = sharpe(pooled["x"])
        dsr, sr0 = deflated_sharpe(sr, pooled["x"], n_trials, var_sr)
        rows_out.append({"name": name, "label": label, "e": pooled, "by_year": by_year,
                         "boot": (lo, hi, above), "sharpe": sr, "sr0": sr0, "dsr": dsr})

    walk = walk_forward(d)
    walk_year = walk_forward(d, by_year=True)

    def window_ok(r):
        return np.isfinite(r["test_spread"]) and r["test_spread"] > 0 and r["test_beat"] * 2 > r["test_years"]

    checks = {
        "bootstrap": rows_out[0]["boot"][2] >= 0.95,
        "deflated": np.isfinite(rows_out[0]["dsr"]) and rows_out[0]["dsr"] >= 0.95,
        "walk_forward": all(window_ok(r) for r in walk),
    }
    survived = all(checks.values())

    best = rows_out[0]
    out = ["# Robustness check", "",
           f"Run {time.strftime('%Y-%m-%d %H:%M')} on {len(d):,} company-years, "
           f"{d['ticker'].nunique()} names, {int(d['year'].min())}-{int(d['year'].max())}.", "",
           "Held: best fifth, equal weight, one year. **Spread is in points a year** "
           "(the picked fifth's yearly growth minus the average member's, compounded). "
           "Mean year is the plain average of the yearly gaps, so it is higher.", "",
           "Ranks are taken across all years together, as tools/method_search.py does. "
           "The section on the ranking basis shows what changes when each year is ranked "
           "on its own, which is what a screen does.", ""]

    out += ["| Portfolio | Spread (pts) | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | "
            "Sharpe | Deflated |", "|---|---|---|---|---|---|---|---|"]
    for r in rows_out:
        e = r["e"]
        out.append(f"| {r['name']} | {e['spread']:+.1f} | {e['beat']}/{e['years']} | "
                   f"{e['mean_year']:+.1f} | {r['boot'][0]:+.1f} to {r['boot'][1]:+.1f} | "
                   f"{r['boot'][2] * 100:.0f}% | {r['sharpe']:.2f} | {r['dsr'] * 100:.0f}% |")

    out += ["", f"The bootstrap resamples the {len(rows_out[0]['e']['x'])} years, {N_BOOT:,} times, "
                "seed fixed, and recompounds each draw, so the interval belongs to the "
                "compounded spread.", ""]

    out += ["## Where the winner comes from", "",
            f"The saved table holds {len(saved)} rows ({len(labels)} distinct methods). It does "
            f"not match a recomputation on the current panel, so either the panel or the scoring "
            f"code changed after the table was written. Recomputed, {drift['close']} of "
            f"{drift['n']} methods are within 0.05 points of their saved spread, the mean gap is "
            f"{drift['mean']:.2f} and the largest is {drift['worst']:.2f}; {drift['moved']} moved "
            f"by more than half a point.",
            "",
            f"So the winner is chosen from the recomputation, by the frozen rule (the highest of "
            f"the two weaker 8-year spreads), not from the saved number. That winner is "
            f"**{winner}**, with halves {rebuilt.set_index('method').loc[winner, 'first']:+.1f} "
            f"and {rebuilt.set_index('method').loc[winner, 'second']:+.1f} points. The saved "
            f"table's own pick was {saved_pick}, which recomputes to halves "
            f"{rebuilt.set_index('method').loc[saved_pick, 'first']:+.1f} and "
            f"{rebuilt.set_index('method').loc[saved_pick, 'second']:+.1f}. Both are in the table "
            f"above so the difference cannot pass unseen.",
            ""]

    sd_all = np.sqrt(var_sr) if np.isfinite(var_sr) else float("nan")
    sd_kept = np.sqrt(var_kept) if np.isfinite(var_kept) else float("nan")
    grid_total = len(grid_labels) if grid_labels else len(trials_all)
    unread = max(0, grid_total - len(trials_all))
    extra_trials = max(0, n_trials - grid_total)
    out += [f"Methods tried in the search: {n_trials:,}. Spread of the Sharpe across the "
            f"{len(trials_all):,} grid methods this script could rebuild"
            + (f" ({unread:,} of the {grid_total:,} grid rows have no readable weights or fewer "
               f"than 5 years)" if unread else "")
            + (f"; the remaining {extra_trials:,} trials are the subset and random "
               f"mixes whose labels are not in the grid table" if grid_labels and n_trials > grid_total else "")
            + f": {sd_all:.2f}; across the {len(trials)} "
            f"methods that survived their two halves: {sd_kept:.2f}. The deflation bar uses the "
            f"wider spread, because the search looked at every method: a Sharpe of "
            f"{best['sr0']:.2f} against the winner's {best['sharpe']:.2f}. Deflated is the chance "
            f"the winner clears that bar, not the chance its true Sharpe is above zero.", ""]

    out += ["## Ranking basis", "",
            "| Portfolio | Spread, all years pooled | Spread, each year ranked alone |", "|---|---|---|"]
    for r in rows_out:
        out.append(f"| {r['name']} | {r['e']['spread']:+.1f} | {r['by_year']['spread']:+.1f} |")
    out += ["", "Pooling compares a 2010 name with a 2025 name, which no live screen can do. "
                "The pooled column is kept because the frozen record was measured that way.", ""]

    out += ["## Walk-forward", "",
            "| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |",
            "|---|---|---|---|---|---|"]
    for r in walk:
        out.append(f"| {r['train']} | {r['test']} | {r['weights']} | {r['train_spread']:+.1f} | "
                   f"{r['test_spread']:+.1f} | {r['test_beat']}/{r['test_years']} |")
    out += ["", "With each year ranked on its own:", "",
            "| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |",
            "|---|---|---|---|---|---|"]
    for r in walk_year:
        out.append(f"| {r['train']} | {r['test']} | {r['weights']} | {r['train_spread']:+.1f} | "
                   f"{r['test_spread']:+.1f} | {r['test_beat']}/{r['test_years']} |")

    good = [r for r in walk if window_ok(r)]
    good_year = [r for r in walk_year if window_ok(r)]
    out += ["", "## Verdict", ""]
    if survived:
        out.append("The edge survives all three checks under the pooled ranking: the bootstrap "
                   "stays above zero, the deflated Sharpe clears the bar for every method tried, "
                   "and the frozen weights still beat the average member out of sample.")
    else:
        failed = [k for k, ok in checks.items() if not ok]
        out.append("The edge does not clear every check. Failed: " + ", ".join(failed) + ".")
        out.append("")
        out.append(f"- Bootstrap: **{'passes' if checks['bootstrap'] else 'fails'}**. "
                   f"{best['boot'][2] * 100:.0f}% of resamples keep the winner above zero, and the "
                   f"range is {best['boot'][0]:+.1f} to {best['boot'][1]:+.1f} points a year.")
        detail = "; ".join(f"{r['test']} {r['test_spread']:+.1f} points, {r['test_beat']}/{r['test_years']} years"
                           for r in walk)
        detail_year = "; ".join(f"{r['test']} {r['test_spread']:+.1f} points, {r['test_beat']}/{r['test_years']} years"
                                for r in walk_year)
        out.append(f"- Walk-forward: **passes in {len(good)} of {len(walk)} windows** with pooled ranks "
                   f"({detail}). Ranking each year on its own gives {len(good_year)} of "
                   f"{len(walk_year)} ({detail_year})."
                   + (" One of the two windows fails either way, so the out-of-sample test is not "
                      "passed." if len(good) < len(walk) else ""))
        out.append(f"- Deflated Sharpe: **{'passes' if checks['deflated'] else 'fails'}**. With "
                   f"{n_trials:,} methods counted, the bar is a Sharpe of {best['sr0']:.2f}. The "
                   f"winner reaches {best['sharpe']:.2f}, so the deflated score is "
                   f"{best['dsr'] * 100:.0f}%, {'' if checks['deflated'] else 'below '}the 95% bar.")
        if len(rows_out) > 2:
            pair = rows_out[2]["e"]
            out.append("")
            out.append(f"The simple value pair is not the answer either: Sharpe "
                       f"{rows_out[2]['sharpe']:.2f}, deflated {rows_out[2]['dsr'] * 100:.0f}%, "
                       f"spread {pair['spread']:+.1f} points. Read it as: the signals are worth "
                       f"keeping, but the size of the edge is not established.")

    n_years = int(d["year"].nunique())
    out += ["", f"Caveats: {n_years} yearly observations, so the range is wide. Costs are not "
                "included in this file. The panel starts in 2010, so the panel years are the "
                "whole record. The search table is frozen, but the panel under it has been "
                "rebuilt since, which is why the winner is recomputed here."]
    REPORT.write_text("\n".join(out) + "\n")

    for r in rows_out:
        e = r["e"]
        print(f"{r['name']}: spread {e['spread']:+.1f} pts/yr, beaten {e['beat']}/{e['years']}, "
              f"bootstrap {r['boot'][0]:+.1f} to {r['boot'][1]:+.1f} ({r['boot'][2] * 100:.0f}%), "
              f"Sharpe {r['sharpe']:.2f}, deflated {r['dsr'] * 100:.0f}% "
              f"(bar {r['sr0']:.2f})")
    for r in walk:
        print(f"walk-forward {r['train']} -> {r['test']}: {r['test_spread']:+.1f} pts/yr, "
              f"beaten {r['test_beat']}/{r['test_years']} | by year: ", end="")
        yr = next(y for y in walk_year if y["test"] == r["test"])
        print(f"{yr['test_spread']:+.1f}, beaten {yr['test_beat']}/{yr['test_years']}")
    print("verdict:", "survives" if survived else "does not survive", checks)
    print("wrote", REPORT.relative_to(ROOT))


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(_check())
    main()
