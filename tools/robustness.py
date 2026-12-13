#!/usr/bin/env python3
"""Test whether the research edge is real, or a lucky draw.

The method search tries about 500 weight mixes and keeps the best one. That
search is a lottery unless the winner survives three checks:

  1. Bootstrap: resample the years with replacement and see how often the mean
     yearly spread is still above zero.
  2. Deflated Sharpe: the winner's Sharpe, reduced by the fact that about 500
     methods were tried. Bailey and Lopez de Prado (2014) give the formula.
  3. Walk-forward: pick the weights on old years only, then trade the next years
     with those frozen weights. Repeat with a later split.

The scoring, the yearly hold and the spread are copied from
tools/method_search.py, so the numbers match that report. The copy is deliberate:
two processes must be able to run side by side without one changing the other.

The script writes reports/robustness.md and prints the same numbers.

Usage:
    python3 tools/robustness.py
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

# name: (column, higher is better) -- same table as method_search.py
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
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "sy": (-20, 20),
        "accruals": (-1, 1)}


def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path).dropna(subset=["fwd"]).copy()
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in CLIP.items():
        d[col] = d[col].clip(lo, hi)
    return d


def score_frame(d: pd.DataFrame, weights: dict) -> pd.Series:
    parts = []
    for name, w in weights.items():
        col, higher = SIGNALS[name]
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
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
        pick = g.nlargest(k, "_s")
        out.append((int(y), float(pick.fwd.mean()), float(g.fwd.mean()), len(pick)))
    return out


def spread_stats(rows) -> dict:
    """Same definitions as method_search.stats: CAGR of the picks minus the universe."""
    if not rows:
        return {}
    p = np.prod([1 + r[1] for r in rows]) ** (1 / len(rows)) - 1
    u = np.prod([1 + r[2] for r in rows]) ** (1 / len(rows)) - 1
    return {"cagr": p * 100, "universe": u * 100, "spread": (p - u) * 100,
            "beat": sum(1 for r in rows if r[1] > r[2]), "years": len(rows)}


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


def yearly_spreads(d: pd.DataFrame, weights: dict) -> pd.Series:
    rows = yearly(d, score_frame(d, weights))
    if not rows:
        return pd.Series(dtype=float)
    return pd.Series({r[0]: (r[1] - r[2]) * 100.0 for r in rows}).sort_index()


def sharpe(x: pd.Series) -> float:
    sd = x.std(ddof=1) if len(x) > 2 else np.nan
    if not np.isfinite(sd) or sd == 0:
        return float("nan")
    return float(x.mean() / sd)


def deflated_sharpe(sr: float, x: pd.Series, n_trials: int, var_sr: float):
    """Probability the true Sharpe is above zero after the trials are counted.

    Bailey and Lopez de Prado (2014), "The Deflated Sharpe Ratio".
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


def bootstrap(x: pd.Series, rng, runs: int = N_BOOT):
    vals = x.values
    draws = rng.choice(vals, size=(runs, len(vals)), replace=True).mean(axis=1)
    return (float(np.percentile(draws, 5)), float(np.percentile(draws, 95)),
            float((draws > 0).mean()))


def fit_weights(train: pd.DataFrame) -> tuple[dict, float]:
    """Best equal-weight mix on the training years only, by plain spread."""
    best, best_spread = {}, -1e9
    for k in range(1, len(CORE) + 1):
        for combo in combinations(CORE, k):
            w = {c: 1.0 for c in combo}
            s = spread_stats(yearly(train, score_frame(train, w)))
            if s and s["spread"] > best_spread:
                best, best_spread = w, s["spread"]
    return best, best_spread


def trial_sharpes(d: pd.DataFrame, labels: list[str]) -> np.ndarray:
    out = []
    for label in labels:
        w = parse_weights(label)
        if not w:
            continue
        x = yearly_spreads(d, w)
        if len(x) >= 5:
            v = sharpe(x)
            if np.isfinite(v):
                out.append(v)
    return np.array(out)


