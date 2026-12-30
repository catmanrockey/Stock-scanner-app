#!/usr/bin/env python3
"""Research-only evaluation harness for candidate safe-buy rules.

This tool does not change production behavior. It reads saved panels, saved
price files and the saved whole-market snapshot, then scores any candidate
safe-buy rule on a common basis.

Main uses:
    /tmp/venv/bin/python tools/safe_buy_eval.py --check
    /tmp/venv/bin/python tools/safe_buy_eval.py --run
    /tmp/venv/bin/python tools/safe_buy_eval.py --run --refresh-price-cache

What can be tested:
- Annual panels 2010-2025 (large, mid, small) with 1-year forward returns.
- Price-only 3, 6 and 12 month forward returns from saved daily/Tiingo files.
- Current whole-market snapshot: descriptive only; it has no forward return.

What cannot be tested honestly with saved data:
- Historical fair value, safe buy, analyst target or quality score paths.
- A true point-in-time history of the app's scan fields.
- Intraday fills, short interest time series, or a complete delisted universe.

Key rules:
- Candidate masks must use only information known at the decision date.
- Missing data fails closed for strict rules; a candidate can select no names.
- Metrics are reported with winsorised means (1%/99% of the universe) because
  a few 1-year returns exceed +500% and a handful fall below -95%.
- Shuffle p-values preserve the number of picks in each year and test whether
  the selected names beat a random same-sized basket in the same year. They do
  not fix multiple testing by themselves; Bonferroni-adjusted p is also shown.
- The protocol is a research gate, not an official change to the frozen rule.

Outputs written by --run:
    scratch/worker_validation/panel_price_features.csv.gz
    scratch/worker_validation/results_panel.csv
    scratch/worker_validation/results_sensitivity.csv
    scratch/worker_validation/results_horizons.csv
    scratch/worker_validation/snapshot_buyzone.csv
    scratch/worker_validation/snapshot_candidates.csv
    scratch/worker_validation/run_summary.json
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
OUT_DIR = ROOT / "scratch" / "worker_validation"
PRICE_CACHE = OUT_DIR / "panel_price_features.csv.gz"

PANELS = {
    "large": DATA / "panel.csv",
    "mid": DATA / "panel_mid.csv",
    "small": DATA / "panel_sp600.csv",
}
SNAPSHOT = DATA / "whole_market_scan.csv.gz"

WINSOR_LO = 0.01
WINSOR_HI = 0.99
DEFAULT_SHUFFLE = 300
DEFAULT_BOOT = 500
SEED = 20261229

# Acceptance protocol. It is deliberately strict: a candidate that only works
# in one half, one universe or one lucky year must fail.
MIN_ACTIVE_YEAR_SHARE = 0.60
MIN_AVG_NAMES_ACTIVE = 5.0
MAX_WORST_YEAR_EXCESS = -0.15       # -15 percentage points behind universe
SHUFFLE_ALPHA = 0.10                # exploratory gate
STRICT_BONFERRONI_ALPHA = 0.05      # strict gate after N tested rules


# ---------------------------------------------------------------------------
# Small numeric helpers
# ---------------------------------------------------------------------------
def num(series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan)


def _best_pct(df: pd.DataFrame, col: str, higher_better: bool = True) -> pd.Series:
    """Percentile rank inside each decision date; 1.0 is the best value."""
    s = num(df[col])
    if "date" not in df.columns:
        return s.rank(pct=True, ascending=higher_better)
    return s.groupby(df["date"]).rank(pct=True, ascending=higher_better)


def _normal_p_one_sided(t: float) -> float:
    if not math.isfinite(t):
        return float("nan")
    try:
        from statistics import NormalDist
        return 1.0 - NormalDist().cdf(t)
    except Exception:
        return float("nan")


# ---------------------------------------------------------------------------
# Saved price features (read-only, no network)
# ---------------------------------------------------------------------------
def _read_price_file(path: Path, ticker: str) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=["date", "close"])
    try:
        d = pd.read_csv(path, usecols=lambda c: c in ("date", "datetime", "adjClose", "close"))
    except Exception:
        return pd.DataFrame(columns=["date", "close"])
    date_col = "date" if "date" in d.columns else ("datetime" if "datetime" in d.columns else "")
    close_col = "adjClose" if "adjClose" in d.columns else ("close" if "close" in d.columns else "")
    if not date_col or not close_col:
        return pd.DataFrame(columns=["date", "close"])
    out = pd.DataFrame({
        "date": pd.to_datetime(d[date_col], errors="coerce", utc=True).dt.tz_localize(None),
        "close": pd.to_numeric(d[close_col], errors="coerce"),
    })
    out = out.dropna(subset=["date", "close"])
    out = out[np.isfinite(out["close"]) & (out["close"] > 0)]
    return out.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)


def load_price_series(ticker: str) -> pd.DataFrame:
    """Longest saved daily/Tiingo series, using Tiingo after its first date."""
    ticker = str(ticker).strip().upper()
    daily = _read_price_file(CACHE / f"daily_{ticker}.csv", ticker)
    tiingo = _read_price_file(CACHE / f"tiingo2_{ticker}.csv", ticker)
    if daily.empty and tiingo.empty:
        return pd.DataFrame(columns=["date", "close"])
    if daily.empty:
        return tiingo
    if tiingo.empty:
        return daily
    first_t = tiingo["date"].min()
    before = daily[daily["date"] < first_t]
    out = pd.concat([before, tiingo], ignore_index=True)
    return out.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)


def _rsi_wilder(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    flat = (avg_gain == 0) & (avg_loss == 0)
    out = out.where(~((avg_loss == 0) & (avg_gain > 0)), 100.0)
    out = out.where(~((avg_gain == 0) & (avg_loss > 0)), 0.0)
    out = out.where(~flat, 50.0)
    return out


def _price_table(d: pd.DataFrame) -> pd.DataFrame:
    """Daily price features; every feature uses data at or before its row."""
    d = d.sort_values("date").reset_index(drop=True).copy()
    close = d["close"].astype(float)
    ret = close.pct_change()
    d["high_52"] = close.rolling(252, min_periods=200).max()
    d["dma200"] = close.rolling(200, min_periods=150).mean()
    d["rsi14"] = _rsi_wilder(close, 14)
    d["vol_1y"] = ret.rolling(252, min_periods=150).std() * math.sqrt(252.0)
    d["px_mom12_1"] = close.shift(21) / close.shift(252) - 1.0
    d["ret_1m"] = close / close.shift(21) - 1.0
    d["ret_3m"] = close / close.shift(63) - 1.0
    d["high_ath"] = close.cummax()
    d["off_high_52"] = 1.0 - close / d["high_52"]
    d["dist_ath"] = 1.0 - close / d["high_ath"]
    d["px_vs_200"] = close / d["dma200"] - 1.0
    return d


def _forward_at(dates: np.ndarray, closes: np.ndarray, i: int, months: int,
                tol_days: int = 10) -> float:
    """Forward total-ish return from row i to the date months later."""
    if i < 0 or i >= len(closes):
        return float("nan")
    base = pd.Timestamp(dates[i])
    target = base + pd.DateOffset(months=months)
    j = int(np.searchsorted(dates, np.datetime64(target), side="left"))
    if j >= len(dates):
        return float("nan")
    gap = abs((pd.Timestamp(dates[j]) - target).days)
    c0 = float(closes[i])
    c1 = float(closes[j])
    if gap <= tol_days and c0 > 0 and c1 > 0:
        return c1 / c0 - 1.0
    return float("nan")


FEATURE_COLS = [
    "px_date", "px_close", "off_high_52", "px_vs_200", "vol_1y", "px_mom12_1",
    "rsi14", "dist_ath", "ret_1m", "ret_3m", "high_52", "dma200",
    "fwd_3m", "fwd_6m", "fwd_12m",
]


def _features_for_pair(ticker: str, decision: pd.Timestamp,
                       table_cache: dict) -> dict:
    row = {c: np.nan for c in FEATURE_COLS}
    row["px_date"] = ""
    if ticker not in table_cache:
        d = load_price_series(ticker)
        table_cache[ticker] = _price_table(d) if not d.empty and len(d) >= 30 else None
    table = table_cache[ticker]
    if table is None or table.empty:
        return row
    dates = table["date"].values.astype("datetime64[ns]")
    decision_np = np.datetime64(pd.Timestamp(decision).to_pydatetime())
    idx = int(np.searchsorted(dates, decision_np, side="right") - 1)
    if idx < 0:
        return row
    px_date = pd.Timestamp(dates[idx])
    if (pd.Timestamp(decision) - px_date).days > 10:
        return row
    r = table.iloc[idx]
    row["px_date"] = px_date.date().isoformat()
    for c in ("px_close", "off_high_52", "px_vs_200", "vol_1y", "px_mom12_1",
              "rsi14", "dist_ath", "ret_1m", "ret_3m", "high_52", "dma200"):
        src = "close" if c == "px_close" else c
        val = r.get(src)
        row[c] = float(val) if pd.notna(val) else np.nan
    closes = table["close"].astype(float).values
    for months in (3, 6, 12):
        row[f"fwd_{months}m"] = _forward_at(dates, closes, idx, months)
    return row


def build_price_features(pairs: pd.DataFrame, cache_path: Path = PRICE_CACHE,
                         refresh: bool = False) -> pd.DataFrame:
    """Attach price features for every (ticker, date) pair; optional disk cache."""
    work = pairs[["ticker", "date"]].copy()
    work["ticker"] = work["ticker"].astype(str).str.strip().str.upper()
    work["date"] = pd.to_datetime(work["date"]).dt.normalize()
    work = work.drop_duplicates(["ticker", "date"]).reset_index(drop=True)
    if cache_path and cache_path.exists() and not refresh:
        cached = pd.read_csv(cache_path)
        cached["ticker"] = cached["ticker"].astype(str).str.strip().str.upper()
        cached["date"] = pd.to_datetime(cached["date"]).dt.normalize()
        merged = work.merge(cached, on=["ticker", "date"], how="left")
        if merged[FEATURE_COLS].notna().any().any():
            return merged
    rows = []
    table_cache: dict = {}
    for i, rec in enumerate(work.itertuples(index=False)):
        feats = _features_for_pair(rec.ticker, rec.date, table_cache)
        feats["ticker"] = rec.ticker
        feats["date"] = rec.date
        rows.append(feats)
        if (i + 1) % 2000 == 0:
            print(f"  price features: {i + 1:,} / {len(work):,}", flush=True)
    out = pd.DataFrame(rows)[["ticker", "date"] + FEATURE_COLS]
    if cache_path:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(cache_path, index=False, compression="gzip")
    return out


# ---------------------------------------------------------------------------
# Panel loading
# ---------------------------------------------------------------------------
def load_panels(refresh_price_cache: bool = False) -> dict[str, pd.DataFrame]:
    panels = {}
    all_pairs = []
    for name, path in PANELS.items():
        df = pd.read_csv(path)
        df["ticker"] = df["ticker"].astype(str).str.strip().str.upper()
        df["date"] = pd.to_datetime(df["date"]).dt.normalize()
        df["universe"] = name
        for c in df.columns:
            if c not in ("date", "ticker", "universe", "facts_source", "shares_basis"):
                df[c] = num(df[c])
        panels[name] = df
        all_pairs.append(df[["ticker", "date"]])
    pairs = pd.concat(all_pairs, ignore_index=True)
    features = build_price_features(pairs, refresh=refresh_price_cache)
    for name, df in panels.items():
        merged = df.merge(features, on=["ticker", "date"], how="left")
        merged["year"] = merged["date"].dt.year.astype(int)
        panels[name] = merged
    return panels


# ---------------------------------------------------------------------------
# Candidate rules on annual panels
# ---------------------------------------------------------------------------
def _rule_quality_value(df: pd.DataFrame, off_min: float = 0.15,
                        f_min: float = 6.0) -> pd.Series:
    return (
        (num(df["fscore"]) >= f_min)
        & (num(df["ey"]) >= 4.0)
        & (num(df["off_high_52"]) >= off_min)
        & (num(df["px_vs_200"]) >= -0.05)
        & (num(df["roic"]) >= 0.10)
    )


def _rule_valuation_quality(df: pd.DataFrame, pct_min: float = 0.70) -> pd.Series:
    req = pd.concat([
        _best_pct(df, "ey", True),
        _best_pct(df, "fscore", True),
        _best_pct(df, "roic", True),
    ], axis=1)
    return (
        req.notna().all(axis=1)
        & (req >= pct_min).all(axis=1)
        & (num(df["off_high_52"]) >= 0.10)
        & (num(df["px_vs_200"]) >= -0.10)
        & (num(df["ey"]) > 0)
    )


def _rule_low_vol_value(df: pd.DataFrame) -> pd.Series:
    return (
        (_best_pct(df, "ey", True) >= 0.70)
        & (_best_pct(df, "bm", True) >= 0.70)
        & (_best_pct(df, "vol", False) >= 0.50)
        & (num(df["fscore"]) >= 5.0)
        & (num(df["off_high_52"]) >= 0.10)
        & (num(df["px_vs_200"]) >= -0.10)
        & (num(df["ey"]) > 0)
        & (num(df["bm"]) > 0)
    )


def _rule_drawdown_recovery(df: pd.DataFrame, off_min: float = 0.20) -> pd.Series:
    return (
        (num(df["off_high_52"]) >= off_min)
        & (num(df["px_vs_200"]) >= 0.0)
        & (num(df["px_mom12_1"]) >= 0.0)
        & (num(df["fscore"]) >= 5.0)
        & (num(df["ey"]) > 0)
        & (num(df["altman"]) >= 1.8)
    )


def _rule_consensus(df: pd.DataFrame, required: int = 5) -> pd.Series:
    parts = pd.concat([
        num(df["fscore"]) >= 6.0,
        num(df["ey"]) >= 5.0,
        num(df["fcf_a"]) > 0.02,
        num(df["altman"]) >= 1.8,
        num(df["px_vs_200"]) >= -0.05,
        num(df["off_high_52"]) >= 0.15,
    ], axis=1).fillna(False)
    complete = pd.concat([
        num(df["fscore"]), num(df["ey"]), num(df["fcf_a"]),
        num(df["altman"]), num(df["px_vs_200"]), num(df["off_high_52"]),
    ], axis=1).notna().all(axis=1)
    return complete & (parts.sum(axis=1) >= required)


def _rule_frozen_mix(df: pd.DataFrame) -> pd.Series:
    """Existing frozen four-signal factor mix, top 20% inside each date.

    The four percentile ranks are averaged, then the score is ranked inside
    the same date. This matches the equal-weight percentile engine used by
    tools/method_search.py, not a requirement that each signal be top 20%.
    """
    req = pd.concat([
        _best_pct(df, "bm", True),
        _best_pct(df, "gpa", True),
        _best_pct(df, "accruals", False),
        _best_pct(df, "ohlson", False),
    ], axis=1)
    complete = req.notna().all(axis=1)
    score = req.mean(axis=1)
    score_pct = score.groupby(df["date"]).rank(pct=True)
    return complete & (score_pct >= 0.80)


def panel_rules() -> dict[str, tuple[Callable[[pd.DataFrame], pd.Series], str, bool]]:
    """name -> (mask function, family, is_primary_candidate)."""
    rules = {
        "baseline_all_universe": (lambda d: pd.Series(True, index=d.index), "baseline", False),
        "baseline_frozen_factor_top20": (_rule_frozen_mix, "baseline", False),
        "baseline_drawdown15": (
            lambda d: num(d["off_high_52"]) >= 0.15, "baseline", False),
        "baseline_drawdown15_above200": (
            lambda d: (num(d["off_high_52"]) >= 0.15) & (num(d["px_vs_200"]) >= 0.0),
            "baseline", False),
        "A_quality_value_not_near_high": (_rule_quality_value, "candidate", True),
        "B_valuation_quality_top30": (_rule_valuation_quality, "candidate", True),
        "C_low_vol_value": (_rule_low_vol_value, "candidate", True),
        "D_drawdown_recovery": (_rule_drawdown_recovery, "candidate", True),
        "E_consensus_selective": (_rule_consensus, "candidate", True),
    }
    return rules


def sensitivity_rules() -> dict[str, tuple[Callable[[pd.DataFrame], pd.Series], str, bool]]:
    return {
        "A_off10_f6": (lambda d: _rule_quality_value(d, off_min=0.10, f_min=6.0), "sensitivity", False),
        "A_off20_f6": (lambda d: _rule_quality_value(d, off_min=0.20, f_min=6.0), "sensitivity", False),
        "A_off15_f5": (lambda d: _rule_quality_value(d, off_min=0.15, f_min=5.0), "sensitivity", False),
        "A_off15_f7": (lambda d: _rule_quality_value(d, off_min=0.15, f_min=7.0), "sensitivity", False),
        "B_top20": (lambda d: _rule_valuation_quality(d, pct_min=0.60), "sensitivity", False),
        "B_top10": (lambda d: _rule_valuation_quality(d, pct_min=0.80), "sensitivity", False),
        "D_off15": (lambda d: _rule_drawdown_recovery(d, off_min=0.15), "sensitivity", False),
        "D_off25": (lambda d: _rule_drawdown_recovery(d, off_min=0.25), "sensitivity", False),
        "E_4of6": (lambda d: _rule_consensus(d, required=4), "sensitivity", False),
        "E_6of6": (lambda d: _rule_consensus(d, required=6), "sensitivity", False),
    }


# ---------------------------------------------------------------------------
# Evaluation engine
# ---------------------------------------------------------------------------
def _yearly_excess_arrays(eligible: pd.DataFrame) -> tuple[dict, dict]:
    """Return per-year winsorised universe/fwd frames for a universe."""
    out = {}
    for year, g in eligible.groupby("year"):
        lo, hi = g["fwd_num"].quantile([WINSOR_LO, WINSOR_HI])
        fw = g["fwd_num"].clip(lo, hi) if pd.notna(lo) and pd.notna(hi) else g["fwd_num"]
        out[int(year)] = {
            "n": int(len(g)),
            "mean_raw": float(g["fwd_num"].mean()),
            "mean_w": float(fw.mean()),
            "fwd_raw": g["fwd_num"].values,
            "fwd_w": fw.values,
        }
    return out, {}


def evaluate_mask(
    df: pd.DataFrame,
    mask: pd.Series,
    *,
    rule_name: str = "",
    family: str = "",
    n_tested: int = 1,
    shuffle: int = DEFAULT_SHUFFLE,
    bootstrap: int = DEFAULT_BOOT,
    seed: int = SEED,
    horizons: bool = True,
) -> dict:
    """Score one candidate mask on one panel universe.

    df needs date, year, ticker, fwd and optionally fwd_3m, fwd_6m, fwd_12m.
    mask must align with df.index. Missing fwd rows are excluded from both the
    selected and universe sides so the comparison is apples to apples.
    """
    data = df.copy()
    data["sel_flag"] = mask.reindex(data.index, fill_value=False).fillna(False).astype(bool)
    data["fwd_num"] = num(data["fwd"])
    eligible = data[data["fwd_num"].notna()].copy()
    result = {
        "rule": rule_name, "family": family,
        "n_rows_total": int(len(data)), "n_eligible": int(len(eligible)),
        "n_selected": int(eligible["sel_flag"].sum()),
        "signal_rate_pct": (100.0 * float(eligible["sel_flag"].sum()) / len(eligible)
                            if len(eligible) else float("nan")),
    }
    if eligible.empty:
        result.update({
            "years_total": 0, "active_years": 0, "avg_names_active": 0.0,
            "min_names_active": 0, "empty_year_share_pct": float("nan"),
            "mean_fwd_pct": float("nan"), "median_fwd_pct": float("nan"),
            "mean_excess_pp": float("nan"), "event_excess_pp": float("nan"),
            "median_excess_pp": float("nan"), "hit_pct": float("nan"),
            "beat_universe_pct": float("nan"), "worst_year_excess_pp": float("nan"),
            "half1_excess_pp": float("nan"), "half2_excess_pp": float("nan"),
            "both_halves_positive": False, "t_stat": float("nan"),
            "p_normal": float("nan"), "p_shuffle": float("nan"),
            "p_bonferroni": float("nan"), "ci_low_pp": float("nan"),
            "ci_high_pp": float("nan"), "cagr_all_pct": float("nan"),
            "bench_cagr_pct": float("nan"), "cagr_spread_pp": float("nan"),
            "max_drawdown_pct": float("nan"), "worst_year_raw_pct": float("nan"),
            "horizon_excess_3m_pp": float("nan"), "horizon_excess_6m_pp": float("nan"),
            "horizon_excess_12m_pp": float("nan"),
            "passes_exploratory": False, "passes_strict": False,
            "fail_reasons": "no eligible rows",
            "no_safe_buy_years": 0,
        })
        return result

    year_info, _ = _yearly_excess_arrays(eligible)
    rows = []
    for year, g in eligible.groupby("year"):
        info = year_info[int(year)]
        sel = g[g["sel_flag"]]
        k = int(len(sel))
        lo, hi = g["fwd_num"].quantile([WINSOR_LO, WINSOR_HI])
        sel_fw = sel["fwd_num"].clip(lo, hi) if k and pd.notna(lo) and pd.notna(hi) else sel["fwd_num"]
        row = {
            "year": int(year), "n": info["n"], "k": k,
            "univ_mean_raw": info["mean_raw"], "univ_mean_w": info["mean_w"],
            "sel_mean_raw": float(sel["fwd_num"].mean()) if k else np.nan,
            "sel_mean_w": float(sel_fw.mean()) if k else np.nan,
            "excess_w": (float(sel_fw.mean()) - info["mean_w"]) if k else np.nan,
            "excess_raw": (float(sel["fwd_num"].mean()) - info["mean_raw"]) if k else np.nan,
            "winsor_lo": lo, "winsor_hi": hi,
        }
        if k:
            row["hit_pct"] = float((sel["fwd_num"] > 0).mean() * 100.0)
            row["beat_pct"] = float((sel["fwd_num"] > info["mean_raw"]).mean() * 100.0)
            row["median_pct"] = float(sel["fwd_num"].median() * 100.0)
        rows.append(row)
    yr = pd.DataFrame(rows).sort_values("year").reset_index(drop=True)
    active = yr[yr["k"] > 0].copy()
    active_years = int(len(active))
    years_total = int(len(yr))
    result["years_total"] = years_total
    result["active_years"] = active_years
    result["avg_names_active"] = float(active["k"].mean()) if active_years else 0.0
    result["min_names_active"] = int(active["k"].min()) if active_years else 0
    result["empty_year_share_pct"] = (100.0 * (years_total - active_years) / years_total
                                      if years_total else float("nan"))
    result["no_safe_buy_years"] = years_total - active_years
    if not active_years:
        result.update({
            "mean_fwd_pct": float("nan"), "median_fwd_pct": float("nan"),
            "mean_excess_pp": float("nan"), "event_excess_pp": float("nan"),
            "median_excess_pp": float("nan"), "hit_pct": float("nan"),
            "beat_universe_pct": float("nan"), "worst_year_excess_pp": float("nan"),
            "half1_excess_pp": float("nan"), "half2_excess_pp": float("nan"),
            "both_halves_positive": False, "t_stat": float("nan"),
            "p_normal": float("nan"), "p_shuffle": float("nan"),
            "p_bonferroni": float("nan"), "ci_low_pp": float("nan"),
            "ci_high_pp": float("nan"), "cagr_all_pct": 0.0,
            "bench_cagr_pct": float("nan"), "cagr_spread_pp": float("nan"),
            "max_drawdown_pct": 0.0, "worst_year_raw_pct": float("nan"),
            "horizon_excess_3m_pp": float("nan"), "horizon_excess_6m_pp": float("nan"),
            "horizon_excess_12m_pp": float("nan"),
            "passes_exploratory": False, "passes_strict": False,
            "fail_reasons": "no year had a selected name",
        })
        return result

    sel_all = eligible[eligible["sel_flag"]]
    result["mean_fwd_pct"] = float(sel_all["fwd_num"].mean() * 100.0)
    result["median_fwd_pct"] = float(sel_all["fwd_num"].median() * 100.0)

    # Per-row winsorisation uses each year's 1/99 bounds.
    bounds = yr.set_index("year")[["winsor_lo", "winsor_hi"]]
    sel_excess_w = []
    for rec in sel_all.itertuples():
        b = bounds.loc[int(rec.year)]
        fwd_w = float(np.clip(rec.fwd_num, b["winsor_lo"], b["winsor_hi"]))
        sel_excess_w.append(fwd_w - year_info[int(rec.year)]["mean_w"])
    result["event_excess_pp"] = float(np.mean(sel_excess_w) * 100.0)

    result["mean_excess_pp"] = float(active["excess_w"].mean() * 100.0)
    result["median_excess_pp"] = float(active["excess_w"].median() * 100.0)
    result["worst_year_excess_pp"] = float(active["excess_w"].min() * 100.0)
    result["worst_year_raw_pct"] = float(active["sel_mean_raw"].min() * 100.0)
    result["hit_pct"] = float((sel_all["fwd_num"] > 0).mean() * 100.0)
    yr_means = eligible.groupby("year")["fwd_num"].mean()
    beat_flags = []
    for rec in sel_all.itertuples():
        beat_flags.append(float(rec.fwd_num) > float(yr_means.loc[int(rec.year)]))
    result["beat_universe_pct"] = float(np.mean(beat_flags) * 100.0)

    # Halves use the midpoint of the calendar years in the panel.
    mid_year = (int(yr["year"].min()) + int(yr["year"].max())) / 2.0
    first = active[active["year"] <= mid_year]
    second = active[active["year"] > mid_year]
    result["half1_excess_pp"] = float(first["excess_w"].mean() * 100.0) if len(first) else float("nan")
    result["half2_excess_pp"] = float(second["excess_w"].mean() * 100.0) if len(second) else float("nan")
    result["both_halves_positive"] = bool(
        math.isfinite(result["half1_excess_pp"]) and math.isfinite(result["half2_excess_pp"])
        and result["half1_excess_pp"] > 0 and result["half2_excess_pp"] > 0)

    # Yearly t-stat (rough: within-year stocks are correlated).
    vals = active["excess_w"].values.astype(float)
    if len(vals) >= 2 and np.std(vals, ddof=1) > 0:
        t = float(np.mean(vals) / np.std(vals, ddof=1) * math.sqrt(len(vals)))
    else:
        t = float("nan")
    result["t_stat"] = t
    result["p_normal"] = _normal_p_one_sided(t)
    result["p_bonferroni"] = (min(1.0, result["p_normal"] * max(1, int(n_tested)))
                              if math.isfinite(result["p_normal"]) else float("nan"))

    # Compounding: empty years hold cash (0%). Use winsorised yearly means.
    def _cagr(returns: list[float]) -> float:
        if not returns:
            return float("nan")
        eq = 1.0
        for r in returns:
            eq *= (1.0 + r)
        return eq ** (1.0 / len(returns)) - 1.0

    rule_returns = [float(r.sel_mean_w) if r.k > 0 else 0.0 for r in yr.itertuples()]
    bench_returns = [float(r.univ_mean_w) for r in yr.itertuples()]
    result["cagr_all_pct"] = _cagr(rule_returns) * 100.0
    result["bench_cagr_pct"] = _cagr(bench_returns) * 100.0
    result["cagr_spread_pp"] = result["cagr_all_pct"] - result["bench_cagr_pct"]
    eq = [1.0]
    for r in rule_returns:
        eq.append(eq[-1] * (1.0 + r))
    eq_arr = np.array(eq)
    result["max_drawdown_pct"] = float((eq_arr / np.maximum.accumulate(eq_arr) - 1.0).min() * 100.0)

    # Shuffle test: keep the number of picks in each year, draw names at random
    # from that year's eligible universe. Null statistic is mean active-year
    # excess_w; observed is the same statistic.
    rng = np.random.default_rng(seed)
    observed = float(active["excess_w"].mean())
    counts = {int(r.year): int(r.k) for r in yr.itertuples()}
    groups = {}
    for year, g in eligible.groupby("year"):
        info = year_info[int(year)]
        yr_row = yr.loc[yr["year"] == year]
        lo, hi = float(yr_row.iloc[0]["winsor_lo"]), float(yr_row.iloc[0]["winsor_hi"])
        fwd_w = g["fwd_num"].clip(lo, hi).values - info["mean_w"]
        groups[int(year)] = fwd_w
    active_counts = {y: k for y, k in counts.items() if k > 0 and y in groups}
    if shuffle > 0 and active_counts:
        null = np.empty(shuffle, dtype=float)
        for b in range(shuffle):
            means = []
            for y, k in active_counts.items():
                arr = groups[y]
                kk = min(k, len(arr))
                if kk > 0:
                    pick = rng.choice(arr, size=kk, replace=False)
                    means.append(float(pick.mean()))
            null[b] = float(np.mean(means)) if means else 0.0
        result["p_shuffle"] = float((1 + np.sum(null >= observed)) / (shuffle + 1))
    else:
        result["p_shuffle"] = float("nan")

    # Bootstrap the active-year mean excess to show year-sampling uncertainty.
    if bootstrap > 0 and len(vals) >= 2:
        draws = rng.choice(vals, size=(bootstrap, len(vals)), replace=True).mean(axis=1)
        result["ci_low_pp"] = float(np.quantile(draws, 0.05) * 100.0)
        result["ci_high_pp"] = float(np.quantile(draws, 0.95) * 100.0)
    else:
        result["ci_low_pp"] = float("nan")
        result["ci_high_pp"] = float("nan")

    # Multi-horizon check (price-derived returns). Same-year universe mean.
    if horizons:
        for h in (3, 6, 12):
            col = f"fwd_{h}m"
            if col not in eligible.columns:
                result[f"horizon_excess_{h}m_pp"] = float("nan")
                continue
            hdf = eligible[eligible[col].notna()].copy()
            if hdf.empty or not hdf["sel_flag"].any():
                result[f"horizon_excess_{h}m_pp"] = float("nan")
                continue
            hdf["hf"] = num(hdf[col])
            h_univ = hdf.groupby("year")["hf"].mean()
            h_sel = hdf[hdf["sel_flag"]]
            if h_sel.empty:
                result[f"horizon_excess_{h}m_pp"] = float("nan")
                continue
            # Winsorise each year's horizon return too.
            h_bounds = {}
            for year, g in hdf.groupby("year"):
                lo, hi = g["hf"].quantile([WINSOR_LO, WINSOR_HI])
                h_bounds[int(year)] = (lo, hi)
            diffs = []
            for rec in h_sel.itertuples():
                lo, hi = h_bounds[int(rec.year)]
                v = float(np.clip(rec.hf, lo, hi))
                diffs.append(v - float(h_univ.loc[int(rec.year)]))
            result[f"horizon_excess_{h}m_pp"] = float(np.mean(diffs) * 100.0) if diffs else float("nan")
    else:
        for h in (3, 6, 12):
            result[f"horizon_excess_{h}m_pp"] = float("nan")

    # Protocol gates.
    enough_years = (active_years >= MIN_ACTIVE_YEAR_SHARE * years_total
                    and result["avg_names_active"] >= MIN_AVG_NAMES_ACTIVE)
    positive_excess = (result["mean_excess_pp"] > 0 and result["event_excess_pp"] > 0)
    halves_ok = result["both_halves_positive"]
    beat_majority = result["beat_universe_pct"] > 50.0
    shuffle_ok = (math.isfinite(result["p_shuffle"]) and result["p_shuffle"] <= SHUFFLE_ALPHA)
    strict_luck = (math.isfinite(result["p_bonferroni"])
                   and result["p_bonferroni"] <= STRICT_BONFERRONI_ALPHA)
    risk_ok = (result["worst_year_excess_pp"] >= MAX_WORST_YEAR_EXCESS * 100.0)
    result["passes_exploratory"] = bool(enough_years and positive_excess and halves_ok and shuffle_ok)
    result["passes_strict"] = bool(result["passes_exploratory"] and beat_majority
                                   and strict_luck and risk_ok)
    fails = []
    if not enough_years:
        fails.append("thin/few active years")
    if not positive_excess:
        fails.append("excess <= 0")
    if not halves_ok:
        fails.append("fails one half")
    if not beat_majority:
        fails.append("beats universe <= 50%")
    if not shuffle_ok:
        fails.append("shuffle p > 0.10")
    if not strict_luck:
        fails.append("Bonferroni p > 0.05")
    if not risk_ok:
        fails.append("worst year worse than -15pp")
    result["fail_reasons"] = "; ".join(fails) if fails else ""
    return result


# ---------------------------------------------------------------------------
# Current snapshot helpers
# ---------------------------------------------------------------------------
def _snapshot_features(wm: pd.DataFrame) -> pd.DataFrame:
    df = wm.copy()
    for c in ("Price", "Fair Value", "Analyst Target", "Safe Buy / Stop", "52W High",
              "52W Low", "200-DMA", "Buy Zone Gap %", "Fair Value Gap %", "FCF/EV %",
              "ROIC Spread %", "F-Score (0-9)", "Altman Z", "P/E", "P/B", "Quality Score",
              "Composite Score", "3Y Vol %", "12-1M Mom %", "Short % Float",
              "Avg $ Vol 20D", "5Y Val Percentile", "Quality Gate", "Bucket"):
        if c in df.columns and c not in ("Quality Gate", "Bucket"):
            df[c] = num(df[c])
    df["off_high_52"] = 1.0 - df["Price"] / df["52W High"]
    df["px_vs_200"] = df["Price"] / df["200-DMA"] - 1.0
    df["ey_proxy"] = df["FCF/EV %"]
    df["bm_proxy"] = 1.0 / df["P/B"].replace(0.0, np.nan)
    df["fcf_a_proxy"] = df["FCF/EV %"]
    df["roic_proxy"] = df["ROIC Spread %"]
    df["fscore_proxy"] = df["F-Score (0-9)"]
    df["altman_proxy"] = df["Altman Z"]
    df["vol_proxy"] = df["3Y Vol %"]
    df["mom_proxy"] = df["12-1M Mom %"]
    # Cross-sectional ranks for the percentile rules, inside the corporation
    # universe (the same basis the panel rules use).
    df["_is_corp"] = df.get("Entity Type", "").astype(str).eq("Corporation")
    corp = df["_is_corp"]
    for col, higher in (("ey_proxy", True), ("bm_proxy", True), ("fscore_proxy", True),
                        ("roic_proxy", True), ("vol_proxy", False)):
        s = df[col].where(corp)
        df[f"_pct_{col}"] = s.rank(pct=True, ascending=higher)
    return df


def snapshot_rule_masks(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Proxy mappings of the five calibration rules on current scan fields.

    These are proxies: the snapshot lacks historical panel fields such as
    book/market, accruals, Ohlson O and true 1-year forward returns. They only
    test selectivity and the price-check logic on the current cross-section.
    """
    off = num(df["off_high_52"])
    pv = num(df["px_vs_200"])
    fscore = num(df["fscore_proxy"])
    ey = num(df["ey_proxy"])
    roic = num(df["ROIC Spread %"])
    alt = num(df["altman_proxy"])
    mom = num(df["mom_proxy"])
    vol = num(df["vol_proxy"])
    return {
        "A_quality_value_not_near_high": (
            (fscore >= 6) & (ey >= 4) & (roic >= 0) & (off >= 0.15) & (pv >= -0.05)),
        "B_valuation_quality_top30": (
            df["_pct_ey_proxy"].notna() & df["_pct_fscore_proxy"].notna()
            & df["_pct_roic_proxy"].notna()
            & (df["_pct_ey_proxy"] >= 0.70) & (df["_pct_fscore_proxy"] >= 0.70)
            & (df["_pct_roic_proxy"] >= 0.70)
            & (off >= 0.10) & (pv >= -0.10) & (ey > 0)),
        "C_low_vol_value": (
            df["_pct_ey_proxy"].notna() & df["_pct_bm_proxy"].notna()
            & df["_pct_vol_proxy"].notna()
            & (df["_pct_ey_proxy"] >= 0.70) & (df["_pct_bm_proxy"] >= 0.70)
            & (df["_pct_vol_proxy"] >= 0.50)  # _best_pct logic: 1 = lowest vol
            & (fscore >= 5) & (off >= 0.10) & (pv >= -0.10)
            & (ey > 0) & num(df["P/B"]).gt(0)),
        "D_drawdown_recovery": (
            (off >= 0.20) & (pv >= 0.0) & (mom >= 0.0) & (fscore >= 5)
            & (ey > 0) & (alt >= 1.8)),
        "E_consensus_selective": (
            pd.concat([
                fscore >= 6, ey >= 5, ey > 2, alt >= 1.8, pv >= -0.05, off >= 0.15,
            ], axis=1).fillna(False).sum(axis=1).ge(5)
            & pd.concat([fscore, ey, alt, pv, off], axis=1).notna().all(axis=1)),
    }


