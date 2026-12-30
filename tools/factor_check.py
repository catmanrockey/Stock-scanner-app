#!/usr/bin/env python3
"""Is the frozen four-signal mix anything more than value and quality?

The mix is book/market + gross profit/assets + accruals + Ohlson O, read from
tools/signals.py. This tool builds its yearly returns and regresses them on the Fama/French
five factors plus momentum, over the same July-to-June windows. The intercept
is the alpha: the part the factors do not explain. With twelve to sixteen
years the error bars are wide, so read the sign and the size, not the third
decimal.

Usage:
    python3 tools/factor_check.py
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

from signals import FROZEN_MIX

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
FACTORS = ROOT / "data" / "factors.csv"
REPORT = ROOT / "reports" / "factor_check.md"
FACTOR_COLS = ["mkt_rf", "smb", "hml", "rmw", "cma", "umd"]


def strategy_years() -> pd.Series:
    """The frozen mix's net yearly returns, using the same engine as the record."""
    import method_search as ms

    d = ms.load(PANEL)
    rows, _skipped = ms.yearly(d, ms.score_frame(d, FROZEN_MIX))
    if not rows:
        return pd.Series(dtype=float)
    cost = ms.SPREAD_BPS * 2 / 10000.0
    return pd.Series({int(y): float(basket - turnover * cost)
                      for y, basket, _member, _holdings, turnover in rows}).sort_index()


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (no scipy needed)."""
    MAXIT, EPS, FPMIN = 200, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_two_sided_p(t_stat: float, dof: int) -> float:
    """Two-sided p-value for a Student t statistic with dof degrees of freedom."""
    if not np.isfinite(t_stat) or dof <= 0:
        return float("nan")
    x = dof / (dof + float(t_stat) ** 2)
    return float(_betai(dof / 2.0, 0.5, x))


def ols(y: np.ndarray, x: np.ndarray):
    x = np.column_stack([np.ones(len(y)), x])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    dof = len(y) - x.shape[1]
    sigma2 = float(resid @ resid) / dof
    cov = sigma2 * np.linalg.inv(x.T @ x)
    t = beta / np.sqrt(np.diag(cov))
    r2 = 1 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum())
    return beta, t, r2


def main() -> None:
    strat = strategy_years()
    f = pd.read_csv(FACTORS)
    f["year"] = f["yyyymm"] // 100
    f["month"] = f["yyyymm"] % 100
    windows, risk_free, incomplete = {}, {}, []
    for y in strat.index:
        m = f[((f.year == y) & (f.month >= 7)) | ((f.year == y + 1) & (f.month <= 6))]
        if len(m) != 12 or not m[FACTOR_COLS + ["rf"]].notna().all().all():
            incomplete.append(int(y))
            continue
        # Compound the twelve monthly returns; summing them understates a
        # volatile year and does not match the strategy's compounded return.
        windows[y] = ((1.0 + m[FACTOR_COLS] / 100.0).prod() - 1.0).to_dict()
        risk_free[y] = float((1.0 + m["rf"] / 100.0).prod() - 1.0)
    df = pd.DataFrame(windows).T.join(strat.rename("strat"), how="inner").dropna()
    # The factors are excess returns, so the strategy must be excess too. Leaving
    # the T-bill rate inside the intercept inflated alpha by about 1.4 points a year.
    df["excess"] = df["strat"] - pd.Series(risk_free).reindex(df.index)
    beta, t, r2 = ols(df["excess"].values, df[FACTOR_COLS].values)
    panel = pd.read_csv(PANEL).dropna(subset=["fwd"])
    last_window = f"{int(df.index.max())}" if len(df) else "none"
    lines = ["# Factor check", "",
             f"The method is the frozen four-signal mix: book/market, gross profit/assets, "
             f"accruals, Ohlson O. Panel: {len(panel):,} company-years, "
             f"{panel['ticker'].nunique()} names, 2010-2025.",
             f"Years: {len(df)} ({df.index.min()}-{df.index.max()}). Factor file runs through "
             f"{int(f['yyyymm'].max()) // 100}-{int(f['yyyymm'].max()) % 100:02d}; the last "
             f"complete July-June window is {last_window}. Strategy returns are after 10 bp a "
             f"side, the same series as the record: mean {df['strat'].mean() * 100:+.1f}% a year "
             f"(arithmetic mean of the yearly returns), market excess "
             f"{df['mkt_rf'].mean() * 100:+.1f}%."
             + (f" Skipped {len(incomplete)} panel year(s) with missing factor months."
                if incomplete else ""), "",
             "| Term | Alpha or beta | t |", "|---|---|---|"]
    # Alpha is a return in percent a year. A factor row is a beta: 1.18 means the
    # strategy moves 18% more than that factor. Printing a beta as "+118.3%"
    # read like a return.
    names = ["alpha"] + FACTOR_COLS
    for i, (n, b, ti) in enumerate(zip(names, beta, t)):
        cell = f"{b * 100:+.1f}% a year" if i == 0 else f"{b:+.2f}"
        lines.append(f"| {n} | {cell} | {ti:+.2f} |")
    dof = len(df) - len(FACTOR_COLS) - 1
    p_alpha = t_two_sided_p(float(t[0]), dof)
    lines += ["", f"R squared: {r2:.2f}.",
              f"Degrees of freedom: {dof} ({len(df)} years minus {len(FACTOR_COLS) + 1} parameters). "
              f"Two-sided p-value for alpha: {p_alpha:.3f}. The 5% cutoff is p < 0.05.", ""]
    if len(df) > 6:
        b2, t2, _ = ols(df["excess"].iloc[:-1].values, df[FACTOR_COLS].iloc[:-1].values)
        dof2 = len(df) - 1 - len(FACTOR_COLS) - 1
        p2 = t_two_sided_p(float(t2[0]), dof2)
        lines += [f"Excluding the last year ({int(df.index.max())}), alpha is "
                  f"{b2[0] * 100:+.1f}% a year with t {t2[0]:+.2f} (two-sided p {p2:.3f}, "
                  f"{dof2} degrees of freedom). One year can move a short sample, so read "
                  "both numbers.", ""]
    lines += ["Alpha is what the value, quality, size, investment and momentum factors "
              "do not explain. A t-stat near 2 is not enough with this few years: read "
              "the p-value and degrees of freedom above.", "",
              "Factor rows are betas, not returns: 1.00 means the strategy moves with "
              "that factor, 0.00 means it does not."]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    main()
