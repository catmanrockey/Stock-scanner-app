#!/usr/bin/env python3
"""Market-regime study for the refined buy-zone research.

Research only. Reads saved Fama-French factors and saved daily/Tiingo prices.
Does not change frozen files, panels, reports or the app.

Run:
    .venv/bin/python scratch/buyzone_regimes.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scratch"))
import buyzone_price as bp  # noqa: E402

FACTORS = ROOT / "data" / "factors.csv"

PERIODS = [
    ("2000-2002", "Dot-com bust", 2000, 2002),
    ("2003-2007", "Recovery and bull", 2003, 2007),
    ("2008-2009", "Global financial crisis", 2008, 2009),
    ("2010-2014", "Post-GFC recovery", 2010, 2014),
    ("2015-2019", "Expansion, two corrections", 2015, 2019),
    ("2020", "COVID crash and recovery", 2020, 2020),
    ("2021", "Post-COVID bull", 2021, 2021),
    ("2022", "Inflation bear", 2022, 2022),
    ("2023-2025", "AI/recovery bull", 2023, 2025),
]

RULES = [
    "All observations",
    "Drawdown >= 20%",
    "Drawdown >= 30%",
    "Drawdown >= 20% and above 200-day",
    "Drawdown >= 30% and above 200-day",
    "Drawdown >= 20% and momentum > 0",
    "Drawdown >= 20% and RSI < 40",
    "At/below 200-day average",
    "Above 200-day average",
    "12-1 momentum > 0",
    "12-1 momentum top 20%",
]


def pct(x: float) -> str:
    return "—" if x is None or not np.isfinite(x) else f"{x * 100:+.1f}%"


def load_factors() -> pd.DataFrame:
    f = pd.read_csv(FACTORS)
    f["date"] = pd.to_datetime(f["yyyymm"].astype(str), format="%Y%m") + pd.offsets.MonthEnd(0)
    f = f[(f["date"] >= "1999-12-31") & (f["date"] <= "2025-12-31")].copy()
    f["ym"] = pd.PeriodIndex(f["date"], freq="M")
    f["mkt_total"] = (f["mkt_rf"] + f["rf"]) / 100.0
    f["index"] = (1.0 + f["mkt_total"]).cumprod()
    f["peak"] = f["index"].cummax()
    f["mkt_dd"] = f["index"] / f["peak"] - 1.0
    return f.reset_index(drop=True)


def drawdown_episodes(f: pd.DataFrame, threshold: float = 0.10) -> list[dict]:
    """Peak-to-trough-to-recovery episodes from the monthly market index."""
    out = []
    in_ep = False
    peak_val = 0.0
    peak_date = None
    trough_val = 0.0
    trough_date = None
    for _, r in f.iterrows():
        idx = float(r["index"])
        dt = r["date"]
        if not in_ep:
            if idx >= peak_val:
                peak_val, peak_date = idx, dt
            dd = idx / peak_val - 1.0 if peak_val > 0 else 0.0
            if dd <= -threshold:
                in_ep = True
                trough_val, trough_date = idx, dt
        else:
            if idx < trough_val:
                trough_val, trough_date = idx, dt
            if idx >= peak_val:
                out.append({
                    "peak": peak_date, "trough": trough_date, "recovery": dt,
                    "drawdown": trough_val / peak_val - 1.0,
                    "months_to_trough": (trough_date.year - peak_date.year) * 12
                    + (trough_date.month - peak_date.month),
                    "months_to_recover": (dt.year - trough_date.year) * 12
                    + (dt.month - trough_date.month),
                })
                in_ep = False
                peak_val, peak_date = idx, dt
    if in_ep:
        out.append({
            "peak": peak_date, "trough": trough_date, "recovery": None,
            "drawdown": trough_val / peak_val - 1.0,
            "months_to_trough": (trough_date.year - peak_date.year) * 12
            + (trough_date.month - peak_date.month),
            "months_to_recover": None,
        })
    return out


def compound(series_pct: pd.Series) -> float:
    return float(np.prod(1.0 + series_pct.astype(float) / 100.0) - 1.0)


def annualized(series_pct: pd.Series) -> float:
    n = len(series_pct)
    if n <= 0:
        return float("nan")
    total = 1.0 + compound(series_pct)
    return float(total ** (12.0 / n) - 1.0) if total > 0 else float("nan")


def period_stats(f: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, name, lo, hi in PERIODS:
        g = f[(f["date"].dt.year >= lo) & (f["date"].dt.year <= hi)]
        if g.empty:
            continue
        local_index = (1.0 + g["mkt_total"]).cumprod()
        local_dd = local_index / local_index.cummax() - 1.0
        trough_pos = local_dd.idxmin()
        peak_val = local_index.loc[:trough_pos].cummax().iloc[-1]
        peak_pos = local_index.loc[:trough_pos][
            local_index.loc[:trough_pos] == peak_val].index[-1]
        row = {
            "Period": code, "Name": name,
            "Months": len(g),
            "Mkt total": compound(g["mkt_total"] * 100.0),
            "Mkt annual": annualized(g["mkt_total"] * 100.0),
            "Local peak": g.loc[peak_pos, "date"].strftime("%Y-%m"),
            "Local trough": g.loc[trough_pos, "date"].strftime("%Y-%m"),
            "Max DD (local)": float(local_dd.min()),
            "Market excess": compound(g["mkt_rf"]),
            "SMB": compound(g["smb"]),
            "HML": compound(g["hml"]),
            "RMW": compound(g["rmw"]),
            "CMA": compound(g["cma"]),
            "UMD": compound(g["umd"]),
        }
        rows.append(row)
    return pd.DataFrame(rows)


def yearly_returns(f: pd.DataFrame) -> pd.DataFrame:
    g = f.groupby(f["date"].dt.year)["mkt_total"].apply(lambda s: compound(s * 100.0))
    g = g[g.index >= 2000]
    return g.rename("Return").reset_index().rename(columns={"date": "Year"})


def mkt_state(dd: float) -> str:
    if pd.isna(dd):
        return "Missing"
    if dd > -0.05:
        return "1 at/near high (>-5%)"
    if dd > -0.15:
        return "2 correction (-5% to -15%)"
    if dd > -0.25:
        return "3 bear (-15% to -25%)"
    return "4 deep bear (<=-25%)"


def price_panel() -> tuple[pd.DataFrame, dict]:
    panel, meta = bp.build_panel()
    lo, hi = panel["fwd"].quantile([0.01, 0.99])
    panel["fwd_w"] = panel["fwd"].clip(lo, hi)
    panel["fwd_excess_w"] = panel["fwd_excess"].clip(
        panel["fwd_excess"].quantile(0.01), panel["fwd_excess"].quantile(0.99))
    masks = bp.rule_masks(panel)
    for name in RULES:
        panel[f"rule::{name}"] = masks[name]
    sub = panel[panel["close"] >= 1.0].copy()
    masks_sub = bp.rule_masks(sub)
    for name in RULES:
        sub[f"rule::{name}"] = masks_sub[name]
    return panel, {"meta": meta, "sub": sub}


def period_code(year: int) -> str:
    for code, _, lo, hi in PERIODS:
        if lo <= year <= hi:
            return code
    return "Other"


def november_table(panel: pd.DataFrame, rules: list[str]) -> pd.DataFrame:
    """Average of yearly November cohort means, by market period."""
    nov = panel[(panel["month"] == bp.COHORT_MONTH) & panel["fwd"].notna()].copy()
    nov["period"] = nov["year"].map(period_code)
    rows = []
    for rule in rules:
        flag = nov[f"rule::{rule}"].fillna(False)
        s = nov[flag].copy()
        for code, name, _, _ in PERIODS:
            g = s[s["period"] == code]
            if g.empty:
                continue
            by_year = g.groupby("year")["fwd_excess_w"].mean()
            rows.append({
                "Rule": rule, "Period": code,
                "Obs": len(g), "Years": int(by_year.size),
                "Mean excess (w)": float(by_year.mean()),
                "Median excess": float(g["fwd_excess"].median()),
                "Positive years": int((by_year > 0).sum()),
            })
    return pd.DataFrame(rows)


def state_table(panel: pd.DataFrame, factors: pd.DataFrame, rules: list[str]) -> pd.DataFrame:
    """November cohort observations grouped by the market drawdown state."""
    dd = factors.set_index("ym")["mkt_dd"]
    nov = panel[(panel["month"] == bp.COHORT_MONTH) & panel["fwd"].notna()].copy()
    nov["mkt_dd"] = nov["ym"].map(dd)
    nov["state"] = nov["mkt_dd"].map(mkt_state)
    rows = []
    for rule in rules:
        s = nov[nov[f"rule::{rule}"].fillna(False)]
        for state, g in s.groupby("state"):
            if g.empty:
                continue
            rows.append({
                "Rule": rule, "Market state": state,
                "Obs": len(g), "Tickers": int(g["ticker"].nunique()),
                "Mean excess (w)": float(g["fwd_excess_w"].mean()),
                "Median excess": float(g["fwd_excess"].median()),
                "Beat month mean": float((g["fwd_excess"] > 0).mean()),
                "Positive fwd": float((g["fwd"] > 0).mean()),
            })
    return pd.DataFrame(rows)


def print_table(df: pd.DataFrame, pct_cols: list[str] | None = None, digits: int = 1) -> None:
    if df.empty:
        print("(empty)")
        return
    pct_cols = pct_cols or []
    out = df.copy()
    for c in out.columns:
        if c in pct_cols:
            out[c] = out[c].map(lambda x: pct(float(x)))
        elif pd.api.types.is_float_dtype(out[c]):
            out[c] = out[c].map(lambda x: f"{x:.{digits}f}")
    print(out.to_string(index=False))


def main() -> None:
    f = load_factors()
    print("=== FACTORS DATA ===")
    print("rows", len(f), "from", f["date"].min().date(), "to", f["date"].max().date())
    print("missing mkt_total", int(f["mkt_total"].isna().sum()))

    print("\n=== MARKET DRAWDOWNS (monthly Fama-French market total return) ===")
    for thr in (0.10, 0.15):
        print(f"-- episodes >= {int(thr * 100)}% --")
        eps = drawdown_episodes(f, thr)
        rows = []
        for i, e in enumerate(eps, 1):
            rows.append({
                "#": i,
                "Peak": e["peak"].strftime("%Y-%m"),
                "Trough": e["trough"].strftime("%Y-%m"),
                "Recovery": e["recovery"].strftime("%Y-%m") if e["recovery"] is not None else "not by 2025-12",
                "Drawdown": e["drawdown"],
                "Months to trough": e["months_to_trough"],
                "Months to recover": e["months_to_recover"],
            })
        print_table(pd.DataFrame(rows), ["Drawdown"])

    print("\n=== ANNUAL MARKET TOTAL RETURNS 2000-2025 ===")
    yr = yearly_returns(f)
    yr["Return"] = yr["Return"].map(lambda x: pct(x))
    print(yr.to_string(index=False))

    print("\n=== PERIOD RETURNS AND FACTORS ===")
    ps = period_stats(f)
    pct_cols = ["Mkt total", "Mkt annual", "Max DD (local)", "Market excess", "SMB", "HML", "RMW", "CMA", "UMD"]
    print_table(ps, pct_cols)

    print("\n=== PRICE HISTORY PANEL ===")
    panel, extra = price_panel()
    print("meta", extra["meta"])
    print("sub-$1 rows dropped", len(panel) - len(extra["sub"]))

    print("\n=== RULE PERFORMANCE BY PERIOD (November cohort, winsorised excess) ===")
    tab = november_table(panel, RULES)
    for rule in RULES:
        g = tab[tab["Rule"] == rule]
        if g.empty:
            continue
        g = g.drop(columns=["Rule"])
        print(f"\n-- {rule} --")
        print_table(g, ["Mean excess (w)", "Median excess"])

    print("\n=== RULE PERFORMANCE BY MARKET DRAWDOWN STATE (November cohort) ===")
    st = state_table(panel, f, RULES)
    for rule in RULES:
        g = st[st["Rule"] == rule]
        if g.empty:
            continue
        g = g.drop(columns=["Rule"])
        print(f"\n-- {rule} --")
        print_table(g, ["Mean excess (w)", "Median excess", "Beat month mean", "Positive fwd"])

    print("\n=== SUB-$1 ROBUSTNESS: KEY RULES BY PERIOD ===")
    key_rules = [
        "All observations",
        "Drawdown >= 20%",
        "Drawdown >= 30% and above 200-day",
        "Drawdown >= 20% and above 200-day",
        "Drawdown >= 20% and momentum > 0",
        "At/below 200-day average",
        "12-1 momentum > 0",
    ]
    sub = extra["sub"]
    # Recompute November table on sub-$1 filtered panel.
    sub_tab = november_table(sub, key_rules)
    for rule in key_rules:
        g = sub_tab[sub_tab["Rule"] == rule]
        if g.empty:
            continue
        g = g.drop(columns=["Rule"])
        print(f"\n-- {rule} --")
        print_table(g, ["Mean excess (w)", "Median excess"])


if __name__ == "__main__":
    main()
