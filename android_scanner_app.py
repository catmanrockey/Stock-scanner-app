import io
import os
import re
import sys
import smtplib
import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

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
if __name__ == "__main__" and "--scheduled" not in sys.argv:
    st.set_page_config(
        page_title="Institutional Stock Scanner",
        page_icon="📈",
        layout="centered",
        initial_sidebar_state="collapsed",
    )

    st.markdown("""
    <style>
        .block-container { padding-top: 1.0rem; padding-bottom: 2.5rem; padding-left: 0.6rem; padding-right: 0.6rem; max-width: 720px; }
        div[data-testid="stMetricValue"] { font-size: 1.25rem; }
        .stButton>button { width: 100%; border-radius: 10px; font-weight: 600; padding: 0.55rem 0.9rem; }
    </style>
    """, unsafe_allow_html=True)

# ==============================================================================
# 2. CONSTANTS, WEIGHTS & CARRIER GATEWAYS
# ==============================================================================
CARRIER_GATEWAYS = {
    "None (Push / Email Only)": "",
    "Verizon (@vtext.com)": "vtext.com",
    "Verizon MMS (@vzwpix.com)": "vzwpix.com",
    "AT&T (@txt.att.net)": "txt.att.net",
    "T-Mobile / Mint (@tmomail.net)": "tmomail.net",
    "US Cellular (@email.uscc.net)": "email.uscc.net",
    "Google Fi (@msg.fi.google.com)": "msg.fi.google.com",
    "Boost Mobile (@sms.myboostmobile.com)": "sms.myboostmobile.com",
    "Cricket (@sms.cricketwireless.net)": "sms.cricketwireless.net",
}

WEIGHTS = {
    "buffett_moat": 0.10,
    "garp": 0.08,
    "piotroski": 0.08,
    "quant_factor": 0.06,
    "ben_graham": 0.04,
    "can_slim": 0.04,
    "roic_spread": 0.14,
    "cash_conversion": 0.12,
    "margin_stability": 0.10,
    "low_disruption": 0.10,
    "balance_sheet": 0.08,
    "low_sbc": 0.06,
}

SEC_HEADERS = {"User-Agent": "InstitutionalStockScanner research@example.com"}

def is_k1_partnership(name: str, quote_type: str = "") -> bool:
    if not name:
        return False
    upper_name = name.upper().strip()
    if quote_type.upper() == "MLP":
        return True
    patterns = [
        r"\bL\.P\.\b",
        r"\bLP\b",
        r"LIMITED PARTNERSHIP",
        r"PARTNERS,\s*L\.?P\.?",
        r"MINERALS,\s*L\.?P\.?",
        r"ENERGY PARTNERS",
        r"MIDSTREAM PARTNERS",
    ]
    return any(re.search(p, upper_name) for p in patterns)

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
def discover_market_candidates(max_candidates: int = 150) -> list:
    if FINVIZ_AVAILABLE:
        try:
            filters_dict = {
                "Market Cap.": "+Small (over $300mln)",
                "Return on Equity": "Over +15%",
                "Debt/Equity": "Under 0.6",
                "Price/Free Cash Flow": "Under 30",
            }
            seen = []
            for sort_col in ["Return on Equity", "Market Cap."]:
                foverview = Overview()
                foverview.set_filter(filters_dict=filters_dict)
                df_fv = foverview.screener_view(order=sort_col, ascend=False)
                if df_fv is not None and not df_fv.empty and "Ticker" in df_fv.columns:
                    for _, r in df_fv.iterrows():
                        t = str(r.get("Ticker", "")).strip().upper()
                        comp = str(r.get("Company", ""))
                        if t and t not in seen and not is_k1_partnership(comp):
                            seen.append(t)
            if seen:
                return seen[:max_candidates]
        except Exception:
            pass

    try:
        sp500 = pd.read_html("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies")[0]["Symbol"].tolist()
        clean = [str(t).replace(".", "-").upper() for t in sp500]
        return clean[:max_candidates]
    except Exception:
        return ["SEIC", "TEL", "JKHY", "STRL", "PGR", "NYT", "FIX", "CINF", "AOS", "MU", "LLY", "MLI"]

