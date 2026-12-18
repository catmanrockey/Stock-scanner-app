#!/usr/bin/env python3
"""Research backtests for fair-value methods on the saved 2010-2025 panels.

This is research evidence, NOT a new frozen signal. It does not edit the app,
the score engine, the frozen panels or the frozen reports. It writes only:
  reports/fair_value_research/backtest_panel_methods.csv
  reports/fair_value_research/backtest_panel_conditional.csv
  reports/fair_value_research/backtest_pit_methods.csv   (--pit only)
  reports/fair_value_research/backtest_pit_rows.csv      (--pit only)

The panel test uses the same engine as tools/factor_lab.py:
  best fifth, equal weight, 1-year hold, 10 bp a side on changed names.
The point-in-time pilot uses SEC facts filed before each 1 July cutoff and
daily prices to compute simple Graham, Greenwald-style EPV, DCF, residual
income and EV/EBIT fair values, then tests cheap-minus-expensive spreads.

Usage:
  .venv/bin/python scratch/fv_backtest.py --check
  .venv/bin/python scratch/fv_backtest.py --panels
  .venv/bin/python scratch/fv_backtest.py --pit --pit-tickers 100 --pit-years 2014 2023
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import method_search as ms  # noqa: E402
import factor_lab as fl  # noqa: E402
from signals import FROZEN_MIX  # noqa: E402

OUT = ROOT / "reports" / "fair_value_research"
PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
SPREAD_BPS = ms.SPREAD_BPS
SPLIT_YEAR = 2017
BOOT_DRAWS = 3000
RNG_SEED = 20261218


# --------------------------------------------------------------------------
# Score helpers. The mean composite is tested against ms.score_frame in
# --check so both paths use exactly the same rank math.
# --------------------------------------------------------------------------
def pct_rank(series: pd.Series, higher: bool = True) -> pd.Series:
    r = pd.to_numeric(series, errors="coerce").rank(pct=True)
    return r if higher else (1.0 - r)


def composite_score(d: pd.DataFrame, specs: list[tuple[str, bool]],
                    agg: str = "mean", min_components: int | None = None) -> pd.Series:
    """Rank each component, then take the mean or median of the ranks.

    `specs` is a list of (column, higher_is_better). A row needs all components
    unless `min_components` is set; then it needs at least that many.
    """
    # Rank inside each year so future cross-sections cannot affect a year's
    # scores. (A global rank is not the same as a within-year rank.)
    parts = []
    for c, up in specs:
        r = pd.to_numeric(d[c], errors="coerce").groupby(d["year"]).rank(pct=True)
        parts.append((r if up else 1.0 - r).rename(c))
    mat = pd.concat(parts, axis=1)
    count = mat.notna().sum(axis=1)
    if agg == "mean":
        score = mat.mean(axis=1)
    elif agg == "median":
        score = mat.median(axis=1)
    else:
        raise ValueError(f"unknown agg: {agg}")
    need = len(specs) if min_components is None else int(min_components)
    return score.where(count >= max(1, min(need, len(specs))))


def weighted_score(d: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Weighted percentile score with ranks taken inside each year.

    Same signal directions and completeness rule as method_search.score_frame,
    but no pooled cross-year rank, so later years cannot affect early scores.
    """
    total = sum(float(w) for w in weights.values())
    if total <= 0:
        raise ValueError("weights must sum above zero")
    parts = []
    for name, weight in weights.items():
        weight = float(weight)
        if weight == 0:
            continue
        col, higher = ms.SIGNALS[name]
        r = pd.to_numeric(d[col], errors="coerce").groupby(d["year"]).rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r * weight)
    complete = pd.concat(parts, axis=1).notna().all(axis=1)
    return (sum(parts) / total).where(complete)


def add_smoothed(d: pd.DataFrame) -> pd.DataFrame:
    """Trailing average signals over the current and prior 2 / 4 panel rows.

    Panel row Y uses annual data for fiscal year Y-1, known by 1 July Y. The
    average uses only rows <= Y, so nothing from the future enters. Requires at
    least 3 observed rows for each average.
    """
    d = d.sort_values(["ticker", "year"]).reset_index(drop=True)
    for col in ["ey", "fcf_a", "roa", "roic"]:
        for span, min_obs in ((3, 3), (5, 3)):
            out = np.full(len(d), np.nan)
            for _, idx in d.groupby("ticker").groups.items():
                idx = list(idx)
                g = d.loc[idx, ["year", col]].dropna(subset=[col])
                if g.empty:
                    continue
                for i in idx:
                    year = int(d.at[i, "year"])
                    w = g[g["year"].between(year - (span - 1), year)]
                    if len(w) >= min_obs:
                        out[i] = float(w[col].mean())
            d[f"avg{span}_{col}"] = out
    return d


