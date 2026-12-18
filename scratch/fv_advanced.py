#!/usr/bin/env python3
"""Additional fair-value tests: ML/ridge, reverse DCF, ensembles, uncertainty.

Research only. This script does not touch the app, the frozen score, the
frozen reports or the 2010-2025 panels. It writes only files starting with
`advanced_` under reports/fair_value_research/.

Run:
    .venv/bin/python scratch/fv_advanced.py --check
    .venv/bin/python scratch/fv_advanced.py --all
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
from signals import SIGNALS, FROZEN_MIX  # noqa: E402

OUT = ROOT / "reports" / "fair_value_research"
SPREAD_BPS = ms.SPREAD_BPS
BOOT_DRAWS = 3000
SEED = 20261218
ALPHAS = np.array([0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0])
ALL_SIGNALS = list(SIGNALS.keys())
BASE8 = ["book/market", "earnings yield", "free cash flow/assets",
         "shareholder yield", "ROIC", "accruals", "Piotroski",
         "low net operating assets"]
VALUE4 = ["book/market", "earnings yield", "free cash flow/assets",
          "shareholder yield"]
QUALITY4 = ["ROIC", "accruals", "Piotroski", "low net operating assets"]
PIT_METHODS = ["graham_ratio", "epv_ratio", "epv_trough_ratio", "dcf_ratio",
               "dcf_avg_ratio", "ri_ratio", "ebit12_ratio"]
PIT_LABELS = {
    "graham_ratio": "Graham Number",
    "epv_ratio": "Greenwald EPV (5y avg margin)",
    "epv_trough_ratio": "Greenwald EPV (trough margin)",
    "dcf_ratio": "DCF (current FCF)",
    "dcf_avg_ratio": "DCF (5y avg FCF)",
    "ri_ratio": "Residual income",
    "ebit12_ratio": "12x EBIT",
}
TERMINAL_G = 0.025


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _spearman(a, b) -> float:
    x = pd.to_numeric(pd.Series(a), errors="coerce")
    y = pd.to_numeric(pd.Series(b), errors="coerce")
    m = x.notna() & y.notna()
    if int(m.sum()) < 6:
        return np.nan
    xr = x[m].rank()
    yr = y[m].rank()
    if xr.std(ddof=1) == 0 or yr.std(ddof=1) == 0:
        return np.nan
    return float(np.corrcoef(xr.to_numpy(), yr.to_numpy())[0, 1])


def _tstat(vals) -> float:
    a = np.asarray([v for v in vals if np.isfinite(v)], dtype=float)
    if len(a) < 2 or a.std(ddof=1) == 0:
        return 0.0
    return float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a))))


def _sig_dir(name: str) -> tuple[str, bool]:
    return SIGNALS[name]


def rank_panel(d: pd.DataFrame, names: list[str]) -> pd.DataFrame:
    """Directional percentile rank within each year. Higher is better.

    Missing values stay NaN in this raw rank table. Callers choose whether
    to fill missing with 0.5 (equal-weight baseline / ML features).
    """
    out = pd.DataFrame(index=d.index)
    for name in names:
        col, higher = _sig_dir(name)
        r = d.groupby("year", sort=False)[col].transform(
            lambda x: pd.to_numeric(x, errors="coerce").rank(pct=True)
        )
        out[col] = r if higher else (1.0 - r)
    return out


def missing_fraction(d: pd.DataFrame, names: list[str]) -> pd.Series:
    arr = []
    for name in names:
        col, _ = _sig_dir(name)
        arr.append(pd.to_numeric(d[col], errors="coerce").isna().to_numpy())
    mat = np.vstack(arr)
    return pd.Series(mat.mean(axis=0), index=d.index, name="miss_frac")


def precision_weights(d: pd.DataFrame, names: list[str],
                      years: list[int]) -> tuple[dict, pd.DataFrame]:
    """Weights = positive mean yearly rank IC / variance of that IC.

    This is a simple precision proxy: a signal with a steadier and larger
    relation to next-year returns gets more weight. It is estimated only on
    `years` supplied by the caller.
    """
    rows = []
    for name in names:
        col, higher = _sig_dir(name)
        ics = []
        for _, g in d[d["year"].isin(years)].groupby("year", sort=False):
            raw = pd.to_numeric(g[col], errors="coerce")
            r = raw.rank(pct=True)
            if not higher:
                r = 1.0 - r
            ics.append(_spearman(r, g["fwd"]))
        vals = np.asarray([v for v in ics if np.isfinite(v)], dtype=float)
        mean_ic = float(vals.mean()) if len(vals) else 0.0
        var_ic = float(vals.var(ddof=1)) if len(vals) > 1 else 0.04
        raw_w = max(mean_ic, 0.0) / max(var_ic, 0.0025)
        rows.append({"signal": name, "column": col, "n_years": len(vals),
                     "mean_ic": mean_ic, "var_ic": var_ic, "raw_weight": raw_w})
    wdf = pd.DataFrame(rows)
    total = float(wdf["raw_weight"].sum())
    if total <= 0:
        wdf["weight"] = 1.0 / len(wdf)
    else:
        wdf["weight"] = wdf["raw_weight"] / total
    weights = dict(zip(wdf["signal"], wdf["weight"]))
    return weights, wdf


def weighted_rank_score(rank_filled: pd.DataFrame, weights: dict) -> pd.Series:
    total = sum(float(w) for w in weights.values())
    if total <= 0:
        return pd.Series(np.nan, index=rank_filled.index)
    s = pd.Series(0.0, index=rank_filled.index)
    for name, w in weights.items():
        if float(w) == 0:
            continue
        col, _ = _sig_dir(name)
        s = s + float(w) * rank_filled[col]
    return s / total


# ---------------------------------------------------------------------------
# Ridge model
# ---------------------------------------------------------------------------
def fit_ridge(X: np.ndarray, y: np.ndarray, Xte: np.ndarray, alpha: float):
    """Ridge with intercept, standardizing features on the training rows only.

    Penalty is alpha * n_train. Intercept is not penalized.
    """
    mu = np.nanmean(X, axis=0)
    sd = np.nanstd(X, axis=0)
    sd = np.where((~np.isfinite(sd)) | (sd < 1e-9), 1.0, sd)
    mu = np.where(np.isfinite(mu), mu, 0.0)
    Xs = (X - mu) / sd
    Xt = (Xte - mu) / sd
    ym = float(np.nanmean(y))
    yc = y - ym
    A = np.column_stack([np.ones(len(Xs)), Xs])
    At = np.column_stack([np.ones(len(Xt)), Xt])
    pen = np.eye(A.shape[1])
    pen[0, 0] = 0.0
    lam = max(float(alpha), 0.0) * max(len(Xs), 1)
    beta = np.linalg.solve(A.T @ A + lam * pen, A.T @ yc)
    return At @ beta + ym, beta, mu, sd


def tune_alpha(X, y, fwd, years_arr, train_mask):
    """Choose alpha by leave-one-training-year-out rank IC."""
    years = sorted(pd.Series(years_arr[train_mask]).unique())
    best_alpha, best_score = float(ALPHAS[0]), -999.0
    ic_by_alpha = {}
    for alpha in ALPHAS:
        ics = []
        for yr in years:
            val = train_mask & (years_arr == yr)
            tr = train_mask & (years_arr != yr)
            if val.sum() < 30 or tr.sum() < 50:
                continue
            pred, _, _, _ = fit_ridge(X[tr], y[tr], X[val], alpha)
            ics.append(_spearman(pred, fwd[val]))
        score = float(np.nanmean(ics)) if ics else -999.0
        ic_by_alpha[float(alpha)] = score
        if score > best_score:
            best_score, best_alpha = score, float(alpha)
    return best_alpha, best_score, ic_by_alpha


def prepare_model_frame(d: pd.DataFrame):
    """Return X, y, feature names for the panel in row order."""
    d = d.reset_index(drop=True)
    ranks_raw = rank_panel(d, ALL_SIGNALS)
    ranks_filled = ranks_raw.fillna(0.5)
    miss = missing_fraction(d, ALL_SIGNALS)
    Xdf = ranks_filled.copy()
    Xdf["miss_frac"] = miss
    y = d.groupby("year", sort=False)["fwd"].transform(
        lambda x: pd.to_numeric(x, errors="coerce").rank(pct=True)
    ).to_numpy(dtype=float)
    return d, Xdf.to_numpy(dtype=float), y, list(Xdf.columns), ranks_raw


def eval_score(d: pd.DataFrame, score: pd.Series, label: str, years: list[int],
               panel: str = "large", extra: dict | None = None) -> dict | None:
    dd = d[d["year"].isin(years)].copy()
    if dd.empty:
        return None
    ss = pd.Series(score, index=d.index).reindex(dd.index)
    rows, skipped = ms.yearly(dd, ss)
    if not rows:
        return None
    st = ms.stats(rows, skipped)
    t, p = fl.t_and_p(rows, SPREAD_BPS)
    net = np.array([r[1] - r[2] - r[4] * 2 * SPREAD_BPS / 10000.0 for r in rows])
    rng = np.random.default_rng(SEED)
    boot = rng.choice(net, size=(BOOT_DRAWS, len(net)), replace=True).mean(axis=1)
    lo, hi = np.percentile(boot, [5, 95])
    ics = []
    tmp = dd.assign(_s=ss)
    for _, g in tmp.groupby("year", sort=False):
        x = g[["_s", "fwd"]].dropna()
        if len(x) >= 6:
            ics.append(_spearman(x["_s"], x["fwd"]))
    rank_ic = float(np.nanmean(ics)) if ics else np.nan
    valid = ss.notna() & dd["fwd"].notna()
    out = {
        "panel": panel,
        "period": f"{min(years)}-{max(years)}",
        "method": label,
        "n_obs": int(valid.sum()),
        "coverage_pct": round(100.0 * valid.mean(), 1),
        "years": int(len(rows)),
        "years_skipped": int(skipped),
        "avg_holdings": round(float(np.mean([r[3] for r in rows])), 1),
        "mean_net_spread_pts": round(float(net.mean() * 100.0), 2),
        "net_spread_compounded_pts": round(float(st["net_spread"]), 2),
        "gross_spread_compounded_pts": round(float(st["spread"]), 2),
        "net_cagr_pct": round(float(st["net_cagr"]), 2),
        "universe_cagr_pct": round(float(st["universe"]), 2),
        "years_beaten": f"{st['beat_net']}/{st['years']}",
        "turnover_pct": round(float(st["turnover"]), 0),
        "t_stat": round(float(t), 2),
        "p_one_sided": round(float(p), 4),
        "bootstrap_ci90_low_pts": round(float(lo * 100.0), 2),
        "bootstrap_ci90_high_pts": round(float(hi * 100.0), 2),
        "rank_ic": round(float(rank_ic), 4) if np.isfinite(rank_ic) else np.nan,
    }
    if extra:
        out.update(extra)
    return out


def run_ridge_panel(path: Path, panel_name: str, train_years: list[int],
                    test_years: list[int], save_yearly: bool = False):
    """Fixed-split ridge, walk-forward ridge, and simple baselines."""
    d, X, y, feat_names, ranks = prepare_model_frame(ms.load(path))
    d = d.reset_index(drop=True)
    years_arr = d["year"].to_numpy()
    fwd = d["fwd"].to_numpy(dtype=float)
    train_mask = np.isin(years_arr, train_years)
    test_mask = np.isin(years_arr, test_years)

    # Simple baselines, filled missing at 0.5 so coverage is complete.
    rf = ranks.fillna(0.5)
    miss = missing_fraction(d, ALL_SIGNALS)
    # feature matrix already built; but use exact same rank fill
    eval_rows = []
    eval_rows.append(eval_score(d, rf[[_sig_dir(n)[0] for n in VALUE4]].mean(axis=1),
                                "EW rank: 4 value signals (missing=0.5)", test_years, panel_name))
    eval_rows.append(eval_score(d, rf[[_sig_dir(n)[0] for n in BASE8]].mean(axis=1),
                                "EW rank: 8 value+quality signals (missing=0.5)", test_years, panel_name))
    eval_rows.append(eval_score(d, rf[[_sig_dir(n)[0] for n in BASE8]].median(axis=1),
                                "Median rank: 8 value+quality signals (missing=0.5)", test_years, panel_name))
    eval_rows.append(eval_score(d, rf[[_sig_dir(n)[0] for n in ALL_SIGNALS]].mean(axis=1),
                                "EW rank: all 23 signals (missing=0.5)", test_years, panel_name))
    vq = 0.5 * rf[[_sig_dir(n)[0] for n in VALUE4]].mean(axis=1) + \
         0.5 * rf[[_sig_dir(n)[0] for n in QUALITY4]].mean(axis=1)
    eval_rows.append(eval_score(d, vq, "Value+quality weighted rank (50/50)", test_years, panel_name))
    vq75 = 0.75 * rf[[_sig_dir(n)[0] for n in VALUE4]].mean(axis=1) + \
           0.25 * rf[[_sig_dir(n)[0] for n in QUALITY4]].mean(axis=1)
    eval_rows.append(eval_score(d, vq75, "Value-tilted rank (75/25 value/quality)", test_years, panel_name))
    # Require all components, comparable to the app's complete-case rule.
    complete_score = ranks[[_sig_dir(n)[0] for n in BASE8]].dropna().mean(axis=1)
    eval_rows.append(eval_score(d, complete_score,
                                "EW rank: 8 signals, complete cases only", test_years, panel_name))
    frozen_score = ms.score_frame(d, FROZEN_MIX)
    eval_rows.append(eval_score(d, frozen_score, "Benchmark: App four-signal frozen mix", test_years, panel_name))

    # Fixed precision weights trained on train_years only.
    w_fixed, wdf = precision_weights(d, BASE8, train_years)
    wdf["panel"] = panel_name
    wdf["kind"] = "fixed_train"
    score_prec_fixed = weighted_rank_score(rf, w_fixed)
    eval_rows.append(eval_score(d, score_prec_fixed,
                                "Precision-weighted rank: 8 signals (train IC/var)",
                                test_years, panel_name))
    # Expanding precision weights: for each test year use only prior years.
    score_prec_exp = pd.Series(np.nan, index=d.index)
    for yr in test_years:
        prior = [int(v) for v in sorted(d.loc[d["year"] < yr, "year"].unique())]
        if len(prior) < 2:
            continue
        w_y, _ = precision_weights(d, BASE8, prior)
        idx = d.index[d["year"] == yr]
        score_prec_exp.loc[idx] = weighted_rank_score(rf.loc[idx], w_y)
    eval_rows.append(eval_score(d, score_prec_exp,
                                "Precision-weighted rank: 8 signals (expanding IC/var)",
                                test_years, panel_name))

    # Fixed split ridge (train 2010-2017, test 2018-2025).
    alpha_fixed, cv_ic, _ = tune_alpha(X, y, fwd, years_arr, train_mask)
    pred_fixed = np.full(len(d), np.nan)
    if test_mask.sum() > 0:
        pr, beta_fixed, mu_fixed, sd_fixed = fit_ridge(
            X[train_mask], y[train_mask], X[test_mask], alpha_fixed)
        pred_fixed[test_mask] = pr
    eval_rows.append(eval_score(d, pd.Series(pred_fixed, index=d.index),
                                "Ridge ML: 23 signals + missing share (fixed train)",
                                test_years, panel_name,
                                extra={"alpha": alpha_fixed, "cv_rank_ic": round(cv_ic, 4)}))

    # Walk-forward ridge: retrain each test year on all prior years.
    pred_walk = np.full(len(d), np.nan)
    alphas_walk = []
    for yr in test_years:
        tr = years_arr < yr
        te = years_arr == yr
        if tr.sum() < 100 or te.sum() < 10:
            continue
        alpha_y, cv_ic_y, _ = tune_alpha(X, y, fwd, years_arr, tr)
        pr, _, _, _ = fit_ridge(X[tr], y[tr], X[te], alpha_y)
        pred_walk[te] = pr
        alphas_walk.append({"panel": panel_name, "test_year": int(yr),
                            "alpha": alpha_y, "cv_rank_ic": round(cv_ic_y, 4),
                            "n_train": int(tr.sum())})
    eval_rows.append(eval_score(d, pd.Series(pred_walk, index=d.index),
                                "Ridge ML: 23 signals + missing share (walk-forward)",
                                test_years, panel_name))

    # Feature-set sensitivity: ridge on 4 value signals and on 8 value+quality.
    for feats, label in ((VALUE4, "Ridge ML: 4 value signals (fixed train)"),
                         (BASE8, "Ridge ML: 8 value+quality signals (fixed train)")):
        Xf = rf[[_sig_dir(n)[0] for n in feats]].copy()
        Xf["miss_frac"] = missing_fraction(d, feats)
        Xf = Xf.to_numpy(dtype=float)
        alpha_f, cv_f, _ = tune_alpha(Xf, y, fwd, years_arr, train_mask)
        pred_f = np.full(len(d), np.nan)
        if test_mask.sum() > 0:
            pr_f, _, _, _ = fit_ridge(Xf[train_mask], y[train_mask], Xf[test_mask], alpha_f)
            pred_f[test_mask] = pr_f
        eval_rows.append(eval_score(d, pd.Series(pred_f, index=d.index), label,
                                    test_years, panel_name,
                                    extra={"alpha": alpha_f, "cv_rank_ic": round(cv_f, 4)}))

    # Coefficients from fixed split for interpretation (standardized features).
    coef_rows = []
    if test_mask.sum() > 0:
        _, beta_fixed, mu_fixed, sd_fixed = fit_ridge(
            X[train_mask], y[train_mask], X[test_mask], alpha_fixed)
        for j, nm in enumerate(feat_names):
            coef_rows.append({"panel": panel_name, "feature": nm,
                              "coef_standardized": float(beta_fixed[j + 1]),
                              "alpha": alpha_fixed})
    out = pd.DataFrame([r for r in eval_rows if r is not None])
    return out, pd.DataFrame(coef_rows), pd.DataFrame(alphas_walk), wdf


# ---------------------------------------------------------------------------
# Reverse DCF / implied growth
# ---------------------------------------------------------------------------
def dcf_fade_ev(fcf0, g, r, years=10, terminal_g=TERMINAL_G):
    if not (np.isfinite(fcf0) and fcf0 > 0 and np.isfinite(g) and np.isfinite(r)
            and r > terminal_g + 0.005):
        return np.nan
    pv, cf = 0.0, fcf0
    for t in range(1, years + 1):
        gt = g + (terminal_g - g) * (t - 1) / max(1, years - 1)
        cf *= 1.0 + gt
        pv += cf / (1.0 + r) ** t
    pv += cf * (1.0 + terminal_g) / (r - terminal_g) / (1.0 + r) ** years
    return float(pv)


def reverse_growth(fcf0, r, target_ev, lo=-0.50, hi=1.00):
    """Solve 10-year fade growth; return (value, status)."""
    if not (np.isfinite(fcf0) and fcf0 > 0):
        return np.nan, "non_positive_fcf"
    if not (np.isfinite(r) and r > TERMINAL_G + 0.005):
        return np.nan, "invalid_wacc"
    if not (np.isfinite(target_ev) and target_ev > 0):
        return np.nan, "invalid_ev"
    v_lo = dcf_fade_ev(fcf0, lo, r)
    v_hi = dcf_fade_ev(fcf0, hi, r)
    if v_lo > target_ev:
        return np.nan, "below_-50pct"
    if v_hi < target_ev:
        return np.nan, "above_100pct"
    a, b = lo, hi
    for _ in range(80):
        mid = (a + b) / 2.0
        if dcf_fade_ev(fcf0, mid, r) < target_ev:
            a = mid
        else:
            b = mid
    return float((a + b) / 2.0), "solved"


def run_reverse_dcf():
    df = pd.read_csv(OUT / "stock_methods.csv")
    if "industry" not in df.columns:
        raise ValueError("stock_methods.csv has no industry column")
    target_ev = df["price"] * df["shares"] + df["net_debt"]
    rows = []
    for i, r in df.iterrows():
        g_l, st_l = reverse_growth(r.get("fcf_use", np.nan), r.get("wacc", np.nan),
                                   target_ev.iloc[i])
        g_a, st_a = reverse_growth(r.get("fcf_avg", np.nan), r.get("wacc", np.nan),
                                   target_ev.iloc[i])
        rows.append({
            "ticker": r.get("ticker"), "company": r.get("company"),
            "sector": r.get("sector"), "industry": r.get("industry"),
            "price": r.get("price"), "shares": r.get("shares"),
            "net_debt": r.get("net_debt"), "wacc": r.get("wacc"),
            "fcf_use": r.get("fcf_use"), "fcf_avg": r.get("fcf_avg"),
            "revenue_growth": r.get("revenue_growth"),
            "implied_g_latest": g_l, "status_latest": st_l,
            "implied_g_avg": g_a, "status_avg": st_a,
            "fv_dcf_fcf10_fade": r.get("fv_dcf_fcf10_fade"),
            "scan_fv": r.get("scan_fv"),
        })
    out = pd.DataFrame(rows)
    out["fcf_yield_ev"] = np.where(target_ev > 0, df["fcf_use"].to_numpy() / target_ev.to_numpy(), np.nan)
    out["scan_fv_over_price"] = out["scan_fv"] / out["price"]
    out["gap_vs_realised"] = out["implied_g_latest"] - out["revenue_growth"]
    out.to_csv(OUT / "advanced_reverse_dcf.csv", index=False)

    # Validate our solver against the saved fv_dcf_fcf10_fade and existing column.
    check = out[(out["status_latest"] == "solved") &
                out["fv_dcf_fcf10_fade"].notna() & (out["fv_dcf_fcf10_fade"] > 0)]
    recon = []
    for _, r in check.iterrows():
        # If price equals saved DCF/share, implied growth should equal the
        # historical growth input used by the sibling script.
        price_dcf = r["fv_dcf_fcf10_fade"]
        te = price_dcf * r["shares"] + r["net_debt"]
        g, st = reverse_growth(r["fcf_use"], r["wacc"], te)
        recon.append({"ticker": r["ticker"], "implied_g_from_saved_dcf": g,
                      "saved_revenue_growth": r["revenue_growth"],
                      "status": st})
    rec = pd.DataFrame(recon)
    if len(rec):
        rec["abs_diff"] = (rec["implied_g_from_saved_dcf"] - rec["saved_revenue_growth"]).abs()
        rec.to_csv(OUT / "advanced_reverse_dcf_validation.csv", index=False)

    # Sector summary for the latest-FCF implied growth.
    solved = out[out["status_latest"] == "solved"].copy()
    sectors = []
    for sec, g in out.groupby("sector", sort=False):
        s = g[g["status_latest"] == "solved"]
        if len(g) < 10:
            continue
        sectors.append({
            "sector": sec, "n": len(g), "n_solved": len(s),
            "solved_pct": round(100.0 * len(s) / len(g), 1),
            "n_above_100pct": int((g["status_latest"] == "above_100pct").sum()),
            "n_non_positive_fcf": int((g["status_latest"] == "non_positive_fcf").sum()),
            "median_implied_g": round(float(s["implied_g_latest"].median()) * 100, 2) if len(s) else np.nan,
            "p25_implied_g": round(float(s["implied_g_latest"].quantile(.25)) * 100, 2) if len(s) else np.nan,
            "p75_implied_g": round(float(s["implied_g_latest"].quantile(.75)) * 100, 2) if len(s) else np.nan,
            "pct_gt_15": round(100.0 * (s["implied_g_latest"] > 0.15).mean(), 1) if len(s) else np.nan,
            "pct_gt_30": round(100.0 * (s["implied_g_latest"] > 0.30).mean(), 1) if len(s) else np.nan,
            "median_realised_rev_g": round(float(s["revenue_growth"].median()) * 100, 2) if len(s) else np.nan,
            "median_gap": round(float(s["gap_vs_realised"].median()) * 100, 2) if len(s) else np.nan,
        })
    pd.DataFrame(sectors).to_csv(OUT / "advanced_reverse_dcf_sector.csv", index=False)
    return out


# ---------------------------------------------------------------------------
# Pilot ensemble and uncertainty
# ---------------------------------------------------------------------------
def run_pilot_ensemble():
    pit = pd.read_csv(OUT / "backtest_pit_rows.csv")
    pit = pit[pit["fwd"].notna()].copy()
    # Method ratio ranks: higher = cheaper, within each year.
    ranks = pd.DataFrame(index=pit.index)
    for c in PIT_METHODS:
        ranks[c] = pit.groupby("year", sort=False)[c].transform(
            lambda x: pd.to_numeric(x, errors="coerce").rank(pct=True))
    avail = ranks.notna().sum(axis=1)
    ew = ranks.mean(axis=1).where(avail >= 3)
    med = ranks.median(axis=1).where(avail >= 3)
    q25 = ranks.quantile(0.25, axis=1).where(avail >= 3)
    train_years = [y for y in sorted(pit["year"].unique()) if y <= 2018]
    test_years = [y for y in sorted(pit["year"].unique()) if y >= 2019]
    # Precision weights based on training-year rank IC with next-year return.
    wrows = []
    for c in PIT_METHODS:
        ics = []
        for _, g in pit[pit["year"].isin(train_years)].groupby("year", sort=False):
            ics.append(_spearman(g[c], g["fwd"]))
        vals = np.asarray([v for v in ics if np.isfinite(v)], dtype=float)
        mean_ic = float(vals.mean()) if len(vals) else 0.0
        var_ic = float(vals.var(ddof=1)) if len(vals) > 1 else 0.04
        wrows.append({"method": c, "mean_ic_train": mean_ic, "var_ic_train": var_ic,
                      "raw_weight": max(mean_ic, 0.0) / max(var_ic, 0.0025)})
    wdf = pd.DataFrame(wrows)
    total = wdf["raw_weight"].sum()
    wdf["weight"] = wdf["raw_weight"] / total if total > 0 else 1.0 / len(wdf)
    wmap = dict(zip(wdf["method"], wdf["weight"]))
    # Simple inverse-dispersion weights: 1 / variance of log ratio in training years.
    vrows = []
    for c in PIT_METHODS:
        logs = np.log(pd.to_numeric(pit.loc[pit["year"].isin(train_years), c], errors="coerce"))
        logs = logs[(logs > -5) & (logs < 5)]
        var = float(logs.var(ddof=1)) if len(logs) > 2 else 0.25
        vrows.append({"method": c, "var_log_ratio_train": var,
                      "raw_invdisp": 1.0 / max(var, 0.01)})
    vdf = pd.DataFrame(vrows)
    tot_v = float(vdf["raw_invdisp"].sum())
    vdf["inv_disp_weight"] = vdf["raw_invdisp"] / tot_v if tot_v > 0 else 1.0 / len(vdf)
    wdf = wdf.merge(vdf, on="method", how="left")
    vmap = dict(zip(vdf["method"], vdf["inv_disp_weight"]))
    prec = pd.Series(np.nan, index=pit.index)
    invdisp = pd.Series(np.nan, index=pit.index)
    for i in pit.index:
        rs = ranks.loc[i]
        ok = rs.notna()
        if ok.sum() >= 3:
            ww = np.array([wmap[c] for c in PIT_METHODS])[ok.to_numpy()]
            prec.loc[i] = float((rs[ok].to_numpy() * ww).sum() / ww.sum())
            wv = np.array([vmap[c] for c in PIT_METHODS])[ok.to_numpy()]
            invdisp.loc[i] = float((rs[ok].to_numpy() * wv).sum() / wv.sum())
    rows = []
    rows.append(eval_score(pit, ew, "Pilot EW rank of 7 methods (>=3 available)",
                           train_years, "pilot", extra={"period": "train_2014-2018"}))
    rows.append(eval_score(pit, ew, "Pilot EW rank of 7 methods (>=3 available)",
                           test_years, "pilot", extra={"period": "test_2019-2025"}))
    rows.append(eval_score(pit, med, "Pilot median rank of 7 methods (>=3 available)",
                           test_years, "pilot", extra={"period": "test_2019-2025"}))
    rows.append(eval_score(pit, q25, "Pilot conservative 25th-pct rank of 7 methods",
                           test_years, "pilot", extra={"period": "test_2019-2025"}))
    rows.append(eval_score(pit, prec, "Pilot precision-weighted rank (train IC/var)",
                           test_years, "pilot", extra={"period": "test_2019-2025"}))
    rows.append(eval_score(pit, invdisp, "Pilot inverse-dispersion weighted rank (1/var log ratio)",
                           test_years, "pilot", extra={"period": "test_2019-2025"}))
    # Full-period descriptive rows.
    all_years = sorted(pit["year"].unique())
    rows.append(eval_score(pit, ew, "Pilot EW rank of 7 methods (>=3 available)",
                           all_years, "pilot", extra={"period": "all_2014-2025_descriptive"}))
    rows.append(eval_score(pit, prec, "Pilot precision-weighted rank (train 2014-18 weights)",
                           all_years, "pilot", extra={"period": "all_2014-2025_descriptive"}))
    res = pd.DataFrame([r for r in rows if r is not None])
    res.to_csv(OUT / "advanced_ensemble.csv", index=False)
    wdf.to_csv(OUT / "advanced_pilot_weights.csv", index=False)
    return res, wdf


def _annual_fwd_vol(pit: pd.DataFrame) -> pd.Series:
    import build_panel as bp
    cache = {}
    vols = []
    for _, r in pit.iterrows():
        tk = str(r["ticker"])
        if tk not in cache:
            try:
                cache[tk] = bp.price_series(tk)
            except Exception:
                cache[tk] = None
        s = cache[tk]
        vol = np.nan
        if s is not None and not s.empty:
            start = pd.Timestamp(f"{int(r['year'])}-07-01")
            end = start + pd.DateOffset(years=1)
            w = s.loc[(s.index >= start) & (s.index <= end)]
            if len(w) >= 30:
                rets = w.pct_change().dropna()
                if len(rets) >= 20:
                    vol = float(rets.std(ddof=1) * np.sqrt(252.0))
        vols.append(vol)
    return pd.Series(vols, index=pit.index, name="fwd_vol")


def _yearly_ic_t(d: pd.DataFrame, xcol: str, ycol: str) -> tuple[float, float, int]:
    ics = []
    for _, g in d.groupby("year", sort=False):
        v = _spearman(g[xcol], g[ycol])
        if np.isfinite(v):
            ics.append(v)
    if not ics:
        return np.nan, 0.0, 0
    return float(np.mean(ics)), _tstat(ics), len(ics)


def _quintile_diff(d: pd.DataFrame, sort_col: str, target_col: str,
                   min_n: int = 15) -> tuple[float, float, int, float, int]:
    diffs = []
    years = 0
    for _, g in d.groupby("year", sort=False):
        x = g[[sort_col, target_col]].dropna()
        if len(x) < min_n or x[sort_col].nunique() < 5:
            continue
        q = pd.qcut(x[sort_col].rank(method="first"), 5, labels=False)
        hi = x.loc[q == 4, target_col].mean()
        lo = x.loc[q == 0, target_col].mean()
        diffs.append(hi - lo)
        years += 1
    if not diffs:
        return np.nan, 0.0, 0, np.nan, 0
    arr = np.asarray(diffs)
    return float(arr.mean()), _tstat(diffs), len(diffs), float((arr > 0).mean()), years


def _control_regression(d: pd.DataFrame, target_col: str, control_col: str,
                        disp_col: str, min_n: int = 20):
    """Per-year OLS of target rank on control rank and dispersion rank."""
    betas, rsqs = [], []
    for _, g in d.groupby("year", sort=False):
        x = g[[target_col, control_col, disp_col]].dropna()
        if len(x) < min_n:
            continue
        y = x[target_col].rank(pct=True).to_numpy(dtype=float)
        x1 = x[control_col].rank(pct=True).to_numpy(dtype=float)
        x2 = x[disp_col].rank(pct=True).to_numpy(dtype=float)
        if np.std(x2) == 0:
            continue
        A = np.column_stack([np.ones(len(x)), x1, x2])
        beta, *_ = np.linalg.lstsq(A, y, rcond=None)
        resid = y - A @ beta
        ss_tot = ((y - y.mean()) ** 2).sum()
        r2 = 1.0 - (resid ** 2).sum() / ss_tot if ss_tot > 0 else np.nan
        betas.append(float(beta[2]))
        rsqs.append(float(r2))
    if not betas:
        return np.nan, 0.0, 0
    return float(np.mean(betas)), _tstat(betas), len(betas)


def run_uncertainty():
    pit = pd.read_csv(OUT / "backtest_pit_rows.csv")
    pit = pit[pit["fwd"].notna()].copy()
    # Forward 1-year realized volatility from saved split-adjusted prices.
    pit["fwd_vol"] = _annual_fwd_vol(pit)
    ratios = pit[PIT_METHODS].apply(pd.to_numeric, errors="coerce")
    ratios = ratios.where((ratios > 0) & (ratios <= 20))
    avail = ratios.notna().sum(axis=1)
    logs = np.log(ratios)
    # Method dispersion: std of log ratios across available methods.
    disp = logs.std(axis=1, ddof=0).where(avail >= 3)
    median_log = logs.median(axis=1).where(avail >= 3)
    iqr_log = np.log(ratios).quantile(0.75, axis=1) - np.log(ratios).quantile(0.25, axis=1)
    pit["method_count"] = avail
    pit["dispersion_logstd"] = disp
    pit["dispersion_iqr_log"] = iqr_log.where(avail >= 3)
    pit["median_log_ratio"] = median_log
    pit["median_fv_ratio"] = np.exp(median_log)
    pit.to_csv(OUT / "advanced_pit_uncertainty.csv", index=False)

    rows = []
    # Full pilot and two halves.
    periods = [("all_2014-2025", sorted(pit["year"].unique())),
               ("2014-2019", [y for y in sorted(pit["year"].unique()) if y <= 2019]),
               ("2020-2025", [y for y in sorted(pit["year"].unique()) if y >= 2020])]
    for pname, yrs in periods:
        sub = pit[pit["year"].isin(yrs) & pit["dispersion_logstd"].notna()].copy()
        for target, scale in (("fwd", 100.0), ("fwd_vol", 100.0)):
            sub2 = sub[sub[target].notna()]
            if sub2.empty:
                continue
            ic, ict, ny = _yearly_ic_t(sub2, "dispersion_logstd", target)
            qm, qt, nq, share_pos, _ = _quintile_diff(sub2, "dispersion_logstd", target)
            beta, bt, nb = _control_regression(sub2, target, "median_log_ratio",
                                               "dispersion_logstd")
            rows.append({
                "dataset": "pilot_methods", "period": pname, "target": target,
                "n_obs": len(sub2), "years": int(sub2["year"].nunique()),
                "mean_rank_ic": round(ic, 4) if np.isfinite(ic) else np.nan,
                "ic_t": round(ict, 2), "quintile_high_minus_low_pts": round(qm * scale, 2) if np.isfinite(qm) else np.nan,
                "quintile_t": round(qt, 2),
                "quintile_share_positive": round(share_pos, 2) if np.isfinite(share_pos) else np.nan,
                "beta_dispersion_control": round(beta, 4) if np.isfinite(beta) else np.nan,
                "beta_t": round(bt, 2),
            })

    # Panel version: dispersion of 8 directional signal ranks.
    d = ms.load(ROOT / "data" / "panel.csv").reset_index(drop=True)
    raw_avail = np.vstack([pd.to_numeric(d[_sig_dir(n)[0]], errors="coerce").notna().to_numpy()
                           for n in BASE8]).sum(axis=0)
    ranks = rank_panel(d, BASE8)
    pan_disp = ranks.std(axis=1, ddof=0).where(raw_avail >= 4)
    pan_mean = ranks.mean(axis=1).where(raw_avail >= 4)
    pdiff = pd.DataFrame({"year": d["year"], "fwd": d["fwd"],
                          "dispersion": pan_disp, "mean_rank": pan_mean})
    pdiff.to_csv(OUT / "advanced_panel_uncertainty.csv", index=False)
    for pname, yrs in (("all_2010-2025", sorted(d["year"].unique())),
                       ("2010-2017", [y for y in sorted(d["year"].unique()) if y <= 2017]),
                       ("2018-2025", [y for y in sorted(d["year"].unique()) if y >= 2018])):
        sub = pdiff[pdiff["year"].isin(yrs) & pdiff["dispersion"].notna()].copy()
        ic, ict, ny = _yearly_ic_t(sub, "dispersion", "fwd")
        qm, qt, nq, share_pos, _ = _quintile_diff(sub, "dispersion", "fwd", min_n=50)
        beta, bt, nb = _control_regression(sub, "fwd", "mean_rank", "dispersion", min_n=50)
        rows.append({
            "dataset": "panel_8signals", "period": pname, "target": "fwd",
            "n_obs": len(sub), "years": int(sub["year"].nunique()),
            "mean_rank_ic": round(ic, 4) if np.isfinite(ic) else np.nan,
            "ic_t": round(ict, 2),
            "quintile_high_minus_low_pts": round(qm * 100.0, 2) if np.isfinite(qm) else np.nan,
            "quintile_t": round(qt, 2),
            "quintile_share_positive": round(share_pos, 2) if np.isfinite(share_pos) else np.nan,
            "beta_dispersion_control": round(beta, 4) if np.isfinite(beta) else np.nan,
            "beta_t": round(bt, 2),
        })
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "advanced_disagreement.csv", index=False)
    return res


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def selfcheck() -> int:
    fails = []
    # 1. Ridge: alpha=0 reproduces a hand-worked OLS line; alpha>0 shrinks.
    X = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0], [2.0, 1.0]])
    y = 2.0 + 3.0 * X[:, 0] - 1.0 * X[:, 1]
    pred, beta, mu, sd = fit_ridge(X, y, X[:2], 0.0)
    if not np.allclose(pred, y[:2], atol=1e-6):
        fails.append("ridge alpha=0 does not reproduce exact linear fit")
    # Coefs are on standardized features: raw coef x training sd.
    if abs(beta[1] / sd[0] - 3.0) > 1e-4 or abs(beta[2] / sd[1] + 1.0) > 1e-4:
        fails.append("ridge coefficients wrong on hand example")
    _, beta_shrunk, _, _ = fit_ridge(X, y, X[:2], 0.5)
    if not (abs(beta_shrunk[1]) < abs(beta[1]) and abs(beta_shrunk[2]) < abs(beta[2])):
        fails.append("ridge alpha>0 did not shrink coefficients")
    # 2. Reverse DCF: solve for a growth we pick, feed its value as target.
    fcf, r, g_true = 100.0, 0.10, 0.05
    ev_true = dcf_fade_ev(fcf, g_true, r)
    g_got, st = reverse_growth(fcf, r, ev_true)
    if st != "solved" or abs(g_got - g_true) > 1e-4:
        fails.append(f"reverse DCF hand check failed: {g_got} vs {g_true}, status {st}")
    # 3. Dispersion hand check: log std of [1,2,4] values.
    vals = np.log(np.array([1.0, 2.0, 4.0]))
    # mean log = log(2); deviations are -log2, 0, +log2; population std = log2*sqrt(2/3)
    want = np.log(2.0) * np.sqrt(2.0 / 3.0)
    got = float(np.std(vals, ddof=0))
    if abs(got - want) > 1e-9:
        fails.append("dispersion hand check failed")
    # 4. Precision weights sum to one.
    d = pd.DataFrame({
        "year": [2010] * 6 + [2011] * 6,
        "fwd": [0.1, 0.2, -0.1, 0.05, 0.3, 0.0, 0.15, -0.05, 0.2, 0.1, 0.0, 0.25],
        "bm": [1, 2, 3, 4, 5, 6, 6, 5, 4, 3, 2, 1],
        "ey": [2, 1, 4, 3, 6, 5, 1, 2, 3, 4, 5, 6],
    })
    # Precision weights: call the real helper, then check normalization and
    # non-negativity. A hard-coded dummy dictionary would prove nothing.
    w, wdf = precision_weights(d, ["book/market", "earnings yield"], [2010, 2011])
    if abs(sum(w.values()) - 1.0) > 1e-12 or any(v < 0 for v in w.values()):
        fails.append("precision weights do not sum to one or are negative")
    if set(w) != {"book/market", "earnings yield"}:
        fails.append("precision weights dropped a signal")
    if not np.allclose(wdf["raw_weight"].to_numpy(), np.maximum(wdf["mean_ic"].to_numpy(), 0.0) / np.maximum(wdf["var_ic"].to_numpy(), 0.0025)):
        fails.append("precision weight formula mismatch")
    # 5. Sample row: check the implied growth from the earlier saved column is
    # reproducible for one ticker if present.
    rev_path = OUT / "advanced_reverse_dcf.csv"
    if rev_path.exists():
        rv = pd.read_csv(rev_path)
        row = rv[(rv["ticker"] == "BBY") & (rv["status_latest"] == "solved")]
        if not row.empty:
            val = dcf_fade_ev(float(row.iloc[0]["fcf_use"]),
                              float(row.iloc[0]["implied_g_latest"]),
                              float(row.iloc[0]["wacc"]))
            want_ev = float(row.iloc[0]["price"]) * float(row.iloc[0]["shares"]) + float(row.iloc[0]["net_debt"])
            if abs(val - want_ev) / want_ev > 1e-4:
                fails.append("BBY reverse DCF does not reproduce target EV")
    if fails:
        print("CHECK FAILED:")
        for f in fails:
            print(" -", f)
        return 1
    print("all advanced method checks passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.check and not args.all:
        return selfcheck()
    t0 = time.time()
    print("Running advanced tests...", flush=True)
    # 1. Ridge / ML / ensemble on large panel + robustness.
    large, coef, alphas, weights = run_ridge_panel(
        ROOT / "data" / "panel.csv", "large", list(range(2010, 2018)),
        list(range(2018, 2026)), save_yearly=True)
    mid, coef_m, alphas_m, weights_m = run_ridge_panel(
        ROOT / "data" / "panel_mid.csv", "mid", list(range(2012, 2018)),
        list(range(2018, 2026)))
    small, coef_s, alphas_s, weights_s = run_ridge_panel(
        ROOT / "data" / "panel_sp600.csv", "small", list(range(2011, 2018)),
        list(range(2018, 2026)))
    allr = pd.concat([large, mid, small], ignore_index=True)
    allr.to_csv(OUT / "advanced_ridge_panel.csv", index=False)
    pd.concat([coef, coef_m, coef_s], ignore_index=True).to_csv(
        OUT / "advanced_ridge_coefficients.csv", index=False)
    pd.concat([alphas, alphas_m, alphas_s], ignore_index=True).to_csv(
        OUT / "advanced_ridge_alphas.csv", index=False)
    pd.concat([weights, weights_m, weights_s], ignore_index=True).to_csv(
        OUT / "advanced_precision_weights.csv", index=False)
    print(" ridge panel done", round(time.time() - t0, 1), flush=True)

    # 2. Reverse DCF / implied growth.
    rev = run_reverse_dcf()
    print(" reverse dcf done", round(time.time() - t0, 1), flush=True)

    # 3. Pilot ensemble.
    ens, pw = run_pilot_ensemble()
    print(" pilot ensemble done", round(time.time() - t0, 1), flush=True)

    # 4. Uncertainty / disagreement.
    dis = run_uncertainty()
    print(" uncertainty done", round(time.time() - t0, 1), flush=True)

    print("\nLarge-cap fixed-split and walk-forward ridge results:")
    print(large[["method", "coverage_pct", "avg_holdings", "mean_net_spread_pts",
                 "years_beaten", "turnover_pct", "t_stat", "p_one_sided", "rank_ic"]].to_string(index=False))
    print("\nMid/small fixed ridge rows:")
    print(pd.concat([mid, small])[
        pd.concat([mid, small])["method"].str.contains("Ridge ML: 23 signals \\+ missing share \\(fixed|Benchmark|EW rank: 8 value", regex=True)
    ][["panel", "method", "mean_net_spread_pts", "years_beaten", "t_stat", "rank_ic"]].to_string(index=False))
    print("\nPilot ensemble:")
    print(ens[["period", "method", "n_obs", "coverage_pct", "avg_holdings",
               "mean_net_spread_pts", "years_beaten", "t_stat", "rank_ic"]].to_string(index=False))
    print("\nReverse DCF status counts (latest FCF):")
    print(rev["status_latest"].value_counts().to_string())
    print("\nUncertainty results:")
    print(dis.to_string(index=False))
    print("\nTotal seconds:", round(time.time() - t0, 1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
