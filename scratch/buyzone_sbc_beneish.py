#!/usr/bin/env python3
"""Research-only test of historical Beneish and SBC gates on saved panels.

Copies the app's existing Beneish formula from calculate_beneish_m_score in
android_scanner_app.py and its SEC SBC definition (stock pay / operating cash
flow, in percent). Reconstructs them point-in-time from cache/hf_wide.parquet
with no network calls. Applies fixed gates before the frozen top-fifth on the
2010-2025 large, mid and small panels.

Run:
    .venv/bin/python scratch/buyzone_sbc_beneish.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scratch"))

import buyzone_financial_gates as fg  # noqa: E402
import buyzone_panel as bp  # noqa: E402
import custom_backtest as cb  # noqa: E402
import method_search as ms  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
WIDE = ROOT / "cache" / "hf_wide.parquet"
CACHE_DIR = ROOT / "cache"
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
ASOF_SCAN = pd.Timestamp("2026-12-17")

# Exact tag order copied from android_scanner_app.py calculate_beneish_m_score
# and fetch_sec_xbrl_metrics (SEC SBC).
REV_TAGS = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"]
COGS_TAGS = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"]
AR_TAGS = ["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"]
DA_TAGS = ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
           "Depreciation", "DepreciationAmortizationAndAccretionNet",
           "DepreciationAmortizationAndOther"]
EQ_TAGS = ["StockholdersEquity",
           "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
           "PartnersCapital",
           "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
           "MembersEquity"]
CF_TAGS = {
    "rev": REV_TAGS, "cogs": COGS_TAGS, "gp": ["GrossProfit"],
    "ar": AR_TAGS, "ca": ["AssetsCurrent"], "ppe": ["PropertyPlantAndEquipmentNet"],
    "assets": ["Assets"], "da": DA_TAGS, "sga": ["SellingGeneralAndAdministrativeExpense"],
    "sell": ["SellingAndMarketingExpense"], "ga": ["GeneralAndAdministrativeExpense"],
    "cl": ["LiabilitiesCurrent"], "ltd": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "liab": ["Liabilities"], "equity": EQ_TAGS,
    "ni": ["NetIncomeLoss", "ProfitLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities"],
    "sbc": ["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"],
}
CF_NEEDED_TAGS = sorted({t for tags in CF_TAGS.values() for t in tags})

FIELDS = [
    "revenue", "cost_of_revenue", "gross_profit", "selling_general_administrative",
    "depreciation_amortization", "accounts_receivable", "inventory",
    "current_assets", "current_liabilities", "ppe_net", "total_assets",
    "total_liabilities", "total_equity", "short_term_debt", "long_term_debt",
    "net_income", "operating_cash_flow", "share_based_compensation",
    "operating_income", "interest_expense",
]


def _norm_cik(x) -> str | None:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    s = str(x).strip()
    if not s or s.lower() in ("nan", "none"):
        return None
    try:
        return str(int(float(s))).zfill(10)
    except (TypeError, ValueError):
        return None


def _load_hf_wide() -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(WIDE, columns=["cik", "period_end", "filed_date", "form",
                                       "period_kind", "quarters", "currency",
                                       "version", "accepted_at"] + FIELDS)
    d["cik"] = d["cik"].map(_norm_cik)
    d["period_end"] = pd.to_datetime(d["period_end"], errors="coerce")
    d["filed_date"] = pd.to_datetime(d["filed_date"], errors="coerce")
    d["accepted_at"] = pd.to_datetime(d["accepted_at"], errors="coerce", utc=True)
    form = d["form"].fillna("").astype(str).str.upper()
    cur = d["currency"].fillna("").astype(str).str.upper()
    keep = (
        d["period_kind"].astype(str).str.lower().eq("year")
        & pd.to_numeric(d["quarters"], errors="coerce").eq(4)
        & form.str.startswith(("10-K", "20-F", "40-F"))
        & (cur.eq("USD") | cur.eq(""))
        & d["cik"].notna()
        & d["period_end"].notna()
        & d["filed_date"].notna()
    )
    d = d[keep].sort_values(["cik", "period_end", "filed_date", "accepted_at", "version"])
    return {str(c): g for c, g in d.groupby("cik")}


def _gp(row: dict) -> float:
    v = row.get("gross_profit", np.nan)
    if np.isfinite(v):
        return float(v)
    r = row.get("revenue", np.nan)
    c = row.get("cost_of_revenue", np.nan)
    return float(r - c) if np.isfinite(r) and np.isfinite(c) else float("nan")


def _liab(row: dict) -> float:
    v = row.get("total_liabilities", np.nan)
    if np.isfinite(v):
        return float(v)
    a = row.get("total_assets", np.nan)
    e = row.get("total_equity", np.nan)
    return float(a - e) if np.isfinite(a) and np.isfinite(e) else float("nan")


def _ltd(row: dict) -> float:
    v = row.get("long_term_debt", np.nan)
    if np.isfinite(v):
        return float(v)
    liab = _liab(row)
    cl = row.get("current_liabilities", np.nan)
    return float(liab - cl) if np.isfinite(liab) and np.isfinite(cl) else float("nan")


def _beneish_m(d0: dict, d1: dict) -> float:
    """App's 8-variable Beneish M-score from prior (d0) and current (d1) year."""
    try:
        r0, r1 = d0.get("revenue", np.nan), d1.get("revenue", np.nan)
        ar0, ar1 = d0.get("accounts_receivable", np.nan), d1.get("accounts_receivable", np.nan)
        g0, g1 = _gp(d0), _gp(d1)
        ca0, ca1 = d0.get("current_assets", np.nan), d1.get("current_assets", np.nan)
        p0, p1 = d0.get("ppe_net", np.nan), d1.get("ppe_net", np.nan)
        a0, a1 = d0.get("total_assets", np.nan), d1.get("total_assets", np.nan)
        d_0, d_1 = d0.get("depreciation_amortization", np.nan), d1.get("depreciation_amortization", np.nan)
        sg0, sg1 = d0.get("selling_general_administrative", np.nan), d1.get("selling_general_administrative", np.nan)
        cl0, cl1 = d0.get("current_liabilities", np.nan), d1.get("current_liabilities", np.nan)
        lt0, lt1 = _ltd(d0), _ltd(d1)
        ni = d1.get("net_income", np.nan)
        cfo = d1.get("operating_cash_flow", np.nan)
        vals = [r0, r1, ar0, ar1, g0, g1, ca0, ca1, p0, p1, a0, a1,
                d_0, d_1, sg0, sg1, cl0, cl1, lt0, lt1, ni, cfo]
        if not all(np.isfinite(x) for x in vals):
            return float("nan")
        if abs(r0) < 1e-12 or abs(r1) < 1e-12 or abs(a0) < 1e-12 or abs(a1) < 1e-12:
            return float("nan")
        aqi0 = 1.0 - (ca0 + p0) / a0
        aqi1 = 1.0 - (ca1 + p1) / a1
        if abs(aqi0) < 1e-12 or abs(d_0 + p0) < 1e-12 or abs(d_1 + p1) < 1e-12:
            return float("nan")
        lev0 = (cl0 + lt0) / a0
        if abs(lev0) < 1e-12 or abs(sg0) < 1e-12:
            return float("nan")
        m = (-4.84
             + 0.920 * ((ar1 / r1) / (ar0 / r0))
             + 0.528 * ((g0 / r0) / (g1 / r1))
             + 0.404 * (aqi1 / aqi0)
             + 0.892 * (r1 / r0)
             + 0.115 * ((d_0 / (d_0 + p0)) / (d_1 / (d_1 + p1)))
             - 0.172 * ((sg1 / r1) / (sg0 / r0))
             + 4.679 * ((ni - cfo) / a1)
             - 0.327 * (((cl1 + lt1) / a1) / lev0))
    except (TypeError, ValueError, ZeroDivisionError):
        return float("nan")
    return float(m) if np.isfinite(m) else float("nan")