# Method catalog: either a plain weights dict (same path as factor_lab), or a
# custom callable score builder. Each entry: (family, kind, spec).
def build_methods() -> dict[str, tuple[str, str, object]]:
    M: dict[str, tuple[str, str, object]] = {}

    def w(label, family, weights):
        M[label] = (family, "weights", weights)

    def c(label, family, specs, agg="mean", min_components=None):
        M[label] = (family, "custom", (specs, agg, min_components))

    # Single signals and direct proxies
    w("Book/market (asset value)", "single", {"book/market": 1.0})
    w("EBIT/EV yield (EPV-like)", "single", {"earnings yield": 1.0})
    w("FCF/assets (cash-flow value proxy)", "single", {"free cash flow/assets": 1.0})
    w("Shareholder yield (cash returned)", "single", {"shareholder yield": 1.0})
    w("Low PEG (growth-adjusted P/E)", "single", {"low PEG": 1.0})
    w("Piotroski F-score", "single", {"Piotroski": 1.0})
    w("ROIC", "single", {"ROIC": 1.0})
    w("Low accruals", "single", {"accruals": 1.0})
    w("Low net operating assets", "single", {"low net operating assets": 1.0})
    w("Low asset growth", "single", {"low asset growth": 1.0})
    w("Near 52-week high", "single", {"near 52w high": 1.0})
    w("12-1 momentum", "single", {"momentum 12-1": 1.0})
    w("Altman Z (solvency)", "single", {"Altman Z": 1.0})
    w("Ohlson O (low is safer)", "single", {"Ohlson O": 1.0})
    w("Gross profitability", "single", {"gross profit/assets": 1.0})
    w("ROA", "single", {"ROA": 1.0})

    # Multi-method fair-value proxies. Names state every stand-in.
    w("Graham-style proxy (B/M + EBIT/EV; NOT exact Graham Number)",
      "value_proxy", {"book/market": 1.0, "earnings yield": 1.0})
    w("EPV proxy (EBIT/EV + FCF/assets)",
      "value_proxy", {"earnings yield": 1.0, "free cash flow/assets": 1.0})
    w("Magic Formula proxy (EBIT/EV + GP/assets)",
      "value_proxy", {"earnings yield": 1.0, "gross profit/assets": 1.0})
    w("Residual-income proxy (B/M + ROIC)",
      "value_proxy", {"book/market": 1.0, "ROIC": 1.0})
    w("Quality-adjusted value (B/M + F-score)",
      "value_trap", {"book/market": 1.0, "Piotroski": 1.0})
    w("Value + low accruals (B/M + low accruals)",
      "value_trap", {"book/market": 1.0, "accruals": 1.0})
    w("Value + safety (B/M + Altman Z)",
      "value_trap", {"book/market": 1.0, "Altman Z": 1.0})
    w("Value + low Ohlson O (B/M + low O)",
      "value_trap", {"book/market": 1.0, "Ohlson O": 1.0})
    w("Value + FCF (B/M + FCF/assets)",
      "value_trap", {"book/market": 1.0, "free cash flow/assets": 1.0})
    w("Value + cash return (B/M + shareholder yield)",
      "value_trap", {"book/market": 1.0, "shareholder yield": 1.0})
    w("Value + momentum (B/M + 12-1 momentum)",
      "value_trap", {"book/market": 1.0, "momentum 12-1": 1.0})
    w("Value + near 52w high (B/M + prox)",
      "value_trap", {"book/market": 1.0, "near 52w high": 1.0})
    w("Quality value (B/M + ROIC + low accruals)",
      "value_trap", {"book/market": 1.0, "ROIC": 1.0, "accruals": 1.0})

    # Smoothed / normalized earnings power proxies
    c("5y avg EBIT/EV (normalized EPV yield proxy)", "smoothed",
      [("avg5_ey", True)], "mean", None)
    c("3y avg EBIT/EV (normalized EPV yield proxy)", "smoothed",
      [("avg3_ey", True)], "mean", None)
    c("5y avg FCF/assets", "smoothed", [("avg5_fcf_a", True)], "mean", None)
    c("5y EPV proxy (5y EBIT/EV + 5y FCF/assets)", "smoothed",
      [("avg5_ey", True), ("avg5_fcf_a", True)], "mean", None)
    c("5y value + quality (5y EBIT/EV + 5y FCF/A + ROIC + F-score)", "smoothed",
      [("avg5_ey", True), ("avg5_fcf_a", True), ("roic", True), ("fscore", True)],
      "mean", None)

    # Rank composites and medians of methods (the app's median idea)
    c("Mean composite: 4 fair-value methods (BM, EBIT/EV, FCF/A, SY)", "composite",
      [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True)], "mean", None)
    c("Median composite: 4 fair-value methods (BM, EBIT/EV, FCF/A, SY)", "composite",
      [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True)], "median", None)
    c("Mean composite: value + quality (6 methods)", "composite",
      [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True),
       ("roic", True), ("accruals", False)], "mean", None)
    c("Median composite: value + quality (6 methods)", "composite",
      [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True),
       ("roic", True), ("accruals", False)], "median", None)
    broad = [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True),
             ("peg", False), ("fscore", True), ("roic", True), ("accruals", False)]
    c("Broad median of 8 methods, at least 6 available", "composite",
      broad, "median", 6)
    c("Broad mean of 8 methods, at least 6 available", "composite",
      broad, "mean", 6)
    c("Median composite: 5 methods (BM, EBIT/EV, FCF/A, SY, near 52w high)",
      "composite",
      [("bm", True), ("ey", True), ("fcf_a", True), ("sy", True), ("prox", True)],
      "median", None)

    # Existing benchmarks, kept for comparison.
    w("Benchmark: App four-signal frozen mix", "benchmark", dict(FROZEN_MIX))
    w("Benchmark: App six-signal mix", "benchmark",
      {"book/market": 1.0, "earnings yield": 1.0, "Piotroski": 1.0,
       "accruals": 1.0, "gross profit/assets": 1.0, "Ohlson O": 1.0})
    return M


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------
def evaluate(d: pd.DataFrame, score: pd.Series, label: str, panel: str,
             rng: np.random.Generator, n_tests: int) -> dict | None:
    rows, skipped = ms.yearly(d, score)
    if not rows:
        return None
    st = ms.stats(rows, skipped)
    t, p = fl.t_and_p(rows, SPREAD_BPS)
    ic = fl.rank_ic(d.assign(_fv_score=score), "_fv_score")
    net = np.array([r[1] - r[2] - r[4] * 2 * SPREAD_BPS / 10000.0 for r in rows])
    boot = rng.choice(net, size=(BOOT_DRAWS, len(net)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boot, [5, 95])
    valid = score.notna() & d["fwd"].notna()
    years_valid = d.loc[valid].groupby("year").size()
    return {
        "panel": panel,
        "method": label,
        "n_obs": int(valid.sum()),
        "coverage_pct": round(100.0 * valid.mean(), 1),
        "n_names": int(d.loc[valid, "ticker"].nunique()),
        "years": int(len(rows)),
        "years_skipped": int(skipped),
        "avg_holdings": round(float(np.mean([r[3] for r in rows])), 1),
        "min_yearly_eligible": int(years_valid.min()) if len(years_valid) else 0,
        "net_spread_compounded_pts": round(st["net_spread"], 2),
        "mean_net_spread_pts": round(float(net.mean() * 100.0), 2),
        "bootstrap_ci90_low_pts": round(float(lo * 100.0), 2),
        "bootstrap_ci90_high_pts": round(float(hi * 100.0), 2),
        "bootstrap_prob_positive": round(float((boot > 0).mean()), 3),
        "gross_spread_compounded_pts": round(st["spread"], 2),
        "net_cagr_pct": round(st["net_cagr"], 2),
        "universe_cagr_pct": round(st["universe"], 2),
        "beat_years_net": f"{st['beat_net']}/{st['years']}",
        "turnover_pct": round(st["turnover"], 0),
        "first_half_gross_pts": round(st["first"], 2),
        "second_half_gross_pts": round(st["second"], 2),
        "t_stat": round(float(t), 2),
        "p_one_sided": round(float(p), 4),
        "p_bonferroni": round(float(min(1.0, p * n_tests)), 4),
        "rank_ic": round(float(ic), 4) if np.isfinite(ic) else np.nan,
    }


def conditional_value_trap(d: pd.DataFrame) -> list[dict]:
    """Within the cheap fifth, compare high vs low quality/momentum names.

    Cheap is defined two ways: highest B/M, and highest EBIT/EV. The basket is
    equal weight, 1-year return. No costs here: it is a diagnostic, not a
    tradable long-short, and the spreads are gross.
    """
    out = []
    specs = [
        ("cheap B/M", "bm", True, "F-score", "fscore", 7.0, 4.0),
        ("cheap EBIT/EV", "ey", True, "F-score", "fscore", 7.0, 4.0),
        ("cheap B/M", "bm", True, "12-1 momentum", "mom12_1", 0.0, 0.0),
        ("cheap B/M", "bm", True, "near 52w high", "prox", None, None),
        ("cheap EBIT/EV", "ey", True, "12-1 momentum", "mom12_1", 0.0, 0.0),
    ]
    for cheap_name, sort_col, higher, split_name, split_col, hi_cut, lo_cut in specs:
        rows = []
        for y in sorted(d["year"].unique()):
            g = d[d["year"] == y]
            c = g[g[sort_col].notna()].copy()
            if len(c) < 10:
                continue
            k = max(2, int(len(c) * 0.2))
            c = c.nlargest(k, sort_col)
            s = c[c[split_col].notna()]
            if len(s) < 6:
                continue
            if hi_cut is None:
                # Top vs bottom third by the split signal inside cheap names.
                n3 = max(2, len(s) // 3)
                hi = s.nlargest(n3, split_col)
                lo = s.nsmallest(n3, split_col)
            elif split_name == "F-score":
                hi = s[s[split_col] >= hi_cut]
                lo = s[s[split_col] <= lo_cut]
            elif split_name == "12-1 momentum":
                hi = s[s[split_col] > 0]
                lo = s[s[split_col] <= 0]
            else:
                hi = s[s[split_col] > hi_cut]
                lo = s[s[split_col] <= lo_cut]
            if len(hi) < 2 or len(lo) < 2:
                continue
            rows.append({
                "year": int(y),
                "universe": float(g["fwd"].mean()),
                "all_cheap": float(c["fwd"].mean()),
                "high": float(hi["fwd"].mean()),
                "low": float(lo["fwd"].mean()),
                "n_high": len(hi),
                "n_low": len(lo),
                "n_cheap": len(c),
            })
        if not rows:
            continue
        t = pd.DataFrame(rows)
        def geo(x):
            return float(np.prod(1.0 + x) ** (1.0 / len(x)) - 1.0) * 100.0
        diff = t["high"] - t["low"]
        out.append({
            "cheap_group": cheap_name,
            "split": split_name,
            "years": len(t),
            "avg_cheap_names": round(float(t["n_cheap"].mean()), 1),
            "avg_high_names": round(float(t["n_high"].mean()), 1),
            "avg_low_names": round(float(t["n_low"].mean()), 1),
            "high_cagr_pct": round(geo(t["high"]), 2),
            "low_cagr_pct": round(geo(t["low"]), 2),
            "all_cheap_cagr_pct": round(geo(t["all_cheap"]), 2),
            "universe_cagr_pct": round(geo(t["universe"]), 2),
            "high_minus_low_mean_pts": round(float(diff.mean() * 100.0), 2),
            "high_minus_low_t": round(float(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff)))) if diff.std(ddof=1) > 0 else 0.0, 2),
            "high_beats_universe_years": f"{int((t['high'] > t['universe']).sum())}/{len(t)}",
            "high_beats_low_years": f"{int((t['high'] > t['low']).sum())}/{len(t)}",
        })
    return out


