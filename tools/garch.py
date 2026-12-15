#!/usr/bin/env python3
"""GARCH(1,1) conditional volatility, in pure numpy, from saved closes.

The notes ask for a GARCH(1,1) variance forecast in the Kelly denominator.
No extra library is installed, so this fits the two-parameter variance-targeted
GARCH(1,1) by maximum likelihood with a small grid plus Nelder-Mead search.

Model: r_t = x_t - mean; h_t = omega + alpha * r_{t-1}^2 + beta * h_{t-1};
omega = var_target * (1 - alpha - beta); 0 <= alpha, beta; alpha + beta < 0.999.
Forecast variance for the next bar: h_{T+1} = omega + alpha * r_T^2 + beta * h_T.
Context only: no score, rank, bucket or buy zone change.

    python tools/garch.py --check
    python tools/garch.py --ticker AAPL
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd


def _num(v) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return x if math.isfinite(x) else float("nan")


def garch_loglik(returns, omega: float, alpha: float, beta: float) -> float:
    """Gaussian log-likelihood for a zero-mean GARCH(1,1)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 2 or not (omega > 0 and alpha >= 0 and beta >= 0 and alpha + beta < 1):
        return float("nan")
    var_target = float(np.mean(r * r))
    if not math.isfinite(var_target) or var_target <= 0:
        return float("nan")
    s2 = np.empty(len(r), dtype=float)
    s2[0] = var_target
    for t in range(1, len(r)):
        s2[t] = omega + alpha * r[t - 1] ** 2 + beta * s2[t - 1]
    if np.any(s2 <= 0) or not np.all(np.isfinite(s2)):
        return float("nan")
    return float(-0.5 * np.sum(np.log(2.0 * math.pi * s2) + r * r / s2))


def _nelder_mead(fun, x0, step=0.05, max_iter=250, tol=1e-8):
    """Small derivative-free minimiser for two parameters."""
    n = len(x0)
    simplex = [np.asarray(x0, dtype=float)]
    for i in range(n):
        p = np.asarray(x0, dtype=float).copy()
        p[i] += step
        simplex.append(p)
    vals = [fun(p) for p in simplex]
    for _ in range(max_iter):
        order = np.argsort(vals)
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) <= tol * (1.0 + abs(vals[0])):
            break
        centroid = np.mean(simplex[:-1], axis=0)
        worst = simplex[-1]
        xr = centroid + (centroid - worst)
        fr = fun(xr)
        if vals[0] <= fr < vals[-2]:
            simplex[-1], vals[-1] = xr, fr
            continue
        if fr < vals[0]:
            xe = centroid + 2.0 * (xr - centroid)
            fe = fun(xe)
            if fe < fr:
                simplex[-1], vals[-1] = xe, fe
            else:
                simplex[-1], vals[-1] = xr, fr
            continue
        xc = centroid + 0.5 * (worst - centroid)
        fc = fun(xc)
        if fc < vals[-1]:
            simplex[-1], vals[-1] = xc, fc
        else:
            for i in range(1, n + 1):
                simplex[i] = simplex[0] + 0.5 * (simplex[i] - simplex[0])
                vals[i] = fun(simplex[i])
    return simplex[0], float(vals[0])


