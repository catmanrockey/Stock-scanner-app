#!/usr/bin/env python3
"""Proxy backtest of the candidate refined buy zone on the saved panels.

Research only. It does not change the frozen signals, weights, scores, ranks,
buy-zone tests, reports, panels or the app.

The saved panels have no fair value, safe buy, analyst target, quality score or
buy-zone status. This script therefore tests proxies for the candidate gates:
- quality composite above the yearly median;
- value composite above the yearly median (margin-of-safety proxy);
- trend / falling-knife filter from saved daily prices;
- historical-ceiling proxy from distance to the all-time high;
- combinations of those gates.

The baseline is the frozen mix: book/market + gross profit/assets + accruals +
Ohlson O, equal weight, top fifth, held one year, 10 bp a side, 8-name floor,
yearly cross-sectional ranks, matching reports/buyzone_research/panel_analysis.md.

Run:
    .venv/bin/python scratch/buyzone_formula_backtest.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
sys.path.insert(0, str(ROOT / "tools"))

import method_search as ms  # noqa: E402
import signals as sg  # noqa: E402
from custom_backtest import summarise  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
FRAC = 0.20
COST_BPS = 10.0
MIN_HOLDINGS = 8
HALF = 2017

QUALITY = ["gross profit/assets", "accruals", "Ohlson O", "Piotroski", "ROIC"]
VALUE = ["book/market", "earnings yield", "free cash flow/assets", "shareholder yield"]


def _read_price_file(path: Path) -> pd.DataFrame:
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
    return out.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)


def load_ticker(ticker: str) -> pd.DataFrame:
    daily_path = CACHE / f"daily_{ticker}.csv"
    tiingo_path = CACHE / f"tiingo2_{ticker}.csv"
    daily = _read_price_file(daily_path) if daily_path.exists() else pd.DataFrame()
    tiingo = _read_price_file(tiingo_path) if tiingo_path.exists() else pd.DataFrame()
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


def add_features(d: pd.DataFrame) -> pd.DataFrame:
    d = d.sort_values("date").reset_index(drop=True)
    close = d["close"].astype(float)
    ret = close.pct_change()
    d["high_252"] = close.rolling(252, min_periods=200).max()
    d["dma200"] = close.rolling(200, min_periods=150).mean()
    d["ath"] = close.cummax()
    d["vol_1y"] = ret.rolling(252, min_periods=150).std() * math.sqrt(252.0)
    d["mom12_1"] = close.shift(21) / close.shift(252) - 1.0
    d["dd52"] = close / d["high_252"] - 1.0
    d["dist_ath"] = close / d["ath"] - 1.0
    d["px_vs_200"] = close / d["dma200"] - 1.0
    return d


def feature_at(d: pd.DataFrame, target: pd.Timestamp) -> dict | None:
    """Feature row at the last trading day on or before the panel date."""
    sub = d[d["date"] <= target]
    if sub.empty:
        return None
    last = sub.iloc[-1]
    if (target - last["date"]).days > 14:
        return None
    return {
        "date": target,
        "price_feat": float(last["close"]),
        "dd52": float(last["dd52"]) if pd.notna(last["dd52"]) else np.nan,
        "dist_ath": float(last["dist_ath"]) if pd.notna(last["dist_ath"]) else np.nan,
        "px_vs_200": float(last["px_vs_200"]) if pd.notna(last["px_vs_200"]) else np.nan,
        "mom12_1_price": float(last["mom12_1"]) if pd.notna(last["mom12_1"]) else np.nan,
        "vol_1y": float(last["vol_1y"]) if pd.notna(last["vol_1y"]) else np.nan,
        "high_252": float(last["high_252"]) if pd.notna(last["high_252"]) else np.nan,
        "dma200": float(last["dma200"]) if pd.notna(last["dma200"]) else np.nan,
        "ath": float(last["ath"]) if pd.notna(last["ath"]) else np.nan,
    }


def build_features(panels: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One price-feature row for each ticker and panel date in any universe."""
    all_rows = pd.concat([d[["ticker", "date"]] for d in panels.values()], ignore_index=True)
    all_rows["date"] = pd.to_datetime(all_rows["date"])
    all_rows = all_rows.drop_duplicates(["ticker", "date"])
    by_ticker = {t: g["date"].sort_values().tolist() for t, g in all_rows.groupby("ticker")}
    out = []
    for i, (ticker, dates) in enumerate(by_ticker.items(), 1):
        d = load_ticker(str(ticker))
        if d.empty:
            continue
        d = add_features(d)
        for dt in dates:
            f = feature_at(d, pd.Timestamp(dt))
            if f is None:
                continue
            f["ticker"] = ticker
            out.append(f)
        if i % 200 == 0:
            print(f"  price features: {i}/{len(by_ticker)} tickers", flush=True)
    return pd.DataFrame(out)