def run_panels(do_check: bool = False) -> int:
    if do_check:
        fails = []
        # Hand-worked check of the rank composite vs method_search.score_frame.
        frame = pd.DataFrame({
            "year": [2010] * 8,
            "ticker": [f"T{i}" for i in range(8)],
            "fwd": [0.1] * 8,
            "bm": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
            "ey": [8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0, 1.0],
        })
        a = ms.score_frame(frame, {"book/market": 1.0, "earnings yield": 1.0})
        b = composite_score(frame, [("bm", True), ("ey", True)], "mean")
        if not np.allclose(a.fillna(-1), b.fillna(-1)):
            fails.append("mean composite does not match score_frame")
        # Weighted scores must rank inside each year, not across years.
        frame2 = pd.DataFrame({
            "year": [2010] * 4 + [2011] * 4,
            "ticker": [f"T{i}" for i in range(8)],
            "fwd": [0.1] * 8,
            "bm": [1.0, 2.0, 3.0, 4.0, 101.0, 102.0, 103.0, 104.0],
        })
        ws = weighted_score(frame2, {"book/market": 1.0})
        want = np.array([0.25, 0.5, 0.75, 1.0] * 2)
        if not np.allclose(ws.to_numpy(), want):
            fails.append("weighted score uses a pooled rank")
        # A higher-is-better and a lower-is-better column, hand-worked on 4
        # rows: bm [1,2,3,4] -> [.25,.5,.75,1]; ey [4,3,2,1] low-is-better
        # -> [0,.25,.5,.75]; the mean is [.125,.375,.625,.875].
        small = frame.head(4)
        r = composite_score(small, [("bm", True), ("ey", False)], "mean")
        if not np.allclose(r.to_numpy(), [0.125, 0.375, 0.625, 0.875]):
            fails.append("opposite ranks hand-check failed")
        # Missing components: all required drops the row; min_components keeps it.
        frame.loc[2, "ey"] = np.nan
        all_req = composite_score(frame, [("bm", True), ("ey", True)], "mean")
        min_req = composite_score(frame, [("bm", True), ("ey", True)], "mean", 1)
        if not (pd.isna(all_req.iloc[2]) and np.isfinite(min_req.iloc[2])):
            fails.append("missing-component handling is wrong")
        # Graham algebra, documented as a check: if ey were EPS/price percent,
        # the buy test price <= sqrt(22.5*EPS*BVPS) is 22.5*(ey/100)*bm >= 1.
        # 10% EPS yield, B/M 0.5 -> 0.5*10*0.225 = 1.125 (passes); 5% -> 0.5625.
        if not (22.5 * 0.10 * 0.5 >= 1.0 and 22.5 * 0.05 * 0.5 < 1.0):
            fails.append("Graham algebra hand-check failed")
        print("check:", "PASS" if not fails else "FAIL", fails)
        return 0 if not fails else 1

    OUT.mkdir(parents=True, exist_ok=True)
    methods = build_methods()
    n_tests = len(methods)
    rng = np.random.default_rng(RNG_SEED)
    all_rows, cond_rows = [], []
    for panel_name, path in PANELS.items():
        base = add_smoothed(ms.load(path))
        print(f"\n== {panel_name}: {len(base)} rows, {base.ticker.nunique()} names, "
              f"{base.year.min()}-{base.year.max()} ==")
        for label, (family, kind, spec) in methods.items():
            if kind == "weights":
                score = weighted_score(base, spec)
            else:
                specs, agg, min_c = spec
                score = composite_score(base, specs, agg, min_c)
            res = evaluate(base, score, label, panel_name, rng, n_tests)
            if res is None:
                print(f"  SKIP {label}: no usable years")
                continue
            res["family"] = family
            all_rows.append(res)
        cond = conditional_value_trap(base)
        for row in cond:
            row["panel"] = panel_name
            cond_rows.append(row)

    cols = ["panel", "family", "method", "n_obs", "coverage_pct", "n_names", "years",
            "years_skipped", "avg_holdings", "min_yearly_eligible",
            "net_spread_compounded_pts", "mean_net_spread_pts",
            "bootstrap_ci90_low_pts", "bootstrap_ci90_high_pts",
            "bootstrap_prob_positive", "gross_spread_compounded_pts",
            "net_cagr_pct", "universe_cagr_pct", "beat_years_net", "turnover_pct",
            "first_half_gross_pts", "second_half_gross_pts", "t_stat",
            "p_one_sided", "p_bonferroni", "rank_ic"]
    df = pd.DataFrame(all_rows)[cols].sort_values(
        ["panel", "mean_net_spread_pts"], ascending=[True, False])
    df.to_csv(OUT / "backtest_panel_methods.csv", index=False)
    cdf = pd.DataFrame(cond_rows)[
        ["panel", "cheap_group", "split", "years", "avg_cheap_names",
         "avg_high_names", "avg_low_names", "high_cagr_pct", "low_cagr_pct",
         "all_cheap_cagr_pct", "universe_cagr_pct", "high_minus_low_mean_pts",
         "high_minus_low_t", "high_beats_universe_years", "high_beats_low_years"]
    ] if cond_rows else pd.DataFrame()
    cdf.to_csv(OUT / "backtest_panel_conditional.csv", index=False)

    print("\nLarge-cap top 15 by mean net spread (after costs):")
    show = ["method", "coverage_pct", "years", "net_spread_compounded_pts",
            "mean_net_spread_pts", "beat_years_net", "t_stat", "p_one_sided",
            "p_bonferroni", "first_half_gross_pts", "second_half_gross_pts"]
    print(df[df.panel == "large"].head(15)[show].to_string(index=False))
    print("\nBenchmarks (large):")
    print(df[(df.panel == "large") & (df.family == "benchmark")][show].to_string(index=False))
    print(f"\nwrote {OUT / 'backtest_panel_methods.csv'} ({len(df)} rows)")
    print(f"wrote {OUT / 'backtest_panel_conditional.csv'} ({len(cdf)} rows)")
    return 0