# ==============================================================================
# 4. 12-TEST SCORING ENGINE & SINGLE-STOCK AUDIT
# ==============================================================================
def analyze_single_ticker(ticker: str, cik_map: dict, skip_k1: bool = True) -> dict | None:
    ticker = ticker.strip().upper().replace(".", "-")
    if not ticker:
        return None
    try:
        tk = yf.Ticker(ticker)
        info = tk.info or {}
        name = info.get("shortName") or info.get("longName") or ticker
        q_type = info.get("quoteType") or ""
        if skip_k1 and is_k1_partnership(name, q_type):
            return None

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        if not price or pd.isna(price):
            hist_p = tk.history(period="5d")
            if hist_p.empty:
                return None
            price = float(hist_p["Close"].iloc[-1])

        analyst_target = info.get("targetMeanPrice")
        fcf = info.get("freeCashflow") or 0.0
        shares_out = info.get("sharesOutstanding") or 0.0
        if fcf > 0 and shares_out > 0:
            fcf_val = (fcf / shares_out) * 18.0
            fair_val = ((analyst_target * 0.5) + (fcf_val * 0.5)) if analyst_target else fcf_val
        else:
            fair_val = analyst_target if analyst_target else (price * 1.12)

        pe = info.get("trailingPE") or info.get("forwardPE") or np.nan
        pb = info.get("priceToBook") or np.nan
        roe = info.get("returnOnEquity") or 0.0
        roa = info.get("returnOnAssets") or 0.0
        de_ratio = (info.get("debtToEquity") or 0.0) / 100.0
        curr_ratio = info.get("currentRatio") or 1.5
        eps_growth = info.get("earningsQuarterlyGrowth") or info.get("earningsGrowth") or 0.0
        rev_growth = info.get("revenueGrowth") or 0.0
        net_inc = info.get("netIncomeToCommon") or 0.0
        total_cash = info.get("totalCash") or 0.0
        total_debt = info.get("totalDebt") or 0.0
        ebitda = info.get("ebitda") or 1.0
        mkt_cap = info.get("marketCap") or 0.0
        beta = info.get("beta") or 1.0
        div_yield = (info.get("dividendYield") or 0.0) * 100.0
        hi_52 = info.get("fiftyTwoWeekHigh") or price
        lo_52 = info.get("fiftyTwoWeekLow") or price
        sector = info.get("sector") or "Other"
        industry = info.get("industry") or "General"

        hist = tk.history(period="3y")
        if len(hist) > 60:
            rets = hist["Close"].pct_change().dropna()
            vol_3y = float(rets.std() * np.sqrt(252) * 100)
        else:
            vol_3y = round(beta * 18.0, 1)

        sec = fetch_sec_xbrl_metrics(ticker, cik_map.get(ticker, ""))

        fcf_conv = (fcf / net_inc) if (net_inc and net_inc > 0) else (0.85 if fcf > 0 else 0.0)
        net_debt_ebitda = (total_debt - total_cash) / ebitda if ebitda > 0 else 0.0
        approx_roic = roe * (1.0 / (1.0 + max(de_ratio, 0.0))) if roe > 0 else roa
        roic_spread = (approx_roic - 0.085) * 100.0
        pct_from_hi = ((price - hi_52) / hi_52) if hi_52 else -0.15
        pos_52w = ((price - lo_52) / (hi_52 - lo_52) * 100) if (hi_52 > lo_52) else 50.0

        cap_tier = "Large-Cap" if mkt_cap >= 10e9 else ("Mid-Cap" if mkt_cap >= 2e9 else "Small-Cap")

        gates = []
        if pd.notna(sec["altman_z"]) and sec["altman_z"] < 1.8 and sector != "Financial Services":
            gates.append("Z<1.8")
        if sector != "Financial Services" and net_debt_ebitda > 4.0:
            gates.append("DEBT>4x")
        if pd.notna(sec["sec_dilution_cagr"]) and sec["sec_dilution_cagr"] > 3.5:
            gates.append("DILUTION>3.5%")
        if fcf < 0 and net_inc < 0:
            gates.append("CASH_BURN")

        moat_pillars = [
            roe >= 0.18,
            (info.get("grossMargins") or 0) >= 0.35,
            de_ratio < 0.50 and fcf > 0,
            rev_growth >= 0.05 or roa >= 0.10,
        ]
        moat_count = sum(moat_pillars)

        pe_val = pe if pd.notna(pe) else 99.0
        pb_val = pb if pd.notna(pb) else 99.0

        t_buffett = 2 if (roe >= 0.15 and de_ratio < 0.60 and moat_count >= 3) else (1 if (roe >= 0.12 and moat_count >= 2) else 0)
        t_garp = 2 if (eps_growth >= 0.12 and pe_val < 28 and fcf_conv >= 0.60) else (1 if (eps_growth >= 0.05 and pe_val < 35) else 0)
        pio_raw = sum([roe > 0, fcf_conv >= 0.80, de_ratio < 0.50, curr_ratio >= 1.2, eps_growth > 0])
        t_piotroski = 2 if pio_raw >= 4 else (1 if pio_raw == 3 else 0)
        q_raw = sum([roe >= 0.22, pe_val <= 20, de_ratio <= 0.30])
        t_quant = 2 if q_raw == 3 else (1 if q_raw == 2 else 0)
        t_graham = 2 if (pe_val <= 15 and (pb_val <= 2.0 or (pe_val * pb_val) <= 22.5) and curr_ratio >= 1.5) else (1 if (pe_val <= 18 and pb_val <= 2.5) else 0)
        t_canslim = 2 if (eps_growth >= 0.20 and pct_from_hi >= -0.15) else (1 if (eps_growth >= 0.15 or pct_from_hi >= -0.10) else 0)

        t_roic = 2 if roic_spread >= 10 else (1 if roic_spread >= 3 else 0)
        t_cash = 2 if fcf_conv >= 0.90 else (1 if fcf_conv >= 0.70 else 0)

        if pd.notna(sec["sec_margin_std"]):
            t_margin = 2 if sec["sec_margin_std"] <= 2.5 else (1 if sec["sec_margin_std"] <= 6.0 else 0)
        else:
            t_margin = 2 if vol_3y <= 26 else (1 if vol_3y <= 38 else 0)

        t_disrupt = 2 if (moat_count >= 3 and t_margin >= 1) else (1 if moat_count >= 2 else 0)

        z_req = 3.5 if cap_tier == "Small-Cap" else 3.0
        if net_debt_ebitda <= 0.5 and (pd.isna(sec["altman_z"]) or sec["altman_z"] >= z_req):
            t_bs = 2
        elif net_debt_ebitda <= 2.0:
            t_bs = 1
        else:
            t_bs = 0

        if pd.notna(sec["sec_sbc_ocf"]):
            t_sbc = 2 if sec["sec_sbc_ocf"] <= 8.0 else (1 if sec["sec_sbc_ocf"] <= 18.0 else 0)
        else:
            t_sbc = 1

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

        weight_map = {
            "Buffett Moat": WEIGHTS["buffett_moat"],
            "GARP": WEIGHTS["garp"],
            "Piotroski": WEIGHTS["piotroski"],
            "Quant Factor": WEIGHTS["quant_factor"],
            "Ben Graham": WEIGHTS["ben_graham"],
            "CAN SLIM": WEIGHTS["can_slim"],
            "ROIC Spread": WEIGHTS["roic_spread"],
            "Cash Conv": WEIGHTS["cash_conversion"],
            "Margin Stab": WEIGHTS["margin_stability"],
            "Low Disrupt": WEIGHTS["low_disruption"],
            "Balance Sheet": WEIGHTS["balance_sheet"],
            "Low SBC": WEIGHTS["low_sbc"],
        }

        composite = sum((test_scores[k] / 2.0) * weight_map[k] for k in test_scores) * 100.0
        if gates:
            composite *= 0.70

        inst_pts = sum(test_scores[k] for k in ["ROIC Spread", "Cash Conv", "Margin Stab", "Low Disrupt", "Balance Sheet", "Low SBC"])
        strat_pts = sum(test_scores[k] for k in ["Buffett Moat", "GARP", "Piotroski", "Quant Factor", "Ben Graham", "CAN SLIM"])

        passed_list = [k for k, v in test_scores.items() if v == 2]
        partial_list = [k for k, v in test_scores.items() if v == 1]
        failed_list = [k for k, v in test_scores.items() if v == 0]
        test_summary = f"{len(passed_list)}P/{len(partial_list)}M/{len(failed_list)}F"

        is_core = (t_margin == 2 and t_buffett >= 1 and not gates)
        bucket = "Core Quality" if is_core else "Tactical / Cyclical"

        if is_core:
            mos = 0.75 if cap_tier == "Small-Cap" else 0.78
            safe_buy = round(fair_val * mos, 2)
            diff_pct = ((safe_buy - price) / price) * 100.0
            if price <= safe_buy:
                status = "BUY ZONE"
            elif diff_pct >= -8.0:
                status = f"Near ({abs(diff_pct):.0f}% dip)"
            else:
                status = f"Wait ({abs(diff_pct):.0f}% dip)"
        else:
            safe_buy = round(price * 0.925, 2)
            diff_pct = -7.5
            status = f"Stop ${safe_buy}"

        return {
            "Sym": ticker,
            "Company": name,
            "Sector": sector,
            "Industry": industry,
            "Cap Tier": cap_tier,
            "Bucket": bucket,
            "Score": round(composite, 1),
            "12-Test": test_summary,
            "Strat Pts (/12)": strat_pts,
            "Inst Pts (/12)": inst_pts,
            "Moat Pillars (/4)": moat_count,
            "Price": round(float(price), 2),
            "Fair Value": round(float(fair_val), 2),
            "Buy/Stop": safe_buy,
            "% Diff": round(diff_pct, 1),
            "Status": status,
            "P/E": round(pe_val, 1) if pe_val < 99 else np.nan,
            "ROE %": round(roe * 100, 1),
            "ROIC Spread %": round(roic_spread, 1),
            "FCF Conv %": round(fcf_conv * 100, 0),
            "Altman Z": sec["altman_z"],
            "SEC SBC %": sec["sec_sbc_ocf"],
            "3Y Vol %": round(vol_3y, 1),
            "Beta": round(beta, 2),
            "Div Yield %": round(div_yield, 2),
            "52W Pos %": round(pos_52w, 0),
            "Gates": ", ".join(gates) if gates else "PASS",
            "Passed Tests": ", ".join(passed_list) if passed_list else "None",
            "Failed Tests": ", ".join(failed_list) if failed_list else "None",
            "Test Breakdown": test_scores,
        }
    except Exception:
        return None