def _load_cf(cik: str | None, cache: dict) -> dict | None:
    """Load only the annual rows for the tags the app's formulas read."""
    if cik is None:
        return None
    if cik in cache:
        return cache[cik]
    path = CACHE_DIR / f"facts_{cik}.json"
    if not path.exists():
        cache[cik] = None
        return None
    try:
        with path.open("r", encoding="utf-8") as fh:
            j = json.load(fh)
        ug = j.get("facts", {}).get("us-gaap", {}) or {}
        keep: dict[str, list[tuple[str, str, str, float]]] = {}
        for tag in CF_NEEDED_TAGS:
            units = ug.get(tag, {}).get("units", {}) or {}
            rows = []
            for arr in units.values():
                for x in arr:
                    form = str(x.get("form", ""))
                    if not form.startswith(("10-K", "20-F", "40-F")):
                        continue
                    if not x.get("end") or "val" not in x:
                        continue
                    try:
                        val = float(x["val"])
                    except (TypeError, ValueError):
                        continue
                    if np.isfinite(val):
                        rows.append((str(x.get("end")), str(x.get("start") or ""),
                                     str(x.get("filed") or "9999"), val))
            if rows:
                keep[tag] = rows
    except (OSError, ValueError, KeyError):
        keep = None
    cache[cik] = keep
    return keep


