import io
import os
import re
import sys
import time
import smtplib
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

try:
    from finvizfinance.screener.overview import Overview
    FINVIZ_AVAILABLE = True
except ImportError:
    FINVIZ_AVAILABLE = False

# ==============================================================================
# 1. PAGE CONFIG & MOBILE STYLING
# ==============================================================================
if "--scheduled" not in sys.argv:
    st.set_page_config(
        page_title="Institutional Stock Scanner",
        page_icon="📈",
        layout="centered",
        initial_sidebar_state="collapsed",
    )

    st.markdown("""
    <style>
        .block-container { padding-top: 1.0rem; padding-bottom: 2.5rem; padding-left: 0.7rem; padding-right: 0.7rem; max-width: 720px; }
        div[data-testid="stMetricValue"] { font-size: 1.25rem; }
        .stButton>button { width: 100%; border-radius: 10px; font-weight: 600; padding: 0.55rem 0.9rem; }
        div[data-testid="stDataFrame"] td, div[data-testid="stDataFrame"] th { padding: 4px 6px !important; font-size: 0.82rem !important; }
    </style>
    """, unsafe_allow_html=True)

# ==============================================================================
# 2. CONSTANTS, WEIGHTS & SECTOR-SPECIFIC FINANCIAL BENCHMARKS
# ==============================================================================
CARRIER_GATEWAYS = {
    "None (Push / Email Only)": "",
    "Verizon (@vtext.com)": "vtext.com",
    "AT&T (@txt.att.net)": "txt.att.net",
    "T-Mobile / Mint (@tmomail.net)": "tmomail.net",
    "US Cellular (@email.uscc.net)": "email.uscc.net",
    "Google Fi (@msg.fi.google.com)": "msg.fi.google.com",
    "Boost Mobile (@sms.myboostmobile.com)": "sms.myboostmobile.com",
    "Cricket (@sms.cricketwireless.net)": "sms.cricketwireless.net",
}

TEST_NAMES = [
    "Buffett Moat",
    "GARP",
    "Piotroski",
    "Quant Factor",
    "Ben Graham",
    "CAN SLIM",
    "ROIC Spread",
    "Cash Conv",
    "Margin Stab",
    "Low Disrupt",
    "Balance Sheet",
    "Low SBC",
]

# Original weights for Non-Financial stocks (FCF * 15 model)
WEIGHTS = {
    "Buffett Moat": 0.10,
    "GARP": 0.08,
    "Piotroski": 0.08,
    "Quant Factor": 0.06,
    "Ben Graham": 0.04,
    "CAN SLIM": 0.04,
    "ROIC Spread": 0.14,
    "Cash Conv": 0.12,
    "Margin Stab": 0.10,
    "Low Disrupt": 0.10,
    "Balance Sheet": 0.08,
    "Low SBC": 0.06,
}

# Sector-aligned weights for Financial & Insurance stocks (P/E + Justified P/B model)
FINANCIAL_WEIGHTS = {
    "Buffett Moat": 0.10,
    "GARP": 0.08,
    "Piotroski": 0.08,
    "Quant Factor": 0.08,
    "Ben Graham": 0.08,
    "CAN SLIM": 0.04,
    "ROIC Spread": 0.14,
    "Cash Conv": 0.10,
    "Margin Stab": 0.08,
    "Low Disrupt": 0.08,
    "Balance Sheet": 0.08,
    "Low SBC": 0.06,
}

COST_OF_EQUITY = 0.095  # 9.5% Financial Cost of Equity
FINANCIAL_GROWTH_TARGET = 0.070  # 7.0% Value Financial EPS/BVPS growth bar
FINANCIAL_MOS = 0.85  # 15% Financial Margin of Safety
FINANCIAL_SMALL_MOS = 0.82

FINANCIAL_TICKERS = {
    "PGR", "SEIC", "ALL", "CB", "TRV", "CINF", "ACGL", "HIG", "WRB",
    "AFL", "MET", "PRU", "BLK", "TROW", "AMP", "RJF", "AJG", "MMC",
    "JPM", "BAC", "USB", "MTB", "FITB", "MKL", "BRK-B",
}

SUBSECTOR_BENCHMARKS = {
    "Asset & Wealth Management": {
        "base_pe": 15.0, "min_pe": 11.5, "max_pe": 20.0,
        "pe_w": 0.65, "pb_w": 0.15, "analyst_w": 0.20, "max_de": 0.55,
    },
    "Insurance Brokers": {
        "base_pe": 18.0, "min_pe": 14.0, "max_pe": 23.0,
        "pe_w": 0.65, "pb_w": 0.15, "analyst_w": 0.20, "max_de": 1.15,
    },
    "Life & Health Insurance": {
        "base_pe": 10.5, "min_pe": 8.5, "max_pe": 14.5,
        "pe_w": 0.45, "pb_w": 0.35, "analyst_w": 0.20, "max_de": 0.85,
    },
    "Banking & Custody": {
        "base_pe": 11.5, "min_pe": 9.0, "max_pe": 14.5,
        "pe_w": 0.45, "pb_w": 0.35, "analyst_w": 0.20, "max_de": 1.50,
    },
    "P&C Insurance": {
        "base_pe": 13.5, "min_pe": 10.5, "max_pe": 18.0,
        "pe_w": 0.50, "pb_w": 0.30, "analyst_w": 0.20, "max_de": 0.65,
    },
}

SEC_HEADERS = {"User-Agent": "InstitutionalStockScanner research@example.com"}

LP_PATTERN = re.compile(
    r"(\bL\.?P\.?\b|\bMLP\b|LIMITED PARTNERSHIP|PARTNERS,\s*L\.?P\.?|ROYALTY TRUST)",
    re.IGNORECASE,
)

def is_partnership_entity(company_name: str, industry: str = "") -> bool:
    text = f"{company_name or ''} {industry or ''}"
    return bool(LP_PATTERN.search(text))