# --------------------------------------------------------------------------
# Point-in-time pilot: SEC facts filed before each 1 July, plus daily price.
# --------------------------------------------------------------------------
PIT_SPLIT = 2019
PIT_COST_BPS = 10.0


def _finite(x) -> bool:
    try:
        return bool(np.isfinite(float(x)))
    except (TypeError, ValueError):
        return False


def _clip_ratio(x, hi=20.0):
    return x if (_finite(x) and 0 < x <= hi) else np.nan


def _pit_ratios(facts_by_k: dict[int, dict], cur_fy: int, price: float,
                sh: float) -> dict:
    """Simple fair-value estimates for one company-year.

    All amounts are in the filing's currency and all per-share values use the
    split-adjusted share count so they match the split-adjusted price.
    """
    rows = [facts_by_k.get(fy, {}) for fy in range(cur_fy - 4, cur_fy + 1)]
    cur = facts_by_k.get(cur_fy, {})
    if not _finite(price) or price <= 0 or not _finite(sh) or sh <= 0:
        return {}
    out: dict = {"shares_used": float(sh), "mcap": float(price * sh)}
    assets = cur.get("assets", np.nan)
    ni = cur.get("ni", np.nan)
    equity = cur.get("equity", np.nan)
    rev = cur.get("rev", np.nan)
    ebit = cur.get("ebit", np.nan)
    cash = cur.get("cash", np.nan)
    debt_parts = [cur.get("debt", np.nan), cur.get("debt_cur", np.nan)]
    debt = (float(np.nansum(debt_parts)) if any(_finite(x) for x in debt_parts)
            else np.nan)
    cfo, capex = cur.get("cfo", np.nan), cur.get("capex", np.nan)
    out.update({"assets": assets, "ni": ni, "equity": equity, "rev": rev,
                "ebit": ebit, "cash": cash, "debt": debt, "cfo": cfo,
                "capex": capex})

    # --- simple valuation inputs ------------------------------------------
    eps = ni / sh if (_finite(ni) and _finite(sh) and sh > 0) else np.nan
    bvps = equity / sh if (_finite(equity) and _finite(sh) and sh > 0) else np.nan
    out["eps"] = eps
    out["bvps"] = bvps
    mcap = price * sh
    ev = (mcap + debt - cash) if (_finite(debt) and _finite(cash)) else np.nan
    out["ev"] = ev
    out["bm_direct"] = (equity / mcap) if (_finite(equity) and mcap > 0) else np.nan
    out["ey_direct"] = (ebit / ev * 100.0) if (_finite(ebit) and _finite(ev) and ev > 0) else np.nan

    # --- Graham Number and defensive pass ---------------------------------
    graham_fv = np.nan
    if _finite(eps) and _finite(bvps) and eps > 0 and bvps > 0:
        graham_fv = float(np.sqrt(22.5 * eps * bvps))
    out["graham_fv"] = graham_fv
    out["graham_ratio"] = _clip_ratio(graham_fv / price) if _finite(graham_fv) else np.nan
    curr_a, curr_l = cur.get("curr_a", np.nan), cur.get("curr_l", np.nan)
    pe = price / eps if (_finite(eps) and eps > 0) else np.nan
    pb = price / bvps if (_finite(bvps) and bvps > 0) else np.nan
    cr = curr_a / curr_l if (_finite(curr_a) and _finite(curr_l) and curr_l > 0) else np.nan
    out["pe"] = pe
    out["pb"] = pb
    out["graham_defensive"] = bool(_finite(pe) and _finite(pb) and _finite(cr)
                                   and pe <= 15 and pb <= 1.5 and pe * pb <= 22.5 and cr >= 2.0)

    # --- Graham net-net / NCAV --------------------------------------------
    liab = cur.get("liab", np.nan)
    ncav_ps = ((curr_a - liab) / sh) if (_finite(curr_a) and _finite(liab)) else np.nan
    out["ncav_ps"] = ncav_ps
    out["ncav_ratio"] = (_clip_ratio(ncav_ps / price)
                         if (_finite(ncav_ps) and ncav_ps > 0) else np.nan)
    out["netnet_pass"] = bool(_finite(ncav_ps) and ncav_ps > 0 and price <= (2.0 / 3.0) * ncav_ps)

    # --- five-year averages ------------------------------------------------
    margins, taxes, roes, fcfs, revs = [], [], [], [], []
    for fy in range(cur_fy - 4, cur_fy + 1):
        f = facts_by_k.get(fy, {})
        r, e = f.get("rev", np.nan), f.get("ebit", np.nan)
        if _finite(r) and r > 0 and _finite(e):
            margins.append(e / r)
        if _finite(r) and r > 0:
            revs.append((fy, r))
        pt, tx = f.get("pretax", np.nan), f.get("tax", np.nan)
        if _finite(pt) and pt > 0 and _finite(tx):
            tr = tx / pt
            if -0.10 <= tr <= 0.60:
                taxes.append(float(np.clip(tr, 0.0, 0.50)))
        eq, ni_f = f.get("equity", np.nan), f.get("ni", np.nan)
        if _finite(eq) and eq > 0 and _finite(ni_f):
            roes.append(ni_f / eq)
        cf, cx = f.get("cfo", np.nan), f.get("capex", np.nan)
        if _finite(cf) and _finite(cx):
            fcfs.append(cf - cx)
    avg_margin = float(np.mean(margins)) if len(margins) >= 3 else np.nan
    min_margin = float(np.min(margins)) if len(margins) >= 3 else np.nan
    avg_tax = float(np.mean(taxes)) if len(taxes) >= 3 else np.nan
    avg_roe = float(np.mean(roes)) if len(roes) >= 3 else np.nan
    avg_fcf = float(np.mean(fcfs)) if len(fcfs) >= 3 else np.nan
    out.update({"n_margin_yrs": len(margins), "n_tax_yrs": len(taxes),
                "n_roe_yrs": len(roes), "n_fcf_yrs": len(fcfs),
                "avg_ebit_margin": avg_margin, "min_ebit_margin": min_margin,
                "avg_tax": avg_tax, "avg_roe": avg_roe, "avg_fcf": avg_fcf})

    # --- Greenwald-style EPV (simplified) ---------------------------------
    # Normalized EBIT = 5y avg EBIT margin x current revenue. NOPAT = EBIT x
    # (1 - 5y avg tax). Maintenance capex is assumed equal to D&A (the saved
    # facts layer has no D&A tag), so value of operations = NOPAT / r. Add cash
    # and subtract debt. r = 9.5% (the app's cost of equity; no beta in panel).
    r = 0.095
    epv_fv = epv_trough_fv = np.nan
    if (_finite(avg_margin) and _finite(avg_tax) and _finite(rev) and rev > 0
            and _finite(cash) and _finite(debt)):
        nopat = avg_margin * rev * (1.0 - avg_tax)
        eqv = nopat / r + cash - debt
        epv_fv = eqv / sh
    if (_finite(min_margin) and _finite(avg_tax) and _finite(rev) and rev > 0
            and _finite(cash) and _finite(debt)):
        nopat = min_margin * rev * (1.0 - avg_tax)
        eqv = nopat / r + cash - debt
        epv_trough_fv = eqv / sh
    out["epv_fv"] = epv_fv
    out["epv_ratio"] = _clip_ratio(epv_fv / price) if _finite(epv_fv) else np.nan
    out["epv_trough_fv"] = epv_trough_fv
    out["epv_trough_ratio"] = (_clip_ratio(epv_trough_fv / price)
                               if _finite(epv_trough_fv) else np.nan)

    # --- DCF (current FCF and 5y average FCF) ------------------------------
    # 5-year explicit growth, then a growing perpetuity. Growth is the 3y (or
    # nearest available) revenue CAGR, held in -5% to +15%. r = 9.5%, terminal
    # growth = 2.5%, like the app. DCF is not run when FCF <= 0.
    revs = sorted(revs)
    g = 0.0
    if len(revs) >= 2 and revs[-1][1] > 0:
        fy0, r0 = revs[0]
        span = max(1, revs[-1][0] - fy0)
        if r0 > 0:
            g = float(np.clip((revs[-1][1] / r0) ** (1.0 / span) - 1.0, -0.05, 0.15))
    out["dcf_growth"] = g

    def dcf_value(fcf: float) -> float:
        if not (_finite(fcf) and fcf > 0):
            return np.nan
        r, tg, years = 0.095, 0.025, 5
        pv, cf = 0.0, fcf
        for t in range(1, years + 1):
            cf *= 1.0 + g
            pv += cf / (1.0 + r) ** t
        pv += (cf * (1.0 + tg) / (r - tg)) / (1.0 + r) ** years
        return pv / sh

    fcf_cur = (cfo - capex) if (_finite(cfo) and _finite(capex)) else np.nan
    dcf_fv = dcf_value(fcf_cur)
    dcf_avg_fv = dcf_value(avg_fcf)
    out["fcf_cur"] = fcf_cur
    out["dcf_fv"] = dcf_fv
    out["dcf_ratio"] = _clip_ratio(dcf_fv / price) if _finite(dcf_fv) else np.nan
    out["dcf_avg_fv"] = dcf_avg_fv
    out["dcf_avg_ratio"] = (_clip_ratio(dcf_avg_fv / price)
                            if _finite(dcf_avg_fv) else np.nan)

    # --- single-stage residual income --------------------------------------
    # V = B + (ROE - r) * B / (r - g), with 5y avg ROE, r=9.5%, g=2.5%.
    ri_fv = np.nan
    if _finite(bvps) and bvps > 0 and _finite(avg_roe):
        ri_fv = bvps + (avg_roe - r) * bvps / (r - 0.025)
    out["ri_fv"] = ri_fv
    out["ri_ratio"] = _clip_ratio(ri_fv / price) if _finite(ri_fv) else np.nan

    # --- fixed 12x EV/EBIT (Acquirer-style proxy) --------------------------
    ebit12_fv = np.nan
    if _finite(ebit) and ebit > 0 and _finite(debt) and _finite(cash):
        ebit12_fv = (12.0 * ebit - debt + cash) / sh
    out["ebit12_fv"] = ebit12_fv
    out["ebit12_ratio"] = (_clip_ratio(ebit12_fv / price)
                           if _finite(ebit12_fv) else np.nan)

    # --- ensemble summaries of the five fair-value estimates --------------
    ratios = [out.get(k, np.nan) for k in
              ("graham_ratio", "epv_ratio", "dcf_ratio", "ri_ratio", "ebit12_ratio")]
    vals = [x for x in ratios if _finite(x)]
    out["method_count"] = len(vals)
    out["median_fv_ratio"] = float(np.median(vals)) if len(vals) >= 3 else np.nan
    out["mean_fv_ratio"] = float(np.mean(vals)) if len(vals) >= 3 else np.nan
    out["p25_fv_ratio"] = float(np.percentile(vals, 25)) if len(vals) >= 3 else np.nan
    return out