def _cf_annual(gaap: dict, tags: list[str], asof: pd.Timestamp) -> dict[str, float]:
    """Same annual_facts rule as tools/sec_helpers.py: latest filing per tag/end,
    earlier tag wins for the same end; forms 10-K/20-F/40-F; 330-400 day durations.
    """
    merged: dict[str, float] = {}
    asof_s = asof.strftime("%Y-%m-%d")
    for tag in tags:
        rows = gaap.get(tag, [])
        if not rows:
            continue
        per_tag: dict[str, float] = {}
        for end, start, filed, val in sorted(rows, key=lambda x: x[2]):
            if filed > asof_s:
                continue
            if start:
                try:
                    days = (pd.Timestamp(end) - pd.Timestamp(start)).days
                except (TypeError, ValueError):
                    continue
                if not (330 <= days <= 400):
                    continue
            per_tag[end] = val
        for end, val in per_tag.items():
            merged.setdefault(end, val)
    return dict(sorted(merged.items()))


def _cf_beneish(gaap: dict, asof: pd.Timestamp) -> float:
    """Exact 8-variable formula from android_scanner_app.calculate_beneish_m_score."""
    def get(tags):
        return _cf_annual(gaap, tags, asof)

    def gross_profit():
        gp = get(["GrossProfit"])
        if gp:
            return gp
        rev = get(REV_TAGS)
        cogs = get(COGS_TAGS)
        return {e: rev[e] - cogs[e] for e in rev if e in cogs}

    def total_liabilities():
        liab = get(["Liabilities"])
        if liab:
            return liab
        ta_s = get(["Assets"])
        eq_s = get(EQ_TAGS)
        return {e: ta_s[e] - eq_s[e] for e in ta_s if e in eq_s}

    def long_term_debt():
        ltd = get(["LongTermDebtNoncurrent", "LongTermDebt"])
        liab_all, cl_all = total_liabilities(), get(["LiabilitiesCurrent"])
        for e in cl_all:
            if e not in ltd and e in liab_all:
                ltd[e] = liab_all[e] - cl_all[e]
        return ltd

    def sga():
        out_s = get(["SellingGeneralAndAdministrativeExpense"])
        if out_s:
            return out_s
        sell = get(["SellingAndMarketingExpense"])
        ga = get(["GeneralAndAdministrativeExpense"])
        return {e: sell[e] + ga[e] for e in sell if e in ga}

    rows = [get(REV_TAGS), get(AR_TAGS), gross_profit(), get(["AssetsCurrent"]),
            get(["PropertyPlantAndEquipmentNet"]), get(["Assets"]), get(DA_TAGS),
            sga(), get(["LiabilitiesCurrent"]), long_term_debt(),
            get(["NetIncomeLoss", "ProfitLoss"]),
            get(["NetCashProvidedByUsedInOperatingActivities"])]
    ends = list(rows[5])[-2:]
    try:
        (r0, ar0, g0, ca0, p0, a0, d0, sg0, cl0, lt0, _, _), \
            (r1, ar1, g1, ca1, p1, a1, d1, sg1, cl1, lt1, ni, cfo) = \
            [[row.get(e, np.nan) for row in rows] for e in ends]
        m = (-4.84 + 0.920 * ((ar1 / r1) / (ar0 / r0)) + 0.528 * ((g0 / r0) / (g1 / r1))
             + 0.404 * ((1 - (ca1 + p1) / a1) / (1 - (ca0 + p0) / a0)) + 0.892 * (r1 / r0)
             + 0.115 * ((d0 / (d0 + p0)) / (d1 / (d1 + p1))) - 0.172 * ((sg1 / r1) / (sg0 / r0))
             + 4.679 * ((ni - cfo) / a1) - 0.327 * (((cl1 + lt1) / a1) / ((cl0 + lt0) / a0)))
    except (ValueError, ZeroDivisionError, KeyError, TypeError):
        return float("nan")
    return float(m) if np.isfinite(m) else float("nan")


def _cf_sbc(gaap: dict, asof: pd.Timestamp) -> tuple[float, float]:
    sbc_map = _cf_annual(gaap, CF_TAGS["sbc"], asof)
    ocf_map = _cf_annual(gaap, CF_TAGS["cfo"], asof)
    sbc = float(list(sbc_map.values())[-1]) if sbc_map else float("nan")
    ocf = float(list(ocf_map.values())[-1]) if ocf_map else float("nan")
    return sbc, ocf


