#!/usr/bin/env python3
"""Fair-value method tests for REITs and financial companies.

Research only. Reads saved scan data and cached SEC company facts.
Writes:
  reports/fair_value_research/reits_methods.csv
  reports/fair_value_research/financials_methods.csv
  reports/fair_value_research/reits_financials_summary.json
and prints a summary. Use --check for hand-worked examples.

Rules:
- Current cross-section only. No frozen score, panel or app file is changed.
- Latest annual 10-K/20-F/40-F facts. Balance-sheet items are matched to the
  latest annual flow date within 60 days.
- Current price, shares, beta and risk-free rate come from the saved scan.
- Every assumption is named in the output columns and in the report.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
CACHE = ROOT / "cache"
OUT = ROOT / "reports" / "fair_value_research"
OUT.mkdir(parents=True, exist_ok=True)

ERP = 0.050          # equity risk premium, assumed
GROWTH = 0.025       # long-run nominal growth, assumed
DDM_G1 = 0.040       # first 5 years of the two-stage DDM
DDM_YEARS = 5
MAX_GAP_FLOW = 60    # days: a flow tag must be in the same fiscal year as the anchor
MAX_GAP_INST = 60    # days: a balance-sheet tag must match the fiscal year end
DIV_FALLBACK = 0.0

# Illustrative sector cap rates (not appraisals). Shown as assumptions only.
CAP_RATES = {
    "REIT - Retail": 0.065,
    "REIT - Industrial": 0.055,
    "REIT - Residential": 0.055,
    "REIT - Office": 0.075,
    "REIT - Hotel & Motel": 0.080,
    "REIT - Healthcare Facilities": 0.065,
    "REIT - Specialty": 0.060,
    "REIT - Diversified": 0.065,
}
DEFAULT_CAP_RATE = 0.065

UNIT_PREFS = {
    "money": ("USD",),
    "per_share": ("USD/shares", "USD/share"),
    "shares": ("shares",),
}


def num(v):
    try:
        f = float(v)
        return f if np.isfinite(f) else np.nan
    except (TypeError, ValueError):
        return np.nan


def _pick_rows(obj, kind):
    units = obj.get("units", {}) if isinstance(obj, dict) else {}
    for unit in UNIT_PREFS[kind]:
        if unit in units:
            return units[unit]
    # Fall back to the first unit present. Some filers use a different label.
    for rows in units.values():
        return rows
    return []


def annual_series(d, tag, kind="money", ns="us-gaap"):
    """{end_date: (value, filed_date)} for annual filings of one XBRL tag.

    Duration facts (flows) must cover 330-400 days. Instant facts (balances)
    have no start date. When the same end date was filed more than once, the
    latest filed value wins. Only 10-K / 20-F / 40-F annual filings are used.
    """
    obj = d.get("facts", {}).get(ns, {}).get(tag)
    if not obj:
        return {}
    rows = _pick_rows(obj, kind)
    vals: dict[str, tuple[float, str]] = {}
    for x in rows:
        if not str(x.get("form", "")).startswith(("10-K", "20-F", "40-F")):
            continue
        end = x.get("end")
        if not end or "val" not in x:
            continue
        if x.get("start"):
            try:
                days = (pd.Timestamp(end) - pd.Timestamp(x["start"])).days
            except (TypeError, ValueError):
                continue
            if not (330 <= days <= 400):
                continue
        try:
            val = float(x["val"])
        except (TypeError, ValueError):
            continue
        filed = str(x.get("filed", ""))
        prev = vals.get(end)
        if prev is None or filed >= prev[1]:
            vals[end] = (val, filed)
    return dict(sorted(vals.items()))


def latest_near(d, tags, anchor, kind="money", instant=False, max_gap=None):
    """Newest value among `tags` close to `anchor`, respecting tag priority.

    Returns (value, end, filed, tag) or None. Ties on end date keep the earlier
    tag in the priority list. If no value is within max_gap, return None.
    """
    if not anchor:
        return None
    gap = max_gap if max_gap is not None else (MAX_GAP_INST if instant else MAX_GAP_FLOW)
    anchor_ts = pd.Timestamp(anchor)
    best = None
    for tag in tags:
        s = annual_series(d, tag, kind=kind, ns="dei" if tag.startswith("Entity") else "us-gaap")
        if not s:
            continue
        cands = []
        for end, (val, filed) in s.items():
            try:
                diff = abs((pd.Timestamp(end) - anchor_ts).days)
            except (TypeError, ValueError):
                continue
            if diff <= gap:
                cands.append((abs((pd.Timestamp(end) - anchor_ts).days), end, val, filed, tag))
        if not cands:
            continue
        # prefer the closest end date; for a tie prefer the later end, then tag priority
        cands.sort(key=lambda z: (z[0], -pd.Timestamp(z[1]).value))
        diff, end, val, filed, tag = cands[0]
        # choose the candidate with the newest end date; tie -> first tag
        if best is None or pd.Timestamp(end) > pd.Timestamp(best[1]):
            best = (val, end, filed, tag)
    return best


def previous_value(d, tags, anchor, kind="money", instant=False, priority_first=True):
    """Latest annual value before `anchor` (at least 180 days earlier)."""
    if not anchor:
        return None
    anchor_ts = pd.Timestamp(anchor)
    best = None
    for tag in tags:
        s = annual_series(d, tag, kind=kind, ns="dei" if tag.startswith("Entity") else "us-gaap")
        for end, (val, filed) in s.items():
            try:
                delta = (anchor_ts - pd.Timestamp(end)).days
            except (TypeError, ValueError):
                continue
            if 180 <= delta <= 800:
                if best is None or pd.Timestamp(end) > pd.Timestamp(best[1]):
                    best = (val, end, filed, tag)
    return best


def first_tag_value(d, tags, anchor, kind="money", instant=False, max_gap=None):
    """Best fresh value near the anchor. Newest end date wins; tag priority breaks ties.

    Tag priority must not pick an older year's figure when a lower-priority tag
    has the current year. That happened with a stale net-income tag.
    """
    cands = []
    for i, tag in enumerate(tags):
        got = latest_near(d, [tag], anchor, kind=kind, instant=instant, max_gap=max_gap)
        if got is not None and np.isfinite(got[0]):
            cands.append((got, i))
    if not cands:
        return None
    # newest period end; for the same end keep the earlier (higher-priority) tag
    cands.sort(key=lambda z: (-pd.Timestamp(z[0][1]).value, z[1]))
    return cands[0][0]


PREF_TAGS = ["PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount",
             "PreferredStockValue", "PreferredStockValueOutstanding",
             "PreferredStockLiquidationPreferenceValue"]


def preferred_total(d, anchor):
    """Preferred claim: carrying value, with liquidation fallback when tiny."""
    vals = {}
    for tag in PREF_TAGS:
        got = latest_near(d, [tag], anchor, kind="money", instant=True)
        if got is not None and np.isfinite(got[0]) and got[0] >= 0:
            vals[tag] = float(got[0])
    if not vals:
        return 0.0
    carrying = [v for t, v in vals.items() if t != "PreferredStockLiquidationPreferenceValue"]
    liq = vals.get("PreferredStockLiquidationPreferenceValue", np.nan)
    if carrying:
        c = max(carrying)
        if np.isfinite(liq) and c < 0.5 * liq:
            return max(c, liq)
        return c
    return max(vals.values())


def quarterly_dps_year(d, anchor):
    """Sum four quarterly common dividends per share ending at the fiscal year."""
    if not anchor:
        return np.nan
    end_ts = pd.Timestamp(anchor)
    start_ts = end_ts - pd.Timedelta(days=370)
    best = {}
    for tag in ("CommonStockDividendsPerShareDeclared", "CommonStockDividendsPerShareCashPaid"):
        obj = d.get("facts", {}).get("us-gaap", {}).get(tag)
        if not obj:
            continue
        for x in _pick_rows(obj, "per_share"):
            if not str(x.get("form", "")).startswith(("10-K", "10-Q", "20-F", "40-F")):
                continue
            end, start = x.get("end"), x.get("start")
            if not end or not start or "val" not in x:
                continue
            try:
                e, s = pd.Timestamp(end), pd.Timestamp(start)
            except (TypeError, ValueError):
                continue
            days = (e - s).days
            if not (60 <= days <= 115) or not (start_ts < e <= end_ts + pd.Timedelta(days=5)):
                continue
            key = (s.date().isoformat(), e.date().isoformat())
            filed = str(x.get("filed", ""))
            val = num(x.get("val"))
            if not np.isfinite(val):
                continue
            if key not in best or filed >= best[key][1]:
                best[key] = (val, filed)
        if len(best) >= 3:
            break
    if len(best) < 3:
        return np.nan
    return float(sum(v[0] for v in best.values()))


def cost_of_equity(row):
    rf = num(row.get("Risk: RF %"))
    if not np.isfinite(rf):
        rf = 4.5
    beta = num(row.get("Beta"))
    if not np.isfinite(beta) or beta <= 0:
        beta = 1.0
    return rf / 100.0 + beta * ERP, beta, rf / 100.0


def ddm_values(dps, r, g1=DDM_G1, g2=GROWTH, years=DDM_YEARS):
    """Gordon DDM and a 5-year two-stage DDM. Both need positive DPS and r>g."""
    if not (np.isfinite(dps) and dps > 0 and np.isfinite(r) and r > g2 + 0.005):
        return np.nan, np.nan
    gordon = dps * (1.0 + g2) / (r - g2)
    pv = 0.0
    d = dps
    for t in range(1, years + 1):
        d *= (1.0 + g1)
        pv += d / (1.0 + r) ** t
    terminal = d * (1.0 + g2) / ((r - g2) * (1.0 + r) ** years)
    return gordon, pv + terminal


def read_scan():
    sc = pd.read_csv(SCAN, low_memory=False)
    sc["CIK_int"] = pd.to_numeric(sc["CIK"], errors="coerce")
    # Keep common corporations only. Preferred/secondary tickers share a CIK with
    # the common stock and would duplicate the same company.
    sc = sc[sc["Entity Type"] == "Corporation"].copy()
    for c in ("Price", "Shares Out", "P/E", "P/B", "Fair Value", "Div Yield %", "Beta",
              "Risk: RF %", "ROE %", "Payout %", "Debt / Equity", "Net Cash / Sh ($)",
              "Market Cap", "EV / EBIT", "FCF/EV %"):
        if c in sc.columns:
            sc[c] = pd.to_numeric(sc[c], errors="coerce")
    sc = sc[sc["CIK_int"].notna()].copy()
    sc["CIK_int"] = sc["CIK_int"].astype(int)
    # One row per CIK, keep the common share class with the most shares.
    sc["_shares_sort"] = sc["Shares Out"].fillna(0)
    sc = sc.sort_values("_shares_sort", ascending=False).drop_duplicates("CIK_int", keep="first")
    sc["facts_path"] = sc["CIK_int"].map(lambda c: CACHE / f"facts_{c:010d}.json")
    sc["has_facts"] = sc["facts_path"].map(lambda p: p.exists())
    return sc


def classify_re(row):
    ind = str(row.get("Industry", ""))
    if ind == "REIT - Mortgage":
        return "Mortgage REIT"
    if ind.startswith("REIT"):
        return "Equity REIT"
    return "Other real estate"


def classify_fin(row):
    ind = str(row.get("Industry", ""))
    if ind.startswith("Banks"):
        return "Banks"
    if ind == "Insurance Brokers" or ind.startswith("Insurance Brokers"):
        return "Insurance Brokers"
    if ind.startswith("Insurance"):
        return "Insurance"
    if ind == "Asset Management":
        return "Asset Managers"
    if ind in ("Capital Markets", "Financial Data & Stock Exchanges", "Financial Conglomerates"):
        return "Capital Markets"
    if ind in ("Credit Services", "Mortgage Finance"):
        return "Consumer/Mortgage Finance"
    return "Other Financial"


def extract_common(d, row):
    """Fields shared by REITs and financials, all aligned to the latest fiscal year."""
    price = num(row.get("Price"))
    shares = num(row.get("Shares Out"))
    # Anchor to the newest annual period found across all revenue / net income tags.
    # Do not stop at the first non-empty tag: some filers leave an old tag frozen
    # while reporting the current year under another tag.
    ni_tags = ["NetIncomeLossAvailableToCommonStockholdersBasic",
               "NetIncomeLossAvailableToCommonStockholdersDiluted", "NetIncomeLoss", "ProfitLoss"]
    anchor_ends = []
    for tags in (("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                  "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet",
                  "RevenuesNetOfInterestExpense", "InterestAndDividendIncomeOperating"),
                 tuple(ni_tags)):
        for tag in tags:
            s = annual_series(d, tag, kind="money")
            if s:
                anchor_ends.append(max(s))
    anchor = max(anchor_ends) if anchor_ends else None
    if not anchor:
        return None
    ni = first_tag_value(d, ni_tags, anchor)
    if ni is None:
        return None
    ni_val, fy_end, ni_filed, ni_tag = ni

    def inst(tags):
        got = first_tag_value(d, tags, anchor, kind="money", instant=True)
        return got

    equity = inst(["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"])
    goodwill = inst(["Goodwill"])
    intang = inst(["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"])
    goodwill_v = goodwill[0] if goodwill else 0.0
    intang_v = intang[0] if intang else 0.0
    pref_v = preferred_total(d, anchor)
    eq_v = equity[0] if equity else np.nan
    if eq_v is None or not np.isfinite(eq_v):
        return None
    # Consolidated equity includes noncontrolling interests. Remove them so
    # ROE and book value belong to common shareholders only.
    if equity and equity[3] == "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest":
        nci = latest_near(d, ["MinorityInterest"], anchor, kind="money", instant=True)
        if nci is None or not np.isfinite(nci[0]):
            return None
        eq_v -= float(nci[0])
    common_equity = eq_v - pref_v
    tce = common_equity - goodwill_v - intang_v
    bvps = common_equity / shares if (shares > 0) else np.nan
    tbvps = tce / shares if (shares > 0) else np.nan

    # Prior-year balance and prior-year net income, for average equity returns.
    prev_eq = previous_value(d, ["StockholdersEquity",
                                 "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
                             anchor, kind="money", instant=True)
    prev_pref_v = preferred_total(d, prev_eq[1]) if prev_eq else 0.0
    prev_eq_v = prev_eq[0] if prev_eq else np.nan
    if prev_eq and prev_eq[3] == "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest":
        prev_nci = latest_near(d, ["MinorityInterest"], prev_eq[1], kind="money", instant=True)
        if prev_nci is None or not np.isfinite(prev_nci[0]):
            prev_eq_v = np.nan
        else:
            prev_eq_v -= float(prev_nci[0])
    prev_common_eq = prev_eq_v - prev_pref_v if np.isfinite(prev_eq_v) else np.nan
    prev_gw = latest_near(d, ["Goodwill"], prev_eq[1], kind="money", instant=True) if prev_eq else None
    prev_int = latest_near(d, ["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"],
                           prev_eq[1], kind="money", instant=True) if prev_eq else None
    prev_tce = (prev_common_eq - (prev_gw[0] if prev_gw else 0.0) - (prev_int[0] if prev_int else 0.0)
                if np.isfinite(prev_common_eq) else np.nan)
    prev_ni = previous_value(d, ni_tags, anchor, kind="money", instant=False)
    avg_common_eq = ((common_equity + prev_common_eq) / 2.0
                     if np.isfinite(prev_common_eq) else common_equity)
    avg_tce = ((tce + prev_tce) / 2.0 if np.isfinite(prev_tce) else tce)
    # ROE uses this year's net income over average common equity (not average net
    # income: a prior-year loss would distort a profitable current year).
    roe = ni_val / avg_common_eq if (np.isfinite(avg_common_eq) and avg_common_eq > 0) else np.nan
    rotce = ni_val / avg_tce if (np.isfinite(avg_tce) and avg_tce > 0) else np.nan

    eps_fact = latest_near(d, ["EarningsPerShareDiluted", "EarningsPerShareBasic"], anchor,
                           kind="per_share")
    eps_scan = price / num(row.get("P/E")) if (price > 0 and num(row.get("P/E")) > 0) else np.nan
    eps = eps_fact[0] if eps_fact and np.isfinite(eps_fact[0]) else eps_scan

    # Dividend per share. Prefer annual cash paid or declared, then the sum of
    # quarterly common DPS, then common-only cash dividends / shares, then the
    # scan yield. Never fall back to total dividends (which include preferred).
    dps_got = first_tag_value(d, ["CommonStockDividendsPerShareCashPaid",
                                  "CommonStockDividendsPerShareDeclared"], anchor, kind="per_share")
    dps = dps_got[0] if dps_got else np.nan
    dps_src = dps_got[3] if dps_got else ""
    if not (np.isfinite(dps) and dps > 0):
        qdps = quarterly_dps_year(d, anchor)
        if np.isfinite(qdps) and qdps > 0:
            dps = qdps
            dps_src = "sum of quarterly common DPS"
    if not (np.isfinite(dps) and dps > 0):
        div_total = latest_near(d, ["PaymentsOfDividendsCommonStock", "DividendsCommonStockCash"],
                                anchor, kind="money")
        if div_total and shares > 0 and div_total[0] > 0:
            dps = div_total[0] / shares
            dps_src = f"{div_total[3]}/shares"
    div_yield_scan = num(row.get("Div Yield %"))
    if not (np.isfinite(dps) and dps > 0) and price > 0 and np.isfinite(div_yield_scan) and div_yield_scan > 0:
        dps = price * div_yield_scan / 100.0
        dps_src = "scan yield x price (fallback)"
    if not (np.isfinite(dps) and dps > 0):
        dps = np.nan
    # Guard against a wrong XBRL dividend tag (for example a preferred or special
    # dividend). An implied yield above 50% is not a common annual dividend.
    if np.isfinite(dps) and price > 0 and dps / price > 0.50:
        if np.isfinite(div_yield_scan) and 0 < div_yield_scan <= 30:
            dps = price * div_yield_scan / 100.0
            dps_src = "scan yield x price (facts DPS rejected)"
        else:
            dps = np.nan
            dps_src = "facts DPS rejected (>50% yield)"

    r, beta, rf = cost_of_equity(row)
    return {
        "cik": int(row["CIK_int"]),
        "fy_end": fy_end,
        "ni": ni_val,
        "ni_tag": ni_tag,
        "equity": eq_v,
        "preferred": pref_v,
        "goodwill": goodwill_v,
        "intangibles": intang_v,
        "common_equity": common_equity,
        "tce": tce,
        "bvps": bvps,
        "tbvps": tbvps,
        "avg_common_equity": avg_common_eq,
        "avg_tce": avg_tce,
        "roe": roe,
        "rotce": rotce,
        "eps": eps,
        "dps": dps,
        "dps_source": dps_src,
        "beta": beta,
        "rf": rf,
        "ke": r,
        "price": price,
        "shares": shares,
        "market_cap": price * shares if (np.isfinite(price) and np.isfinite(shares)) else np.nan,
        "net_cash_ps": num(row.get("Net Cash / Sh ($)")),
        "div_yield_scan": div_yield_scan,
        "div_yield_facts": (dps / price * 100.0) if (np.isfinite(dps) and price > 0) else np.nan,
        "scan_fv": num(row.get("Fair Value")),
        "scan_pe": num(row.get("P/E")),
        "scan_pb": num(row.get("P/B")),
        "scan_roe_pct": num(row.get("ROE %")),
        "scan_payout_pct": num(row.get("Payout %")),
    }


def extract_reit(d, row):
    common = extract_common(d, row)
    if common is None:
        return None
    anchor = common["fy_end"]
    # FFO inputs.
    da = first_tag_value(d, ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
                             "DepreciationAmortizationAndAccretionNet", "Depreciation"], anchor)
    impairment = first_tag_value(d, ["ImpairmentOfRealEstate", "AssetImpairmentCharges",
                                     "ImpairmentOfLongLivedAssetsHeldForUse"], anchor)
    gain = first_tag_value(d, ["GainLossOnSaleOfProperties", "GainLossOnSaleOfPropertyPlantEquipment",
                               "GainsLossesOnSalesOfRealEstate"], anchor)
    da_v = da[0] if da else np.nan
    imp_v = impairment[0] if impairment else 0.0
    # Gains are usually positive; a loss is negative and increases FFO when subtracted.
    gain_v = gain[0] if gain else 0.0
    # D&A is required. Setting it to zero made FFO equal net income for names
    # that did not report the tag.
    ffo = common["ni"] + da_v + imp_v - gain_v if np.isfinite(da_v) else np.nan
    shares = common["shares"]
    ffo_ps = ffo / shares if shares > 0 else np.nan
    price = common["price"]

    # AFFO proxy: FFO less recurring capital improvements. We do not use property
    # acquisitions or development spending, because those are growth investment.
    capex_got = first_tag_value(d, ["PaymentsForCapitalImprovements", "PaymentsToAcquireProductiveAssets",
                                     "PaymentsToAcquirePropertyPlantAndEquipment"], anchor)
    capex = capex_got[0] if capex_got else np.nan
    capex_src = capex_got[3] if capex_got else ""
    sbc_got = first_tag_value(d, ["ShareBasedCompensation"], anchor)
    sbc = sbc_got[0] if sbc_got else np.nan
    if np.isfinite(capex) and capex >= 0:
        affo = ffo - capex
        affo_with_sbc = ffo - capex - sbc if np.isfinite(sbc) and sbc > 0 else np.nan
    else:
        affo = np.nan
        affo_with_sbc = np.nan
    affo_ps = affo / shares if (np.isfinite(affo) and shares > 0) else np.nan

    # EBITDA / NOI proxy for NAV and implied cap rate.
    # Priority: operating income + D&A; else revenue - costs + D&A; else FFO + interest + tax.
    opinc = first_tag_value(d, ["OperatingIncomeLoss"], anchor)
    revenue = first_tag_value(d, ["Revenues", "OperatingLeaseLeaseIncome", "RealEstateRevenueNet",
                                  "RevenueFromContractWithCustomerExcludingAssessedTax"], anchor)
    costs = first_tag_value(d, ["CostsAndExpenses", "OperatingExpenses"], anchor)
    rev_v = revenue[0] if revenue else np.nan
    if opinc:
        ebitda = opinc[0] + da_v
        ebitda_src = "OperatingIncomeLoss + D&A"
    else:
        # Pretax income + interest + D&A + impairment - property gains. This is a
        # rough EBITDA proxy: pretax income still holds other non-operating items.
        pretax = first_tag_value(d, ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                                     "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"], anchor)
        interest = first_tag_value(d, ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseOperating",
                                       "InterestExpenseBorrowings", "InterestExpenseDebt", "InterestExpenseLongTermDebt"], anchor)
        tax = first_tag_value(d, ["IncomeTaxExpenseBenefit"], anchor)
        if pretax and interest:
            ebitda = pretax[0] + interest[0] + da_v + imp_v - gain_v
            ebitda_src = "Pretax + interest + D&A + impairment - gain (proxy)"
        elif interest:
            ebitda = ffo + interest[0] + (tax[0] if tax else 0.0)
            ebitda_src = "FFO + interest + tax (rough fallback)"
        elif np.isfinite(rev_v) and costs:
            c = costs[0]
            ebitda = (rev_v + c if c < 0 else rev_v - c) + da_v
            ebitda_src = "Revenues - CostsAndExpenses + D&A (uncertain interest treatment)"
        else:
            ebitda = np.nan
            ebitda_src = ""
    if np.isfinite(ebitda) and ebitda <= 0:
        ebitda = np.nan
    # Net debt from scan net cash per share. Positive net cash means negative net debt.
    net_debt = (-common["net_cash_ps"] * shares
                if (np.isfinite(common["net_cash_ps"]) and shares > 0) else np.nan)
    ev = common["market_cap"] + net_debt if (np.isfinite(common["market_cap"]) and np.isfinite(net_debt)) else np.nan
    preferred = common["preferred"]
    if np.isfinite(ev) and np.isfinite(preferred):
        ev += preferred
    implied_cap = (ebitda / ev) if (np.isfinite(ebitda) and np.isfinite(ev) and ev > 0) else np.nan
    ind = str(row.get("Industry", ""))
    cap_rate = CAP_RATES.get(ind, DEFAULT_CAP_RATE)
    if np.isfinite(ebitda) and np.isfinite(net_debt) and shares > 0:
        nav_ebitda_ps = (ebitda / cap_rate - net_debt - preferred) / shares
    else:
        nav_ebitda_ps = np.nan
    # Book NAV proxy: common book equity per share (cost-based accounting, not appraisal NAV).
    nav_book_ps = common["bvps"]
    p_ffo = price / ffo_ps if (np.isfinite(price) and np.isfinite(ffo_ps) and ffo_ps > 0) else np.nan
    p_affo = price / affo_ps if (np.isfinite(price) and np.isfinite(affo_ps) and affo_ps > 0) else np.nan
    ddm_gordon, ddm_two = ddm_values(common["dps"], common["ke"])

    # Mortgage REIT spread proxy. Some filers tag net interest income directly
    # (InterestIncomeExpenseNet); others tag interest income and expense separately.
    nii_direct = first_tag_value(d, ["InterestIncomeExpenseNet"], anchor)
    interest_income = first_tag_value(d, ["InterestAndDividendIncomeOperating", "InterestIncomeOperating",
                                          "InterestIncomeDebtSecuritiesOperating"], anchor)
    interest_exp = first_tag_value(d, ["InterestExpense", "InterestExpenseOperating",
                                       "InterestExpenseDebt"], anchor)
    if nii_direct:
        net_interest = nii_direct[0]
        nii_source = nii_direct[3]
    elif interest_income and interest_exp:
        net_interest = interest_income[0] - interest_exp[0]
        nii_source = f"{interest_income[3]} - {interest_exp[3]}"
    else:
        net_interest = np.nan
        nii_source = ""
    net_interest_to_equity = (net_interest / common["avg_common_equity"]
                           if (np.isfinite(net_interest) and np.isfinite(common["avg_common_equity"])
                               and common["avg_common_equity"] > 0) else np.nan)

    asset_class = classify_re(row)
    # NAV/cap-rate and FFO multiples are for equity REITs; mortgage REITs are
    # lenders valued on book value, dividends and net interest spread.
    if asset_class == "Mortgage REIT":
        nav_ebitda_ps = np.nan
        implied_cap = np.nan
        p_nav_ebitda = np.nan
        p_ffo = np.nan
        p_affo = np.nan

    out = dict(common)
    out.update({
        "asset_class": asset_class,
        "industry": ind,
        "p_bvps": price / common["bvps"] if (np.isfinite(price) and np.isfinite(common["bvps"]) and common["bvps"] > 0) else np.nan,
        "p_tbvps": price / common["tbvps"] if (np.isfinite(price) and np.isfinite(common["tbvps"]) and common["tbvps"] > 0) else np.nan,
        "da": da_v,
        "da_source": da[3] if da else "",
        "impairment": imp_v,
        "impairment_source": impairment[3] if impairment else "",
        "gain_property": gain_v,
        "gain_source": gain[3] if gain else "",
        "ffo": ffo,
        "ffo_ps": ffo_ps,
        "p_ffo": p_ffo,
        "capex_recurring": capex,
        "capex_source": capex_src,
        "sbc": sbc,
        "affo": affo,
        "affo_ps": affo_ps,
        "p_affo": p_affo,
        "affo_with_sbc": affo_with_sbc,
        "ebitda_proxy": ebitda,
        "ebitda_source": ebitda_src,
        "net_debt": net_debt,
        "ev": ev,
        "implied_cap_rate": implied_cap,
        "cap_rate_assumption": cap_rate,
        "nav_ebitda_ps": nav_ebitda_ps,
        "nav_book_ps": nav_book_ps,
        "p_nav_ebitda": price / nav_ebitda_ps if (np.isfinite(price) and np.isfinite(nav_ebitda_ps) and nav_ebitda_ps > 0) else np.nan,
        "ddm_gordon": ddm_gordon,
        "ddm_two_stage": ddm_two,
        "interest_income": interest_income[0] if interest_income else np.nan,
        "interest_expense": interest_exp[0] if interest_exp else np.nan,
        "net_interest_income": net_interest,
        "nii_source": nii_source,
        "net_interest_to_equity": net_interest_to_equity,
    })
    return out


def extract_financial(d, row):
    common = extract_common(d, row)
    if common is None:
        return None
    anchor = common["fy_end"]
    r = common["ke"]
    g = GROWTH
    bvps = common["bvps"]
    tbvps = common["tbvps"]
    roe = common["roe"]
    if not np.isfinite(roe) and np.isfinite(common["scan_roe_pct"]):
        roe = common["scan_roe_pct"] / 100.0
    rotce = common["rotce"]
    # Tiny book equity can make ROE explode (shells, buyback-heavy firms).
    # Cap ROE at +/-50% for residual-income valuations, as the stock script does.
    roe_ri = float(np.clip(roe, -0.50, 0.50)) if np.isfinite(roe) else np.nan
    # Simple residual income / justified P/B: V = BV + (ROE - r)/(r - g) * BV.
    ri_simple = (bvps * (roe_ri - g) / (r - g)
                 if (np.isfinite(bvps) and bvps > 0 and np.isfinite(roe_ri) and r > g + 0.01) else np.nan)
    # 10-year residual-income fade to cost of equity. Uses payout if in the scan, else 40%.
    payout_pct = common["scan_payout_pct"]
    # Scan Payout % is in percent (JPM 25.8 means 25.8%). Allow 0-100%; use
    # the 40% fallback only when the input is missing or out of range.
    payout = payout_pct / 100.0 if (np.isfinite(payout_pct) and 0 <= payout_pct <= 100) else 0.40
    if np.isfinite(bvps) and bvps > 0 and np.isfinite(roe_ri) and r > 0.01:
        bv = bvps
        pv = bvps
        for t in range(1, 11):
            # linear fade from capped current ROE at t=1 to cost of equity at t=10
            roe_t = roe_ri + (r - roe_ri) * (t - 1) / 9.0
            eps_t = roe_t * bv
            div_t = max(0.0, payout * eps_t)
            ri_t = eps_t - r * bv
            pv += ri_t / (1.0 + r) ** t
            bv = bv + eps_t - div_t
        ri_fade = pv
    else:
        ri_fade = np.nan
    ddm_gordon, ddm_two = ddm_values(common["dps"], r)
    eps = common["eps"]
    graham = (math.sqrt(22.5 * eps * bvps)
              if (np.isfinite(eps) and eps > 0 and np.isfinite(bvps) and bvps > 0) else np.nan)
    # P&C combined-ratio proxy, if the two broad XBRL tags exist in the same year.
    ind = str(row.get("Industry", ""))
    combined_proxy = np.nan
    if ind in ("Insurance - Property & Casualty", "Insurance - Specialty", "Insurance - Reinsurance"):
        prem = first_tag_value(d, ["PremiumsEarnedNet", "DirectPremiumsEarned"], anchor)
        ben = first_tag_value(d, ["BenefitsLossesAndExpenses"], anchor)
        if prem and ben and prem[0] > 0:
            combined_proxy = ben[0] / prem[0]
    out = dict(common)
    out.update({
        "asset_class": classify_fin(row),
        "industry": ind,
        "roe_capped": roe_ri,
        "ri_simple": ri_simple,
        "ri_fade": ri_fade,
        "ddm_gordon": ddm_gordon,
        "ddm_two_stage": ddm_two,
        "graham": graham,
        "combined_ratio_proxy": combined_proxy,
    })
    return out


def add_class_medians(df, class_col):
    """Add class median multiples and the fair values built from them."""
    df = df.copy()
    df["pe_calc"] = np.where((df["eps"] > 0) & (df["price"] > 0), df["price"] / df["eps"], np.nan)
    df["pb_calc"] = np.where((df["bvps"] > 0) & (df["price"] > 0), df["price"] / df["bvps"], np.nan)
    df["ptb_calc"] = np.where((df["tbvps"] > 0) & (df["price"] > 0), df["price"] / df["tbvps"], np.nan)
    groups = df.groupby(class_col, dropna=False)
    for col in ("pe_calc", "pb_calc", "ptb_calc", "p_ffo", "p_affo", "p_nav_ebitda"):
        if col in df.columns:
            med = groups[col].transform("median")
            df[col + "_class_median"] = med
    if "pe_calc_class_median" in df:
        df["fv_pe_median"] = df["pe_calc_class_median"] * df["eps"]
    if "ptb_calc_class_median" in df:
        df["fv_ptb_median"] = df["ptb_calc_class_median"] * df["tbvps"]
    if "pb_calc_class_median" in df:
        df["fv_pb_median"] = df["pb_calc_class_median"] * df["bvps"]
    if "p_ffo_class_median" in df:
        df["fv_ffo_median"] = df["p_ffo_class_median"] * df["ffo_ps"]
    if "p_affo_class_median" in df:
        df["fv_affo_median"] = df["p_affo_class_median"] * df["affo_ps"]
    if "p_nav_ebitda_class_median" in df:
        df["fv_nav_median"] = df["p_nav_ebitda_class_median"] * df["nav_ebitda_ps"]
    return df


def summarize_methods(df, methods, group_col=None):
    """Coverage and fair/price dispersion for each method, optionally by class."""
    rows = []
    subsets = [("All", df)] if group_col is None else [("All", df)] + list(df.groupby(group_col))
    for label, sub in subsets:
        for m in methods:
            if m not in sub:
                continue
            v = pd.to_numeric(sub[m], errors="coerce")
            price = pd.to_numeric(sub["price"], errors="coerce")
            valid = v.notna() & price.notna() & (price > 0) & (v > 0)
            ratio = (v[valid] / price[valid]) if valid.any() else pd.Series(dtype=float)
            rows.append({
                "group": label if isinstance(label, str) else str(label),
                "method": m,
                "n": int(valid.sum()),
                "coverage_pct": round(100.0 * valid.sum() / len(sub), 1) if len(sub) else 0.0,
                "median_fv_price": round(float(ratio.median()), 3) if len(ratio) else np.nan,
                "p25_fv_price": round(float(ratio.quantile(0.25)), 3) if len(ratio) else np.nan,
                "p75_fv_price": round(float(ratio.quantile(0.75)), 3) if len(ratio) else np.nan,
                "pct_fv_above_price": round(100.0 * float((ratio > 1).mean()), 1) if len(ratio) else np.nan,
                "pct_fv_2x_price": round(100.0 * float((ratio > 2).mean()), 1) if len(ratio) else np.nan,
                "pct_fv_half_price": round(100.0 * float((ratio < 0.5).mean()), 1) if len(ratio) else np.nan,
            })
    return pd.DataFrame(rows)


def corr_table(df, methods):
    av = {}
    for m in methods:
        if m in df:
            s = pd.to_numeric(df[m], errors="coerce")
            if s.notna().sum() >= 5:
                av[m] = s
    if not av:
        return pd.DataFrame()
    d = pd.DataFrame(av)
    return d.corr(method="spearman").round(2)


def hand_values(df, ticker):
    r = df[df["Ticker"].astype(str).str.upper() == ticker.upper()]
    if r.empty:
        return None
    return r.iloc[0].to_dict()


def run(check_only=False):
    sc = read_scan()
    re_rows = sc[sc["has_facts"] & (
        sc["Sector"].astype(str).str.contains("Real Estate", case=False, na=False)
        | sc["Industry"].astype(str).str.contains("REIT", case=False, na=False))].copy()
    fin_rows = sc[sc["has_facts"] & sc["Sector"].astype(str).str.contains("Financial Services", case=False, na=False)].copy()
    print(f"candidate rows with facts files: real estate {len(re_rows)}, financials {len(fin_rows)}")

    re_out = []
    for _, row in re_rows.iterrows():
        try:
            d = json.loads(Path(row["facts_path"]).read_text())
            got = extract_reit(d, row)
        except Exception as exc:
            print(f"  skip RE {row.get('Ticker')}: {type(exc).__name__}: {exc}")
            continue
        if got:
            got["Ticker"] = str(row["Ticker"]).upper()
            got["company"] = str(row.get("Company", ""))
            got["price"] = num(row.get("Price"))
            got["scan_fv"] = num(row.get("Fair Value"))
            re_out.append(got)
    re_df = pd.DataFrame(re_out)
    fin_out = []
    for _, row in fin_rows.iterrows():
        try:
            d = json.loads(Path(row["facts_path"]).read_text())
            got = extract_financial(d, row)
        except Exception as exc:
            print(f"  skip FIN {row.get('Ticker')}: {type(exc).__name__}: {exc}")
            continue
        if got:
            got["Ticker"] = str(row["Ticker"]).upper()
            got["company"] = str(row.get("Company", ""))
            got["price"] = num(row.get("Price"))
            got["scan_fv"] = num(row.get("Fair Value"))
            fin_out.append(got)
    fin_df = pd.DataFrame(fin_out)

    if re_df.empty or fin_df.empty:
        raise SystemExit("no matched rows with facts")

    re_df = add_class_medians(re_df, "asset_class")
    # Equity-REIT fair values: median multiples, DDM, NAV, book.
    re_methods = ["fv_ffo_median", "fv_affo_median", "ddm_gordon", "ddm_two_stage",
                  "nav_ebitda_ps", "nav_book_ps", "scan_fv"]
    re_fv_methods = ["fv_ffo_median", "fv_affo_median", "ddm_gordon", "ddm_two_stage",
                     "nav_ebitda_ps", "nav_book_ps", "fv_median", "scan_fv"]
    # Median of available REIT fair values (excluding scan_fv; keep scan separately).
    # Equity REITs: FFO/AFFO multiples, DDM and EBITDA-cap-rate NAV. Book value is
    # shown as a reference only because it is accounting cost, not appraisal NAV.
    # Mortgage REITs use book value per share and P/TBV only; FFO and cap-rate NAV
    # do not fit lenders.
    re_fv_core = ["fv_ffo_median", "fv_affo_median", "ddm_gordon", "ddm_two_stage",
                  "nav_ebitda_ps"]
    re_df["fv_median"] = np.nan
    eq_mask = re_df["asset_class"] == "Equity REIT"
    re_df.loc[eq_mask, "fv_median"] = re_df.loc[eq_mask, re_fv_core].apply(
        lambda r: np.nanmedian(r) if np.isfinite(r).any() else np.nan, axis=1)
    other_mask = re_df["asset_class"] == "Other real estate"
    re_df.loc[other_mask, "fv_median"] = re_df.loc[other_mask, ["fv_ffo_median", "ddm_gordon", "fv_pe_median"]].apply(
        lambda r: np.nanmedian(r) if np.isfinite(r).any() else np.nan, axis=1)
    mort_mask = re_df["asset_class"] == "Mortgage REIT"
    # Mortgage REITs are lenders: book value per share is the primary NAV anchor.
    re_df.loc[mort_mask, "fv_median"] = re_df.loc[mort_mask, "nav_book_ps"]
    fin_df = add_class_medians(fin_df, "asset_class")
    fin_fv_methods = ["fv_pe_median", "fv_ptb_median", "fv_pb_median", "ri_simple", "ri_fade",
                      "ddm_gordon", "ddm_two_stage", "graham"]
    fin_df["fv_median"] = fin_df[fin_fv_methods].apply(lambda r: np.nanmedian(r) if np.isfinite(r).any() else np.nan, axis=1)

    re_summary = summarize_methods(re_df, re_methods, "asset_class")
    re_ratios = []
    for label, sub in [("All", re_df)] + list(re_df.groupby("asset_class")):
        for c in ("p_ffo", "p_affo", "implied_cap_rate", "p_nav_ebitda", "p_bvps", "p_tbvps",
                  "net_interest_to_equity", "ffo_ps", "affo_ps", "dps"):
            if c in sub:
                s = pd.to_numeric(sub[c], errors="coerce").dropna()
                re_ratios.append({"group": label if isinstance(label, str) else str(label), "metric": c,
                                  "n": int(len(s)), "median": float(s.median()) if len(s) else np.nan,
                                  "p25": float(s.quantile(0.25)) if len(s) else np.nan,
                                  "p75": float(s.quantile(0.75)) if len(s) else np.nan})
    re_fv_summary = summarize_methods(re_df, re_fv_methods, "asset_class")
    re_corr = corr_table(re_df, re_methods)
    fin_methods = ["pe_calc", "pb_calc", "ptb_calc", "ri_simple", "ri_fade", "ddm_gordon",
                   "ddm_two_stage", "graham", "combined_ratio_proxy", "scan_fv", "fv_median"]
    fin_fv_summary = summarize_methods(fin_df, ["fv_pe_median", "fv_ptb_median", "fv_pb_median",
                                                "ri_simple", "ri_fade", "ddm_gordon", "ddm_two_stage",
                                                "graham", "fv_median", "scan_fv"], "asset_class")
    fin_corr = corr_table(fin_df, ["fv_pe_median", "fv_ptb_median", "fv_pb_median", "ri_simple",
                                   "ri_fade", "ddm_gordon", "ddm_two_stage", "graham", "scan_fv", "fv_median"])

    if check_only:
        for tkr in ("O", "SPG", "PLD", "JPM", "BAC", "PGR", "AGNC", "ACR"):
            d = hand_values(re_df, tkr)
            if d is None:
                d = hand_values(fin_df, tkr)
            if d is None:
                print(f"\n{tkr}: not in matched data")
                continue
            print(f"\n=== {tkr} ({d.get('company')}) class={d.get('asset_class')} FY={d.get('fy_end')}")
            keys = ["price", "shares", "ni", "da", "impairment", "gain_property", "ffo", "ffo_ps",
                    "p_ffo", "capex_recurring", "capex_source", "affo", "affo_ps", "p_affo", "dps",
                    "div_yield_scan", "ke", "beta", "ddm_gordon", "ddm_two_stage", "bvps", "tbvps",
                    "roe", "rotce", "eps", "ri_simple", "ri_fade", "graham", "ebitda_proxy",
                    "ebitda_source", "net_debt", "ev", "implied_cap_rate", "cap_rate_assumption",
                    "nav_ebitda_ps", "nav_book_ps", "fv_ffo_median", "fv_affo_median", "fv_pe_median",
                    "fv_ptb_median", "fv_median", "scan_fv", "combined_ratio_proxy", "net_interest_to_equity"]
            for k in keys:
                if k in d and d[k] is not None:
                    v = d[k]
                    if isinstance(v, float) and np.isfinite(v):
                        if abs(v) >= 1_000_000:
                            print(f"  {k}: {v/1e6:,.1f}M")
                        else:
                            print(f"  {k}: {v:,.4f}" if abs(v) < 100 else f"  {k}: {v:,.2f}")
                    else:
                        print(f"  {k}: {v}")
        jpm = hand_values(fin_df, "JPM")
        o = hand_values(re_df, "O")
        assert jpm is not None and o is not None
        assert abs(jpm["preferred"] / 1e9 - 20.045) < 0.01, jpm["preferred"]
        assert abs(jpm["bvps"] - 128.93) < 0.02, jpm["bvps"]
        assert abs(jpm["ri_fade"] - 169.60) < 1.0, jpm["ri_fade"]
        assert abs(o["ffo"] / 1e6 - 3876.49) < 1.0, o["ffo"]
        assert abs(o["nav_ebitda_ps"] - 49.29) < 0.05, o["nav_ebitda_ps"]
        print("hand-check assertions: PASS")
        return 0

    pd.DataFrame(re_ratios).to_csv(OUT / "reits_ratios_summary.csv", index=False)
    re_df.to_csv(OUT / "reits_methods.csv", index=False)
    fin_df.to_csv(OUT / "financials_methods.csv", index=False)
    re_summary.to_csv(OUT / "reits_summary.csv", index=False)
    re_fv_summary.to_csv(OUT / "reits_fv_summary.csv", index=False)
    fin_fv_summary.to_csv(OUT / "financials_fv_summary.csv", index=False)
    re_corr.to_csv(OUT / "reits_correlation.csv")
    fin_corr.to_csv(OUT / "financials_correlation.csv")

    # Print compact results for the report writer.
    print("\n== REIT counts")
    print(re_df["asset_class"].value_counts().to_string())
    print("\n== Equity REIT FV vs price summary")
    print(re_fv_summary[re_fv_summary["group"].isin(["Equity REIT", "All"])].to_string(index=False))
    print("\n== REIT ratios (medians)")
    print(pd.DataFrame(re_ratios)[pd.DataFrame(re_ratios)["group"].isin(["All", "Equity REIT", "Mortgage REIT"])].round(3).to_string(index=False))
    print("\n== REIT method rank correlation (Spearman)")
    print(re_corr.to_string())
    print("\n== Financial counts")
    print(fin_df["asset_class"].value_counts().to_string())
    print("\n== Financial FV vs price summary (All + Banks + Insurance)")
    keep = fin_fv_summary[fin_fv_summary["group"].isin(["All", "Banks", "Insurance", "Asset Managers", "Capital Markets"])]
    print(keep.to_string(index=False))
    print("\n== Financial rank correlation (Spearman)")
    print(fin_corr.to_string())

    # Compact JSON with the key facts and outlier examples.
    def outliers(df, method):
        if method not in df:
            return []
        x = df[["Ticker", "asset_class", "price", method]].copy()
        x[method] = pd.to_numeric(x[method], errors="coerce")
        x = x[x[method].notna() & (x[method] > 0) & (x["price"] > 0)]
        if x.empty:
            return []
        x["ratio"] = x[method] / x["price"]
        top = x.sort_values("ratio", ascending=False).head(6)
        bottom = x.sort_values("ratio").head(6)
        return [{"ticker": str(r.Ticker), "class": str(r.asset_class),
                 "fv": round(float(getattr(r, method)), 2), "price": round(float(r.price), 2),
                 "fv_price": round(float(r.ratio), 2)}
                for r in pd.concat([top, bottom]).drop_duplicates("Ticker").itertuples()]

    summary = {
        "scan_rows": int(len(sc)),
        "re_counts": {str(k): int(v) for k, v in re_df["asset_class"].value_counts().items()},
        "fin_counts": {str(k): int(v) for k, v in fin_df["asset_class"].value_counts().items()},
        "re_fv_summary": re_fv_summary.to_dict(orient="records"),
        "fin_fv_summary": fin_fv_summary.to_dict(orient="records"),
        "re_outliers_ffo": outliers(re_df[re_df["asset_class"] == "Equity REIT"], "fv_ffo_median"),
        "re_outliers_nav": outliers(re_df[re_df["asset_class"] == "Equity REIT"], "nav_ebitda_ps"),
        "bank_outliers_ri": outliers(fin_df[fin_df["asset_class"] == "Banks"], "ri_simple"),
        "bank_outliers_graham": outliers(fin_df[fin_df["asset_class"] == "Banks"], "graham"),
        "outliers_fin_median": outliers(fin_df, "fv_median"),
    }
    (OUT / "reits_financials_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nwrote {OUT/'reits_methods.csv'} ({len(re_df)} rows), {OUT/'financials_methods.csv'} ({len(fin_df)} rows), and summaries")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="print hand-check values only")
    args = ap.parse_args()
    raise SystemExit(run(check_only=args.check))
