#!/usr/bin/env python3
"""Pair statistics from saved prices, with no scores and no backtest.

This covers the parts of the pair notes that can be computed from the saved
daily close files:
  * OLS hedge ratio: P_A = alpha + beta * P_B + spread
  * Augmented Dickey-Fuller statistic on the spread, checked against the 5%
    critical value (large-sample constant-only value, -2.86). No exact p-value
    is computed because scipy/statsmodels are not in the project.
  * Ornstein-Uhlenbeck half-life: -ln(2) / theta, where theta is the
    coefficient on the lagged spread level in the change regression.

The liquidity screen (adv > 1M shares and bid-ask < 0.05%) is NOT checked: the
saved price files hold no volume or bid/ask. No pair is ranked, scored or used
in the app's buy zone.

    python tools/pair_analysis.py --check
    python tools/pair_analysis.py --a XOM --b CVX
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
ADF_CRIT_5PCT = -2.86   # large-sample 5% critical value, constant, no trend
MIN_POINTS = 120


def _fin(x) -> bool:
    return isinstance(x, (int, float, np.floating, np.integer)) and math.isfinite(float(x))


def _series(values) -> np.ndarray:
    a = np.asarray(values, dtype=float)
    return a[np.isfinite(a)]


def ols_hedge_ratio(y, x) -> dict:
    """OLS regression y = alpha + beta * x, and the spread y - fitted."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    if y.ndim != 1 or x.ndim != 1 or len(y) != len(x):
        return {"ok": False, "error": "Both price series must be one-dimensional and the same length."}
    mask = np.isfinite(x) & np.isfinite(y)
    y, x = y[mask], x[mask]
    if len(y) < MIN_POINTS:
        return {"ok": False, "error": f"Need at least {MIN_POINTS} common prices."}
    if np.std(x) <= 0:
        return {"ok": False, "error": "Hedge series has no variation."}
    X = np.column_stack([np.ones(len(x)), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    alpha, beta = float(coef[0]), float(coef[1])
    fitted = alpha + beta * x
    spread = y - fitted
    ss_res = float(np.sum(spread ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    corr = float(np.corrcoef(x, y)[0, 1]) if len(x) > 2 else float("nan")
    return {"ok": True, "alpha": alpha, "beta": beta, "r2": r2,
            "correlation": corr, "spread": spread, "n": int(len(y)), "error": ""}


def half_life(spread) -> float:
    """OU half-life in bars from dS_t = alpha + theta * S_{t-1} + e_t.

    Returns NaN when theta is not negative (no mean reversion).
    """
    s = _series(spread)
    if len(s) < 30:
        return float("nan")
    y = np.diff(s)
    x = s[:-1]
    X = np.column_stack([np.ones(len(x)), x])
    try:
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    except np.linalg.LinAlgError:
        return float("nan")
    theta = float(coef[1])
    if not math.isfinite(theta) or theta >= 0:
        return float("nan")
    return float(-math.log(2.0) / theta)


def adf_test(series, max_lag: int = 4) -> dict:
    """ADF regression with lag chosen by AIC. Reports the t-statistic.

    Regression: dY_t = a + g * Y_{t-1} + sum_i d_i * dY_{t-i} + e_t.
    Reject the unit-root null at about 5% when the t-statistic on g is at or
    below ADF_CRIT_5PCT. No exact p-value is computed.
    """
    y = _series(series)
    if len(y) < 40:
        return {"ok": False, "error": "Need at least 40 observations for ADF."}
    n = len(y)
    max_lag = max(0, min(int(max_lag), n // 4 - 2))
    best = None
    for k in range(max_lag + 1):
        rows, dep = [], []
        for t in range(k + 1, n):
            row = [1.0, y[t - 1]]
            for i in range(1, k + 1):
                row.append(y[t - i] - y[t - i - 1])
            rows.append(row)
            dep.append(y[t] - y[t - 1])
        if len(dep) < 20:
            continue
        X = np.asarray(rows, dtype=float)
        Y = np.asarray(dep, dtype=float)
        try:
            coef, *_ = np.linalg.lstsq(X, Y, rcond=None)
            resid = Y - X @ coef
            rss = float(np.sum(resid ** 2))
            nobs, npar = X.shape
            mse = rss / max(1, nobs - npar)
            xtx_inv = np.linalg.pinv(X.T @ X)
            se = math.sqrt(max(0.0, mse * float(xtx_inv[1, 1])))
        except np.linalg.LinAlgError:
            continue
        if se <= 0 or not math.isfinite(se):
            continue
        stat = float(coef[1] / se)
        aic = nobs * math.log(max(rss / nobs, 1e-300)) + 2.0 * npar
        if best is None or aic < best["aic"]:
            best = {"ok": True, "stat": stat, "lag": int(k), "n": int(nobs),
                    "aic": float(aic), "crit_5pct": ADF_CRIT_5PCT,
                    "reject_5pct": bool(stat <= ADF_CRIT_5PCT),
                    "p_value_note": "Exact p-value not computed; 5% critical value used.",
                    "error": ""}
    return best or {"ok": False, "error": "ADF regression could not be estimated."}


def half_life_pass(hl: float) -> bool:
    return _fin(hl) and 1.0 <= float(hl) <= 15.0


def pair_stats(prices_a: pd.Series, prices_b: pd.Series,
               min_points: int = MIN_POINTS) -> dict:
    """Align two price series and return hedge ratio, spread ADF and half-life."""
    a = pd.Series(prices_a).astype(float).dropna()
    b = pd.Series(prices_b).astype(float).dropna()
    common = a.index.intersection(b.index)
    if len(common) < min_points:
        return {"ok": False, "error": f"Only {len(common)} common price dates; need {min_points}."}
    a, b = a.reindex(common).sort_index(), b.reindex(common).sort_index()
    reg = ols_hedge_ratio(a.values, b.values)
    if not reg["ok"]:
        return reg
    adf = adf_test(reg["spread"])
    hl = half_life(reg["spread"])
    latest_z = float("nan")
    sd = float(np.std(reg["spread"], ddof=1))
    if sd > 0:
        latest_z = float((reg["spread"][-1] - float(np.mean(reg["spread"]))) / sd)
    return {
        "ok": True, "n": reg["n"], "start": str(common.min())[:10],
        "end": str(common.max())[:10], "alpha": round(reg["alpha"], 4),
        "beta": round(reg["beta"], 4), "r2": round(reg["r2"], 4),
        "correlation": round(reg["correlation"], 4),
        "adf": adf, "half_life_days": round(hl, 2) if _fin(hl) else float("nan"),
        "half_life_pass": half_life_pass(hl),
        "spread_z_latest": round(latest_z, 2) if _fin(latest_z) else float("nan"),
        "liquidity_screen": "Not checked in pair_stats: call liquidity_screen() with saved OHLCV and quote.",
        "error": "",
    }


def load_prices(ticker: str) -> pd.Series | None:
    """Adjusted close series for a saved ticker, with the project's jump guard."""
    t = str(ticker or "").strip().upper().replace(".", "-")
    for name in (f"daily_{t}.csv", f"tiingo2_{t}.csv"):
        path = CACHE / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else "close"
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce").dt.tz_localize(None)
                          if pd.to_datetime(d["date"], errors="coerce").dt.tz is not None
                          else pd.to_datetime(d["date"], errors="coerce"))
            s = s.dropna().sort_index()
            s = s[~s.index.duplicated(keep="last")]
            if len(s) > 60 and float(s.pct_change().abs().max() or 0.0) < 10.0:
                return s
        except Exception:
            continue
    return None


def liquidity_screen(a: str, b: str, cache_dir=None) -> dict:
    """ADV > 1M shares and current bid-ask < 0.05% for both saved tickers."""
    from ohlcv import liquidity_stats
    sa = liquidity_stats(a, cache_dir)
    sb = liquidity_stats(b, cache_dir)
    if not (sa.get("ok") and sb.get("ok")):
        return {"ok": False, "a": sa, "b": sb,
                "error": "Missing saved daily OHLCV or quote for one or both tickers. "
                         "Run tools/ohlcv.py --ticker TICKER --fetch first."}
    both = bool(sa.get("pass") is True and sb.get("pass") is True)
    return {"ok": True, "a": sa, "b": sb, "both_pass": both,
            "adv_rule": "ADV > 1,000,000 shares (20-day average)",
            "spread_rule": "current bid-ask spread < 0.05%",
            "note": "Spread is a current quote snapshot, not a historical series.",
            "error": ""}


def self_check() -> bool:
    rng = np.random.default_rng(7)
    n = 600
    x = 100.0 + np.cumsum(rng.normal(0, 1.0, n))
    noise = np.zeros(n)
    for i in range(1, n):
        noise[i] = 0.72 * noise[i - 1] + rng.normal(0, 0.8)
    y = 5.0 + 1.5 * x + noise

    reg = ols_hedge_ratio(y, x)
    assert reg["ok"] and abs(reg["beta"] - 1.5) < 0.08
    assert reg["r2"] > 0.98 and reg["n"] == n

    hl = half_life(reg["spread"])
    assert _fin(hl) and 0.5 < hl < 15.0
    assert half_life_pass(hl)

    adf = adf_test(reg["spread"])
    assert adf["ok"] and adf["reject_5pct"] and adf["stat"] <= ADF_CRIT_5PCT

    # A trending spread has no mean reversion, so half-life must be NaN.
    trend = np.linspace(0.0, 50.0, n) + rng.normal(0, 1.0, n)
    assert not _fin(half_life(trend)) or half_life(trend) > 100
    adf_trend = adf_test(trend)
    assert adf_trend["ok"] and not adf_trend["reject_5pct"]

    # Too few points must fail soft.
    short = ols_hedge_ratio(y[:50], x[:50])
    assert not short["ok"]
    assert not adf_test(y[:30])["ok"]
    assert not pair_stats(pd.Series(y[:50]), pd.Series(x[:50]))["ok"]

    # Index alignment keeps only common dates.
    idx = pd.date_range("2024-01-01", periods=n, freq="B")
    pa, pb = pd.Series(y, index=idx), pd.Series(x, index=idx).iloc[10:]
    st = pair_stats(pa, pb)
    assert st["ok"] and st["n"] == n - 10 and st["half_life_pass"]
    assert "liquidity_screen" in st["liquidity_screen"]
    assert not liquidity_screen("NOFILE_A", "NOFILE_B")["ok"]
    print("pair_analysis: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--a" in sys.argv and "--b" in sys.argv:
        ia, ib = sys.argv.index("--a"), sys.argv.index("--b")
        ta = sys.argv[ia + 1].upper() if len(sys.argv) > ia + 1 else ""
        tb = sys.argv[ib + 1].upper() if len(sys.argv) > ib + 1 else ""
        if "--fetch" in sys.argv:
            import ohlcv
            for _t in (ta, tb):
                print(ohlcv.fetch_ohlcv(_t))
                print(ohlcv.fetch_quote(_t))
        pa, pb = load_prices(ta), load_prices(tb)
        if pa is None or pb is None:
            print(f"Missing saved price file for {ta if pa is None else tb}.")
            raise SystemExit(1)
        res = pair_stats(pa, pb)
        if not res["ok"]:
            print("Pair check unavailable:", res["error"])
            raise SystemExit(1)
        print(f"{ta} vs {tb}: {res['n']} common days {res['start']} to {res['end']}")
        print(f"OLS hedge ratio beta: {res['beta']:.3f} (alpha {res['alpha']:.3f}, R2 {res['r2']:.3f})")
        adf = res["adf"]
        print(f"ADF statistic: {adf['stat']:.3f} (lag {adf['lag']}, 5% critical {adf['crit_5pct']}; "
              f"reject unit root: {adf['reject_5pct']})")
        hl = res["half_life_days"]
        print(f"OU half-life: {hl if _fin(hl) else 'N/A'} days; 1-15 day rule: {res['half_life_pass']}")
        liq = liquidity_screen(ta, tb)
        if liq["ok"]:
            print(f"Liquidity screen: both pass = {liq['both_pass']} (spread is a current snapshot)")
            for key in ("a", "b"):
                s = liq[key]
                print(f"  {s['ticker']} ADV {s['adv_shares'] / 1e6:.2f}M shares, "
                      f"spread {s['spread_pct']:.3f}% on {s['as_of']} "
                      f"(ADV pass {s['adv_pass']}, spread pass {s['spread_pass']})")
        else:
            print(liq["error"])
    else:
        print(__doc__)