def _hf_metrics(by_cik: dict[str, pd.DataFrame], cik: str, asof: pd.Timestamp) -> dict:
    """Fallback reconstruction from hf_wide for CIKs with no saved facts JSON."""
    out = {"beneish": float("nan"), "sbc": float("nan"),
           "ocf": float("nan"), "sbc_ratio": float("nan")}
    g = by_cik.get(cik)
    if g is None or g.empty:
        return out
    h = g[(g["filed_date"] <= asof) & (g["period_end"] <= asof)]
    if h.empty:
        return out
    by_period: dict[pd.Timestamp, dict[str, float]] = {}
    for r in h.sort_values(["period_end", "filed_date", "accepted_at", "version"],
                           kind="mergesort").itertuples(index=False):
        pe = r.period_end
        row = by_period.setdefault(pe, {})
        for col in FIELDS:
            v = getattr(r, col)
            if pd.notna(v) and np.isfinite(float(v)):
                row[col] = float(v)
    ends = sorted([pe for pe, row in by_period.items()
                   if np.isfinite(row.get("total_assets", np.nan))], reverse=True)
    if len(ends) >= 2:
        gap = (ends[0] - ends[1]).days
        if 330 <= gap <= 400:
            out["beneish"] = _beneish_m(by_period[ends[1]], by_period[ends[0]])
    sbc_ends = sorted([pe for pe, row in by_period.items()
                       if "operating_cash_flow" in row or "share_based_compensation" in row],
                      reverse=True)
    if sbc_ends:
        row = by_period[sbc_ends[0]]
        sbc = row.get("share_based_compensation", np.nan)
        ocf = row.get("operating_cash_flow", np.nan)
        out["sbc"] = float(sbc) if np.isfinite(sbc) else float("nan")
        out["ocf"] = float(ocf) if np.isfinite(ocf) else float("nan")
        if np.isfinite(sbc) and np.isfinite(ocf) and ocf > 0:
            out["sbc_ratio"] = float(sbc / ocf)
    return out


def _point_in_time_metrics(by_cik: dict[str, pd.DataFrame], cf_cache: dict,
                           cache: dict, cik: str | None, asof: pd.Timestamp) -> dict:
    """Point-in-time Beneish, SBC and OCF known at asof."""
    key = (cik, asof)
    if key in cache:
        return cache[key]
    out = {"beneish": float("nan"), "sbc": float("nan"),
           "ocf": float("nan"), "sbc_ratio": float("nan"),
           "b_source": "missing", "s_source": "missing"}
    if cik is None:
        cache[key] = out
        return out
    gaap = _load_cf(cik, cf_cache)
    if gaap is not None:
        b = _cf_beneish(gaap, asof)
        sbc, ocf = _cf_sbc(gaap, asof)
        if np.isfinite(b):
            out["beneish"], out["b_source"] = b, "companyfacts"
        if np.isfinite(sbc) and np.isfinite(ocf):
            out["sbc"], out["ocf"] = sbc, ocf
            out["s_source"] = "companyfacts"
     # Fill only missing values from hf_wide; companyfacts is the primary source.
    if not np.isfinite(out["beneish"]) or not (np.isfinite(out["sbc"]) and np.isfinite(out["ocf"])):
        hf = _hf_metrics(by_cik, cik, asof)
        if not np.isfinite(out["beneish"]) and np.isfinite(hf["beneish"]):
            out["beneish"], out["b_source"] = hf["beneish"], "hf_wide"
        if not (np.isfinite(out["sbc"]) and np.isfinite(out["ocf"])) and np.isfinite(hf["sbc"]) and np.isfinite(hf["ocf"]):
            out["sbc"], out["ocf"], out["s_source"] = hf["sbc"], hf["ocf"], "hf_wide"
    if np.isfinite(out["sbc"]) and np.isfinite(out["ocf"]) and out["ocf"] > 0:
        out["sbc_ratio"] = float(out["sbc"] / out["ocf"])
    cache[key] = out
    return out


def _attach_metrics(raw: pd.DataFrame, universe: str,
                    by_cik: dict[str, pd.DataFrame], cf_cache: dict,
                    metrics_cache: dict) -> tuple[pd.DataFrame, dict]:
    raw = raw.copy()
    raw["ticker"] = raw["ticker"].astype(str).str.upper()
    raw["date"] = pd.to_datetime(raw["date"], errors="coerce")
    raw["year"] = pd.to_numeric(raw["year"], errors="coerce").astype(int)
    uni = raw.drop_duplicates(["ticker", "year"]).copy()
    bad = uni["date"].isna()
    if bad.any():
        uni.loc[bad, "date"] = pd.to_datetime(
            uni.loc[bad, "year"].astype(str) + "-07-01", errors="coerce")
    members = fg._read_members(universe)
    ciks, map_info = fg._map_ciks(uni, members)
    uni["_cik"] = ciks.map(lambda x: _norm_cik(x) if np.isfinite(x) else None)
    vals = [_point_in_time_metrics(by_cik, cf_cache, metrics_cache, cik, pd.Timestamp(dt))
            for cik, dt in zip(uni["_cik"], uni["date"])]
    uni["_beneish"] = [v["beneish"] for v in vals]
    uni["_sbc"] = [v["sbc"] for v in vals]
    uni["_ocf"] = [v["ocf"] for v in vals]
    uni["_sbc_ratio"] = [v["sbc_ratio"] for v in vals]
    uni["_b_source"] = [v["b_source"] for v in vals]
    uni["_s_source"] = [v["s_source"] for v in vals]
    out = pd.DataFrame({
        "ticker": uni["ticker"].to_numpy(),
        "year": uni["year"].to_numpy(),
        "_cik": uni["_cik"].to_numpy(),
        "_beneish": uni["_beneish"].to_numpy(),
        "_sbc": uni["_sbc"].to_numpy(),
        "_ocf": uni["_ocf"].to_numpy(),
        "_sbc_ratio": uni["_sbc_ratio"].to_numpy(),
        "_b_source": uni["_b_source"].to_numpy(),
        "_s_source": uni["_s_source"].to_numpy(),
    })
    return out, map_info


