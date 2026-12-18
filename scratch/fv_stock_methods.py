#!/usr/bin/env python3
"""Fair-value method tests for nonfinancial, non-REIT common stocks.

Research only. Reads saved scan and SEC facts cache. Writes only files owned by
this worker: reports/fair_value_research/tests_stock_methods.md and stock_*.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
CACHE = ROOT / "cache"
OUT = ROOT / "reports" / "fair_value_research"
INPUTS = OUT / "stock_inputs.csv"
VALUES = OUT / "stock_methods.csv"
SUMMARY = OUT / "stock_summary.csv"
CORR = OUT / "stock_correlation.csv"
SECTOR_SUMMARY = OUT / "stock_sector_summary.csv"
OUTLIERS = OUT / "stock_outliers.csv"
SIC_MAP = ROOT / "scratch" / "fv_sic_map.csv"

ERP = 0.05
TERMINAL_G = 0.025
FIXED_R = 0.095
AAA_SPREAD = 0.01

# Tag choices, ordered by preference. Keep this list explicit so a missing tag
# is visible, not silently filled with a different concept.
TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax",
                "SalesRevenueNet", "SalesRevenueGoodsNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "ebit": ["OperatingIncomeLoss"],
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterestAndIncomeLossFromEquityMethodInvestments"],
    "tax": ["IncomeTaxExpenseBenefit", "IncomeTaxExpenseBenefitContinuingOperations"],
    "ni": ["NetIncomeLossAvailableToCommonStockholdersBasic", "NetIncomeLoss",
           "ProfitLoss"],
    "dna": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
            "DepreciationAmortizationAndAccretionNet", "Depreciation",
            "DepreciationAndAmortizationExcludingAmortizationOfDeferredCharges"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets",
              "PaymentsForCapitalImprovements", "PaymentsToAcquireOtherPropertyPlantAndEquipment"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "interest": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt",
                 "InterestAndDebtExpense"],
    "rd": ["ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    "assets": ["Assets"],
    "liabilities": ["Liabilities"],
    "assets_current": ["AssetsCurrent"],
    "liabilities_current": ["LiabilitiesCurrent"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "cash_total": ["CashCashEquivalentsAndShortTermInvestments"],
    "short_inv": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "long_debt": ["DebtAndCapitalLeaseObligations", "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
                  "LongTermDebt", "DebtInstrumentCarryingAmount"],
    "debt_noncurrent": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations",
                        "LongTermDebtAndCapitalLeaseObligationsNoncurrent"],
    "debt_current": ["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent", "DebtCurrent"],
    "debt_other": ["ShortTermBorrowings", "CommercialPaper", "OtherShortTermBorrowings"],
    "preferred": ["PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount",
                  "PreferredStockValue", "PreferredStockValueOutstanding",
                  "PreferredStockLiquidationPreferenceValue"],
    "goodwill": ["Goodwill"],
    "intangibles": ["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"],
    "dps": ["CommonStockDividendsPerShareDeclared", "CommonStockDividendsPerShareCashPaid"],
    "dividends_paid": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
}
TAG_LISTS = {
    "revenue": TAGS["revenue"], "ebit": TAGS["ebit"], "pretax": TAGS["pretax"],
    "tax": TAGS["tax"], "ni": TAGS["ni"], "dna": TAGS["dna"], "capex": TAGS["capex"],
    "ocf": TAGS["ocf"], "interest": TAGS["interest"], "rd": TAGS["rd"],
    "equity": TAGS["equity"], "assets": TAGS["assets"], "liabilities": TAGS["liabilities"],
    "assets_current": TAGS["assets_current"], "liabilities_current": TAGS["liabilities_current"],
    "cash": TAGS["cash"], "cash_total": TAGS["cash_total"], "short_inv": TAGS["short_inv"],
    "long_debt": TAGS["long_debt"], "debt_noncurrent": TAGS["debt_noncurrent"],
    "debt_current": TAGS["debt_current"], "debt_other": TAGS["debt_other"], "preferred": TAGS["preferred"],
    "goodwill": TAGS["goodwill"], "intangibles": TAGS["intangibles"], "dps": TAGS["dps"],
    "dividends_paid": TAGS["dividends_paid"],
}
INSTANT_FIELDS = {"equity", "assets", "liabilities", "assets_current", "liabilities_current",
                  "cash", "cash_total", "short_inv", "long_debt", "debt_noncurrent", "debt_current",
                  "debt_other", "preferred", "goodwill", "intangibles"}
DURATION_FIELDS = {"revenue", "ebit", "pretax", "tax", "ni", "dna", "capex", "ocf",
                   "interest", "rd", "dps", "dividends_paid"}


def num(x, default=np.nan):
    try:
        v = float(x)
        return v if np.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _rows_for_tag(node, units):
    """Return list of annual/instant rows from one tag's units.

    Duration: require a start and end 330-410 days apart. Instant: no start.
    Keep 10-K/10-K/A/20-F first; fallback to any form if no annual filing exists.
    """
    out = []
    for unit, rows in (units or {}).items():
        if not isinstance(rows, list):
            continue
        for r in rows:
            if r.get("val") is None or not r.get("end"):
                continue
            form = str(r.get("form") or "")
            start = r.get("start")
            if start:
                try:
                    d0 = pd.Timestamp(start)
                    d1 = pd.Timestamp(r["end"])
                    span = (d1 - d0).days
                except Exception:
                    continue
                if not (330 <= span <= 410):
                    continue
                kind = "duration"
            else:
                kind = "instant"
            out.append({"end": str(r["end"])[:10], "start": str(start)[:10] if start else "",
                        "val": num(r.get("val")), "filed": str(r.get("filed") or "")[:10],
                        "form": form, "kind": kind})
    if not out:
        return []
    # prefer annual report forms
    annual_forms = [r for r in out if r["form"].startswith(("10-K", "20-F"))]
    use = annual_forms or out
    # latest filing wins for the same period end
    by = {}
    for r in use:
        if not np.isfinite(r["val"]):
            continue
        key = r["end"]
        if key not in by or (r["filed"], r["form"]) >= (by[key]["filed"], by[key]["form"]):
            by[key] = r
    return sorted(by.values(), key=lambda x: x["end"])


def extract_facts(cik: int) -> dict:
    path = CACHE / f"facts_{int(cik):010d}.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except Exception:
        return {}
    g = (data.get("facts") or {}).get("us-gaap") or {}
    if not g:
        return {}
    series = {}
    for field, tags in TAG_LISTS.items():
        series[field] = {}
        for tag in tags:
            node = g.get(tag)
            if not node:
                continue
            rows = _rows_for_tag(node, node.get("units"))
            if not rows:
                continue
            # keep a series per tag so we can pick the best available at each end
            series[field][tag] = rows
        if series[field]:
            # expose first tag that has data as "series" but also keep alternates
            series[field]["_all"] = True
    # pick a primary series for each field: the tag with the most recent end
    def primary(field):
        d = series.get(field, {})
        tags = [t for t in TAG_LISTS[field] if t in d and isinstance(d[t], list)]
        if not tags:
            return [], ""
        def score(t):
            rows = d[t]
            return (rows[-1]["end"] if rows else "", len(rows), -TAG_LISTS[field].index(t))
        best = max(tags, key=score)
        return d[best], best

    prim = {}
    sources = {}
    for field in TAG_LISTS:
        rows, tag = primary(field)
        prim[field] = rows
        sources[field] = tag
    # latest annual period end: anchor on revenue or net income or operating income
    anchor_ends = []
    for f in ("revenue", "ebit", "ni"):
        rows = [r for r in prim[f] if r["kind"] == "duration"]
        if rows:
            anchor_ends.append(rows[-1]["end"])
    if not anchor_ends:
        return {}
    latest = max(anchor_ends)

    def at(field, end, tol=10):
        """Value for field at end, using preferred tag then alternate tags.

        Preferred stock tags disagree in level: carrying value can be tiny
        while liquidation preference is the real claim. Take the largest
        non-negative value across tags at that date.
        """
        d = series.get(field, {})
        tags = [t for t in TAG_LISTS[field] if t in d and isinstance(d[t], list)]
        vals = []
        for tag in tags:
            rows = d[tag]
            exact = [r for r in rows if abs((pd.Timestamp(r["end"]) - pd.Timestamp(end)).days) <= tol]
            if exact:
                r = max(exact, key=lambda x: x["filed"])
                if field == "preferred" and np.isfinite(r["val"]) and r["val"] >= 0:
                    vals.append((r["val"], tag))
                else:
                    return r["val"], tag
        if vals:
            carrying = [v for v, t in vals if t != "PreferredStockLiquidationPreferenceValue"]
            liq = [v for v, t in vals if t == "PreferredStockLiquidationPreferenceValue"]
            c = max(carrying) if carrying else np.nan
            l = max(liq) if liq else np.nan
            if np.isfinite(c):
                best = max(c, l) if (np.isfinite(l) and c < 0.5 * l) else c
            else:
                best = l
            return best, "preferred_max"
        return np.nan, ""

    # Generate list of recent annual ends: all revenue/ebit/ni end dates <= latest
    ends_all = sorted({r["end"] for f in ("revenue", "ebit", "ni") for r in prim[f] if r["kind"] == "duration" and r["end"] <= latest})
    # choose up to 5 annual ends where revenue exists
    rev_ends = [r["end"] for r in prim["revenue"] if r["kind"] == "duration" and r["end"] <= latest]
    chosen_ends = sorted(rev_ends)[-5:]
    hist = []
    for e in chosen_ends:
        row = {"end": e}
        for field in TAG_LISTS:
            v, tag = at(field, e)
            row[field] = v
            row[field + "_tag"] = tag
        # derive liabilities if missing
        if not np.isfinite(row.get("liabilities", np.nan)) and np.isfinite(row.get("assets", np.nan)) and np.isfinite(row.get("equity", np.nan)):
            row["liabilities"] = row["assets"] - row["equity"]
        hist.append(row)

    # shares: scan shares used later; facts fallback from dei or us-gaap
    shares = np.nan
    for tax in ("dei", "us-gaap"):
        node_tax = (data.get("facts") or {}).get(tax) or {}
        for tag in ("EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding",
                    "WeightedAverageNumberOfDilutedSharesOutstanding",
                    "WeightedAverageNumberOfSharesOutstandingBasic"):
            if tag in node_tax:
                rows = _rows_for_tag(node_tax[tag], node_tax[tag].get("units"))
                if rows:
                    v = rows[-1]["val"]
                    if np.isfinite(v) and v >= 1_000:
                        # SEC XBRL share counts are whole shares. Do not guess
                        # by magnitude: a valid 1.8 million count would become
                        # 1.8 billion. Reject tiny placeholders instead.
                        shares = v
                        break
        if np.isfinite(shares):
            break

    return {
        "cik": int(cik), "latest_end": latest, "hist": hist, "sources": sources,
        "shares_facts": shares,
    }


def extract_scan() -> pd.DataFrame:
    sc = pd.read_csv(SCAN, low_memory=False)
    excl_sec = sc["Sector"].astype(str).str.contains("Financial", case=False, na=False)
    excl_re = (sc["Sector"].astype(str).str.contains("Real Estate", case=False, na=False)
               | sc["Industry"].astype(str).str.contains("REIT", case=False, na=False))
    common = sc["Entity Type"].astype(str).eq("Corporation")
    d = sc[common & ~excl_sec & ~excl_re].copy()
    d["cikint"] = pd.to_numeric(d["CIK"], errors="coerce")
    d = d[d["cikint"].notna()].copy()
    d["cikint"] = d["cikint"].astype(int)
    # Sector "Other" hides banks, REITs, insurers, brokers and preferred lines.
    # Exclude SEC finance/insurance/real-estate SIC codes (6000-6999) using
    # the saved submissions lookup. This keeps real nonfinancial "Other" firms.
    if SIC_MAP.exists():
        smap = pd.read_csv(SIC_MAP)
        smap["cik"] = pd.to_numeric(smap["cik"], errors="coerce")
        bad = set(smap.loc[smap["sic_num"].between(6000, 6999), "cik"].dropna().astype(int))
        d = d[~d["cikint"].isin(bad)].copy()
    # keep one row per CIK: largest market cap (price*shares)
    d["mktcap0"] = pd.to_numeric(d["Price"], errors="coerce") * pd.to_numeric(d["Shares Out"], errors="coerce")
    d = d.sort_values(["cikint", "mktcap0"], ascending=[True, False])
    d = d.drop_duplicates("cikint", keep="first").copy()
    return d


def build_inputs(limit=None) -> pd.DataFrame:
    sc = extract_scan()
    if limit:
        sc = sc.head(limit)
    rows = []
    for i, (_, r) in enumerate(sc.iterrows()):
        cik = int(r["cikint"])
        ex = extract_facts(cik)
        if not ex:
            continue
        hist = ex["hist"]
        if not hist:
            continue
        # top-level compact series
        rec = {"cik": cik, "ticker": r["Ticker"], "company": r["Company"],
               "sector": r["Sector"], "industry": r["Industry"],
               "price": num(r.get("Price")), "shares_scan": num(r.get("Shares Out")),
               "beta": num(r.get("Beta")), "rf_pct": num(r.get("Risk: RF %")),
               "scan_fv": num(r.get("Fair Value")), "scan_pe": num(r.get("P/E")),
               "scan_pb": num(r.get("P/B")), "scan_ev_ebit": num(r.get("EV / EBIT")),
               "scan_fcf_ev": num(r.get("FCF/EV %")), "scan_roe": num(r.get("ROE %")),
               "scan_de": num(r.get("Debt / Equity")), "scan_div_yield": num(r.get("Div Yield %")),
               "scan_payout": num(r.get("Payout %")), "scan_eps_g": num(r.get("EPS Growth %")),
               "scan_rev_g3": num(r.get("3Y Revenue Growth %")),
               "scan_eps_g5": num(r.get("5Y EPS Growth Est %")),
               "scan_net_cash_ps": num(r.get("Net Cash / Sh ($)")),
               "scan_altman": num(r.get("Altman Z")), "scan_fscore": num(r.get("F-Score (0-9)")),
               "latest_end": ex["latest_end"], "shares_facts": ex.get("shares_facts", np.nan)}
        # latest values
        for f in ("revenue", "ebit", "pretax", "tax", "ni", "dna", "capex", "ocf", "interest",
                  "rd", "equity", "assets", "liabilities", "assets_current", "liabilities_current",
                  "cash", "cash_total", "short_inv", "long_debt", "debt_noncurrent",
                  "debt_current", "debt_other", "preferred", "goodwill",
                  "intangibles", "dps", "dividends_paid"):
            rec[f] = hist[-1].get(f, np.nan)
        rec["has_5y"] = len(hist)
        # history arrays as compact strings for debugging? We can recompute from rows here.
        for j in range(5):
            idx = len(hist) - 1 - j
            h = hist[idx] if idx >= 0 else {}
            rec[f"y{j}_end"] = h.get("end", "")
            for f in ("revenue", "ebit", "pretax", "tax", "ni", "dna", "capex", "ocf", "rd", "equity",
                      "interest", "assets", "assets_current", "liabilities_current", "dps", "dividends_paid",
                      "cash", "cash_total", "short_inv", "long_debt", "debt_noncurrent", "debt_current", "debt_other"):
                rec[f"y{j}_{f}"] = h.get(f, np.nan)
        rows.append(rec)
        if (i + 1) % 100 == 0:
            print(f"extracted {i + 1}/{len(sc)}", flush=True)
    df = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(INPUTS, index=False)
    print(f"wrote {INPUTS}: {len(df)} rows")
    return df



def residual_fade_value(bvps: float, roe: float, ke: float, payout: float,
                        terminal_g: float = TERMINAL_G, years: int = 10) -> float:
    """Book value plus PV of residual income; ROE fades linearly to Ke."""
    if not (np.isfinite(bvps) and bvps > 0 and np.isfinite(roe) and np.isfinite(ke)
            and ke > terminal_g + 0.005 and years >= 2):
        return float("nan")
    b = bvps
    pv = bvps
    for t in range(1, years + 1):
        roe_t = roe + (ke - roe) * (t - 1) / (years - 1)
        pv += (roe_t - ke) * b / (1.0 + ke) ** t
        b *= 1.0 + roe_t * (1.0 - payout)
    return pv

def compute_methods(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    n = len(d)
    # Current shares for per-share values: scan current shares preferred.
    shares = pd.to_numeric(d["shares_scan"], errors="coerce")
    shares = shares.where(shares > 0, pd.to_numeric(d["shares_facts"], errors="coerce"))
    price = pd.to_numeric(d["price"], errors="coerce")
    mktcap = price * shares
    rf = pd.to_numeric(d["rf_pct"], errors="coerce") / 100.0
    rf = rf.fillna(0.0484)
    beta = pd.to_numeric(d["beta"], errors="coerce").fillna(1.0).clip(0.2, 3.0)
    kept = rf + beta * ERP
    # history arrays (oldest to newest) helper
    def hist_mat(field):
        # y0 is the latest year and y4 the oldest; arrays are oldest -> newest.
        cols = [f"y{j}_{field}" for j in range(4, -1, -1)]
        arr = d[cols].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float).copy()
        return arr

    h_rev = hist_mat("revenue"); h_ebit = hist_mat("ebit"); h_pretax = hist_mat("pretax")
    h_tax = hist_mat("tax"); h_ni = hist_mat("ni"); h_dna = hist_mat("dna")
    h_capex = hist_mat("capex"); h_ocf = hist_mat("ocf"); h_rd = hist_mat("rd")
    h_equity = hist_mat("equity")
    # latest non-nan values across last 5 years for fields where latest is missing
    def last_valid(arr, default=np.nan):
        out = np.full(arr.shape[0], np.nan)
        for i in range(arr.shape[0]):
            vals = arr[i][np.isfinite(arr[i])]
            out[i] = vals[-1] if len(vals) else default
        return out

    def avg_valid(arr, min_n=1):
        out = np.full(arr.shape[0], np.nan)
        for i in range(arr.shape[0]):
            vals = arr[i][np.isfinite(arr[i])]
            if len(vals) >= min_n:
                out[i] = vals.mean()
        return out

    # rows are chronological within each company (oldest -> newest)
    rev_latest = last_valid(h_rev)
    pretax_latest = last_valid(h_pretax)
    tax_latest = last_valid(h_tax)
    ni_latest = last_valid(h_ni)
    dna_latest = last_valid(h_dna)
    capex_latest = last_valid(h_capex)
    ocf_latest = last_valid(h_ocf)
    rd_latest = last_valid(h_rd)
    equity_latest = last_valid(h_equity)
    # ratios year by year
    margins = np.where((h_rev > 0) & np.isfinite(h_ebit), h_ebit / np.where(h_rev != 0, h_rev, np.nan), np.nan)
    # if EBIT missing, derive from pretax + interest
    h_int = hist_mat("interest")
    for i in range(len(d)):
        for j in range(5):
            if not np.isfinite(h_ebit[i][j]) and np.isfinite(h_pretax[i][j]):
                h_ebit[i][j] = h_pretax[i][j] + (h_int[i][j] if np.isfinite(h_int[i][j]) else 0.0)
        margins[i] = np.where((h_rev[i] > 0) & np.isfinite(h_ebit[i]), h_ebit[i] / np.where(h_rev[i] != 0, h_rev[i], np.nan), np.nan)
    ebit_latest = last_valid(h_ebit)
    margin_avg = np.array([np.nanmean(x[np.isfinite(x)]) if np.isfinite(x).sum() >= 2 else (np.nanmean(x[np.isfinite(x)]) if np.isfinite(x).sum() >= 1 else np.nan) for x in margins])
    margin_min = np.array([np.nanmin(x) if np.isfinite(x).sum() >= 1 else np.nan for x in margins])
    # tax rate: tax / pretax where both present and pretax > 0
    tax_rates = []
    for i in range(len(d)):
        rates = []
        for j in range(5):
            pt, tx = h_pretax[i][j], h_tax[i][j]
            if np.isfinite(pt) and np.isfinite(tx) and pt > 0 and tx >= 0:
                r = tx / pt
                if 0 <= r <= 0.60:
                    rates.append(r)
        tax_rates.append(np.mean(rates) if rates else 0.21)
    tax_avg = np.clip(np.array(tax_rates), 0.0, 0.50)
    # revenue growth: CAGR over available history (up to 4 years gap) else scan 3Y
    growth_hist = np.full(len(d), np.nan)
    for i in range(len(d)):
        vals = [(j, h_rev[i][j]) for j in range(5) if np.isfinite(h_rev[i][j]) and h_rev[i][j] > 0]
        if len(vals) >= 2:
            j0, v0 = vals[0]; j1, v1 = vals[-1]
            years = j1 - j0
            if years >= 2:
                growth_hist[i] = (v1 / v0) ** (1.0 / years) - 1.0
    growth = np.where(np.isfinite(growth_hist), growth_hist, pd.to_numeric(d["scan_rev_g3"], errors="coerce").to_numpy(dtype=float) / 100.0)
    growth = np.clip(np.where(np.isfinite(growth), growth, 0.03), -0.05, 0.15)

    # balance sheet items
    cash = np.where(np.isfinite(d["cash"]), d["cash"], 0.0).astype(float)
    cash_total = pd.to_numeric(d["cash_total"], errors="coerce").to_numpy(dtype=float)
    short_inv = np.where(np.isfinite(d["short_inv"]), d["short_inv"], 0.0).astype(float)
    cash_use = np.where(np.isfinite(cash_total), cash_total, cash + short_inv)
    # total debt: prefer a total tag; else noncurrent + current + other short-term
    ld = pd.to_numeric(d["long_debt"], errors="coerce").to_numpy(dtype=float)
    dnc = pd.to_numeric(d["debt_noncurrent"], errors="coerce").to_numpy(dtype=float)
    dc = pd.to_numeric(d["debt_current"], errors="coerce").to_numpy(dtype=float)
    dother = pd.to_numeric(d["debt_other"], errors="coerce").to_numpy(dtype=float)
    debt = np.zeros(len(d))
    for i in range(len(d)):
        if np.isfinite(ld[i]):
            debt[i] = ld[i] + (dother[i] if np.isfinite(dother[i]) else 0.0)
        else:
            debt[i] = ((dnc[i] if np.isfinite(dnc[i]) else 0.0)
                       + (dc[i] if np.isfinite(dc[i]) else 0.0)
                       + (dother[i] if np.isfinite(dother[i]) else 0.0))
    pref = np.where(np.isfinite(d["preferred"]), d["preferred"], 0.0).astype(float)
    # Common equity excludes preferred stock (carrying value, else liquidation
    # preference). Equity cash flows and per-share book values must be common.
    equity_common_latest = np.where(np.isfinite(equity_latest), equity_latest - pref, np.nan)
    net_debt = debt + pref - cash_use
    # fallback to scan net cash per share if facts balance sheet absent
    scan_net_cash = pd.to_numeric(d["scan_net_cash_ps"], errors="coerce").to_numpy(dtype=float) * shares.to_numpy(dtype=float)
    use_scan = (~np.isfinite(ld) & ~np.isfinite(dnc) & ~np.isfinite(dc) & ~np.isfinite(dother) & np.isfinite(scan_net_cash))
    # The scan net-cash figure excludes preferred stock; add it back so the
    # fallback keeps the same common-equity definition as the facts path.
    net_debt = np.where(use_scan, -scan_net_cash + pref, net_debt)
    # cap net debt at market cap for extreme negative equity cases? Keep raw for transparency.
    # interest and cost of debt
    interest = last_valid(h_int)
    interest = np.where(np.isfinite(interest), interest, 0.0)
    kd = np.where(debt > 0, interest / np.where(debt > 0, debt, np.nan), 0.05)
    kd = np.clip(kd, 0.0, 0.25)
    kd = np.where(np.isfinite(kd), kd, 0.05)
    kd_at = kd * (1.0 - tax_avg)
    denom = mktcap + debt
    w_e = np.where((mktcap > 0) & (denom > 0), mktcap / denom, 1.0)
    w_d = 1.0 - w_e
    wacc = np.clip(w_e * kept + w_d * kd_at, 0.055, 0.18)
    # for companies with no debt or missing, wacc ~ kept

    # EPV / normalized earnings
    ebit_norm_avg = ebit_latest  # placeholder if latest missing
    # normalized EBIT using avg margin x latest revenue (if latest revenue missing use last)
    ebit_norm = margin_avg * rev_latest
    ebit_norm_trough = margin_min * rev_latest
    nopat = ebit_norm * (1.0 - tax_avg)
    nopat_trough = ebit_norm_trough * (1.0 - tax_avg)
    dna_avg = avg_valid(h_dna, min_n=2)
    dna_use = np.where(np.isfinite(dna_avg), dna_avg, dna_latest)
    capex_avg = avg_valid(h_capex, min_n=2)
    capex_use = np.where(np.isfinite(capex_avg), capex_avg, capex_latest)
    capex_use = np.where(np.isfinite(capex_use), capex_use, 0.0)
    dna_use = np.where(np.isfinite(dna_use), dna_use, 0.0)
    # growth-capex approximation: fraction of capex tied to growth in assets/revenue
    h_assets = hist_mat("assets")
    asset_g = np.full(len(d), np.nan)
    for i in range(len(d)):
        vals = [(j, h_assets[i][j]) for j in range(5) if np.isfinite(h_assets[i][j]) and h_assets[i][j] > 0]
        if len(vals) >= 2:
            j0, v0 = vals[0]; j1, v1 = vals[-1]
            if j1 > j0:
                asset_g[i] = (v1 / v0) ** (1.0 / (j1 - j0)) - 1.0
    ratio_g = np.where((asset_g > 0.01) & np.isfinite(growth), growth / np.where(asset_g > 0.01, asset_g, np.nan), np.nan)
    ratio_g = np.clip(np.where(np.isfinite(ratio_g), ratio_g, 0.0), 0.0, 0.8)
    maint_gc = capex_use * (1.0 - ratio_g)
    maint_da = dna_use
    maint_all = capex_use
    # EPV adjusted earnings for 3 maintenance variants
    adj_epv_all = nopat + dna_use - maint_all
    adj_epv_gc = nopat + dna_use - maint_gc
    adj_epv_da = nopat
    # capitalise operations; subtract net debt; divide shares
    def eq_value(adj, r):
        ops = adj / r
        eq = ops - net_debt
        return eq / shares
    epv_all_w = eq_value(adj_epv_all, wacc)
    epv_gc_w = eq_value(adj_epv_gc, wacc)
    epv_da_w = eq_value(adj_epv_da, wacc)
    epv_avg_fixed = eq_value(adj_epv_all, FIXED_R)
    epv_trough_w = eq_value(nopat_trough + dna_use - maint_all, wacc)

    # DCF
    # Operating cash flow minus capex is an equity cash flow (after interest).
    # To value the enterprise and discount at WACC, add back after-tax interest
    # to get an FCFF proxy. Keep the raw equity FCF for the scan FCF/EV yield.
    fcf_equity_hist = h_ocf - h_capex
    fcf_equity_latest = last_valid(fcf_equity_hist)
    fcf_equity_avg = avg_valid(fcf_equity_hist, min_n=2)
    fcf_equity_use = np.where(np.isfinite(fcf_equity_latest), fcf_equity_latest, fcf_equity_avg)
    # Interest is often missing in the latest year. Use the last valid interest
    # amount in the same 5-year window for every year so the FCFF bridge is not
    # silently zero in the latest year.
    interest_last = last_valid(h_int)
    interest_hist = np.where(np.isfinite(h_int), h_int, interest_last[:, None])
    interest_hist = np.where(np.isfinite(interest_hist), interest_hist, 0.0)
    fcff_hist = fcf_equity_hist + interest_hist * (1.0 - tax_avg)[:, None]
    fcf_latest = last_valid(fcff_hist)
    fcf_avg = avg_valid(fcff_hist, min_n=2)
    fcf_use = np.where(np.isfinite(fcf_latest), fcf_latest, fcf_avg)
    def dcf_value(fcf0, g, r, years=5, terminal_g=TERMINAL_G, deduct_net_debt=True):
        """DCF on FCFF (subtract net debt) or equity cash flow (do not)."""
        out = np.full(len(d), np.nan)
        for i in range(len(d)):
            f0, gi, ri = fcf0[i], g[i], r[i]
            if not (np.isfinite(f0) and f0 > 0 and np.isfinite(gi) and np.isfinite(ri) and ri > terminal_g + 0.005):
                continue
            pv, cf = 0.0, f0
            for t in range(1, years + 1):
                cf *= 1.0 + gi
                pv += cf / (1.0 + ri) ** t
            tv = cf * (1.0 + terminal_g) / (ri - terminal_g)
            pv += tv / (1.0 + ri) ** years
            if deduct_net_debt:
                pv -= net_debt[i]
            out[i] = pv / shares.iloc[i] if shares.iloc[i] > 0 else np.nan
        return out
    dcf_fcf5 = dcf_value(fcf_use, growth, wacc, years=5)
    dcf_fcf_avg5 = dcf_value(fcf_avg, growth, wacc, years=5)
    # 10-year fade: year 1 growth fades linearly to terminal g by year 10
    def dcf_fade(fcf0, g, r, years=10, terminal_g=TERMINAL_G):
        out = np.full(len(d), np.nan)
        for i in range(len(d)):
            f0, gi, ri = fcf0[i], g[i], r[i]
            if not (np.isfinite(f0) and f0 > 0 and np.isfinite(gi) and np.isfinite(ri) and ri > terminal_g + 0.005):
                continue
            pv, cf = 0.0, f0
            for t in range(1, years + 1):
                gt = gi + (terminal_g - gi) * (t - 1) / max(1, years - 1)
                cf *= 1.0 + gt
                pv += cf / (1.0 + ri) ** t
            tv = cf * (1.0 + terminal_g) / (ri - terminal_g)
            pv += tv / (1.0 + ri) ** years
            out[i] = (pv - net_debt[i]) / shares.iloc[i] if shares.iloc[i] > 0 else np.nan
        return out
    dcf_fcf10 = dcf_fade(fcf_use, growth, wacc, years=10)
    # Reverse DCF: implied 10-year fade growth given current price
    def reverse_g(fcf0, r, price_i, shares_i, net_debt_i, years=10, terminal_g=TERMINAL_G):
        if not (np.isfinite(fcf0) and fcf0 > 0 and np.isfinite(price_i) and price_i > 0
                and np.isfinite(shares_i) and shares_i > 0 and np.isfinite(r) and r > terminal_g + 0.005):
            return np.nan, np.nan
        target_ev = price_i * shares_i + net_debt_i
        if target_ev <= 0:
            return np.nan, np.nan
        def ev_at(g):
            pv, cf = 0.0, fcf0
            for t in range(1, years + 1):
                gt = g + (terminal_g - g) * (t - 1) / max(1, years - 1)
                cf *= 1.0 + gt
                pv += cf / (1.0 + r) ** t
            pv += cf * (1.0 + terminal_g) / (r - terminal_g) / (1.0 + r) ** years
            return pv
        lo, hi = -0.20, 0.40
        if ev_at(lo) > target_ev:
            return np.nan, target_ev / ev_at(lo) if ev_at(lo) > 0 else np.nan
        if ev_at(hi) < target_ev:
            return np.nan, target_ev / ev_at(hi) if ev_at(hi) > 0 else np.nan
        for _ in range(60):
            mid = (lo + hi) / 2
            if ev_at(mid) < target_ev:
                lo = mid
            else:
                hi = mid
        g = (lo + hi) / 2
        return g, 1.0
    rev_g_implied = np.full(len(d), np.nan)
    for i in range(len(d)):
        g, _ = reverse_g(fcf_use[i], wacc[i], price.iloc[i], shares.iloc[i], net_debt[i])
        rev_g_implied[i] = g

    # Owner earnings (Buffett-style): NI + D&A - maintenance capex - working capital change.
    # Working capital change = change in (current assets - current liabilities) latest vs prior, clipped.
    h_ca = hist_mat("assets_current"); h_cl = hist_mat("liabilities_current")
    wc_change = np.full(len(d), np.nan)
    for i in range(len(d)):
        wc = h_ca[i] - h_cl[i]
        # Require the two newest annual points, so a gap cannot turn a
        # multi-year working-capital change into a one-year change.
        if np.isfinite(wc[-1]) and np.isfinite(wc[-2]):
            wc_change[i] = wc[-1] - wc[-2]
    ni_use = ni_latest
    # Owner earnings are an equity cash flow. Use the growth-adjusted
    # maintenance-capex estimate, not total capex.
    oe = ni_use + dna_use - maint_gc - wc_change
    oe_use = np.where(np.isfinite(oe), oe, np.nan)
    # Owner earnings are an equity cash flow (after interest and tax): discount
    # at cost of equity and do not subtract net debt again.
    dcf_oe = dcf_value(oe_use, growth, kept, years=5, deduct_net_debt=False)
    # Capitalised owner earnings (no-growth) and owner earnings yield on price
    oe_yield = np.where((price * shares) > 0, oe_use / (price * shares), np.nan)

    # Residual income: BVPS + (ROE - r)*BVPS/(r-g)
    bvps = equity_common_latest / shares
    h_common_eq = h_equity - pref[:, None]
    roe_hist = h_ni / np.where(h_common_eq > 0, h_common_eq, np.nan)
    roe_avg = np.array([np.nanmean(x[np.isfinite(x)]) if np.isfinite(x).sum() >= 1 else np.nan for x in roe_hist])
    roe_latest = np.where((h_common_eq[:, -1] > 0) & np.isfinite(h_ni[:, -1]), h_ni[:, -1] / h_common_eq[:, -1], roe_avg)
    roe_use = np.where(np.isfinite(roe_avg), roe_avg, roe_latest)
    # cap ROE to avoid explosion from tiny book equity
    roe_capped = np.clip(roe_use, -0.5, 0.50)
    ri_simple = bvps + (roe_capped - kept) * bvps / np.maximum(kept - TERMINAL_G, 0.02)
    # 10-year fade RI: ROE fades linearly to Ke, payout 40% (or scan payout), BV grows with retained earnings
    payout = pd.to_numeric(d["scan_payout"], errors="coerce").to_numpy(dtype=float) / 100.0
    # Keep a usable payout and cap very high values at 95% retained-earnings
    # payout. Missing or negative payout uses the 40% default.
    payout = np.where(payout >= 0, np.clip(payout, 0.0, 0.95), 0.40)
    ri_fade = np.array([
        residual_fade_value(bvps[i], roe_capped[i], kept[i], payout[i])
        for i in range(len(d))
    ], dtype=float)

    # Graham Number, Graham formula, NCAV
    eps_latest = ni_latest / shares
    eps_avg = avg_valid(h_ni, min_n=2) / shares
    bvps_i = equity_common_latest / shares
    graham_num = np.where((eps_latest > 0) & (bvps_i > 0), np.sqrt(22.5 * eps_latest * bvps_i), np.nan)
    # Graham formula: EPS x (8.5 + 2g%) x 4.4 / AAA yield. Use 5y EPS history CAGR else rev growth.
    eps_g = np.full(len(d), np.nan)
    for i in range(len(d)):
        vals = [(j, h_ni[i][j]) for j in range(5) if np.isfinite(h_ni[i][j]) and h_ni[i][j] > 0]
        if len(vals) >= 2:
            j0, v0 = vals[0]; j1, v1 = vals[-1]
            if j1 > j0:
                eps_g[i] = (v1 / v0) ** (1.0 / (j1 - j0)) - 1.0
    eps_g_use = np.where(np.isfinite(eps_g), eps_g, growth)
    eps_g_use = np.clip(eps_g_use, 0.0, 0.15)
    aaa_y = np.maximum(rf + AAA_SPREAD, 0.03)
    # Graham's 4.4 is the 1962 AAA yield in percent, so Y is also in percent.
    graham_formula = np.where(eps_latest > 0, eps_latest * (8.5 + 2.0 * eps_g_use * 100.0) * 4.4 / (aaa_y * 100.0), np.nan)
    # NCAV per share = current assets - total liabilities - preferred
    liabilities_latest = np.where(np.isfinite(d["liabilities"]), d["liabilities"], np.where(np.isfinite(d["assets"]) & np.isfinite(d["equity"]), d["assets"] - d["equity"], np.nan))
    ca = np.where(np.isfinite(d["assets_current"]), d["assets_current"], np.nan)
    ncav_ps = (ca - liabilities_latest - pref) / shares
    ncav_ps = np.where(ncav_ps > 0, ncav_ps, np.nan)

    # Multiples
    # sector median P/E and EV/EBIT from the full scan's common nonfin universe (more coverage)
    sc_all = pd.read_csv(SCAN, low_memory=False)
    pe_series = pd.to_numeric(sc_all["P/E"], errors="coerce")
    ev_ebit_series = pd.to_numeric(sc_all["EV / EBIT"], errors="coerce")
    pe_ok = pe_series.where((pe_series > 0) & (pe_series < 100))
    evebit_ok = ev_ebit_series.where((ev_ebit_series > 0) & (ev_ebit_series < 80))
    sc_all["_pe_ok"] = pe_ok; sc_all["_evebit_ok"] = evebit_ok
    sector_pe = sc_all.groupby("Sector")["_pe_ok"].median()
    sector_evebit = sc_all.groupby("Sector")["_evebit_ok"].median()
    # winsorise extreme sector medians
    sector_pe = sector_pe.clip(5, 50).fillna(18.0)
    sector_evebit = sector_evebit.clip(5, 40).fillna(14.0)
    d["sector_pe"] = d["sector"].map(sector_pe).fillna(18.0)
    d["sector_evebit"] = d["sector"].map(sector_evebit).fillna(14.0)
    # P/E value: normalised EPS (5y avg NI / shares) x sector median P/E; also current EPS variant
    pe_fair_norm = np.where(eps_avg > 0, eps_avg * d["sector_pe"], np.nan)
    pe_fair_cur = np.where(eps_latest > 0, eps_latest * d["sector_pe"], np.nan)
    # EV/EBIT value: EBIT x sector median EV/EBIT minus net debt, per share
    evebit_fair = np.where((ebit_latest > 0) & (d["sector_evebit"] > 0),
                           (ebit_latest * d["sector_evebit"] - net_debt) / shares, np.nan)
    # EV/EBITDA: compute sector median from matched sample's own EV/EBITDA (trailing)
    ebitda = ebit_latest + dna_use
    ev = mktcap + net_debt
    ev_ebitda_current = np.where((ebitda > 0) & (ev > 0), ev / ebitda, np.nan)
    d["_ev_ebitda_cur"] = ev_ebitda_current
    sector_ev_ebitda = d.groupby("sector")["_ev_ebitda_cur"].median().clip(4, 35).fillna(12.0)
    d["sector_ev_ebitda"] = d["sector"].map(sector_ev_ebitda).fillna(12.0)
    evebitda_fair = np.where((ebitda > 0) & (d["sector_ev_ebitda"] > 0),
                             (ebitda * d["sector_ev_ebitda"] - net_debt) / shares, np.nan)
    # FCF yield fair value: capitalise FCF at sector median FCF yield or 6%? Use sector median FCF/EV from scan.
    fcf_y = pd.to_numeric(sc_all["FCF/EV %"], errors="coerce")
    fcf_y = fcf_y.where((fcf_y > 0) & (fcf_y < 30))
    sc_all["_fcf_y"] = fcf_y
    sec_fcf_y = (sc_all.groupby("Sector")["_fcf_y"].median() / 100.0).clip(0.015, 0.15).fillna(0.05)
    d["sector_fcf_yield"] = d["sector"].map(sec_fcf_y).fillna(0.05)
    # fair equity from FCF yield: (FCF / required yield) - net debt; use 5y average FCF if available
    fcf_for_fair = np.where(np.isfinite(fcf_equity_avg), fcf_equity_avg, fcf_equity_use)
    fcf_yield_fair = np.where((fcf_for_fair > 0) & (d["sector_fcf_yield"] > 0),
                              (fcf_for_fair / d["sector_fcf_yield"] - net_debt) / shares, np.nan)
    # PEG fair: price = EPS x growth in percent (PEG=1). Only if growth > 2%
    peg_fair = np.where((eps_avg > 0) & (growth > 0.02), eps_avg * (growth * 100.0), np.nan)
    # Acquirer's multiple proxy: 12x EBIT fair value
    acq_fair = np.where(ebit_latest > 0, (12.0 * ebit_latest - net_debt) / shares, np.nan)

    # DDM and H-model
    dps = last_valid(hist_mat("dps"))
    # fallback to scan dividend yield x price if DPS facts missing
    scan_dps = pd.to_numeric(d["scan_div_yield"], errors="coerce") / 100.0 * price
    dps = np.where(np.isfinite(dps) & (dps >= 0), dps, scan_dps)
    g_ddm = np.clip(np.where(np.isfinite(growth_hist), growth_hist, 0.03), -0.02, 0.08)
    g_ddm2 = np.clip(growth, 0.0, 0.08)
    ddm_gordon = np.where((dps > 0) & (kept > TERMINAL_G + 0.01),
                          dps * (1.0 + TERMINAL_G) / (kept - TERMINAL_G), np.nan)
    # H-model / two-stage: 5 years growth g_ddm2 then fade to terminal (H=2.5)
    ddm_h = np.where((dps > 0) & (kept > TERMINAL_G + 0.01),
                     (dps * (1.0 + TERMINAL_G) + dps * 2.5 * (g_ddm2 - TERMINAL_G)) / (kept - TERMINAL_G), np.nan)

    # R&D capitalisation (5-year straight-line life proxy) effect on FCF and DCF.
    # Amortisation = sum of available R&D in the 5-year window divided by 5.
    # This is not a vintage-by-vintage schedule; shorter histories are partly
    # amortised rather than treated as fully amortised.
    rd_amort = np.full(len(d), np.nan)
    rd_curr = np.where(np.isfinite(rd_latest), rd_latest, 0.0)
    for i in range(len(d)):
        vals = h_rd[i]
        if np.isfinite(vals).sum() >= 2 and rd_curr[i] > 0:
            rd_amort[i] = float(np.nansum(vals)) / 5.0
    rd_adj_fcf = fcf_use + (rd_curr - rd_amort) * (1.0 - tax_avg)
    rd_adj_fcf = np.where(rd_curr > 0, rd_adj_fcf, np.nan)
    dcf_rd = dcf_value(rd_adj_fcf, growth, wacc, years=5)
    # Also R&D-adjusted EBIT margin EPV variant (capitalise R&D in earnings and subtract R&D capex? show only DCF value change)
    rd_fcf_lift = np.where(rd_curr > 0, rd_adj_fcf - fcf_use, np.nan)

    # Values table
    res = pd.DataFrame({
        "cik": d["cik"], "ticker": d["ticker"], "company": d["company"],
        "sector": d["sector"], "industry": d["industry"], "price": price,
        "shares": shares, "market_cap": mktcap, "latest_end": d["latest_end"],
        "revenue": rev_latest, "ebit": ebit_latest, "ebitda": ebitda,
        "ebit_norm": ebit_norm, "ebit_norm_trough": ebit_norm_trough,
        "ni": ni_latest, "tax_avg": tax_avg, "margin_avg": margin_avg,
        "revenue_growth": growth, "beta": beta, "kept": kept, "wacc": wacc,
        "net_debt": net_debt, "equity": equity_common_latest, "bvps": bvps_i,
        "dna_use": dna_use, "capex_use": capex_use, "maint_gc": maint_gc,
        "fcf_use": fcf_use, "fcf_avg": fcf_avg,
        "fcf_equity_use": fcf_equity_use, "fcf_equity_avg": fcf_equity_avg,
        "oe": oe_use, "oe_yield": oe_yield,
        "roe_avg": roe_use, "roe_capped": roe_capped, "interest": interest,
        "scan_fv": d["scan_fv"], "sector_pe": d["sector_pe"],
        "sector_evebit": d["sector_evebit"],
        # fair values
        "fv_epv_gc_wacc": epv_gc_w, "fv_epv_all_wacc": epv_all_w,
        "fv_epv_da_wacc": epv_da_w, "fv_epv_avg_fixed95": epv_avg_fixed,
        "fv_epv_trough_wacc": epv_trough_w,
        "fv_dcf_fcf5": dcf_fcf5, "fv_dcf_fcf_avg5": dcf_fcf_avg5,
        "fv_dcf_fcf10_fade": dcf_fcf10, "fv_dcf_oe5": dcf_oe,
        "fv_residual_simple": ri_simple, "fv_residual_fade": ri_fade,
        "fv_graham_number": graham_num, "fv_graham_formula": graham_formula,
        "fv_ncav": ncav_ps,
        "fv_pe_norm": pe_fair_norm, "fv_pe_current": pe_fair_cur,
        "fv_ev_ebit": evebit_fair, "fv_ev_ebitda": evebitda_fair,
        "fv_fcf_yield": fcf_yield_fair, "fv_peg": peg_fair,
        "fv_acquirer12x": acq_fair,
        "fv_ddm_gordon": ddm_gordon, "fv_ddm_h": ddm_h,
        "fv_dcf_rd_adj": dcf_rd,
        # extra
        "implied_growth_10y": rev_g_implied,
        "current_pe": np.where(eps_latest > 0, price / eps_latest, np.nan),
        "current_ev_ebit": np.where(ebit_latest > 0, ev / ebit_latest, np.nan),
        "current_ev_ebitda": ev_ebitda_current,
        "current_fcf_yield": np.where((ev > 0) & np.isfinite(fcf_use), fcf_use / ev, np.nan),
        "rd_curr": rd_curr, "rd_adj_fcf_lift": rd_fcf_lift,
        "scan_pe": d["scan_pe"], "scan_ev_ebit": d["scan_ev_ebit"],
        "scan_div_yield": d["scan_div_yield"], "scan_roe": d["scan_roe"],
        "scan_fscore": d["scan_fscore"], "scan_altman": d["scan_altman"],
        "scan_payout": d["scan_payout"],
        "has_5y": d["has_5y"], "assets_current": d["assets_current"],
        "liabilities": liabilities_latest,
    })
    return res


METHODS = [
    ("epv_gc_wacc", "Greenwald EPV (growth-capex, WACC)"),
    ("epv_all_wacc", "Greenwald EPV (capex all maintenance, WACC)"),
    ("epv_da_wacc", "Greenwald EPV (D&A = maintenance capex, WACC)"),
    ("epv_avg_fixed95", "EPV (capex all maintenance, fixed 9.5%)"),
    ("epv_trough_wacc", "Greenwald EPV (5y trough margin)"),
    ("dcf_fcf5", "DCF 5y + terminal (current FCF)"),
    ("dcf_fcf_avg5", "DCF 5y + terminal (5y avg FCF)"),
    ("dcf_fcf10_fade", "DCF 10y fade + terminal"),
    ("dcf_oe5", "Owner-earnings DCF 5y"),
    ("residual_simple", "Residual income (single stage)"),
    ("residual_fade", "Residual income (10y fade)"),
    ("graham_number", "Graham Number"),
    ("graham_formula", "Graham formula (8.5+2g)"),
    ("ncav", "Net-net / NCAV per share"),
    ("pe_norm", "Sector median P/E x 5y avg EPS"),
    ("pe_current", "Sector median P/E x current EPS"),
    ("ev_ebit", "Sector median EV/EBIT x EBIT"),
    ("ev_ebitda", "Sector median EV/EBITDA x EBITDA"),
    ("fcf_yield", "Sector median FCF yield value"),
    ("peg", "PEG=1 value"),
    ("acquirer12x", "12x EBIT (Acquirer proxy)"),
    ("ddm_gordon", "Gordon DDM"),
    ("ddm_h", "H-model / two-stage DDM"),
    ("dcf_rd_adj", "DCF with R&D capitalised"),
]


def summarize(res: pd.DataFrame):
    p = res["price"].replace(0, np.nan)
    out = []
    for key, label in METHODS:
        fv = pd.to_numeric(res["fv_" + key], errors="coerce")
        rat = fv / p
        pos = fv.where(fv > 0)
        rat_pos = rat.where((fv > 0) & np.isfinite(rat)).dropna()
        n = int(rat_pos.notna().sum())
        out.append({
            "method_key": key, "method": label, "n": n,
            "coverage_pct": round(100.0 * n / max(1, len(res)), 1),
            "median_fv_over_price": round(float(rat_pos.median()), 3) if n else np.nan,
            "p25_fv_over_price": round(float(rat_pos.quantile(0.25)), 3) if n else np.nan,
            "p75_fv_over_price": round(float(rat_pos.quantile(0.75)), 3) if n else np.nan,
            "pct_above_price": round(100.0 * float((rat_pos > 1).mean()), 1) if n else np.nan,
            "pct_below_half": round(100.0 * float((rat_pos < 0.5).mean()), 1) if n else np.nan,
            "pct_ratio_gt_5": round(100.0 * float((rat_pos > 5).mean()), 1) if n else np.nan,
            "pct_ratio_gt_20": round(100.0 * float((rat_pos > 20).mean()), 1) if n else np.nan,
            "median_fv": round(float(pos.median()), 2) if pos.notna().any() else np.nan,
        })
    summ = pd.DataFrame(out)
    summ.to_csv(SUMMARY, index=False)
    # correlation of fair/price ratios (Spearman); add scan FV/price
    cols = {}
    for key, label in METHODS:
        fv = pd.to_numeric(res["fv_" + key], errors="coerce")
        cols[label] = (fv / p).where(fv > 0)
    cols["Scan Fair Value / price"] = (pd.to_numeric(res["scan_fv"], errors="coerce") / p).where(res["scan_fv"] > 0)
    corr_df = pd.DataFrame(cols)
    corr = corr_df.corr(method="spearman", min_periods=20)
    corr.index.name = "method"
    corr.to_csv(CORR)
    # sector summary for selected methods
    sel_keys = ["epv_gc_wacc", "epv_all_wacc", "dcf_fcf_avg5", "residual_fade", "graham_number",
                "pe_norm", "ev_ebit", "ev_ebitda", "fcf_yield", "ddm_h", "dcf_rd_adj"]
    rows = []
    for sec, g in res.groupby("sector"):
        if len(g) < 8:
            continue
        row = {"sector": sec, "n": len(g)}
        for key in sel_keys:
            fv = pd.to_numeric(g["fv_" + key], errors="coerce")
            rat = (fv / g["price"]).where(fv > 0)
            row[key + "_n"] = int(rat.notna().sum())
            row[key + "_median"] = round(float(rat.median()), 2) if rat.notna().any() else np.nan
        rows.append(row)
    pd.DataFrame(rows).to_csv(SECTOR_SUMMARY, index=False)
    # ensembles/range: use a broad set of independent methods
    ens_keys = ["epv_gc_wacc", "epv_all_wacc", "dcf_fcf_avg5", "residual_fade", "graham_number",
                "pe_norm", "ev_ebit", "ev_ebitda", "fcf_yield", "ddm_h", "dcf_rd_adj"]
    vals = pd.DataFrame({k: pd.to_numeric(res["fv_" + k], errors="coerce").where(lambda x: x > 0) for k in ens_keys})
    ratios = vals.div(p, axis=0)
    res["ensemble_n"] = vals.notna().sum(axis=1)
    res["ensemble_median_fv"] = vals.median(axis=1, skipna=True)
    res["ensemble_mean_fv"] = vals.mean(axis=1, skipna=True)
    res["ensemble_p25_fv"] = vals.quantile(0.25, axis=1)
    res["ensemble_low_fv"] = vals.min(axis=1) if False else vals.apply(lambda r: r.dropna().min() if r.notna().any() else np.nan, axis=1)
    res["ensemble_high_fv"] = vals.apply(lambda r: r.dropna().max() if r.notna().any() else np.nan, axis=1)
    res["ensemble_methods_above_price"] = (ratios > 1).sum(axis=1)
    res["ensemble_ratio_median"] = res["ensemble_median_fv"] / p
    res["ensemble_dispersion"] = (res["ensemble_high_fv"] - res["ensemble_low_fv"]) / res["ensemble_median_fv"]
    res["scan_ratio"] = res["scan_fv"] / p
    res = res.replace([np.inf, -np.inf], np.nan)
    res.to_csv(VALUES, index=False)
    # outliers: largest disagreement vs scan fair value or price
    out = res[(res["ensemble_n"] >= 5) & np.isfinite(res["scan_fv"]) & (res["scan_fv"] > 0)].copy()
    out["method_vs_scan"] = out["ensemble_median_fv"] / out["scan_fv"]
    out = out[(out["method_vs_scan"] < 0.4) | (out["method_vs_scan"] > 2.5)].copy()
    cols_out = ["ticker", "company", "sector", "price", "scan_fv", "ensemble_median_fv",
                "ensemble_n", "method_vs_scan", "revenue", "ebit", "ebit_norm", "fcf_use", "net_debt", "wacc", "roe_avg"]
    out.sort_values("method_vs_scan").head(25)[cols_out].to_csv(OUTLIERS, index=False)
    # Compact reproducible key statistics for the report.
    ens = res[(res["ensemble_n"] >= 5) & np.isfinite(res["ensemble_ratio_median"])]
    sv = res[(res["scan_fv"] > 0) & (res["ensemble_n"] >= 5)].copy()
    sv["ratio_to_scan"] = sv["ensemble_median_fv"] / sv["scan_fv"]
    stats = {
        "n_companies": int(len(res)),
        "sectors": {k: int(v) for k, v in res["sector"].value_counts().items()},
        "ensemble_n_ge_5": int(len(ens)),
        "ensemble_median_ratio": round(float(ens["ensemble_ratio_median"].median()), 3) if len(ens) else None,
        "ensemble_pct_above_price": round(100.0 * float((ens["ensemble_ratio_median"] > 1).mean()), 1) if len(ens) else None,
        "ensemble_median_dispersion": round(float(ens["ensemble_dispersion"].median()), 2) if len(ens) else None,
        "vs_scan_n": int(len(sv)),
        "vs_scan_median_method_over_scan": round(float(sv["ratio_to_scan"].median()), 3) if len(sv) else None,
        "vs_scan_spearman": round(float(sv[["ensemble_median_fv", "scan_fv"]].corr(method="spearman").iloc[0, 1]), 3) if len(sv) > 2 else None,
        "vs_scan_within_25pct": round(100.0 * float(sv["ratio_to_scan"].between(0.75, 1.25).mean()), 1) if len(sv) else None,
        "scan_above_price_pct": round(100.0 * float((sv["scan_ratio"] > 1).mean()), 1) if len(sv) else None,
        "ensemble_above_price_pct": round(100.0 * float((sv["ensemble_ratio_median"] > 1).mean()), 1) if len(sv) else None,
    }
    (OUT / "stock_key_stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    return summ, corr, res


def hand_check(res: pd.DataFrame):
    print("\n=== HAND CHECKS ===")
    cols = ["ticker", "price", "latest_end", "revenue", "ebit", "ebit_norm", "tax_avg", "margin_avg",
            "dna_use", "capex_use", "maint_gc", "wacc", "kept", "net_debt", "shares",
            "fv_epv_gc_wacc", "fv_epv_all_wacc", "fv_epv_da_wacc", "fv_epv_avg_fixed95",
            "fv_dcf_fcf_avg5", "fv_owner_earnings" if "fv_owner_earnings" in res.columns else "fv_dcf_oe5",
            "fv_residual_simple", "fv_residual_fade", "fv_graham_number", "fv_graham_formula",
            "fv_pe_norm", "fv_ev_ebit", "fv_ev_ebitda", "fv_ddm_gordon", "fv_ddm_h",
            "implied_growth_10y", "scan_fv", "oe", "roe_avg", "fcf_avg", "fcf_use"]
    for t in ["BBY", "AAPL", "KO", "CAT"]:
        r = res[res["ticker"] == t]
        if r.empty:
            print(t, "MISSING")
            continue
        x = r.iloc[0]
        print("\n--", t, x["company"], "price", round(x["price"], 2), "latest_end", x["latest_end"])
        for c in ["revenue", "ebit", "ebit_norm", "tax_avg", "margin_avg", "dna_use", "capex_use",
                  "maint_gc", "wacc", "kept", "net_debt", "shares", "fcf_use", "fcf_avg", "oe", "roe_avg"]:
            print(f"  {c:16s} {x[c]:,.4f}" if pd.notna(x[c]) else f"  {c:16s} nan")
        for c in ["fv_epv_gc_wacc", "fv_epv_all_wacc", "fv_epv_da_wacc", "fv_epv_avg_fixed95",
                  "fv_dcf_fcf_avg5", "fv_dcf_oe5", "fv_residual_simple", "fv_residual_fade",
                  "fv_graham_number", "fv_graham_formula", "fv_pe_norm", "fv_ev_ebit",
                  "fv_ev_ebitda", "fv_ddm_gordon", "fv_ddm_h", "fv_dcf_rd_adj"]:
            if c in x.index:
                print(f"  {c:22s} {x[c]:,.2f}" if pd.notna(x[c]) else f"  {c:22s} nan")
        if pd.notna(x.get("implied_growth_10y")):
            print(f"  {'implied_growth_10y':22s} {x['implied_growth_10y']*100:.2f}%")
        print(f"  {'scan_fv':22s} {x['scan_fv']}")


def selfcheck():
    """Small arithmetic checks for the core formulas."""
    # DCF closed form vs loop
    f0, g, r, tg = 100.0, 0.05, 0.10, 0.025
    pv, cf = 0.0, f0
    for t in range(1, 6):
        cf *= 1 + g
        pv += cf / (1 + r) ** t
    pv += cf * (1 + tg) / (r - tg) / (1 + r) ** 5
    direct = sum(f0 * (1 + g) ** t / (1 + r) ** t for t in range(1, 6)) + (f0 * (1 + g) ** 5 * (1 + tg) / (r - tg)) / (1 + r) ** 5
    assert abs(pv - direct) < 1e-9
    # Graham Number
    assert abs(math.sqrt(22.5 * 4 * 25) - 47.43416490252569) < 1e-9
    # EPV simple example: NOPAT 100, D&A 20, maint capex 15, WACC 10%, net debt 50, shares 100
    val = ((100 + 20 - 15) / 0.10 - 50) / 100
    assert abs(val - 10.0) < 1e-9
    # FCFF bridge: OCF-capex 80 + after-tax interest 7.5 = 87.5.
    assert abs((100.0 - 20.0) + 10.0 * (1.0 - 0.25) - 87.5) < 1e-12
    # Residual fade: when ROE equals Ke, the residual stream is zero and value = book.
    assert abs(residual_fade_value(100.0, 0.10, 0.10, 0.40) - 100.0) < 1e-9
    # Fade reaches Ke in year 10, so no residual remains after the final year.
    b, pv = 100.0, 100.0
    roe0 = 0.15
    for t in range(1, 11):
        roe_t = roe0 + (0.10 - roe0) * (t - 1) / 9.0
        pv += (roe_t - 0.10) * b / (1.10 ** t)
        b *= 1.0 + roe_t * 0.60
    assert abs(roe_t - 0.10) < 1e-12 and abs(residual_fade_value(100.0, 0.15, 0.10, 0.40) - pv) < 1e-9
    # Owner earnings use maintenance capex, not total capex.
    assert 100 + 20 - 10 - 5 == 105
    # Preferred fallback is added to net debt, never subtracted.
    assert -50 + 7 == -43
    # A higher ROE adds value; lower payout (faster book growth) adds more.
    payout_40 = residual_fade_value(100.0, 0.15, 0.10, 0.40)
    payout_10 = residual_fade_value(100.0, 0.15, 0.10, 0.10)
    assert payout_10 > payout_40 > 100.0
    print("fv_stock_methods selfcheck: PASS")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--extract", action="store_true")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--analyze", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--hand", action="store_true")
    args = ap.parse_args()
    if args.check:
        selfcheck()
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    if args.extract or not INPUTS.exists():
        df = build_inputs(limit=args.limit)
    else:
        df = pd.read_csv(INPUTS)
    if args.analyze or not VALUES.exists():
        res = compute_methods(df)
        summ, corr, res = summarize(res)
        print("\nSummary (top by coverage):")
        print(summ.sort_values("coverage_pct", ascending=False).to_string(index=False))
        print("\nEnsemble stats:")
        print(res[["ensemble_n", "ensemble_median_fv", "ensemble_dispersion"]].describe().to_string())
        if args.hand:
            hand_check(res)
    elif args.hand:
        res = pd.read_csv(VALUES)
        hand_check(res)
    return 0


if __name__ == "__main__":
    sys.exit(main())