def fit_garch(returns, min_obs: int = 100) -> dict:
    """Fit variance-targeted GARCH(1,1) and forecast next-bar variance."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < min_obs:
        return {"ok": False, "error": f"Need at least {min_obs} returns."}
    mu = float(np.mean(r))
    x = r - mu
    var_target = float(np.mean(x * x))
    if not math.isfinite(var_target) or var_target <= 0:
        return {"ok": False, "error": "Returns have no variance."}

    def negll(p):
        a, b = float(p[0]), float(p[1])
        if not (0.0 <= a <= 0.5 and 0.0 <= b <= 0.995 and a + b <= 0.999):
            return 1e12 + 1e6 * (max(0.0, -a) + max(0.0, -b)
                                 + max(0.0, a + b - 0.999))
        omega = var_target * (1.0 - a - b)
        ll = garch_loglik(x, omega, a, b)
        return -ll if math.isfinite(ll) else 1e12

    # Coarse grid starts, then refine. This avoids a bad local start.
    best, best_v = None, float("inf")
    for a in (0.02, 0.05, 0.08, 0.12, 0.18, 0.25):
        for b in (0.70, 0.80, 0.88, 0.93, 0.96):
            if a + b >= 0.999:
                continue
            v = negll([a, b])
            if v < best_v:
                best, best_v = [a, b], v
    if best is None:
        return {"ok": False, "error": "GARCH search found no valid start."}
    xbest, _ = _nelder_mead(negll, best, step=0.02)
    a, b = float(np.clip(xbest[0], 0.0, 0.5)), float(np.clip(xbest[1], 0.0, 0.995))
    if a + b >= 0.999:
        b = 0.999 - a - 1e-4
    omega = var_target * (1.0 - a - b)
    if omega <= 0 or not math.isfinite(omega):
        return {"ok": False, "error": "GARCH fit gave a non-positive omega."}
    s2 = np.empty(len(x), dtype=float)
    s2[0] = var_target
    for t in range(1, len(x)):
        s2[t] = omega + a * x[t - 1] ** 2 + b * s2[t - 1]
    forecast_var = omega + a * x[-1] ** 2 + b * s2[-1]
    if forecast_var <= 0 or not math.isfinite(forecast_var):
        return {"ok": False, "error": "GARCH forecast variance is invalid."}
    ll = garch_loglik(x, omega, a, b)
    return {
        "ok": True, "n": int(len(x)), "mean": mu, "variance_target": var_target,
        "omega": omega, "alpha": a, "beta": b, "persistence": a + b,
        "forecast_variance": float(forecast_var),
        "forecast_vol_daily_pct": float(math.sqrt(forecast_var) * 100.0),
        "forecast_vol_annual_pct": float(math.sqrt(forecast_var * 252.0) * 100.0),
        "loglik": float(ll), "error": "",
    }


def returns_from_prices(prices) -> np.ndarray:
    s = pd.Series(prices, dtype=float).dropna()
    return s.pct_change().dropna().to_numpy(dtype=float)


def garch_vol_pct(ticker: str) -> dict:
    """Annual GARCH(1,1) volatility forecast from a saved close file."""
    from pair_analysis import load_prices
    s = load_prices(ticker)
    if s is None:
        return {"ok": False, "error": "No usable saved price file."}
    rets = returns_from_prices(s.tail(756))
    fit = fit_garch(rets, min_obs=250)
    if not fit["ok"]:
        return fit
    fit["ticker"] = str(ticker).upper()
    fit["as_of"] = str(s.index[-1])[:10]
    return fit


def self_check() -> bool:
    # Hand-checked likelihood on three tiny returns.
    r = np.array([0.01, -0.02, 0.015])
    omega, a, b = 0.0001, 0.10, 0.80
    v0 = float(np.mean(r * r))
    h = [v0, omega + a * r[0] ** 2 + b * v0]
    h.append(omega + a * r[1] ** 2 + b * h[1])
    want = -0.5 * sum(math.log(2 * math.pi * h[i]) + r[i] ** 2 / h[i] for i in range(3))
    got = garch_loglik(r, omega, a, b)
    assert abs(got - want) < 1e-12
    assert not math.isfinite(garch_loglik(r, 0, a, b))
    fit_small = fit_garch(r, min_obs=3)
    assert fit_small["ok"] and fit_small["persistence"] < 0.999

    # Simulated GARCH(1,1) data with known long-run volatility (~35.5% a year).
    rng = np.random.default_rng(11)
    n = 2500
    om, al, be = 1e-5, 0.08, 0.90
    s2 = np.empty(n)
    sim = np.empty(n)
    s2[0] = om / (1 - al - be)
    for t in range(n):
        if t > 0:
            s2[t] = om + al * sim[t - 1] ** 2 + be * s2[t - 1]
        sim[t] = math.sqrt(s2[t]) * rng.normal()
    fit = fit_garch(sim)
    assert fit["ok"] and 0 <= fit["alpha"] <= 0.5 and 0 <= fit["beta"] <= 0.995
    assert 0.80 < fit["persistence"] < 0.9995
    assert 15.0 < fit["forecast_vol_annual_pct"] < 65.0
    assert fit["loglik"] > -1e9
    assert not fit_garch(sim[:20])["ok"]
    assert not fit_garch(np.zeros(200))["ok"]
    print("garch: all hand-worked and simulated cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--ticker" in sys.argv:
        i = sys.argv.index("--ticker")
        tick = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        out = garch_vol_pct(tick)
        if not out["ok"]:
            print(out["error"])
            raise SystemExit(1)
        print(f"{out['ticker']} as of {out['as_of']}: GARCH(1,1) annual volatility "
              f"{out['forecast_vol_annual_pct']:.1f}% (alpha {out['alpha']:.3f}, beta {out['beta']:.3f}, "
              f"persistence {out['persistence']:.3f}, n {out['n']})")
    else:
        print(__doc__)