def _baseline_holdings(d: pd.DataFrame, frozen: pd.Series) -> set[tuple[str, int]]:
    held: set[tuple[str, int]] = set()
    tmp = d.assign(_score=frozen)
    for y in sorted(tmp["year"].astype(int).unique()):
        w = tmp[(tmp["year"].astype(int) == y) & tmp["fwd"].notna()]
        w = w[w["_score"].notna()]
        if len(w) < 8:
            continue
        k = max(2, int(len(w) * 0.20))
        if k < 8:
            continue
        for r in w.nlargest(k, "_score").itertuples():
            held.add((str(r.ticker).upper(), int(r.year)))
    return held


def _condition_masks(d: pd.DataFrame, is_fin: pd.Series) -> dict[str, dict]:
    b = pd.to_numeric(d["_beneish"], errors="coerce")
    sbc = pd.to_numeric(d["_sbc"], errors="coerce")
    ocf = pd.to_numeric(d["_ocf"], errors="coerce")
    ratio = pd.to_numeric(d["_sbc_ratio"], errors="coerce")
    fin_ok = is_fin.fillna(False)
    b_ok = b.notna()
    b_red_pass = fin_ok | (b_ok & (b <= -1.78))
    b_watch_pass = fin_ok | (b_ok & (b <= -2.22))
    sbc_avail = sbc.notna() & ocf.notna()
    sbc_ratio_ok = sbc_avail & (ocf > 0) & ratio.notna()
    neg_ocf_sbc = sbc_avail & (ocf <= 0) & (sbc > 0)
    no_ocf_no_sbc = sbc_avail & (ocf <= 0) & (sbc <= 0)
    sbc20 = sbc_ratio_ok & (ratio <= 0.20) | no_ocf_no_sbc
    sbc10 = sbc_ratio_ok & (ratio <= 0.10) | no_ocf_no_sbc
    # actual failure vs unavailable input, for reporting
    b_red_actual = (~fin_ok) & b_ok & (b > -1.78)
    b_watch_actual = (~fin_ok) & b_ok & (b > -2.22)
    b_missing = (~fin_ok) & ~b_ok
    sbc20_actual = (sbc_ratio_ok & (ratio > 0.20)) | neg_ocf_sbc
    sbc10_actual = (sbc_ratio_ok & (ratio > 0.10)) | neg_ocf_sbc
    sbc_missing = ~sbc_avail
    return {
        "Frozen mix baseline": {
            "mask": pd.Series(True, index=d.index), "fill": 100.0,
            "actual": 0, "missing": 0, "desc": "no gate"},
        "Beneish > -1.78 block (red flag, strict)": {
            "mask": b_red_pass.fillna(False),
            "fill": float((fin_ok | b_ok).mean() * 100.0),
            "actual": int(b_red_actual.sum()), "missing": int(b_missing.sum()),
            "desc": "non-financial fail if M > -1.78; missing fails"},
        "Beneish > -2.22 block (watch, strict)": {
            "mask": b_watch_pass.fillna(False),
            "fill": float((fin_ok | b_ok).mean() * 100.0),
            "actual": int(b_watch_actual.sum()), "missing": int(b_missing.sum()),
            "desc": "non-financial fail if M > -2.22; missing fails"},
        "SBC/OCF > 20% block (strict)": {
            "mask": sbc20.fillna(False), "fill": float(sbc_avail.mean() * 100.0),
            "actual": int(sbc20_actual.sum()), "missing": int(sbc_missing.sum()),
            "desc": "fail if stock pay > 20% of operating cash flow; OCF<=0 with SBC>0 fails; missing fails"},
        "SBC/OCF > 10% block (strict)": {
            "mask": sbc10.fillna(False), "fill": float(sbc_avail.mean() * 100.0),
            "actual": int(sbc10_actual.sum()), "missing": int(sbc_missing.sum()),
            "desc": "same at 10%"},
        "Combined Beneish > -1.78 or SBC > 20% (strict)": {
            "mask": (b_red_pass & sbc20).fillna(False),
            "fill": float(((fin_ok | b_ok) & sbc_avail).mean() * 100.0),
            "actual": int(((~fin_ok & b_ok & (b > -1.78)) | sbc20_actual).sum()),
            "missing": int((~b_red_pass | ~sbc_avail).sum()),
            "desc": "both gates must pass; financials exempt Beneish only; missing fails"},
        "Combined Beneish > -1.78 or SBC > 10% (strict)": {
            "mask": (b_red_pass & sbc10).fillna(False),
            "fill": float(((fin_ok | b_ok) & sbc_avail).mean() * 100.0),
            "actual": int(((~fin_ok & b_ok & (b > -1.78)) | sbc10_actual).sum()),
            "missing": int((~b_red_pass | ~sbc_avail).sum()),
            "desc": "both gates at 10% SBC sensitivity; missing fails"},
        "Beneish > -1.78 block (missing allowed)": {
            "mask": (~b_red_actual).fillna(False),
            "fill": float((fin_ok | b_ok).mean() * 100.0),
            "actual": int(b_red_actual.sum()), "missing": 0,
            "desc": "missing passes; financials exempt"},
        "SBC/OCF > 20% block (missing allowed)": {
            "mask": (~sbc20_actual).fillna(False),
            "fill": float(sbc_avail.mean() * 100.0),
            "actual": int(sbc20_actual.sum()), "missing": 0,
            "desc": "missing passes"},
        "SBC/OCF > 10% block (missing allowed)": {
            "mask": (~sbc10_actual).fillna(False),
            "fill": float(sbc_avail.mean() * 100.0),
            "actual": int(sbc10_actual.sum()), "missing": 0,
            "desc": "missing passes"},
        "Combined Beneish > -1.78 or SBC > 20% (missing allowed)": {
            "mask": (~(b_red_actual | sbc20_actual)).fillna(False),
            "fill": float(((fin_ok | b_ok) & sbc_avail).mean() * 100.0),
            "actual": int((b_red_actual | sbc20_actual).sum()), "missing": 0,
            "desc": "missing passes; financials exempt Beneish"},
        "Combined Beneish > -1.78 or SBC > 10% (missing allowed)": {
            "mask": (~(b_red_actual | sbc10_actual)).fillna(False),
            "fill": float(((fin_ok | b_ok) & sbc_avail).mean() * 100.0),
            "actual": int((b_red_actual | sbc10_actual).sum()), "missing": 0,
            "desc": "missing passes; financials exempt Beneish"},
    }


