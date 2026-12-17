#!/usr/bin/env python3
"""20-year price-history study for a refined buy zone.

Research only. It reads saved price files and writes nothing to the frozen
panels, reports or app. Run with:

    .venv/bin/python scratch/buyzone_price.py

The script builds a month-end panel from cache/daily_*.csv and
cache/tiingo2_*.csv, computes timing features at each month-end, and measures
the next 12-month return. It also reports the recent wide-price file as a
coverage check; that file is too short for a 20-year study.
"""
from __future__ import annotations

import glob
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
WIDE = ROOT / "data" / "wide_prices.parquet"

# Observation window: month-ends from 2010-01 through 2025-12. The last
# observation needs a price 12 months later, so 2025-12 is the last month.
START = pd.Timestamp("2010-01-01")
END = pd.Timestamp("2025-11-30")
COHORT_MONTH = 11  # November 2010-2025 gives 16 non-overlapping 1-year cohorts.


def _read_price_file(path: Path, ticker: str, source: str) -> pd.DataFrame:
    d = pd.read_csv(path, usecols=lambda c: c in ("date", "datetime", "adjClose", "close"))
    date_col = "date" if "date" in d.columns else "datetime"
    close_col = "adjClose" if "adjClose" in d.columns else "close"
    if date_col not in d.columns or close_col not in d.columns:
        return pd.DataFrame(columns=["date", "close"])
    out = pd.DataFrame({
        "date": pd.to_datetime(d[date_col], errors="coerce", utc=True).dt.tz_localize(None),
        "close": pd.to_numeric(d[close_col], errors="coerce"),
    })
    out = out.dropna(subset=["date", "close"])
    out = out[np.isfinite(out["close"]) & (out["close"] > 0)]
    out = out.sort_values("date").drop_duplicates("date", keep="last")
    out["ticker"] = ticker
    out["source"] = source
    return out.reset_index(drop=True)


def load_ticker(ticker: str) -> pd.DataFrame:
    """Use the longest saved daily history; prefer Tiingo on shared dates."""
    daily_path = CACHE / f"daily_{ticker}.csv"
    tiingo_path = CACHE / f"tiingo2_{ticker}.csv"
    daily = _read_price_file(daily_path, ticker, "daily") if daily_path.exists() else pd.DataFrame()
    tiingo = _read_price_file(tiingo_path, ticker, "tiingo") if tiingo_path.exists() else pd.DataFrame()
    if daily.empty and tiingo.empty:
        return pd.DataFrame(columns=["date", "close", "ticker", "source"])
    if daily.empty:
        return tiingo
    if tiingo.empty:
        return daily
    # Tiingo starts in 2010 for most names. Keep daily before Tiingo starts and
    # Tiingo from its first date onward. On shared dates the two adjusted
    # series agree closely (checked on AAPL, JPM and KO).
    first_t = tiingo["date"].min()
    before = daily[daily["date"] < first_t]
    out = pd.concat([before, tiingo], ignore_index=True)
    out = out.sort_values("date").drop_duplicates("date", keep="last")
    return out.reset_index(drop=True)