def _pit_chunk(task: tuple) -> list[dict]:
    """Worker: evaluate a list of prepared panel rows. Imports stay local."""
    import facts_sources as fs
    import shares_basis as sb
    rows, ticker, prices_ignored = task
    out = []
    for rec in rows:
        ticker, year, cik, price, fwd = (rec["ticker"], int(rec["year"]),
                                        int(rec["cik"]), float(rec["price"]),
                                        float(rec["fwd"]))
        asof = pd.Timestamp(year=year, month=7, day=1)
        cur_fy = year - 1
        facts_by_k, src_cur = {}, {}
        try:
            for fy in range(cur_fy - 4, cur_fy + 1):
                f, src = fs.annual_facts(cik, fy, asof)
                facts_by_k[fy] = f
                if fy == cur_fy:
                    src_cur = src
        except Exception as exc:  # one bad filing must not stop the pilot
            out.append({"ticker": ticker, "year": year, "cik": cik, "price": price,
                        "fwd": fwd, "error": f"{type(exc).__name__}: {exc}"})
            continue
        cur = facts_by_k.get(cur_fy, {})
        sh_filed = cur.get("shares", np.nan)
        if not _finite(sh_filed) or sh_filed <= 0:
            out.append({"ticker": ticker, "year": year, "cik": cik, "price": price,
                        "fwd": fwd, "error": "no shares"})
            continue
        share_day = src_cur.get("_shares_date") or asof.date().isoformat()
        try:
            sh_adj = sb.adjusted_shares(ticker, sh_filed, share_day, cik)
        except Exception:
            sh_adj = np.nan
        basis = "split_adjusted"
        if not _finite(sh_adj) or sh_adj <= 0:
            sh_adj = float(sh_filed)
            basis = "as_filed(no factor)"
        vals = _pit_ratios(facts_by_k, cur_fy, price, sh_adj)
        out.append({"ticker": ticker, "year": year, "cik": cik,
                    "price": price, "fwd": fwd, "share_basis": basis,
                    **vals})
    return out