def _stats(res: dict, mask: pd.Series, d: pd.DataFrame, frozen: pd.Series,
           held: set[tuple[str, int]], is_fin: pd.Series, info: dict) -> dict:
    s = res.get("summary") or {}
    if not res.get("rows") or s.get("years", 0) == 0:
        return {"name": info.get("name", ""), "testable": False,
                "years": 0, "skipped": s.get("skipped", 0),
                "fill": info.get("fill", float("nan")),
                "gate_pass": float(mask.mean() * 100.0) if len(mask) else float("nan")}
    blocked = ~mask.fillna(False)
    held_mask = d.apply(lambda r: (str(r["ticker"]).upper(), int(r["year"])) in held, axis=1)
    hb = d[held_mask & blocked]
    return {
        "name": info.get("name", ""), "testable": True,
        "years": s.get("years", 0), "skipped": s.get("skipped", 0),
        "fill": info.get("fill", float("nan")),
        "gate_pass": float(mask.mean() * 100.0),
        "avg_eligible": s.get("avg_eligible_n", float("nan")),
        "avg_holdings": s.get("avg_holdings", float("nan")),
        "mean": s.get("mean_spread", float("nan")),
        "mean_all": s.get("mean_spread_all", float("nan")),
        "comp": s.get("compounded_spread", float("nan")),
        "hit": s.get("hit_rate", float("nan")),
        "worst": s.get("worst_year_net", float("nan")),
        "worst_year": s.get("worst_year", ""),
        "down": s.get("down_capture", float("nan")),
        "first": s.get("first_half", float("nan")),
        "second": s.get("second_half", float("nan")),
        "t": s.get("t", float("nan")), "p": s.get("p", float("nan")),
        "blocked": int(blocked.sum()),
        "fin_blocked": int((blocked & is_fin.fillna(False)).sum()),
        "nonfin_blocked": int((blocked & ~is_fin.fillna(False)).sum()),
        "held_blocked": int(len(hb)),
        "held_tickers": ", ".join(sorted(set(hb["ticker"].astype(str).str.upper()))) if len(hb) else "",
        "actual": info.get("actual", 0), "missing": info.get("missing", 0),
        "frozen_eligible_blocked": int((blocked & frozen.notna()).sum()),
        "skipped_years": s.get("skipped_years", []),
        "desc": info.get("desc", ""),
    }


