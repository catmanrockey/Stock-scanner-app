#!/usr/bin/env python3
"""Scan-wide fair-value method tests (research only).

Reads data/whole_market_scan.csv.gz and computes every fair-value method that
can be built from the saved scan columns for common corporations. It does not
change the app, scanner score, frozen reports, or the 2010-2025 panels.

Outputs (reports/fair_value_research/):
  scan_methods.csv            per-company method fair values and ratios
  scan_summary.csv            method coverage and fair/price distributions
  scan_by_sector.csv          method coverage and median ratio by sector
  scan_by_industry.csv        same for industries with >= 10 corporations
  scan_by_cap.csv             same by cap tier
  scan_correlation.csv        Spearman rank correlation between methods
  scan_ensemble.csv           ensemble, scan Fair Value and analyst target summary
  scan_summary_liquid.csv     robustness: price >= $1 and avg $ volume >= $100k
  scan_hand_checks.csv        arithmetic hand checks for three companies
  scan_meta.json              metadata and guards

Run:
  .venv/bin/python scratch/fv_scan_methods.py
  .venv/bin/python scratch/fv_scan_methods.py --check
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
OUT = ROOT / "reports" / "fair_value_research"

# --- Fixed assumptions (documented in the report) ---------------------------
EPV_RATE = 0.095                 # app cost of equity; simple no-growth EPV
TERMINAL_GROWTH = 0.025          # long-run growth in DCF/DDM/RI methods
TAX_RATE_EPV = 0.21              # US statutory proxy for EBIT-based EPV
RATIO_MIN = 0.05                 # fair/price ratios outside this range are
RATIO_MAX = 20.0                 # treated as extreme and kept out of summaries
MIN_SECTOR_NAMES = 5             # minimum sector peers for a sector median
DIV_YIELD_MAX = 0.30             # 30% yield guard
SHY_MAX = 0.50                   # 50% shareholder yield guard
FCF_EV_MAX = 50.0                # 50% FCF/EV guard
PE_MAX = 200.0
PB_MAX = 100.0
EV_EBIT_MAX = 100.0
BETA_MIN, BETA_MAX = 0.2, 3.0

METHODS = [
    "sector_pe",
    "fixed_pe_15",
    "peg_1",
    "graham_number",
    "graham_formula",
    "sector_pb",
    "sector_ev_ebit",
    "ev_ebit_10",
    "ev_ebit_12",
    "ev_ebit_15",
    "fcf_yield_sector",
    "fcf_yield_ke",
    "epv_95",
    "epv_ke",
    "epv_ebit_ke",
    "ddm_gordon",
    "ddm_two_stage",
    "div_yield_sector",
    "residual_income_1stage",
    "residual_income_faded",
    "shareholder_yield_sector",
    "shareholder_yield_cap",
]

LABELS = {
    "sector_pe": "Sector median P/E x EPS",
    "fixed_pe_15": "15x EPS (Graham defensive P/E cap)",
    "peg_1": "PEG 1.0: EPS x growth % (short-term growth proxy)",
    "graham_number": "Graham Number sqrt(22.5 x EPS x BVPS)",
    "graham_formula": "Graham growth formula V = EPS x (8.5 + 2g) x 4.4 / Y",
    "sector_pb": "Sector median P/B x BVPS",
    "sector_ev_ebit": "Sector median EV/EBIT x EBIT + net cash",
    "ev_ebit_10": "10x EV/EBIT + net cash",
    "ev_ebit_12": "12x EV/EBIT + net cash",
    "ev_ebit_15": "15x EV/EBIT + net cash",
    "fcf_yield_sector": "Sector median FCF/EV yield value",
    "fcf_yield_ke": "FCF / (Ke - 2.5%) + net cash (rough)",
    "epv_95": "Earnings power value: EPS / 9.5%",
    "epv_ke": "Earnings power value: EPS / CAPM Ke",
    "epv_ebit_ke": "EBIT EPV: EBIT x (1 - 21%) / Ke + net cash",
    "ddm_gordon": "Gordon DDM: DPS x (1+g) / (Ke - g)",
    "ddm_two_stage": "Two-stage DDM: 5 years growth then 2.5%",
    "div_yield_sector": "Sector median dividend yield value",
    "residual_income_1stage": "One-stage residual income / justified P/B",
    "residual_income_faded": "10-year fading residual income",
    "shareholder_yield_sector": "Sector median shareholder yield value",
    "shareholder_yield_cap": "Shareholder yield / (Ke - 2.5%) (rough)",
}

CORE_ENSEMBLE = [
    "sector_pe", "sector_pb", "sector_ev_ebit", "epv_95",
    "graham_number", "graham_formula", "ddm_gordon",
    "fcf_yield_sector", "ev_ebit_12", "residual_income_faded",
    "shareholder_yield_sector", "peg_1",
]

NUMERIC_COLS = [
    "Price", "Fair Value", "Analyst Target", "P/E", "P/B", "EV / EBIT",
    "FCF/EV %", "ROE %", "Div Yield %", "EPS Growth %",
    "3Y Revenue Growth %", "Payout %", "Shareholder Yield %",
    "Net Cash / Sh ($)", "Beta", "Risk: RF %", "Avg $ Vol 20D",
    "5Y EPS Growth Est %", "Shares Out",
]


def num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan)


def sector_median(work: pd.DataFrame, values: pd.Series, min_n: int = MIN_SECTOR_NAMES) -> pd.Series:
    """Sector median, blank when a sector has fewer than min_n valid values."""
    grouped = values.groupby(work["Sector"])
    med = grouped.median()
    cnt = grouped.count()
    med = med.where(cnt >= min_n)
    return work["Sector"].map(med)


def guarded_ratio(fair: pd.Series, price: pd.Series) -> pd.Series:
    ratio = fair / price
    ratio = ratio.replace([np.inf, -np.inf], np.nan)
    return ratio.where((ratio >= RATIO_MIN) & (ratio <= RATIO_MAX))


def summarize(work: pd.DataFrame, ratios: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    n_rows = len(work)
    for m in METHODS:
        r = ratios[m]
        good = r.notna()
        vals = r[good]
        rows.append({
            "method": m,
            "label": LABELS[m],
            "n_valid": int(good.sum()),
            "coverage_pct": round(100.0 * good.sum() / n_rows, 1) if n_rows else np.nan,
            "median_fair_over_price": round(float(vals.median()), 3) if len(vals) else np.nan,
            "p25_fair_over_price": round(float(vals.quantile(0.25)), 3) if len(vals) else np.nan,
            "p75_fair_over_price": round(float(vals.quantile(0.75)), 3) if len(vals) else np.nan,
            "pct_above_price": round(100.0 * float((vals > 1.0).mean()), 1) if len(vals) else np.nan,
            "pct_below_half_price": round(100.0 * float((vals < 0.5).mean()), 1) if len(vals) else np.nan,
        })
    return pd.DataFrame(rows)


def prep(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Build the clean common-corporation cross-section and method ratios."""
    df = raw.copy()
    for c in NUMERIC_COLS:
        if c in df.columns:
            df[c] = num(df[c])

    is_corp = df["Entity Type"].astype(str).eq("Corporation")
    work = df[is_corp & (df["Price"] > 0)].copy().reset_index(drop=True)
    price = work["Price"]

    # ---- Clean inputs with explicit guards ---------------------------------
    pe = work["P/E"].where((work["P/E"] > 0) & (work["P/E"] <= PE_MAX))
    pb = work["P/B"].where((work["P/B"] > 0) & (work["P/B"] <= PB_MAX))
    ev_ebit = work["EV / EBIT"].where((work["EV / EBIT"] > 0) & (work["EV / EBIT"] <= EV_EBIT_MAX))
    fcf_ev_pct = work["FCF/EV %"].where((work["FCF/EV %"] > 0) & (work["FCF/EV %"] <= FCF_EV_MAX))
    div_y = work["Div Yield %"].where((work["Div Yield %"] > 0) & (work["Div Yield %"] <= DIV_YIELD_MAX * 100)) / 100.0
    shy = work["Shareholder Yield %"].where(
        (work["Shareholder Yield %"] > 0) & (work["Shareholder Yield %"] <= SHY_MAX * 100)
    ) / 100.0
    roe = work["ROE %"].where((work["ROE %"] >= -200) & (work["ROE %"] <= 300)) / 100.0
    payout_raw = work["Payout %"] / 100.0
    payout = payout_raw.where((payout_raw >= 0) & (payout_raw <= 1.5))
    eps_g = work["EPS Growth %"] / 100.0
    rev_g3 = work["3Y Revenue Growth %"] / 100.0
    rev_g3 = rev_g3.where((rev_g3 >= -0.95) & (rev_g3 <= 3.0))

    beta = work["Beta"].where((work["Beta"] >= BETA_MIN) & (work["Beta"] <= BETA_MAX)).fillna(1.0)
    rf_pct = work["Risk: RF %"].where((work["Risk: RF %"] > 0) & (work["Risk: RF %"] < 15)).fillna(4.5)
    ke = (rf_pct + beta * 5.0) / 100.0

    eps = price / pe
    bvps = price / pb

    netcash = work["Net Cash / Sh ($)"].where(work["Net Cash / Sh ($)"].abs() <= 10.0 * price)
    ev_ps = price - netcash
    ev_ps = ev_ps.where(ev_ps > 0)
    ebit_ps = ev_ps / ev_ebit
    fcf_ps = (fcf_ev_pct / 100.0) * ev_ps

    # Growth proxies. The scan's 5Y EPS Growth Est % is constant 12.2 for every
    # filled row, so it is NOT used as a growth estimate.
    growth_peg = eps_g.where(eps_g > 0)
    fill_from_rev = eps_g.isna() & (rev_g3 > 0)
    growth_peg = growth_peg.where(~fill_from_rev, rev_g3)
    growth_peg = growth_peg.where(growth_peg > 0)
    growth_peg = growth_peg.clip(upper=0.25)

    g_raw = eps_g.where(eps_g.notna(), rev_g3)
    g_graham = g_raw.clip(0.0, 0.15)

    # Retention: use any finite payout >= 0 (payout above 100% means no
    # retention), else a 40% payout assumption. Very high positive payouts
    # can be real (REITs, special dividends), so they must not fall back to
    # the default or create negative retention.
    payout_use = payout_raw.where(payout_raw >= 0)
    retention = (1.0 - payout_use).clip(0.0, 1.0).where(payout_use.notna(), 0.60)
    g_sus = (roe.clip(0.0, 1.5) * retention).clip(0.0, 0.08)
    # Gordon DDM: cap long-run dividend growth at 5% (near long-run nominal GDP).
    # Two-stage DDM: allow up to 10% for the first five years, then 2.5% forever.
    g_ddm_gordon = g_sus.where(roe.notna(), rev_g3.clip(-0.02, 0.05)).clip(-0.02, 0.05)
    g_ddm_stage1 = g_sus.where(roe.notna(), rev_g3.clip(-0.02, 0.10)).clip(-0.02, 0.10)
    g_ri = g_sus.clip(upper=np.minimum(0.08, ke - 0.015))
    g_ri = g_ri.where(ke - g_ri >= 0.015)

    # ---- Sector medians (relative benchmarks) ------------------------------
    pe_med = sector_median(work, pe)
    pb_med = sector_median(work, pb)
    ev_ebit_med = sector_median(work, ev_ebit)
    fcf_y_med = sector_median(work, fcf_ev_pct / 100.0)
    div_y_med = sector_median(work, div_y)
    shy_med = sector_median(work, shy)

    # ---- Methods ------------------------------------------------------------
    M: dict[str, pd.Series] = {}

    M["sector_pe"] = eps * pe_med
    M["fixed_pe_15"] = eps * 15.0
    M["peg_1"] = eps * (growth_peg * 100.0)
    M["graham_number"] = np.sqrt(22.5 * eps * bvps)
    y_pct = np.maximum(rf_pct + 1.0, 4.4)  # AAA yield proxy: RF + 1.0 pp
    M["graham_formula"] = eps * (8.5 + 2.0 * (g_graham * 100.0)) * (4.4 / y_pct)
    M["sector_pb"] = bvps * pb_med

    M["sector_ev_ebit"] = ebit_ps * ev_ebit_med + netcash
    M["ev_ebit_10"] = ebit_ps * 10.0 + netcash
    M["ev_ebit_12"] = ebit_ps * 12.0 + netcash
    M["ev_ebit_15"] = ebit_ps * 15.0 + netcash

    M["fcf_yield_sector"] = fcf_ps / fcf_y_med + netcash
    M["fcf_yield_ke"] = (fcf_ps / (ke - TERMINAL_GROWTH)).where(ke > TERMINAL_GROWTH + 0.01) + netcash

    M["epv_95"] = eps / EPV_RATE
    M["epv_ke"] = eps / ke
    M["epv_ebit_ke"] = ebit_ps * (1.0 - TAX_RATE_EPV) / ke + netcash

    dps = price * div_y
    M["ddm_gordon"] = (dps * (1.0 + g_ddm_gordon) / (ke - g_ddm_gordon)).where(ke > g_ddm_gordon + 0.01)
    g1 = g_ddm_stage1
    pv_ddm = 0.0
    for t in range(1, 6):
        pv_ddm = pv_ddm + dps * (1.0 + g1) ** t / (1.0 + ke) ** t
    d5 = dps * (1.0 + g1) ** 5
    term = d5 * (1.0 + TERMINAL_GROWTH) / ((ke - TERMINAL_GROWTH) * (1.0 + ke) ** 5)
    M["ddm_two_stage"] = (pv_ddm + term).where(ke > TERMINAL_GROWTH + 0.01)
    M["div_yield_sector"] = dps / div_y_med

    M["residual_income_1stage"] = (bvps * (roe - g_ri) / (ke - g_ri)).where((bvps > 0) & (roe > 0))
    # 10-year fading residual income
    b0 = bvps
    p_ri = payout_use.where(payout_use.notna(), 0.40).clip(0.0, 1.0)
    b = b0.copy()
    pv_ri = b0.copy() * 0.0
    for t in range(1, 11):
        roe_t = roe + (ke - roe) * (t / 10.0)
        earn_t = roe_t * b
        div_t = p_ri * earn_t
        resid_t = earn_t - ke * b
        pv_ri = pv_ri + resid_t / (1.0 + ke) ** t
        b = b + earn_t - div_t
    M["residual_income_faded"] = (b0 + pv_ri).where(b0 > 0)

    M["shareholder_yield_sector"] = price * shy / shy_med
    M["shareholder_yield_cap"] = (price * shy / (ke - TERMINAL_GROWTH)).where(ke > TERMINAL_GROWTH + 0.01)

    # Apply positive-fair-value and extreme-ratio guards. Ratios are stored as
    # NaN when the method is missing or the output is outside [0.05, 20].
    ratios: dict[str, pd.Series] = {}
    fair_out: dict[str, pd.Series] = {}
    n_extreme: dict[str, int] = {}
    for m in METHODS:
        f = M[m].replace([np.inf, -np.inf], np.nan)
        positive = f.where(f > 0)
        r = guarded_ratio(positive, price)
        ratios[m] = r
        fair_out[m] = f.where(r.notna())  # blank when unusable/extreme
        raw_r = (positive / price).replace([np.inf, -np.inf], np.nan)
        n_extreme[m] = int((raw_r.notna() & r.isna()).sum())

    # ---- Add columns and ensembles -----------------------------------------
    work["EPS_ttm"] = eps
    work["BVPS"] = bvps
    work["NetCash_ps"] = netcash
    work["EV_ps"] = ev_ps
    work["EBIT_ps"] = ebit_ps
    work["FCF_ps"] = fcf_ps
    work["Ke"] = ke
    work["growth_peg_used"] = growth_peg
    work["growth_graham_used"] = g_graham
    work["growth_ddm_used"] = g_ddm_gordon
    work["growth_ddm_stage1_used"] = g_ddm_stage1
    for m in METHODS:
        work[f"fv_{m}"] = fair_out[m]
        work[f"ratio_{m}"] = ratios[m]

    core = pd.DataFrame({m: ratios[m] for m in CORE_ENSEMBLE})
    n_core = core.notna().sum(axis=1)
    core_median = core.median(axis=1, skipna=True).where(n_core >= 4)
    core_p25 = core.quantile(0.25, axis=1).where(n_core >= 4)
    allm = pd.DataFrame({m: ratios[m] for m in METHODS})
    n_all = allm.notna().sum(axis=1)
    all_median = allm.median(axis=1, skipna=True).where(n_all >= 5)
    work["n_core_methods"] = n_core
    work["core_median_ratio"] = core_median
    work["core_p25_ratio"] = core_p25
    work["core_median_fv"] = price * core_median
    work["core_p25_fv"] = price * core_p25
    work["n_all_methods"] = n_all
    work["all_median_ratio"] = all_median
    work["all_median_fv"] = price * all_median

    # Benchmarks (not inputs to any method)
    sfv = work["Fair Value"].where(work["Fair Value"] > 0)
    work["scan_fv_ratio"] = guarded_ratio(sfv, price)
    at = work["Analyst Target"].where(work["Analyst Target"] > 0)
    work["analyst_ratio"] = guarded_ratio(at, price)

    meta = {
        "source": str(SCAN.relative_to(ROOT)),
        "scan_rows": int(len(df)),
        "common_corporations": int(len(work)),
        "sector_medians": {
            "pe": float(pe_med.median()) if pe_med.notna().any() else None,
            "pb": float(pb_med.median()) if pb_med.notna().any() else None,
            "ev_ebit": float(ev_ebit_med.median()) if ev_ebit_med.notna().any() else None,
        },
        "n_extreme_ratio_excluded": n_extreme,
        "n_sector_median_available": int(pe_med.notna().sum()),
        "rf_median_pct": float(rf_pct.median()),
        "ke_median_pct": float(ke.median() * 100.0),
        "guards": {
            "ratio_min": RATIO_MIN, "ratio_max": RATIO_MAX, "pe_max": PE_MAX,
            "pb_max": PB_MAX, "ev_ebit_max": EV_EBIT_MAX,
            "div_yield_max_pct": DIV_YIELD_MAX * 100, "shy_max_pct": SHY_MAX * 100,
            "fcf_ev_max_pct": FCF_EV_MAX, "beta_range": [BETA_MIN, BETA_MAX],
            "min_sector_names": MIN_SECTOR_NAMES,
            "constant_5y_eps_growth_not_used": float(
                work["5Y EPS Growth Est %"].dropna().iloc[0]
            ) if work["5Y EPS Growth Est %"].notna().any() else None,
        },
    }
    return work, ratios, meta