def main() -> None:
    rng = np.random.default_rng(SEED)
    d = load(PANEL)
    table = pd.read_csv(RESULTS)
    best_row = table.sort_values("worst_half", ascending=False).iloc[0]
    best_label = str(best_row["method"])
    cases = [("Best of the search", parse_weights(best_label), best_label),
             ("Simple value pair", dict(SIMPLE_PAIR),
              "book/market + gross profit/assets")]

    # Count every method the project tried, not only the ones this script can
    # recompute. The search that picked the winner looked at the whole grid, so
    # the deflation must pay for the whole grid.
    n_trials = len(table)
    try:
        _grid = pd.read_csv(REPORTS / "factor_lab.csv")
        n_trials = max(n_trials, len(_grid))
    except Exception:
        pass
    trials = None
    rows_out = []
    for name, weights, label in cases:
        if not weights:
            continue
        x = yearly_spreads(d, weights)
        s = spread_stats(yearly(d, score_frame(d, weights)))
        lo, hi, above = bootstrap(x, rng)
        sr = sharpe(x)
        if trials is None:
            trials = trial_sharpes(d, table["method"].astype(str).tolist())
        var_sr = float(np.var(trials, ddof=1)) if len(trials) > 2 else float("nan")
        dsr, sr0 = deflated_sharpe(sr, x, n_trials, var_sr)
        rows_out.append({"name": name, "label": label, "spread": s.get("spread", np.nan),
                         "universe": s.get("universe", np.nan), "beat": s.get("beat", 0),
                         "years": s.get("years", 0), "mean_year": float(x.mean()),
                         "boot_lo": lo, "boot_hi": hi, "boot_pos": above,
                         "sharpe": sr, "sr0": sr0, "dsr": dsr})

    # Walk-forward: weights picked on old years, then frozen for later years.
    splits = [("2010-2016", 2016, "2017-2020", 2017, 2020),
              ("2010-2020", 2020, "2021-2025", 2021, 2025)]
    walk = []
    for train_label, train_end, test_label, test_start, test_end in splits:
        train = d[d["year"] <= train_end]
        test = d[(d["year"] >= test_start) & (d["year"] <= test_end)]
        w, train_spread = fit_weights(train)
        s = spread_stats(yearly(test, score_frame(test, w)))
        walk.append({"train": train_label, "test": test_label,
                     "weights": " + ".join(w) or "none",
                     "train_spread": train_spread,
                     "test_spread": s.get("spread", np.nan),
                     "test_beat": s.get("beat", 0),
                     "test_years": s.get("years", 0)})

    checks = {
        "bootstrap": rows_out[0]["boot_pos"] >= 0.95,
        "deflated": np.isfinite(rows_out[0]["dsr"]) and rows_out[0]["dsr"] >= 0.95,
        "walk_forward": all(np.isfinite(r["test_spread"]) and r["test_spread"] > 0 for r in walk),
    }
    survived = all(checks.values())

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    out = ["# Robustness check", "",
           f"Run {time.strftime('%Y-%m-%d %H:%M')} on {len(d):,} company-years, "
           f"{d['ticker'].nunique()} names, {int(d['year'].min())}-{int(d['year'].max())}.",
           "", "Held: best fifth, equal weight, one year. Spread is the picked fifth "
           "minus the average member, in points a year, compounded. "
           "Mean year is the plain average of the yearly gaps, so it is higher.", "",
           "| Portfolio | Spread | Beaten | Mean year | Bootstrap 5-95 | Share above 0 | "
           "Sharpe | Deflated prob. |", "|---|---|---|---|---|---|---|---|"]
    for r in rows_out:
        out.append(f"| {r['name']} | {r['spread']:+.1f}% | {r['beat']}/{r['years']} | "
                   f"{r['mean_year']:+.1f} | {r['boot_lo']:+.1f} to {r['boot_hi']:+.1f} | "
                   f"{r['boot_pos'] * 100:.0f}% | {r['sharpe']:.2f} | {r['dsr'] * 100:.0f}% |")
    sd_trials = np.sqrt(np.var(trials, ddof=1)) if len(trials) > 2 else float("nan")
    out += ["", f"Methods tried in the search: {n_trials}. Spread of the Sharpe across "
                f"the {len(trials)} methods it could recompute: {sd_trials:.2f}.", ""]
    out += ["## Walk-forward", "",
            "| Weights picked on | Frozen for | Weights | Train spread | Test spread | Test beaten |",
            "|---|---|---|---|---|---|"]
    for r in walk:
        out.append(f"| {r['train']} | {r['test']} | {r['weights']} | {r['train_spread']:+.1f}% | "
                   f"{r['test_spread']:+.1f}% | {r['test_beat']}/{r['test_years']} |")
    out += ["", "## Verdict", ""]
    if survived:
        out.append("The edge survives all three checks: the bootstrap stays above zero, the "
                   "deflated Sharpe is high enough after counting every method tried, and the "
                   "frozen weights still beat the average member out of sample. Keep it.")
    else:
        failed = [k for k, ok in checks.items() if not ok]
        best = rows_out[0]
        pair = rows_out[1] if len(rows_out) > 1 else None
        out.append("The edge does not clear every check. Failed: " + ", ".join(failed) + ".")
        out.append("")
        out.append(f"- Bootstrap: **{'passes' if checks['bootstrap'] else 'fails'}**. "
                   f"{best['boot_pos'] * 100:.0f}% of resamples keep the best mix above zero, "
                   f"and the range is {best['boot_lo']:+.1f} to {best['boot_hi']:+.1f} points a year.")
        # A frozen window passes only if it keeps a positive spread and beats the
        # average member in more than half its years. One window did not, so the
        # word "passes" on its own would be wrong.
        good = [r for r in walk if r["test_spread"] > 0 and r["test_beat"] * 2 > r["test_years"]]
        detail = "; ".join(f"{r['test']} {r['test_spread']:+.1f} points, "
                           f"{r['test_beat']}/{r['test_years']} years beaten" for r in walk)
        out.append(f"- Walk-forward: **passes in {len(good)} of {len(walk)} windows** "
                   f"({'passes' if len(good) == len(walk) else 'fails'}). Frozen weights gave: "
                   f"{detail}.")
        out.append(f"- Deflated Sharpe: **{'passes' if checks['deflated'] else 'fails'}**. After "
                   f"{n_trials:,} methods are counted, a Sharpe of {best['sharpe']:.2f} "
                   f"{'is' if checks['deflated'] else 'is not'} distinguishable from luck "
                   f"({best['dsr'] * 100:.0f}%, {'' if checks['deflated'] else 'below '}the 95% bar).")
        if pair:
            out.append("")
            out.append(f"The simpler pair is not the answer either: Sharpe {pair['sharpe']:.2f}, "
                       f"{pair['boot_pos'] * 100:.0f}% of resamples above zero, deflated "
                       f"{pair['dsr'] * 100:.0f}%. "
                       "Read it as: the signals are worth keeping, but the size of the edge is "
                       "not established. Use the simpler mix for decisions and let the forward "
                       "record settle it.")
    out += ["", "Caveats: 16 yearly observations, so the confidence range is wide. Costs are "
                "not included here. The panel starts in 2010, so 16 years is the whole record."]
    REPORT.write_text("\n".join(out) + "\n")

    for r in rows_out:
        print(f"{r['name']}: spread {r['spread']:+.1f}%/yr, beaten {r['beat']}/{r['years']}, "
              f"bootstrap {r['boot_lo']:+.1f} to {r['boot_hi']:+.1f} "
              f"({r['boot_pos'] * 100:.0f}% above zero), Sharpe {r['sharpe']:.2f}, "
              f"deflated {r['dsr'] * 100:.0f}%")
    for r in walk:
        print(f"walk-forward {r['train']} -> {r['test']}: {r['test_spread']:+.1f}%/yr, "
              f"beaten {r['test_beat']}/{r['test_years']}")
    print("verdict:", "survives" if survived else "does not survive", checks)
    print("wrote", REPORT.relative_to(ROOT))


if __name__ == "__main__":
    main()
