#!/usr/bin/env python3
"""Pure backtest metrics from the notes, with hand-worked checks.

These are formulas only. They are NOT run on the frozen 2010-2025 panel: the
freeze in reports/decisions.md still blocks new tests there. They are ready for
new point-in-time data or the forward record. No score, rank or buy zone change.

    python tools/system_metrics.py --check
"""
from __future__ import annotations

import math
import sys

import numpy as np


def _arr(x):
    return np.asarray(x, dtype=float)


def sortino(returns, mar: float = 0.0, periods_per_year: int = 252) -> float:
    """Annualised Sortino ratio using downside deviation below `mar`."""
    r = _arr(returns)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return float("nan")
    downside = np.minimum(r - mar, 0.0)
    dd = math.sqrt(float(np.mean(downside ** 2)))
    if dd <= 0:
        return float("nan")
    return float((float(np.mean(r)) - mar) / dd * math.sqrt(periods_per_year))


def expectancy(win_rate: float, avg_win: float, avg_loss: float) -> float:
    """Expected return per trade. avg_loss is a positive dollar or point loss."""
    p = float(win_rate)
    if not (0.0 <= p <= 1.0):
        return float("nan")
    return float(p * float(avg_win) - (1.0 - p) * abs(float(avg_loss)))


def max_drawdown(returns) -> float:
    """Largest peak-to-trough drop of a compounded return series, as a decimal."""
    r = _arr(returns)
    r = r[np.isfinite(r)]
    if len(r) < 1:
        return float("nan")
    equity = np.cumprod(1.0 + r)
    peak = np.maximum.accumulate(np.concatenate([[1.0], equity]))[1:]
    dd = equity / peak - 1.0
    return float(np.min(dd))


def walk_forward_efficiency(oos_return: float, is_return: float) -> float:
    """OOS return divided by in-sample return; NaN when in-sample is <= 0."""
    o, i = float(oos_return), float(is_return)
    if not (math.isfinite(o) and math.isfinite(i)) or i <= 0:
        return float("nan")
    return float(o / i)


def split_70_30(n: int) -> tuple[range, range]:
    """First 70% of rows for training, last 30% untouched for validation."""
    n = int(n)
    if n < 2:
        return range(0), range(0)
    cut = int(math.floor(n * 0.70))
    cut = min(max(cut, 1), n - 1)
    return range(0, cut), range(cut, n)


def trade_order_monte_carlo(trade_returns, runs: int = 2000, seed: int = 7) -> dict:
    """Randomise trade order, then report the 5th-95th percentile max drawdown."""
    r = _arr(trade_returns)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return {"ok": False, "error": "Need at least 2 trades."}
    runs = int(runs)
    if runs < 1000:
        return {"ok": False, "error": "Use at least 1,000 runs as the notes ask."}
    rng = np.random.default_rng(int(seed))
    dds = np.empty(runs, dtype=float)
    for i in range(runs):
        dds[i] = max_drawdown(r[rng.permutation(len(r))])
    return {
        "ok": True, "runs": runs, "trades": int(len(r)),
        "p5_max_dd": float(np.percentile(dds, 5) * 100.0),
        "p50_max_dd": float(np.percentile(dds, 50) * 100.0),
        "p95_max_dd": float(np.percentile(dds, 95) * 100.0),
        "worst_max_dd": float(np.min(dds) * 100.0), "seed": int(seed),
    }


def next_open_fill(signal_close: float, next_open: float, side: str = "buy",
                   slippage_pct: float = 0.05) -> dict:
    """Fill at the next bar open, plus or minus 0.05% slippage."""
    close, op = float(signal_close), float(next_open)
    if not (math.isfinite(close) and math.isfinite(op)) or close <= 0 or op <= 0:
        return {"ok": False, "error": "Prices must be positive numbers."}
    s = str(side or "").lower()
    if s not in ("buy", "sell"):
        return {"ok": False, "error": "Side must be buy or sell."}
    try:
        slip_pct = float(slippage_pct)
    except (TypeError, ValueError):
        return {"ok": False, "error": "Slippage must be a finite number >= 0."}
    if not math.isfinite(slip_pct) or slip_pct < 0:
        return {"ok": False, "error": "Slippage must be a finite number >= 0."}
    slip = slip_pct / 100.0
    fill = op * (1.0 + slip) if s == "buy" else op * (1.0 - slip)
    return {"ok": True, "fill": round(fill, 6), "slippage_pct": float(slippage_pct),
            "open": op, "side": s}


def passes_min_thresholds(sharpe: float, sortino_ratio: float,
                          trade_expectancy: float) -> bool:
    """OOS Sharpe > 1.5, Sortino > 2.0, positive expectancy."""
    return bool(math.isfinite(float(sharpe)) and float(sharpe) > 1.5
                and math.isfinite(float(sortino_ratio)) and float(sortino_ratio) > 2.0
                and math.isfinite(float(trade_expectancy)) and float(trade_expectancy) > 0)


def self_check() -> bool:
    r = np.array([0.02, -0.01, 0.03, -0.02])
    down = np.minimum(r, 0.0)
    want = float(np.mean(r) / math.sqrt(np.mean(down ** 2)) * math.sqrt(252))
    assert abs(sortino(r) - want) < 1e-12
    assert math.isnan(sortino([0.01, 0.02]))
    assert abs(expectancy(0.55, 2.5, 1.0) - (0.55 * 2.5 - 0.45)) < 1e-12
    assert expectancy(0.4, 1.0, 1.0) < 0
    assert abs(max_drawdown([0.1, -0.2, 0.05]) - (-0.2)) < 1e-12
    assert abs(max_drawdown([-0.5]) + 0.5) < 1e-12
    assert abs(walk_forward_efficiency(0.06, 0.10) - 0.6) < 1e-12
    assert math.isnan(walk_forward_efficiency(0.06, -0.10))
    tr, te = split_70_30(100)
    assert len(tr) == 70 and len(te) == 30 and tr.stop <= te.start
    tr2, te2 = split_70_30(11)
    assert len(tr2) == 7 and len(te2) == 4
    mc = trade_order_monte_carlo([0.10, 0.10, -0.30, -0.10], runs=1000)
    assert mc["ok"] and mc["runs"] == 1000 and mc["p95_max_dd"] <= 0
    assert not trade_order_monte_carlo([0.1, -0.1], runs=500)["ok"]
    fill = next_open_fill(100.0, 101.0, "buy", 0.05)
    assert fill["ok"] and abs(fill["fill"] - 101.0505) < 1e-9
    sell = next_open_fill(100.0, 101.0, "sell", 0.05)
    assert abs(sell["fill"] - 100.9495) < 1e-9
    assert not next_open_fill(0, 10)["ok"]
    assert not next_open_fill(100, 101, "buy", -0.05)["ok"]
    assert not next_open_fill(100, 101, "buy", float("nan"))["ok"]
    assert not next_open_fill(100, 101, "buy", None)["ok"]
    assert passes_min_thresholds(1.6, 2.1, 0.01)
    assert not passes_min_thresholds(1.5, 2.1, 0.01)
    assert not passes_min_thresholds(1.6, 2.0, 0.01)
    assert not passes_min_thresholds(1.6, 2.1, 0.0)
    print("system_metrics: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