def _validate_scan(by_cik: dict[str, pd.DataFrame], cf_cache: dict,
                   metrics_cache: dict) -> dict:
    """Compare with the current scan on the fixed overlap covered by panel data."""
    scan = pd.read_csv(SCAN, usecols=["Ticker", "CIK", "Sector", "Entity Type",
                                      "Beneish M-Score", "SEC SBC %"],
                       low_memory=False)
    scan["ticker"] = scan["Ticker"].astype(str).str.upper()
    scan["_cik"] = scan["CIK"].map(_norm_cik)
    covered = set(by_cik) | {c for c, v in cf_cache.items() if v is not None}
    b_rows = scan[scan["Beneish M-Score"].notna() & scan["_cik"].isin(covered)]
    b_cmp = b_match = b_miss = 0
    b_src = {"companyfacts": [0, 0], "hf_wide": [0, 0]}
    b_diffs, b_examples = [], []
    for _, row in b_rows.iterrows():
        b_cmp += 1
        want = float(row["Beneish M-Score"])
        m = _point_in_time_metrics(by_cik, cf_cache, metrics_cache, row["_cik"], ASOF_SCAN)
        got = m["beneish"]
        if not np.isfinite(got):
            b_miss += 1
            if len(b_examples) < 6:
                b_examples.append((row["ticker"], None, round(want, 2), "missing"))
            continue
        diff = got - want
        b_diffs.append(diff)
        src = m["b_source"] if m["b_source"] in b_src else "hf_wide"
        b_src[src][0] += 1
        ok = abs(diff) <= 0.011
        if ok:
            b_match += 1
            b_src[src][1] += 1
        elif abs(diff) > 0.011 and len(b_examples) < 6:
            b_examples.append((row["ticker"], round(got, 2), round(want, 2), round(diff, 2), src))
    s_rows = scan[scan["SEC SBC %"].notna() & scan["_cik"].isin(covered)]
    s_cmp = s_match = s_miss = 0
    s_src = {"companyfacts": [0, 0], "hf_wide": [0, 0]}
    s_diffs, s_examples = [], []
    for _, row in s_rows.iterrows():
        s_cmp += 1
        m = _point_in_time_metrics(by_cik, cf_cache, metrics_cache, row["_cik"], ASOF_SCAN)
        sbc, ocf = m["sbc"], m["ocf"]
        want = round(float(row["SEC SBC %"]), 1)
        if not (np.isfinite(sbc) and np.isfinite(ocf)):
            s_miss += 1
            if len(s_examples) < 6:
                s_examples.append((row["ticker"], None, want, "missing"))
            continue
        val = round(sbc / ocf * 100.0, 1) if ocf > 0 else float("nan")
        if not np.isfinite(val):
            s_miss += 1
            if len(s_examples) < 6:
                s_examples.append((row["ticker"], None, want, "neg OCF"))
            continue
        diff = val - want
        s_diffs.append(diff)
        src = m["s_source"] if m["s_source"] in s_src else "hf_wide"
        s_src[src][0] += 1
        if abs(diff) <= 0.11:
            s_match += 1
            s_src[src][1] += 1
        elif len(s_examples) < 6:
            s_examples.append((row["ticker"], val, want, round(diff, 1), src))
    return {
        "n_scan": len(scan),
        "covered_ciks": len(covered),
        "beneish_compared": b_cmp, "beneish_match": b_match,
        "beneish_missing": b_miss, "beneish_source": b_src,
        "beneish_median_abs": round(float(np.median(np.abs(b_diffs))), 3) if b_diffs else float("nan"),
        "beneish_examples": b_examples,
        "sbc_compared": s_cmp, "sbc_match": s_match,
        "sbc_missing": s_miss, "sbc_source": s_src,
        "sbc_median_abs": round(float(np.median(np.abs(s_diffs))), 2) if s_diffs else float("nan"),
        "sbc_examples": s_examples,
    }


def _fmt(r: dict, name: str) -> str:
    if not r.get("testable"):
        return (f"| {name} | 0 | {r.get('fill', float('nan')):.1f} | "
                f"{r.get('gate_pass', float('nan')):.1f} | — | — | — | — | — | — | — | — | — | — | — | — |")
    return (
        f"| {name} | {r['years']} | {r['fill']:.1f} | {r['gate_pass']:.1f} | "
        f"{r['avg_eligible']:.1f} | {r['avg_holdings']:.1f} | {r['mean']:+.2f} | "
        f"{r['mean_all']:+.2f} | {r['comp']:+.2f} | {r['hit']:.1f} | "
        f"{r['worst']:+.2f} ({r['worst_year']}) | {r['down']:.2f} | "
        f"{r['first']:+.2f}/{r['second']:+.2f} | {r['t']:.2f} | {r['p']:.3f} | "
        f"{r['held_blocked']} |"
    )