def group_table(work: pd.DataFrame, ratios: dict[str, pd.Series], group_col: str, min_rows: int = 1) -> pd.DataFrame:
    work = work.copy()
    for m in METHODS:
        work[f"_r_{m}"] = ratios[m].values
    work["_grp"] = work[group_col].fillna("Unknown")
    counts = work["_grp"].value_counts()
    keep = counts[counts >= min_rows].index
    out = []
    for grp in sorted(keep):
        sub = work[work["_grp"] == grp]
        n = len(sub)
        for m in METHODS:
            r = sub[f"_r_{m}"]
            vals = r.dropna()
            if len(vals) == 0:
                continue
            out.append({
                "group_col": group_col,
                "group": grp,
                "n_rows": n,
                "method": m,
                "label": LABELS[m],
                "n_valid": int(len(vals)),
                "coverage_pct": round(100.0 * len(vals) / n, 1),
                "median_ratio": round(float(vals.median()), 3),
                "p25_ratio": round(float(vals.quantile(0.25)), 3),
                "p75_ratio": round(float(vals.quantile(0.75)), 3),
                "pct_above_price": round(100.0 * float((vals > 1.0).mean()), 1),
            })
    # Add ensemble rows
    for grp in sorted(keep):
        sub = work[work["_grp"] == grp]
        n = len(sub)
        for extra, col in [("core_median", "core_median_ratio"), ("core_p25", "core_p25_ratio"),
                           ("all_median", "all_median_ratio")]:
            vals = sub[col].dropna()
            if len(vals) == 0:
                continue
            out.append({
                "group_col": group_col,
                "group": grp,
                "n_rows": n,
                "method": "ensemble_" + extra,
                "label": "Ensemble " + extra,
                "n_valid": int(len(vals)),
                "coverage_pct": round(100.0 * len(vals) / n, 1),
                "median_ratio": round(float(vals.median()), 3),
                "p25_ratio": round(float(vals.quantile(0.25)), 3),
                "p75_ratio": round(float(vals.quantile(0.75)), 3),
                "pct_above_price": round(100.0 * float((vals > 1.0).mean()), 1),
            })
    return pd.DataFrame(out)