def _pit_score(rows: pd.DataFrame, col: str, higher: bool = True) -> pd.Series:
    return pct_rank(rows[col], higher)


def pit_method_stats(rows: pd.DataFrame, col: str, label: str,
                     rng: np.random.Generator, n_tests: int) -> dict | None:
    """Top-fifth basket vs the pilot average member, after turnover costs."""
    d = rows[rows[col].notna() & rows["fwd"].notna()].copy()
    if d.empty:
        return None
    d["_score"] = _pit_score(d, col)
    years_rows = []
    prev = set()
    skipped = 0
    # Benchmark is the average member of the full pilot rows that year, not
    # only the rows where this method has data.
    full_by_year = rows[rows["fwd"].notna()].groupby("year")["fwd"].mean().to_dict()
    for y in sorted(d["year"].unique()):
        g = d[d["year"] == y]
        if len(g) < 10:
            skipped += 1
            continue
        k = max(2, int(len(g) * 0.2))
        if k < 5:
            skipped += 1
            continue
        pick = g.nlargest(k, "_score")
        held = set(pick["ticker"])
        turnover = 1.0 if not prev else 1.0 - len(held & prev) / max(len(held), 1)
        prev = held
        bench = float(full_by_year.get(int(y), g["fwd"].mean()))
        years_rows.append((int(y), float(pick["fwd"].mean()), bench,
                           len(pick), float(turnover)))
    if not years_rows:
        return None
    net = np.array([r[1] - r[2] - r[4] * 2 * PIT_COST_BPS / 10000.0
                    for r in years_rows])
    gross = np.array([r[1] - r[2] for r in years_rows])
    def geo(x):
        return float(np.prod(1.0 + x) ** (1.0 / len(x)) - 1.0) * 100.0
    first = [i for i, r in enumerate(years_rows) if r[0] <= PIT_SPLIT]
    second = [i for i, r in enumerate(years_rows) if r[0] > PIT_SPLIT]
    def half(idx):
        if not idx:
            return np.nan
        return geo(np.array([years_rows[i][1] for i in idx])) - geo(
            np.array([years_rows[i][2] for i in idx]))
    t = float(net.mean() / (net.std(ddof=1) / np.sqrt(len(net)))) if (len(net) >= 3 and net.std(ddof=1) > 0) else 0.0
    p = float(0.5 * math.erfc(t / math.sqrt(2)))
    boot = rng.choice(net, size=(BOOT_DRAWS, len(net)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boot, [5, 95])
    return {
        "method": label,
        "n_obs": int(len(d)),
        "coverage_pct": round(100.0 * len(d) / len(rows), 1),
        "years": len(years_rows),
        "years_skipped": skipped,
        "avg_holdings": round(float(np.mean([r[3] for r in years_rows])), 1),
        "net_spread_compounded_pts": round(geo(net), 2),
        "mean_net_spread_pts": round(float(net.mean() * 100.0), 2),
        "bootstrap_ci90_low_pts": round(float(lo * 100.0), 2),
        "bootstrap_ci90_high_pts": round(float(hi * 100.0), 2),
        "bootstrap_prob_positive": round(float((boot > 0).mean()), 3),
        "gross_spread_compounded_pts": round(geo(gross), 2),
        "beat_years_net": f"{int((net > 0).sum())}/{len(net)}",
        "turnover_pct": round(float(np.mean([r[4] for r in years_rows]) * 100), 0),
        "first_half_gross_pts": round(half(first), 2) if first else np.nan,
        "second_half_gross_pts": round(half(second), 2) if second else np.nan,
        "t_stat": round(t, 2),
        "p_one_sided": round(p, 4),
        "p_bonferroni": round(min(1.0, p * n_tests), 4),
    }


def run_pit(args) -> int:
    print("\nPIT pilot: preparing sample ...", flush=True)
    panel = pd.read_csv(ROOT / "data" / "panel.csv",
                        usecols=["ticker", "year", "date", "fwd", "ey", "bm"])
    mem = pd.read_csv(ROOT / "sp500_membership.csv", dtype={"ticker": str}, keep_default_na=False)
    mem["cik"] = pd.to_numeric(mem["cik"], errors="coerce")
    mem["start_date"] = pd.to_datetime(mem["start_date"], errors="coerce")
    mem["end_date"] = pd.to_datetime(mem["end_date"], errors="coerce")
    y0, y1 = int(args.pit_years[0]), int(args.pit_years[1])
    # Sample tickers that have enough rows in the requested years. Deterministic
    # random sample, not selected by returns or valuation.
    sub = panel[panel["year"].between(y0, y1)]
    counts = sub.groupby("ticker").size()
    pool = sorted(counts[counts >= min(6, y1 - y0 + 1)].index.astype(str))
    rng = np.random.default_rng(RNG_SEED + 17)
    if len(pool) > args.pit_tickers:
        pool = list(rng.choice(pool, size=args.pit_tickers, replace=False))
    print(f"  sample tickers: {len(pool)}; years {y0}-{y1}", flush=True)

    import build_panel as bp
    tasks = []
    price_cache = {}
    for tk in sorted(pool):
        g = sub[sub["ticker"].astype(str) == tk]
        if g.empty:
            continue
        s = price_cache.get(tk)
        if s is None:
            try:
                s = bp.price_series(tk)
            except Exception:
                s = None
            price_cache[tk] = s
        if s is None or s.empty:
            continue
        for _, r in g.iterrows():
            year = int(r["year"])
            day = pd.Timestamp(r["date"])
            cand = mem[(mem["ticker"].str.upper() == tk.upper())
                       & (mem["start_date"] <= day)
                       & (mem["end_date"] >= day)]
            if cand.empty or pd.isna(cand.iloc[0]["cik"]):
                continue
            cik = int(cand.iloc[0]["cik"])
            end = cand.iloc[0]["end_date"]
            s2 = s[s.index <= end + pd.Timedelta(days=30)] if pd.notna(end) else s
            before = s2.loc[:day]
            if before.empty or abs((before.index[-1] - day).days) > 10:
                continue
            price = float(before.iloc[-1])
            if not _finite(price) or price <= 0 or not _finite(r["fwd"]):
                continue
            tasks.append({"ticker": tk, "year": year, "cik": cik, "price": price,
                          "fwd": float(r["fwd"])})
    print(f"  prepared rows: {len(tasks)} across {len({t['ticker'] for t in tasks})} tickers", flush=True)
    if not tasks:
        print("No PIT rows prepared.")
        return 1

    # Process one ticker per task chunk so each worker loads its own caches.
    by_ticker: dict[str, list[dict]] = {}
    for t in tasks:
        by_ticker.setdefault(t["ticker"], []).append(t)
    chunks = [by_ticker[k] for k in sorted(by_ticker)]
    workers = max(1, int(args.pit_workers))
    if workers <= 1 or len(chunks) == 1:
        collected = []
        for i, ch in enumerate(chunks):
            collected.extend(_pit_chunk((ch, ch[0]["ticker"], None)))
            if (i + 1) % 10 == 0:
                print(f"  done {i + 1}/{len(chunks)} tickers", flush=True)
    else:
        from concurrent.futures import ProcessPoolExecutor, as_completed
        collected = []
        with ProcessPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_pit_chunk, (ch, ch[0]["ticker"], None)): ch[0]["ticker"]
                    for ch in chunks}
            done = 0
            for fut in as_completed(futs):
                collected.extend(fut.result())
                done += 1
                if done % 10 == 0 or done == len(futs):
                    print(f"  done {done}/{len(futs)} tickers", flush=True)
    rows = pd.DataFrame(collected)
    err = rows.get("error") if "error" in rows.columns else None
    n_err = int(err.notna().sum()) if err is not None else 0
    print(f"  workers returned {len(rows)} rows; {n_err} rows with errors", flush=True)
    if "error" in rows.columns:
        rows = rows[rows["error"].isna()].copy()

    # Validation against panel fields already computed on the same rows.
    p = panel.rename(columns={"ey": "panel_ey", "bm": "panel_bm",
                              "fwd": "fwd_panel"})
    rows = rows.drop(columns=[c for c in ("panel_ey", "panel_bm", "fwd_panel")
                             if c in rows.columns], errors="ignore")
    rows = rows.merge(p[["ticker", "year", "fwd_panel", "panel_ey", "panel_bm"]],
                      on=["ticker", "year"], how="left")
    rows.to_csv(OUT / "backtest_pit_rows.csv", index=False)

    methods = [
        ("Direct book/market (equity / market cap)", "bm_direct"),
        ("Direct EBIT/EV yield (percent)", "ey_direct"),
        ("Graham Number / price", "graham_ratio"),
        ("Greenwald EPV (5y avg margin, simplified) / price", "epv_ratio"),
        ("Greenwald EPV (trough margin) / price", "epv_trough_ratio"),
        ("DCF (current FCF, 5y+terminal, r 9.5%) / price", "dcf_ratio"),
        ("DCF (5y avg FCF) / price", "dcf_avg_ratio"),
        ("Residual income (5y avg ROE) / price", "ri_ratio"),
        ("12x EBIT fair value / price", "ebit12_ratio"),
        ("Median of 5 fair-value ratios (at least 3)", "median_fv_ratio"),
        ("Mean of 5 fair-value ratios (at least 3)", "mean_fv_ratio"),
        ("25th percentile of 5 fair-value ratios (at least 3)", "p25_fv_ratio"),
    ]
    rng2 = np.random.default_rng(RNG_SEED + 23)
    results = []
    for label, col in methods:
        if col not in rows.columns:
            print("  missing column", col)
            continue
        res = pit_method_stats(rows, col, label, rng2, len(methods))
        if res:
            results.append(res)
    rdf = pd.DataFrame(results)
    if not rdf.empty:
        rdf = rdf.sort_values("mean_net_spread_pts", ascending=False)
    rdf.to_csv(OUT / "backtest_pit_methods.csv", index=False)

    # Summary of valuation levels and Graham/net-net pass screens.
    summary = []
    for label, col in methods:
        if col not in rows.columns:
            continue
        x = pd.to_numeric(rows[col], errors="coerce").dropna()
        if x.empty:
            continue
        summary.append({
            "method": label, "n_obs": int(len(x)),
            "coverage_pct": round(100.0 * len(x) / len(rows), 1),
            "median_signal": round(float(x.median()), 3),
            "p25_signal": round(float(x.quantile(0.25)), 3),
            "p75_signal": round(float(x.quantile(0.75)), 3),
            "pct_above_1": round(float((x > 1).mean() * 100.0), 1),
        })
    pd.DataFrame(summary).to_csv(OUT / "backtest_pit_levels.csv", index=False)

    # Pass screens: Graham defensive, net-net, EPV > price, median FV > price.
    screens = []
    for col, label in (("graham_defensive", "Graham defensive screen"),
                       ("netnet_pass", "Net-net (price <= 2/3 NCAV)")):
        if col not in rows.columns:
            continue
        pass_rows = []
        for y in sorted(rows["year"].unique()):
            g = rows[rows["year"] == y]
            p_ = g[g[col].astype(bool)]
            if len(p_) == 0:
                continue
            pass_rows.append((int(y), float(p_["fwd"].mean()), float(g["fwd"].mean()),
                              len(p_)))
        if pass_rows:
            spread = np.array([r[1] - r[2] for r in pass_rows])
            screens.append({"screen": label, "years": len(pass_rows),
                            "avg_names": round(float(np.mean([r[3] for r in pass_rows])), 1),
                            "mean_spread_pts": round(float(spread.mean() * 100), 2),
                            "t_stat": round(float(spread.mean() / (spread.std(ddof=1) / np.sqrt(len(spread)))) if len(spread) > 1 and spread.std(ddof=1) > 0 else 0.0, 2),
                            "beat_years": f"{int((spread > 0).sum())}/{len(spread)}"})
    for col, label in (("epv_ratio", "EPV above price"),
                       ("median_fv_ratio", "Median of methods above price")):
        if col not in rows.columns:
            continue
        pass_rows = []
        for y in sorted(rows["year"].unique()):
            g = rows[rows["year"] == y]
            p_ = g[g[col] > 1.0]
            if len(p_) < 2:
                continue
            pass_rows.append((int(y), float(p_["fwd"].mean()), float(g["fwd"].mean()),
                              len(p_)))
        if pass_rows:
            spread = np.array([r[1] - r[2] for r in pass_rows])
            screens.append({"screen": label, "years": len(pass_rows),
                            "avg_names": round(float(np.mean([r[3] for r in pass_rows])), 1),
                            "mean_spread_pts": round(float(spread.mean() * 100), 2),
                            "t_stat": round(float(spread.mean() / (spread.std(ddof=1) / np.sqrt(len(spread)))) if len(spread) > 1 and spread.std(ddof=1) > 0 else 0.0, 2),
                            "beat_years": f"{int((spread > 0).sum())}/{len(spread)}"})
    pd.DataFrame(screens).to_csv(OUT / "backtest_pit_screens.csv", index=False)

    # Validation: direct fields vs the existing panel fields.
    both = rows.dropna(subset=["panel_ey", "ey_direct"])
    both_bm = rows.dropna(subset=["panel_bm", "bm_direct"])
    def med_abs(x):
        return round(float(np.median(np.abs(x))), 4) if len(x) else np.nan
    val_summary = {
        "n_rows": len(rows),
        "n_tickers": int(rows["ticker"].nunique()),
        "years": f"{int(rows['year'].min())}-{int(rows['year'].max())}",
        "share_basis_as_filed": int((rows.get("share_basis", "") == "as_filed(no factor)").sum()) if "share_basis" in rows else 0,
        "ey_n": len(both),
        "ey_median_panel": round(float(both["panel_ey"].median()), 3) if len(both) else np.nan,
        "ey_median_direct": round(float(both["ey_direct"].median()), 3) if len(both) else np.nan,
        "ey_median_abs_diff": med_abs(both["ey_direct"] - both["panel_ey"]) if len(both) else np.nan,
        "ey_corr": round(float(both["ey_direct"].corr(both["panel_ey"])), 3) if len(both) > 2 else np.nan,
        "bm_n": len(both_bm),
        "bm_median_abs_diff": med_abs(both_bm["bm_direct"] - both_bm["panel_bm"]) if len(both_bm) else np.nan,
        "bm_corr": round(float(both_bm["bm_direct"].corr(both_bm["panel_bm"])), 3) if len(both_bm) > 2 else np.nan,
        "fwd_corr": round(float(rows["fwd"].corr(rows["fwd_panel"])), 3) if "fwd_panel" in rows else np.nan,
        "fwd_median_abs_diff": med_abs(rows["fwd"] - rows["fwd_panel"]) if "fwd_panel" in rows else np.nan,
    }
    pd.Series(val_summary).to_json(OUT / "backtest_pit_validation.json", indent=2)
    print("\nPIT results:")
    if not rdf.empty:
        print(rdf[['method','coverage_pct','years','net_spread_compounded_pts','mean_net_spread_pts','beat_years_net','t_stat','p_one_sided','first_half_gross_pts','second_half_gross_pts']].to_string(index=False))
    else:
        print("  (no method had enough usable years; sample too small)")
    print("\nScreens:")
    print(pd.DataFrame(screens).to_string(index=False))
    print("\nValidation:", val_summary)
    print(f"wrote {OUT / 'backtest_pit_methods.csv'} ({len(rdf)} rows)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--panels", action="store_true")
    ap.add_argument("--pit", action="store_true")
    ap.add_argument("--pit-tickers", type=int, default=120)
    ap.add_argument("--pit-years", nargs=2, type=int, default=[2014, 2025])
    ap.add_argument("--pit-workers", type=int, default=4)
    args = ap.parse_args()
    if args.check:
        return run_panels(do_check=True)
    rc = 0
    if args.panels or not args.pit:
        rc = run_panels()
    if args.pit:
        rc = run_pit(args) or rc
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