def rsi_wilder(close: pd.Series, period: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    out = out.where(avg_loss > 0, 100.0)
    out = out.where(avg_gain > 0, 0.0)
    return out


def ticker_features(d: pd.DataFrame) -> pd.DataFrame:
    """Daily features, then one row per month-end with a 1-year forward return."""
    d = d.sort_values("date").reset_index(drop=True)
    close = d["close"].astype(float)
    ret = close.pct_change()
    d["high_252"] = close.rolling(252, min_periods=200).max()
    d["dma200"] = close.rolling(200, min_periods=150).mean()
    d["ath"] = close.cummax()
    d["vol_1y"] = ret.rolling(252, min_periods=150).std() * math.sqrt(252.0)
    d["rsi14"] = rsi_wilder(close, 14)
    d["mom12_1"] = close.shift(21) / close.shift(252) - 1.0
    d["ret_1m"] = close / close.shift(21) - 1.0
    d["ret_3m"] = close / close.shift(63) - 1.0
    d["dd52"] = close / d["high_252"] - 1.0
    d["dist_ath"] = close / d["ath"] - 1.0
    d["px_vs_200"] = close / d["dma200"] - 1.0

    # Last trading day of each month.
    d["ym"] = d["date"].dt.to_period("M")
    m = d.groupby("ym", sort=True).tail(1).copy()
    m = m[(m["date"] >= START) & (m["date"] <= END)].copy()

    # Forward 12-month return from the month-end close. Use the first trading
    # day on or after the anniversary, within 10 calendar days.
    dates = d["date"].values.astype("datetime64[ns]")
    closes = close.values.astype(float)
    fwd = []
    for dt in m["date"].values.astype("datetime64[ns]"):
        target = dt + np.timedelta64(365, "D")
        idx = int(np.searchsorted(dates, target, side="left"))
        if idx < len(dates) and (dates[idx] - target) <= np.timedelta64(10, "D"):
            fwd.append(closes[idx] / closes[int(np.searchsorted(dates, dt, side="left"))] - 1.0)
        else:
            fwd.append(np.nan)
    m["fwd"] = fwd
    m["year"] = m["date"].dt.year
    m["month"] = m["date"].dt.month
    return m


def build_panel() -> tuple[pd.DataFrame, dict]:
    tickers = set()
    for p in glob.glob(str(CACHE / "daily_*.csv")):
        tickers.add(os.path.basename(p)[6:-4])
    for p in glob.glob(str(CACHE / "tiingo2_*.csv")):
        tickers.add(os.path.basename(p)[8:-4])
    rows = []
    used = []
    raw_start, raw_end = {}, {}
    all_tickers = sorted(tickers)
    for i, t in enumerate(all_tickers):
        d = load_ticker(t)
        if len(d) < 260:
            continue
        raw_start[t] = d["date"].min()
        raw_end[t] = d["date"].max()
        try:
            m = ticker_features(d)
        except Exception:
            continue
        if m.empty:
            continue
        m["ticker"] = t
        m["source"] = d["source"].iloc[-1]
        rows.append(m)
        used.append(t)
    panel = pd.concat(rows, ignore_index=True)
    # Cross-sectional ranks and excess return against the same-month universe.
    # Group by calendar month (ym), not exact date: a few tickers have a last
    # trading day one day earlier because of a data gap.
    panel["mom_rank"] = panel.groupby("ym")["mom12_1"].rank(pct=True)
    panel["vol_rank"] = panel.groupby("ym")["vol_1y"].rank(pct=True)
    date_mean = panel.groupby("ym")["fwd"].transform("mean")
    panel["fwd_excess"] = panel["fwd"] - date_mean
    meta = {
        "unique_tickers": len(all_tickers),
        "tickers_loaded": len(used),
        "excluded_short": len(all_tickers) - len(used),
        "tickers_end_before_2026": int(sum(v < pd.Timestamp("2026-01-01") for v in raw_end.values())),
        "tickers_start_after_2010": int(sum(v > pd.Timestamp("2010-01-04") for v in raw_start.values())),
        "rows": len(panel),
        "months": panel["ym"].nunique(),
        "first": panel["date"].min(),
        "last": panel["date"].max(),
        "tickers_with_fwd": panel.loc[panel["fwd"].notna(), "ticker"].nunique(),
        "rows_with_fwd": int(panel["fwd"].notna().sum()),
    }
    return panel, meta


def rule_masks(d: pd.DataFrame) -> dict[str, pd.Series]:
    dd = d["dd52"]
    ath = d["dist_ath"]
    p200 = d["px_vs_200"]
    mom = d["mom12_1"]
    rsi = d["rsi14"]
    r1 = d["ret_1m"]
    return {
        "All observations": pd.Series(True, index=d.index),
        "Drawdown >= 10%": dd <= -0.10,
        "Drawdown >= 20%": dd <= -0.20,
        "Drawdown >= 30%": dd <= -0.30,
        "Drawdown 5-15%": (dd <= -0.05) & (dd > -0.15),
        "Drawdown 15-30%": (dd <= -0.15) & (dd > -0.30),
        "Below all-time high >= 20%": ath <= -0.20,
        "Below all-time high >= 30%": ath <= -0.30,
        "At/below 200-day average": p200 <= 0.0,
        "Within 5% of 200-day average": p200.abs() <= 0.05,
        "Above 200-day average": p200 > 0.0,
        "12-1 momentum > 0": mom > 0.0,
        "12-1 momentum top 20%": d["mom_rank"] >= 0.80,
        "12-1 momentum bottom 20%": d["mom_rank"] <= 0.20,
        "RSI(14) < 30": rsi < 30.0,
        "RSI(14) < 40": rsi < 40.0,
        "RSI(14) > 50": rsi > 50.0,
        "1-month return <= -5%": r1 <= -0.05,
        "1-month return <= -10%": r1 <= -0.10,
        "Drawdown >= 20% and above 200-day": (dd <= -0.20) & (p200 > 0.0),
        "Drawdown >= 20% and below 200-day": (dd <= -0.20) & (p200 <= 0.0),
        "Drawdown >= 20% and momentum > 0": (dd <= -0.20) & (mom > 0.0),
        "Drawdown >= 20% and RSI < 40": (dd <= -0.20) & (rsi < 40.0),
        "Drawdown >= 10% and above 200-day": (dd <= -0.10) & (p200 > 0.0),
        "Drawdown >= 10% and momentum > 0": (dd <= -0.10) & (mom > 0.0),
        "Drawdown >= 30% and above 200-day": (dd <= -0.30) & (p200 > 0.0),
        "Drawdown >= 20% and low volatility": (dd <= -0.20) & (d["vol_rank"] <= 0.20),
    }


def _tstat(x: pd.Series) -> float:
    x = x.dropna()
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def summarize(d: pd.DataFrame, mask: pd.Series) -> dict:
    s = d[mask & d["fwd"].notna()].copy()
    if s.empty:
        return {"n": 0}
    # Pooled monthly numbers. These overlap, so the t-stat is only descriptive.
    pooled = {
        "n": int(len(s)),
        "tickers": int(s["ticker"].nunique()),
        "months": int(s["ym"].nunique()),
        "mean_fwd": float(s["fwd"].mean()),
        "mean_fwd_w": float(s["fwd_w"].mean()),
        "median_fwd": float(s["fwd"].median()),
        "mean_excess": float(s["fwd_excess"].mean()),
        "mean_excess_w": float(s["fwd_excess_w"].mean()),
        "median_excess": float(s["fwd_excess"].median()),
        "hit": float((s["fwd"] > 0).mean()),
        "beat": float((s["fwd_excess"] > 0).mean()),
        "std": float(s["fwd"].std()),
    }
    # Non-overlapping yearly cohort: November observations, one per ticker/year.
    cohort = s[s["month"] == COHORT_MONTH]
    yearly = cohort.groupby("year")["fwd_excess"].mean()
    yearly_w = cohort.groupby("year")["fwd_excess_w"].mean()
    pooled["cohort_n"] = int(len(cohort))
    pooled["cohort_years"] = int(len(yearly))
    pooled["cohort_mean_excess"] = float(yearly.mean()) if len(yearly) else float("nan")
    pooled["cohort_mean_excess_w"] = float(yearly_w.mean()) if len(yearly_w) else float("nan")
    pooled["cohort_t"] = _tstat(yearly)
    pooled["cohort_t_w"] = _tstat(yearly_w)
    pooled["cohort_pos_years"] = int((yearly > 0).sum())
    pooled["cohort_year_hit"] = float((yearly > 0).mean()) if len(yearly) else float("nan")
    # Yearly average of all monthly observations, then t across years.
    yearly_all = s.groupby("year")["fwd_excess"].mean()
    pooled["year_mean_excess"] = float(yearly_all.mean()) if len(yearly_all) else float("nan")
    pooled["year_t"] = _tstat(yearly_all)
    pooled["year_pos"] = int((yearly_all > 0).sum())
    pooled["year_count"] = int(len(yearly_all))
    return pooled


def fmt_pct(x: float) -> str:
    return "—" if not np.isfinite(x) else f"{x * 100:+.1f}%"


def fmt_num(x: float, nd: int = 1) -> str:
    return "—" if not np.isfinite(x) else f"{x:.{nd}f}"


def main() -> None:
    print("Loading saved daily and Tiingo price files...")
    panel, meta = build_panel()
    print("PANEL", meta)
    print("Date range:", panel["date"].min().date(), "to", panel["date"].max().date())
    print("Rows with forward return:", int(panel["fwd"].notna().sum()))
    print("Tickers with forward return:", panel.loc[panel["fwd"].notna(), "ticker"].nunique())
    print("Forward return quantiles:")
    print(panel["fwd"].describe(percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).to_string())
    print("Extreme forward returns > 500%:", int((panel["fwd"] > 5.0).sum()),
          " < -95%:", int((panel["fwd"] < -0.95).sum()))

    # Winsorised mean for robustness: cap at 1st/99th percentile of the pooled
    # forward return. Median and hit rate are not affected. This matters here:
    # a few microcap/reverse-split rows have 1-year returns above 1000%.
    lo, hi = panel["fwd"].quantile([0.01, 0.99])
    panel["fwd_w"] = panel["fwd"].clip(lo, hi)
    panel["fwd_excess_w"] = panel["fwd_excess"].clip(
        panel["fwd_excess"].quantile(0.01), panel["fwd_excess"].quantile(0.99))

    masks = rule_masks(panel)
    rows = []
    for name, mask in masks.items():
        st = summarize(panel, mask)
        if st.get("n", 0) == 0:
            continue
        rows.append({
            "Rule": name,
            "N": st["n"],
            "Tickers": st["tickers"],
            "Mean fwd": fmt_pct(st["mean_fwd"]),
            "Mean fwd (winsor)": fmt_pct(st["mean_fwd_w"]),
            "Median fwd": fmt_pct(st["median_fwd"]),
            "Mean excess": fmt_pct(st["mean_excess"]),
            "Mean excess (winsor)": fmt_pct(st["mean_excess_w"]),
            "Median excess": fmt_pct(st["median_excess"]),
            "Hit >0": f"{st['hit'] * 100:.1f}%",
            "Beat month mean": f"{st['beat'] * 100:.1f}%",
            "Nov mean excess": fmt_pct(st["cohort_mean_excess"]),
            "Nov mean excess (winsor)": fmt_pct(st["cohort_mean_excess_w"]),
            "Nov t": fmt_num(st["cohort_t"], 2),
            "Nov t (winsor)": fmt_num(st["cohort_t_w"], 2),
            "Nov years +": f"{st['cohort_pos_years']}/{st['cohort_years']}",
            "Year mean excess": fmt_pct(st["year_mean_excess"]),
            "Year t": fmt_num(st["year_t"], 2),
            "Year +": f"{st['year_pos']}/{st['year_count']}",
        })
    out = pd.DataFrame(rows)
    print("\nRULE RESULTS (pooled monthly and November yearly cohort)")
    print(out.to_string(index=False))

    # Robustness: exclude sub-$1 penny stocks. These names carry many of the
    # 500%+ forward returns and reverse-split distortions.
    sub = panel[panel["close"] >= 1.0].copy()
    masks_sub = rule_masks(sub)
    sub_rows = []
    for name, mask in masks_sub.items():
        st = summarize(sub, mask)
        if st.get("n", 0) == 0:
            continue
        sub_rows.append({
            "Rule": name,
            "N": st["n"],
            "Tickers": st["tickers"],
            "Mean fwd": fmt_pct(st["mean_fwd"]),
            "Mean fwd (winsor)": fmt_pct(st["mean_fwd_w"]),
            "Median fwd": fmt_pct(st["median_fwd"]),
            "Mean excess": fmt_pct(st["mean_excess"]),
            "Mean excess (winsor)": fmt_pct(st["mean_excess_w"]),
            "Median excess": fmt_pct(st["median_excess"]),
            "Hit >0": f"{st['hit'] * 100:.1f}%",
            "Beat month mean": f"{st['beat'] * 100:.1f}%",
            "Nov mean excess (winsor)": fmt_pct(st["cohort_mean_excess_w"]),
            "Nov t (winsor)": fmt_num(st["cohort_t_w"], 2),
            "Nov years +": f"{st['cohort_pos_years']}/{st['cohort_years']}",
            "Year t": fmt_num(st["year_t"], 2),
            "Year +": f"{st['year_pos']}/{st['year_count']}",
        })
    print("\nPRICE >= $1 ROBUSTNESS (same rules, sub-$1 observations dropped)")
    print(pd.DataFrame(sub_rows).to_string(index=False))

    # Yearly November excess for selected rules.
    selected = [
        "All observations", "Drawdown >= 10%", "Drawdown >= 20%", "Drawdown >= 30%",
        "At/below 200-day average", "Above 200-day average",
        "12-1 momentum > 0", "12-1 momentum top 20%", "12-1 momentum bottom 20%",
        "Drawdown >= 20% and above 200-day", "Drawdown >= 20% and momentum > 0",
        "Drawdown >= 20% and RSI < 40", "Drawdown >= 20% and low volatility",
    ]
    cohort = panel[(panel["month"] == COHORT_MONTH) & panel["fwd"].notna()].copy()
    yearly_rows = []
    for name in selected:
        m = masks[name]
        sub = cohort[m.reindex(cohort.index).fillna(False)]
        if sub.empty:
            continue
        by_year = sub.groupby("year")["fwd_excess"].mean()
        row = {"Rule": name}
        for y in range(2010, 2026):
            row[str(y)] = fmt_pct(by_year.get(y, np.nan))
        yearly_rows.append(row)
    print("\nNOVEMBER YEARLY EXCESS RETURN BY RULE")
    print(pd.DataFrame(yearly_rows).to_string(index=False))

    # Wide-price coverage check.
    if WIDE.exists():
        w = pd.read_parquet(WIDE)
        w["date"] = pd.to_datetime(w["date"])
        g = w.groupby("ticker").agg(rows=("adjClose", "size"), start=("date", "min"), end=("date", "max"))
        print("\nWIDE PRICE FILE")
        print("rows", len(w), "tickers", w["ticker"].nunique(),
              "dates", w["date"].min().date(), "to", w["date"].max().date())
        print("tickers >=252 rows:", int((g["rows"] >= 252).sum()),
              ">=200:", int((g["rows"] >= 200).sum()))
        print("source counts:", w["source"].value_counts().to_dict())
        print("median start:", g["start"].median().date(), "median end:", g["end"].median().date())
        print("Wide file is too short for a 20-year study; it is a recent coverage check only.")

    # Coverage by year.
    print("\nOBSERVATIONS BY YEAR (all months / November)")
    by_year = panel.groupby("year").agg(rows=("ticker", "size"), tickers=("ticker", "nunique"),
                                        fwd=("fwd", lambda s: int(s.notna().sum())))
    cohort_by_year = panel[panel["month"] == COHORT_MONTH].groupby("year").agg(
        cohort_rows=("ticker", "size"), cohort_fwd=("fwd", lambda s: int(s.notna().sum())))
    print(by_year.join(cohort_by_year).to_string())


if __name__ == "__main__":
    main()