def is_financial_sector(ticker: str, sector: str, industry: str) -> bool:
    t = ticker.upper()
    if t in FINANCIAL_TICKERS:
        return True
    txt = f"{sector or ''} {industry or ''}".lower()
    return any(k in txt for k in [
        "financial", "insurance", "bank", "asset management", "wealth", "capital market",
    ])

def classify_financial_subsector(ticker: str, industry: str) -> str:
    t = ticker.upper()
    if t in {"SEIC", "BLK", "TROW", "AMP", "RJF", "BEN"}:
        return "Asset & Wealth Management"
    if t in {"AJG", "MMC", "BRO", "AON"}:
        return "Insurance Brokers"
    if t in {"AFL", "MET", "PRU", "UNM"}:
        return "Life & Health Insurance"
    if t in {"JPM", "BAC", "USB", "MTB", "FITB"}:
        return "Banking & Custody"
    ind = (industry or "").lower()
    if "asset" in ind or "wealth" in ind or "capital" in ind:
        return "Asset & Wealth Management"
    if "broker" in ind:
        return "Insurance Brokers"
    if "life" in ind:
        return "Life & Health Insurance"
    if "bank" in ind:
        return "Banking & Custody"
    return "P&C Insurance"

def compute_pe_pb_fair_value(
    price: float,
    eps: float,
    bvps: float,
    roe: float,
    eps_growth: float,
    subsector: str,
    analyst_target: float | None,
) -> dict:
    bench = SUBSECTOR_BENCHMARKS[subsector]
    roe_bonus = float(np.clip((roe - 0.12) * 18.0, -2.0, 3.8))
    growth_bonus = float(np.clip((eps_growth - 0.06) * 20.0, -1.5, 2.5))
    target_pe = float(np.clip(bench["base_pe"] + roe_bonus + growth_bonus, bench["min_pe"], bench["max_pe"]))
    pe_fair = (eps * target_pe) if eps > 0 else price

    roe_spread = roe - COST_OF_EQUITY
    justified_pb = float(np.clip(
        1.0 + max(roe_spread, -0.04) * 12.5 + max(eps_growth - 0.04, 0.0) * 5.0,
        0.85,
        4.75,
    ))
    pb_fair = (bvps * justified_pb) if bvps > 0 else pe_fair

    if analyst_target and analyst_target > 0:
        fair_val = (
            bench["pe_w"] * pe_fair
            + bench["pb_w"] * pb_fair
            + bench["analyst_w"] * analyst_target
        )
    else:
        w_sum = bench["pe_w"] + bench["pb_w"]
        fair_val = (bench["pe_w"] / w_sum) * pe_fair + (bench["pb_w"] / w_sum) * pb_fair

    return {
        "target_pe": round(target_pe, 2),
        "justified_pb": round(justified_pb, 2),
        "pe_fair": round(pe_fair, 2),
        "pb_fair": round(pb_fair, 2),
        "fair_val": round(fair_val, 2),
    }

