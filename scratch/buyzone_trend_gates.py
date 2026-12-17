#!/usr/bin/env python3
"""Research-only falling-knife / trend gate tests.

This script tests a small, fixed set of trend gates on:
  A. the saved 2010-2025 fundamental panels (large, mid, small), with the
     frozen four-signal mix as the baseline; and
  B. the saved 2010-2025 monthly price panel, using November cohorts.

It does not change any frozen signal, weight, score, rank, buy-zone test,
report, panel or app file.

Run:
    .venv/bin/python scratch/buyzone_trend_gates.py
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

import custom_backtest as cb  # noqa: E402
import method_search as ms  # noqa: E402
import buyzone_panel as panel_mod  # noqa: E402
import buyzone_price as price_mod  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}

# Fixed price-history periods, matching reports/buyzone_research/market_regimes.md
# where the data overlap.
PERIODS = [
    ("2010-2014", 2010, 2014),
    ("2015-2019", 2015, 2019),
    ("2020", 2020, 2020),
    ("2021", 2021, 2021),
    ("2022", 2022, 2022),
    ("2023-2025", 2023, 2025),
]


def _tstat(x: pd.Series) -> float:
    x = pd.to_numeric(x, errors="coerce").dropna()
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def panel_gates(d: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series, str]]:
    """Pre-specified panel gates. Missing required inputs fail closed."""
    mom_ok = d["mom12_1"].notna()
    mom_low = mom_ok & (d["mom12_1"] < -0.20)
    acc_ok = d["accruals"].notna()
    fcf_ok = d["fcf_a"].notna()
    roic_ok = d["roic"].notna()
    ey_ok = d["ey"].notna()
    roa_ok = d["roa"].notna()

    gates = {
        "12-1 momentum < -20% block": (
            mom_ok & ~mom_low, mom_ok,
            "require mom12_1 >= -20%; missing momentum fails",
        ),
        "Momentum < -20% AND accruals > 10% block": (
            mom_ok & acc_ok & ~(mom_low & (d["accruals"] > 0.10)), mom_ok & acc_ok,
            "block only the combined condition; missing either input fails",
        ),
        "Momentum < -20% AND negative FCF/assets block": (
            mom_ok & fcf_ok & ~(mom_low & (d["fcf_a"] < 0.0)), mom_ok & fcf_ok,
            "block only the combined condition; missing either input fails",
        ),
        "Momentum < -20% AND ROIC <= 0 block": (
            mom_ok & roic_ok & ~(mom_low & (d["roic"] <= 0.0)), mom_ok & roic_ok,
            "block only the combined condition; missing either input fails",
        ),
        "Momentum < -20% AND negative earnings yield block": (
            mom_ok & ey_ok & ~(mom_low & (d["ey"] < 0.0)), mom_ok & ey_ok,
            "ey is in percent; negative ey means negative earnings; missing either fails",
        ),
        "Momentum < -20% AND ROA < 0 block (sensitivity)": (
            mom_ok & roa_ok & ~(mom_low & (d["roa"] < 0.0)), mom_ok & roa_ok,
            "sensitivity using roa < 0 instead of ey < 0; missing either fails",
        ),
    }
    return gates


def all_gate_inputs(d: pd.DataFrame) -> pd.Series:
    return (
        d["mom12_1"].notna()
        & d["accruals"].notna()
        & d["fcf_a"].notna()
        & d["roic"].notna()
        & d["ey"].notna()
    )


def _fmt(x, nd=2) -> str:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    try:
        return f"{float(x):.{nd}f}"
    except Exception:
        return str(x)


def print_panel_table(universe: str, d: pd.DataFrame, score: pd.Series,
                      baseline: dict, same_sample_baseline: dict,
                      gates: dict[str, tuple[pd.Series, pd.Series, str]]) -> None:
    print(f"\n=== PANEL: {universe.upper()} ===", flush=True)
    print(f"Rows {len(d):,} | tickers {d['ticker'].nunique():,} | "
          f"years {int(d['year'].min())}-{int(d['year'].max())} | "
          f"all gate inputs present {all_gate_inputs(d).mean() * 100:.1f}%", flush=True)

    cols = [
        "Condition", "ScoreFill%", "InputFill%", "GatePass%", "Yrs", "AvgElig", "Hold",
        "Mean", "MeanAll", "Comp", "Hit%", "HitAll%", "Worst", "WorstYr",
        "DownCap", "DownCapAll", "1st", "2nd", "t", "p",
    ]
    rows = []

    def add(label: str, res: dict, input_fill_pct, desc: str) -> None:
        s = res.get("summary", {}) or {}
        years = int(s.get("years", 0) or 0)
        score_fill = _fmt(res.get("fill_pct"), 1)
        input_fill = "—" if input_fill_pct is None else f"{float(input_fill_pct):.1f}"
        if years == 0:
            rows.append({
                "Condition": label, "ScoreFill%": score_fill, "InputFill%": input_fill,
                "GatePass%": f"{res.get('gate_pass_pct', float('nan')):.1f}",
                "Yrs": 0, "AvgElig": f"{s.get('eligible_min', 0)}-{s.get('eligible_max', 0)}",
                "Hold": "—", "Mean": "—", "MeanAll": "—", "Comp": "—",
                "Hit%": "—", "HitAll%": "—", "Worst": "—", "WorstYr": "—",
                "DownCap": "—", "DownCapAll": "—", "1st": "—", "2nd": "—",
                "t": "—", "p": "—", "_desc": desc,
            })
            return
        rows.append({
            "Condition": label,
            "ScoreFill%": score_fill,
            "InputFill%": input_fill,
            "GatePass%": f"{float(res.get('gate_pass_pct', float('nan'))):.1f}",
            "Yrs": years,
            "AvgElig": _fmt(s.get("avg_eligible_n"), 1),
            "Hold": _fmt(s.get("avg_holdings"), 1),
            "Mean": _fmt(s.get("mean_spread")),
            "MeanAll": _fmt(s.get("mean_spread_all")),
            "Comp": _fmt(s.get("compounded_spread")),
            "Hit%": _fmt(s.get("hit_rate"), 1),
            "HitAll%": _fmt(s.get("hit_rate_all"), 1),
            "Worst": _fmt(s.get("worst_year_net")),
            "WorstYr": _fmt(s.get("worst_year")),
            "DownCap": _fmt(s.get("down_capture")),
            "DownCapAll": _fmt(s.get("down_capture_all")),
            "1st": _fmt(s.get("first_half")),
            "2nd": _fmt(s.get("second_half")),
            "t": _fmt(s.get("t")),
            "p": _fmt(s.get("p"), 3),
            "_desc": desc,
        })

    add("Frozen mix baseline (all rows)", baseline, None,
        "bm + gpa + accruals + ohlson, yearly ranks, top fifth, 10 bp/side")
    add("Frozen mix, same gate-input sample", same_sample_baseline,
        float(all_gate_inputs(d).mean() * 100.0),
        "baseline restricted to rows with all gate inputs present")
    for label, (gate, input_ok, desc) in gates.items():
        res = panel_mod.run_condition(d, score, gate)
        add(label, res, float(input_ok.mean() * 100.0), desc)

    out = pd.DataFrame(rows)[cols]
    with pd.option_context("display.max_columns", None, "display.width", 300,
                           "display.max_colwidth", 120):
        print(out.to_string(index=False), flush=True)
    for r in rows:
        print(f"    - {r['Condition']}: {r['_desc']}", flush=True)


def price_rules(d: pd.DataFrame) -> dict[str, pd.Series]:
    """Fixed price-history conditions. Missing features do not pass a filter."""
    mom_ok = d["mom12_1"].notna()
    dd_ok = d["dd52"].notna()
    p200_ok = d["px_vs_200"].notna()
    mom = d["mom12_1"]
    dd = d["dd52"]
    p200 = d["px_vs_200"]
    return {
        "All observations": pd.Series(True, index=d.index),
        "12-1 momentum >= -20% (exclude below -20%)": mom_ok & (mom >= -0.20),
        "Drawdown >= 30% AND above 200-day": dd_ok & p200_ok & (dd <= -0.30) & (p200 > 0.0),
        "Drawdown >= 30% AND above 200-day AND momentum >= -20%":
            mom_ok & dd_ok & p200_ok & (dd <= -0.30) & (p200 > 0.0) & (mom >= -0.20),
        "Not below 70% of 200-day (px_vs_200 > -30%)": p200_ok & (p200 > -0.30),
        "Below 70% of 200-day (knife condition)": p200_ok & (p200 <= -0.30),
        "Not below 70% of 52-week high (dd52 > -30%)": dd_ok & (dd > -0.30),
        "Below 70% of 52-week high (knife condition)": dd_ok & (dd <= -0.30),
    }


def _summ_price(d: pd.DataFrame, mask: pd.Series) -> dict:
    s = d[mask & d["fwd"].notna()].copy()
    if s.empty:
        return {"n": 0}
    nov = s[(s["month"] == price_mod.COHORT_MONTH) & s["fwd"].notna()]
    by_year = nov.groupby("year")["fwd_excess_w"].mean()
    by_year_raw = nov.groupby("year")["fwd_excess"].mean()
    return {
        "n_all": int(len(s)),
        "tickers": int(s["ticker"].nunique()),
        "months": int(s["ym"].nunique()),
        "pooled_mean_excess_w": float(s["fwd_excess_w"].mean()),
        "pooled_median_excess": float(s["fwd_excess"].median()),
        "pooled_beat": float((s["fwd_excess"] > 0).mean()),
        "nov_n": int(len(nov)),
        "nov_tickers": int(nov["ticker"].nunique()) if len(nov) else 0,
        "nov_years": int(len(by_year)),
        "nov_mean_excess_w": float(by_year.mean()) if len(by_year) else float("nan"),
        "nov_mean_excess_raw": float(by_year_raw.mean()) if len(by_year_raw) else float("nan"),
        "nov_median_excess": float(nov["fwd_excess"].median()) if len(nov) else float("nan"),
        "nov_pos_years": int((by_year > 0).sum()),
        "nov_t": _tstat(by_year),
        "nov_t_raw": _tstat(by_year_raw),
    }


def print_price_table(label: str, d: pd.DataFrame, rules: dict[str, pd.Series]) -> None:
    print(f"\n=== PRICE PANEL: {label} ===", flush=True)
    rows = []
    for name, mask in rules.items():
        mask = mask.reindex(d.index).fillna(False)
        st = _summ_price(d, mask)
        if st.get("n_all", 0) == 0:
            continue
        rows.append({
            "Rule": name,
            "PooledN": st["n_all"],
            "PooledTickers": st["tickers"],
            "PooledMeanExW": f"{st['pooled_mean_excess_w'] * 100:+.1f}%",
            "PooledMedEx": f"{st['pooled_median_excess'] * 100:+.1f}%",
            "NovN": st["nov_n"],
            "NovTickers": st["nov_tickers"],
            "NovYears": st["nov_years"],
            "NovMeanExW": f"{st['nov_mean_excess_w'] * 100:+.1f}%",
            "NovMeanExRaw": f"{st['nov_mean_excess_raw'] * 100:+.1f}%",
            "NovMedEx": f"{st['nov_median_excess'] * 100:+.1f}%",
            "PosYears": f"{st['nov_pos_years']}/{st['nov_years']}",
            "NovT": _fmt(st["nov_t"]),
            "NovTRaw": _fmt(st["nov_t_raw"]),
        })
    out = pd.DataFrame(rows)
    with pd.option_context("display.max_columns", None, "display.width", 320,
                           "display.max_colwidth", 80):
        print(out.to_string(index=False), flush=True)


def period_table(d: pd.DataFrame, rules: dict[str, pd.Series]) -> pd.DataFrame:
    nov = d[(d["month"] == price_mod.COHORT_MONTH) & d["fwd"].notna()].copy()
    rows = []
    for name, mask in rules.items():
        mask = mask.reindex(d.index).fillna(False)
        s = nov[mask.reindex(nov.index).fillna(False)]
        if s.empty:
            continue
        for label, lo, hi in PERIODS:
            g = s[(s["year"] >= lo) & (s["year"] <= hi)]
            if g.empty:
                continue
            by_year = g.groupby("year")["fwd_excess_w"].mean()
            rows.append({
                "Rule": name,
                "Period": label,
                "N": int(len(g)),
                "Tickers": int(g["ticker"].nunique()),
                "Years": int(len(by_year)),
                "MeanExW": float(by_year.mean()),
                "MedianEx": float(g["fwd_excess"].median()),
                "PosYears": int((by_year > 0).sum()),
                "t": _tstat(by_year),
            })
    return pd.DataFrame(rows)


def print_period_table(tab: pd.DataFrame) -> None:
    if tab.empty:
        print("(empty)", flush=True)
        return
    out = tab.copy()
    out["MeanExW"] = out["MeanExW"].map(lambda x: f"{x * 100:+.1f}%")
    out["MedianEx"] = out["MedianEx"].map(lambda x: f"{x * 100:+.1f}%")
    out["PosYears"] = out.apply(lambda r: f"{r['PosYears']}/{r['Years']}", axis=1)
    out["t"] = out["t"].map(lambda x: _fmt(x))
    out = out.drop(columns=["Years"])
    with pd.option_context("display.max_columns", None, "display.width", 260,
                           "display.max_colwidth", 100):
        print(out.to_string(index=False), flush=True)


def main() -> None:
    print("Loading fundamental panels...", flush=True)
    panel_results = {}
    for universe, path in PANELS.items():
        d = ms.load(path)
        score = cb.score(d, cb.FROZEN, rank_by_year=True)
        gates = panel_gates(d)
        baseline = panel_mod.run_condition(d, score, None)
        common = all_gate_inputs(d)
        same = panel_mod.run_condition(d, score, common)
        print_panel_table(universe, d, score, baseline, same, gates)
        panel_results[universe] = {
            "rows": len(d),
            "tickers": int(d["ticker"].nunique()),
            "years": f"{int(d['year'].min())}-{int(d['year'].max())}",
            "input_fill_pct": round(float(common.mean() * 100), 1),
        }

    print("\nLoading saved price histories and building monthly panel...", flush=True)
    panel, meta = price_mod.build_panel()
    print("Price panel meta:", meta, flush=True)
    lo, hi = panel["fwd"].quantile([0.01, 0.99])
    panel["fwd_w"] = panel["fwd"].clip(lo, hi)
    loe, hie = panel["fwd_excess"].quantile([0.01, 0.99])
    panel["fwd_excess_w"] = panel["fwd_excess"].clip(loe, hie)
    print(f"Winsorised forward return bounds: {lo:.3f} to {hi:.3f}; "
          f"excess bounds: {loe:.3f} to {hie:.3f}", flush=True)
    print(f"Price panel rows with fwd: {int(panel['fwd'].notna().sum()):,} | "
          f"tickers with fwd: {panel.loc[panel['fwd'].notna(), 'ticker'].nunique():,}",
          flush=True)
    rules = price_rules(panel)
    print_price_table("ALL PRICES, 2010-2025", panel, rules)
    sub = panel[panel["close"] >= 1.0].copy()
    rules_sub = price_rules(sub)
    print_price_table("PRICE >= $1 (sub-$1 excluded)", sub, rules_sub)
    print("\nPeriod table (full price sample, November cohorts):", flush=True)
    pt = period_table(panel, rules)
    print_period_table(pt)
    print("\nPeriod table (price >= $1, November cohorts):", flush=True)
    pt_sub = period_table(sub, rules_sub)
    print_period_table(pt_sub)


if __name__ == "__main__":
    main()