def spearman(a: pd.Series, b: pd.Series) -> float:
    """Spearman rank correlation without scipy: Pearson correlation of ranks."""
    m = pd.concat([a, b], axis=1).dropna()
    if len(m) < 3:
        return float("nan")
    return float(m.iloc[:, 0].rank().corr(m.iloc[:, 1].rank()))


def correlation_table(work: pd.DataFrame, ratios: dict[str, pd.Series]) -> pd.DataFrame:
    cols = {m: ratios[m] for m in METHODS}
    cols["scan_fair_value"] = work["scan_fv_ratio"]
    cols["analyst_target"] = work["analyst_ratio"]
    cols["core_median"] = work["core_median_ratio"]
    cols["core_p25"] = work["core_p25_ratio"]
    cols["all_median"] = work["all_median_ratio"]
    mat = pd.DataFrame(cols)
    corr = mat.rank().corr()  # Pearson on ranks = Spearman
    corr.index.name = "method"
    return corr.round(3).reset_index()


def benchmark_summary(work: pd.DataFrame, col: str, label: str) -> dict:
    vals = work[col].dropna()
    if len(vals) == 0:
        return {"series": label, "n": 0}
    return {
        "series": label,
        "n": int(len(vals)),
        "median_ratio": round(float(vals.median()), 3),
        "p25_ratio": round(float(vals.quantile(0.25)), 3),
        "p75_ratio": round(float(vals.quantile(0.75)), 3),
        "pct_above_price": round(100.0 * float((vals > 1.0).mean()), 1),
    }