def rank_signal(d: pd.DataFrame, name: str) -> pd.Series:
    col, higher = sg.SIGNALS[name]
    s = pd.to_numeric(d[col], errors="coerce")
    r = s.groupby(d["year"]).rank(pct=True)
    if not higher:
        r = 1.0 - r
    return r


def composite(d: pd.DataFrame, names: list[str]) -> pd.Series:
    parts = [rank_signal(d, n) for n in names]
    table = pd.concat(parts, axis=1)
    return table.mean(axis=1).where(table.notna().all(axis=1))


def frozen_score(d: pd.DataFrame) -> pd.Series:
    parts, total = [], 0.0
    for name, weight in sg.FROZEN_MIX.items():
        r = rank_signal(d, name)
        parts.append(r * float(weight))
        total += float(weight)
    table = pd.concat(parts, axis=1)
    return (table.sum(axis=1) / total).where(table.notna().all(axis=1))


def add_scores(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["frozen_score"] = frozen_score(d)
    d["quality"] = composite(d, QUALITY)
    d["value"] = composite(d, VALUE)
    return d


def _row_summary(rows: list[dict], skipped: int, all_member: list[float]) -> dict:
    if not rows:
        return {"years": 0, "skipped": skipped}
    s = summarise(rows, skipped) or {"years": 0}
    # Spread against all panel members in the same year, for context.
    net = np.array([r["basket_pct"] / 100.0 for r in rows], dtype=float)
    allm = np.array(all_member, dtype=float)
    if len(allm) == len(net) and len(allm):
        comp = (np.prod(1 + net) ** (1 / len(net)) - 1
                - (np.prod(1 + allm) ** (1 / len(allm)) - 1)) * 100
        s["mean_all_spread"] = round(float(np.mean(net - allm)) * 100, 2)
        s["comp_all_spread"] = round(float(comp), 2)
    else:
        s["mean_all_spread"] = float("nan")
        s["comp_all_spread"] = float("nan")
    s["avg_holdings"] = round(float(np.mean([r["holdings"] for r in rows])), 1)
    # Average basket return in years when the eligible average fell.
    down = [(r["basket_pct"], r["member_pct"]) for r in rows if r["member_pct"] < 0]
    if down:
        b = np.mean([x[0] for x in down]) / 100.0
        m = np.mean([x[1] for x in down]) / 100.0
        s["down_cap"] = round(float(b / m), 2) if m != 0 else float("nan")
    else:
        s["down_cap"] = float("nan")
    return s


def run_condition(d: pd.DataFrame, gate: pd.Series | None = None) -> dict:
    tmp = d.copy()
    if gate is not None:
        tmp = tmp[gate.reindex(tmp.index).fillna(False)]
    tmp = tmp[tmp["frozen_score"].notna()].copy()
    rows, skipped, prev = [], 0, set()
    all_member = []
    for year in sorted(tmp["year"].unique()):
        g = tmp[tmp["year"] == year]
        if len(g) < MIN_HOLDINGS:
            skipped += 1
            continue
        k = max(2, int(len(g) * FRAC))
        if k < MIN_HOLDINGS:
            skipped += 1
            continue
        pick = g.nlargest(k, "frozen_score")
        held = set(pick["ticker"].astype(str))
        turnover = 1.0 if not prev else 1.0 - len(held & prev) / max(len(held), 1)
        prev = held
        basket = float(pick["fwd"].mean())
        member = float(g["fwd"].mean())
        all_member.append(float(d[d["year"] == year]["fwd"].mean()))
        cost = turnover * 2 * COST_BPS / 10000.0
        rows.append({
            "year": int(year),
            "basket_pct": basket * 100,
            "cost_pts": cost * 100,
            "net_pct": (basket - cost) * 100,
            "member_pct": member * 100,
            "spread_pts": (basket - cost - member) * 100,
            "holdings": int(len(pick)),
            "turnover_pct": turnover * 100,
            "beaten": bool(basket - cost > member),
        })
    out = _row_summary(rows, skipped, all_member)
    out["eligible_avg"] = round(float(tmp.groupby("year").size().mean()), 1) if len(tmp) else 0.0
    out["eligible_rows"] = int(len(tmp))
    out["eligible_years"] = int(tmp["year"].nunique()) if len(tmp) else 0
    out["worst"] = round(float(min(r["net_pct"] for r in rows)), 2) if rows else float("nan")
    out["worst_year"] = int(min(rows, key=lambda r: r["net_pct"])["year"]) if rows else None
    out["rows"] = rows
    return out


def make_gates(d: pd.DataFrame) -> dict[str, pd.Series]:
    def above_median(s: pd.Series) -> pd.Series:
        med = s.groupby(d["year"]).transform("median")
        return s.notna() & (s >= med)

    q = above_median(d["quality"])
    v = above_median(d["value"])
    # Price-based gates. A missing price feature fails the gate, not passes it.
    px_ok = d["px_vs_200"].notna() & d["mom12_1_price"].notna()
    not_falling = px_ok & ~((d["px_vs_200"] < -0.30) & (d["mom12_1_price"] < -0.20))
    above_200 = px_ok & (d["px_vs_200"] > 0)
    dd_ok = d["dd52"].notna()
    # Historical-ceiling proxy: price at least 10% below its all-time high.
    below_ath10 = dd_ok & d["dist_ath"].notna() & (d["dist_ath"] <= -0.10)
    deep_below_ath = dd_ok & d["dist_ath"].notna() & (d["dist_ath"] <= -0.30)
    # The price-history study's best candidate: deep drawdown and back above 200-DMA.
    recovery = dd_ok & (d["dd52"] <= -0.20) & (d["px_vs_200"] > 0)
    return {
        "Frozen mix baseline": pd.Series(True, index=d.index),
        "Frozen + quality > median": q,
        "Frozen + value > median": v,
        "Frozen + not falling knife": not_falling,
        "Frozen + above 200-DMA": above_200,
        "Frozen + not falling knife + value > median": not_falling & v,
        "Frozen + not falling knife + quality > median": not_falling & q,
        "Frozen + above 200-DMA + quality > median": above_200 & q,
        "Frozen + below ATH by >=10%": below_ath10,
        "Frozen + below ATH by >=30%": deep_below_ath,
        "Frozen + deep drawdown recovery": recovery,
        "Frozen + quality > median + value > median": q & v,
        "Frozen + quality > median + not falling knife + below ATH >=10%": q & not_falling & below_ath10,
    }


def fmt(st: dict) -> dict:
    if not st.get("years"):
        return {"Yrs": 0, "Hold": "—", "Mean": "—", "Comp": "—", "Hit": "—",
                "Worst": "—", "DownCap": "—", "1st/2nd": "—", "p": "—"}
    return {
        "Yrs": st["years"],
        "Hold": st.get("avg_holdings", "—"),
        "Mean": f"{st['mean_spread']:+.2f}" if np.isfinite(st.get("mean_spread", np.nan)) else "—",
        "MeanAll": f"{st['mean_all_spread']:+.2f}" if np.isfinite(st.get("mean_all_spread", np.nan)) else "—",
        "Comp": f"{st['compounded_spread']:+.2f}" if np.isfinite(st.get("compounded_spread", np.nan)) else "—",
        "Hit%": f"{st['beat'] / st['years'] * 100:.1f}",
        "Worst": f"{st['worst']:+.2f}" if np.isfinite(st.get("worst", np.nan)) else "—",
        "WorstYr": st.get("worst_year", "—"),
        "DownCap": f"{st['down_cap']:.2f}" if np.isfinite(st.get("down_cap", np.nan)) else "—",
        "1st/2nd": f"{st['first_half']:+.2f}/{st['second_half']:+.2f}" if np.isfinite(st.get("first_half", np.nan)) else "—",
        "p": f"{st['p']:.3f}" if np.isfinite(st.get("p", np.nan)) else "—",
        "Elig": st.get("eligible_avg", 0),
    }


def main() -> None:
    print("Loading panels and building price features...", flush=True)
    panels = {}
    for name, path in PANELS.items():
        d = ms.load(path)
        d["date"] = pd.to_datetime(d["date"])
        panels[name] = d
    feats = build_features(panels)
    print("Price feature rows:", len(feats), "tickers:", feats["ticker"].nunique(), flush=True)

    for name, panel in panels.items():
        d = panel.merge(feats, on=["ticker", "date"], how="left")
        d = add_scores(d)
        gates = make_gates(d)
        print(f"\n=== {name.upper()} ===", flush=True)
        print(f"Rows {len(d):,} | tickers {d['ticker'].nunique():,} | years {d['year'].min()}-{d['year'].max()} | "
              f"price-feature rows {int(d['px_vs_200'].notna().sum()):,} | "
              f"tickers with price {d.loc[d['px_vs_200'].notna(), 'ticker'].nunique():,}", flush=True)
        # Full baseline before requiring prices.
        full = run_condition(d)
        print("Full-panel baseline:", fmt(full), flush=True)
        # Common sample: rows with all price features needed by gates.
        common = d[d["px_vs_200"].notna() & d["mom12_1_price"].notna() & d["dd52"].notna() & d["dist_ath"].notna()].copy()
        print(f"Common price sample: rows {len(common):,} | tickers {common['ticker'].nunique():,} | "
              f"years {common['year'].min()}-{common['year'].max()}", flush=True)
        # Recompute gates on common sample so medians are same-sample.
        gates = make_gates(common)
        rows = []
        for label, gate in gates.items():
            st = run_condition(common, gate)
            row = {"Condition": label, **fmt(st)}
            rows.append(row)
        print(pd.DataFrame(rows).to_string(index=False), flush=True)


if __name__ == "__main__":
    main()