def snapshot_analysis(wm: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Descriptive snapshot stats, refined labels and candidate proxies."""
    wm = wm.copy()
    for c in ("Price", "Fair Value", "Analyst Target", "Safe Buy / Stop", "52W High",
              "52W Low", "200-DMA", "Buy Zone Gap %", "Fair Value Gap %", "FCF/EV %",
              "ROIC Spread %", "F-Score (0-9)", "Altman Z", "P/E", "Quality Score",
              "Composite Score", "3Y Vol %", "12-1M Mom %", "Short % Float",
              "Avg $ Vol 20D", "5Y Val Percentile"):
        if c in wm.columns:
            wm[c] = num(wm[c])
    safe = wm[wm["Safe Buy / Stop"].notna()].copy()
    safe["off_high_pct"] = (1.0 - safe["Price"] / safe["52W High"]) * 100.0
    safe["safe_pct_high"] = safe["Safe Buy / Stop"] / safe["52W High"] * 100.0
    safe["safe_pct_fair"] = safe["Safe Buy / Stop"] / safe["Fair Value"] * 100.0
    base = {
        "snapshot_rows": int(len(wm)),
        "corporations": int((wm.get("Entity Type", pd.Series(index=wm.index)).astype(str) == "Corporation").sum()),
        "safe_buy_rows": int(len(safe)),
        "in_buy_zone_rows": int((wm["Status"].astype(str).str.strip().str.upper() == "IN BUY ZONE").sum()),
        "safe_rows_above_52w_high": int((safe["Safe Buy / Stop"] > safe["52W High"]).sum()),
        "safe_rows_ge_90pct_52w_high": int((safe["safe_pct_high"] >= 90.0).sum()),
        "safe_rows_ge_95pct_52w_high": int((safe["safe_pct_high"] >= 95.0).sum()),
        "safe_rows_above_fair_value": int((safe["Safe Buy / Stop"] > safe["Fair Value"]).sum()),
        "buyzone_rows": {},
    }
    # Refined labels on the frozen buy-zone rows (research overlay only).
    bz = wm[wm["Status"].astype(str).str.strip().str.upper() == "IN BUY ZONE"].copy()
    bz_rows = []
    if not bz.empty:
        try:
            sys.path.insert(0, str(ROOT / "tools"))
            import refined_buyzone as rb  # type: ignore
            import stock_changes as sc  # type: ignore
        except Exception as exc:
            base["refined_error"] = f"{type(exc).__name__}: {exc}"
        else:
            for _, r in bz.iterrows():
                hist = None
                try:
                    px, _src = sc.load_price_history(str(r["Ticker"]), allow_network=False)
                    if not px.empty:
                        lev = float(r["Safe Buy / Stop"]) if pd.notna(r["Safe Buy / Stop"]) else None
                        hist = sc.price_changes(px, level=lev)
                except Exception:
                    hist = None
                try:
                    res = rb.evaluate(r, history=hist)
                except Exception as exc:
                    base.setdefault("refined_errors", []).append(f"{r.get('Ticker')}: {exc}")
                    continue
                bz_rows.append({
                    "ticker": r.get("Ticker"), "status": r.get("Status"),
                    "price": float(r.get("Price")) if pd.notna(r.get("Price")) else np.nan,
                    "fair_value": float(r.get("Fair Value")) if pd.notna(r.get("Fair Value")) else np.nan,
                    "frozen_safe": float(r.get("Safe Buy / Stop")) if pd.notna(r.get("Safe Buy / Stop")) else np.nan,
                    "high_52": float(r.get("52W High")) if pd.notna(r.get("52W High")) else np.nan,
                    "off_high_pct": float((1.0 - float(r.get("Price")) / float(r.get("52W High"))) * 100.0)
                    if pd.notna(r.get("Price")) and pd.notna(r.get("52W High")) and float(r.get("52W High")) > 0 else np.nan,
                    "safe_pct_high": float(float(r.get("Safe Buy / Stop")) / float(r.get("52W High")) * 100.0)
                    if pd.notna(r.get("Safe Buy / Stop")) and pd.notna(r.get("52W High")) and float(r.get("52W High")) > 0 else np.nan,
                    "refined_safe": res.get("refined_safe"),
                    "confidence": res.get("confidence"),
                    "label": res.get("display_label"),
                    "required_mos": res.get("required_mos"),
                    "cap_used": res.get("cap_used"),
                    "guard_bound": res.get("guard_bound"),
                })
    bz_df = pd.DataFrame(bz_rows)
    if not bz_df.empty:
        base["buyzone_rows"] = {
            "n": int(len(bz_df)),
            "clean": int(bz_df["label"].astype(str).str.contains("clean", case=False).sum()),
            "wait": int(bz_df["label"].astype(str).str.contains("wait", case=False).sum()),
            "watch": int(bz_df["label"].astype(str).str.contains("watch", case=False).sum()),
            "low_confidence": int(bz_df["label"].astype(str).str.contains("low confidence", case=False).sum()),
            "data_conflict": int(bz_df["label"].astype(str).str.contains("data conflict", case=False).sum()),
        }

    # Candidate proxies on the whole cross-section and on frozen safe-buy rows.
    feats = _snapshot_features(wm)
    feats["off_high_52"] = 1.0 - feats["Price"] / feats["52W High"]
    feats["px_vs_200"] = feats["Price"] / feats["200-DMA"] - 1.0
    masks = snapshot_rule_masks(feats)
    # Candidate safe price for selected frozen-safe rows:
    # 25% base margin + 5% if 3Y vol >= 45; cap by 85% of 52W high; never
    # above the frozen safe buy. This is an illustrative calibration price,
    # not a validated production rule.
    cand_rows = []
    safe_mask_all = feats["Safe Buy / Stop"].notna()
    corp_mask = feats["_is_corp"]
    for name, mask in masks.items():
        mask = mask.fillna(False) & corp_mask
        m_safe = mask & safe_mask_all
        m_all = mask
        fair = feats["Fair Value"]
        high = feats["52W High"]
        old = feats["Safe Buy / Stop"]
        vol = feats["vol_proxy"]
        extra = np.where(vol >= 45.0, 0.05, 0.0)
        mos = pd.Series(0.25 + extra, index=feats.index)
        candidate_price = pd.Series(np.nan, index=feats.index)
        valid_price = m_safe & fair.gt(0) & high.gt(0)
        old_v = old.loc[valid_price].fillna(np.inf)
        fair_v = fair.loc[valid_price] * (1.0 - mos.loc[valid_price])
        high_v = high.loc[valid_price] * 0.85
        candidate_price.loc[valid_price] = np.minimum(np.minimum(old_v, fair_v), high_v)
        price = feats["Price"]
        buy_now = valid_price & (price <= candidate_price)
        wait = valid_price & (price > candidate_price)
        no_safe = m_safe & ~valid_price
        row = {
            "rule": name,
            "selected_all_corporations": int(m_all.sum()),
            "selected_among_frozen_safe_rows": int(m_safe.sum()),
            "frozen_safe_rows_total": int(safe_mask_all.sum()),
            "selected_share_of_frozen_safe_pct": (100.0 * float(m_safe.sum()) / float(safe_mask_all.sum())),
            "candidate_buy_now": int(buy_now.sum()),
            "candidate_wait": int(wait.sum()),
            "no_safe_buy_selected_but_no_price": int(no_safe.sum()),
        }
        # Frozen buy-zone details
        bz_index = bz.index
        row["frozen_buy_zone_kept_buy"] = int(buy_now.reindex(bz_index).fillna(False).sum())
        row["frozen_buy_zone_kept_wait"] = int(wait.reindex(bz_index).fillna(False).sum())
        row["frozen_buy_zone_no_safe"] = int((~m_safe.reindex(bz_index).fillna(False)).sum())
        # BBY detail
        bby = feats[feats["Ticker"].astype(str).str.upper() == "BBY"]
        if len(bby):
            i = bby.index[0]
            row["BBY_selected"] = bool(m_safe.get(i, False))
            row["BBY_candidate_safe"] = (float(candidate_price.get(i)) if pd.notna(candidate_price.get(i)) else np.nan)
            row["BBY_price"] = float(feats.at[i, "Price"])
            row["BBY_high_52"] = float(feats.at[i, "52W High"])
            row["BBY_frozen_safe"] = float(feats.at[i, "Safe Buy / Stop"])
            row["BBY_check"] = ("NO SAFE BUY" if not m_safe.get(i, False)
                                else ("BUY" if buy_now.get(i, False) else "WAIT - above candidate safe"))
        cand_rows.append(row)
    cand_df = pd.DataFrame(cand_rows)
    return bz_df, cand_df, base


# ---------------------------------------------------------------------------
# Self-check (offline, hand-worked cases)
# ---------------------------------------------------------------------------
def self_check() -> int:
    # 1. Forward return with calendar-month target and tolerance.
    dates = np.array(["2020-01-02", "2021-01-04", "2021-07-01", "2021-07-02",
                      "2022-01-03"], dtype="datetime64[ns]")
    closes = np.array([100.0, 110.0, 120.0, 120.0, 90.0])
    assert abs(_forward_at(dates, closes, 0, 12) - 0.10) < 1e-12
    assert abs(_forward_at(dates, closes, 0, 18) - 0.20) < 1e-12
    assert math.isnan(_forward_at(dates, closes, 2, 12))

    # 2. Percentile rank: 1.0 is best in the stated direction.
    dfp = pd.DataFrame({"date": pd.Timestamp("2020-01-01"),
                        "v": [1.0, 2.0, 3.0, 4.0]})
    assert _best_pct(dfp, "v", True).tolist() == [0.25, 0.5, 0.75, 1.0]
    assert _best_pct(dfp, "v", False).iloc[0] == 1.0
    assert _best_pct(dfp, "v", True).iloc[-1] == 1.0

    # 3. Evaluation engine on a hand-built four-year panel. The rule picks
    # the three names with positive excess in each year; a second rule picks
    # nothing, so it must report NO SAFE BUY and zero active years.
    n_per_year = 10
    rows = []
    for year in (2019, 2020, 2021, 2022):
        for j in range(n_per_year):
            fwd = (0.20 if j < 3 else 0.0) + (0.02 if year % 2 == 0 else -0.02)
            rows.append({"date": pd.Timestamp(f"{year}-07-01"), "year": year,
                         "ticker": f"T{j:02d}", "fwd": fwd})
    ev = pd.DataFrame(rows)
    mask = ev["ticker"].isin(["T00", "T01", "T02"])
    out = evaluate_mask(ev, mask, rule_name="perfect", n_tested=1, shuffle=100,
                        bootstrap=100)
    assert out["n_selected"] == 12 and out["signal_rate_pct"] == 30.0
    assert out["mean_excess_pp"] > 0 and out["both_halves_positive"]
    assert out["active_years"] == 4 and out["empty_year_share_pct"] == 0.0
    assert out["p_shuffle"] < 0.05
    empty = evaluate_mask(ev, pd.Series(False, index=ev.index),
                          rule_name="none", shuffle=10, bootstrap=10)
    assert empty["n_selected"] == 0 and empty["active_years"] == 0
    assert empty["no_safe_buy_years"] == 4 and empty["passes_exploratory"] is False
    # A random/all-name mask must not beat itself.
    all_out = evaluate_mask(ev, pd.Series(True, index=ev.index),
                            rule_name="all", shuffle=20, bootstrap=10)
    assert abs(all_out["mean_excess_pp"]) < 1e-9
    assert not all_out["passes_strict"]

    # 4. Rule masks fail closed on missing data.
    base = {"fscore": [6.0, np.nan], "ey": [5.0, 5.0],
            "off_high_52": [0.20, 0.20], "px_vs_200": [0.0, 0.0],
            "roic": [0.15, 0.15]}
    m = _rule_quality_value(pd.DataFrame(base))
    assert bool(m.iloc[0]) is True and bool(m.iloc[1]) is False

    # 5. Price features use only past data: changing future closes after the
    # decision date must not change features at the decision date.
    idx = pd.bdate_range("2020-01-01", periods=400)
    d1 = pd.DataFrame({"date": idx, "close": np.linspace(10.0, 20.0, len(idx))})
    d2 = d1.copy()
    d2.loc[d2.index > 320, "close"] = 999.0
    t1, t2 = _price_table(d1), _price_table(d2)
    decision = idx[300]
    r1 = t1.loc[t1["date"] <= decision].iloc[-1]
    r2 = t2.loc[t2["date"] <= decision].iloc[-1]
    for c in ("off_high_52", "px_vs_200", "vol_1y", "px_mom12_1", "rsi14", "ret_1m"):
        a, b = float(r1[c]), float(r2[c])
        assert (math.isnan(a) and math.isnan(b)) or abs(a - b) < 1e-12, c
    # 6. A flat price series has neutral RSI (50), not 0 (maximally oversold).
    flat_rsi = _rsi_wilder(pd.Series([10.0] * 40), 14).dropna()
    assert len(flat_rsi) and bool((flat_rsi == 50.0).all()), flat_rsi.unique()
    print("safe_buy_eval: all self-check cases pass")
    return 0


# ---------------------------------------------------------------------------
# Run all calibration tests
# ---------------------------------------------------------------------------
def run_all(refresh_price_cache: bool = False) -> dict:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("Loading panels and saved price features...", flush=True)
    panels = load_panels(refresh_price_cache=refresh_price_cache)
    for name, df in panels.items():
        print(f"  {name}: {len(df):,} rows, {df['ticker'].nunique():,} tickers, "
              f"{df['year'].min()}-{df['year'].max()}, "
              f"price-feature coverage {df['off_high_52'].notna().mean()*100:.1f}%, "
              f"fwd_12m coverage {df['fwd_12m'].notna().mean()*100:.1f}%", flush=True)

    primary = panel_rules()
    sens = sensitivity_rules()
    all_rules = {**primary, **sens}
    n_candidates = sum(1 for _n, (_f, fam, _p) in all_rules.items() if fam != "baseline")

    results = []
    for name, df in panels.items():
        for rule_name, (fn, family, is_primary) in all_rules.items():
            try:
                mask = fn(df).reindex(df.index, fill_value=False).fillna(False).astype(bool)
                out = evaluate_mask(df, mask, rule_name=rule_name, family=family,
                                    n_tested=n_candidates, shuffle=DEFAULT_SHUFFLE,
                                    bootstrap=DEFAULT_BOOT)
            except Exception as exc:
                print(f"  ERROR {name} {rule_name}: {exc}", flush=True)
                continue
            out["universe"] = name
            out["is_primary_candidate"] = bool(is_primary)
            results.append(out)
    res = pd.DataFrame(results)
    # Order columns for readable CSV.
    front = ["universe", "rule", "family", "is_primary_candidate", "n_eligible",
             "n_selected", "signal_rate_pct", "active_years", "years_total",
             "avg_names_active", "empty_year_share_pct", "mean_excess_pp",
             "event_excess_pp", "median_excess_pp", "mean_fwd_pct",
             "median_fwd_pct", "hit_pct", "beat_universe_pct", "worst_year_excess_pp",
             "worst_year_raw_pct", "half1_excess_pp", "half2_excess_pp",
             "both_halves_positive", "t_stat", "p_normal", "p_shuffle",
             "p_bonferroni", "ci_low_pp", "ci_high_pp", "cagr_all_pct",
             "bench_cagr_pct", "cagr_spread_pp", "max_drawdown_pct",
             "horizon_excess_3m_pp", "horizon_excess_6m_pp", "horizon_excess_12m_pp",
             "passes_exploratory", "passes_strict", "fail_reasons",
             "no_safe_buy_years", "n_rows_total"]
    cols = [c for c in front if c in res.columns] + [c for c in res.columns if c not in front]
    res = res[cols]
    res.to_csv(OUT_DIR / "results_panel.csv", index=False)
    res[res["is_primary_candidate"] | res["family"].eq("baseline")].to_csv(
        OUT_DIR / "results_panel_primary.csv", index=False)
    res[res["family"].eq("sensitivity")].to_csv(
        OUT_DIR / "results_sensitivity.csv", index=False)
    res[res["is_primary_candidate"]].to_csv(
        OUT_DIR / "results_horizons.csv", index=False)

    # Snapshot descriptive analysis.
    print("Analysing current whole-market snapshot...", flush=True)
    wm = pd.read_csv(SNAPSHOT, low_memory=False, keep_default_na=False, na_values=[""])
    bz_df, cand_df, snap_base = snapshot_analysis(wm)
    bz_df.to_csv(OUT_DIR / "snapshot_buyzone.csv", index=False)
    cand_df.to_csv(OUT_DIR / "snapshot_candidates.csv", index=False)

    # Coverage comparison: panel fwd vs price-derived fwd_12m.
    cov = []
    for name, df in panels.items():
        both = df[df["fwd"].notna() & df["fwd_12m"].notna()]
        diff = (both["fwd_12m"] - both["fwd"]).abs() if len(both) else pd.Series(dtype=float)
        cov.append({
            "universe": name, "rows": int(len(df)),
            "fwd_available": int(df["fwd"].notna().sum()),
            "price_fwd_12m_available": int(df["fwd_12m"].notna().sum()),
            "both_available": int(len(both)),
            "corr_fwd_12m": (float(both["fwd"].corr(both["fwd_12m"]))
                             if len(both) > 2 else float("nan")),
            "median_abs_diff_pp": (float(diff.median() * 100.0) if len(diff) else float("nan")),
            "price_feature_coverage_pct": float(df["off_high_52"].notna().mean() * 100.0),
            "start_year": int(df["year"].min()), "end_year": int(df["year"].max()),
            "tickers": int(df["ticker"].nunique()),
        })
    summary = {
        "generated_by": "tools/safe_buy_eval.py --run",
        "candidate_count_for_bonferroni": n_candidates,
        "panel_summary": cov,
        "snapshot": snap_base,
        "files": {
            "panel_results": "scratch/worker_validation/results_panel.csv",
            "primary_results": "scratch/worker_validation/results_panel_primary.csv",
            "sensitivity": "scratch/worker_validation/results_sensitivity.csv",
            "horizons": "scratch/worker_validation/results_horizons.csv",
            "snapshot_buyzone": "scratch/worker_validation/snapshot_buyzone.csv",
            "snapshot_candidates": "scratch/worker_validation/snapshot_candidates.csv",
        },
    }
    with open(OUT_DIR / "run_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"Wrote results to {OUT_DIR}", flush=True)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="run offline self-check")
    parser.add_argument("--run", action="store_true", help="run calibration benchmarks")
    parser.add_argument("--refresh-price-cache", action="store_true",
                        help="rebuild saved price-feature cache")
    args = parser.parse_args()
    if args.check:
        return self_check()
    if args.run:
        run_all(refresh_price_cache=args.refresh_price_cache)
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