def main() -> None:
    by_cik = _load_hf_wide()
    print(f"hf_wide annual rows loaded: {sum(len(g) for g in by_cik.values()):,}; "
          f"CIKs {len(by_cik):,}")
    cf_cache: dict = {}
    metrics_cache: dict = {}

    all_out: dict[str, dict] = {}
    for universe, path in PANELS.items():
        raw = pd.read_csv(path)
        scan = pd.read_csv(SCAN, usecols=["Ticker", "Sector", "Industry"], low_memory=False)
        sectors = pd.read_csv(ROOT / "data" / "sectors.csv")
        sp6cur = pd.read_csv(ROOT / "data" / "sp600_membership.csv")
        sp6pit = pd.read_csv(ROOT / "data" / "sp600_membership_pit.csv")
        fin_info = fg._load_classification(
            set(raw["ticker"].astype(str)), scan, sectors, sp6cur, sp6pit)
        fin = fin_info["fin"]
        metrics, map_info = _attach_metrics(raw, universe, by_cik, cf_cache, metrics_cache)
        d = ms.load(path)
        d["ticker"] = d["ticker"].astype(str).str.upper()
        d["year"] = pd.to_numeric(d["year"], errors="coerce").astype(int)
        d = d.merge(metrics, on=["ticker", "year"], how="left")
        d["_fin"] = d["ticker"].isin(fin)
        frozen = cb.score(d, cb.FROZEN, rank_by_year=True)
        held = _baseline_holdings(d, frozen)
        masks = _condition_masks(d, d["_fin"])
        rows = []
        results = {}
        for name, info in masks.items():
            res = bp.run_condition(d, frozen, info["mask"])
            info = {**info, "name": name}
            st = _stats(res, info["mask"], d, frozen, held, d["_fin"], info)
            st["name"] = name
            rows.append(st)
            results[name] = res
        all_out[universe] = {
            "rows": len(d), "names": int(d["ticker"].nunique()),
            "years": f"{int(d['year'].min())}-{int(d['year'].max())}",
            "fin_rows": int(d["_fin"].sum()),
            "beneish_covered": int((d["_fin"] | d["_beneish"].notna()).sum()),
            "sbc_covered": int(d["_sbc"].notna().sum()),
            "cik_mapped": int(d["_cik"].notna().sum()),
            "b_source": d["_b_source"].value_counts().to_dict() if "_b_source" in d else {},
            "s_source": d["_s_source"].value_counts().to_dict() if "_s_source" in d else {},
            "map_info": map_info,
            "stats": rows,
        }
        print(f"\n=== {universe.upper()} ({len(d)} rows, {d['ticker'].nunique()} names, "
              f"{d['year'].min()}-{d['year'].max()}; financial rows {int(d['_fin'].sum())}) ===")
        print(f"CIK mapped {int(d['_cik'].notna().sum())}/{len(d)}; "
              f"Beneish covered {int((d['_fin'] | d['_beneish'].notna()).sum())}/{len(d)}; "
              f"SBC/OCF covered {int(d['_sbc'].notna().sum())}/{len(d)}")
        print("Beneish sources:", all_out[universe]["b_source"],
              "SBC sources:", all_out[universe]["s_source"])
        print("| condition | yrs | input fill% | pass% | avgElig | hold | mean | meanAll | comp | hit% | worst | down | 1st/2nd | t | p | held blocked |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|")
        for st in rows:
            print(_fmt(st, st["name"]))
        print("\nBlock breakdown (strict and missing-allowed):")
        print("| condition | actual | missing | frozen eligible blocked | held blocked | held tickers | fin blocked | nonfin blocked | skipped yrs |")
        print("|---|---:|---:|---:|---:|---|---:|---:|---|")
        for st in rows:
            if not st.get("testable"):
                continue
            # omitted frozen-eligible count from _stats; recompute via mask not exposed here
            print(f"| {st['name']} | {st['actual']} | {st['missing']} | {st['frozen_eligible_blocked']} | "
                  f"{st['held_blocked']} | {st['held_tickers'] or '—'} | {st['fin_blocked']} | "
                  f"{st['nonfin_blocked']} | {st['skipped']} |")
        # selected skipped-year detail for the primary combined strict gate
        main_name = "Combined Beneish > -1.78 or SBC > 20% (strict)"
        res = results[main_name]
        print(f"\n{universe} {main_name}: skipped {res['summary'].get('skipped', 0)}; "
              f"skipped years {res['summary'].get('skipped_years', [])}")

    scan_val = _validate_scan(by_cik, cf_cache, metrics_cache)
    print("\n=== VALIDATION SUMMARY ===")
    print(scan_val)


if __name__ == "__main__":
    main()