# ==============================================================================
# 5. NOTIFICATION ENGINE (NTFY PUSH + GMAIL EMAIL + CARRIER SMS)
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
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
                server.login(clean_sender, clean_pw)
                if clean_recip:
                    msg = MIMEMultipart()
                    msg["From"] = clean_sender
                    msg["To"] = clean_recip
                    msg["Subject"] = subject
                    msg.attach(MIMEText(body_text, "plain"))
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
# 6. PORTFOLIO & EXCEL EXPORT HELPERS
# ==============================================================================
def build_top10_portfolio(df: pd.DataFrame, budget: float) -> pd.DataFrame:
    core_pool = df[df["Bucket"] == "Core Quality"].drop_duplicates(subset=["Industry"], keep="first")
    selected = core_pool.head(10).copy()

    if len(selected) < 10:
        used_industries = set(selected["Industry"].tolist())
        used_syms = set(selected["Sym"].tolist())
        tac_pool = df[
            (df["Bucket"] != "Core Quality")
            & (~df["Industry"].isin(used_industries))
            & (~df["Sym"].isin(used_syms))
        ].drop_duplicates(subset=["Industry"], keep="first")
        needed = 10 - len(selected)
        selected = pd.concat([selected, tac_pool.head(needed)], ignore_index=True)

    if selected.empty:
        selected = df.head(10).copy()

    selected["Raw_W"] = selected["Score"] / selected["3Y Vol %"].clip(lower=12.0)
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

    selected["Wt%"] = (selected["Weight"] * 100).round(1)
    selected["Alloc"] = (selected["Weight"] * budget).round(2)
    selected["Shares"] = (selected["Alloc"] / selected["Price"].replace(0, np.nan)).round(4)
    return selected[[
        "Sym",
        "Score",
        "Price",
        "Buy/Stop",
        "Status",
        "12-Test",
        "Alloc",
        "Wt%",
        "Shares",
        "Company",
        "Industry",
        "Sector",
        "Bucket",
        "Rank",
    ]]