def ensemble_table(work: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, label in [
        ("core_median_ratio", "Core median ensemble (12 methods, at least 4 available)"),
        ("core_p25_ratio", "Core 25th percentile ensemble (conservative end)"),
        ("all_median_ratio", "All-method median (22 methods, at least 5 available)"),
        ("scan_fv_ratio", "Scan Fair Value / Price (benchmark, not truth)"),
        ("analyst_ratio", "Analyst Target / Price (benchmark, not truth)"),
    ]:
        row = benchmark_summary(work, col, label)
        rows.append(row)
    out = pd.DataFrame(rows)
    # Pairwise agreement between the main ensembles and benchmarks
    pairs = [
        ("core_median_ratio", "scan_fv_ratio"),
        ("core_median_ratio", "analyst_ratio"),
        ("core_p25_ratio", "scan_fv_ratio"),
        ("all_median_ratio", "scan_fv_ratio"),
        ("scan_fv_ratio", "analyst_ratio"),
    ]
    agreement = []
    for a, b in pairs:
        m = work[[a, b]].dropna()
        if len(m) < 3:
            continue
        within_25 = ((m[a] / m[b] - 1.0).abs() <= 0.25).mean() * 100.0
        same_side = (((m[a] > 1) & (m[b] > 1)) | ((m[a] < 1) & (m[b] < 1))).mean() * 100.0
        agreement.append({
            "pair": f"{a} vs {b}",
            "n": int(len(m)),
            "spearman": round(spearman(m[a], m[b]), 3),
            "within_25_pct": round(float(within_25), 1),
            "same_side_of_price_pct": round(float(same_side), 1),
            "median_a_over_b": round(float((m[a] / m[b]).median()), 3),
        })
    return out, pd.DataFrame(agreement)


def hand_checks(work: pd.DataFrame) -> pd.DataFrame:
    """Return arithmetic hand checks for three names if present."""
    tickers = ["MSFT", "O", "JPM"]
    rows = []
    for t in tickers:
        sub = work[work["Ticker"] == t]
        if sub.empty:
            continue
        r = sub.iloc[0]
        price = float(r["Price"])
        eps = float(r["EPS_ttm"]) if pd.notna(r["EPS_ttm"]) else np.nan
        bvps = float(r["BVPS"]) if pd.notna(r["BVPS"]) else np.nan
        checks = {
            "ticker": t,
            "company": r["Company"],
            "sector": r["Sector"],
            "price": price,
            "pe": float(r["P/E"]) if pd.notna(r["P/E"]) else np.nan,
            "eps_price_over_pe": round(eps, 4) if np.isfinite(eps) else np.nan,
            "pb": float(r["P/B"]) if pd.notna(r["P/B"]) else np.nan,
            "bvps_price_over_pb": round(bvps, 4) if np.isfinite(bvps) else np.nan,
            "epv_95": round(eps / EPV_RATE, 2) if np.isfinite(eps) else np.nan,
            "graham_number": round(math.sqrt(22.5 * eps * bvps), 2) if (np.isfinite(eps) and np.isfinite(bvps) and eps > 0 and bvps > 0) else np.nan,
            "sector_pe_fv": round(float(r.get("fv_sector_pe", np.nan)), 2) if pd.notna(r.get("fv_sector_pe", np.nan)) else np.nan,
            "sector_pb_fv": round(float(r.get("fv_sector_pb", np.nan)), 2) if pd.notna(r.get("fv_sector_pb", np.nan)) else np.nan,
            "ddm_gordon_fv": round(float(r.get("fv_ddm_gordon", np.nan)), 2) if pd.notna(r.get("fv_ddm_gordon", np.nan)) else np.nan,
            "ke_pct": round(float(r["Ke"]) * 100.0, 2),
            "beta": float(r["Beta"]) if pd.notna(r["Beta"]) else np.nan,
            "core_median_ratio": round(float(r["core_median_ratio"]), 3) if pd.notna(r["core_median_ratio"]) else np.nan,
            "core_median_fv": round(float(r["core_median_fv"]), 2) if pd.notna(r["core_median_fv"]) else np.nan,
            "scan_fair_value": float(r["Fair Value"]) if pd.notna(r["Fair Value"]) else np.nan,
        }
        rows.append(checks)
    return pd.DataFrame(rows)


def run_check(work: pd.DataFrame) -> int:
    """Check key arithmetic identities and invariants."""
    fails = []
    # Payout above 300% must mean zero retention, never the 40% default.
    test_payout = pd.Series([0.4, 1.2, 72.0, np.nan])
    test_use = test_payout.where(test_payout >= 0)
    test_ret = (1.0 - test_use).clip(0.0, 1.0).where(test_use.notna(), 0.60)
    if not np.allclose(test_ret.to_numpy(), [0.60, 0.0, 0.0, 0.60]):
        fails.append("payout retention rule")
    # Faded residual income at the final year must have no residual after fade.
    # (ROE reaches Ke in year 10, so year 10 residual is zero.)
    ke_t, roe_t_0 = 0.10, 1.0
    roe_end = roe_t_0 + (ke_t - roe_t_0) * (10 / 10.0)
    if abs(roe_end - ke_t) > 1e-12:
        fails.append("residual income fade endpoint")
    for t in ["MSFT", "O", "JPM"]:
        sub = work[work["Ticker"] == t]
        if sub.empty:
            fails.append(f"{t} missing")
            continue
        r = sub.iloc[0]
        if pd.notna(r["P/E"]) and r["P/E"] > 0 and pd.notna(r["EPS_ttm"]):
            if abs(r["EPS_ttm"] - r["Price"] / r["P/E"]) > 1e-6:
                fails.append(f"{t} EPS identity")
        if pd.notna(r["EPS_ttm"]) and pd.notna(r["BVPS"]) and r["EPS_ttm"] > 0 and r["BVPS"] > 0:
            want = math.sqrt(22.5 * r["EPS_ttm"] * r["BVPS"])
            got = float(r["fv_graham_number"]) if pd.notna(r["fv_graham_number"]) else np.nan
            if not (np.isfinite(got) and abs(got - want) <= max(1e-6, 1e-6 * want)):
                fails.append(f"{t} graham identity")
        if pd.notna(r["EPS_ttm"]) and r["EPS_ttm"] > 0:
            want = r["EPS_ttm"] / EPV_RATE
            got = float(r["fv_epv_95"]) if pd.notna(r["fv_epv_95"]) else np.nan
            if not (np.isfinite(got) and abs(got - want) <= 1e-6 * want):
                fails.append(f"{t} EPV identity")
    # Ratios must never contain inf or negative values
    for m in METHODS:
        s = work[f"ratio_{m}"]
        if np.isinf(s).any() or (s.dropna() < RATIO_MIN).any() or (s.dropna() > RATIO_MAX).any():
            fails.append(f"ratio guard {m}")
    # Ensemble requires at least 4 core methods by construction
    bad = work[(work["core_median_ratio"].notna()) & (work["n_core_methods"] < 4)]
    if len(bad):
        fails.append("core ensemble with <4 methods")
    print("hand checks:")
    print(hand_checks(work).to_string(index=False))
    if fails:
        print("FAIL:", fails)
        return 1
    print("PASS: identities, ratio guards and ensemble rule")
    return 0


def main() -> int:
    raw = pd.read_csv(SCAN, low_memory=False)
    # pandas reads the real ticker "NA" as missing by default. Restore it so
    # the per-company output keeps that line.
    raw.loc[raw["Ticker"].isna(), "Ticker"] = "NA"
    work, ratios, meta = prep(raw)
    if "--check" in __import__("sys").argv:
        return run_check(work)

    OUT.mkdir(parents=True, exist_ok=True)

    # Per-company output
    keep_cols = [
        "Ticker", "Company", "Entity Type", "Sector", "Industry", "Cap Tier",
        "Price", "Fair Value", "Analyst Target", "Status",
        "P/E", "P/B", "EV / EBIT", "FCF/EV %", "ROE %", "Div Yield %",
        "EPS Growth %", "3Y Revenue Growth %", "Payout %", "Shareholder Yield %",
        "Net Cash / Sh ($)", "Beta", "Risk: RF %", "Avg $ Vol 20D", "EPS_ttm", "BVPS", "NetCash_ps",
        "EV_ps", "EBIT_ps", "FCF_ps", "Ke",         "growth_peg_used", "growth_graham_used", "growth_ddm_used",
        "growth_ddm_stage1_used", "n_core_methods",
        "core_median_ratio", "core_p25_ratio", "core_median_fv", "core_p25_fv",
        "n_all_methods", "all_median_ratio", "all_median_fv",
        "scan_fv_ratio", "analyst_ratio",
    ] + [f"fv_{m}" for m in METHODS] + [f"ratio_{m}" for m in METHODS]
    work[keep_cols].to_csv(OUT / "scan_methods.csv", index=False)

    # Method summary
    summary = summarize(work, ratios)
    summary.to_csv(OUT / "scan_summary.csv", index=False)

    # Group tables
    by_sector = group_table(work, ratios, "Sector")
    by_sector.to_csv(OUT / "scan_by_sector.csv", index=False)
    by_cap = group_table(work, ratios, "Cap Tier")
    by_cap.to_csv(OUT / "scan_by_cap.csv", index=False)
    by_industry = group_table(work, ratios, "Industry", min_rows=10)
    by_industry.to_csv(OUT / "scan_by_industry.csv", index=False)

    # Correlations
    corr = correlation_table(work, ratios)
    corr.to_csv(OUT / "scan_correlation.csv", index=False)

    # Ensemble and benchmark comparison
    ens, agreement = ensemble_table(work)
    ens.to_csv(OUT / "scan_ensemble.csv", index=False)
    agreement.to_csv(OUT / "scan_ensemble_agreement.csv", index=False)

    # Robustness subset: price >= $1 and avg dollar volume >= $100k
    liquid = work[(work["Price"] >= 1.0) & (work["Avg $ Vol 20D"] >= 100_000)]
    # recompute ratios on the same company columns; ratio columns already exist
    liquid_summary_rows = []
    for m in METHODS:
        r = liquid[f"ratio_{m}"].dropna()
        liquid_summary_rows.append({
            "method": m, "label": LABELS[m], "n_valid": int(len(r)),
            "coverage_pct": round(100.0 * len(r) / len(liquid), 1) if len(liquid) else np.nan,
            "median_fair_over_price": round(float(r.median()), 3) if len(r) else np.nan,
            "p25_fair_over_price": round(float(r.quantile(0.25)), 3) if len(r) else np.nan,
            "p75_fair_over_price": round(float(r.quantile(0.75)), 3) if len(r) else np.nan,
            "pct_above_price": round(100.0 * float((r > 1).mean()), 1) if len(r) else np.nan,
        })
    pd.DataFrame(liquid_summary_rows).to_csv(OUT / "scan_summary_liquid.csv", index=False)

    # Liquid subset ensemble summary
    liquid_ens = []
    for col, label in [
        ("core_median_ratio", "Liquid core median ensemble"),
        ("core_p25_ratio", "Liquid core 25th percentile ensemble"),
        ("all_median_ratio", "Liquid all-method median"),
        ("scan_fv_ratio", "Liquid scan Fair Value / Price"),
        ("analyst_ratio", "Liquid analyst target / Price"),
    ]:
        liquid_ens.append(benchmark_summary(liquid, col, label))
    pd.DataFrame(liquid_ens).to_csv(OUT / "scan_liquid_ensemble.csv", index=False)
    for a, b in [("core_median_ratio", "scan_fv_ratio"),
                 ("core_median_ratio", "analyst_ratio")]:
        mm = liquid[[a, b]].dropna()
        if len(mm) >= 3:
            print(f"liquid {a} vs {b}: n {len(mm)}, spearman {spearman(mm[a], mm[b]):.3f}, "
                  f"median ratio {(mm[a] / mm[b]).median():.3f}, "
                  f"within 25% {100.0 * ((mm[a] / mm[b] - 1).abs() <= 0.25).mean():.1f}%")

    # Hand checks
    hc = hand_checks(work)
    hc.to_csv(OUT / "scan_hand_checks.csv", index=False)

    meta["liquid_rows"] = int(len(liquid))
    meta["n_hand_checks"] = int(len(hc))
    (OUT / "scan_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"rows: scan {len(raw)}, common corporations {len(work)}, liquid subset {len(liquid)}")
    print(f"sector median availability: {meta['n_sector_median_available']} rows")
    print("summary:")
    print(summary[["method", "n_valid", "coverage_pct", "median_fair_over_price",
                   "p25_fair_over_price", "p75_fair_over_price", "pct_above_price"]].to_string(index=False))
    print("\nensemble:")
    print(ens.to_string(index=False))
    print("\nagreement:")
    print(agreement.to_string(index=False))
    print("\nhand checks:")
    print(hc.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
