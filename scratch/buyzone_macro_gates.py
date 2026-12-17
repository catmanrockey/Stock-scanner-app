#!/usr/bin/env python3
"""Research-only macro-adjusted margin-of-safety and regime proxy tests.

This script does not change any frozen signal, weight, score, rank, buy-zone
test, report, panel or app file. It reads only saved data:
- data/factors.csv (monthly Fama-French factors and rf)
- data/panel.csv (large-cap 2010-2025 annual panel)
- saved daily and Tiingo price files, via scratch/buyzone_price.py

There are no saved Shiller CAPE, credit-spread, yield-curve, VIX or macro
inflation series in data/ or cache/. The tests below therefore use only
market-state proxies built from data/factors.csv. They are not a test of the
pasted CAPE/credit-spread margin-of-safety add-on.

Run:
    .venv/bin/python scratch/buyzone_macro_gates.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scratch"))

import method_search as ms  # noqa: E402
import custom_backtest as cb  # noqa: E402
import buyzone_panel as bp  # noqa: E402
import buyzone_price as price  # noqa: E402

FACTORS = ROOT / "data" / "factors.csv"
PANEL = ROOT / "data" / "panel.csv"
COHORT_MONTH = 11

# Pre-specified market-state thresholds. All are simple absolute cut-offs.
# The 10-month moving average is a monthly proxy for the 200-day average,
# because no daily market-index file is saved.
STATE_DEFS = [
    ("Market drawdown <= -15%", "mkt_dd", "le", -0.15),
    ("Trailing 12m market return < -10%", "r12", "lt", -0.10),
    ("Realized vol 12m > 20%", "vol12", "gt", 0.20),
    ("Risk-free annualized > 3%", "rf_ann", "gt", 3.0),
    ("Market below 10-month MA (200-day proxy)", "below_ma10", "bool", True),
]

# Part C: pre-specified higher-quality drawdown thresholds.
DRAWDOWN_THRESHOLDS = [
    ("Drawdown >= 30% and above 200-day (base)", 0.30),
    ("Drawdown >= 40% and above 200-day", 0.40),
    ("Drawdown >= 50% and above 200-day", 0.50),
]


def pct(x: float) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x * 100:+.1f}%"


def pct_plain(x: float) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x * 100:.1f}%"


def num(x: float, nd: int = 2) -> str:
    if x is None or not np.isfinite(x):
        return "—"
    return f"{x:.{nd}f}"


def tstat(values: pd.Series) -> float:
    x = pd.to_numeric(values, errors="coerce").dropna()
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def load_factors() -> pd.DataFrame:
    f = pd.read_csv(FACTORS)
    f["yyyymm"] = f["yyyymm"].astype(int).astype(str).str.zfill(6)
    f["date"] = pd.to_datetime(f["yyyymm"], format="%Y%m") + pd.offsets.MonthEnd(0)
    f = f.sort_values("date").reset_index(drop=True)
    f["mkt_total"] = (pd.to_numeric(f["mkt_rf"], errors="coerce")
                      + pd.to_numeric(f["rf"], errors="coerce")) / 100.0
    f = f.dropna(subset=["mkt_total"]).reset_index(drop=True)
    f["index"] = (1.0 + f["mkt_total"]).cumprod()
    f["peak"] = f["index"].cummax()
    f["mkt_dd"] = f["index"] / f["peak"] - 1.0
    f["r12"] = f["index"] / f["index"].shift(12) - 1.0
    f["vol12"] = f["mkt_total"].rolling(12, min_periods=12).std(ddof=1) * math.sqrt(12.0)
    f["rf_ann"] = pd.to_numeric(f["rf"], errors="coerce") * 12.0
    f["ma10"] = f["index"].rolling(10, min_periods=10).mean()
    f["below_ma10"] = f["index"] < f["ma10"]
    return f


def state_value(row: pd.Series, col: str, op: str, cut) -> bool:
    v = row.get(col)
    if col == "below_ma10":
        return bool(v) if pd.notna(v) else False
    if pd.isna(v):
        return False
    if op == "le":
        return bool(v <= cut)
    if op == "lt":
        return bool(v < cut)
    if op == "gt":
        return bool(v > cut)
    return False


def june_state_table(f: pd.DataFrame, y0: int, y1: int) -> pd.DataFrame:
    out = f[(f["date"].dt.month == 6) & (f["date"].dt.year >= y0) & (f["date"].dt.year <= y1)]
    rows = []
    for _, r in out.iterrows():
        row = {"year": int(r["date"].year)}
        for label, col, op, cut in STATE_DEFS:
            row[label] = state_value(r, col, op, cut)
        for c in ("mkt_dd", "r12", "vol12", "rf_ann", "below_ma10"):
            row[c] = r[c]
        rows.append(row)
    return pd.DataFrame(rows)


def november_state_table(f: pd.DataFrame, y0: int, y1: int) -> pd.DataFrame:
    out = f[(f["date"].dt.month == COHORT_MONTH)
            & (f["date"].dt.year >= y0) & (f["date"].dt.year <= y1)]
    rows = []
    for _, r in out.iterrows():
        row = {"year": int(r["date"].year)}
        for label, col, op, cut in STATE_DEFS:
            row[label] = state_value(r, col, op, cut)
        for c in ("mkt_dd", "r12", "vol12", "rf_ann", "below_ma10"):
            row[c] = r[c]
        rows.append(row)
    return pd.DataFrame(rows)


def period_returns(f: pd.DataFrame, y0: int, y1: int) -> pd.DataFrame:
    """July y to June y+1 total returns for the market and cash (T-bill rf)."""
    rows = []
    for y in range(y0, y1 + 1):
        g = f[((f["date"].dt.year == y) & (f["date"].dt.month >= 7))
              | ((f["date"].dt.year == y + 1) & (f["date"].dt.month <= 6))]
        if len(g) != 12:
            continue
        mkt = float(np.prod(1.0 + g["mkt_total"].to_numpy()) - 1.0)
        cash = float(np.prod(1.0 + (pd.to_numeric(g["rf"], errors="coerce") / 100.0).to_numpy()) - 1.0)
        rows.append({"year": y, "market_ret": mkt, "cash_ret": cash})
    return pd.DataFrame(rows)


def frozen_annual_returns() -> tuple[pd.DataFrame, dict]:
    d = ms.load(PANEL)
    score = cb.score(d, cb.FROZEN, rank_by_year=True)
    res = bp.run_condition(d, score)
    rows = pd.DataFrame(res["rows"])
    keep = ["year", "basket_pct", "net_pct", "member_pct", "all_member_pct",
            "spread_pts", "holdings", "eligible_n", "turnover_pct"]
    return rows[keep].copy(), res["summary"]


def table(df: pd.DataFrame) -> str:
    return df.to_string(index=False) if len(df) else "(empty)"


def group_summary(g: pd.DataFrame, label: str) -> dict:
    return {
        "State": label,
        "Years": int(len(g)),
        "Frozen mean": pct(g["frozen_net"].mean()),
        "Frozen worst": pct(g["frozen_net"].min()) if len(g) else "—",
        "Frozen worst year": int(g.loc[g["frozen_net"].idxmin(), "year"]) if len(g) else "—",
        "Member mean": pct(g["member_ret"].mean()),
        "Spread mean": pct(g["spread"].mean()),
        "Market mean": pct(g["market_ret"].mean()),
        "Market worst": pct(g["market_ret"].min()) if len(g) else "—",
        "Market negative years": int((g["market_ret"] < 0).sum()),
    }


def macro_state_returns(f: pd.DataFrame, frozen: pd.DataFrame) -> tuple[pd.DataFrame, list[dict], list[dict]]:
    states = june_state_table(f, int(frozen["year"].min()), int(frozen["year"].max()))
    mkt = period_returns(f, int(frozen["year"].min()), int(frozen["year"].max()))
    years = frozen.merge(states, on="year", how="left").merge(mkt, on="year", how="left")
    years["frozen_net"] = years["net_pct"] / 100.0
    years["member_ret"] = years["member_pct"] / 100.0
    years["spread"] = years["spread_pts"] / 100.0
    rows = []
    high_years = []
    for label, _, _, _ in STATE_DEFS:
        flag = years[label].fillna(False).astype(bool)
        high = years[flag]
        normal = years[~flag]
        if len(high):
            high_years.append({
                "State": label,
                "High years": ", ".join(str(int(y)) for y in high["year"]),
                "Count": int(len(high)),
            })
        rows.append({"Macro state": label, **group_summary(high, "High")})
        rows.append({"Macro state": label, **group_summary(normal, "Normal/rest")})
    return years, rows, high_years


def market_factor_state_returns(f: pd.DataFrame, y0: int, y1: int) -> list[dict]:
    states = june_state_table(f, y0, y1)
    mkt = period_returns(f, y0, y1)
    d = states.merge(mkt, on="year", how="left")
    rows = []
    for label, _, _, _ in STATE_DEFS:
        flag = d[label].fillna(False).astype(bool)
        for name, g in (("High", d[flag]), ("Normal/rest", d[~flag])):
            rows.append({
                "State": label,
                "Group": name,
                "Years": int(len(g)),
                "Market mean": pct(g["market_ret"].mean()),
                "Market median": pct(g["market_ret"].median()),
                "Market worst": pct(g["market_ret"].min()) if len(g) else "—",
                "Market negative years": int((g["market_ret"] < 0).sum()),
            })
    return rows


def overlay_stats(base: pd.Series, cash: pd.Series, trigger: pd.Series,
                  weight: float, years: pd.Series) -> dict:
    base = base.reset_index(drop=True)
    cash = cash.reset_index(drop=True)
    trigger = trigger.fillna(False).astype(bool).reset_index(drop=True)
    yrs = years.reset_index(drop=True)
    ret = base.where(~trigger, (1.0 - weight) * base + weight * cash)
    comp = float(np.prod(1.0 + ret) - 1.0)
    base_comp = float(np.prod(1.0 + base) - 1.0)
    down = base < 0
    down_cap = (float(ret[down].mean() / base[down].mean())
                if down.any() and base[down].mean() != 0 else float("nan"))
    triggered = yrs[trigger].astype(int).tolist()
    worst_i = int(ret.idxmin()) if len(ret) else None
    return {
        "Compounded": pct(comp),
        "Base compounded": pct(base_comp),
        "Change": pct(comp - base_comp),
        "Mean": pct(ret.mean()),
        "Worst": pct(ret.min()) if len(ret) else "—",
        "Worst year": int(yrs.loc[worst_i]) if worst_i is not None else "—",
        "Down capture": num(down_cap, 2),
        "Triggered years": len(triggered),
        "Trigger years": ", ".join(str(y) for y in triggered) or "—",
        "Avg cash weight": pct_plain(float(trigger.mean() * weight)) if len(trigger) else "—",
    }


def overlay_table(f: pd.DataFrame, frozen: pd.DataFrame, market_years: pd.DataFrame,
                  sample: str, base: pd.Series, cash: pd.Series,
                  state_year: pd.DataFrame, y0: int, y1: int) -> list[dict]:
    rows = []
    state_year = state_year.set_index("year")
    yrs = pd.Series(list(range(y0, y1 + 1)))
    base = base.reset_index(drop=True)
    cash = cash.reset_index(drop=True)
    for label, _, _, _ in STATE_DEFS:
        trigger = pd.Series([bool(state_year[label].get(y, False)) for y in yrs])
        for wname, weight in (("Half cash", 0.5), ("All cash", 1.0)):
            st = overlay_stats(base, cash, trigger, weight, yrs)
            rows.append({"Sample": sample, "Rule": f"{label} -> {wname}", **st})
    hold = overlay_stats(base, cash, pd.Series(False, index=range(len(base))), 0.0, yrs)
    rows.insert(0, {"Sample": sample, "Rule": "Hold (no overlay)", **hold})
    return rows


def cell_stats(df: pd.DataFrame, mask: pd.Series) -> dict:
    s = df[mask.fillna(False).astype(bool)].copy()
    s = s[s["fwd"].notna()]
    if s.empty:
        return {"Obs": 0, "Tickers": 0, "Years": 0, "Mean excess (w)": "—",
                "Median excess": "—", "Positive years": "—", "t (yearly w)": "—"}
    by_year = s.groupby("year")["fwd_excess_w"].mean().dropna()
    return {
        "Obs": int(len(s)),
        "Tickers": int(s["ticker"].nunique()),
        "Years": int(len(by_year)),
        "Mean excess (w)": pct(float(by_year.mean())),
        "Median excess": pct(float(s["fwd_excess"].median())),
        "Positive years": f"{int((by_year > 0).sum())}/{len(by_year)}",
        "t (yearly w)": num(tstat(by_year), 2),
    }


def price_proxy_tests() -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    panel, meta = price.build_panel()
    lo, hi = panel["fwd"].quantile([0.01, 0.99])
    panel["fwd_w"] = panel["fwd"].clip(lo, hi)
    panel["fwd_excess_w"] = panel["fwd_excess"].clip(
        panel["fwd_excess"].quantile(0.01), panel["fwd_excess"].quantile(0.99))
    # Load factors at month-end and map macro states to the price panel.
    f = load_factors()
    f_idx = f.set_index(f["date"].dt.to_period("M"))
    for col in ("mkt_dd", "r12", "vol12", "rf_ann", "below_ma10"):
        panel[col] = panel["ym"].map(f_idx[col])
    sub = panel[panel["close"] >= 1.0].copy()
    nov = panel[(panel["month"] == COHORT_MONTH) & panel["fwd"].notna()].copy()
    nov_sub = sub[(sub["month"] == COHORT_MONTH) & sub["fwd"].notna()].copy()

    # High-risk macro state definitions for November cohort month-ends.
    high_defs = [
        ("Market drawdown <= -15%", lambda x: x["mkt_dd"] <= -0.15),
        ("Realized vol 12m > 20%", lambda x: x["vol12"] > 0.20),
        ("Risk-free annualized > 3%", lambda x: x["rf_ann"] > 3.0),
    ]
    rows = []
    for label, high_fn in high_defs:
        high = high_fn(nov)
        normal = (~high) & nov["mkt_dd"].notna()
        state_info = {"State": label,
                      "High years": ", ".join(str(int(y)) for y in sorted(nov.loc[high, "year"].unique())),
                      "High obs": int(high.sum())}
        for rule_label, thr in DRAWDOWN_THRESHOLDS:
            rule = (nov["dd52"] <= -thr) & (nov["px_vs_200"] > 0.0)
            for group, gmask in (("High", high), ("Normal/rest", normal)):
                rows.append({"Macro state": label, "Drawdown rule": rule_label,
                             "Group": group, **cell_stats(nov, rule & gmask)})
        # Sub-$1 robustness uses the same rules on the sub-$1-filtered November panel.
        high_s = high_fn(nov_sub)
        normal_s = (~high_s) & nov_sub["mkt_dd"].notna()
        for rule_label, thr in DRAWDOWN_THRESHOLDS:
            rule_s = (nov_sub["dd52"] <= -thr) & (nov_sub["px_vs_200"] > 0.0)
            for group, gmask in (("High", high_s), ("Normal/rest", normal_s)):
                rows.append({"Macro state": label, "Drawdown rule": rule_label,
                             "Group": f"{group} (close >= $1)", **cell_stats(nov_sub, rule_s & gmask)})
    return panel, meta, pd.DataFrame(rows)


def main() -> None:
    print("=== SAVED MACRO SERIES INVENTORY ===")
    candidates = []
    for base in (ROOT / "data", ROOT / "cache"):
        for p in sorted(base.iterdir()):
            if not p.is_file():
                continue
            name = p.name.lower()
            if any(k in name for k in ("macro", "cape", "shiller", "vix", "credit",
                                       "spread", "curve", "treasury", "fred", "yield")):
                candidates.append(str(p.relative_to(ROOT)))
    print("Name matches in data/ and cache/:")
    for c in candidates:
        print(" ", c)
    print("Note: cache/wiki_FRED.csv and cache/wiki_RATE.csv are stock-price files for")
    print("tickers FRED and RATE, not macro series (the name filter above lists only FRED;")
    print("RATE was checked manually). No saved CAPE, credit-spread,")
    print("yield-curve, VIX, inflation or daily market-index series were found.")
    print("Only data/factors.csv supplies market states (monthly factors and rf).")

    f = load_factors()
    print("\nFactors valid from", f["date"].min().date(), "to", f["date"].max().date(),
          "rows", len(f))

    frozen, fsum = frozen_annual_returns()
    print("\nFrozen mix baseline summary:", {
        "years": int(fsum.get("years", 0)),
        "mean_spread": fsum.get("mean_spread"),
        "compounded_spread": fsum.get("compounded_spread"),
        "worst_year": fsum.get("worst_year"),
        "worst_year_net": fsum.get("worst_year_net"),
        "p": fsum.get("p"),
    })

    # A. Frozen-mix and market returns by macro state, 2010-2025.
    years, state_rows, high_year_rows = macro_state_returns(f, frozen)
    print("\n=== A1. FROZEN MIX AND MARKET RETURNS BY JUNE-END MACRO STATE (2010-2025) ===")
    print(table(pd.DataFrame(state_rows)))
    print("\nHigh-state years:")
    print(table(pd.DataFrame(high_year_rows)))
    print("\nYear-by-year panel (frozen net includes 10 bp/side cost):")
    show_cols = ["year", "frozen_net", "member_ret", "spread", "market_ret",
                 "mkt_dd", "r12", "vol12", "rf_ann"]
    yshow = years[show_cols].copy()
    for c in ("frozen_net", "member_ret", "spread", "market_ret", "mkt_dd", "r12", "vol12"):
        yshow[c] = yshow[c].map(pct)
    yshow["rf_ann"] = yshow["rf_ann"].map(lambda x: f"{x:.2f}%")
    print(table(yshow))

    # Market factor returns by state over 2000-2025 and 2010-2025.
    print("\n=== A2. MARKET FACTOR TOTAL RETURN BY JUNE-END MACRO STATE ===")
    print("-- 2000-2025 (July-June holding periods) --")
    print(table(pd.DataFrame(market_factor_state_returns(f, 2000, 2025))))
    print("-- 2010-2025 (same years as the panel) --")
    print(table(pd.DataFrame(market_factor_state_returns(f, 2010, 2025))))

    # B. Cash/timing overlays on frozen-mix annual returns and market returns.
    june_panel = june_state_table(f, 2010, 2025)
    mkt_returns = period_returns(f, 2010, 2025)
    panel_base = years.set_index("year")["frozen_net"]
    panel_cash = mkt_returns.set_index("year")["cash_ret"]
    overlay_rows = []
    overlay_rows += overlay_table(f, frozen, mkt_returns, "Frozen 2010-2025",
                                  panel_base, panel_cash, june_panel, 2010, 2025)
    for y0, y1 in ((2000, 2025), (2010, 2025)):
        st = june_state_table(f, y0, y1)
        mr = period_returns(f, y0, y1).set_index("year")
        base = mr["market_ret"]
        cash = mr["cash_ret"]
        overlay_rows += overlay_table(f, frozen, mr, f"Market factor {y0}-{y1}",
                                      base, cash, st, y0, y1)
    print("\n=== B. CASH/TIMING OVERLAYS (TRIGGER AT PRIOR JUNE-END STATE) ===")
    print("Cash return is the compounded T-bill rf over the next July-June period.")
    print(table(pd.DataFrame(overlay_rows)))

    # C. Price-panel deep-drawdown recovery rules by macro state, November cohorts.
    print("\n=== C. PRICE-PANEL DEEP-DRAWDOWN RECOVERY BY MACRO STATE (NOVEMBER COHORTS) ===")
    panel, meta, price_tbl = price_proxy_tests()
    print("Price panel meta:", {k: (str(v) if not isinstance(v, (int, float)) else v) for k, v in meta.items()})
    print("Price panel dates:", str(panel["date"].min().date()), "to", str(panel["date"].max().date()),
          "rows", len(panel))
    nov = panel[(panel["month"] == COHORT_MONTH) & panel["fwd"].notna()]
    print("November rows with fwd:", len(nov), "tickers", nov["ticker"].nunique(),
          "years", nov["year"].nunique())
    print("\nNovember macro states used for Part C (from month-end factors):")
    nov_states = november_state_table(f, 2010, 2025)
    print(table(nov_states[["year", "mkt_dd", "vol12", "rf_ann", "Market drawdown <= -15%",
                            "Realized vol 12m > 20%", "Risk-free annualized > 3%"]].rename(columns={
        "Market drawdown <= -15%": "dd<=-15", "Realized vol 12m > 20%": "vol>20",
        "Risk-free annualized > 3%": "rf>3"})))
    print("\nNovember cohort results. Mean excess (w) is the average of yearly")
    print("winsorised excess means; median is pooled raw excess; t is on yearly")
    print("winsorised means (not independent across stocks).")
    print(table(price_tbl))
    return panel, meta, price_tbl, overlay_rows, state_rows


if __name__ == "__main__":
    main()