def build_top10_by_industry(df: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for ind, grp in df.groupby("Industry", sort=False):
        sub = grp.head(10).copy()
        sub.insert(0, "Ind Rank", range(1, len(sub) + 1))
        frames.append(sub)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)

def to_excel_bytes(df: pd.DataFrame, top10: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    export_cols = [c for c in df.columns if c != "Test Breakdown"]
    ind_top10 = build_top10_by_industry(df)
    ind_export_cols = ["Ind Rank"] + export_cols if not ind_top10.empty else export_cols
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df[df["Bucket"] == "Core Quality"][export_cols].to_excel(writer, sheet_name="1_Core_Quality", index=False)
        df[df["Bucket"] != "Core Quality"][export_cols].to_excel(writer, sheet_name="2_Tactical_Cyclical", index=False)
        top10.to_excel(writer, sheet_name="3_Top10_Portfolio", index=False)
        if not ind_top10.empty:
            ind_top10[ind_export_cols].to_excel(writer, sheet_name="4_Top10_By_Industry", index=False)
        df[export_cols].to_excel(writer, sheet_name="5_Full_Universe", index=False)
    return buf.getvalue()

def render_test_inspector(sub_df: pd.DataFrame, key_prefix: str):
    if sub_df.empty:
        return
    st.markdown("#### 🔎 Tap a Stock to Inspect Passed & Failed Tests")
    options = sub_df["Sym"].tolist()
    labels = {
        r["Sym"]: f"{r['Sym']} — {r['Company']} (Score {r['Score']} • {r['12-Test']})"
        for _, r in sub_df.iterrows()
    }
    chosen_sym = st.selectbox(
        "Select stock to inspect",
        options=options,
        format_func=lambda s: labels.get(s, s),
        key=f"inspect_{key_prefix}",
        label_visibility="collapsed",
    )
    row = sub_df[sub_df["Sym"] == chosen_sym].iloc[0]
    breakdown = row["Test Breakdown"]

    passed = [k for k, v in breakdown.items() if v == 2]
    partial = [k for k, v in breakdown.items() if v == 1]
    failed = [k for k, v in breakdown.items() if v == 0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Score", f"{row['Score']}/100", row["Bucket"])
    c2.metric("Price / Buy", f"${row['Price']}", f"Target ${row['Buy/Stop']}")
    c3.metric("12-Test Split", row["12-Test"], f"Gates: {row['Gates']}")

    col_p, col_f = st.columns(2)
    with col_p:
        st.success("**✅ Passed (2/2):**" + ("".join([f"\n- {t}" for t in passed]) if passed else "\n- None"))
        if partial:
            st.warning("**🟡 Partial (1/2):**" + "".join([f"\n- {t}" for t in partial]))
    with col_f:
        st.error("**❌ Failed (0/2):**" + ("".join([f"\n- {t}" for t in failed]) if failed else "\n- None!"))

# ==============================================================================
# 7. HEADLESS SCHEDULED SCAN MODE (FOR GITHUB ACTIONS)
# ==============================================================================
def run_headless_scheduled_scan():
    max_stocks = int(os.environ.get("MAX_STOCKS", "150"))
    min_alert_score = float(os.environ.get("ALERT_MIN_SCORE", "70"))
    cik_map = load_sec_cik_map.__wrapped__() if hasattr(load_sec_cik_map, "__wrapped__") else load_sec_cik_map()
    candidates = discover_market_candidates.__wrapped__(max_candidates=max_stocks) if hasattr(discover_market_candidates, "__wrapped__") else discover_market_candidates(max_candidates=max_stocks)

    results = []
    for sym in candidates:
        row = analyze_single_ticker(sym, cik_map, skip_k1=True)
        if row:
            results.append(row)

    if not results:
        print("Scheduled scan returned no data.")
        return

    df = pd.DataFrame(results).sort_values(
        by=["Score", "Inst Pts (/12)", "ROIC Spread %"],
        ascending=[False, False, False],
    ).reset_index(drop=True)

    buy_hits = df[
        (df["Bucket"] == "Core Quality")
        & (df["Status"] == "BUY ZONE")
        & (df["Score"] >= min_alert_score)
    ]

    if buy_hits.empty:
        print(f"Scheduled scan complete ({len(df)} stocks audited). No Core Quality stocks in BUY ZONE >= {min_alert_score}.")
        return

    nl = chr(10)
    lines = [
        f"{r['Sym']} ({r['Company']}) | Price: ${r['Price']} <= Buy: ${r['Buy/Stop']} | Score: {r['Score']}/100 ({r['12-Test']})"
        for _, r in buy_hits.iterrows()
    ]
    sms_txt = "BUY ZONE: " + "; ".join([f"{r['Sym']} ${r['Price']} (Score {r['Score']})" for _, r in buy_hits.iterrows()])
    body_txt = f"Institutional Scanner Scheduled Alert ({datetime.date.today()}):{nl}{nl}" + nl.join(lines)

    logs = dispatch_alerts(
        subject=f"Buy Zone Alert: {', '.join(buy_hits['Sym'].tolist())}",
        body_text=body_txt,
        short_sms=sms_txt,
        ntfy_topic=os.environ.get("NTFY_TOPIC", ""),
        recipient_email=os.environ.get("ALERT_RECIPIENT_EMAIL", ""),
        phone_digits=os.environ.get("ALERT_PHONE", ""),
        carrier_domain=os.environ.get("ALERT_CARRIER_DOMAIN", ""),
        sender_email=os.environ.get("SENDER_GMAIL", ""),
        sender_app_pw=os.environ.get("GMAIL_APP_PASSWORD", ""),
    )
    for l in logs:
        print(l)

if "--scheduled" in sys.argv:
    run_headless_scheduled_scan()
    sys.exit(0)

# ==============================================================================
# 8. MAIN MOBILE APP INTERFACE
# ==============================================================================
st.title("📈 Institutional Stock Scanner")
st.caption("12-Test Hybrid Audit • Excludes K-1 Partnerships • SEC + Yahoo")

with st.container(border=True):
    st.subheader("🔍 Instant Single-Stock 12-Test Lookup")
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        lookup_ticker = st.text_input(
            "Enter any stock ticker",
            placeholder="e.g., SEIC, TEL, JKHY, AAPL, NVDA",
            label_visibility="collapsed",
        )
    with col_t2:
        run_lookup = st.button("Audit Ticker", type="primary")

    if run_lookup and lookup_ticker.strip():
        with st.spinner(f"Auditing {lookup_ticker.upper()} across SEC EDGAR & Yahoo Finance..."):
            cik_map = load_sec_cik_map()
            res = analyze_single_ticker(lookup_ticker, cik_map, skip_k1=False)
        if not res:
            st.error(f"Could not find market data for '{lookup_ticker.upper()}'. Check the symbol and try again.")
        else:
            if is_k1_partnership(res["Company"]):
                st.warning("Note: This security appears to be a Partnership (LP) that may issue a Schedule K-1 tax form.")
            st.success(f"**{res['Sym']} — {res['Company']}** ({res['Industry']} • {res['Cap Tier']})")
            m1, m2, m3 = st.columns(3)
            m1.metric("Score", f"{res['Score']}/100", res["Bucket"])
            m2.metric("Price vs. Target", f"${res['Price']}", f"Target ${res['Buy/Stop']}")
            m3.metric("Status", res["Status"], f"Tests: {res['12-Test']}")

            breakdown = res["Test Breakdown"]
            passed = [k for k, v in breakdown.items() if v == 2]
            partial = [k for k, v in breakdown.items() if v == 1]
            failed = [k for k, v in breakdown.items() if v == 0]
            col_p, col_f = st.columns(2)
            with col_p:
                st.success("**✅ Passed (2/2):**" + ("".join([f"\n- {t}" for t in passed]) if passed else "\n- None"))
                if partial:
                    st.warning("**🟡 Partial (1/2):**" + "".join([f"\n- {t}" for t in partial]))
            with col_f:
                st.error("**❌ Failed (0/2):**" + ("".join([f"\n- {t}" for t in failed]) if failed else "\n- None!"))

with st.expander("🔔 Phone & Email Alert Settings", expanded=False):
    st.markdown("**Option A — Instant Phone Push (Zero Login Needed)**")
    ntfy_topic = st.text_input(
        "ntfy.sh Secret Topic Name",
        value=get_secret_default("NTFY_TOPIC", ""),
        placeholder="e.g., maine_stock_radar_94821",
        help="Install the free 'ntfy' app on Android and subscribe to this exact secret topic.",
    )

    st.divider()
    st.markdown("**Option B — Optional Email & Carrier SMS Text**")
    recipient_email = st.text_input(
        "Your Email for Alerts",
        value=get_secret_default("ALERT_RECIPIENT_EMAIL", ""),
        placeholder="you@example.com",
    )
    c_ph, c_ca = st.columns([1.2, 1.3])
    with c_ph:
        phone_digits = st.text_input(
            "10-Digit Phone Number",
            value=get_secret_default("ALERT_PHONE", ""),
            placeholder="2075551234",
        )
    with c_ca:
        carrier_name = st.selectbox("Wireless Carrier", list(CARRIER_GATEWAYS.keys()))

    sender_email = st.text_input(
        "Sender Gmail Address",
        value=get_secret_default("SENDER_GMAIL", ""),
        placeholder="your.alert.bot@gmail.com",
    )
    sender_app_pw = st.text_input(
        "Google App Password (16 letters)",
        value=get_secret_default("GMAIL_APP_PASSWORD", ""),
        type="password",
        placeholder="••••••••••••••••",
        help="16-letter password from Google Account -> Security -> App Passwords.",
    )

    if st.button("📲 Send Test Notification Now"):
        test_logs = dispatch_alerts(
            subject="Test Alert: Institutional Stock Scanner",
            body_text="Your Android Stock Scanner alert connection is working!",
            short_sms="Stock Scanner Test: Your phone alert connection is live!",
            ntfy_topic=ntfy_topic,
            recipient_email=recipient_email,
            phone_digits=phone_digits,
            carrier_domain=CARRIER_GATEWAYS[carrier_name],
            sender_email=sender_email,
            sender_app_pw=sender_app_pw,
        )
        for line in test_logs:
            st.info(line)

with st.expander("⚙️ Market Scan Parameters", expanded=False):
    c_b, c_m, c_s = st.columns(3)
    with c_b:
        budget = st.number_input("Budget ($)", min_value=10.0, value=100.0, step=10.0)
    with c_m:
        max_stocks = st.slider("Max Stocks", min_value=25, max_value=250, value=150, step=25)
    with c_s:
        min_alert_score = st.slider("Alert Min Score", min_value=50, max_value=90, value=70, step=5)

if st.button("🚀 Run Full Market Discovery Scan", type="primary"):
    progress = st.progress(0, text="Discovering top 1099 corporations across U.S. market...")
    cik_map = load_sec_cik_map()
    candidates = discover_market_candidates(max_candidates=max_stocks)

    results = []
    total = max(len(candidates), 1)
    for idx, sym in enumerate(candidates):
        progress.progress((idx + 1) / total, text=f"Auditing {sym} ({idx + 1}/{total})...")
        row = analyze_single_ticker(sym, cik_map, skip_k1=True)
        if row:
            results.append(row)
    progress.empty()

    if not results:
        st.error("No stocks returned data. Check your internet connection and retry.")
    else:
        df = pd.DataFrame(results).sort_values(
            by=["Score", "Inst Pts (/12)", "ROIC Spread %"],
            ascending=[False, False, False],
        ).reset_index(drop=True)
        df.insert(0, "Rank", df.index + 1)
        df["Percentile"] = (df["Score"].rank(pct=True) * 100).round(0).astype(int)

        top10 = build_top10_portfolio(df, budget)
        st.session_state["scan_df"] = df
        st.session_state["top10_df"] = top10

        buy_hits = df[
            (df["Bucket"] == "Core Quality")
            & (df["Status"] == "BUY ZONE")
            & (df["Score"] >= min_alert_score)
        ]
        if not buy_hits.empty:
            nl = chr(10)
            lines = [
                f"{r['Sym']} (${r['Price']} <= Buy ${r['Buy/Stop']}, Score {r['Score']}/100, {r['12-Test']})"
                for _, r in buy_hits.iterrows()
            ]
            sms_txt = "BUY ZONE: " + "; ".join(lines)
            body_txt = f"Institutional Scanner Buy-Zone Alert ({datetime.date.today()}):{nl}{nl}" + nl.join(lines)
            alert_logs = dispatch_alerts(
                subject=f"Buy Zone Alert: {', '.join(buy_hits['Sym'].tolist())}",
                body_text=body_txt,
                short_sms=sms_txt,
                ntfy_topic=ntfy_topic,
                recipient_email=recipient_email,
                phone_digits=phone_digits,
                carrier_domain=CARRIER_GATEWAYS[carrier_name],
                sender_email=sender_email,
                sender_app_pw=sender_app_pw,
            )
            for l in alert_logs:
                st.toast(l)

if "scan_df" in st.session_state:
    df = st.session_state["scan_df"]
    top10 = st.session_state["top10_df"]

    col_cfg = {
        "Sym": st.column_config.TextColumn("Sym", width="small"),
        "Score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
        "Price": st.column_config.NumberColumn("Price", format="$%.2f", width="small"),
        "Buy/Stop": st.column_config.NumberColumn("Buy/Stop", format="$%.2f", width="small"),
        "Status": st.column_config.TextColumn("Status", width="small"),
        "12-Test": st.column_config.TextColumn("12-Test", width="small"),
        "Alloc": st.column_config.NumberColumn("Alloc", format="$%.2f", width="small"),
        "Wt%": st.column_config.NumberColumn("Wt%", format="%.1f%%", width="small"),
    }

    tab1, tab2, tab3, tab4 = st.tabs(["🏆 Top 10", "💎 Core Quality", "⚡ Tactical", "🏭 Top 10 / Industry"])
    with tab1:
        st.dataframe(top10, use_container_width=True, hide_index=True, column_config=col_cfg)
        render_test_inspector(top10, "top10")

    with tab2:
        core_df = df[df["Bucket"] == "Core Quality"].copy()
        core_view = core_df[
            ["Sym", "Score", "Price", "Buy/Stop", "Status", "12-Test", "Company", "Industry", "ROE %", "Altman Z", "Rank"]
        ]
        st.dataframe(core_view, use_container_width=True, hide_index=True, column_config=col_cfg)
        render_test_inspector(core_df, "core")

    with tab3:
        tac_df = df[df["Bucket"] != "Core Quality"].copy()
        tac_view = tac_df[
            ["Sym", "Score", "Price", "Buy/Stop", "Status", "12-Test", "Company", "Industry", "3Y Vol %", "Gates", "Rank"]
        ]
        st.dataframe(tac_view, use_container_width=True, hide_index=True, column_config=col_cfg)
        render_test_inspector(tac_df, "tactical")

    with tab4:
        ind_counts = df["Industry"].value_counts()
        ind_options = ind_counts.index.tolist()
        view_mode = st.radio(
            "Industry Display Mode",
            ["Single Industry (Top 10)", "All Industries Stacked (Top 10 Each)"],
            horizontal=True,
            label_visibility="collapsed",
        )
        if view_mode == "Single Industry (Top 10)":
            chosen_ind = st.selectbox(
                "Choose Industry",
                options=ind_options,
                format_func=lambda x: f"{x} ({ind_counts[x]} stocks)",
            )
            ind_df = df[df["Industry"] == chosen_ind].head(10).copy()
            ind_view = ind_df[
                ["Sym", "Score", "Price", "Buy/Stop", "Status", "12-Test", "Bucket", "Company", "ROE %", "Altman Z", "Rank"]
            ]
            st.dataframe(ind_view, use_container_width=True, hide_index=True, column_config=col_cfg)
            render_test_inspector(ind_df, "industry")
        else:
            for idx_i, ind_name in enumerate(ind_options):
                ind_df = df[df["Industry"] == ind_name].head(10).copy()
                with st.container(border=True):
                    st.markdown(f"**{ind_name}** — Top {len(ind_df)} (Best: **{ind_df.iloc[0]['Sym']}** • Score {ind_df.iloc[0]['Score']})")
                    ind_view = ind_df[
                        ["Sym", "Score", "Price", "Buy/Stop", "Status", "12-Test", "Bucket", "Company"]
                    ]
                    st.dataframe(ind_view, use_container_width=True, hide_index=True, column_config=col_cfg)
            render_test_inspector(df, "industry_all")

    excel_data = to_excel_bytes(df, top10)
    st.download_button(
        label="📥 Download Full Excel Workbook (.xlsx)",
        data=excel_data,
        file_name=f"Institutional_Scan_{datetime.date.today().isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