def get_secret_default(key: str, fallback: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.environ.get(key, fallback)

# ==============================================================================
# 3. SEC EDGAR & UNIVERSE DISCOVERY HELPERS
# ==============================================================================
@st.cache_data(ttl=86400, show_spinner=False)
def load_sec_cik_map() -> dict:
    try:
        r = requests.get("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS, timeout=10)
        if r.status_code == 200:
            data = r.json()
            return {v["ticker"].upper(): str(v["cik_str"]).zfill(10) for v in data.values()}
    except Exception:
        pass
    return {}

@st.cache_data(ttl=43200, show_spinner=False)
def fetch_sec_xbrl_metrics(ticker: str, cik: str) -> dict:
    out = {"sec_margin_std": np.nan, "sec_sbc_ocf": np.nan, "sec_dilution_cagr": np.nan, "altman_z": np.nan}
    if not cik:
        return out
    try:
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        r = requests.get(url, headers=SEC_HEADERS, timeout=10)
        if r.status_code != 200:
            return out
        us_gaap = r.json().get("facts", {}).get("us-gaap", {})

        def latest_annual_series(tags, n=5):
            for tag in tags:
                units = us_gaap.get(tag, {}).get("units", {})
                vals = units.get("USD") or units.get("shares") or []
                annual = [
                    (x.get("end", ""), float(x["val"]))
                    for x in vals
                    if x.get("form") == "10-K" and x.get("fp") == "FY" and "val" in x
                ]
                if annual:
                    df_s = pd.DataFrame(annual, columns=["end", "val"]).drop_duplicates("end").sort_values("end")
                    return df_s.tail(n)["val"].tolist()
            return []

        revs = latest_annual_series(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"], 5)
        op_inc = latest_annual_series(["OperatingIncomeLoss"], 5)
        if len(revs) >= 3 and len(op_inc) == len(revs) and all(x > 0 for x in revs):
            margins = [o / r for o, r in zip(op_inc, revs)]
            out["sec_margin_std"] = round(float(np.std(margins)) * 100, 2)

        sbc = latest_annual_series(["ShareBasedCompensation", "AllocatedShareBasedCompensationExpense"], 1)
        ocf = latest_annual_series(["NetCashProvidedByUsedInOperatingActivities"], 1)
        if sbc and ocf and ocf[-1] > 0:
            out["sec_sbc_ocf"] = round((sbc[-1] / ocf[-1]) * 100, 1)

        shares = latest_annual_series(["WeightedAverageNumberOfDilutedSharesOutstanding", "CommonStockSharesOutstanding"], 4)
        if len(shares) >= 3 and shares[0] > 0:
            yrs = len(shares) - 1
            cagr = ((shares[-1] / shares[0]) ** (1.0 / yrs)) - 1.0
            out["sec_dilution_cagr"] = round(cagr * 100, 2)

        assets = latest_annual_series(["Assets"], 1)
        curr_a = latest_annual_series(["AssetsCurrent"], 1)
        curr_l = latest_annual_series(["LiabilitiesCurrent"], 1)
        re_earn = latest_annual_series(["RetainedEarningsAccumulatedDeficit"], 1)
        ebit = latest_annual_series(["OperatingIncomeLoss"], 1)
        liab = latest_annual_series(["Liabilities"], 1)
        eq = latest_annual_series(["StockholdersEquity"], 1)
        if assets and assets[-1] > 0 and curr_a and curr_l and re_earn and ebit and liab and liab[-1] > 0 and eq and revs:
            ta = assets[-1]
            wc = curr_a[-1] - curr_l[-1]
            z = (
                1.2 * (wc / ta)
                + 1.4 * (re_earn[-1] / ta)
                + 3.3 * (ebit[-1] / ta)
                + 0.6 * (eq[-1] / liab[-1])
                + 1.0 * (revs[-1] / ta)
            )
            out["altman_z"] = round(float(z), 2)
    except Exception:
        pass
    return out

@st.cache_data(ttl=3600, show_spinner=False)
def discover_market_candidates(max_candidates: int = 150) -> tuple[list, dict]:
    meta_map = {}
    if FINVIZ_AVAILABLE:
        try:
            seen = ["PGR", "SEIC", "ALL"]
            # General market FCF/ROE screen (original) + Financial/Insurance Value P/E & P/B screen
            screen_configs = [
                {
                    "Market Cap.": "+Small (over $300mln)",
                    "Return on Equity": "Over +15%",
                    "Debt/Equity": "Under 0.6",
                    "Price/Free Cash Flow": "Under 30",
                },
                {
                    "Sector": "Financial",
                    "Market Cap.": "+Mid (over $2bln)",
                    "Return on Equity": "Over +10%",
                    "P/E": "Under 22",
                    "P/B": "Under 6",
                },
            ]
            for filters_dict in screen_configs:
                foverview = Overview()
                foverview.set_filter(filters_dict=filters_dict)
                df_fv = foverview.screener_view(order="Return on Equity", ascend=False)
                if df_fv is not None and not df_fv.empty and "Ticker" in df_fv.columns:
                    for _, r in df_fv.iterrows():
                        t = str(r.get("Ticker", "")).strip().upper()
                        comp = str(r.get("Company", "")).strip()
                        sec = str(r.get("Sector", "")).strip()
                        ind = str(r.get("Industry", "")).strip()
                        if not t or is_partnership_entity(comp, ind):
                            continue
                        if t not in meta_map:
                            meta_map[t] = {"Company": comp, "Sector": sec, "Industry": ind}
                        if t not in seen:
                            seen.append(t)
            if seen:
                return seen[:max_candidates], meta_map
        except Exception:
            pass

    fallback = [
        "PGR", "SEIC", "ALL", "ACGL", "AJG", "BRO", "HIG", "TRV", "CINF", "AFL", "TROW", "JPM", "CB",
        "UNH", "MSFT", "GOOGL", "TEL", "JKHY", "FIX", "AOS", "MLI", "NYT", "STRL", "CTAS", "KLAC", "LLY", "MU", "AAPL",
    ]
    return fallback[:max_candidates], meta_map

# ==============================================================================
# 4. DUAL-MODE 12-TEST SCORING ENGINE (FCF FOR GENERAL / P&E+P&B FOR FINANCIALS)
# ==============================================================================
@st.cache_data(ttl=21600, show_spinner=False)
def _cached_audit_ticker(ticker: str, cik: str, fv_company: str = "", fv_sector: str = "", fv_industry: str = "") -> dict | None:
    try:
        tk = yf.Ticker(ticker)
        info = {}
        try:
            info = tk.info or {}
        except Exception:
            info = {}

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        hi_52 = info.get("fiftyTwoWeekHigh")
        lo_52 = info.get("fiftyTwoWeekLow")
        mkt_cap = info.get("marketCap") or 0.0
        shares_out = info.get("sharesOutstanding") or 0.0

        hist = tk.history(period="3y")
        if not price or pd.isna(price):
            if hist.empty:
                return None
            price = float(hist["Close"].iloc[-1])

        hi_52 = hi_52 or (float(hist["High"].tail(252).max()) if not hist.empty else price)
        lo_52 = lo_52 or (float(hist["Low"].tail(252).min()) if not hist.empty else price)

        name = info.get("shortName") or fv_company or ticker
        sector = info.get("sector") or fv_sector or "Other"
        industry = info.get("industry") or fv_industry or "General"

        if is_partnership_entity(name, industry):
            return None

        pe = info.get("trailingPE") or info.get("forwardPE") or np.nan
        pb = info.get("priceToBook") or np.nan
        roe = float(info.get("returnOnEquity") or 0.0)
        roa = float(info.get("returnOnAssets") or (roe * 0.6))
        de_raw = info.get("debtToEquity")
        de_ratio = (float(de_raw) / 100.0) if de_raw is not None else 0.25
        curr_ratio = float(info.get("currentRatio") or 1.5)
        eps_growth = float(info.get("earningsQuarterlyGrowth") or info.get("earningsGrowth") or 0.0)
        rev_growth = float(info.get("revenueGrowth") or 0.0)
        fcf = float(info.get("freeCashflow") or 0.0)
        net_inc = float(info.get("netIncomeToCommon") or 0.0)
        total_cash = float(info.get("totalCash") or 0.0)
        total_debt = float(info.get("totalDebt") or 0.0)
        ebitda = float(info.get("ebitda") or max(net_inc * 1.35, 1.0))
        gross_margins = float(info.get("grossMargins") or 0.0)
        op_margins = float(info.get("operatingMargins") or 0.0)
        payout_ratio = float(info.get("payoutRatio") or 0.25)
        analyst_target = info.get("targetMeanPrice")
        if not shares_out and mkt_cap > 0 and price > 0:
            shares_out = mkt_cap / price

        beta = float(info.get("beta") or 1.0)
        div_yield = float(info.get("dividendYield") or 0.0) * 100.0
        if len(hist) > 60:
            rets = hist["Close"].pct_change().dropna()
            vol_3y = float(rets.std() * np.sqrt(252) * 100)
        else:
            vol_3y = round(beta * 18.0, 1)

        sec = fetch_sec_xbrl_metrics(ticker, cik)
        cap_tier = "Large-Cap" if mkt_cap >= 10e9 else ("Mid-Cap" if mkt_cap >= 2e9 else "Small-Cap")
        pct_from_hi = ((price - hi_52) / hi_52) if hi_52 else -0.15
        pos_52w = ((price - lo_52) / (hi_52 - lo_52) * 100) if (hi_52 > lo_52) else 50.0
        pe_val = float(pe) if pd.notna(pe) else 99.0
        pb_val = float(pb) if pd.notna(pb) else 99.0

        if is_financial_sector(ticker, sector, industry):
            # NEW SPECS: Financial / Insurance P/E + Justified P/B Valuation
            subsector = classify_financial_subsector(ticker, industry)
            bench = SUBSECTOR_BENCHMARKS[subsector]
            eps = float(info.get("trailingEps") or (price / pe_val if pe_val < 99 and pe_val > 0 else 0.0))
            bvps = float(info.get("bookValue") or (price / pb_val if pb_val < 99 and pb_val > 0 else 0.0))

            val = compute_pe_pb_fair_value(price, eps, bvps, roe, eps_growth, subsector, analyst_target)
            fair_val = val["fair_val"]
            roe_spread = (roe - COST_OF_EQUITY) * 100.0
            graham_prod = pe_val * pb_val

            gates = []
            if eps <= 0:
                gates.append("NEG_EARNINGS")
            if de_ratio > bench["max_de"] * 1.8:
                gates.append("EXCESS_LEVERAGE")
            if pd.notna(sec["sec_dilution_cagr"]) and sec["sec_dilution_cagr"] > 3.5:
                gates.append("DILUTION>3.5%")

            moat_pillars = sum([
                roe >= 0.14,
                op_margins >= 0.15,
                de_ratio <= bench["max_de"],
                div_yield >= 1.0,
            ])

            test_scores = {
                "Buffett Moat": 2 if (roe >= 0.15 and de_ratio <= bench["max_de"] and moat_pillars >= 3) else (1 if roe >= 0.115 else 0),
                "GARP": 2 if (eps_growth >= FINANCIAL_GROWTH_TARGET and pe_val <= 20) else (1 if eps_growth >= 0.035 and pe_val <= 25 else 0),
                "Piotroski": 2 if (roe > 0.10 and de_ratio <= bench["max_de"] and eps_growth > 0) else 1,
                "Quant Factor": 2 if (roe >= 0.16 and pe_val <= 17.5 and pb_val <= val["justified_pb"] * 1.15) else (1 if roe >= 0.12 and pe_val <= 20 else 0),
                "Ben Graham": 2 if (pe_val <= 15.0 and (pb_val <= 1.8 or graham_prod <= 24.0)) else (1 if pe_val <= 18.5 and graham_prod <= 42.0 else 0),
                "CAN SLIM": 2 if (eps_growth >= 0.08 and pct_from_hi >= -0.18) else (1 if eps_growth >= 0.04 or pct_from_hi >= -0.12 else 0),
                "ROIC Spread": 2 if roe_spread >= 6.0 else (1 if roe_spread >= 2.0 else 0),
                "Cash Conv": 2 if (eps > 0 and payout_ratio <= 0.65 and op_margins >= 0.14) else (1 if eps > 0 else 0),
                "Margin Stab": 2 if vol_3y <= 30.0 else (1 if vol_3y <= 38.0 else 0),
                "Low Disrupt": 2 if (moat_pillars >= 3 and vol_3y <= 30.0) else (1 if moat_pillars >= 2 else 0),
                "Balance Sheet": 2 if de_ratio <= bench["max_de"] else (1 if de_ratio <= bench["max_de"] * 1.4 else 0),
                "Low SBC": 2 if div_yield >= 1.5 else (1 if div_yield >= 0.5 else 0),
            }
            active_weights = FINANCIAL_WEIGHTS
            spread_metric = roe_spread
            fcf_conv_pct = 0.0
            is_core = (test_scores["Margin Stab"] >= 1 and test_scores["Buffett Moat"] >= 1 and vol_3y <= 40.0 and not gates)
            mos = FINANCIAL_SMALL_MOS if cap_tier == "Small-Cap" else FINANCIAL_MOS
            val_model_label = "P/E + P/B"
            applied_fcf_mult = np.nan
        else:
            # NON-FINANCIAL SPECS: Base FCF * 15 (capped up to 21x for low-risk high-ROIC compounders), ROIC Spread & Altman Z
            fcf_conv = (fcf / net_inc) if (net_inc and net_inc > 0) else (0.85 if fcf > 0 else 0.0)
            net_debt_ebitda = (total_debt - total_cash) / ebitda if ebitda > 0 else 0.0
            approx_roic = roe * (1.0 / (1.0 + max(de_ratio, 0.0))) if roe > 0 else roa
            roic_spread = (approx_roic - 0.085) * 100.0

            gates = []
            if pd.notna(sec["altman_z"]) and sec["altman_z"] < 1.8:
                gates.append("Z<1.8")
            if net_debt_ebitda > 4.0:
                gates.append("DEBT>4x")
            if pd.notna(sec["sec_dilution_cagr"]) and sec["sec_dilution_cagr"] > 3.5:
                gates.append("DILUTION>3.5%")
            if fcf < 0 and net_inc < 0:
                gates.append("CASH_BURN")

            margin_std_val = float(sec["sec_margin_std"]) if pd.notna(sec["sec_margin_std"]) else 2.5
            qualifies_compounder = (
                not gates
                and roic_spread >= 10.0
                and net_debt_ebitda <= 1.5
                and margin_std_val <= 3.0
                and eps_growth > 0.10
            )
            applied_fcf_mult = round(float(np.clip(15.0 + (eps_growth - 0.10) * 55.0 + max(0.0, roic_spread - 15.0) * 0.12, 15.0, 21.0)), 1) if qualifies_compounder else 15.0

            if fcf > 0 and shares_out > 0:
                fcf_val = (fcf / shares_out) * applied_fcf_mult
                if analyst_target and analyst_target > 0:
                    fair_val = (0.55 * analyst_target) + (0.45 * min(fcf_val, analyst_target * 1.25))
                else:
                    fair_val = fcf_val
            elif analyst_target and analyst_target > 0:
                fair_val = analyst_target
            else:
                fair_val = price * 1.05

            moat_pillars = sum([
                roe >= 0.18,
                gross_margins >= 0.35,
                de_ratio < 0.50 and fcf > 0,
                rev_growth >= 0.05 or roa >= 0.10,
            ])

            t_buffett = 2 if (roe >= 0.15 and de_ratio < 0.60 and moat_pillars >= 3) else (1 if (roe >= 0.12 and moat_pillars >= 2) else 0)
            t_garp = 2 if (eps_growth >= 0.12 and pe_val < 28 and fcf_conv >= 0.60) else (1 if (eps_growth >= 0.05 and pe_val < 35) else 0)
            pio_raw = sum([roe > 0, fcf_conv >= 0.80, de_ratio < 0.50, curr_ratio >= 1.2, eps_growth > 0])
            t_piotroski = 2 if pio_raw >= 4 else (1 if pio_raw == 3 else 0)
            q_raw = sum([roe >= 0.22, pe_val <= 20, de_ratio <= 0.30])
            t_quant = 2 if q_raw == 3 else (1 if q_raw == 2 else 0)
            t_graham = 2 if (pe_val <= 15 and (pb_val <= 2.0 or (pe_val * pb_val) <= 22.5) and curr_ratio >= 1.5) else (1 if (pe_val <= 18 and pb_val <= 2.5) else 0)
            t_canslim = 2 if (eps_growth >= 0.20 and pct_from_hi >= -0.15) else (1 if (eps_growth >= 0.15 or pct_from_hi >= -0.10) else 0)
            t_roic = 2 if roic_spread >= 10 else (1 if roic_spread >= 3 else 0)
            t_cash = 2 if fcf_conv >= 0.90 else (1 if fcf_conv >= 0.70 else 0)
            t_margin = (2 if sec["sec_margin_std"] <= 2.5 else (1 if sec["sec_margin_std"] <= 6.0 else 0)) if pd.notna(sec["sec_margin_std"]) else (2 if vol_3y <= 26 else (1 if vol_3y <= 38 else 0))
            t_disrupt = 2 if (moat_pillars >= 3 and t_margin >= 1) else (1 if moat_pillars >= 2 else 0)
            z_req = 3.5 if cap_tier == "Small-Cap" else 3.0
            t_bs = 2 if (net_debt_ebitda <= 0.5 and (pd.isna(sec["altman_z"]) or sec["altman_z"] >= z_req)) else (1 if net_debt_ebitda <= 2.0 else 0)
            t_sbc = (2 if sec["sec_sbc_ocf"] <= 8.0 else (1 if sec["sec_sbc_ocf"] <= 18.0 else 0)) if pd.notna(sec["sec_sbc_ocf"]) else 1

            test_scores = {
                "Buffett Moat": t_buffett,
                "GARP": t_garp,
                "Piotroski": t_piotroski,
                "Quant Factor": t_quant,
                "Ben Graham": t_graham,
                "CAN SLIM": t_canslim,
                "ROIC Spread": t_roic,
                "Cash Conv": t_cash,
                "Margin Stab": t_margin,
                "Low Disrupt": t_disrupt,
                "Balance Sheet": t_bs,
                "Low SBC": t_sbc,
            }
            active_weights = WEIGHTS
            spread_metric = roic_spread
            fcf_conv_pct = round(fcf_conv * 100, 0)
            is_core = (t_margin == 2 and t_buffett >= 1 and vol_3y <= 42.0 and not gates)
            is_fortress = (not gates and vol_3y <= 26.0 and margin_std_val <= 2.3 and net_debt_ebitda <= 1.3 and roic_spread >= 12.0 and eps_growth >= 0.12)
            mos = 0.75 if cap_tier == "Small-Cap" else (0.85 if is_fortress else 0.78)
            val_model_label = "FCF x 15"

        passed_cnt = sum(1 for v in test_scores.values() if v == 2)
        partial_cnt = sum(1 for v in test_scores.values() if v == 1)
        failed_cnt = sum(1 for v in test_scores.values() if v == 0)
        composite = sum((test_scores[k] / 2.0) * active_weights[k] for k in test_scores) * 100.0
        if gates:
            composite *= 0.70

        inst_pts = sum(test_scores[k] for k in ["ROIC Spread", "Cash Conv", "Margin Stab", "Low Disrupt", "Balance Sheet", "Low SBC"])
        strat_pts = sum(test_scores[k] for k in ["Buffett Moat", "GARP", "Piotroski", "Quant Factor", "Ben Graham", "CAN SLIM"])

        risk_score = 98.0 - (len(gates) * 24.0) - max(0.0, vol_3y - 22.0) * 1.1 - max(0.0, beta - 1.05) * 14.0
        risk_score = int(np.clip(round(risk_score), 12, 99))
        growth_score = int(np.clip(round(((eps_growth * 100.0) / 22.0) * 42.0 + ((rev_growth * 100.0) / 16.0) * 28.0 + ((spread_metric + 4.0) / 22.0) * 30.0), 10, 99))
        upside_pct = round(((fair_val - price) / price) * 100.0, 1) if price > 0 else 0.0

        bucket = "Core Quality" if is_core else "Tactical / Cyclical"
        if is_core:
            safe_buy = round(fair_val * mos, 2)
            diff_pct = ((safe_buy - price) / price) * 100.0
            fin_buy_ok = (pct_from_hi <= -0.05) or (eps_growth >= 0.08)
            if price <= safe_buy and ((val_model_label == "P/E + P/B" and fin_buy_ok) or pct_from_hi <= -0.10):
                status = "IN BUY ZONE"
            elif price <= safe_buy:
                status = "At 52W High (Watch)"
            elif diff_pct >= -8.0:
                status = f"Near ({abs(diff_pct):.0f}% dip)"
            else:
                status = f"Wait ({abs(diff_pct):.0f}% dip)"
        else:
            safe_buy = round(price * 0.925, 2)
            diff_pct = -7.5
            status = f"Stop ${safe_buy}"

        return {
            "Ticker": ticker,
            "Company": name,
            "Sector": sector,
            "Industry": industry,
            "Cap Tier": cap_tier,
            "Valuation Model": val_model_label,
            "Applied FCF Mult": applied_fcf_mult,
            "Bucket": bucket,
            "Composite Score": round(composite, 1),
            "Risk Score": risk_score,
            "Growth Score": growth_score,
            "12-Test": f"{passed_cnt}P/{partial_cnt}M/{failed_cnt}F",
            "Strat Pts (/12)": strat_pts,
            "Inst Pts (/12)": inst_pts,
            "Moat Pillars (/4)": moat_pillars,
            "Price": round(float(price), 2),
            "Fair Value": round(float(fair_val), 2),
            "Upside %": upside_pct,
            "Safe Buy / Stop": safe_buy,
            "% Diff": round(diff_pct, 1),
            "Status": status,
            "P/E": round(pe_val, 1) if pe_val < 99 else np.nan,
            "P/B": round(pb_val, 2) if pb_val < 99 else np.nan,
            "ROE %": round(roe * 100, 1),
            "ROIC Spread %": round(spread_metric, 1),
            "FCF Conv %": fcf_conv_pct,
            "Altman Z": sec["altman_z"],
            "SEC SBC %": sec["sec_sbc_ocf"],
            "3Y Vol %": round(vol_3y, 1),
            "Beta": round(beta, 2),
            "Div Yield %": round(div_yield, 2),
            "52W Pos %": round(pos_52w, 0),
            "Gates": ", ".join(gates) if gates else "PASS",
            "Test Breakdown": test_scores,
        }
    except Exception:
        return None

def analyze_single_ticker(ticker: str, cik_map: dict, meta_map: dict | None = None, pace: bool = False) -> dict | None:
    sym = ticker.strip().upper().replace(".", "-")
    if not sym:
        return None
    meta = (meta_map or {}).get(sym, {})
    res = _cached_audit_ticker(
        sym,
        cik_map.get(sym, ""),
        meta.get("Company", ""),
        meta.get("Sector", ""),
        meta.get("Industry", ""),
    )
    if pace:
        time.sleep(0.15)
    return res

# ==============================================================================
# 5. NOTIFICATION ENGINE (NTFY PUSH + GMAIL EMAIL + EXCEL ATTACHMENT)
# ==============================================================================
def dispatch_alerts(
    subject: str,
    body_text: str,
    short_sms: str,
    ntfy_topic: str,
    recipient_email: str,
    phone_digits: str,
    carrier_domain: str,
    sender_email: str,
    sender_app_pw: str,
    excel_bytes: bytes | None = None,
    excel_filename: str = "Institutional_Scan.xlsx",
) -> list[str]:
    logs = []
    if ntfy_topic.strip():
        clean_topic = re.sub(r"[^a-zA-Z0-9_-]", "", ntfy_topic.strip())
        try:
            r = requests.post(
                f"https://ntfy.sh/{clean_topic}",
                data=short_sms.encode("utf-8"),
                headers={"Title": subject[:60], "Priority": "high", "Tags": "chart_with_upwards_trend"},
                timeout=10,
            )
            if r.status_code == 200:
                logs.append(f"Phone push sent to ntfy topic '{clean_topic}'.")
            else:
                logs.append(f"ntfy returned status {r.status_code}.")
        except Exception as e:
            logs.append(f"ntfy error: {e}")

    clean_pw = sender_app_pw.replace(" ", "").strip()
    clean_sender = sender_email.strip()
    clean_recip = recipient_email.strip()
    clean_phone = re.sub(r"\D", "", phone_digits)
    sms_addr = f"{clean_phone}@{carrier_domain}" if (len(clean_phone) == 10 and carrier_domain) else ""

    if (clean_recip or sms_addr) and clean_sender and clean_pw:
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
                server.login(clean_sender, clean_pw)
                if clean_recip:
                    msg = MIMEMultipart()
                    msg["From"] = clean_sender
                    msg["To"] = clean_recip
                    msg["Subject"] = subject
                    msg.attach(MIMEText(body_text, "plain"))
                    if excel_bytes:
                        part = MIMEApplication(excel_bytes, Name=excel_filename)
                        part["Content-Disposition"] = f'attachment; filename="{excel_filename}"'
                        msg.attach(part)
                    server.sendmail(clean_sender, clean_recip, msg.as_string())
                    logs.append(f"Email sent to {clean_recip}.")
                if sms_addr:
                    sms_msg = MIMEText(short_sms[:155])
                    sms_msg["From"] = clean_sender
                    sms_msg["To"] = sms_addr
                    sms_msg["Subject"] = "Buy Alert"
                    server.sendmail(clean_sender, sms_addr, sms_msg.as_string())
                    logs.append(f"SMS text sent to {sms_addr}.")
        except Exception as e:
            logs.append(f"Gmail/SMS error: {e}")
    elif (clean_recip or sms_addr) and not (clean_sender and clean_pw):
        logs.append("Email/SMS skipped: enter Sender Gmail and 16-letter App Password to enable email/SMS.")

    if not logs:
        logs.append("No alert channel configured yet.")
    return logs

# ==============================================================================
# 6. PORTFOLIO, INDUSTRY, TEST LEADERS & EXCEL EXPORT HELPERS
# ==============================================================================
def build_top10_portfolio(df: pd.DataFrame, budget: float) -> pd.DataFrame:
    scored = df.copy()
    scored["PriorityScore"] = (
        scored["Composite Score"]
        + np.where(scored["Status"] == "IN BUY ZONE", 24.0, np.where(scored["% Diff"] >= -8.0, 12.0, 0.0))
        + np.clip(scored["Upside %"] * 0.35, -8.0, 16.0)
        + scored["Risk Score"] * 0.16
        + scored["Growth Score"] * 0.14
    )
    core_sorted = scored[scored["Bucket"] == "Core Quality"].sort_values("PriorityScore", ascending=False)
    picks = []
    ind_counts, used_tickers, sec_counts = {}, set(), {}

    for _, r in core_sorted.iterrows():
        if len(picks) >= 10:
            break
        if ind_counts.get(r["Industry"], 0) < 1 and sec_counts.get(r["Sector"], 0) < 3:
            picks.append(r)
            ind_counts[r["Industry"]] = ind_counts.get(r["Industry"], 0) + 1
            used_tickers.add(r["Ticker"])
            sec_counts[r["Sector"]] = sec_counts.get(r["Sector"], 0) + 1

    for _, r in core_sorted[core_sorted["Status"] == "IN BUY ZONE"].iterrows():
        if len(picks) >= 10:
            break
        if r["Ticker"] not in used_tickers and ind_counts.get(r["Industry"], 0) < 2 and sec_counts.get(r["Sector"], 0) < 3:
            picks.append(r)
            ind_counts[r["Industry"]] = ind_counts.get(r["Industry"], 0) + 1
            used_tickers.add(r["Ticker"])
            sec_counts[r["Sector"]] = sec_counts.get(r["Sector"], 0) + 1

    if len(picks) < 10:
        for _, r in scored.sort_values("PriorityScore", ascending=False).iterrows():
            if len(picks) >= 10:
                break
            if r["Ticker"] not in used_tickers and sec_counts.get(r["Sector"], 0) < 3:
                picks.append(r)
                used_tickers.add(r["Ticker"])
                sec_counts[r["Sector"]] = sec_counts.get(r["Sector"], 0) + 1

    selected = pd.DataFrame(picks) if picks else df.head(10).copy()
    buy_boost = np.where(selected["Status"] == "IN BUY ZONE", 1.25, np.where(selected["% Diff"] >= -8.0, 1.05, 0.80))
    selected["Raw_W"] = (selected["Composite Score"] * buy_boost) / selected["3Y Vol %"].clip(lower=12.0)
    selected["Weight"] = selected["Raw_W"] / selected["Raw_W"].sum()

    for _ in range(5):
        sec_sum = selected.groupby("Sector")["Weight"].transform("sum")
        if (sec_sum <= 0.25 + 1e-4).all():
            break
        for sec, grp in selected.groupby("Sector"):
            if grp["Weight"].sum() > 0.25:
                selected.loc[selected["Sector"] == sec, "Weight"] *= (0.25 / grp["Weight"].sum())
        deficit = 1.0 - selected["Weight"].sum()
        uncapped = selected.groupby("Sector")["Weight"].transform("sum") < 0.2499
        if uncapped.any() and deficit > 0:
            selected.loc[uncapped, "Weight"] += deficit * (selected.loc[uncapped, "Weight"] / selected.loc[uncapped, "Weight"].sum())

    selected["Weight %"] = (selected["Weight"] * 100).round(1)
    selected["Alloc ($)"] = (selected["Weight"] * budget).round(2)
    selected["Shares"] = (selected["Alloc ($)"] / selected["Price"].replace(0, np.nan)).round(4)
    return selected[[
        "Ticker", "Valuation Model", "Composite Score", "Risk Score", "Growth Score", "Price", "Safe Buy / Stop",
        "Status", "12-Test", "Bucket", "Alloc ($)", "Weight %",
        "Industry", "Company", "Sector", "Rank", "Test Breakdown",
    ]]

def to_excel_bytes(df: pd.DataFrame, top10: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    export_cols = [c for c in df.columns if c != "Test Breakdown"]
    top10_export = [c for c in top10.columns if c != "Test Breakdown"]
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df[df["Bucket"] == "Core Quality"][export_cols].to_excel(writer, sheet_name="1_Core_Quality", index=False)
        df[df["Bucket"] != "Core Quality"][export_cols].to_excel(writer, sheet_name="2_Tactical_Cyclical", index=False)
        top10[top10_export].to_excel(writer, sheet_name="3_Top10_Portfolio", index=False)
        df[export_cols].to_excel(writer, sheet_name="4_Full_Universe", index=False)
    return buf.getvalue()

# ==============================================================================
# 7. HEADLESS SCHEDULED MODE
# ==============================================================================
def run_scheduled_headless():
    cik_map = load_sec_cik_map()
    candidates, meta_map = discover_market_candidates(max_candidates=150)
    results = []
    for sym in candidates:
        row = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True)
        if row:
            results.append(row)
    if not results:
        print("No data returned from market scan.")
        return

    df = pd.DataFrame(results).sort_values(
        by=["Composite Score", "Inst Pts (/12)", "ROIC Spread %"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)

    top10 = build_top10_portfolio(df, budget=100.0)
    excel_data = to_excel_bytes(df, top10)
    excel_name = f"Institutional_Scan_{datetime.date.today().isoformat()}.xlsx"

    min_score = float(get_secret_default("ALERT_MIN_SCORE", "70"))
    buy_hits = df[
        (df["Bucket"] == "Core Quality")
        & (df["Status"] == "IN BUY ZONE")
        & (df["Composite Score"] >= min_score)
    ]
    if buy_hits.empty:
        print(f"Scan complete ({len(df)} corporations audited). No Core Quality stocks in Buy Zone right now.")
        return

    nl = chr(10)
    lines = [
        f"{r['Ticker']} ({r['Valuation Model']}) | Price: ${r['Price']} <= Buy: ${r['Safe Buy / Stop']} | Score: {r['Composite Score']}/100"
        for _, r in buy_hits.iterrows()
    ]
    sms_txt = "BUY ZONE: " + "; ".join([f"{r['Ticker']} ${r['Price']}" for _, r in buy_hits.iterrows()])
    body_txt = f"Institutional Scanner Scheduled Alert ({datetime.date.today()}):{nl}{nl}" + nl.join(lines)
    carrier_sel = get_secret_default("ALERT_CARRIER", "None (Push / Email Only)")
    for line in dispatch_alerts(
        subject=f"Buy Zone Alert: {', '.join(buy_hits['Ticker'].tolist())}",
        body_text=body_txt,
        short_sms=sms_txt,
        ntfy_topic=get_secret_default("NTFY_TOPIC", ""),
        recipient_email=get_secret_default("ALERT_RECIPIENT_EMAIL", ""),
        phone_digits=get_secret_default("ALERT_PHONE", ""),
        carrier_domain=CARRIER_GATEWAYS.get(carrier_sel, ""),
        sender_email=get_secret_default("SENDER_GMAIL", ""),
        sender_app_pw=get_secret_default("GMAIL_APP_PASSWORD", ""),
        excel_bytes=excel_data,
        excel_filename=excel_name,
    ):
        print(line)

if "--scheduled" in sys.argv:
    run_scheduled_headless()
    sys.exit(0)

# ==============================================================================
# 8. MAIN STREAMLIT INTERFACE
# ==============================================================================
st.title("📈 Institutional Stock Scanner")
st.caption("Dual-Mode Valuation: P/E + Justified P/B for Financials • FCF x 15 for Non-Financials")

with st.container(border=True):
    st.subheader("🔍 Instant Single-Stock 12-Test Lookup")
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        lookup_ticker = st.text_input(
            "Enter any stock ticker",
            placeholder="e.g., PGR, SEIC, ALL, TEL, JKHY, LLY",
            label_visibility="collapsed",
        )
    with col_t2:
        run_lookup = st.button("Audit Ticker", type="primary")

    if run_lookup and lookup_ticker.strip():
        with st.spinner(f"Auditing {lookup_ticker.upper()} across SEC EDGAR & Yahoo Finance..."):
            cik_map = load_sec_cik_map()
            res = analyze_single_ticker(lookup_ticker, cik_map)
        if not res:
            st.error(f"Could not find standard corporation data for '{lookup_ticker.upper()}' (or it is an L.P./MLP partnership).")
        else:
            st.success(f"**{res['Ticker']} — {res['Company']}** ({res['Sector']} • {res['Valuation Model']})")
            m1, m2, m3 = st.columns(3)
            m1.metric("Score", f"{res['Composite Score']}/100", f"{res['Bucket']} ({res['12-Test']})")
            m2.metric("Price vs. Target", f"${res['Price']}", f"Buy/Stop: ${res['Safe Buy / Stop']}")
            m3.metric("Status", res["Status"], f"Gates: {res['Gates']}")
            breakdown_df = pd.DataFrame([
                {"Test": k, "Pts": f"{v}/2", "Result": "✅ Pass" if v == 2 else ("⚠️ Partial" if v == 1 else "❌ Fail")}
                for k, v in res["Test Breakdown"].items()
            ])
            st.dataframe(breakdown_df, use_container_width=True, hide_index=True)

with st.expander("⚙️ Market Scan Parameters", expanded=False):
    c_b, c_m = st.columns(2)
    with c_b:
        budget = st.number_input("Budget ($)", min_value=10.0, value=100.0, step=10.0)
    with c_m:
        max_stocks = st.slider("Max Stocks", min_value=25, max_value=250, value=150, step=5)

if st.button("🚀 Run Full Market Discovery Scan", type="primary"):
    progress = st.progress(0, text="Discovering top U.S. corporations...")
    cik_map = load_sec_cik_map()
    candidates, meta_map = discover_market_candidates(max_candidates=max_stocks)
    results = []
    total = max(len(candidates), 1)
    for idx, sym in enumerate(candidates):
        progress.progress((idx + 1) / total, text=f"Auditing {sym} ({idx + 1}/{total})...")
        row = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True)
        if row:
            results.append(row)
    progress.empty()
    if results:
        df = pd.DataFrame(results).sort_values(
            by=["Composite Score", "Inst Pts (/12)", "ROIC Spread %"],
            ascending=[False, False, False],
        ).reset_index(drop=True)
        df.insert(0, "Rank", df.index + 1)
        st.session_state["scan_df"] = df
        st.session_state["top10_df"] = build_top10_portfolio(df, budget)

if "scan_df" in st.session_state:
    df = st.session_state["scan_df"]
    top10 = st.session_state["top10_df"]
    t1, t2, t3 = st.tabs(["🏆 Top 10", "💎 Core Quality", "⚡ Tactical / Cyclical"])
    with t1:
        st.dataframe(top10.drop(columns=["Test Breakdown"]), use_container_width=True, hide_index=True)
    with t2:
        st.dataframe(df[df["Bucket"] == "Core Quality"].drop(columns=["Test Breakdown"]), use_container_width=True, hide_index=True)
    with t3:
        st.dataframe(df[df["Bucket"] != "Core Quality"].drop(columns=["Test Breakdown"]), use_container_width=True, hide_index=True)
    st.download_button(
        label="📥 Download Full Excel Workbook (.xlsx)",
        data=to_excel_bytes(df, top10),
        file_name=f"Institutional_Scan_{datetime.date.today().isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
