import io
import base64
import hashlib
import os
import re
import importlib
import sys
import json
import zipfile
import time
import smtplib
import datetime
import xml.etree.ElementTree as ET
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import numpy as np
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
from pathlib import Path

# The helpers that carry the record, the change log, the custom screen, the
# filing feed and the industry ranks live in tools/. The app reads them as plain
# functions, so each one can be tested without Streamlit.
_TOOLS = Path(__file__).resolve().parent / "tools"
if str(_TOOLS) not in sys.path:
    sys.path.insert(0, str(_TOOLS))


def _helper(name: str):
    """One helper module, or None. A missing helper hides its section, never a crash."""
    try:
        return importlib.import_module(name)
    except Exception:
        return None
from dataclasses import dataclass, asdict, field
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

try:
    from finvizfinance.screener.overview import Overview
    FINVIZ_AVAILABLE = True
except ImportError:
    FINVIZ_AVAILABLE = False

# ==============================================================================
# INLINED sec_helpers.py
# ==============================================================================
SEC_HEADERS = {"User-Agent": "InstitutionalStockScanner research@example.com"}
CACHE_DIR = Path(os.environ.get("SCANNER_CACHE", "cache"))
DATA_DIR = Path(os.environ.get("SCANNER_DATA", "data"))


@st.cache_data(ttl=3600, show_spinner=False)
def stored_data_status() -> str:
    """Say how fresh the saved tables in data/ are.

    The daily GitHub Action refreshes these files and commits them, so the app
    reads newer data after each deploy. If a file is missing the line is short.
    """
    parts = []
    try:
        f = pd.read_csv(DATA_DIR / "factors.csv", usecols=["yyyymm"])
        m = int(f["yyyymm"].iloc[-1])
        parts.append(f"factors to {m // 100}-{m % 100:02d}")
    except Exception:
        pass
    for name, col, label in (
        ("insider_monthly.csv.gz", "month", "insider trades"),
        ("short_interest.csv.gz", "settlement", "short interest"),
    ):
        try:
            d = pd.read_csv(DATA_DIR / name, usecols=[col])
            parts.append(f"{label} to {str(d[col].max())[:10]}")
        except Exception:
            pass
    try:
        stamp = (DATA_DIR / "last_update.txt").read_text().strip()
        if stamp:
            parts.append(stamp)
    except Exception:
        pass
    return " · ".join(parts)


try:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass  # read-only deploy: still run, just no new cache files
MIN_INTERVAL = 0.13  # ~7.5 req/s, under SEC's 10/s cap

_session: requests.Session | None = None
_last_call = 0.0


def _session_get() -> requests.Session:
    global _session
    if _session is None:
        s = requests.Session()
        s.mount("https://", HTTPAdapter(max_retries=Retry(
            total=3, backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )))
        s.headers.update(SEC_HEADERS)
        _session = s
    return _session


def _throttle() -> None:
    global _last_call
    delta = time.monotonic() - _last_call
    if delta < MIN_INTERVAL:
        time.sleep(MIN_INTERVAL - delta)
    _last_call = time.monotonic()


def sec_get(url: str, cache_name: str | None = None, timeout: int = 20,
            max_age_days: float = 7.0) -> requests.Response | None:
    """GET with throttle + retry. Disk-caches successful responses for a week.

    A cached file is used only while its sidecar `.date` file says it is younger
    than `max_age_days`. The file date survives a fresh clone; a file's own
    modification time does not. A fresh 10-K would otherwise never reach a run
    that already holds the old filing. The save is atomic, so a killed process
    cannot leave a half-written JSON that every later run trusts.
    """
    path = CACHE_DIR / cache_name if cache_name else None
    if path is not None and path.exists():
        age = max_age_days + 1.0
        try:
            stamp = Path(str(path) + ".date").read_text().strip()
            age = (datetime.date.today() - datetime.date.fromisoformat(stamp)).days
        except (OSError, ValueError):
            age = max_age_days + 1.0
        if age <= max_age_days:
            try:
                content = path.read_bytes()
                json.loads(content)      # a truncated file must not be served
            except (OSError, ValueError):
                # Drop the bad copy and its date, then fetch a fresh one below.
                for bad in (path, Path(str(path) + ".date")):
                    try:
                        bad.unlink()
                    except OSError:
                        pass
            else:
                r = requests.Response()
                r.status_code = 200
                r._content = content
                return r
    _throttle()
    try:
        r = _session_get().get(url, timeout=timeout)
    except requests.RequestException:
        return None
    if r.status_code == 200 and path is not None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = Path(str(path) + ".tmp")
            tmp.write_bytes(r.content)
            os.replace(tmp, path)
            Path(str(path) + ".date").write_text(datetime.date.today().isoformat())
        except OSError:
            pass  # read-only deploy: keep the response, skip the save
    return r


def annual_facts(us_gaap: dict, tags: list, as_of: str = "9999",
                 min_days: int = 330, max_days: int = 400) -> dict:
    """{period_end: value} from 10-K facts filed on or before as_of.

    Iterates ALL unit types (USD, USD/shares, shares), not just the first
    present. Latest filing wins per period; earlier tags in `tags` win
    per period. as_of='9999' means "use everything filed" (live mode).
    """
    merged: dict[str, float] = {}
    for tag in tags:
        units = us_gaap.get(tag, {}).get("units", {})
        per_tag: dict[str, float] = {}
        for _unit, rows in units.items():
            for x in sorted(rows, key=lambda v: v.get("filed", "")):
                # 20-F and 40-F are the annual report of a foreign filer. Their
                # statements carry the same tags, so they count as a year.
                if not str(x.get("form", "")).startswith(("10-K", "20-F", "40-F")):
                    continue
                if x.get("filed", "9999") > as_of:
                    continue
                if not x.get("end") or "val" not in x:
                    continue
                # Duration facts (income statement, cash flow) carry a start
                # date and must cover roughly a year. Instant facts (balance
                # sheet) have no start and are taken at face value.
                if x.get("start"):
                    try:
                        days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                    except Exception:
                        continue
                    if not (min_days <= days <= max_days):
                        continue
                per_tag[x["end"]] = float(x["val"])
        for end, val in per_tag.items():
            merged.setdefault(end, val)
    return dict(sorted(merged.items()))


def fetch_gaap_facts(cik: str) -> dict:
    """us-gaap facts from companyfacts. Shares disk cache with the scanner."""
    if not cik:
        return {}
    r = sec_get(
        f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
        cache_name=f"facts_{cik}.json",
        timeout=20,
    )
    if r is None or r.status_code != 200:
        return {}
    try:
        return r.json().get("facts", {}).get("us-gaap", {}) or {}
    except (ValueError, KeyError):
        # A damaged cache file must not poison every later run.
        try:
            (CACHE_DIR / f"facts_{cik}.json").unlink()
        except OSError:
            pass
        return {}

# ==============================================================================
# INLINED scoring.py — single source of truth for the score
# ==============================================================================
SCORING_VERSION = "16T-2026.5"

TEST_NAMES = [
    # strategy half (first 6, max 12 points)
    "Buffett Moat", "GARP", "Piotroski", "Quant Factor",
    "Ben Graham", "CAN SLIM",
    # institutional half (10, max 20 points)
    "ROIC Spread", "Cash Conv", "Margin Stab", "Low Disrupt",
    "Balance Sheet", "Low SBC", "Momentum", "Accruals", "Beneish",
    "Value + Quality",
]

WEIGHTS = {
    "Buffett Moat": 0.0644, "GARP": 0.0552, "Piotroski": 0.0644,
    "Quant Factor": 0.0368, "Ben Graham": 0.0276, "CAN SLIM": 0.0276,
    "ROIC Spread": 0.1104, "Cash Conv": 0.092, "Margin Stab": 0.0644,
    "Low Disrupt": 0.0552, "Balance Sheet": 0.0552, "Low SBC": 0.0368,
    "Momentum": 0.092, "Accruals": 0.0736, "Beneish": 0.0644,
    "Value + Quality": 0.08,
}

FINANCIAL_WEIGHTS = dict(WEIGHTS)

# Data dependencies shown beside every test. These explain missing evidence;
# they are not extra scoring rules. The test weights below also determine the
# relative importance of missing evidence.
TEST_DATA_REQUIREMENTS = {
    "Buffett Moat": "ROE, debt/equity, gross margin, FCF, revenue growth / dividend data",
    "GARP": "Profitability, EPS growth, sector P/E, cash conversion, PEG",
    "Piotroski": "At least six comparable annual SEC filing signals",
    "Quant Factor": "ROE, sector P/E, positive net income",
    "Ben Graham": "Positive EPS and book value per share",
    "CAN SLIM": "EPS growth and 52-week price history",
    "ROIC Spread": "NOPAT and invested capital (or financial-sector ROE)",
    "Cash Conv": "Free cash flow / operating cash flow and net income",
    "Margin Stab": "At least three annual operating-margin observations",
    "Low Disrupt": "Margin history, debt/equity and revenue growth",
    "Balance Sheet": "Net debt / EBITDA (or sector-appropriate leverage)",
    "Low SBC": "Share-based compensation and operating cash flow",
    "Momentum": "At least 12 months of adjusted price history",
    "Accruals": "Net income, operating cash flow and average assets",
    "Beneish": "Multiple years of comparable financial-statement inputs",
    "Value + Quality": "P/B, EV/EBIT, Piotroski, accruals, gross profit / assets, Ohlson O",
}

# A bounded 30% evidence-confidence haircut avoids treating unknown facts as
# proven failures. Missing high-weight tests reduce coverage more than low-
# weight tests; the 70% floor prevents missing data alone from zeroing a score.
DATA_CONFIDENCE_HAIRCUT = 0.30

MIN_SCORED_TESTS = 9        # fewer evaluable tests than this: the score is not comparable
MIN_SCORED_TESTS_FIN = 8
COST_OF_EQUITY = 0.095  # 9.5% Financial Cost of Equity
# Fair value: every method that the data supports is computed, and the score
# and the buy zone use the middle (median) of them.
FAIR_VALUE_DCF_YEARS = 5
FAIR_VALUE_TERMINAL_GROWTH = 0.025
# A 5-year forecast cannot use a single-quarter growth rate, and a high rate
# swamps every other method, so the DCF growth stays in a narrow band.
FAIR_VALUE_GROWTH_MIN = -0.05
FAIR_VALUE_GROWTH_MAX = 0.15
# A live sector median P/E needs enough names to be a median, not one outlier.
MIN_SECTOR_PE_NAMES = 5
FINANCIAL_GROWTH_TARGET = 0.070  # 7.0% Financial EPS/BVPS growth bar
FINANCIAL_MOS = 0.85  # 15% Financial Margin of Safety
FINANCIAL_SMALL_MOS = 0.82
GATE_PENALTY = 0.70

# --- Legacy "free credit" switches -------------------------------------------
# Retained from v12 so old behaviour is still reproducible.
LEGACY_FIN_PIOTROSKI_FLOOR = False   # old: every financial scored >=1 on Piotroski
LEGACY_SBC_MISSING_CREDIT = False    # old: Low SBC scored 1 when SEC SBC was absent

# --- Sector medians used to relativise the thresholds ------------------------
# roe / gm / om / pe are approximate medians for the sector; the tests ask
# "is this company better than its own sector" rather than beating a fixed bar.
SECTOR_PROFILE = {
    "Technology":              {"roe": 0.20, "gm": 0.55, "om": 0.18, "pe": 28.0},
    "Communication Services":  {"roe": 0.14, "gm": 0.50, "om": 0.16, "pe": 20.0},
    "Healthcare":              {"roe": 0.12, "gm": 0.55, "om": 0.12, "pe": 23.0},
    "Consumer Cyclical":       {"roe": 0.14, "gm": 0.33, "om": 0.09, "pe": 20.0},
    "Consumer Defensive":      {"roe": 0.16, "gm": 0.34, "om": 0.11, "pe": 22.0},
    "Industrials":             {"roe": 0.15, "gm": 0.31, "om": 0.12, "pe": 21.0},
    "Basic Materials":         {"roe": 0.11, "gm": 0.27, "om": 0.11, "pe": 17.0},
    "Energy":                  {"roe": 0.13, "gm": 0.32, "om": 0.12, "pe": 14.0},
    "Utilities":               {"roe": 0.10, "gm": 0.35, "om": 0.16, "pe": 18.0},
    "Real Estate":             {"roe": 0.08, "gm": 0.45, "om": 0.20, "pe": 25.0},
    "Financial Services":      {"roe": 0.12, "gm": 0.55, "om": 0.28, "pe": 14.0},
    "Other":                   {"roe": 0.13, "gm": 0.38, "om": 0.13, "pe": 20.0},
}

SUBSECTOR_BENCHMARKS = {
    "Asset & Wealth Management": {"base_pe": 15.0, "min_pe": 11.5, "max_pe": 19.0,
        "pe_w": 0.65, "pb_w": 0.15, "analyst_w": 0.20, "max_de": 0.55, "cap_vs_pb": 3.00},
    "Insurance Brokers": {"base_pe": 18.0, "min_pe": 14.0, "max_pe": 22.0,
        "pe_w": 0.65, "pb_w": 0.15, "analyst_w": 0.20, "max_de": 1.15, "cap_vs_pb": 3.50},
    "Life & Health Insurance": {"base_pe": 10.5, "min_pe": 8.5, "max_pe": 13.5,
        "pe_w": 0.40, "pb_w": 0.40, "analyst_w": 0.20, "max_de": 0.85, "cap_vs_pb": 1.60},
    "Banking & Custody": {"base_pe": 11.5, "min_pe": 9.0, "max_pe": 14.0,
        "pe_w": 0.40, "pb_w": 0.40, "analyst_w": 0.20, "max_de": 1.50, "cap_vs_pb": 1.60},
    "P&C Insurance": {"base_pe": 12.0, "min_pe": 9.5, "max_pe": 15.0,
        "pe_w": 0.35, "pb_w": 0.45, "analyst_w": 0.20, "max_de": 0.65, "cap_vs_pb": 1.75},
    # Card networks and payment processors are asset-light and earn high
    # multiples. Without their own row the fixed table valued Mastercard at 13x
    # earnings, about 92% below its market price.
    "Payments & Card Networks": {"base_pe": 26.0, "min_pe": 20.0, "max_pe": 34.0,
        "pe_w": 0.75, "pb_w": 0.05, "analyst_w": 0.20, "max_de": 3.00, "cap_vs_pb": 40.00},
    "Diversified Financials": {"base_pe": 13.0, "min_pe": 10.0, "max_pe": 16.5,
        "pe_w": 0.50, "pb_w": 0.30, "analyst_w": 0.20, "max_de": 1.00, "cap_vs_pb": 2.00},
}
DEFAULT_SUBSECTOR = "P&C Insurance"


def _num(x, default=np.nan) -> float:
    try:
        if x is None:
            return default
        v = float(x)
        return v if np.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _revenue_cagr(facts: dict, years: int = 3) -> float:
    """Yearly revenue growth from annual filings, as a fraction. NaN when unusable.

    `facts` maps period end -> revenue. The gap between the two filings is
    measured in days, so a missing year cannot turn into a fake yearly rate.
    """
    ends = sorted(facts) if facts else []
    if len(ends) < 2:
        return np.nan
    last = ends[-1]
    try:
        target = pd.Timestamp(last) - pd.DateOffset(years=years)
        near = [e for e in ends[:-1] if abs((pd.Timestamp(e) - target).days) <= 100]
    except (ValueError, TypeError):
        return np.nan
    if not near:
        return np.nan
    first = min(near, key=lambda e: abs((pd.Timestamp(e) - target).days))
    a, b = _num(facts[first]), _num(facts[last])
    if not (np.isfinite(a) and np.isfinite(b) and a > 0 and b > 0):
        return np.nan
    span = (pd.Timestamp(last) - pd.Timestamp(first)).days / 365.25
    if span < years - 0.5:
        return np.nan
    return float(np.clip((b / a) ** (1.0 / span) - 1.0, -1.0, 3.0))


def _money(x) -> str:
    """'$12.34', or 'N/A' when the number is missing."""
    v = _num(x)
    return f"${v:,.2f}" if np.isfinite(v) else "N/A"


def _pct(x) -> str:
    """'+9.4%' from a fraction, or 'N/A' when the number is missing."""
    v = _num(x)
    return f"{v * 100:+.1f}%" if np.isfinite(v) else "N/A"


def _sp(sector: str) -> dict:
    return SECTOR_PROFILE.get(str(sector or "Other"), SECTOR_PROFILE["Other"])


def _rel(value, base, default=np.nan):
    """value / sector median, or NaN when either side is unusable."""
    v, b = _num(value), _num(base)
    if not (np.isfinite(v) and np.isfinite(b) and b > 0):
        return default
    return v / b


def _tier2(ok_full: bool, ok_partial: bool, applicable: bool = True):
    """2 / 1 / 0, or None when the test cannot be evaluated."""
    if not applicable:
        return None
    return 2 if ok_full else (1 if ok_partial else 0)


@dataclass
class Fundamentals:
    ticker: str
    as_of: str = ""
    sector: str = "Other"
    industry: str = "General"
    is_financial: bool = False
    fin_subsector: str = DEFAULT_SUBSECTOR
    cap_tier: str = "Mid-Cap"
    price: float = np.nan
    market_cap: float = np.nan
    shares_out: float = np.nan
    hi_52: float = np.nan
    lo_52: float = np.nan
    dma_200: float = np.nan
    vol_3y: float = np.nan
    beta: float = 1.0
    pe: float = np.nan
    pb: float = np.nan
    eps_ttm: float = np.nan
    eps_fwd: float = np.nan
    book_value_per_share: float = np.nan
    analyst_target: float = np.nan
    roe: float = np.nan
    roa: float = np.nan
    gross_margin: float = np.nan
    op_margin: float = np.nan
    de_ratio: float = np.nan
    current_ratio: float = np.nan
    eps_growth: float = np.nan
    rev_growth: float = np.nan
    rev_cagr_3y: float = np.nan   # 3-year revenue growth from SEC annual filings
    fcf: float = np.nan
    net_income: float = np.nan
    total_debt: float = np.nan
    total_cash: float = np.nan
    ebitda: float = np.nan
    ebit: float = np.nan
    net_debt_ebitda: float = np.nan
    dividend_yield: float = np.nan
    payout_ratio: float = np.nan
    altman_z: float = np.nan
    sec_margin_std: float = np.nan
    sec_sbc_ocf: float = np.nan
    sec_dilution_cagr: float = np.nan
    roiic_pct: float = np.nan
    # --- v15 inputs, all computed upstream from filings / price history ---
    roic_pct: float = np.nan          # NOPAT / invested capital, percent
    f_score: float = np.nan           # real Piotroski 0-9
    accruals_ratio: float = np.nan    # (NI - CFO) / average total assets
    beneish_m: float = np.nan         # Beneish M-Score
    momentum_12_1: float = np.nan     # 12-month return skipping last month, fraction
    cfo: float = np.nan
    total_assets: float = np.nan
    gp_assets_pct: float = np.nan     # gross profit / total assets, percent
    ohlson_o: float = np.nan          # Ohlson O, lower is safer

    def pe_val(self) -> float:
        v = _num(self.pe)
        return v if 0 < v < 99 else np.nan

    def pb_val(self) -> float:
        v = _num(self.pb)
        return v if 0 < v < 99 else np.nan

    def pct_from_hi(self) -> float:
        hi, px = _num(self.hi_52), _num(self.price)
        if not (np.isfinite(hi) and hi > 0 and np.isfinite(px)):
            return np.nan
        return (px - hi) / hi

    def vol_or_proxy(self) -> float:
        v = _num(self.vol_3y)
        return v if np.isfinite(v) else np.nan


@dataclass
class ScoreResult:
    ticker: str
    as_of: str
    scoring_version: str
    is_financial: bool
    val_model: str
    weights: dict
    tests: dict
    gates: list
    composite: float
    raw_composite: float
    fair_value: float
    safe_buy: float
    diff_pct: float
    status: str
    is_core: bool
    bucket: str
    moat_count: int
    roic_spread: float
    fcf_conv: float
    eps_used: float
    norm_roe: float
    evidence_coverage: float = 1.0
    evidence_adjustment: float = 1.0
    pre_evidence_score: float = 0.0
    fair_value_methods: list = field(default_factory=list)
    fair_value_growth: dict = field(default_factory=dict)
    fair_gap_pct: float = np.nan   # price against fair value, separate from the buy zone

    def test_detail_rows(self) -> list:
        rows = []
        for name in TEST_NAMES:
            value = self.tests.get(name)
            if self.is_financial and name == "Beneish":
                status = "Not applicable to financial statements"
            elif value is None:
                status = "Missing required data"
            else:
                status = {2: "Pass", 1: "Partial", 0: "Fail"}.get(value, "Unknown")
            rows.append({
                "Test": name,
                "Score": "N/A" if value is None else f"{value}/2",
                "Result": status,
                "Importance": f"{self.weights.get(name, 0.0) * 100:.1f}%",
                "Required data": TEST_DATA_REQUIREMENTS.get(name, "Underlying financial / market data"),
            })
        return rows

    def _count(self, want) -> int:
        return sum(1 for v in self.tests.values() if v is not None and want(v))

    @property
    def passed(self) -> int:
        return self._count(lambda v: v == 2)

    @property
    def partial(self) -> int:
        return self._count(lambda v: v == 1)

    @property
    def failed(self) -> int:
        return self._count(lambda v: v == 0)

    @property
    def na(self) -> int:
        return sum(1 for v in self.tests.values() if v is None)

    @property
    def scored(self) -> int:
        return len(self.tests) - self.na

    @property
    def test_summary(self) -> str:
        base = f"{self.passed}P/{self.partial}M/{self.failed}F"
        return f"{base}+{self.na}NA" if self.na else base

    @property
    def strat_pts(self) -> int:
        return sum(v for k, v in self.tests.items() if k in TEST_NAMES[:6] and v is not None)

    @property
    def inst_pts(self) -> int:
        return sum(v for k, v in self.tests.items() if k in TEST_NAMES[6:] and v is not None)

    def as_dict(self) -> dict:
        d = dict(self.__dict__)
        d.update(tests=dict(self.tests), gates=list(self.gates), weights=dict(self.weights))
        d["Test Record"] = self.test_summary
        d["Strat Pts"] = self.strat_pts
        d["Inst Pts"] = self.inst_pts
        for k in TEST_NAMES:
            d[k] = np.nan if self.tests.get(k) is None else self.tests.get(k)
        return d


def compute_pe_pb_fair_value(price, eps, bvps, roe, eps_growth, subsector, analyst_target):
    bench = SUBSECTOR_BENCHMARKS.get(subsector, SUBSECTOR_BENCHMARKS[DEFAULT_SUBSECTOR])
    norm_eps = eps
    if bvps > 0 and norm_eps > 0 and (norm_eps / bvps) > 0.24 and roe <= 0.25:
        norm_eps = bvps * 0.24 + (norm_eps - bvps * 0.24) * 0.25
    roe_known = np.isfinite(_num(roe))
    eff_roe = min(roe, 0.20) + max(roe - 0.20, 0.0) * 0.20 if roe_known else np.nan
    roe_bonus = float(np.clip((eff_roe - 0.12) * 14.0, -2.0, 2.2)) if roe_known else 0.0
    growth_bonus = (float(np.clip((eps_growth - 0.06) * 14.0, -1.2, 1.5))
                    if np.isfinite(_num(eps_growth)) else 0.0)
    target_pe = float(np.clip(bench["base_pe"] + roe_bonus + growth_bonus,
                              bench["min_pe"], bench["max_pe"]))
    pe_fair = (norm_eps * target_pe) if norm_eps > 0 else price
    roe_spread = eff_roe - COST_OF_EQUITY if roe_known else np.nan
    growth_for_pb = max(eps_growth - 0.04, 0.0) if np.isfinite(_num(eps_growth)) else 0.0
    justified_pb = (float(np.clip(1.0 + max(roe_spread, -0.04) * 10.5 + growth_for_pb * 3.5, 0.85, 3.25))
                    if roe_known else np.nan)
    pb_fair = (bvps * justified_pb) if (bvps > 0 and np.isfinite(justified_pb)) else np.nan
    if bvps > 0 and np.isfinite(pb_fair) and pe_fair > pb_fair * bench["cap_vs_pb"]:
        pe_fair = pb_fair * bench["cap_vs_pb"]
    if analyst_target and analyst_target > 0:
        cap = analyst_target * 1.12
        pe_fair = min(pe_fair, cap)
        pb_fair = min(pb_fair, cap)
        if np.isfinite(pb_fair):
            fair_val = (bench["pe_w"] * pe_fair + bench["pb_w"] * pb_fair
                        + bench["analyst_w"] * analyst_target)
        else:
            fair_val = 0.80 * pe_fair + 0.20 * analyst_target
    else:
        if np.isfinite(pb_fair):
            w_sum = bench["pe_w"] + bench["pb_w"]
            fair_val = (bench["pe_w"] / w_sum) * pe_fair + (bench["pb_w"] / w_sum) * pb_fair
        else:
            fair_val = pe_fair
    return {"target_pe": round(target_pe, 2), "justified_pb": round(justified_pb, 2),
            "pe_fair": round(pe_fair, 2), "pb_fair": round(pb_fair, 2),
            "fair_val": round(fair_val, 2)}


def _financial_eps(f: Fundamentals):
    price = _num(f.price, 0.0)
    bvps = _num(f.book_value_per_share)
    pb_val, pe_val = f.pb_val(), f.pe_val()
    if not (np.isfinite(bvps) and bvps > 0):
        bvps = price / pb_val if np.isfinite(pb_val) and pb_val > 0 else 0.0
    trail = _num(f.eps_ttm)
    if not np.isfinite(trail):
        if np.isfinite(pe_val) and pe_val > 0:
            trail = price / pe_val
        elif _num(f.net_income, 0.0) > 0 and _num(f.shares_out, 0.0) > 0:
            trail = f.net_income / f.shares_out
        else:
            # Unknown EPS stays unknown: a 0 would read as a loss and trip the gate.
            trail = np.nan
    fwd = _num(f.eps_fwd)
    if fwd > 0 and np.isfinite(trail) and trail > 0:
        eps = 0.65 * fwd + 0.35 * min(trail, fwd * 1.20)
    elif fwd > 0:
        eps = fwd
    else:
        eps = float(trail) if np.isfinite(trail) else np.nan
        if bvps > 0 and np.isfinite(eps) and eps > 0 and (eps / bvps) > 0.24:
            eps = bvps * 0.24 + (eps - bvps * 0.24) * 0.25
    roe = _num(f.roe)
    norm_roe = min(roe, (eps / bvps) * 1.10) if (np.isfinite(roe) and bvps > 0 and eps > 0 and fwd > 0) else roe
    return eps, bvps, norm_roe


def _graham_number(eps, bvps) -> float:
    """Graham Number = sqrt(22.5 * EPS * BVPS). 0 when not computable."""
    e, b = _num(eps), _num(bvps)
    if not (np.isfinite(e) and np.isfinite(b) and e > 0 and b > 0):
        return 0.0
    return float(np.sqrt(22.5 * e * b))


def _fv_norm_eps(f: Fundamentals) -> float:
    """Average of the positive EPS estimates (trailing and forward)."""
    vals = [v for v in (_num(f.eps_ttm), _num(f.eps_fwd)) if np.isfinite(v) and v > 0]
    return float(np.mean(vals)) if vals else np.nan


def _fv_dcf_value(fcf_per_share, growth, discount) -> float:
    """Present value of FCF/share for N years, then a growing perpetuity."""
    f0, r = _num(fcf_per_share), _num(discount)
    if not (np.isfinite(f0) and f0 > 0 and np.isfinite(r) and np.isfinite(growth)
            and r > FAIR_VALUE_TERMINAL_GROWTH + 0.01):
        return np.nan
    g = float(np.clip(_num(growth), FAIR_VALUE_GROWTH_MIN, FAIR_VALUE_GROWTH_MAX))
    pv, cf = 0.0, f0
    for t in range(1, FAIR_VALUE_DCF_YEARS + 1):
        cf *= 1.0 + g
        pv += cf / (1.0 + r) ** t
    end = cf * (1.0 + FAIR_VALUE_TERMINAL_GROWTH) / (r - FAIR_VALUE_TERMINAL_GROWTH)
    pv += end / (1.0 + r) ** FAIR_VALUE_DCF_YEARS
    return pv


def _fv_median(values) -> float:
    """Middle value of the usable estimates; the mean of the middle two when even."""
    vals = sorted(float(v) for v in values if np.isfinite(_num(v)) and _num(v) > 0)
    if not vals:
        return np.nan
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else 0.5 * (vals[mid - 1] + vals[mid])


def _fv_growth_inputs(f: Fundamentals) -> dict:
    """Growth estimates that need no invented number. `Used in DCF` is their median."""
    ttm, fwd = _num(f.eps_ttm), _num(f.eps_fwd)
    fwd_g = (fwd / ttm - 1.0) if (np.isfinite(ttm) and ttm > 0
                                 and np.isfinite(fwd) and fwd > 0) else np.nan
    roe, payout = _num(f.roe), _num(f.payout_ratio)
    sus_g = (roe * (1.0 - payout)) if (np.isfinite(roe) and np.isfinite(payout)
                                       and 0.0 <= payout <= 1.0) else np.nan
    vals = sorted(v for v in (fwd_g, sus_g) if np.isfinite(v))
    if not vals:
        rev_g = _num(f.rev_growth)
        vals = [rev_g] if np.isfinite(rev_g) else []
    if vals:
        mid = len(vals) // 2
        g = vals[mid] if len(vals) % 2 else 0.5 * (vals[mid - 1] + vals[mid])
        g = float(np.clip(g, FAIR_VALUE_GROWTH_MIN, FAIR_VALUE_GROWTH_MAX))
    else:
        g = np.nan
    return {"3Y revenue (SEC filings)": _num(f.rev_cagr_3y),
            "Forward EPS (next year vs trailing)": fwd_g,
            "Sustainable (ROE x retained earnings)": sus_g,
            "Used in DCF": g}


def fair_value_methods(f: Fundamentals, sector_pe=None) -> dict:
    """Every fair-value method the data supports. The score uses the median.

    `sector_pe` is the live median P/E of the sector from this scan. Without it the
    fixed SECTOR_PROFILE table is used, and the method label says which one ran.
    """
    price = _num(f.price)
    rows = []  # (method, value, enters the median)
    if f.is_financial:
        eps, bvps, norm_roe = _financial_eps(f)
        growth_in = _fv_growth_inputs(f)
        val = compute_pe_pb_fair_value(price, eps, bvps, norm_roe, growth_in["Used in DCF"],
                                       f.fin_subsector, _num(f.analyst_target, 0.0))
        rows.append(("P/E model (target P/E x EPS)", val["pe_fair"], True))
        rows.append(("P/B model (justified P/B x book value)", val["pb_fair"], True))
        label = "Median of P/E model, P/B model and analyst target"
    else:
        sp = _sp(f.sector)
        eps_n = _fv_norm_eps(f)
        growth_in = _fv_growth_inputs(f)
        growth = growth_in["Used in DCF"]
        shares = _num(f.shares_out)
        fcf_ps = ((_num(f.fcf) / shares)
                  if (np.isfinite(_num(f.fcf)) and np.isfinite(shares) and shares > 0)
                  else np.nan)
        g_txt = (f"{_pct(growth)} growth, {FAIR_VALUE_DCF_YEARS} yr, then "
                 f"{FAIR_VALUE_TERMINAL_GROWTH * 100:.1f}%"
                 if np.isfinite(_num(growth)) else "no growth data")
        rows.append((f"Discounted cash flow ({g_txt})",
                     _fv_dcf_value(fcf_ps, growth, COST_OF_EQUITY), True))
        live_pe = _num(sector_pe)
        if np.isfinite(live_pe) and live_pe > 0:
            pe_used, pe_txt = live_pe, f"live median {live_pe:.1f}x"
        else:
            pe_used, pe_txt = sp["pe"], f"table {sp['pe']:.0f}x"
        rows.append((f"Sector P/E ({pe_txt}) x normalised EPS",
                     eps_n * pe_used if np.isfinite(eps_n) else np.nan, True))
        # A no-growth value must use current earnings, so it is not counting growth twice.
        eps_epv = _num(f.eps_ttm)
        if not (np.isfinite(eps_epv) and eps_epv > 0):
            eps_epv = eps_n
        rows.append((f"Earnings power value (current EPS / {COST_OF_EQUITY * 100:.1f}% cost of equity)",
                     eps_epv / COST_OF_EQUITY if np.isfinite(eps_epv) else np.nan, True))
        rows.append(("Graham floor (sqrt(22.5 x EPS x book value))",
                     _graham_number(_num(f.eps_ttm), _num(f.book_value_per_share)), False))
        label = "Median of DCF, sector P/E, earnings power and analyst target"
    target = _num(f.analyst_target, 0.0)
    if target > 0:
        rows.append(("Analyst target", target, True))
    used = [v for _, v, use in rows if use and np.isfinite(_num(v)) and _num(v) > 0]
    median = _fv_median(used)
    spread = (round((max(used) - min(used)) / median * 100.0, 1)
              if len(used) >= 2 and np.isfinite(median) and median > 0 else np.nan)
    return {
        "median": median,
        "label": label,
        "count": len(used),
        "spread_pct": spread,
        "growth": growth_in,
        "rows": [{"Method": m,
                  "Value": (round(float(v), 2)
                            if np.isfinite(_num(v)) and _num(v) > 0 else np.nan),
                  "In median": "Yes" if use else "No (reference only)"}
                 for m, v, use in rows],
    }


def _piotroski_test(f: Fundamentals, applicable: bool = True):
    fs = _num(f.f_score)
    if not applicable or not np.isfinite(fs):
        return (1 if LEGACY_FIN_PIOTROSKI_FLOOR and f.is_financial else None)
    return 2 if fs >= 7 else (1 if fs >= 4 else 0)


def _common_tests(f: Fundamentals, ctx: dict) -> dict:
    """Tests shared by both branches. Sector-relative where it makes sense."""
    sp = _sp(f.sector)
    pe_val = ctx["pe_val"]
    price = _num(f.price, 0.0)
    roe = _num(f.roe)
    op_m = _num(f.op_margin)
    de = _num(f.de_ratio, np.nan)
    curr = _num(f.current_ratio, np.nan)
    eps_g = _num(f.eps_growth)
    rev_g = _num(f.rev_growth)
    vol = f.vol_or_proxy()
    pct_hi = f.pct_from_hi()

    rel_roe = _rel(roe, sp["roe"])
    rel_om = _rel(op_m, sp["om"])
    rel_pe = _rel(pe_val, sp["pe"])

    tests = {}
    tests["Piotroski"] = _piotroski_test(f)

    # --- Momentum: 12-1 price return, the real thing -------------------------
    mom = _num(f.momentum_12_1)
    tests["Momentum"] = _tier2(mom >= 0.15, mom >= 0.0, np.isfinite(mom))

    # --- Accruals (Sloan): high accruals = lower earnings quality -----------
    acc = _num(f.accruals_ratio)
    tests["Accruals"] = _tier2(acc <= 0.0, acc <= 0.05, np.isfinite(acc))

    # --- Beneish M-Score: manipulation screen -------------------------------
    m = _num(f.beneish_m)
    tests["Beneish"] = _tier2(m <= -2.22, m <= -1.78, np.isfinite(m))

    # --- Graham Number, the actual rule -------------------------------------
    gnum = _graham_number(ctx["eps"], ctx["bvps"])
    curr_ok = np.isfinite(curr)
    tests["Ben Graham"] = _tier2(
        gnum > 0 and price <= gnum and (not curr_ok or curr >= 1.5),
        gnum > 0 and price <= gnum * 1.25 and (not curr_ok or curr >= 1.2),
        gnum > 0,
    )

    # --- CAN SLIM: relative strength + earnings growth ----------------------
    tests["CAN SLIM"] = _tier2(eps_g >= 0.15 and pct_hi >= -0.15,
                               eps_g >= 0.08 or pct_hi >= -0.10,
                               np.isfinite(eps_g) and np.isfinite(pct_hi))

    # --- ROIC spread on NOPAT / invested capital ----------------------------
    roic = _num(f.roic_pct)
    if np.isfinite(roic):
        spread = roic - COST_OF_EQUITY * 100.0
    else:                                  # no invested-capital data
        spread = np.nan
    tests["ROIC Spread"] = _tier2(spread >= 10.0, spread >= 3.0, np.isfinite(spread))

    # --- Cash conversion ----------------------------------------------------
    fc = _num(ctx["fcf_conv"])
    tests["Cash Conv"] = _tier2(fc >= 0.90, fc >= 0.70, np.isfinite(fc))

    # --- Margin stability: accounting margin sigma, never price vol ---------
    mstd = _num(f.sec_margin_std)
    tests["Margin Stab"] = _tier2(mstd <= 2.5, mstd <= 6.0, np.isfinite(mstd))

    # --- Share-based comp intensity -----------------------------------------
    sbc = _num(f.sec_sbc_ocf)
    if np.isfinite(sbc):
        tests["Low SBC"] = 2 if sbc <= 8.0 else (1 if sbc <= 18.0 else 0)
    else:
        tests["Low SBC"] = 1 if LEGACY_SBC_MISSING_CREDIT else None

    # --- Quant Factor: relative profitability at a relative price -----------
    q_ok = np.isfinite(rel_roe) and np.isfinite(rel_pe) and _num(ctx["ni"], 0.0) > 0
    tests["Quant Factor"] = _tier2(
        q_ok and rel_roe >= 1.35 and rel_pe <= 1.00,
        q_ok and rel_roe >= 1.10 and rel_pe <= 1.20,
        q_ok,
    )

    # --- GARP, with Lynch's PEG: price paid per point of growth ------------
    prof = ctx["profitable"]
    profitability_known = (np.isfinite(_num(ctx["ni"])) or np.isfinite(_num(f.roe)))
    peg = (pe_val / (eps_g * 100.0)) if (np.isfinite(pe_val) and np.isfinite(eps_g)
                                          and eps_g > 0) else np.nan
    peg_ok_full = (not np.isfinite(peg)) or peg <= 1.0
    peg_ok_part = (not np.isfinite(peg)) or peg <= 2.0
    tests["GARP"] = _tier2(
        prof and eps_g >= 0.12 and np.isfinite(rel_pe) and rel_pe <= 1.25
             and _num(ctx["fcf_conv"]) >= 0.60 and peg_ok_full,
        prof and eps_g >= 0.05 and np.isfinite(rel_pe) and rel_pe <= 1.60 and peg_ok_part,
        profitability_known and np.isfinite(eps_g) and np.isfinite(rel_pe),
    )

    # --- Buffett Moat: relative returns on capital, self-funded ------------
    moat = ctx["moat_count"]
    tests["Buffett Moat"] = _tier2(
        np.isfinite(rel_roe) and rel_roe >= 1.25 and de < 0.60 and moat >= 3,
        np.isfinite(rel_roe) and rel_roe >= 1.00 and moat >= 2,
        np.isfinite(rel_roe) and np.isfinite(de),
    )

    # --- Low Disrupt: no shared inputs with Moat (was double counted) ------
    tests["Low Disrupt"] = _tier2(
        mstd <= 3.0 and de < 0.60 and rev_g >= -0.02,
        (mstd <= 6.0) or (de < 0.80),
        np.isfinite(mstd) and np.isfinite(de) and np.isfinite(rev_g),
    )

    ctx.update(rel_roe=rel_roe, rel_om=rel_om, rel_pe=rel_pe,
               roic_spread=spread, mom=mom, mstd=mstd, vol=vol)
    return tests


def _moat_count(f: Fundamentals, ctx: dict) -> int:
    sp = _sp(f.sector)
    roe = _num(f.roe)
    roa = _num(f.roa)
    gross_m = _num(f.gross_margin)
    de = _num(f.de_ratio)
    fcf = _num(f.fcf)
    rev_g = _num(f.rev_growth)
    div_y = _num(f.dividend_yield, 0.0)
    return sum([
        _num(_rel(roe, sp["roe"]), 0.0) >= 1.25,
        _num(_rel(gross_m, sp["gm"]), 0.0) >= 1.10,
        np.isfinite(de) and de < 0.50 and fcf > 0,
        rev_g >= 0.05 or _num(_rel(roa, sp["roe"] * 0.5), 0.0) >= 1.2,
        div_y >= 1.0,
    ])


def _balance_sheet_test(f: Fundamentals, ctx: dict):
    nd = _num(ctx["nd_ebitda"])
    if not np.isfinite(nd):
        return None
    altman = _num(f.altman_z)
    z_req = 3.5 if f.cap_tier == "Small-Cap" else 3.0
    if nd <= 0.5 and (not np.isfinite(altman) or altman >= z_req):
        return 2
    if nd <= 2.0:
        return 1
    return 0


def _score_financial(f: Fundamentals):
    price = _num(f.price)
    eps, bvps, norm_roe = _financial_eps(f)
    pe_val, pb_val = f.pe_val(), f.pb_val()
    de = _num(f.de_ratio)
    bench = SUBSECTOR_BENCHMARKS.get(f.fin_subsector,
                                     SUBSECTOR_BENCHMARKS[DEFAULT_SUBSECTOR])
    fv = fair_value_methods(f)
    fair_val = fv["median"]
    roic_spread = (norm_roe - COST_OF_EQUITY) * 100.0

    cfo, ni = _num(f.cfo), _num(f.net_income)
    # Banks: cash conversion is CFO / net income, the same as everyone else.
    fcf_conv = (cfo / ni) if (np.isfinite(cfo) and np.isfinite(ni) and ni > 0) else np.nan

    gates = []
    if np.isfinite(eps) and eps <= 0:
        gates.append("NEG_EARNINGS")
    if np.isfinite(de) and de > bench["max_de"] * 1.8:
        gates.append("EXCESS_LEVERAGE")
    dil = _num(f.sec_dilution_cagr)
    if np.isfinite(dil) and dil > 3.5:
        gates.append("DILUTION>3.5%")

    ctx = dict(pe_val=pe_val, pb_val=pb_val, eps=eps, bvps=bvps, ni=ni,
               fcf_conv=fcf_conv, profitable=(eps > 0 and ni > 0),
               nd_ebitda=np.nan, moat_count=0)
    ctx["moat_count"] = _moat_count(f, ctx)
    tests = _common_tests(f, ctx)
    tests["Balance Sheet"] = (
        None if not np.isfinite(de)
        else (2 if de <= bench["max_de"] else (1 if de <= bench["max_de"] * 1.4 else 0))
    )
    # Beneish is not meaningful for banks / insurers / asset managers.
    tests["Beneish"] = None
    tests["Value + Quality"] = _value_quality_test(f)
    # Invested capital (debt + equity - cash) is not a meaningful denominator for
    # a bank: deposits are operating funding, not financing. Use the ROE spread.
    spread_fin = (norm_roe - COST_OF_EQUITY) * 100.0 if np.isfinite(norm_roe) else np.nan
    tests["ROIC Spread"] = (None if not np.isfinite(spread_fin) else (2 if spread_fin >= 10.0 else (1 if spread_fin >= 3.0 else 0)))
    roic_spread = spread_fin

    # Beneish is structurally inapplicable to banks/insurers; other N/As are
    # missing evidence and remain in the denominator for coverage accounting.
    applicable = [k for k in TEST_NAMES if k != "Beneish"]
    weights = {k: FINANCIAL_WEIGHTS[k] for k in applicable}
    total_w = sum(weights.values()) or 1.0
    weights = {k: w / total_w for k, w in weights.items()}

    vol = f.vol_or_proxy()
    ms = tests.get("Margin Stab")
    is_core = ((ms is None or ms >= 1)
               and (tests.get("Buffett Moat") or 0) >= 1
               and (not np.isfinite(vol) or vol <= 40.0) and not gates)
    mos = FINANCIAL_SMALL_MOS if f.cap_tier == "Small-Cap" else FINANCIAL_MOS
    return dict(tests=tests, gates=gates, fair_val=fair_val,
                roic_spread=roic_spread,
                fcf_conv=fcf_conv,
                moat_count=ctx["moat_count"], is_core=is_core, mos=mos,
                val_model=fv["label"], weights=weights, fv=fv,
                no_val_basis=not np.isfinite(fair_val),
                eps_used=eps, norm_roe=norm_roe)


def _value_quality_test(f: Fundamentals):
    """Cheap, safe and profitable in one check.

    Six bands, two points each: book-to-market, earnings yield, Piotroski,
    accruals, gross profit / assets, and Ohlson O. Needs three or more of the
    six. On the full panel (see data/figures.json), the equal-weight six-signal
    mix measured about zero against the average member. The four-signal subset
    (book/market, gross profit/assets, accruals, Ohlson O) is the one frozen for
    the forward record. It is small after costs, and it does not clear the
    correction for the number of tests: promising, not proven.
    """
    checks = []
    pb = f.pb_val()
    bm = (1.0 / pb) if (np.isfinite(pb) and pb > 0) else np.nan
    if np.isfinite(bm):
        checks.append(2 if bm >= 0.67 else (1 if bm >= 0.33 else 0))
    mc, debt, cash, ebit = (_num(f.market_cap), _num(f.total_debt),
                            _num(f.total_cash), _num(f.ebit))
    ev = mc + (debt if np.isfinite(debt) else 0.0) - (cash if np.isfinite(cash) else 0.0)
    ey = (ebit / ev * 100.0) if (np.isfinite(ebit) and np.isfinite(ev) and ev > 0) else np.nan
    if np.isfinite(ey):
        checks.append(2 if ey >= 8.0 else (1 if ey >= 5.0 else 0))
    fs = _num(f.f_score)
    if np.isfinite(fs):
        checks.append(2 if fs >= 7 else (1 if fs >= 5 else 0))
    ac = _num(f.accruals_ratio)
    if np.isfinite(ac):
        checks.append(2 if ac <= -0.02 else (1 if ac <= 0.02 else 0))
    gp = _num(f.gp_assets_pct)
    if np.isfinite(gp):
        checks.append(2 if gp >= 33.0 else (1 if gp >= 20.0 else 0))
    o = _num(f.ohlson_o)
    if np.isfinite(o):
        checks.append(2 if o <= -3.2 else (1 if o <= -1.0 else 0))
    if len(checks) < 3:
        return None
    total, top = sum(checks), 2 * len(checks)
    return 2 if total >= 0.7 * top else (1 if total >= 0.4 * top else 0)


def _score_nonfinancial(f: Fundamentals, sector_pe=None):
    price = _num(f.price)
    roe = _num(f.roe)
    roa = _num(f.roa)
    fcf = _num(f.fcf)
    ni = _num(f.net_income)
    shares = _num(f.shares_out)
    ebitda = _num(f.ebitda)
    pe_val, pb_val = f.pe_val(), f.pb_val()
    target = _num(f.analyst_target, 0.0)

    fv = fair_value_methods(f, sector_pe)
    fair_val = fv["median"]

    # Cash conversion is cash generated over reported profit. Operating cash flow is
    # the right numerator; free cash flow is only a fallback when CFO is missing.
    cfo = _num(f.cfo)
    cash_gen = cfo if np.isfinite(cfo) else fcf
    fcf_conv = ((cash_gen / ni)
                if (np.isfinite(cash_gen) and np.isfinite(ni) and ni > 0) else np.nan)
    nd_ebitda = _num(f.net_debt_ebitda)
    if not np.isfinite(nd_ebitda):
        td, tc = _num(f.total_debt), _num(f.total_cash)
        if np.isfinite(ebitda) and ebitda > 0 and np.isfinite(td) and np.isfinite(tc):
            nd_ebitda = (td - tc) / ebitda
        else:
            nd_ebitda = np.nan

    dil = _num(f.sec_dilution_cagr)
    altman = _num(f.altman_z)
    gates = []
    if np.isfinite(altman) and altman < 1.8:
        gates.append("Z<1.8")
    if nd_ebitda > 4.0:
        gates.append("DEBT>4x")
    if np.isfinite(dil) and dil > 3.5:
        gates.append("DILUTION>3.5%")
    if np.isfinite(fcf) and np.isfinite(ni) and fcf < 0 and ni < 0:
        gates.append("CASH_BURN")
    m = _num(f.beneish_m)
    if np.isfinite(m) and m > -1.78:
        gates.append("BENEISH>−1.78")

    ctx = dict(pe_val=pe_val, pb_val=pb_val,
               eps=_num(f.eps_ttm), bvps=_num(f.book_value_per_share),
               ni=ni, fcf_conv=fcf_conv,
               profitable=(np.isfinite(roe) and roe > 0) and ((np.isfinite(ni) and ni > 0) or (np.isfinite(fcf) and fcf > 0)),
               nd_ebitda=nd_ebitda, moat_count=0)
    ctx["moat_count"] = _moat_count(f, ctx)
    tests = _common_tests(f, ctx)
    tests["Balance Sheet"] = _balance_sheet_test(f, ctx)
    tests["Value + Quality"] = _value_quality_test(f)

    # Keep the full applicable-test weight set, including unavailable tests.
    # This lets evidence coverage reflect the importance of what is missing.
    weights = {k: WEIGHTS[k] for k in TEST_NAMES}
    total_w = sum(weights.values()) or 1.0
    weights = {k: w / total_w for k, w in weights.items()}

    vol = f.vol_or_proxy()
    ms = tests.get("Margin Stab")
    is_core = ((ms is None or ms == 2) and (tests.get("Buffett Moat") or 0) >= 1
               and (not np.isfinite(vol) or vol <= 42.0) and not gates)
    mos = 0.75 if f.cap_tier == "Small-Cap" else 0.78
    return dict(tests=tests, gates=gates, fair_val=fair_val,
                roic_spread=ctx["roic_spread"] if np.isfinite(ctx["roic_spread"])
                else (roa - COST_OF_EQUITY) * 100.0,
                fcf_conv=fcf_conv, moat_count=ctx["moat_count"], is_core=is_core,
                mos=mos, val_model=fv["label"], weights=weights, fv=fv,
                no_val_basis=not np.isfinite(fair_val),
                eps_used=_num(f.eps_ttm), norm_roe=roe)


def score_stock(f: Fundamentals, sector_pe=None) -> ScoreResult:
    price = _num(f.price)
    if not (np.isfinite(price) and price > 0):
        raise ValueError(f"{f.ticker}: price must be positive, got {f.price!r}")

    branch = (_score_financial(f) if f.is_financial
              else _score_nonfinancial(f, sector_pe))
    tests, gates = branch["tests"], branch["gates"]
    weights = branch["weights"]
    scored_weight = sum(weights[k] for k in weights if tests.get(k) is not None)
    total_weight = sum(weights.values()) or 1.0
    evidence_coverage = scored_weight / total_weight
    # Score quality only on tests that have evidence, then apply a bounded
    # evidence-confidence haircut. Unknown is not scored as a failed company
    # characteristic, but a thin evidence base cannot retain full conviction.
    known_score = (sum((tests[k] / 2.0) * weights[k] for k in weights
                       if tests.get(k) is not None) / scored_weight * 100.0
                   if scored_weight > 0 else 0.0)
    evidence_adjustment = 1.0 - DATA_CONFIDENCE_HAIRCUT * (1.0 - evidence_coverage)
    raw = known_score * evidence_adjustment
    composite = raw * GATE_PENALTY if gates else raw

    fair_val = branch["fair_val"]
    if branch["is_core"] and np.isfinite(fair_val) and fair_val > 0:
        safe_buy = round(fair_val * branch["mos"], 2)
        diff_pct = ((safe_buy - price) / price) * 100.0
        if f.is_financial:
            pct_hi = _num(f.pct_from_hi())
            fin_ok = ((np.isfinite(pct_hi) and pct_hi <= -0.05)
                      or (np.isfinite(_num(f.eps_growth)) and _num(f.eps_growth) >= 0.08))
            if price <= safe_buy and fin_ok:
                status = "IN BUY ZONE"
            elif price <= safe_buy and not np.isfinite(pct_hi):
                status = "IN BUY ZONE (no 52W data)"
            elif price <= safe_buy:
                # Cheap, but no dip yet. "At 52W High" would be a false claim.
                status = "In Buy Zone (no dip)"
            elif diff_pct >= -8.0:
                status = f"Near ({abs(diff_pct):.0f}% dip)"
            else:
                status = f"Wait ({abs(diff_pct):.0f}% dip)"
        else:
            pct_hi = _num(f.pct_from_hi())
            # A missing 52-week range must not read as "at the high".
            if price <= safe_buy and not np.isfinite(pct_hi):
                status = "IN BUY ZONE (no 52W data)"
            elif price <= safe_buy and pct_hi <= -0.10:
                status = "IN BUY ZONE"
            elif price <= safe_buy:
                # Cheap but still near the high: say how near, do not claim the high.
                status = f"Near 52W High ({abs(pct_hi) * 100:.0f}% off)"
            elif diff_pct >= -8.0:
                status = f"Near ({abs(diff_pct):.0f}% dip)"
            else:
                status = f"Wait ({abs(diff_pct):.0f}% dip)"
    else:
        # No buy zone without a margin of safety, and no invented safe buy.
        safe_buy = np.nan
        diff_pct = np.nan
        if not np.isfinite(fair_val):
            status = "No Valuation Basis"
        elif price <= fair_val * branch["mos"]:
            # Cheap enough for a buy, but the quality tests did not pass, so no alert.
            status = "Cheap, but not Core Quality"
        else:
            status = "Tactical (no buy zone)"
    fair_gap_pct = (((fair_val - price) / price) * 100.0
                    if (np.isfinite(fair_val) and price > 0) else np.nan)

    n_scored = sum(1 for v in tests.values() if v is not None)
    low_data = n_scored < (MIN_SCORED_TESTS_FIN if f.is_financial else MIN_SCORED_TESTS)
    if low_data:
        # Too few tests is not a Core Quality result, and it gives no buy zone.
        # A high score from four easy tests must not become a buy signal.
        applicable_n = len(TEST_NAMES) - (1 if f.is_financial else 0)
        status = f"Low Data ({n_scored}/{applicable_n} tests)"
        safe_buy = np.nan
        diff_pct = np.nan
    elif branch.get("no_val_basis"):
        status = "No Valuation Basis"
    is_core = branch["is_core"] and not low_data

    return ScoreResult(
        ticker=f.ticker, as_of=f.as_of, scoring_version=SCORING_VERSION,
        is_financial=f.is_financial, val_model=branch["val_model"],
        weights=weights, tests=tests, gates=gates,
        composite=round(composite, 1), raw_composite=round(raw, 1),
        fair_value=round(float(fair_val), 2), safe_buy=safe_buy,
        diff_pct=round(diff_pct, 1), status=status,
        is_core=is_core,
        bucket="Core Quality" if is_core else "Tactical / Cyclical",
        moat_count=branch["moat_count"],
        roic_spread=round(float(branch["roic_spread"]), 1),
        fcf_conv=float(branch["fcf_conv"]) if np.isfinite(_num(branch["fcf_conv"]))
        else np.nan,
        eps_used=branch["eps_used"], norm_roe=branch["norm_roe"],
        evidence_coverage=evidence_coverage,
        evidence_adjustment=evidence_adjustment,
        pre_evidence_score=round(known_score, 1),
        fair_value_methods=branch["fv"]["rows"],
        fair_value_growth=branch["fv"]["growth"],
        fair_gap_pct=round(fair_gap_pct, 1) if np.isfinite(fair_gap_pct) else np.nan,
    )

# ==============================================================================
# 1. PAGE CONFIG & MOBILE STYLING
# ==============================================================================
LOGO_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100" height="100">'
    '<path d="M16 48 L18 10 L42 28 Z M84 48 L82 10 L58 28 Z" fill="#f4a340"/>'
    '<path d="M22 34 L23 19 L35 28 Z M78 34 L77 19 L65 28 Z" fill="#f7b5b5"/>'
    '<ellipse cx="50" cy="58" rx="38" ry="34" fill="#f4a340"/>'
    '<path d="M13 48 Q30 36 50 49 Q70 36 87 48 Q85 66 68 65 Q57 64 50 56 Q43 64 32 65 Q15 66 13 48 Z" fill="#6b2fb3"/>'
    '<ellipse cx="32" cy="52" rx="9" ry="7" fill="#fff"/><ellipse cx="68" cy="52" rx="9" ry="7" fill="#fff"/>'
    '<circle cx="33" cy="53" r="4" fill="#222"/><circle cx="67" cy="53" r="4" fill="#222"/>'
    '<path d="M45 68 L55 68 L50 74 Z" fill="#d9536f"/>'
    '<path d="M50 74 Q46 82 40 78 M50 74 Q54 82 60 78 M30 72 L6 69 M30 77 L8 82 M70 72 L94 69 M70 77 L92 82" '
    'stroke="#4a2a10" stroke-width="2" fill="none" stroke-linecap="round"/></svg>'
)

if "--scheduled" not in sys.argv:
    st.set_page_config(
        page_title="Stock Genie",
        page_icon=LOGO_SVG,
        layout="centered",
        initial_sidebar_state="collapsed",
    )

    st.markdown("""
    <style>
        .block-container { padding-top: calc(3.4rem + env(safe-area-inset-top, 0px)); padding-bottom: 2.5rem; padding-left: 0.7rem; padding-right: 0.7rem; max-width: 720px; }
        div[data-testid="stMetricValue"] { font-size: 1.25rem; }
        .stButton>button { width: 100%; border-radius: 10px; font-weight: 600; padding: 0.55rem 0.9rem; }
        div[data-testid="stDataFrame"] td, div[data-testid="stDataFrame"] th { padding: 4px 6px !important; font-size: 0.82rem !important; }
    </style>
    """, unsafe_allow_html=True)

# ==============================================================================
# 2. CONSTANTS, WEIGHTS, FINANCIAL VALUATION SPECS & CARRIER GATEWAYS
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

FINANCIAL_TICKERS = {
    "PGR", "SEIC", "ALL", "CB", "TRV", "CINF", "ACGL", "HIG", "WRB",
    "AFL", "MET", "PRU", "BLK", "TROW", "AMP", "RJF", "AJG", "MMC",
    "JPM", "BAC", "USB", "MTB", "FITB", "MKL", "BRK-B",
}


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
    if t in {"MA", "V", "AXP", "COF", "DFS", "PYPL", "FI", "FIS", "GPN", "JKHY"}:
        return "Payments & Card Networks"
    ind = (industry or "").lower()
    if any(k in ind for k in ("credit service", "payment", "transaction", "card")):
        return "Payments & Card Networks"
    if "asset" in ind or "wealth" in ind or "capital" in ind:
        return "Asset & Wealth Management"
    if "broker" in ind:
        return "Insurance Brokers"
    if "life" in ind or "health" in ind:
        return "Life & Health Insurance"
    if "bank" in ind or "custody" in ind:
        return "Banking & Custody"
    if any(k in ind for k in ("insur", "property", "casualty", "reinsur")):
        return "P&C Insurance"
    return "Diversified Financials"

def get_secret_default(key: str, fallback: str = "") -> str:
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.environ.get(key, fallback)


# ==============================================================================
# OPTIONAL TAVILY RESEARCH FALLBACK
# ==============================================================================
TAVILY_SEARCH_URL = "https://api.tavily.com/search"
TAVILY_CACHE_TTL_SECONDS = 24 * 60 * 60
# Current-figure sites only. SEC's raw .htm archives return cover-page text, not
# statement figures, so SEC is not in this list.
TAVILY_FINANCE_DOMAINS = ["stockanalysis.com", "macrotrends.net", "finance.yahoo.com"]
# A result older than this many years counts as outdated, not current.
TAVILY_MAX_AGE_YEARS = 2
TAVILY_COVER_PAGE_MARKERS = (
    "indicate by check mark if the registrant is a well-known seasoned issuer",
    "indicate by check mark whether the registrant",
    "indicate the number of shares outstanding",
    "documents incorporated by reference",
    "commission file number",
    "securities registered pursuant to section 12",
    "large accelerated filer",
    "emerging growth company",
)


def _tavily_query(ticker: str, company: str, missing: list) -> str:
    """Name the current year and TTM figures. Old filings do not match these words."""
    year = datetime.date.today().year
    focus = ", ".join(missing[:6])
    return (f"{ticker.upper()} {company} {year} latest TTM financial ratios revenue "
            f"net income {focus}")[:380]


def _tavily_years(text: str) -> set:
    return {int(y) for y in re.findall(r"\b((?:19|20)\d{2})\b", str(text or ""))}


def _tavily_hidden_reason(item: dict) -> str:
    """Say why a result can not answer the question: 'cover page', 'outdated' or ''."""
    text = " ".join(str(item.get(k) or "") for k in ("title", "content"))
    low = text.lower()
    if sum(1 for m in TAVILY_COVER_PAGE_MARKERS if m in low) >= 2:
        return "cover page"
    cutoff = datetime.date.today().year - TAVILY_MAX_AGE_YEARS
    years = _tavily_years(text) | _tavily_years(item.get("url"))
    if years and max(years) < cutoff:
        return "outdated"
    published = re.match(r"\s*((?:19|20)\d{2})", str(item.get("published_date") or ""))
    if published and int(published.group(1)) < cutoff:
        return "outdated"
    return ""


def _tavily_request(payload: dict, key: str, timeout: int = 25):
    """Post one search. Return (payload, "") or (None, error message)."""
    try:
        response = requests.post(
            TAVILY_SEARCH_URL,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json=payload, timeout=timeout,
        )
    except requests.RequestException as exc:
        return None, f"Tavily connection error: {exc}"
    if response.status_code != 200:
        detail = "Tavily request failed"
        try:
            detail = response.json().get("detail", detail)
        except Exception:
            pass
        return None, f"{detail} (HTTP {response.status_code})"
    try:
        return response.json(), ""
    except Exception as exc:
        return None, f"Tavily returned an unreadable response: {exc}"


def tavily_research_missing_data(ticker: str, company: str, missing_inputs: str,
                                 api_key: str, max_results: int = 5) -> dict:
    """Find current public sources for missing inputs; never silently writes web
    values into the scoring model. Web snippets require verification against
    filings. Outdated filings and cover-page-only text are dropped. At most two
    basic searches are made per ticker per 24h cache window.
    """
    key = (api_key or "").strip()
    if not key:
        return {"ok": False, "message": "Add a Tavily API key to enable web research.", "results": []}
    missing = [x.strip() for x in str(missing_inputs or "").split(";") if x.strip()]
    if not missing or missing == ["No key missing inputs detected"]:
        return {"ok": True, "message": "No missing inputs were listed by the scanner.", "results": []}

    # Keep the query focused to limit credit use and avoid searching for every
    # individual field. The 24-hour cache is keyed by ticker + query + domains,
    # not API key.
    limit = max(1, min(int(max_results), 5))
    query = _tavily_query(ticker, company, missing)
    cache_id = hashlib.sha256(
        f"{ticker.upper()}|{query}|{','.join(TAVILY_FINANCE_DOMAINS)}".encode()).hexdigest()[:24]
    cache_path = CACHE_DIR / f"tavily_{cache_id}.json"
    try:
        if cache_path.exists() and (time.time() - cache_path.stat().st_mtime) < TAVILY_CACHE_TTL_SECONDS:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            cached["cached"] = True
            return cached
    except Exception:
        pass

    results: list = []
    hidden = 0
    credits = 0
    # First try the current-figure sites. If they have no usable page, one more
    # basic search without the domain filter keeps small caps covered.
    for include_domains in (list(TAVILY_FINANCE_DOMAINS), []):
        payload = {"query": query, "topic": "finance", "search_depth": "basic",
                   "max_results": limit * 2 if include_domains else max(limit, 5),
                   "include_answer": False, "include_raw_content": False}
        if include_domains:
            payload["include_domains"] = include_domains
        data, error = _tavily_request(payload, key)
        if data is None:
            if results:
                break
            return {"ok": False, "message": error, "results": []}
        credits += int((data.get("usage") or {}).get("credits") or 0)
        for item in data.get("results", []):
            entry = {
                "title": str(item.get("title") or "Untitled source")[:240],
                "url": str(item.get("url") or ""),
                "content": str(item.get("content") or "")[:1800],
                "score": item.get("score"),
                "published_date": item.get("published_date"),
            }
            if _tavily_hidden_reason(entry):
                hidden += 1
                continue
            results.append(entry)
        if len(results) >= limit:
            break

    seen, unique = set(), []
    for item in results:
        url = item["url"]
        if url and url in seen:
            continue
        seen.add(url)
        unique.append(item)
    results = unique[:limit]

    if results:
        message = ("Current research results found. Verify every figure in the "
                   "latest 10-K or 10-Q before using it.")
    else:
        message = ("No current page with statement figures was found. "
                   "Open the latest 10-K on SEC EDGAR directly.")
    result = {"ok": True, "message": message, "results": results, "hidden": hidden,
              "cached": False, "credits": credits or None}
    if results:
        try:
            cache_path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
    return result


def render_tavily_research(result: dict) -> None:
    """Render research leads without presenting snippets as verified facts."""
    if not result:
        return
    if not result.get("ok"):
        st.warning(result.get("message", "Tavily research unavailable."))
        return
    st.caption(result.get("message", ""))
    if result.get("hidden"):
        st.caption(f"{result['hidden']} outdated or SEC cover-page result(s) were hidden.")
    if not result.get("results"):
        return
    if result.get("cached"):
        st.caption("Using the 24-hour cached search; no new Tavily request was made.")
    elif result.get("credits") is not None:
        st.caption(f"Tavily reported {result['credits']} credit(s) used.")
    for i, item in enumerate(result.get("results", []), 1):
        title = item.get("title") or "Source"
        url = item.get("url") or ""
        st.markdown(f"**{i}. [{title}]({url})**" if url else f"**{i}. {title}**")
        if item.get("published_date"):
            st.caption(f"Published: {item['published_date']}")
        if item.get("content"):
            st.write(item["content"])


# --- Display-only estimate: the score as if the web numbers were true --------
# Nothing here writes a web value into the score, the ranking or the alerts.
TAVILY_SCORE_FIELDS = {
    "ROE": ("roe", "pct", ("return on equity", r"\broe\b")),
    "ROA": ("roa", "pct", ("return on assets", r"\broa\b")),
    "Net income": ("net_income", "money", ("net income", "net earnings", "net profit")),
    "FCF": ("fcf", "money", ("free cash flow",)),
    "Debt": ("total_debt", "money", ("total debt",)),
    "Cash": ("total_cash", "money", ("cash and short-term investments",
                                       "cash and equivalents", "total cash")),
    "EBITDA": ("ebitda", "money", ("ebitda",)),
    "EPS growth": ("eps_growth", "pct", ("eps growth", "earnings per share growth")),
    "Revenue growth": ("rev_growth", "pct", ("revenue growth", "sales growth")),
    "Gross margin": ("gross_margin", "pct", ("gross margin",)),
    "Operating margin": ("op_margin", "pct", ("operating margin",)),
    "Payout ratio": ("payout_ratio", "pct", ("payout ratio",)),
    "200-DMA": ("dma_200", "price", (r"200[- ]day (?:moving average|sma|dma)", r"200[- ]dma")),
}
_TAVILY_NUMBER_RE = re.compile(
    r"(-)?\s*[$\u20ac\u00a3]?\s*(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)\s*"
    r"(%|thousand|million|billion|trillion|k|m|b|t)?",
    re.IGNORECASE,
)
_TAVILY_SCALES = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6,
                  "b": 1e9, "billion": 1e9, "t": 1e12, "trillion": 1e12}


def _tavily_read_number(text: str, kind: str):
    """Read one number of the given kind. None when the text is not clear enough.

    A year between the label and the value is skipped ("Gross margin (2026)"),
    and an impossible percent is refused, so a year can never become a margin.
    """
    for m in _TAVILY_NUMBER_RE.finditer(str(text or "")):
        try:
            value = float(m.group(2).replace(",", ""))
        except ValueError:
            continue
        unit = (m.group(3) or "").lower()
        if m.group(1):
            value = -value
        is_year = not m.group(1) and 1900 <= abs(value) <= 2100 and unit in ("", "k", "m", "b", "t")
        if kind == "pct":
            if is_year and unit != "%":
                continue
            pct = value / 100.0 if (unit == "%" or abs(value) > 1.5) else value
            if abs(pct) <= 5.0:
                return pct
            continue
        if kind == "money":
            scale = _TAVILY_SCALES.get(unit)
            if scale:
                return value * scale
            if abs(value) >= 1e5 and not is_year:
                return value
            continue
        if kind == "price":
            if not unit and 0.5 <= abs(value) <= 100000 and not is_year:
                return value
            continue
    return None


def _tavily_first_values(research: dict, patterns: tuple, kind: str) -> list:
    """First number after each label hit, one per result, best result first."""
    values = []
    for item in research.get("results", []):
        text = f"{item.get('title', '')}. {str(item.get('content') or '')}"
        hits = sorted((m for pat in patterns for m in re.finditer(pat, text, re.IGNORECASE)),
                      key=lambda m: m.start())
        for hit in hits:
            value = _tavily_read_number(text[hit.end():hit.end() + 90], kind)
            if value is not None:
                values.append((value, item))
                break
    return values


def _tavily_fmt(value: float, kind: str) -> str:
    if kind == "pct":
        return f"{value * 100:.2f}%"
    if kind == "price":
        return f"${value:,.2f}"
    for cut, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= cut:
            return f"${value / cut:,.2f}{suffix}"
    return f"${value:,.0f}"


def _tavily_host(url: str) -> str:
    parts = str(url or "").split("/")
    return parts[2].replace("www.", "") if len(parts) > 2 and parts[2] else str(url or "")


def tavily_estimate_score(res: dict, research: dict) -> dict:
    """Re-run the scorer with the numbers found on the web, for display only.

    The audit dict is not changed. A filled input is used only when one clear
    number follows its label on a result page.
    """
    if not res or not research or not research.get("ok") or not research.get("results"):
        return {}
    fund = res.get("_fundamentals")
    if not isinstance(fund, dict):
        return {"note": "This audit has no saved input data, so no estimate can be made. Run the audit again."}
    missing = [x.strip() for x in str(res.get("Data Quality / Missing Inputs", "")).split(";") if x.strip()]
    updates, used, wanted, conflicts = {}, [], 0, 0
    for raw in missing:
        base = raw.split(" (")[0].replace(" unavailable", "").strip()
        spec = TAVILY_SCORE_FIELDS.get(base)
        if not spec:
            continue
        wanted += 1
        field, kind, patterns = spec
        values = _tavily_first_values(research, patterns, kind)
        if not values:
            continue
        value, item = values[0]
        differs = any(abs(v - value) > abs(value) * 0.05 for v, _ in values[1:])
        conflicts += 1 if differs else 0
        updates[field] = value
        used.append({"Input": base, "Value used": _tavily_fmt(value, kind),
                     "Source": _tavily_host(item.get("url")), "Check": "differs" if differs else ""})
    if not updates:
        return {"wanted": wanted, "used": [], "note": ""}
    try:
        shadow = score_stock(Fundamentals(**{**fund, **updates}))
    except Exception as exc:
        return {"note": f"The score could not be re-run with these values: {exc}"}
    return {"score": shadow.composite, "base": _num(res.get("Composite Score"), 0.0),
            "coverage": shadow.evidence_coverage * 100.0, "used": used, "wanted": wanted,
            "total": len(missing), "conflicts": conflicts, "note": ""}


def render_tavily_estimate(est: dict) -> None:
    if not est:
        return
    if est.get("note"):
        st.caption(est["note"])
        return
    if not est.get("used"):
        st.caption("The results held no usable numbers, so there is no estimate of the score.")
        return
    delta = est["score"] - est.get("base", 0.0)
    c1, c2, c3 = st.columns(3)
    c1.metric("Score with web data", f"{est['score']}/100", f"{delta:+.1f} vs now")
    c2.metric("Data coverage", f"{est['coverage']:.0f}%")
    c3.metric("Inputs read", f"{len(est['used'])} of {est.get('total', est['wanted'])} missing")
    st.dataframe(pd.DataFrame(est["used"]), width="stretch", hide_index=True)
    st.caption("Estimate only. These web numbers are not used in the score, the ranking "
               "or the alerts. Check every value in the latest 10-K.")
    if est.get("conflicts"):
        st.caption(f"{est['conflicts']} input(s) show a different value on another page (marked 'differs').")

# SEC asks for a real contact address: set SEC_CONTACT_EMAIL in secrets or the environment.
SEC_HEADERS["User-Agent"] = f"InstitutionalStockScanner {get_secret_default('SEC_CONTACT_EMAIL', 'research@example.com')}"

# ==============================================================================
# FORWARD TRACK RECORD (the real test of the live composite score)
# ==============================================================================
SCAN_LOG = CACHE_DIR / "scan_log.csv"

def read_scan_log() -> pd.DataFrame:
    return pd.read_csv(SCAN_LOG, dtype={"Date": str}) if SCAN_LOG.exists() else pd.DataFrame()

def merge_scan_log(new: pd.DataFrame) -> None:
    """One snapshot per name, day and scoring version; the first is kept.

    The scan now runs in three parts a day, so the key must include the ticker.
    With only (day, version) the second and third parts were dropped.
    """
    old = read_scan_log()
    if not old.empty:
        seen = set(zip(old["Date"], old["Version"], old["Ticker"].astype(str).str.upper()))
        keep = [k not in seen
                for k in zip(new["Date"], new["Version"], new["Ticker"].astype(str).str.upper())]
        new = new[keep]
    merged = pd.concat([old, new], ignore_index=True)
    if {"Rank", "Composite Score", "Date"} <= set(merged.columns):
        # Rank is per slice inside each run, so a day held three rank 1 rows.
        merged = merged.sort_values(["Date", "Composite Score"], ascending=[True, False])
        merged["Rank"] = merged.groupby("Date").cumcount() + 1
    merged.to_csv(SCAN_LOG, index=False)

def log_scan(df: pd.DataFrame) -> None:
    # "Fair Value Methods" is a list of rows, not a number, so keep it out of the CSV.
    extra = [c for c in df.columns
             if ("target" in c.lower() or "fair" in c.lower())
             and c != "Fair Value Methods"]
    # Keep the two fields the buy-zone rule needs, so a saved row can be
    # re-scored and audited later without a new scan.
    extra += [c for c in ("Quality Score", "Quality Gate", "Safe Buy / Stop")
              if c in df.columns and c not in extra]
    snap = df[["Rank", "Ticker", "Composite Score", "Price", "Bucket", "Status"] + extra].copy()
    snap.insert(0, "Date", datetime.date.today().isoformat())
    snap["Version"] = SCORING_VERSION
    try:
        merge_scan_log(snap)
    except Exception as ex:
        print(f"Scan log not saved: {ex}")

SELL_LOG = CACHE_DIR / "sell_log.csv"

def read_sell_log() -> pd.DataFrame:
    return pd.read_csv(SELL_LOG, dtype={"Date": str}) if SELL_LOG.exists() else pd.DataFrame()

def merge_sell_log(new: pd.DataFrame) -> None:
    try:
        pd.concat([read_sell_log(), new]).drop_duplicates(["Date", "Ticker"]).to_csv(SELL_LOG, index=False)
    except Exception as ex:
        print(f"Sell log not saved: {ex}")

def log_sell(ticker: str, price: float, action: str) -> None:
    merge_sell_log(pd.DataFrame([{"Date": datetime.date.today().isoformat(), "Ticker": ticker,
                                  "Price": price, "Action": action}]))

def evaluate_signals(scans: pd.DataFrame, sells: pd.DataFrame) -> pd.DataFrame:
    """What happened 1, 3 and 12 months after each buy or sell signal, against SPY."""
    sig = []
    if not scans.empty:
        b = scans[scans["Status"].astype(str).str.startswith("IN BUY ZONE")
                  & (scans["Bucket"] == "Core Quality")]
        sig.append(b[["Date", "Ticker"]].assign(Signal="Buy"))
    if not sells.empty:
        sig.append(sells[["Date", "Ticker"]].assign(Signal="Sell"))
    if not sig:
        return pd.DataFrame()
    sig = pd.concat(sig).sort_values("Date")
    sig = sig[~sig.assign(M=sig["Date"].str[:7]).duplicated(["M", "Ticker", "Signal"])]  # once a month
    px = {}
    for t in set(sig["Ticker"]) | {"SPY"}:
        try:
            h = yf.Ticker(t).history(period="5y")["Close"].dropna()
            if not h.empty:
                h.index = h.index.tz_localize(None)
                px[t] = h
        except Exception:
            pass

    def fwd(t, date, days):
        h = px.get(t)
        if h is None:
            return np.nan
        a = h[h.index > pd.Timestamp(date)]
        return (a.iloc[days] / a.iloc[0] - 1) * 100 if len(a) > days else np.nan

    rows = []
    for kind, g in sig.groupby("Signal"):
        for label, days in (("1 month", 21), ("3 months", 63), ("12 months", 252)):
            x = pd.Series([fwd(t, d, days) - fwd("SPY", d, days) for t, d in zip(g["Ticker"], g["Date"])],
                          dtype=float).dropna()
            if len(x):
                rows.append({"Signal": kind, "After": label, "Count": len(x),
                             "Average vs SPY %": round(x.mean(), 1), "Beat SPY %": round((x > 0).mean() * 100)})
    return pd.DataFrame(rows)

def evaluate_scan_log(log: pd.DataFrame, min_days: int = 30) -> pd.DataFrame:
    """Return since each saved scan: top 10 vs everything scanned vs SPY."""
    cutoff = (datetime.date.today() - datetime.timedelta(days=min_days)).isoformat()
    old = log[log["Date"] <= cutoff]
    if old.empty:
        return pd.DataFrame()
    px = {}
    for t in set(old["Ticker"]) | {"SPY"}:
        try:
            h = yf.Ticker(t).history(period="5y")["Close"].dropna()
            if not h.empty:
                h.index = h.index.tz_localize(None)
                px[t] = h
        except Exception:
            pass

    def since(t, date):
        h = px.get(t)
        if h is None or h.empty:
            return np.nan
        after = h[h.index > pd.Timestamp(date)]  # first close after the scan day
        return (h.iloc[-1] / after.iloc[0] - 1) * 100 if len(after) else np.nan

    rows = []
    for (date, ver), g in old.groupby(["Date", "Version"]):
        r = pd.Series([since(t, date) for t in g.sort_values("Rank")["Ticker"]], dtype=float)
        rows.append({"Scan": date, "Version": ver, "Stocks": len(g), "Missing prices": int(r.isna().sum()),
                     "Top 10 %": round(r.head(10).mean(), 1), "All scanned %": round(r.mean(), 1),
                     "SPY %": round(since("SPY", date), 1),
                     "Top 10 minus all %": round(r.head(10).mean() - r.mean(), 1)})
    return pd.DataFrame(rows)

# ==============================================================================
# 2B. MACRO MARKET FORECASTER & BUBBLE REGIME RADAR
# ==============================================================================
_SUBUNITS = {"GBp": ("GBP", 0.01), "GBX": ("GBP", 0.01), "ZAc": ("ZAR", 0.01), "ILA": ("ILS", 0.01)}

@st.cache_data(ttl=21600, show_spinner=False)
def fx_multiplier(fin_ccy: str, px_ccy: str):
    """Multiply an amount in the reporting currency by this to get the share-price currency.
    Uses the latest Yahoo exchange rate; None if no rate can be found."""
    fb, fs = _SUBUNITS.get(fin_ccy, (fin_ccy, 1.0))
    pb, ps = _SUBUNITS.get(px_ccy, (px_ccy, 1.0))
    if fb == pb:
        return fs / ps
    for pair, inverse in ((f"{fb}{pb}=X", False), (f"{pb}{fb}=X", True)):
        try:
            c = yf.Ticker(pair).history(period="5d")["Close"].dropna()
            if len(c) and float(c.iloc[-1]) > 0:
                rate = 1.0 / float(c.iloc[-1]) if inverse else float(c.iloc[-1])
                return rate * fs / ps
        except Exception:
            pass
    return None

def current_rf_pct() -> float:
    """Latest 10Y Treasury yield (%); unavailable rather than a stale fixed proxy."""
    try:
        v = float(fetch_macro_regime().get("y10"))
        return v if 0.25 <= v <= 12.0 else np.nan
    except Exception:
        return np.nan

@st.cache_data(ttl=900, show_spinner=False)
def fetch_macro_regime() -> dict:
    # 1. US Treasury Yield Curve (10Y, 2Y, 3M)
    y10, y2, y3m, was_inv, as_of = np.nan, np.nan, np.nan, False, datetime.date.today().isoformat()
    try:
        yr = datetime.date.today().year
        for try_yr in (yr, yr - 1):
            t_url = (
                f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                f"daily-treasury-rates.csv/{try_yr}/all?type=daily_treasury_yield_curve&field_tdr_date_value={try_yr}&page&_format=csv"
            )
            tr = requests.get(t_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6)
            if tr.status_code == 200 and "10 Yr" in tr.text and "2 Yr" in tr.text:
                t_df = pd.read_csv(io.StringIO(tr.text))
                if not t_df.empty and "10 Yr" in t_df.columns and "2 Yr" in t_df.columns:
                    if "Date" in t_df.columns:
                        t_df["_dt"] = pd.to_datetime(t_df["Date"], errors="coerce")
                        t_df = t_df.dropna(subset=["_dt"]).sort_values("_dt")
                        as_of = str(t_df.iloc[-1]["Date"])
                    latest = t_df.iloc[-1]
                    y10 = float(latest["10 Yr"])
                    y2 = float(latest["2 Yr"])
                    if "3 Mo" in t_df.columns and pd.notna(latest["3 Mo"]):
                        y3m = float(latest["3 Mo"])
                    recent_6m = t_df.tail(130)
                    was_inv = bool(((recent_6m["10 Yr"] - recent_6m["2 Yr"]) < 0).any())
                    break
    except Exception:
        pass

    # 2. World Bank Nominal US GDP ($ Trillions)
    gdp_t = np.nan
    try:
        wb = requests.get(
            "https://api.worldbank.org/v2/country/USA/indicator/NY.GDP.MKTP.CD?format=json&per_page=5",
            timeout=5,
        )
        if wb.status_code == 200:
            rows = wb.json()[1]
            for r in rows:
                if r.get("value"):
                    gdp_t = round(float(r["value"]) / 1e12, 2)
                    break
    except Exception:
        pass

    # 3. Wilshire 5000 (^W5000), VIX (^VIX), HYG/IEF Credit Ratio, S&P 500 & SPY Earnings Yield
    w5000, vix_val, hyg_ief_chg, sp_price, sp_dma200, spy_pe = (np.nan, np.nan, np.nan, np.nan, np.nan, np.nan)
    try:
        w_hist = yf.Ticker("^W5000").history(period="1mo")
        if not w_hist.empty:
            w5000 = float(w_hist["Close"].dropna().iloc[-1])
    except Exception:
        pass
    try:
        v_hist = yf.Ticker("^VIX").history(period="1mo")
        if not v_hist.empty:
            vix_val = float(v_hist["Close"].dropna().iloc[-1])
    except Exception:
        pass
    try:
        hyg_h = yf.Ticker("HYG").history(period="3mo")["Close"].dropna()
        ief_h = yf.Ticker("IEF").history(period="3mo")["Close"].dropna()
        n_pair = min(len(hyg_h), len(ief_h))
        if n_pair >= 21:
            ratio = hyg_h.tail(n_pair).values / np.maximum(ief_h.tail(n_pair).values, 0.01)
            hyg_ief_chg = float(((ratio[-1] - ratio[-21]) / ratio[-21]) * 100.0)
    except Exception:
        pass
    try:
        sp_h = yf.Ticker("^GSPC").history(period="1y")["Close"].dropna()
        if not sp_h.empty:
            sp_price = float(sp_h.iloc[-1])
            sp_dma200 = float(sp_h.tail(200).mean())
    except Exception:
        pass
    try:
        spy_info = yf.Ticker("SPY").info or {}
        if spy_info.get("trailingPE") and float(spy_info["trailingPE"]) > 0:
            spy_pe = float(spy_info["trailingPE"])
    except Exception:
        pass

    mkt_cap_t = w5000 / 1000.0 if np.isfinite(w5000) else np.nan
    buffett_pct = round((mkt_cap_t / gdp_t) * 100.0, 1) if np.isfinite(mkt_cap_t) and np.isfinite(gdp_t) and gdp_t > 0 else np.nan
    spread_10_2 = round(y10 - y2, 2) if np.isfinite(y10) and np.isfinite(y2) else np.nan
    spread_10_3m = round(y10 - y3m, 2) if np.isfinite(y10) and np.isfinite(y3m) else np.nan
    spy_ey = round((1.0 / spy_pe) * 100.0, 2) if np.isfinite(spy_pe) and spy_pe > 0 else np.nan
    erp_pct = round(spy_ey - y10, 2) if np.isfinite(spy_ey) and np.isfinite(y10) else np.nan
    sp_vs_dma = round(((sp_price - sp_dma200) / sp_dma200) * 100.0, 1) if np.isfinite(sp_price) and np.isfinite(sp_dma200) and sp_dma200 > 0 else np.nan

    b_stat = ("Cheap" if buffett_pct < 85 else ("Fair" if buffett_pct < 135 else ("Stretched" if buffett_pct < 200 else "Playing w/ Fire (200%+)"))) if np.isfinite(buffett_pct) else "N/A"
    c_stat = ("Inverted" if (spread_10_2 < 0 or spread_10_3m < 0) else ("Un-Inverting Caution" if (was_inv and spread_10_2 <= 0.65) else ("Normal" if spread_10_2 >= 0.25 else "Flat"))) if np.isfinite(spread_10_2) else "N/A"
    cr_stat = ("Credit Stress" if ((np.isfinite(hyg_ief_chg) and hyg_ief_chg <= -2.0) or (np.isfinite(vix_val) and vix_val >= 28)) else ("Caution" if ((np.isfinite(hyg_ief_chg) and hyg_ief_chg <= -0.75) or (np.isfinite(vix_val) and vix_val >= 21)) else ("Calm Risk-On" if np.isfinite(hyg_ief_chg) and np.isfinite(vix_val) else "N/A")))
    e_stat = ("Negative ERP" if erp_pct < 0 else ("Tight ERP" if erp_pct < 1.2 else "Healthy ERP")) if np.isfinite(erp_pct) else "N/A"

    pts = 0
    dangers = 0
    macro_checks = [
        (np.isfinite(buffett_pct), buffett_pct < 85, buffett_pct >= 200),
        (np.isfinite(spread_10_2) and np.isfinite(spread_10_3m), spread_10_2 >= 0.25 and not was_inv, spread_10_2 < 0 or spread_10_3m < 0),
        (np.isfinite(hyg_ief_chg) and np.isfinite(vix_val), hyg_ief_chg > -0.75 and vix_val < 21, hyg_ief_chg <= -2.0 or vix_val >= 28),
        (np.isfinite(erp_pct), erp_pct >= 1.2, erp_pct < 0),
    ]
    for available, cond_b, cond_d in macro_checks:
        if not available:
            continue
        if cond_d:
            pts -= 2
            dangers += 1
        elif cond_b:
            pts += 1

    # One stretched valuation costs one point, not one point for every check.
    if np.isfinite(buffett_pct) and 135 <= buffett_pct < 200:
        pts -= 1

    available_macro_checks = sum(1 for x in macro_checks if x[0])
    if available_macro_checks < 3:
        regime, guidance = "Insufficient Macro Data", "Macro inputs are incomplete; no regime call is made. Refresh data before using this panel."
    elif dangers >= 2 or pts <= -4:
        regime, guidance = "Defensive / Bubble Alert", "Require wide Safe Buy margins, avoid chasing momentum above targets, hold cash cushion."
    elif dangers == 1 or pts <= -1:
        regime, guidance = "Late-Cycle Caution", "Favor discounted Core Quality stocks inside their Safe Buy Zone with clean volume support."
    elif pts >= 2:
        regime, guidance = "Risk-On / Favorable", "Macro tailwind supports high-ROIC compounders that pass at least 9 of the 16 tests."
    else:
        regime, guidance = "Balanced / Selective", "Stay disciplined on Safe Buy Targets and accruals quality."

    return {
        "regime": regime,
        "guidance": guidance,
        "buffett_pct": buffett_pct,
        "buffett_status": b_stat,
        "mkt_cap_t": round(mkt_cap_t, 1) if np.isfinite(mkt_cap_t) else np.nan,
        "gdp_t": gdp_t,
        "y10": round(y10, 2) if np.isfinite(y10) else np.nan,
        "y2": round(y2, 2) if np.isfinite(y2) else np.nan,
        "spread_10_2": spread_10_2,
        "spread_10_3m": spread_10_3m,
        "curve_status": c_stat,
        "vix": round(vix_val, 1),
        "hyg_ief_chg": round(hyg_ief_chg, 2),
        "credit_status": cr_stat,
        "erp_pct": erp_pct,
        "erp_status": e_stat,
        "sp_vs_dma": sp_vs_dma,
        "as_of": as_of,
    }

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

def _norm_issuer_name(raw: str) -> str:
    txt = re.sub(r"[^A-Z0-9 ]", " ", (raw or "").upper())
    txt = re.sub(r"\b(INC|INCORPORATED|CORP|CORPORATION|CO|COMPANY|LTD|LIMITED|PLC|NV|SA|SE|AG|GROUP|HOLDINGS|HOLDING|THE|OF|AND|CLASS|CL|SHS|NEW|ADR|ORD)\b", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()

@st.cache_data(ttl=86400, show_spinner=False)
def load_superinvestor_13f_overlap() -> dict:
    overlap = {}
    try:
        r_map = requests.get("https://www.sec.gov/files/company_tickers.json", headers=SEC_HEADERS, timeout=10)
        if r_map.status_code != 200:
            return None   # None means "not checked", {} means "checked, no overlap"
        norm_to_sym = {}
        for v in r_map.json().values():
            nm = _norm_issuer_name(v.get("title", ""))
            if nm and nm not in norm_to_sym:
                norm_to_sym[nm] = str(v["ticker"]).upper()

        funds = [
            ("Berkshire Hathaway", "0001067983"),
            ("Akre Capital", "0001112520"),
            ("Fundsmith LLP", "0001569205"),
            ("Baupost Group", "0001061768"),
            ("Pershing Square", "0001336528"),
            ("Dodge & Cox", "0000200217"),
        ]
        for fname, fcik in funds:
            sub = requests.get(f"https://data.sec.gov/submissions/CIK{fcik}.json", headers=SEC_HEADERS, timeout=8)
            if sub.status_code != 200:
                continue
            rec = sub.json().get("filings", {}).get("recent", {})
            forms = rec.get("form", [])
            accs = rec.get("accessionNumber", [])
            reps = rec.get("reportDate", []) or rec.get("filingDate", [])
            idx13 = next((i for i, f in enumerate(forms) if f in ("13F-HR", "13F-HR/A")), None)
            if idx13 is None or idx13 >= len(accs):
                continue
            acc_plain = accs[idx13].replace("-", "")
            cik_int = str(int(fcik))
            idx_r = requests.get(f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_plain}/index.json", headers=SEC_HEADERS, timeout=8)
            if idx_r.status_code != 200:
                continue
            items = idx_r.json().get("directory", {}).get("item", [])
            xmls = [x for x in items if str(x.get("name", "")).lower().endswith(".xml") and "primary_doc" not in str(x.get("name", "")).lower()]
            if not xmls:
                continue
            xmls.sort(key=lambda x: int(x.get("size", 0) or 0), reverse=True)
            xres = requests.get(f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_plain}/{xmls[0]['name']}", headers=SEC_HEADERS, timeout=10)
            if xres.status_code != 200:
                continue
            root = ET.fromstring(xres.content)
            seen_fund_syms = set()
            rep_dt = reps[idx13] if idx13 < len(reps) else ""
            for elem in root.iter():
                if elem.tag.lower().endswith("nameofissuer") and elem.text:
                    sym = norm_to_sym.get(_norm_issuer_name(elem.text))
                    if sym and sym not in seen_fund_syms:
                        seen_fund_syms.add(sym)
                        overlap.setdefault(sym, []).append(f"{fname} ({rep_dt[:7]})")
    except Exception:
        pass
    return overlap

EIGHT_K_ITEMS = {
    "1.03": ("Bankruptcy/Receivership", "High"),
    "3.01": ("Delisting Notice", "High"),
    "4.01": ("Auditor Change", "High"),
    "4.02": ("Restatement/Non-Reliance", "High"),
    "5.02": ("C-Suite/Exec Departure", "Medium"),
    "2.06": ("Material Impairment", "Medium"),
}

@st.cache_data(ttl=43200, show_spinner=False)
def fetch_sec_sub_8k_and_links(cik: str) -> dict:
    out = {"k10_url": "", "def14a_url": "", "flags_8k": [], "high_8k": False, "checked": False}
    if not cik:
        return out
    try:
        sub = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers=SEC_HEADERS, timeout=8)
        if sub.status_code != 200:
            return out
        rec = sub.json().get("filings", {}).get("recent", {})
        out["checked"] = True
        forms = rec.get("form", [])
        dates = rec.get("filingDate", [])
        accs = rec.get("accessionNumber", [])
        docs = rec.get("primaryDocument", [])
        items_list = rec.get("items", [])
        cik_int = str(int(cik))
        cutoff = (datetime.date.today() - datetime.timedelta(days=180)).isoformat()
        for i, f in enumerate(forms):
            acc = accs[i].replace("-", "") if i < len(accs) else ""
            doc = docs[i] if i < len(docs) else ""
            url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc}/{doc}" if (acc and doc) else ""
            if not out["k10_url"] and f in ("10-K", "20-F"):
                out["k10_url"] = url
            if not out["def14a_url"] and f == "DEF 14A":
                out["def14a_url"] = url
            if f in ("8-K", "8-K/A") and i < len(dates) and dates[i] >= cutoff and len(out["flags_8k"]) < 4:
                raw_items = [x.strip() for x in str(items_list[i] if i < len(items_list) else "").split(",") if x.strip()]
                matched = [(c, EIGHT_K_ITEMS[c]) for c in raw_items if c in EIGHT_K_ITEMS]
                if matched:
                    if any(m[1][1] == "High" for m in matched):
                        out["high_8k"] = True
                    lbl = "; ".join([f"Item {c}: {m[0]}" for c, m in matched])
                    out["flags_8k"].append(f"{dates[i]} {lbl}")
    except Exception:
        pass
    return out

@st.cache_data(ttl=43200, show_spinner=False)
def compute_piotroski_f(us_gaap: dict) -> float:
    """Real Piotroski F-Score (0-9) from two consecutive 10-K years.

    Returns NaN unless at least six of the nine signals can be evaluated, so a
    thin filer is scored on nothing rather than scored as a failure.
    """
    A = lambda tags: annual_facts(us_gaap, tags)
    ni, ta = A(["NetIncomeLoss", "ProfitLoss"]), A(["Assets"])
    years = sorted(set(ni) & set(ta))
    if len(years) < 2:
        return np.nan
    t, p = years[-1], years[-2]
    p2 = years[-3] if len(years) >= 3 else None

    cfo = A(["NetCashProvidedByUsedInOperatingActivities",
             "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"])
    ca, cl = A(["AssetsCurrent"]), A(["LiabilitiesCurrent"])
    ltd = A(["LongTermDebtNoncurrent", "LongTermDebt"])
    sh = A(["CommonStockSharesOutstanding",
            "WeightedAverageNumberOfDilutedSharesOutstanding"])
    rev = A(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
             "SalesRevenueNet"])
    gp = A(["GrossProfit"])
    cogs = A(["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"])

    def g(series, y):
        if y is None:
            return np.nan
        v = series.get(y)
        return float(v) if v is not None else np.nan

    def gm(y):
        v = g(gp, y)
        if np.isfinite(v):
            return v
        r, c = g(rev, y), g(cogs, y)
        return r - c if (np.isfinite(r) and np.isfinite(c)) else np.nan

    signals, evaluated = [], 0

    def check(cond):
        nonlocal evaluated
        if cond is None:
            return
        evaluated += 1
        signals.append(1 if cond else 0)

    def safe(fn):
        try:
            v = fn()
            return v if np.isfinite(v) else None
        except Exception:
            return None

    roa_t = safe(lambda: g(ni, t) / g(ta, p))
    roa_p = safe(lambda: g(ni, p) / g(ta, p2))
    check(None if roa_t is None else roa_t > 0)                    # 1 ROA > 0
    cfo_t = safe(lambda: g(cfo, t))
    check(None if cfo_t is None else cfo_t > 0)                    # 2 CFO > 0
    check(None if (roa_t is None or roa_p is None) else roa_t > roa_p)   # 3 ΔROA
    ni_t = safe(lambda: g(ni, t))
    check(None if (cfo_t is None or ni_t is None) else cfo_t > ni_t)     # 4 accruals
    lev_t = safe(lambda: g(ltd, t) / g(ta, t))
    lev_p = safe(lambda: g(ltd, p) / g(ta, p))
    check(None if (lev_t is None or lev_p is None) else lev_t < lev_p)   # 5 Δleverage
    cr_t = safe(lambda: g(ca, t) / g(cl, t))
    cr_p = safe(lambda: g(ca, p) / g(cl, p))
    check(None if (cr_t is None or cr_p is None) else cr_t > cr_p)       # 6 Δcurrent ratio
    s_t, s_p = safe(lambda: g(sh, t)), safe(lambda: g(sh, p))
    check(None if (s_t is None or s_p is None) else s_t <= s_p * 1.001)  # 7 no issuance
    gm_t, gm_p = safe(lambda: gm(t)), safe(lambda: gm(p))
    check(None if (gm_t is None or gm_p is None) else gm_t > gm_p)       # 8 Δgross margin
    to_t = safe(lambda: g(rev, t) / g(ta, p))
    to_p = safe(lambda: g(rev, p) / g(ta, p2))
    check(None if (to_t is None or to_p is None) else to_t > to_p)       # 9 Δasset turnover

    if evaluated < 6:
        return np.nan
    return float(sum(signals))


def fetch_sec_xbrl_metrics(ticker: str, cik: str, mkt_cap: float = np.nan) -> dict:
    out = {
        "sec_margin_std": np.nan,
        "sec_sbc_ocf": np.nan,
        "sec_dilution_cagr": np.nan,
        "rev_cagr_3y": np.nan,   # fraction per year, from annual filings
        "altman_z": np.nan,
        "roiic_pct": np.nan,
        "gp_assets_pct": np.nan,
        "owner_eps": np.nan,
        "interest_cov": np.nan,
        "asset_growth_pct": np.nan,
        "ar_growth_pct": np.nan,
        "accruals_pct": np.nan,
        "sec_net_debt": np.nan,
        "sec_ebit": np.nan,
        "q10_warning": "Clean",
        "q10_summary": "Normal 10-Q trend",
        "sec_ok": False,
        # --- v15 factor inputs ---
        "roic_pct": np.nan,
        "f_score": np.nan,
        "cfo": np.nan,
        "total_assets": np.nan,
        "accruals_ratio": np.nan,
        "beneish_m": np.nan,
        "ohlson_o": np.nan,
        "shareholder_yield_pct": np.nan,
    }
    if not cik:
        return out
    try:
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
        r = sec_get(url, cache_name=f"facts_{cik}.json", timeout=15)
        if r is None or r.status_code != 200:
            return out
        us_gaap = r.json().get("facts", {}).get("us-gaap", {})
        out["sec_ok"] = True

        def latest_annual_series(tags, n=5):
            return list(annual_facts(us_gaap, tags).values())[-n:]

        rev_all = annual_facts(us_gaap, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"])
        out["rev_cagr_3y"] = _revenue_cagr(rev_all, 3)
        # Pair revenue and operating income by fiscal year end. Comparing list
        # lengths pairs different years when one tag skips a year.
        op_map = annual_facts(us_gaap, ["OperatingIncomeLoss"])
        shared = [e for e in sorted(rev_all) if e in op_map and rev_all[e] > 0][-5:]
        if len(shared) >= 3:
            margins = [op_map[e] / rev_all[e] for e in shared]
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

        assets_s = latest_annual_series(["Assets"], 3)
        curr_a = latest_annual_series(["AssetsCurrent"], 1)
        curr_l = latest_annual_series(["LiabilitiesCurrent"], 1)
        re_earn = latest_annual_series(["RetainedEarningsAccumulatedDeficit"], 1)
        ebit_s = latest_annual_series(["OperatingIncomeLoss"], 3)
        pretax_s = latest_annual_series([
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
        ], 3)
        eq_s = latest_annual_series([
            "StockholdersEquity",
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        ], 3)
        liab = latest_annual_series(["Liabilities"], 1)
        # Altman's fifth term needs sales. This name was used below but never set,
        # which raised a NameError that the function's try swallowed: Altman Z,
        # Ohlson O, gross profit/assets, interest cover, asset growth and accruals
        # all came back empty on every company.
        revs = latest_annual_series(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                                     "SalesRevenueNet"], 1)
        if not liab and assets_s and eq_s:
            # Filers that never tag total Liabilities: derive it from the balance sheet.
            liab = [assets_s[-1] - eq_s[-1]]

        # Altman X3 wants EBIT. When OperatingIncomeLoss is absent, rebuild it from
        # pretax income plus interest expense rather than dropping the whole score.
        z_ebit = ebit_s[-1] if ebit_s else np.nan
        if not np.isfinite(z_ebit) and pretax_s:
            int_add = latest_annual_series(
                ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt"], 1)
            z_ebit = pretax_s[-1] + (int_add[-1] if int_add else 0.0)

        if assets_s and assets_s[-1] > 0 and curr_a and curr_l and re_earn and liab and liab[-1] > 0 and eq_s and revs and np.isfinite(z_ebit):
            ta = assets_s[-1]
            wc = curr_a[-1] - curr_l[-1]
            # Altman X4 is market value of equity over total liabilities. Passing
            # book equity here understated Z badly enough to trip the Z<1.8 gate,
            # so use market cap when the caller has it.
            x4 = (mkt_cap / liab[-1]) if (np.isfinite(mkt_cap) and mkt_cap > 0) else (eq_s[-1] / liab[-1])
            z = (
                1.2 * (wc / ta)
                + 1.4 * (re_earn[-1] / ta)
                + 3.3 * (z_ebit / ta)
                + 0.6 * x4
                + 1.0 * (revs[-1] / ta)
            )
            out["altman_z"] = round(float(z), 2)

        # Ohlson O: bankruptcy risk from the 1980 model. Lower is safer.
        # Probability of distress = 1 / (1 + e^-O); the error-minimising cutoff
        # is 0.038, which is about O = -3.2.
        ni2 = latest_annual_series(["NetIncomeLoss", "ProfitLoss"], 2)
        if (assets_s and assets_s[-1] > 0 and liab and liab[-1] > 0 and curr_a and curr_l
                and ni2 and ocf):
            ta = assets_s[-1]
            wc = curr_a[-1] - curr_l[-1]
            # Ohlson's size term uses total assets in millions. With plain dollars
            # the whole score sat 5.6 points too low, so the -3.2 cutoff never fired.
            o = (-1.32 - 0.407 * float(np.log(ta / 1e6)) + 6.03 * (liab[-1] / ta)
                 - 1.43 * (wc / ta)
                 + (0.0757 * (curr_l[-1] / curr_a[-1]) if curr_a[-1] > 0 else 0.0)
                 - 1.72 * (1.0 if liab[-1] > ta else 0.0)
                 - 2.37 * (ni2[-1] / ta)
                 - 1.83 * (ocf[-1] / liab[-1])
                 + 0.285 * (1.0 if (ni2[-1] < 0 and len(ni2) >= 2 and ni2[-2] < 0) else 0.0))
            if len(ni2) >= 2:
                denom = abs(ni2[-1]) + abs(ni2[-2])
                if denom > 0:
                    o -= 0.521 * ((ni2[-1] - ni2[-2]) / denom)
            out["ohlson_o"] = round(float(o), 2)

        if np.isfinite(z_ebit):
            out["sec_ebit"] = float(z_ebit)

        gp_s = latest_annual_series(["GrossProfit"], 1)
        if not gp_s:
            _rev1 = latest_annual_series(
                ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"], 1)
            _cogs = latest_annual_series(
                ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"], 1)
            if _rev1 and _cogs:
                gp_s = [_rev1[-1] - _cogs[-1]]
        if gp_s and assets_s and assets_s[-1] > 0:
            out["gp_assets_pct"] = round((gp_s[-1] / assets_s[-1]) * 100.0, 1)

        int_s = latest_annual_series(["InterestExpense", "InterestExpenseDebt"], 1)
        if np.isfinite(z_ebit) and z_ebit > 0 and int_s and int_s[-1] > 0:
            out["interest_cov"] = round(min(abs(z_ebit) / int_s[-1], 99.0), 1)

        if len(assets_s) >= 2 and assets_s[-2] > 0:
            out["asset_growth_pct"] = round(((assets_s[-1] - assets_s[-2]) / assets_s[-2]) * 100.0, 1)

        ar_s = latest_annual_series(["AccountsReceivableNetCurrent", "ReceivablesNetCurrent"], 2)
        if len(ar_s) >= 2 and ar_s[-2] > 0:
            out["ar_growth_pct"] = round(((ar_s[-1] - ar_s[-2]) / ar_s[-2]) * 100.0, 1)

        ni_s = latest_annual_series(["NetIncomeLoss", "ProfitLoss"], 1)
        if ni_s and ocf and assets_s and assets_s[-1] > 0:
            out["accruals_pct"] = round(((ni_s[-1] - ocf[-1]) / assets_s[-1]) * 100.0, 1)

        da_s = latest_annual_series(["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"], 1)
        capex_s = latest_annual_series(["PaymentsToAcquirePropertyPlantAndEquipment"], 1)
        if ni_s and shares and shares[-1] > 0:
            da_v = da_s[-1] if da_s else 0.0
            maint_capex = abs(capex_s[-1]) * 0.72 if capex_s else 0.0
            out["owner_eps"] = round((ni_s[-1] + da_v - maint_capex) / shares[-1], 2)

        debt_s = latest_annual_series(["LongTermDebtNoncurrent", "LongTermDebt", "DebtAndCapitalLeaseObligations"], 3)
        cash_s = latest_annual_series(["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsAndShortTermInvestments"], 3)
        if debt_s or cash_s:
            d_latest = debt_s[-1] if debt_s else 0.0
            c_latest = cash_s[-1] if cash_s else 0.0
            out["sec_net_debt"] = float(d_latest - c_latest)

        # Shareholder yield: dividends plus buybacks over market cap.
        bb_s = latest_annual_series(["PaymentsForRepurchaseOfCommonStock"], 1)
        dv_s = latest_annual_series(["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"], 1)
        if np.isfinite(mkt_cap) and mkt_cap > 0 and (bb_s or dv_s):
            paid = (abs(bb_s[-1]) if bb_s else 0.0) + (abs(dv_s[-1]) if dv_s else 0.0)
            out["shareholder_yield_pct"] = round(paid / mkt_cap * 100.0, 2)

        if len(ebit_s) >= 2 and len(eq_s) >= 2:
            d_early = debt_s[0] if len(debt_s) >= 2 else 0.0
            d_late = debt_s[-1] if debt_s else 0.0
            c_early = cash_s[0] if len(cash_s) >= 2 else 0.0
            c_late = cash_s[-1] if cash_s else 0.0
            ic_early = max(eq_s[0] + d_early - c_early, 1.0)
            ic_late = max(eq_s[-1] + d_late - c_late, 1.0)
            ic_delta = ic_late - ic_early
            if ic_delta > max(abs(ic_early) * 0.03, 1e6):
                nopat_delta = (ebit_s[-1] - ebit_s[0]) * 0.79
                out["roiic_pct"] = round(float(np.clip((nopat_delta / ic_delta) * 100.0, -25.0, 75.0)), 1)

        # --- v15: NOPAT / invested capital, accruals ratio, Piotroski F ---
        if assets_s and assets_s[-1] > 0:
            out["total_assets"] = float(assets_s[-1])
        if ocf:
            out["cfo"] = float(ocf[-1])
        ni_latest = ni_s[-1] if ni_s else np.nan
        if np.isfinite(ni_latest) and ocf and assets_s and len(assets_s) >= 2 and assets_s[-2] > 0:
            avg_ta = (assets_s[-1] + assets_s[-2]) / 2.0
            out["accruals_ratio"] = round((ni_latest - ocf[-1]) / avg_ta, 4)

        tax_s = latest_annual_series(["IncomeTaxExpenseBenefit", "IncomeTaxExpenseBenefitContinuingOperations"], 1)
        tax_rate = 0.21
        if tax_s and pretax_s and pretax_s[-1] > 0:
            tax_rate = float(np.clip(tax_s[-1] / pretax_s[-1], 0.0, 0.35))
        if np.isfinite(z_ebit) and eq_s:
            d_late = debt_s[-1] if debt_s else 0.0
            c_late = cash_s[-1] if cash_s else 0.0
            invested = eq_s[-1] + d_late - c_late
            if invested > 0:
                eval_tax = tax_rate if z_ebit > 0 else 0.0
                nopat = z_ebit * (1.0 - eval_tax)
                out["roic_pct"] = round(float(np.clip(nopat / invested, -1.0, 2.0)) * 100.0, 1)

        try:
            out["f_score"] = compute_piotroski_f(us_gaap)
        except Exception:
            out["f_score"] = np.nan

        try:
            out["beneish_m"] = float(calculate_beneish_m_score(us_gaap)["score"])
        except Exception:
            out["beneish_m"] = np.nan

        # Quarterly 10-Q early warning trend (margin delta & AR creep vs revenue)
        def quarter_map(tags):
            """end date -> value for single-quarter figures from 10-Qs."""
            for tag in tags:
                vals = us_gaap.get(tag, {}).get("units", {}).get("USD", [])
                q_map = {}
                for x in vals:
                    if x.get("form") == "10-Q" and x.get("end") and x.get("start") and "val" in x:
                        try:
                            dur = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                        except Exception:
                            continue
                        if 60 <= dur <= 115:
                            q_map[x["end"]] = float(x["val"])
                if len(q_map) >= 2:
                    return q_map
            return {}

        def year_earlier(q_map):
            """(latest quarter end, the end of the same quarter a year before) or None."""
            if not q_map:
                return None
            last = max(q_map)
            for k in sorted(q_map, reverse=True):
                gap = (pd.Timestamp(last) - pd.Timestamp(k)).days
                if 350 <= gap <= 380:
                    return last, k
            return None

        q_rev = quarter_map(["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"])
        q_op = quarter_map(["OperatingIncomeLoss"])
        pair = year_earlier(q_rev)  # same quarter last year, so seasonality cancels out
        if pair and q_rev[pair[0]] > 0 and q_rev[pair[1]] > 0:
            now_e, then_e = pair
            rev_yoy_pct = (q_rev[now_e] / q_rev[then_e] - 1.0) * 100.0
            bps_delta = 0
            if now_e in q_op and then_e in q_op:
                bps_delta = int(round(((q_op[now_e] / q_rev[now_e]) - (q_op[then_e] / q_rev[then_e])) * 10000))
            if bps_delta <= -350:
                out["q10_warning"] = "Early Warning"
            elif bps_delta <= -150:
                out["q10_warning"] = "Watch"
            out["q10_summary"] = f"10-Q OpM {bps_delta:+d} bps YoY · Rev {rev_yoy_pct:+.1f}% YoY ({now_e})"
    except Exception:
        pass
    return out

GLOBAL_ADR_META = {
    "TSM": {"Company": "Taiwan Semiconductor", "Sector": "Technology", "Industry": "Semiconductors", "Country": "Taiwan"},
    "ASML": {"Company": "ASML Holding", "Sector": "Technology", "Industry": "Semiconductor Equipment", "Country": "Netherlands"},
    "NVO": {"Company": "Novo Nordisk", "Sector": "Healthcare", "Industry": "Biotechnology", "Country": "Denmark"},
    "SAP": {"Company": "SAP SE", "Sector": "Technology", "Industry": "Software—Application", "Country": "Germany"},
    "AZN": {"Company": "AstraZeneca PLC", "Sector": "Healthcare", "Industry": "Pharmaceuticals", "Country": "United Kingdom"},
    "RELX": {"Company": "RELX PLC", "Sector": "Consumer & Media", "Industry": "Publishing", "Country": "United Kingdom"},
    "BTI": {"Company": "British American Tobacco", "Sector": "Consumer Defensive", "Industry": "Tobacco", "Country": "United Kingdom"},
    "SNY": {"Company": "Sanofi", "Sector": "Healthcare", "Industry": "Pharmaceuticals", "Country": "France"},
    "RIO": {"Company": "Rio Tinto Group", "Sector": "Basic Materials", "Industry": "Metals & Mining", "Country": "United Kingdom"},
    "DEO": {"Company": "Diageo plc", "Sector": "Consumer Defensive", "Industry": "Beverages", "Country": "United Kingdom"},
    "UL": {"Company": "Unilever PLC", "Sector": "Consumer Defensive", "Industry": "Household Products", "Country": "United Kingdom"},
    "TM": {"Company": "Toyota Motor Corp", "Sector": "Consumer Cyclical", "Industry": "Auto Manufacturers", "Country": "Japan"},
    "HDB": {"Company": "HDFC Bank Limited", "Sector": "Financial Services", "Industry": "Banks—Foreign", "Country": "India"},
    "SHOP": {"Company": "Shopify Inc.", "Sector": "Technology", "Industry": "Software", "Country": "Canada"},
    "SPOT": {"Company": "Spotify Technology", "Sector": "Communication", "Industry": "Entertainment", "Country": "Sweden"},
}

def _sp500_list(meta_map: dict) -> list[str]:
    """Every name in the S&P 500, with its sector, from the live page.

    The saved list is the fallback: it has no sector, but it still lets a scan
    run when the page is down.
    """
    names: list[str] = []
    try:
        # Wikipedia answers 403 to the default Python header, so send a browser
        # one. Without it the page read fails and the scan drops to 13 names.
        import requests as _rq
        html = _rq.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                       headers={"User-Agent": "Mozilla/5.0 (stock-scanner research)"},
                       timeout=45).text
        t = pd.read_html(io.StringIO(html))[0]
        for _, r in t.iterrows():
            sym = str(r.get("Symbol", "")).replace(".", "-").strip().upper()
            comp = str(r.get("Security", "")).strip()
            sec = str(r.get("GICS Sector", "Other")).strip()
            ind = str(r.get("GICS Sub-Industry", "General")).strip()
            if not sym or is_partnership_entity(comp, ind) or sym in names:
                continue
            names.append(sym)
            meta_map.setdefault(sym, {"Company": comp, "Sector": sec,
                                      "Industry": ind, "Country": "United States"})
    except Exception:
        pass
    if len(names) < 480:
        try:
            d = pd.read_csv(Path(__file__).with_name("sp500_membership.csv"),
                            dtype=str).fillna("")
            for t in d[d["end_date"] == "9999-12-31"]["ticker"].str.upper():
                t = str(t).replace(".", "-").strip()
                if t and t not in names:
                    names.append(t)
        except Exception:
            pass
    # The mid-cap and small-cap lists widen the scan. Those names are not in the
    # S&P 500, and several tests work better on them, so leaving them out loses
    # real chances. Both files are rebuilt by tools/fetch_midcap.py and
    # tools/fetch_sp600.py.
    for probe, tag in (("data/sp400_membership.csv", "Mid-cap 400"),
                       ("data/sp600_membership.csv", "Small-cap 600")):
        path = Path(__file__).with_name(probe) if "/" not in probe else Path(__file__).parent / probe
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path, dtype=str).fillna("")
            live = d[d["end_date"] == "9999-12-31"]
            for _, r in live.iterrows():
                t = str(r.get("ticker", "")).upper().replace(".", "-").strip()
                if not t or t in names:
                    continue
                if is_partnership_entity(str(r.get("name", "")), ""):
                    continue
                names.append(t)
                sector = str(r.get("sector", "")).strip() or "Other"
                meta_map.setdefault(t, {"Company": str(r.get("name", t)), "Sector": sector,
                                        "Industry": str(r.get("industry", "")).strip() or tag,
                                        "Country": "United States"})
        except Exception:
            pass
    return names


@st.cache_data(ttl=3600, show_spinner=False)
def discover_market_candidates(max_candidates: int = 150) -> tuple[list, dict]:
    meta_map = {k: dict(v) for k, v in GLOBAL_ADR_META.items()}
    if FINVIZ_AVAILABLE:
        try:
            filters_dict = {
                "Market Cap.": "+Small (over $300mln)",
                "Return on Equity": "Over +15%",
                "Debt/Equity": "Under 0.6",
                "Price/Free Cash Flow": "Under 30",
            }
            fin_filters_dict = {
                "Sector": "Financial",
                "Market Cap.": "+Mid (over $2bln)",
                "Return on Equity": "Over +10%",
                "P/E": "Under 22",
                "P/B": "Under 6",
            }
            intl_filters_dict = {
                "Country": "Foreign (ex-USA)",
                "Market Cap.": "+Mid (over $2bln)",
                "Return on Equity": "Over +10%",
                "Debt/Equity": "Under 0.8",
            }
            seen = ["PGR", "SEIC", "ALL"] + list(GLOBAL_ADR_META.keys())
            for cfg in [filters_dict, fin_filters_dict, intl_filters_dict]:
                for sort_col in ["Return on Equity", "Market Cap."]:
                    foverview = Overview()
                    foverview.set_filter(filters_dict=cfg)
                    df_fv = foverview.screener_view(order=sort_col, ascend=False)
                    if df_fv is not None and not df_fv.empty and "Ticker" in df_fv.columns:
                        for _, r in df_fv.iterrows():
                            t = str(r.get("Ticker", "")).strip().upper()
                            comp = str(r.get("Company", "")).strip()
                            sec = str(r.get("Sector", "")).strip()
                            ind = str(r.get("Industry", "")).strip()
                            cntry = str(r.get("Country", "")).strip() or "United States"
                            if not t or is_partnership_entity(comp, ind):
                                continue
                            if t not in meta_map:
                                meta_map[t] = {"Company": comp, "Sector": sec, "Industry": ind, "Country": cntry}
                            if t not in seen:
                                seen.append(t)
            if seen:
                # Add the index, so the scan always covers the S&P 500 and not
                # only the names the screener happened to return first.
                for sym in _sp500_list(meta_map):
                    if sym not in seen:
                        seen.append(sym)
                return seen[:max_candidates], meta_map
        except Exception:
            pass

    clean = ["SEIC", "PGR", "ALL"] + list(GLOBAL_ADR_META.keys())
    for sym in _sp500_list(meta_map):
        if sym not in clean:
            clean.append(sym)
    if len(clean) > 20:
        return clean[:max_candidates], meta_map
    fallback = ["SEIC", "TEL", "JKHY", "STRL", "PGR", "ALL", "NYT", "FIX", "CINF", "AOS", "MU", "LLY", "MLI"] + list(GLOBAL_ADR_META.keys())
    return fallback, meta_map

# ==============================================================================
# 3.9 QUANTITATIVE INSTITUTIONAL EDGE & FORENSIC MODELS
# ==============================================================================
def calculate_beneish_m_score(gaap: dict) -> dict:
    """All eight Beneish inputs from two years of 10-K data, or N/A. No assumed values."""
    na = {"score": np.nan, "flag": "N/A", "rating": "Not enough filed data", "summary": "Not scored."}
    def get(*t): return annual_facts(gaap, list(t))

    def gross_profit():
        gp = get("GrossProfit")
        if gp:
            return gp
        rev = get("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet")
        cogs = get("CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold")
        return {e: rev[e] - cogs[e] for e in rev if e in cogs}

    def total_liabilities():
        liab = get("Liabilities")
        if liab:
            return liab
        ta_s = get("Assets")
        eq_s = get("StockholdersEquity",
                   "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest")
        return {e: ta_s[e] - eq_s[e] for e in ta_s if e in eq_s}

    def long_term_debt():
        ltd = get("LongTermDebtNoncurrent", "LongTermDebt")
        liab_all, cl_all = total_liabilities(), get("LiabilitiesCurrent")
        for e in cl_all:                      # filers that stop tagging LT debt
            if e not in ltd and e in liab_all:
                ltd[e] = liab_all[e] - cl_all[e]
        return ltd

    def sga():
        out_s = get("SellingGeneralAndAdministrativeExpense")
        if out_s:
            return out_s
        sell = get("SellingAndMarketingExpense")
        ga = get("GeneralAndAdministrativeExpense")
        return {e: sell[e] + ga[e] for e in sell if e in ga}

    rows = [get("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
            get("AccountsReceivableNetCurrent", "ReceivablesNetCurrent"), gross_profit(),
            get("AssetsCurrent"), get("PropertyPlantAndEquipmentNet"), get("Assets"),
            get("DepreciationDepletionAndAmortization", "DepreciationAndAmortization", "Depreciation",
                "DepreciationAmortizationAndAccretionNet", "DepreciationAmortizationAndOther"),
            sga(), get("LiabilitiesCurrent"),
            long_term_debt(), get("NetIncomeLoss", "ProfitLoss"),
            get("NetCashProvidedByUsedInOperatingActivities")]
    ends = list(rows[5])[-2:]
    try:
        (r0, ar0, g0, ca0, p0, a0, d0, sg0, cl0, lt0, _, _), (r1, ar1, g1, ca1, p1, a1, d1, sg1, cl1, lt1, ni, cfo) = \
            [[row.get(e, np.nan) for row in rows] for e in ends]
        m = (-4.84 + 0.920 * ((ar1 / r1) / (ar0 / r0)) + 0.528 * ((g0 / r0) / (g1 / r1))
             + 0.404 * ((1 - (ca1 + p1) / a1) / (1 - (ca0 + p0) / a0)) + 0.892 * (r1 / r0)
             + 0.115 * ((d0 / (d0 + p0)) / (d1 / (d1 + p1))) - 0.172 * ((sg1 / r1) / (sg0 / r0))
             + 4.679 * ((ni - cfo) / a1) - 0.327 * (((cl1 + lt1) / a1) / ((cl0 + lt0) / a0)))
    except (ValueError, ZeroDivisionError):
        return na
    if not np.isfinite(m):
        return na
    flag = "Red Flag" if m > -1.78 else ("Watch" if m > -2.22 else "Clean")
    return {"score": round(float(m), 2), "flag": flag, "rating": flag,
            "summary": "Statistical screen from filed data; not proof of manipulation."}

def calculate_dupont_decomposition(roe: float, roa: float, de_ratio: float, op_margins: float) -> dict:
    de_safe = float(de_ratio) if (de_ratio is not None and np.isfinite(de_ratio) and de_ratio >= 0) else 0.35
    roe_safe = float(roe) if (roe is not None and np.isfinite(roe)) else 0.0
    roa_safe = float(roa) if (roa is not None and np.isfinite(roa)) else (roe_safe * 0.6)
    op_safe = float(op_margins) if (op_margins is not None and np.isfinite(op_margins)) else 0.0
    eq_mult = round(float(max(1.1, 1.0 + de_safe * 1.35)), 2)
    roa_val = (roe_safe / eq_mult) if eq_mult > 0 else roa_safe
    net_margin_val = (op_safe * 0.78) if op_safe > 0 else (roa_val / 0.5)
    net_margin_pct = round(net_margin_val * 100.0, 1)
    asset_turn = round(float(max(0.1, roa_val / net_margin_val) if net_margin_val > 0.005 else 0.4), 2)
    calc_roe_pct = round(net_margin_pct * asset_turn * eq_mult, 1)
    is_leverage_heavy = eq_mult >= 4.5 and net_margin_pct < 8.0
    if is_leverage_heavy:
        driver = "High Financial Leverage"
        summary = f"ROE is elevated primarily by debt leverage ({eq_mult:.1f}x multiplier) rather than high operating margin."
    elif net_margin_pct >= 18.0:
        driver = "High Profit Margin"
        summary = f"Strong pricing power and wide operating moats drive {net_margin_pct:.1f}% net profit margin."
    elif asset_turn >= 1.1:
        driver = "High Asset Velocity"
        summary = f"Fast capital velocity ({asset_turn:.2f}x asset turnover) efficiently compounds equity."
    else:
        driver = "Balanced Core"
        summary = f"Balanced DuPont architecture across profit margin ({net_margin_pct:.1f}%) and asset velocity."
    return {"net_margin_pct": net_margin_pct, "asset_turnover": asset_turn, "equity_multiplier": eq_mult, "calc_roe_pct": calc_roe_pct, "driver": driver, "is_leverage_heavy": is_leverage_heavy, "summary": summary}

def calculate_shareholder_yield(div_yield: float, dilution_cagr: float, net_debt: float, fcf_conv: float) -> dict:
    div_known = np.isfinite(_num(div_yield))
    div_pct = round(float(div_yield), 2) if div_known else 0.0
    bb_pct = round(float(max(0.0, -dilution_cagr if pd.notna(dilution_cagr) and dilution_cagr < 0 else 0.0)), 2)
    # No filing input gives a debt-paydown yield, so none is counted. The old
    # flat 0.8/0.4 values were a guess and changed the total and the rating.
    debt_paydown_pct = 0.0
    total_yield = round(div_pct + bb_pct + debt_paydown_pct, 2)
    if total_yield >= 8.0:
        rating = "Elite (>8%)"
    elif total_yield >= 5.0:
        rating = "Strong (5–8%)"
    elif total_yield >= 2.0:
        rating = "Moderate (2–5%)"
    else:
        rating = "Low (<2%)"
    div_txt = f"{div_pct:.1f}%" if div_known else "N/A"
    summary = f"Div {div_txt} + Buybacks {bb_pct:.1f}% = {total_yield:.1f}% Total Yield (debt paydown not counted)."
    return {"div_yield": div_pct, "buyback_yield": bb_pct, "debt_paydown": debt_paydown_pct, "total_yield": total_yield, "rating": rating, "summary": summary}

def calculate_valuation_percentile(tk, gaap: dict, price: float) -> dict:
    """Today's P/E ranked against 5 years of month-end P/E, using only EPS filed by each month."""
    out = {"current_multiple": np.nan, "multiple_type": "P/E", "low_5y": np.nan, "high_5y": np.nan,
           "percentile": np.nan, "rating": "N/A", "summary": "Not enough history."}
    try:
        h = tk.history(period="5y", interval="1mo", auto_adjust=False)
        if h.empty:
            return out
        px = h["Close"].dropna()   # split-only adjusted; matches as-filed EPS
        px.index = px.index.tz_localize(None)
        splits = tk.splits.copy()
        if len(splits):
            splits.index = splits.index.tz_localize(None)
        units = gaap.get("EarningsPerShareDiluted", {}).get("units", {}).get("USD/shares", [])
        eps = sorted((x["filed"], x["end"], x["val"]) for x in units
                     if x.get("form", "").startswith("10-K") and x.get("start")
                     and 330 <= (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days <= 400)
        def eps_at(date):
            known = [e for e in eps if pd.Timestamp(e[0]) <= date]
            if not known:
                return np.nan
            filed, _, val = max(known, key=lambda e: (e[1], e[0]))
            factor = splits[splits.index > pd.Timestamp(filed)].prod() if len(splits) else 1.0
            return val / factor
        pe = pd.Series([p / v if (v := eps_at(d + pd.offsets.MonthEnd(0))) > 0 else np.nan
                        for d, p in px.items()]).dropna()
        now = eps_at(pd.Timestamp.today())
        if len(pe) < 36 or not now > 0:
            return out
        cur = price / now
        pct = int(round((pe <= cur).mean() * 100))
        out.update(current_multiple=round(cur, 1), low_5y=round(pe.min(), 1), high_5y=round(pe.max(), 1),
                   percentile=pct, rating="Cheap vs own history" if pct <= 30 else ("Mid range" if pct <= 70 else "Expensive vs own history"),
                   summary=f"Annual-EPS P/E is above {pct}% of {len(pe)} monthly readings.")
    except Exception:
        pass
    return out

def calculate_csuite_cluster(itx) -> dict:
    """Distinct senior officers with open-market purchases dated in the last 90 days."""
    if itx is None or itx.empty or not {"Text", "Position", "Insider", "Start Date"} <= set(itx.columns):
        return {"cluster_count": 0, "has_csuite": False, "conviction": "No data", "summary": "Insider data unavailable."}
    recent = pd.to_datetime(itx["Start Date"], errors="coerce") >= pd.Timestamp.today() - pd.Timedelta(days=90)
    buy = itx["Text"].astype(str).str.contains("purchase", case=False)
    senior = itx["Position"].astype(str).str.contains("chief|CEO|CFO|COO|president", case=False)
    n = int(itx[recent & buy & senior]["Insider"].nunique())
    return {"cluster_count": n, "has_csuite": n >= 2,
            "conviction": "Cluster" if n >= 2 else ("Single buyer" if n else "None"),
            "summary": f"{n} senior officer(s) reported purchases in the last 90 days (Yahoo data)."}

def calculate_sloan_accruals(accruals_pct: float, fcf_conv: float, roa: float) -> dict:
    # No data must not read as a healthy profile.
    if pd.isna(accruals_pct) and pd.isna(fcf_conv):
        return {"sloan_ratio": np.nan, "rating": "N/A", "flag": "N/A",
                "summary": "Not enough filed data to judge accruals."}
    if pd.notna(accruals_pct):
        sloan_ratio = round(float(accruals_pct), 1)
    else:
        roa_base = (roa * 100.0) if pd.notna(roa) and roa > 0 else 7.0
        est_acc = (1.0 - fcf_conv) * roa_base
        sloan_ratio = round(float(np.clip(est_acc, -25.0, 25.0)), 1)
    if sloan_ratio > 10.0:
        rating = "Aggressive Accruals (> +10%)"
        flag = "Red Flag"
        summary = f"Accruals outpace cash generation (+{sloan_ratio}%). High earnings distortion and reversal risk."
    elif sloan_ratio < -10.0:
        rating = "Clean / Cash Rich (< -10%)"
        flag = "Clean"
        summary = f"Negative accruals ({sloan_ratio}%) indicate superior cash flow conversion where cash exceeds reported earnings."
    else:
        rating = "Normal (-10% to +10%)"
        flag = "Watch" if sloan_ratio > 6.0 else "Clean"
        summary = f"Healthy accruals profile ({sloan_ratio}%). Accounting earnings are well supported by operating cash."
    return {"sloan_ratio": sloan_ratio, "rating": rating, "flag": flag, "summary": summary}

def calculate_quality_composite(
    gp_assets_pct: float,
    roic_or_roe: float,
    accruals_pct: float,
    de_ratio: float,
    altman_z: float,
    vol_3y: float,
    interest_cov: float,
    dilution_cagr: float,
    payout_or_yield: float,
    is_financial: bool = False,
) -> dict:
    scores = []
    if pd.notna(gp_assets_pct):
        prof = float(np.clip((gp_assets_pct - 8.0) / 25.0, 0.0, 1.0))
        scores.append(prof)
    elif pd.notna(roic_or_roe):
        prof = float(np.clip((roic_or_roe - 0.06) / 0.20, 0.0, 1.0))
        scores.append(prof)

    safety = 0.5
    if pd.notna(de_ratio):
        safety += 0.25 if de_ratio < 0.5 else (-0.25 if de_ratio > 1.5 else 0.0)
    if pd.notna(altman_z):
        safety += 0.25 if altman_z > 3.0 else (-0.25 if altman_z < 1.8 else 0.0)
    if pd.notna(vol_3y):
        safety += 0.25 if vol_3y < 25.0 else (-0.25 if vol_3y > 40.0 else 0.0)
    if pd.notna(interest_cov) and interest_cov > 0:
        safety += 0.15 if interest_cov > 8.0 else (-0.15 if interest_cov < 3.0 else 0.0)
    scores.append(float(np.clip(safety, 0.0, 1.0)))

    if pd.notna(accruals_pct):
        acc_score = float(np.clip(1.0 - (accruals_pct + 5.0) / 20.0, 0.0, 1.0))
        scores.append(acc_score)

    if pd.notna(payout_or_yield):
        pay = float(np.clip(payout_or_yield / 8.0, 0.0, 1.0))
        scores.append(pay)

    if pd.notna(dilution_cagr):
        dil_score = float(np.clip(1.0 - (dilution_cagr + 1.0) / 6.0, 0.0, 1.0))
        scores.append(dil_score)

    if not scores:
        return {"quality_score": np.nan, "quality_rating": "N/A", "quality_summary": "Insufficient data", "quality_components": 0}

    q = float(np.mean(scores)) * 100.0
    q = round(float(np.clip(q, 0.0, 100.0)), 1)
    if q >= 75.0:
        rating = "Elite Quality"
    elif q >= 60.0:
        rating = "High Quality"
    elif q >= 45.0:
        rating = "Average"
    else:
        rating = "Low Quality / Junk"
    summary = f"Composite Quality {q:.0f}/100 ({rating}) from {len(scores)} pillars."
    return {"quality_score": q, "quality_rating": rating, "quality_summary": summary, "quality_components": len(scores)}

def calculate_magic_formula(pe_val: float, ev_ebit: float, roe: float, roiic_pct: float, roa: float, is_fin: bool) -> dict:
    if is_fin:
        ey = round(float((1.0 / pe_val) * 100.0 if pe_val < 99.0 and pe_val > 0 else 7.0), 1)
        roc = round(float(roe * 100.0), 1)
    else:
        ey = round(float((1.0 / ev_ebit) * 100.0 if pd.notna(ev_ebit) and ev_ebit > 0 else (1.0 / pe_val * 100.0 if pe_val < 99 else 6.5)), 1)
        roc = round(float(roiic_pct if pd.notna(roiic_pct) else ((roa / 0.6) * 100.0 if roa > 0 else roe * 100.0)), 1)
    ey_s = float(np.clip((ey - 3.0) / 9.0, 0.0, 1.0))
    roc_s = float(np.clip((roc - 8.0) / 25.0, 0.0, 1.0))
    rank_score = round(float((ey_s * 0.5 + roc_s * 0.5) * 100.0), 1)
    if rank_score >= 75.0:
        rating = "Top Tier"
    elif rank_score >= 55.0:
        rating = "Favorable"
    elif rank_score >= 40.0:
        rating = "Neutral"
    else:
        rating = "Unfavorable"
    summary = f"Magic Formula Dual-Rank: {ey:.1f}% Earnings Yield + {roc:.1f}% ROC = {rank_score:.0f}/100 ({rating})."
    return {"earnings_yield": ey, "return_on_capital": roc, "rank_score": rank_score, "rating": rating, "summary": summary}

def calculate_economic_spread(roe: float, roiic_pct: float, roa: float, op_margins: float, beta: float, int_cov: float, de_ratio: float, is_fin: bool, cost_of_equity: float = 0.095) -> dict:
    if is_fin:
        roic_pct = round(float(roe * 100.0), 1)
        wacc_pct = round(float(cost_of_equity * 100.0), 1)
    else:
        roic_pct = round(float(roiic_pct), 1) if pd.notna(roiic_pct) else np.nan
        rf_now = current_rf_pct()
        if np.isfinite(rf_now) and pd.notna(beta) and pd.notna(de_ratio):
            ke = rf_now + float(beta) * 5.0
            kd = (rf_now + (1.2 if (pd.notna(int_cov) and int_cov > 8.0) else 2.5)) * (1.0 - 0.21)
            de = max(0.0, float(de_ratio))
            we = 1.0 / (1.0 + de)
            wd = de / (1.0 + de)
            wacc_pct = round(float(we * ke + wd * kd), 1)
        else:
            wacc_pct = np.nan
    spread_pct = round(float(roic_pct - wacc_pct), 1) if np.isfinite(roic_pct) and np.isfinite(wacc_pct) else np.nan
    if not np.isfinite(spread_pct):
        return {"roic_pct": roic_pct, "wacc_pct": wacc_pct, "spread_pct": np.nan,
                "status": "Insufficient Data", "summary": "Economic spread unavailable: verified return-on-capital, Treasury yield, beta, or leverage inputs are missing."}
    if spread_pct >= 3.0:
        status = "Value Creative"
        summary = f"Generates +{spread_pct:.1f}% economic spread above {wacc_pct:.1f}% cost of capital ({roic_pct:.1f}% ROIC). Strong compounding moat."
    elif spread_pct >= -1.0:
        status = "Neutral Spread"
        summary = f"Return on capital ({roic_pct:.1f}%) approximates cost of capital ({wacc_pct:.1f}%). Neutral economic value creation."
    else:
        status = "Capital Destruction"
        summary = f"Forensic Red Flag: Return on capital ({roic_pct:.1f}%) trails {wacc_pct:.1f}% cost of capital by {abs(spread_pct):.1f}%."
    return {"roic_pct": roic_pct, "wacc_pct": wacc_pct, "spread_pct": spread_pct, "status": status, "summary": summary}

def calculate_liquidity_capacity(close_price: float, shares_out: float, hist_df) -> dict:
    if len(hist_df) >= 20 and "Volume" in hist_df.columns:
        c20 = float(hist_df["Close"].tail(20).mean())
        v20 = float(hist_df["Volume"].tail(20).mean())
        adv_m = round(float(c20 * v20 / 1e6), 1)
    else:
        adv_m = round(float(((shares_out or 10e6) * close_price * 0.005) / 1e6), 1)
    adv_m = max(0.5, adv_m)
    is_liquid = adv_m >= 5.0
    if adv_m >= 50.0:
        tier = "High Capacity (>$50M)"
        summary = f"${adv_m:.1f}M average daily dollar volume. Ample capacity for large institutional block trading."
    elif adv_m >= 10.0:
        tier = "Liquid (>$10M)"
        summary = f"${adv_m:.1f}M average daily dollar volume. Standard institutional liquidity with tight spreads."
    elif adv_m >= 5.0:
        tier = "Adequate (>$5M)"
        summary = f"${adv_m:.1f}M average daily dollar volume. Adequate liquidity for retail and small institutional sizing."
    else:
        tier = "Illiquid (<$5M)"
        summary = f"Caution: ${adv_m:.1f}M average daily dollar volume. Micro-cap liquidity with elevated slippage risk."
    return {"adv_m": adv_m, "is_liquid": is_liquid, "tier": tier, "summary": summary}

QUALITY_TAGS = {
    "ni": ["NetIncomeLoss", "ProfitLoss"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "sh": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "assets": ["Assets"], "ca": ["AssetsCurrent"], "cl": ["LiabilitiesCurrent"],
    "rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"],
    "cogs": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "ebit": ["OperatingIncomeLoss"],
}


def _ramp(x, low, high, points=20.0):
    """Straight line from 0 points at `low` to `points` at `high`."""
    if not np.isfinite(_num(x)):
        return np.nan
    return float(np.clip((x - low) / (high - low), 0.0, 1.0) * points)


def quality_v2(us_gaap: dict, as_of: str) -> dict:
    """Quality score built from filings only (0-100, five equal parts).

    Parts: free cash flow on invested capital, gross profit on assets, return on
    invested capital, Piotroski F-score, and low accruals. The weights and the
    direction come from a 2014-2024 test of 133 S&P 500 names; each part had the
    same sign in the build half and the hold-out half. Missing parts are not scored
    as zero: the score is the average of the parts that the filings support, and a
    score needs at least three parts.
    """
    empty = {"score": np.nan, "parts": {}, "gates": ["NO FILINGS"], "gate_txt": "NO FILINGS"}
    if not us_gaap:
        return empty
    f = {k: annual_facts(us_gaap, tags, as_of) for k, tags in QUALITY_TAGS.items()}
    ends = sorted(e for e in f["ni"] if e in f["assets"] and e in f["ocf"])
    if not ends:
        return empty
    e0 = ends[-1]
    e1 = ends[-2] if len(ends) > 1 else None
    get = lambda d, e: (d or {}).get(e, np.nan)  # noqa: E731
    assets, ni, ocf = get(f["assets"], e0), get(f["ni"], e0), get(f["ocf"], e0)
    ca, cl = get(f["ca"], e0), get(f["cl"], e0)
    rev, cogs = get(f["rev"], e0), get(f["cogs"], e0)
    ebit, sh = get(f["ebit"], e0), get(f["sh"], e0)
    capex = get(f["capex"], e0)
    a1, n1, o1 = get(f["assets"], e1), get(f["ni"], e1), get(f["ocf"], e1)
    ca1, cl1, ltd1 = get(f["ca"], e1), get(f["cl"], e1), get(f["debt"], e1)
    rev1, cogs1, sh1 = get(f["rev"], e1), get(f["cogs"], e1), get(f["sh"], e1)
    ltd = get(f["debt"], e0)

    ic = assets - cl if (np.isfinite(assets) and np.isfinite(cl)) else np.nan
    fcf = ocf - (capex if np.isfinite(capex) else 0.0)
    roa = ni / assets if (np.isfinite(ni) and np.isfinite(assets) and assets > 0) else np.nan
    roa1 = n1 / a1 if (np.isfinite(n1) and np.isfinite(a1) and a1 > 0) else np.nan
    cr = ca / cl if (np.isfinite(ca) and np.isfinite(cl) and cl > 0) else np.nan
    cr1 = ca1 / cl1 if (np.isfinite(ca1) and np.isfinite(cl1) and cl1 > 0) else np.nan
    gm = (rev - cogs) / rev if (np.isfinite(rev) and rev > 0 and np.isfinite(cogs)) else np.nan
    gm1 = (rev1 - cogs1) / rev1 if (np.isfinite(rev1) and rev1 > 0 and np.isfinite(cogs1)) else np.nan
    turn = rev / assets if (np.isfinite(rev) and np.isfinite(assets) and assets > 0) else np.nan
    turn1 = rev1 / a1 if (np.isfinite(rev1) and np.isfinite(a1) and a1 > 0) else np.nan
    lev = ltd / assets if (np.isfinite(ltd) and np.isfinite(assets) and assets > 0) else np.nan
    lev1 = ltd1 / a1 if (np.isfinite(ltd1) and np.isfinite(a1) and a1 > 0) else np.nan

    # None means the filing gave nothing for that signal. A missing signal must
    # not count as a failed signal, so only the known ones are scored.
    signals = [
        (roa > 0) if np.isfinite(roa) else None,
        (ocf > 0) if np.isfinite(ocf) else None,
        (roa > roa1) if (np.isfinite(roa) and np.isfinite(roa1)) else None,
        (ocf > ni) if (np.isfinite(ocf) and np.isfinite(ni)) else None,
        (lev < lev1) if (np.isfinite(lev) and np.isfinite(lev1)) else None,
        (cr > cr1) if (np.isfinite(cr) and np.isfinite(cr1)) else None,
        (sh <= sh1 * 1.001) if (np.isfinite(sh) and np.isfinite(sh1) and sh1 > 0) else None,
        (gm > gm1) if (np.isfinite(gm) and np.isfinite(gm1)) else None,
        (turn > turn1) if (np.isfinite(turn) and np.isfinite(turn1)) else None,
    ]
    known_signals = [s for s in signals if s is not None]
    f_score = sum(1 for s in known_signals if s)
    # Fewer than six known signals is not a Piotroski score.
    f_part = (round(f_score / len(known_signals) * 20.0, 1)
              if len(known_signals) >= 6 else np.nan)

    parts = {
        "FCF / invested capital": _ramp(fcf / ic if (np.isfinite(ic) and ic > 0) else np.nan, 0.0, 0.20),
        "Gross profit / assets": _ramp((rev - cogs) / assets if (np.isfinite(rev) and np.isfinite(cogs)) else np.nan, 0.10, 0.50),
        "ROIC": _ramp(ebit / ic if (np.isfinite(ebit) and np.isfinite(ic) and ic > 0) else np.nan, 0.0, 0.30),
        "Piotroski F": f_part,
        "Low accruals": _ramp(-(ni - ocf) / assets if (np.isfinite(ni) and np.isfinite(ocf) and np.isfinite(assets) and assets > 0) else np.nan, -0.10, 0.10),
    }
    known = {k: v for k, v in parts.items() if np.isfinite(_num(v))}
    # Each part is worth 20 points, so five parts are worth 100.
    score = round(float(np.mean(list(known.values())) * 5.0), 1) if len(known) >= 3 else np.nan

    gates = []
    if np.isfinite(sh) and np.isfinite(sh1) and sh1 > 0 and sh > sh1 * 1.02:
        gates.append("SHARES UP >2%")
    if np.isfinite(ltd) and np.isfinite(assets) and assets > 0 and ltd / assets > 0.60:
        gates.append("DEBT >60% OF ASSETS")
    return {"score": score, "parts": {k: (round(v, 1) if np.isfinite(_num(v)) else np.nan)
                                       for k, v in parts.items()},
            "gates": gates, "gate_txt": ", ".join(gates) if gates else "PASS"}


def apply_quality_status(df: pd.DataFrame) -> pd.DataFrame:
    """Let quality open a buy and let weak quality veto one.

    Quality opens a buy only at or below the safe buy price the audit already
    uses. It used to accept any price up to 50% above fair value, which put 48 of
    124 flagged names above their own fair value. A stock that is cheap but scores
    under 50 loses its buy zone. Everything else keeps the status the audit gave it.
    """
    if df is None or df.empty or "Quality Score" not in df.columns:
        return df
    out = df.copy()
    q = pd.to_numeric(out["Quality Score"], errors="coerce")
    price = pd.to_numeric(out.get("Price"), errors="coerce")
    fair = pd.to_numeric(out.get("Fair Value"), errors="coerce")
    gate = out["Quality Gate"].astype(str) if "Quality Gate" in out.columns else pd.Series("PASS", index=out.index)
    status = out["Status"].astype(str)
    gate_ok = ~gate.str.contains("NO FILINGS", na=False) & (gate == "PASS")
    safe = pd.to_numeric(out.get("Safe Buy / Stop"), errors="coerce")
    if safe.notna().any():
        cheap_enough = safe.gt(0) & price.le(safe)
    else:
        cheap_enough = np.isfinite(fair) & price.le(fair)
    strong = (q >= 65) & gate_ok & np.isfinite(price) & cheap_enough
    weak = q < 50
    # "Wait (N% dip)" means the audit wants a lower price, so it is never reopened.
    open_slot = status.str.startswith(("Tactical", "Cheap, but", "Near ("))
    out.loc[open_slot & strong, "Status"] = "IN BUY ZONE"
    # A saved row from an older scoring version can claim a buy zone it no
    # longer earns, because the old rule allowed 1.5x fair value.
    out.loc[(status == "IN BUY ZONE") & np.isfinite(price) & ~cheap_enough,
            "Status"] = "Wait (above safe buy)"
    out.loc[(out["Status"] == "IN BUY ZONE") & weak, "Status"] = "Buy Zone (weak quality)"
    # A name with no quality score cannot be Core Quality. The label says so and
    # the alert test (Bucket == "Core Quality") can no longer match it.
    if "Bucket" in out.columns:
        no_score = ~np.isfinite(q)
        out.loc[no_score & (out["Bucket"].astype(str) == "Core Quality"), "Bucket"] = \
            "Core (quality not scored)"
    out["Quality Rank %"] = (q.rank(pct=True) * 100).round(0)
    return out


def sell_discipline(row: dict) -> tuple[str, str]:
    """Sell / trim / hold rule. One rule for the audit and the re-price pass."""
    risk = row.get("_risk") if isinstance(row.get("_risk"), dict) else {}
    price = _num(row.get("Price"), 0.0)
    fair = _num(row.get("Fair Value"))
    upside = ((fair - price) / price * 100.0) if (np.isfinite(fair) and price > 0) else np.nan
    # Gate names come from the row ("Gates": "BENEISH>-1.78, DEBT>60% OF ASSETS").
    # risk["gates"] is sometimes a bool, so it is only a fallback.
    gate_list = [g.strip() for g in str(row.get("Gates", "") or "").split(",")
                 if g.strip() and g.strip().upper() != "PASS"]
    if not gate_list:
        raw_gates = risk.get("gates")
        if isinstance(raw_gates, (list, tuple, set)):
            gate_list = [str(g) for g in raw_gates]
        elif raw_gates:
            gate_list = ["risk gate"]
    # The Beneish M-score flags about 17 in 100 honest companies on its own, so
    # on its own it is a warning, not an exit. A second gate or a red flag still is.
    hard_gates = [g for g in gate_list if not g.upper().startswith("BENEISH")]
    gates = bool(hard_gates)
    debt_danger = bool(risk.get("debt_danger"))
    acc_flag = str(risk.get("acc_flag", ""))
    roic_spread = _num(risk.get("roic_spread"), 0.0)
    rf_pct = _num(risk.get("rf_pct"), 0.0)
    is_fin = bool(risk.get("is_fin"))
    fcf_ev_yield = _num(row.get("FCF/EV %"), 0.0)
    ev_ebit = _num(row.get("EV / EBIT"))
    status = str(row.get("Status", ""))
    flags = []
    if hard_gates:
        flags.append("risk gate: " + ", ".join(hard_gates))
    elif gate_list:
        flags.append("Beneish M-score")
    if roic_spread < 0:
        flags.append(f"negative ROIC spread ({roic_spread:.1f}%)")
    if acc_flag == "Red Flag":
        flags.append("accruals red flag")
    if debt_danger:
        flags.append("leverage strain")
    # One flag is common and is often a single-year artefact, so it is watched.
    # Two independent flags is the exit signal.
    if len(flags) >= 2:
        return ("Review / Exit Risk", "Two or more red flags: " + "; ".join(flags) + ".")
    if flags:
        return ("Hold (Watch Risk)", "One red flag only: " + flags[0] + ".")
    fcf_trails = (not is_fin and fcf_ev_yield > 0 and fcf_ev_yield < rf_pct - 1.5
                  and np.isfinite(ev_ebit) and ev_ebit > 26.0)
    rich = np.isfinite(upside) and upside <= -20.0
    if rich or fcf_trails:
        if rich and fcf_trails:
            return ("Trim / Overvalued",
                    "Price sits >20% above fair value and FCF/EV yield trails 10Y Treasury yields — trim euphoria.")
        if fcf_trails:
            return ("Trim / Overvalued",
                    "FCF/EV yield trails 10Y Treasury yields on a stretched EV/EBIT — watch bond competition.")
        return ("Trim / Overvalued",
                "Price sits >20% above fair value — trim excess valuation premium into strength.")
    if status == "IN BUY ZONE" or (np.isfinite(upside) and upside >= 10.0 and roic_spread >= 8.0):
        return ("Hold / Accumulate",
                "Strong economic spread with valuation cushion at or near institutional accumulation levels.")
    return "Hold (Watch Valuation)", "Moat intact; accumulate only at or below Safe Buy Target."


# ==============================================================================
# 4. 16-TEST SCORING ENGINE & SINGLE-STOCK AUDIT (WITH RATE-LIMIT PROTECTION)
# ==============================================================================
@st.cache_data(ttl=21600, show_spinner=False)
def _cached_audit_ticker(ticker: str, cik: str, fv_company: str = "", fv_sector: str = "", fv_industry: str = "", fv_country: str = "", cache_ver: str = "unversioned") -> dict | None:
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

        try:
            fi = tk.fast_info
            if not price and getattr(fi, "last_price", None):
                price = float(fi.last_price)
            if not hi_52 and getattr(fi, "year_high", None):
                hi_52 = float(fi.year_high)
            if not lo_52 and getattr(fi, "year_low", None):
                lo_52 = float(fi.year_low)
            if not mkt_cap and getattr(fi, "market_cap", None):
                mkt_cap = float(fi.market_cap)
            if not shares_out and getattr(fi, "shares", None):
                shares_out = float(fi.shares)
        except Exception:
            pass

        hist = tk.history(period="3y")
        if not price or pd.isna(price):
            if hist.empty:
                return None
            price = float(hist["Close"].iloc[-1])

        if not hi_52 and not hist.empty:
            hi_52 = float(hist["High"].tail(252).max())
        if not lo_52 and not hist.empty:
            lo_52 = float(hist["Low"].tail(252).min())
        hi_52 = hi_52 if hi_52 and np.isfinite(hi_52) else np.nan
        lo_52 = lo_52 if lo_52 and np.isfinite(lo_52) else np.nan

        name = info.get("shortName") or fv_company or ticker
        sector = info.get("sector") or fv_sector or "Other"
        industry = info.get("industry") or fv_industry or "General"
        country = info.get("country") or fv_country or GLOBAL_ADR_META.get(ticker, {}).get("Country", "United States")
        is_adr = (country.strip() not in ["United States", "USA", "US", ""]) or (ticker in GLOBAL_ADR_META)

        if is_partnership_entity(name, industry):
            return None

        pe = info.get("trailingPE") or info.get("forwardPE") or np.nan
        pb = info.get("priceToBook") or np.nan
        roe = info.get("returnOnEquity")
        roa = info.get("returnOnAssets")
        de_raw = info.get("debtToEquity")
        de_ratio = (float(de_raw) / 100.0) if de_raw is not None and pd.notna(de_raw) else np.nan
        curr_raw = info.get("currentRatio")
        curr_ratio = float(curr_raw) if curr_raw is not None and pd.notna(curr_raw) else np.nan
        eps_growth = info.get("earningsQuarterlyGrowth") if info.get("earningsQuarterlyGrowth") is not None else info.get("earningsGrowth")
        try:  # one odd quarter off a tiny base must not drive the score or fair value
            eps_growth = float(np.clip(float(eps_growth), -0.60, 0.60))
        except (TypeError, ValueError):
            eps_growth = np.nan
        rev_growth = info.get("revenueGrowth")
        try:  # None here raised inside np.isfinite later and dropped the whole ticker
            rev_growth = float(np.clip(float(rev_growth), -0.95, 3.0))
        except (TypeError, ValueError):
            rev_growth = np.nan
        fcf = info.get("freeCashflow")
        net_inc = info.get("netIncomeToCommon")
        total_cash = info.get("totalCash")
        total_debt = info.get("totalDebt")
        ebitda = info.get("ebitda")
        gross_margins = info.get("grossMargins")
        op_margins = info.get("operatingMargins")
        payout_ratio = info.get("payoutRatio")

        # Fallback to financial statements if Yahoo throttled tk.info or omitted balance-sheet ratios
        if (
            roe is None or fcf is None or net_inc is None
            or pd.isna(de_ratio) or pd.isna(curr_ratio) or pd.isna(pb)
        ):
            try:
                inc_s = tk.income_stmt
                bal_s = tk.balance_sheet
                cf_s = tk.cashflow
                if inc_s is not None and not inc_s.empty:
                    if net_inc is None and "Net Income" in inc_s.index:
                        net_inc = float(inc_s.loc["Net Income"].dropna().iloc[0])
                    if (ebitda is None or pd.isna(ebitda)) and "EBITDA" in inc_s.index:
                        ebitda = float(inc_s.loc["EBITDA"].dropna().iloc[0])
                    if (gross_margins is None or pd.isna(gross_margins) or float(gross_margins) == 0.0) and "Gross Profit" in inc_s.index and "Total Revenue" in inc_s.index:
                        gp = float(inc_s.loc["Gross Profit"].dropna().iloc[0])
                        tr = float(inc_s.loc["Total Revenue"].dropna().iloc[0])
                        if tr > 0:
                            gross_margins = gp / tr
                if bal_s is not None and not bal_s.empty:
                    eq_val = None
                    for eq_k in ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]:
                        if eq_k in bal_s.index and not bal_s.loc[eq_k].dropna().empty:
                            eq_val = float(bal_s.loc[eq_k].dropna().iloc[0])
                            break
                    if total_cash is None:
                        for cash_k in ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents", "Cash And Cash Equivalents And Short Term Investments"]:
                            if cash_k in bal_s.index and not bal_s.loc[cash_k].dropna().empty:
                                total_cash = float(bal_s.loc[cash_k].dropna().iloc[0])
                                break
                    if roe is None and net_inc is not None and eq_val is not None and eq_val > 0:
                        eq_series = None
                        for eq_k in ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"]:
                            if eq_k in bal_s.index:
                                eq_series = bal_s.loc[eq_k].dropna()
                                if not eq_series.empty:
                                    break
                        avg_eq = (float(eq_series.iloc[0]) + float(eq_series.iloc[1])) / 2.0 if eq_series is not None and len(eq_series) >= 2 and float(eq_series.iloc[1]) > 0 else eq_val
                        roe = net_inc / avg_eq if avg_eq > 0 else np.nan
                    if total_debt is None and "Total Debt" in bal_s.index and not bal_s.loc["Total Debt"].dropna().empty:
                        total_debt = float(bal_s.loc["Total Debt"].dropna().iloc[0])
                    if pd.isna(de_ratio) and total_debt is not None and eq_val is not None:
                        if eq_val > 0:
                            de_ratio = total_debt / eq_val
                        elif eq_val <= 0 and total_debt > 0:
                            de_ratio = 9.99
                    if pd.isna(pb) and mkt_cap > 0 and eq_val is not None and eq_val > 0:
                        pb = mkt_cap / eq_val
                    if pd.isna(curr_ratio) and "Current Assets" in bal_s.index and "Current Liabilities" in bal_s.index:
                        ca_s = bal_s.loc["Current Assets"].dropna()
                        cl_s = bal_s.loc["Current Liabilities"].dropna()
                        if not ca_s.empty and not cl_s.empty and float(cl_s.iloc[0]) > 0:
                            curr_ratio = float(ca_s.iloc[0]) / float(cl_s.iloc[0])
                if cf_s is not None and not cf_s.empty and fcf is None:
                    if "Free Cash Flow" in cf_s.index and not cf_s.loc["Free Cash Flow"].dropna().empty:
                        fcf = float(cf_s.loc["Free Cash Flow"].dropna().iloc[0])
                    elif "Operating Cash Flow" in cf_s.index and "Capital Expenditure" in cf_s.index:
                        ocf_v = float(cf_s.loc["Operating Cash Flow"].dropna().iloc[0])
                        cap_v = float(cf_s.loc["Capital Expenditure"].dropna().iloc[0])
                        fcf = ocf_v + cap_v
            except Exception:
                pass

        roe = float(roe) if roe is not None and pd.notna(roe) else np.nan
        roa = float(roa) if roa is not None and pd.notna(roa) else np.nan
        de_ratio = float(de_ratio) if pd.notna(de_ratio) else np.nan
        fcf = float(fcf) if fcf is not None and pd.notna(fcf) else np.nan
        net_inc = float(net_inc) if net_inc is not None and pd.notna(net_inc) else np.nan
        total_debt = float(total_debt) if total_debt is not None and pd.notna(total_debt) else np.nan
        total_cash = float(total_cash) if total_cash is not None and pd.notna(total_cash) else np.nan
        ebitda = float(ebitda) if ebitda is not None and pd.notna(ebitda) else np.nan
        gross_margins = float(gross_margins) if gross_margins is not None and pd.notna(gross_margins) else np.nan
        op_margins = float(op_margins) if op_margins is not None and pd.notna(op_margins) else np.nan
        payout_ratio = float(payout_ratio) if payout_ratio is not None and pd.notna(payout_ratio) else np.nan
        if (pe is None or pd.isna(pe)) and mkt_cap > 0 and np.isfinite(net_inc) and net_inc > 0:
            pe = mkt_cap / net_inc

        analyst_target = info.get("targetMeanPrice")
        try:  # a target under 0.3x or over 3x the price is almost always bad data
            if analyst_target is not None and not (0.3 * float(price) <= float(analyst_target) <= 3.0 * float(price)):
                analyst_target = None
        except (TypeError, ValueError):
            analyst_target = None
        if not shares_out and mkt_cap > 0 and price > 0:
            shares_out = mkt_cap / price

        # No default beta: 1.0 is not a measured value and it was shown as one.
        try:
            beta = float(info.get("beta")) if pd.notna(info.get("beta")) else np.nan
        except (TypeError, ValueError):
            beta = np.nan
        div_rate = info.get("dividendRate")
        div_yield = (float(div_rate) / float(price) * 100.0
                     if div_rate is not None and pd.notna(div_rate) else np.nan)

        # Reporting currency differs from the share price currency (foreign companies / ADRs):
        # convert every money amount, and take per-share figures from totals over the share
        # count implied by market cap (Yahoo's per-share figures are per ordinary share).
        eps_ttm_in, eps_fwd_in, bvps_in = info.get("trailingEps"), info.get("forwardEps"), info.get("bookValue")
        fin_ccy, px_ccy = info.get("financialCurrency"), info.get("currency")
        ccy_blocked, ccy_note = False, ""
        if fin_ccy and px_ccy and fin_ccy != px_ccy:
            fx_m = fx_multiplier(fin_ccy, px_ccy)
            adr_sh = (mkt_cap / float(price)) if (mkt_cap and mkt_cap > 0 and price > 0) else None
            if fx_m is None or adr_sh is None or px_ccy in _SUBUNITS:
                ccy_blocked = True
            else:
                fcf, net_inc, total_debt, total_cash, ebitda = (x * fx_m for x in (fcf, net_inc, total_debt, total_cash, ebitda))
                shares_out = adr_sh
                eps_ttm_in, eps_fwd_in = net_inc / adr_sh, None
                bvps_in = None
                try:
                    bs = tk.balance_sheet
                    for eq_k in ("Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"):
                        if bs is not None and eq_k in bs.index and not bs.loc[eq_k].dropna().empty:
                            eq_conv = float(bs.loc[eq_k].dropna().iloc[0]) * fx_m
                            bvps_in = eq_conv / adr_sh if eq_conv > 0 else None
                            break
                except Exception:
                    bvps_in = None
                pe = (float(price) / eps_ttm_in) if eps_ttm_in > 0 else np.nan
                pb = (float(price) / bvps_in) if (bvps_in and bvps_in > 0) else np.nan
                ords = info.get("sharesOutstanding")
                per_adr = f", about {ords / adr_sh:.1f} ordinary shares per ADR" if ords and adr_sh else ""
                ccy_note = f"{fin_ccy} converted to {px_ccy} at today's rate{per_adr}"

        mom_12_1m = np.nan
        ret_tail = []
        if len(hist) > 60:
            rets = hist["Close"].pct_change().dropna()
            ret_tail = [round(float(x), 5) for x in rets.tail(65).tolist()]
            vol_3y = float(rets.std() * np.sqrt(252) * 100)
            dma_200 = float(hist["Close"].tail(200).mean()) if len(hist) >= 200 else np.nan
            if len(hist) >= 252:
                c_1m = float(hist["Close"].iloc[-21])
                c_12m = float(hist["Close"].iloc[-252])
                if c_12m > 0:
                    mom_12_1m = round(((c_1m - c_12m) / c_12m) * 100.0, 1)
        else:
            vol_3y = np.nan
            dma_200 = np.nan
        trend_200 = ("Above 200-DMA" if price >= dma_200 else "Below 200-DMA") if np.isfinite(dma_200) else "N/A (history <200d)"

        # Volume accumulation vs distribution (20D vs 50D avg & up-day vs down-day volume)
        vol_ratio_20_50 = np.nan
        up_dn_vol_ratio = np.nan
        if len(hist) >= 50 and "Volume" in hist.columns:
            vols = hist["Volume"].fillna(0.0)
            v50 = float(vols.tail(50).mean())
            v20 = float(vols.tail(20).mean())
            if v50 > 0:
                vol_ratio_20_50 = round(v20 / v50, 2)
            h21 = hist.tail(21)
            chgs = h21["Close"].diff().iloc[1:]
            v21 = h21["Volume"].iloc[1:]
            up_v = float(v21[chgs >= 0].sum())
            dn_v = float(v21[chgs < 0].sum())
            if dn_v > 0:
                up_dn_vol_ratio = round(up_v / dn_v, 2)
            elif up_v > 0:
                up_dn_vol_ratio = np.nan   # no down-volume day: the ratio is undefined

        # Analyst EPS revisions & Insider Form 4 cluster lookup
        eps_rev_net = 0
        try:
            rev_df = tk.eps_revisions
            if rev_df is not None and not rev_df.empty:
                up30 = float(rev_df.get("upLast30days", pd.Series([0])).iloc[0] or 0)
                dn30 = float(rev_df.get("downLast30days", pd.Series([0])).iloc[0] or 0)
                eps_rev_net = int(up30 - dn30)
        except Exception:
            pass

        insider_buys_cnt = 0
        insider_net_buys = 0
        try:
            itx = tk.insider_transactions
            if itx is not None and not itx.empty and "Text" in itx.columns:
                recent_itx = itx[pd.to_datetime(itx["Start Date"], errors="coerce") >= pd.Timestamp.today() - pd.Timedelta(days=90)]
                txt_col = recent_itx["Text"].astype(str).str.lower()
                buys_n = int(txt_col.str.contains("purchase|buy").sum())
                sells_n = int(txt_col.str.contains("sale|sell").sum())
                insider_buys_cnt = buys_n
                insider_net_buys = buys_n - sells_n
        except Exception:
            pass

        sec = fetch_sec_xbrl_metrics(ticker, cik, mkt_cap)
        pct_from_hi = ((price - hi_52) / hi_52) if hi_52 else -0.15
        pos_52w = ((price - lo_52) / (hi_52 - lo_52) * 100) if (hi_52 > lo_52) else 50.0
        cap_tier = "Large-Cap" if mkt_cap >= 10e9 else ("Mid-Cap" if mkt_cap >= 2e9 else "Small-Cap")
        pe_val = float(pe) if (pe is not None and pd.notna(pe) and float(pe) > 0) else np.nan
        pb_val = float(pb) if (pb is not None and pd.notna(pb) and float(pb) > 0) else np.nan

        is_fin_flag = is_financial_sector(ticker, sector, industry)
        if is_fin_flag:
            nd_ebitda_for_fund = np.nan
        elif (np.isfinite(ebitda) and ebitda > 0 and np.isfinite(total_debt) and np.isfinite(total_cash)):
            nd_ebitda_for_fund = (total_debt - total_cash) / ebitda
        else:
            nd_ebitda_for_fund = np.nan
        _fund = Fundamentals(
            ticker=ticker, as_of=datetime.date.today().isoformat(),
            sector=sector, industry=industry,
            is_financial=is_fin_flag,
            fin_subsector=classify_financial_subsector(ticker, industry),
            cap_tier=cap_tier,
            price=float(price), market_cap=mkt_cap, shares_out=shares_out,
            hi_52=hi_52, lo_52=lo_52, dma_200=dma_200, vol_3y=vol_3y, beta=beta,
            pe=pe, pb=pb,
            eps_ttm=eps_ttm_in,
            eps_fwd=eps_fwd_in,
            book_value_per_share=bvps_in,
            analyst_target=analyst_target,
            roe=roe, roa=roa, gross_margin=gross_margins, op_margin=op_margins,
            de_ratio=de_ratio, current_ratio=curr_ratio,
            eps_growth=eps_growth, rev_growth=rev_growth,
            rev_cagr_3y=sec.get("rev_cagr_3y", np.nan),
            fcf=fcf, net_income=net_inc, total_debt=total_debt,
            total_cash=total_cash, ebitda=ebitda,
            net_debt_ebitda=nd_ebitda_for_fund,
            dividend_yield=div_yield, payout_ratio=payout_ratio,
            altman_z=sec["altman_z"],
            gp_assets_pct=sec.get("gp_assets_pct", np.nan),
            ohlson_o=sec.get("ohlson_o", np.nan),
            sec_margin_std=sec["sec_margin_std"],
            sec_sbc_ocf=sec["sec_sbc_ocf"],
            sec_dilution_cagr=sec["sec_dilution_cagr"],
            roiic_pct=sec["roiic_pct"],
            # EBIT/EV is not a bank measure (deposits are funding, not debt), so
            # the earnings-yield band stays out of the bank Value + Quality test.
            ebit=(sec.get("sec_ebit", np.nan) if not is_fin_flag else np.nan),
            roic_pct=sec.get("roic_pct", np.nan),
            f_score=sec.get("f_score", np.nan),
            accruals_ratio=sec.get("accruals_ratio", np.nan),
            beneish_m=sec.get("beneish_m", np.nan),
            momentum_12_1=(mom_12_1m / 100.0) if np.isfinite(mom_12_1m) else np.nan,
            cfo=sec.get("cfo", np.nan),
            total_assets=sec.get("total_assets", np.nan),
        )
        _s = score_stock(_fund)
        test_scores = _s.tests
        gates = _s.gates
        composite = _s.composite
        test_summary = _s.test_summary
        strat_pts, inst_pts = _s.strat_pts, _s.inst_pts
        bucket = _s.bucket
        fair_val = _s.fair_value
        safe_buy = _s.safe_buy
        diff_pct = _s.diff_pct
        status = _s.status
        if ccy_blocked:
            # No exchange rate or share count to convert with: give no valuation rather than a wrong one.
            fair_val, diff_pct = float(price), 0.0
            safe_buy = round(float(price) * 0.925, 2)
            status = f"Foreign Currency (no valuation, {fin_ccy} reports)"
        moat_count = _s.moat_count
        roic_spread = _s.roic_spread
        fcf_conv = _s.fcf_conv
        val_model = _s.val_model
        fcf_conv_pct = (round(_s.fcf_conv * 100, 0)
                        if (not _s.is_financial and np.isfinite(_num(_s.fcf_conv))) else np.nan)

        # 5-Signal Individual Stock Rise/Fall Forecaster
        # The target signal reads the analyst target only. Using our own fair value
        # here made the signal circular and tied it to a later re-pricing pass.
        target_upside_pct = ((float(analyst_target) - float(price)) / float(price) * 100.0
                             if (analyst_target and analyst_target > 0) else np.nan)
        if not np.isfinite(target_upside_pct):
            f_rev_pts, f_rev_txt = 0, "N/A (no analyst target)"
        elif eps_rev_net > 0 or (eps_growth >= 0.10 and target_upside_pct >= 8.0):
            f_rev_pts, f_rev_txt = 1, f"Bullish (Target {target_upside_pct:+.1f}%)"
        elif eps_rev_net < -1 or target_upside_pct < -5.0 or eps_growth < -0.05:
            f_rev_pts, f_rev_txt = -1, f"Bearish (Target {target_upside_pct:+.1f}%)"
        else:
            f_rev_pts, f_rev_txt = 0, f"Neutral (Target {target_upside_pct:+.1f}%)"

        if insider_buys_cnt >= 3 or insider_net_buys >= 3:
            f_ins_pts, f_ins_txt = 1, f"Cluster Buy ({max(insider_buys_cnt, insider_net_buys)})"
        elif insider_net_buys >= 1:
            f_ins_pts, f_ins_txt = 1, f"Net Buy (+{insider_net_buys})"
        elif insider_net_buys <= -3:
            f_ins_pts, f_ins_txt = -1, f"Heavy Selling ({insider_net_buys})"
        elif is_adr:
            f_ins_pts, f_ins_txt = 0, "ADR (20-F Filer)"
        else:
            f_ins_pts, f_ins_txt = 0, "No Cluster"

        if _s.is_financial:
            if roe >= 0.14 and payout_ratio <= 0.65 and vol_3y <= 32.0:
                f_acc_pts, f_acc_txt = 1, f"Quality (ROE {roe*100:.0f}%)"
            elif vol_3y > 42.0 or payout_ratio > 0.90:
                f_acc_pts, f_acc_txt = -1, "Payout/Vol Risk"
            else:
                f_acc_pts, f_acc_txt = 0, "Moderate"
        else:
            if fcf > 0 and fcf_conv >= 0.90:
                f_acc_pts, f_acc_txt = 1, f"Cash-Backed ({fcf_conv*100:.0f}%)"
            elif fcf_conv < 0.60 or (net_inc > 0 and fcf < 0):
                f_acc_pts, f_acc_txt = -1, f"Accrual Risk ({fcf_conv*100:.0f}%)"
            else:
                f_acc_pts, f_acc_txt = 0, f"Moderate ({fcf_conv*100:.0f}%)"

        above_200 = np.isfinite(dma_200) and float(price) >= float(dma_200)
        if above_200 and ((np.isfinite(up_dn_vol_ratio) and up_dn_vol_ratio >= 1.10) or (np.isfinite(vol_ratio_20_50) and vol_ratio_20_50 >= 1.05)):
            _vr = up_dn_vol_ratio if np.isfinite(up_dn_vol_ratio) else vol_ratio_20_50
            f_vol_pts, f_vol_txt = 1, f"Accumulation ({_vr:.2f}x)"
        elif np.isfinite(up_dn_vol_ratio) and (not above_200) and up_dn_vol_ratio < 0.92:
            f_vol_pts, f_vol_txt = -1, f"Distribution ({up_dn_vol_ratio:.2f}x)"
        elif not np.isfinite(dma_200) or not np.isfinite(up_dn_vol_ratio):
            f_vol_pts, f_vol_txt = 0, "N/A (insufficient price/volume history)"
        else:
            _vr = vol_ratio_20_50 if np.isfinite(vol_ratio_20_50) else up_dn_vol_ratio
            f_vol_pts, f_vol_txt = 0, f"{'Above' if above_200 else 'Below'} 200 ({_vr:.2f}x)"

        dil_cagr = float(sec["sec_dilution_cagr"]) if pd.notna(sec["sec_dilution_cagr"]) else np.nan
        if np.isfinite(dil_cagr) and dil_cagr <= -0.5:
            f_sh_pts, f_sh_txt = 1, f"Net Buyback ({dil_cagr:.1f}%)"
        elif np.isfinite(dil_cagr) and dil_cagr > 2.0:
            f_sh_pts, f_sh_txt = -1, f"Diluting (+{dil_cagr:.1f}%)"
        else:
            f_sh_pts, f_sh_txt = 0, (f"Stable ({dil_cagr:+.1f}%)" if np.isfinite(dil_cagr) else "N/A (SEC share data missing)")

        f_total = f_rev_pts + f_ins_pts + f_acc_pts + f_vol_pts + f_sh_pts - (1 if gates else 0)
        if f_total >= 3:
            f_verdict = f"Tailwind (+{f_total})"
        elif f_total >= 1:
            f_verdict = f"Constructive (+{f_total})"
        elif f_total <= -2:
            f_verdict = f"Headwind ({f_total})"
        else:
            f_verdict = f"Mixed ({f_total:+d})"

        forecaster_breakdown = {
            "Analyst Revisions & Target": (f_rev_pts, f_rev_txt),
            "Insider Buying (Form 4)": (f_ins_pts, f_ins_txt),
            "Accruals / Cash Quality": (f_acc_pts, f_acc_txt),
            "200-DMA & Volume Flow": (f_vol_pts, f_vol_txt),
            "Buybacks vs. Dilution": (f_sh_pts, f_sh_txt),
        }

        # Berkshire, Vanguard & Institutional Deep Audit + Sell Discipline
        is_fin_flag = is_financial_sector(ticker, sector, industry)
        rf_pct = current_rf_pct()
        eff_mkt_cap = mkt_cap if mkt_cap > 0 else float(price) * max(shares_out, 1.0)
        net_debt_val = 0.0 if is_fin_flag else (float(sec["sec_net_debt"]) if pd.notna(sec["sec_net_debt"]) else ((total_debt - total_cash) if np.isfinite(total_debt) and np.isfinite(total_cash) else np.nan))
        ev_val = max(eff_mkt_cap + net_debt_val, eff_mkt_cap * 0.5, 1.0) if np.isfinite(net_debt_val) else np.nan
        est_ebit = float(sec["sec_ebit"]) if pd.notna(sec["sec_ebit"]) else np.nan

        de_for_calc = float(de_ratio) if np.isfinite(de_ratio) else np.nan
        if pd.notna(sec["roiic_pct"]):
            roiic_pct = float(sec["roiic_pct"])
        else:
            roiic_pct = np.nan

        gp_assets_pct = float(sec["gp_assets_pct"]) if pd.notna(sec["gp_assets_pct"]) else np.nan

        if pd.notna(sec["owner_eps"]):
            owner_eps = float(sec["owner_eps"])
        elif np.isfinite(fcf) and np.isfinite(shares_out) and shares_out > 0:
            owner_eps = round(float(fcf / shares_out), 2)
        else:
            owner_eps = np.nan
        owner_yield = round((owner_eps / max(float(price), 0.01)) * 100.0, 2) if np.isfinite(owner_eps) else np.nan

        ev_ebit = np.nan if is_fin_flag else (round(float(np.clip(ev_val / est_ebit, 4.0, 99.0)), 1) if np.isfinite(ev_val) and np.isfinite(est_ebit) and est_ebit > 0 else np.nan)
        fcf_ev_yield = round((1.0 / pe_val) * 100.0, 2) if (is_fin_flag and pe_val < 99 and pe_val > 0) else round((fcf / ev_val) * 100.0, 2)

        int_cov = float(sec["interest_cov"]) if pd.notna(sec["interest_cov"]) else np.nan

        asset_growth_pct = float(sec["asset_growth_pct"]) if pd.notna(sec["asset_growth_pct"]) else np.nan
        accruals_pct = float(sec["accruals_pct"]) if pd.notna(sec["accruals_pct"]) else np.nan
        ar_gap = round(float(sec["ar_growth_pct"]) - (rev_growth * 100.0), 1) if pd.notna(sec["ar_growth_pct"]) and np.isfinite(rev_growth) else np.nan

        accounting_inputs = [np.isfinite(x) for x in (fcf_conv, accruals_pct, ar_gap)]
        accounting_observed = any(accounting_inputs) or pd.notna(sec["altman_z"]) or pd.notna(sec["sec_margin_std"])
        if (not is_fin_flag and ((np.isfinite(fcf_conv) and fcf_conv < 0.55) or (np.isfinite(accruals_pct) and accruals_pct > 6.0) or (np.isfinite(ar_gap) and ar_gap > 12.0))) or (pd.notna(sec["altman_z"]) and sec["altman_z"] < 1.8):
            acc_flag = "Red Flag"
        elif (not is_fin_flag and ((np.isfinite(fcf_conv) and fcf_conv < 0.78) or (np.isfinite(accruals_pct) and accruals_pct > 3.0) or (np.isfinite(ar_gap) and ar_gap > 6.0))) or (pd.notna(sec["sec_margin_std"]) and sec["sec_margin_std"] > 5.0):
            acc_flag = "Watch"
        else:
            acc_flag = "Clean" if accounting_observed else "Insufficient Data"

        nd_ebitda_val = float(nd_ebitda_for_fund) if (not is_fin_flag and np.isfinite(nd_ebitda_for_fund)) else np.nan
        debt_danger = ((not is_fin_flag and np.isfinite(nd_ebitda_val) and nd_ebitda_val > 3.5)
                       or (np.isfinite(int_cov) and int_cov < 3.0))
        debt_ok = ((np.isfinite(de_ratio) and de_ratio <= 0.90 and np.isfinite(int_cov) and int_cov >= 5.0)
                   if is_fin_flag else (np.isfinite(nd_ebitda_val) and nd_ebitda_val <= 2.2 and np.isfinite(int_cov) and int_cov >= 5.0))
        sell_action, sell_reason = sell_discipline({
            "Price": price, "Fair Value": fair_val, "EV / EBIT": ev_ebit,
            "FCF/EV %": fcf_ev_yield, "Status": status, "Accounting": acc_flag,
            "_risk": {"gates": bool(gates), "debt_danger": bool(debt_danger),
                      "acc_flag": acc_flag, "roic_spread": float(roic_spread),
                      "rf_pct": float(rf_pct), "is_fin": bool(is_fin_flag)},
        })

        roiic_pts = 0 if pd.isna(roiic_pct) else (1 if roiic_pct >= 15.0 else (0 if roiic_pct >= 8.0 else -1))
        gp_pts = (1 if (np.isfinite(roe) and np.isfinite(op_margins) and roe >= 0.16 and op_margins >= 0.15) else (0 if np.isfinite(roe) and roe >= 0.11 else -1)) if is_fin_flag else (1 if (np.isfinite(gp_assets_pct) and np.isfinite(gross_margins) and gp_assets_pct >= 28.0 and gross_margins >= 0.35) else (0 if np.isfinite(gp_assets_pct) and gp_assets_pct >= 16.0 else -1))
        oe_pts = 0 if not np.isfinite(owner_eps) else (-1 if owner_eps <= 0 else (1 if owner_yield >= rf_pct + 1.0 else 0))
        ev_pts = (1 if fcf_ev_yield >= rf_pct + 2.0 else (-1 if fcf_ev_yield < rf_pct - 0.5 else 0)) if is_fin_flag else (1 if (pd.notna(ev_ebit) and ev_ebit <= 16.0 and fcf_ev_yield >= rf_pct) else (-1 if ((pd.notna(ev_ebit) and ev_ebit > 28.0) or fcf_ev_yield < rf_pct - 1.2) else 0))
        cov_pts = -1 if debt_danger else (1 if debt_ok else 0)
        mom_pts = 0 if not np.isfinite(mom_12_1m) else (1 if mom_12_1m >= 10.0 else (-1 if mom_12_1m <= -12.0 else 0))
        cma_pts = 0 if not np.isfinite(asset_growth_pct) else (1 if asset_growth_pct <= 14.0 else (-1 if asset_growth_pct > 25.0 else 0))
        acc_pts = 1 if acc_flag == "Clean" else (0 if acc_flag in ("Watch", "Insufficient Data") else -1)
        de_txt = f"{de_ratio:.2f}x" if np.isfinite(de_ratio) else "N/A"

        inst_breakdown = {
            "Incremental ROIC (ROIIC)": (roiic_pts, f"{roiic_pct:.1f}%" if pd.notna(roiic_pct) else "N/A", "High Compounder" if roiic_pts == 1 else ("Value Creative" if roiic_pts == 0 else "Low Reinvest")),
            ("Underwriting / Fee Power" if is_fin_flag else "Gross Profit / Assets"): (gp_pts, f"OpM {op_margins*100:.1f}%" if is_fin_flag else f"{gp_assets_pct:.1f}% · GM {gross_margins*100:.0f}%", "Pricing Power" if gp_pts == 1 else ("Adequate" if gp_pts == 0 else "Thin Margin")),
            "Owner Earnings / Sh": (oe_pts, f"${owner_eps:.2f} ({owner_yield:.1f}%)" if np.isfinite(owner_eps) else "N/A", "Attractive Yield" if oe_pts == 1 else ("Full Multiple" if oe_pts == 0 and np.isfinite(owner_eps) else ("Negative Cash" if np.isfinite(owner_eps) else "Insufficient Data"))),
            ("Earnings Yield vs 10Y" if is_fin_flag else "EV / EBIT & FCF Yield"): (ev_pts, f"EY {fcf_ev_yield:.1f}% vs {rf_pct:.1f}%" if is_fin_flag else f"{ev_ebit:.1f}x · FCF/EV {fcf_ev_yield:.1f}%" if pd.notna(ev_ebit) else f"FCF/EV {fcf_ev_yield:.1f}%", "Cheap vs EV" if ev_pts == 1 else ("Fair EV" if ev_pts == 0 else "Rich vs Bonds")),
            "Interest Cov. & Leverage": (cov_pts, f"D/E {de_txt} · Cov {int_cov:.1f}x" if is_fin_flag and np.isfinite(int_cov) else (f"D/E {de_txt} · Cov N/A" if is_fin_flag else (f"ND/EB {nd_ebitda_val:.1f}x · Cov {int_cov:.1f}x" if np.isfinite(nd_ebitda_val) and np.isfinite(int_cov) else "Leverage / Coverage N/A")), "Strained" if debt_danger else ("Verified" if debt_ok else "Insufficient Data")),
            "12-1M Price Momentum": (mom_pts, f"{mom_12_1m:+.1f}%", "Positive Trend" if mom_pts == 1 else ("Consolidating" if mom_pts == 0 else "Downtrend Trap")),
            "Asset Discipline (CMA)": (cma_pts, f"{asset_growth_pct:+.1f}%/yr", "Disciplined" if cma_pts == 1 else ("Moderate" if cma_pts == 0 else "Empire Building")),
            "Accounting & Accruals": (acc_pts, f"{acc_flag} (Accr {accruals_pct:+.1f}%)" if np.isfinite(accruals_pct) else acc_flag, acc_flag),
        }

        sec_links = fetch_sec_sub_8k_and_links(cik)
        short_pct = info.get("shortPercentOfFloat")
        short_pct_val = round(float(short_pct) * 100.0, 1) if short_pct else np.nan
        short_days = info.get("shortRatio")
        next_ern = ""
        try:
            cal = tk.calendar
            if isinstance(cal, dict) and cal.get("Earnings Date"):
                ed = cal["Earnings Date"]
                next_ern = str(ed[0])[:10] if isinstance(ed, list) and ed else str(ed)[:10]
        except Exception:
            pass
        map_13f = load_superinvestor_13f_overlap()
        funds_13f = ("Not checked (SEC 13F list unavailable)" if map_13f is None
                     else (", ".join(map_13f.get(ticker, [])) or "None (6 tracked funds)"))
        if sec_links.get("checked") is False:
            flags_8k_txt = "Not checked (SEC 8-K list unavailable)"
        else:
            flags_8k_txt = "; ".join(sec_links.get("flags_8k", [])) or "Clean (No Item 4.01/4.02/5.02)"
        if sec_links.get("high_8k") and sell_action != "Review / Exit Risk":
            sell_action = "Review / Exit Risk"
            sell_reason = f"High-severity SEC 8-K filed: {flags_8k_txt}"

        # Quantitative Institutional Edge & Forensic Radar
        try:
            gaap = fetch_gaap_facts(cik)
        except Exception:
            gaap = {}
        beneish_res = calculate_beneish_m_score({} if is_fin_flag else gaap)
        dupont_res = calculate_dupont_decomposition(roe, roa, de_ratio, op_margins)
        yield_res = calculate_shareholder_yield(div_yield, sec.get("sec_dilution_cagr"), net_debt_val, fcf_conv)
        val_pct_res = calculate_valuation_percentile(tk, gaap, float(price))
        try:
            csuite_res = calculate_csuite_cluster(tk.insider_transactions)
        except Exception:
            csuite_res = calculate_csuite_cluster(None)

        quant_edge_data = {
            "beneish_score": beneish_res["score"],
            "beneish_flag": beneish_res["flag"],
            "beneish_rating": beneish_res["rating"],
            "beneish_summary": beneish_res["summary"],
            "dupont_net_margin": dupont_res["net_margin_pct"],
            "dupont_turnover": dupont_res["asset_turnover"],
            "dupont_multiplier": dupont_res["equity_multiplier"],
            "dupont_calc_roe": dupont_res["calc_roe_pct"],
            "dupont_driver": dupont_res["driver"],
            "dupont_is_leverage_heavy": dupont_res["is_leverage_heavy"],
            "dupont_summary": dupont_res["summary"],
            "dividend_yield": yield_res["div_yield"],
            "buyback_yield": yield_res["buyback_yield"],
            "debt_paydown_yield": yield_res["debt_paydown"],
            "total_yield": yield_res["total_yield"],
            "yield_rating": yield_res["rating"],
            "yield_summary": yield_res["summary"],
            "val_current_multiple": val_pct_res["current_multiple"],
            "val_multiple_type": val_pct_res["multiple_type"],
            "val_5y_low": val_pct_res["low_5y"],
            "val_5y_high": val_pct_res["high_5y"],
            "val_percentile": val_pct_res["percentile"],
            "val_rating": val_pct_res["rating"],
            "val_summary": val_pct_res["summary"],
            "csuite_buys": csuite_res["cluster_count"],
            "csuite_has_buys": csuite_res["has_csuite"],
            "csuite_conviction": csuite_res["conviction"],
            "csuite_summary": csuite_res["summary"],
        }

        q2 = quality_v2(gaap, _s.as_of)

        return {
            "Ticker": ticker,
            "Company": name,
            "Sector": sector,
            "Industry": industry,
            "Cap Tier": cap_tier,
            "Valuation Model": val_model,
            "Bucket": bucket,
            "Composite Score": round(composite, 1),
            "Evidence Coverage %": round(_s.evidence_coverage * 100.0, 1),
            "Pre-Evidence Score": _s.pre_evidence_score,
            "Evidence Adjustment %": round(_s.evidence_adjustment * 100.0, 1),
            "Test Record": test_summary,
            "Forecaster": f_verdict,
            "Action": sell_action,
            "Sell Reason": sell_reason,
            "10-Q Inflection": (f"{sec['q10_warning']}: {sec['q10_summary']}" if sec.get("sec_ok")
                                else "Not checked (SEC XBRL unavailable)"),
            "8-K Red Flags": flags_8k_txt,
            "13F Overlap": funds_13f,
            "Short % Float": short_pct_val,
            "Days to Cover": round(float(short_days), 1) if short_days else np.nan,
            "Next Earnings": next_ern or "TBD",
            "10-K URL": sec_links.get("k10_url", ""),
            "DEF 14A URL": sec_links.get("def14a_url", ""),
            "Strat Pts (/12)": strat_pts,
            "Inst Pts (/20)": inst_pts,
            "Moat Pillars (/5)": moat_count,
            "Price": round(float(price), 2),
            "Fair Value": round(float(fair_val), 2),
            "Fair Value Methods": _s.fair_value_methods,
            "Growth Inputs": _s.fair_value_growth,
            "_risk": {"gates": bool(gates), "debt_danger": bool(debt_danger),
                      "acc_flag": acc_flag, "roic_spread": float(roic_spread),
                      "rf_pct": float(rf_pct), "is_fin": bool(is_fin_flag)},
            "Analyst Target": analyst_target,
            "Safe Buy / Stop": safe_buy,
            "Fair Value Gap %": (_s.fair_gap_pct if np.isfinite(_num(_s.fair_gap_pct)) else np.nan),
            "Buy Zone Gap %": (round(diff_pct, 1) if np.isfinite(_num(diff_pct)) else np.nan),
            "Status": status,
            "P/E": round(pe_val, 1) if np.isfinite(pe_val) else np.nan,
            "P/B": round(pb_val, 2) if np.isfinite(pb_val) else np.nan,
            "EV / EBIT": ev_ebit,
            "Ohlson O": sec.get("ohlson_o", np.nan),
            "F-Score (0-9)": sec.get("f_score", np.nan),
            "FCF/EV %": fcf_ev_yield,
            "ROE %": round(roe * 100, 1),
            "3Y Revenue Growth %": (round(float(_num(sec.get("rev_cagr_3y"))) * 100.0, 1)
                                    if np.isfinite(_num(sec.get("rev_cagr_3y"))) else np.nan),
            "ROIC Spread %": round(roic_spread, 1),
            "ROIIC %": roiic_pct,
            "GP/Assets %": gp_assets_pct,
            # Accruals were computed and used by a test but never shown, so the
            # frozen four-signal method had no accruals number on the scan rows.
            "Accruals %": sec.get("accruals_pct", np.nan),
            "Owner EPS": owner_eps,
            "Interest Cov": int_cov,
            "12-1M Mom %": mom_12_1m,
            "Asset Gr %": asset_growth_pct,
            "Accounting": acc_flag,
            "Cash Conv %": fcf_conv_pct,
            "Altman Z": sec["altman_z"],
            "SEC SBC %": sec["sec_sbc_ocf"],
            "3Y Vol %": round(vol_3y, 1),
            "Beta": round(beta, 2),
            "Div Yield %": round(div_yield, 2),
            "52W Pos %": round(pos_52w, 0),
            "52W High": round(float(hi_52), 2),
            "52W Low": round(float(lo_52), 2),
            "200-DMA": round(float(dma_200), 2),
            "200 Trend": trend_200,
            "Up/Dn Vol": up_dn_vol_ratio,
            "Insider Signal": f_ins_txt,
            "Beneish M-Score": beneish_res["score"],
            "Beneish Flag": beneish_res["flag"],
            "DuPont Driver": dupont_res["driver"],
            "Shareholder Yield %": yield_res["total_yield"],
            "5Y Val Percentile": val_pct_res["percentile"],
            "C-Suite Buys": csuite_res["cluster_count"],
            "Quant Edge": quant_edge_data,
            "Country": country,
            "Is International": "Yes" if is_adr else "No",
            "Currency Note": ccy_note,
            "Gates": ", ".join(gates) if gates else "PASS",
            "Quality Score": q2["score"],
            "Quality Gate": q2["gate_txt"],
            "Quality Parts": q2["parts"],
            "Test Breakdown": test_scores,
            "Test Detail Breakdown": _s.test_detail_rows(),
            "Forecaster Breakdown": forecaster_breakdown,
            "Institutional Breakdown": inst_breakdown,
            "Data Quality / Missing Inputs": "; ".join([
                label for ok, label in [
                    (not np.isfinite(roe), "ROE unavailable"),
                    (not np.isfinite(roa), "ROA unavailable"),
                    (not np.isfinite(net_inc), "Net income unavailable"),
                    (not np.isfinite(fcf), "FCF unavailable"),
                    (not np.isfinite(total_debt), "Debt unavailable"),
                    (not np.isfinite(total_cash), "Cash unavailable"),
                    (not np.isfinite(ebitda), "EBITDA unavailable"),
                    (not np.isfinite(eps_growth), "EPS growth unavailable"),
                    (not np.isfinite(rev_growth), "Revenue growth unavailable"),
                    (not np.isfinite(gross_margins), "Gross margin unavailable"),
                    (not np.isfinite(op_margins), "Operating margin unavailable"),
                    (not np.isfinite(payout_ratio), "Payout ratio unavailable"),
                    (not np.isfinite(dma_200), "200-DMA unavailable (<200 sessions)"),
                    (not np.isfinite(int_cov), "Interest coverage unavailable (not estimated)"),
                    (not np.isfinite(roiic_pct), "ROIIC unavailable (SEC filing data missing)"),
                    (not np.isfinite(gp_assets_pct), "Gross profit/assets unavailable"),
                    (not np.isfinite(owner_eps), "Owner earnings unavailable"),
                    (not np.isfinite(mom_12_1m), "12-1 momentum unavailable"),
                    (not np.isfinite(asset_growth_pct), "Asset growth unavailable"),
                    (not np.isfinite(accruals_pct), "Accruals unavailable"),
                    (not np.isfinite(ar_gap), "Receivables gap unavailable"),
                ] if ok
            ]) or "No key missing inputs detected",
            "_ret_tail": ret_tail,
            "_fundamentals": asdict(_fund),
        }
    except Exception:
        return None

def analyze_single_ticker(ticker: str, cik_map: dict, meta_map: dict | None = None, pace: bool = False) -> dict | None:
    sym = ticker.strip().upper().replace(".", "-")
    if not sym:
        return None
    meta = (meta_map or {}).get(sym, {})
    if not meta and sym in GLOBAL_ADR_META:
        meta = GLOBAL_ADR_META[sym]
    res = _cached_audit_ticker(
        sym,
        cik_map.get(sym, ""),
        meta.get("Company", ""),
        meta.get("Sector", ""),
        meta.get("Industry", ""),
        meta.get("Country", ""),
        SCORING_VERSION,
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
    core_pool = df[df["Bucket"] == "Core Quality"].drop_duplicates(subset=["Industry"], keep="first")
    selected = core_pool.head(10).copy()

    if len(selected) < 10:
        used_industries = set(selected["Industry"].tolist())
        used_tickers = set(selected["Ticker"].tolist())
        tac_pool = df[
            (~df["Ticker"].isin(used_tickers)) & (~df["Industry"].isin(used_industries))
        ].drop_duplicates(subset=["Industry"], keep="first")
        needed = 10 - len(selected)
        selected = pd.concat([selected, tac_pool.head(needed)], ignore_index=True)

    if selected.empty:
        selected = df.head(10).copy()

    vol = selected["3Y Vol %"].fillna(30.0).clip(lower=12.0)
    selected["Raw_W"] = selected["Composite Score"].fillna(0) / vol
    total_w = selected["Raw_W"].sum()
    selected["Weight"] = (selected["Raw_W"] / total_w) if total_w > 0 else (1.0 / len(selected))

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

    # When the 25% sector cap cannot be met (fewer than 4 sectors in the pool)
    # the loop above gives up with part of the budget unallocated. Scale the
    # weights back to 100% so the table does not hide half the money.
    weight_sum = selected["Weight"].sum()
    if 0 < weight_sum < 1.0 - 1e-6:
        selected["Weight"] = selected["Weight"] / weight_sum
    selected["Weight %"] = (selected["Weight"] * 100).round(1)
    selected["Alloc ($)"] = (selected["Weight"] * budget).round(2)
    selected["Shares"] = (selected["Alloc ($)"] / selected["Price"].replace(0, np.nan)).round(4)
    return selected[[
        "Ticker",
        "Composite Score",
        "Evidence Coverage %",
        "Price",
        "Safe Buy / Stop",
        "Status",
        "Action",
        "Sell Reason",
        "Forecaster",
        "Test Record",
        "Bucket",
        "Alloc ($)",
        "Weight %",
        "Shares",
        "Industry",
        "Company",
        "Sector",
        "Rank",
        "EV / EBIT",
        "ROIIC %",
        "12-1M Mom %",
        "Accounting",
        "52W High",
        "52W Low",
        "200-DMA",
        "200 Trend",
        "10-Q Inflection",
        "8-K Red Flags",
        "13F Overlap",
        "Short % Float",
        "Next Earnings",
        "Currency Note",
        "10-K URL",
        "DEF 14A URL",
        "Quant Edge",
        "Test Breakdown",
        "Test Detail Breakdown",
        "Forecaster Breakdown",
        "Institutional Breakdown",
        "Data Quality / Missing Inputs",
        "_ret_tail",
    ]]

def live_sector_pe_table(df: pd.DataFrame) -> dict:
    """Median P/E per sector from this scan. A sector with too few names keeps the table."""
    out = {}
    if df is None or df.empty or "Sector" not in df.columns or "P/E" not in df.columns:
        return out
    for sector, grp in df.groupby("Sector"):
        pe = pd.to_numeric(grp["P/E"], errors="coerce")
        pe = pe[pe > 0].dropna()
        if len(pe) >= MIN_SECTOR_PE_NAMES:
            out[str(sector)] = round(float(pe.median()), 2)
    return out


def reprice_row_values(row, sector_pe) -> dict:
    """The fields that change when one row is re-priced with a sector median P/E."""
    get = getattr(row, "get", None)
    fund = get("_fundamentals") if callable(get) else None
    risk = get("_risk") if callable(get) else None
    if not isinstance(fund, dict) or not isinstance(risk, dict):
        return {}
    try:
        s = score_stock(Fundamentals(**fund), sector_pe=sector_pe)
    except Exception:
        return {}
    rf_val = _num(risk.get("rf_pct"))
    if not np.isfinite(rf_val):
        rf_val = _num(current_rf_pct(), 0.0)
    act, why = sell_discipline({
        "Price": get("Price"), "Fair Value": s.fair_value,
        "EV / EBIT": get("EV / EBIT"), "FCF/EV %": get("FCF/EV %"),
        "Status": s.status, "Accounting": get("Accounting"),
        "_risk": {**risk, "rf_pct": rf_val},
    })
    return {"Fair Value": s.fair_value, "Safe Buy / Stop": s.safe_buy,
            "Fair Value Gap %": s.fair_gap_pct, "Buy Zone Gap %": s.diff_pct,
            "Status": s.status, "Valuation Model": s.val_model,
            "Fair Value Methods": s.fair_value_methods,
            "Growth Inputs": s.fair_value_growth,
            "Action": act, "Sell Reason": why}


def apply_live_sector_pe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Re-price every row with the live sector P/E of this scan.

    The audit is cached per ticker and cannot see its peers. This second pass reads
    the saved inputs (`_fundamentals`), recomputes the valuation with the sector
    median, and rebuilds every field that comes from it.
    """
    table = live_sector_pe_table(df)
    if not table or "_fundamentals" not in df.columns:
        return df, table
    out = df.copy()
    changed = 0
    for i, row in out.iterrows():
        fund = row.get("_fundamentals")
        if not isinstance(fund, dict):
            continue
        # Rows cached before the risk flags existed keep their own sell action.
        risk = row.get("_risk")
        if not isinstance(risk, dict):
            continue
        sector = str(row.get("Sector") or fund.get("sector") or "")
        if sector not in table:
            continue
        upd = reprice_row_values(row, table[sector])
        if not upd:
            continue
        for key, val in upd.items():
            out.at[i, key] = val
        changed += 1
    return out, table


def compute_portfolio_diversity(top10_df: pd.DataFrame) -> dict:
    if top10_df is None or top10_df.empty:
        return {"rating": "Concentrated", "summary": "No portfolio holdings selected.", "avg_corr": None}
    sec_sums = top10_df.groupby("Sector")["Weight %"].sum()
    n_sec = int(top10_df["Sector"].nunique())
    n_ind = int(top10_df["Industry"].nunique())
    max_sec = str(sec_sums.idxmax()) if not sec_sums.empty else "Other"
    max_wt = float(sec_sums.max()) if not sec_sums.empty else 0.0

    corrs = []
    if "_ret_tail" in top10_df.columns:
        series_list = [r for r in top10_df["_ret_tail"].tolist() if isinstance(r, list) and len(r) >= 20]
        for i in range(len(series_list)):
            for j in range(i + 1, len(series_list)):
                n = min(len(series_list[i]), len(series_list[j]))
                if n >= 20:
                    a = np.array(series_list[i][-n:], dtype=float)
                    b = np.array(series_list[j][-n:], dtype=float)
                    if np.std(a) > 1e-9 and np.std(b) > 1e-9:
                        c = float(np.corrcoef(a, b)[0, 1])
                        if np.isfinite(c):
                            corrs.append(c)
    avg_corr = round(float(np.mean(corrs)), 2) if corrs else None
    corr_high = (avg_corr is not None and avg_corr > 0.55)
    rating = "Well Diversified" if (n_sec >= 4 and max_wt <= 25.5 and not corr_high) else ("Moderate Overlap" if (n_sec >= 3 and max_wt <= 35.0) else "Concentrated")
    corr_txt = f" · Pairwise Corr {avg_corr:.2f}" if avg_corr is not None else ""
    summary = f"{n_sec} sectors · {n_ind} industries · Max {max_sec} ({max_wt:.1f}%){corr_txt}"
    return {"rating": rating, "summary": summary, "avg_corr": avg_corr}

def build_industry_top10_df(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ind, grp in df.groupby("Industry"):
        top_ind = grp.sort_values(
            by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
            ascending=[False, False, False],
        ).head(10).copy()
        top_ind.insert(0, "Ind Rank", range(1, len(top_ind) + 1))
        rows.append(top_ind)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)

def get_top_passers_for_test(df: pd.DataFrame, test_name: str, top_n: int = 3) -> pd.DataFrame:
    temp = df.copy()
    def _pts(d):
        if not isinstance(d, dict):
            return 0
        v = d.get(test_name, 0)
        return 0 if v is None else v
    temp["Test Pts"] = temp["Test Breakdown"].apply(_pts)
    passers = temp[temp["Test Pts"] >= 1].sort_values(
        by=["Test Pts", "Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
        ascending=[False, False, False, False],
    ).head(top_n).copy()
    passers["Test Rating"] = passers["Test Pts"].map({2: "Full (2/2)", 1: "Part (1/2)"})
    passers.insert(0, "Test Rank", range(1, len(passers) + 1))
    return passers

# The tests shown on the Test Leaders page. Each one is a rank inside today's
# scan, so a quiet market and a cheap market score the same. A test with no
# proven edge in our two test universes is not listed; the note says where each
# one came from.
LEADER_TESTS: list = [
    # Every entry names the tested version in reports/factor_lab.csv. The page
    # reads the measured numbers from that file at run time, so nothing here can
    # drift away from the evidence.
    {"name": "Value + quality trio", "tested": "Piotroski + shareholder yield + low PEG",
     "note": "Piotroski's checks, cash paid to owners, and a low price against earnings. "
             "The strongest result in the search, but weak in mid-caps. PEG is not computed "
             "in this app, so P/E stands in for it.",
     "parts": [("_pio", True, "Piotroski"), ("Shareholder Yield %", True, "Shareholder yield %"),
               ("P/E", False, "P/E")]},
    {"name": "Fama-French value", "tested": "book/market",
     "note": "Low price against book value. The classic value test that most funds run.",
     "parts": [("P/B", False, "P/B")]},
    {"name": "Graham value", "tested": "book/market + earnings yield",
     "note": "Cheap against the assets and cheap against the earnings at the same time.",
     "parts": [("P/B", False, "P/B"), ("P/E", False, "P/E")]},
    {"name": "Shareholder yield", "tested": "shareholder yield",
     "note": "Dividends plus buybacks over market value. Of the 14 configurations fixed in "
             "advance, this one has the best weaker side of the two test universes.",
     "parts": [("Shareholder Yield %", True, "Shareholder yield %")]},
    {"name": "Value index blend", "tested": "book/market + earnings yield + shareholder yield",
     "note": "Book, earnings and cash returned, blended the way a value index does it.",
     "parts": [("P/B", False, "P/B"), ("P/E", False, "P/E"),
               ("Shareholder Yield %", True, "Shareholder yield %")]},
    {"name": "Cash machine", "tested": "free cash flow/assets + gross margin",
     "note": "Free cash flow against price, and profit that arrives as cash. The tested "
             "version used cash flow over assets with gross margin, so this is close, not identical.",
     "parts": [("FCF/EV %", True, "FCF / EV %"), ("Cash Conv %", True, "Cash conversion %")]},
    {"name": "Low accruals", "tested": "accruals",
     "note": "Profit that shows up as cash instead of accounting entries. Measured here from "
             "the cash side, so a high conversion rate means low accruals.",
     "parts": [("Cash Conv %", True, "Cash conversion %")]},
    {"name": "Safe balance sheet", "tested": "Ohlson O + Altman Z",
     "note": "Two independent tests of trouble ahead, one from the 1980 Ohlson model and one "
             "from Altman. Both need a split balance sheet, so some filers have no value.",
     "parts": [("Ohlson O", False, "Ohlson O"), ("Altman Z", True, "Altman Z")]},
    {"name": "Piotroski F-score", "tested": "Piotroski",
     "note": "Nine checks of a company getting stronger. Weak on its own; useful inside a "
             "value screen.",
     "parts": [("_pio", True, "Piotroski")]},
    {"name": "Cheap growth", "tested": "earnings yield + gross profit/assets",
     "note": "A low price with the business still earning well. Growth at a fair price.",
     "parts": [("P/E", False, "P/E"), ("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Quality minus junk", "tested": "Quality minus Junk (AQR): profit, safety",
     "note": "Profitability plus safety, the AQR idea. Shown because funds run it.",
     "parts": [("GP/Assets %", True, "Gross profit / assets %"),
               ("Altman Z", True, "Altman Z"), ("Ohlson O", False, "Ohlson O")]},
    {"name": "Fama-French profitability (RMW)", "tested": "gross profit/assets",
     "note": "Gross profit over assets. Real in the literature, negative in our sample.",
     "parts": [("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Fama-French momentum", "tested": "momentum 12-1",
     "note": "Price gain over the past year, skipping the last month.",
     "parts": [("12-1M Mom %", True, "12-1 month momentum %")]},
    {"name": "Low volatility", "tested": "low volatility",
     "note": "Quiet stocks, measured over three years.",
     "parts": [("3Y Vol %", False, "3Y volatility %")]},
    {"name": "Near 52-week high", "tested": "near 52w high",
     "note": "Price close to its high for the year.",
     "parts": [("52W Pos %", True, "52-week position %")]},
    {"name": "Magic Formula", "tested": "Magic Formula (Greenblatt): EBIT/EV + ROC",
     "note": "Greenblatt's screen: cheap on earnings and high return on capital.",
     "parts": [("P/E", False, "P/E"), ("GP/Assets %", True, "Gross profit / assets %")]},
    {"name": "Low asset growth", "tested": "low asset growth",
     "note": "Companies that grow their balance sheet slowly.",
     "parts": [("Asset Gr %", False, "Asset growth %")]},
]


def _leader_pio(row) -> float:
    """Piotroski's F-score, 0 to 9, from the filing. No score, no value.

    This used to multiply a 0/1/2 opinion by 4.5, which printed 9.00 for a
    company with a weak score. The real nine-check number is computed from the
    filing and carried in the row as "F-Score (0-9)".
    """
    if not hasattr(row, "get"):
        return np.nan
    v = _num(row.get("F-Score (0-9)"))
    return v if np.isfinite(v) and 0 <= v <= 9 else np.nan


@st.cache_data(ttl=600, show_spinner=False)
def app_figures() -> dict:
    """The one headline file: data/figures.json, written by tools/build_figures.py.

    Every number the page quotes comes from here, so a caption and a report
    cannot disagree. An empty dict means the file is missing or stale; the
    data check fails on that, and the page then says so instead of guessing.
    """
    path = Path(__file__).resolve().parent / "data" / "figures.json"
    try:
        data = json.loads(path.read_text())
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


@st.cache_data(ttl=1800, show_spinner=False)
def leader_measurements() -> dict:
    """{tested label: (large-cap spread, mid-cap spread)} from the last full run.

    The page quotes these numbers instead of carrying its own copy, so a caption
    can never say something the reports do not.
    """
    out: dict = {}
    for fname, slot in (("factor_lab.csv", 0), ("factor_lab_mid.csv", 1)):
        path = Path(__file__).resolve().parent / "reports" / fname
        try:
            d = pd.read_csv(path)
        except Exception:
            continue
        for _, r in d.iterrows():
            label = str(r.get("label", ""))
            val = _num(r.get("spread"))
            big, mid = out.get(label, (np.nan, np.nan))
            out[label] = (val, mid) if slot == 0 else (big, val)
    return out


def _leader_pct(series: pd.Series, higher: bool) -> pd.Series:
    r = pd.to_numeric(series, errors="coerce").rank(pct=True) * 100.0
    return r if higher else 100.0 - r


def leader_tables(df: pd.DataFrame, top_n: int = 5, board_n: int = 10):
    """(per-test top n, overlap board, count of tests per name).

    Every test is a mean of percentiles inside today's scan, so a name is only
    scored when it has every number the test needs.
    """
    if df is None or df.empty:
        return [], pd.DataFrame(), pd.Series(dtype=int)
    work = df.copy()
    work["_pio"] = work.apply(_leader_pio, axis=1)
    per_test, listed = [], {}
    for spec in LEADER_TESTS:
        score_parts = []
        for col, higher, _label in spec["parts"]:
            if col not in work.columns:
                score_parts = []
                break
            score_parts.append(_leader_pct(work[col], higher))
        if not score_parts:
            continue
        score = pd.concat(score_parts, axis=1).mean(axis=1, skipna=False)
        work["_score"] = score
        got = work[work["_score"].notna()]
        # A percentile rank on a handful of names means nothing. Eight is the floor.
        if len(got) < 8:
            continue
        top = got.nlargest(top_n, "_score")
        board = got.nlargest(min(board_n, len(got)), "_score")
        for t in board["Ticker"].astype(str):
            listed.setdefault(t, []).append(spec["name"])
        rows = []
        for i, (_, r) in enumerate(top.iterrows(), start=1):
            why = " · ".join(f"{label} {_fmt_value(_num(r.get(col)), '')}".replace("  ", " ")
                            for col, _h, label in spec["parts"])
            rows.append({"Rank": i, "Ticker": r.get("Ticker"), "Company": r.get("Company"),
                         "Price": r.get("Price"), "Score": round(float(r["_score"]), 0),
                         "What the test sees": why, "Status": r.get("Status")})
        meas = leader_measurements()
        big, mid = meas.get(spec.get("tested", ""), (np.nan, np.nan))
        if np.isfinite(big) and np.isfinite(mid):
            proof = (f"Tested as **{spec['tested']}**: {big:+.1f} points a year in large caps, "
                     f"{mid:+.1f} in mid-caps, after costs.")
            verdict = "kept" if (big > 0 and mid > 0) else "no edge"
        else:
            proof = f"Tested as **{spec.get('tested', 'this test')}**: no reading found in the reports."
            verdict = "unmeasured"
        per_test.append({"name": spec["name"], "note": spec["note"], "rows": pd.DataFrame(rows),
                         "proof": proof, "verdict": verdict,
                         "big": big, "mid": mid})
    counts = pd.Series({t: len(v) for t, v in listed.items()}).sort_values(ascending=False)
    board_rows = []
    for ticker, names in listed.items():
        if len(names) < 2:
            continue
        r = work[work["Ticker"].astype(str) == ticker]
        if r.empty:
            continue
        r = r.iloc[0]
        board_rows.append({"Ticker": ticker, "Company": r.get("Company"), "Tests": len(names),
                           "Which tests": ", ".join(names[:6]) + (" …" if len(names) > 6 else ""),
                           "Price": r.get("Price"), "Composite Score": r.get("Composite Score"),
                           "Status": r.get("Status"), "Action": r.get("Action"),
                           "P/B": r.get("P/B"), "Shareholder Yield %": r.get("Shareholder Yield %"),
                           "FCF/EV %": r.get("FCF/EV %"), "Altman Z": r.get("Altman Z"),
                           "Ohlson O": r.get("Ohlson O"), "ROIC Spread %": r.get("ROIC Spread %")})
    board = pd.DataFrame(board_rows).sort_values(
        by=["Tests", "Composite Score"], ascending=[False, False]) if board_rows else pd.DataFrame()
    return per_test, board, counts


def _lean(value, kind: str) -> str:
    """An arrow and two words for one number, so the table reads without a key."""
    v = _num(value)
    if not np.isfinite(v):
        return "no data"
    if kind == "pb":
        return "▼ cheap" if v <= 1.5 else ("→ fair" if v <= 3 else "▲ rich")
    if kind == "yield":
        return "▲ strong" if v >= 4 else ("→ ok" if v >= 2 else "▼ weak")
    if kind == "fcf":
        return "▲ strong" if v >= 5 else ("→ ok" if v >= 2 else "▼ weak")
    if kind == "z":
        return "▲ safe" if v >= 3 else ("→ watch" if v >= 1.8 else "▼ risky")
    if kind == "o":
        return "▲ safe" if v <= -3 else ("→ watch" if v <= -1 else "▼ risky")
    if kind == "roic":
        return "▲ above cost" if v >= 0 else "▼ below cost"
    return ""


def _name_profile(df: pd.DataFrame, ticker: str) -> pd.Series:
    """How one name ranks inside today's scan on six numbers, 0 to 100."""
    if df is None or df.empty or "Ticker" not in df.columns:
        return pd.Series(dtype=float)
    specs = [("P/B", False, "Cheap on book"), ("Shareholder Yield %", True, "Cash to owners"),
             ("FCF/EV %", True, "Free cash flow"), ("Altman Z", True, "Safety (Altman)"),
             ("Ohlson O", False, "Safety (Ohlson)"), ("ROIC Spread %", True, "Return on capital")]
    out = {}
    for col, higher, label in specs:
        if col not in df.columns:
            continue
        pct = _leader_pct(df[col], higher)
        match = df.index[df["Ticker"].astype(str) == ticker]
        if len(match) == 0:
            continue
        v = pct.loc[match[0]]
        if pd.notna(v):
            out[label] = float(v)
    return pd.Series(out)


def _fig_text(fig: dict, key: str) -> str:
    """One headline number as text, or a dash when the file has no value."""
    v = fig.get(key)
    if isinstance(v, float) and not np.isfinite(v):
        return "—"
    if isinstance(v, float):
        return f"{v:,.1f}"
    if isinstance(v, int):
        return f"{v:,}"
    return "—" if v is None else str(v)


def _fig_p(fig: dict, key: str) -> str:
    """A probability as two decimals: a p of 0.24 must not print as 0.2."""
    v = fig.get(key)
    if isinstance(v, (int, float)) and np.isfinite(v):
        return f"{float(v):.2f}"
    return "—"


def _plain_test_line(block: dict) -> str:
    """One line a new user can read without knowing any finance words."""
    big, mid = _num(block.get("big")), _num(block.get("mid"))
    start = f"**In one line:** {block.get('note', '')}"
    if not (np.isfinite(big) and np.isfinite(mid)):
        return start
    if block.get("verdict") == "kept":
        end = (f" It beat the average member by {big:+.1f} points a year in large caps and "
               f"{mid:+.1f} in mid-caps.")
    elif big > 0:
        end = (f" It worked in large caps ({big:+.1f}) but not in mid-caps ({mid:+.1f}).")
    else:
        end = (f" It did not beat the average member ({big:+.1f} large caps, {mid:+.1f} mid-caps).")
    return start + end


def _name_verdict(row, prof: pd.Series) -> str:
    """Three short sentences about one name: price, safety, and what to do."""
    parts = []
    price, fair = _num(row.get("Price")), _num(row.get("Fair Value"))
    if np.isfinite(price) and np.isfinite(fair) and fair > 0:
        gap = (price / fair - 1) * 100
        side = "below" if gap < 0 else "above"
        parts.append(f"It trades {abs(gap):.0f}% {side} our fair value of ${fair:,.0f}.")
    else:
        parts.append("We have no fair value for it today.")
    z, o = _num(row.get("Altman Z")), _num(row.get("Ohlson O"))
    if np.isfinite(z) and np.isfinite(o):
        parts.append(f"Two bankruptcy tests: Altman {z:.1f} and Ohlson {o:.1f} "
                     f"({_lean(z, 'z').strip()}, {_lean(o, 'o').strip()}).")
    else:
        parts.append("At least one bankruptcy test is missing, so safety is unknown.")
    if not prof.empty:
        best = prof.idxmax()
        worst = prof.idxmin()
        parts.append(f"Its strongest rank today is {best.lower()} ({prof[best]:.0f} of 100) and its "
                     f"weakest is {worst.lower()} ({prof[worst]:.0f}). Studying it means checking "
                     f"why the weakest number is weak.")
    else:
        parts.append("It has too few numbers today to rank, so look at the missing fields first.")
    return " ".join(parts)


def _render_forward_record() -> None:
    """The alerts we made, and the bar they must clear. Nothing is claimed early."""
    path = Path(__file__).resolve().parent / "reports" / "alerts.csv"
    st.markdown("#### The forward record")
    if not path.exists():
        st.caption("No alert log yet. The scorecard writes reports/alerts.csv after each scan.")
        return
    try:
        d = pd.read_csv(path)
    except Exception:
        st.caption("The alert file could not be read. Run tools/score_alerts.py.")
        return
    fig = app_figures()
    st.caption(f"{_fig_text(fig, 'alert_buy_count')} buy alerts and "
               f"{_fig_text(fig, 'alert_sell_count')} sell alerts are logged over "
               f"{_fig_text(fig, 'alerts_logged_days')} scan day(s). A horizon is shown only when "
               "at least 10 signals have finished, so the table stays empty until enough time "
               "passes. The bar was fixed in reports/alerts.md before any answer arrived: "
               "above zero, and at least 55% beating the scan average.")
    if d is not None and not d.empty and "status" in d.columns:
        st.dataframe(d, width="stretch", hide_index=True)
    st.caption("Read the full report in reports/alerts.md. A draw is not a reason to change the "
               "method: only the bar decides.")


DISCLAIMER = ("This is a research tool, not investment advice. It does not know your "
              "situation, your taxes or your debts. Past results do not repeat, and a "
              "measured spread is not a promise.")


def render_whole_record() -> None:
    """One page with the whole record: every year, every failed check, no claims."""
    path = Path(__file__).resolve().parent / "data" / "record.json"
    st.markdown("### The whole record")
    st.caption("Every year we tested, every check that failed, and what the forward record "
               "says so far. Nothing here is a promise. If a number looks bad, it stays.")
    if not path.exists():
        st.info("The record file is missing. Run tools/record_report.py to build it.")
        return
    try:
        rec = json.loads(path.read_text())
    except Exception:
        st.warning("The record file could not be read. Run tools/record_report.py.")
        return

    frozen = rec.get("frozen", {})
    if frozen:
        st.markdown(f"#### The frozen method: {frozen.get('method', 'unknown')}")
        st.caption(f"{frozen.get('parts', '')}. Frozen on {frozen.get('date', 'unknown')}. "
                   f"It adds {frozen.get('large_cap', 0):+.1f} points a year in large caps and "
                   f"{frozen.get('mid_cap', 0):+.1f} on mid-caps, and beats the average member in "
                   f"{frozen.get('years_beaten', '?')} years. That is the compounded figure; the "
                   f"yearly rows below average higher. After six tests the chance it is luck "
                   f"is p {frozen.get('p_after_six', float('nan')):.2f}.")

    years = pd.DataFrame(rec.get("years", []))
    if not years.empty:
        st.markdown("#### Year by year")
        st.caption("Basket is what the method earned that year. Member is the average stock in "
                   "the same index. Spread is the difference, after costs.")
        st.dataframe(years.rename(columns={"year": "Year", "basket": "Basket % (before cost)",
                                           "cost": "Cost pts", "net": "Basket % (after cost)",
                                           "member": "Member %", "spread": "Spread pts",
                                           "beaten": "Beat member"}),
                     width="stretch", hide_index=True,
                     column_config={"Basket % (before cost)": st.column_config.NumberColumn(format="%.2f"),
                                    "Cost pts": st.column_config.NumberColumn(format="%.2f"),
                                    "Basket % (after cost)": st.column_config.NumberColumn(format="%.2f"),
                                    "Member %": st.column_config.NumberColumn(format="%.2f"),
                                    "Spread pts": st.column_config.NumberColumn(format="%+.2f")})
        won = int(years["beaten"].sum())
        mean_row = float(pd.to_numeric(years["spread"], errors="coerce").mean())
        st.caption(f"Each row adds up: basket after cost minus member equals the spread. "
                   f"The rows average {mean_row:+.1f} points a year. The headline below "
                   f"compounds the {len(years)} years instead, which gives a lower number.")
        st.caption(f"It beat the average member in {won} of {len(years)} years. "
                   "A method that wins a small majority of years is not a sure thing; it is a "
                   "small edge.")

    checks = pd.DataFrame(rec.get("checks", []))
    if not checks.empty:
        st.markdown("#### The checks, including the ones it fails")
        st.caption("Pass, fail or partial is the result of a test fixed before it ran. "
                   "A partial is not a pass.")
        st.dataframe(checks.rename(columns={"name": "Check", "result": "Result",
                                            "detail": "What it showed"}),
                     width="stretch", hide_index=True)

    failed = pd.DataFrame(rec.get("failed_tests", []))
    if not failed.empty:
        st.markdown("#### Tests that did not work")
        st.caption("Published ideas that failed in at least one of our two test universes. "
                   "They stay on the page so you can see what we tried.")
        st.dataframe(failed, width="stretch", hide_index=True)

    fwd = rec.get("forward", {})
    if fwd:
        st.markdown("#### The forward record")
        st.caption(f"{fwd.get('buy_alerts', 0)} buy alerts and {fwd.get('sell_alerts', 0)} sell "
                   f"alerts over {fwd.get('days', 0)} scan day(s). "
                   f"Finished at 12 months: {fwd.get('finished_12m', 0)}. "
                   f"Verdict: {fwd.get('verdict', 'too early')}. The bar was fixed in advance.")

    st.markdown("#### What would change our mind")
    st.markdown("- Two years of forward record that clears the bar written in reports/decisions.md.\n"
                "- A point-in-time fundamentals feed, so the backtest uses only what was public "
                "on each date.\n"
                "- A different result in a market we have not tested, such as a non-US index.")
    st.caption(f"Built {rec.get('generated', 'unknown')} from {rec.get('panel_rows', 0):,} "
               f"company-years. The long form is reports/record.md.")
    st.caption(f"⚠️ {DISCLAIMER}")


def render_scan_changes() -> None:
    """What moved since the previous saved scan, with the reasons a diff can mislead."""
    helper = _helper("scan_diff")
    st.markdown("#### What changed since the last scan")
    if helper is None:
        st.caption("The change helper is missing (tools/scan_diff.py).")
        return
    try:
        older, newer = helper.last_two_days(Path(__file__).resolve().parent / "cache" / "scan_log.csv")
    except Exception as exc:
        st.caption(f"The scan log could not be read: {exc}")
        return
    if older is None or getattr(older, "empty", True) or newer is None or newer.empty:
        st.caption("Only one scan day is saved so far. A comparison needs two days.")
        return
    diff = helper.compute_scan_diff(older, newer)
    if getattr(diff, "empty", True):
        st.caption("No meaningful change between the two saved scans.")
        return
    # Two honest warnings: a smaller scan and a new scoring version both look
    # like changes but are not company news.
    old_n, new_n = len(older), len(newer)
    if new_n < old_n * 0.9:
        st.warning(f"The newer scan covers {new_n} names against {old_n} before. Some "
                   "'dropped' rows are only names the smaller run did not reach.")
    def _one_version(frame) -> str:
        """The scoring version of a saved scan, as plain text or an empty string."""
        try:
            col = frame.get("Version")
            if col is None:
                return ""
            vals = pd.Series(col).dropna().astype(str).unique()
            return str(vals[0]) if len(vals) else ""
        except Exception:
            return ""

    old_v, new_v = _one_version(older), _one_version(newer)
    if old_v and new_v and old_v != new_v:
        st.warning(f"The scoring version changed ({old_v} to {new_v}), so part of a score move "
                   "is the new version, not the company.")
    st.caption(f"{len(diff)} changes. Score moves of 5 points or more, status and bucket "
               "changes, fair value gaps of 10 points or more, price moves of 5% or more, "
               "new names and dropped names.")
    st.dataframe(diff.head(200), width="stretch", hide_index=True)
    if len(diff) > 200:
        st.caption(f"Showing the first 200 of {len(diff)}. The full list is in "
                   "reports/scan_changes.md.")


def render_formula_screen(df: pd.DataFrame) -> None:
    """Let the user write a rule, show what it means, then show the names."""
    helper = _helper("formula")
    if helper is None or df is None or df.empty:
        return
    with st.expander("🔧 Custom screen: write your own rule", expanded=False):
        st.caption("Combine any number the scan already shows. Use [brackets] when a name has "
                   "a space or a slash, for example [P/B] < 1.5 and [Composite Score] > 70.")
        examples = helper.example_formulas()
        st.caption("Examples: " + " · ".join(f"`{e}`" for e in examples))
        text = st.text_input("Your rule", key="custom_formula_text",
                             placeholder=examples[0] if examples else "[P/B] < 1.5")
        if not text.strip():
            return
        ok, message = helper.validate_formula(text)
        if not ok:
            st.error(f"That rule cannot run: {message}")
            return
        try:
            filtered = helper.apply_formula(df, text)
        except Exception as exc:
            st.error(f"That rule cannot run: {exc}")
            return
        st.caption(helper.explain_formula(text))
        if filtered.empty:
            st.info("No name in today's scan passes this rule.")
            return
        st.success(f"{len(filtered)} of {len(df)} names pass.")
        cols = [c for c in ("Ticker", "Composite Score", "Status", "Price", "P/B", "P/E",
                            "Shareholder Yield %", "Industry") if c in filtered.columns]
        st.dataframe(filtered[cols].sort_values("Composite Score", ascending=False)
                     if "Composite Score" in cols else filtered[cols],
                     width="stretch", hide_index=True)
        st.caption("This screen tests the rule you wrote. It does not test whether the rule "
                   "makes money. A rule that fits last year's winners is not a method.")


def render_filings() -> None:
    """Recent 8-K items and insider filings for the scan list, from the saved cache."""
    helper = _helper("filing_events")
    st.markdown("### New filings in the scan list")
    st.caption("Company events and insider trades from SEC filings. A filing is a fact, not a "
               "signal: most 8-K items are routine.")
    if helper is None:
        st.info("The filing helper is missing (tools/filing_events.py).")
        return
    days = st.slider("Days back", 7, 90, 30, step=7, key="filing_days")
    fetch = st.checkbox("Fetch up to 40 new names from the SEC now (0.15 s apart)",
                        value=False, key="filing_fetch")
    try:
        cik_map = load_sec_cik_map()
    except Exception:
        cik_map = {}
    tickers = []
    try:
        tickers = sorted(set(pd.read_csv(Path(__file__).resolve().parent / "sp500_membership.csv",
                                         dtype=str).query("end_date == '9999-12-31'")["ticker"].str.upper()))
    except Exception:
        pass
    try:
        with st.spinner("Reading saved filings..."):
            events = helper.recent_events(cik_map, tickers, days_back=days,
                                          allow_fetch=fetch, limit=40 if fetch else None)
    except Exception as exc:
        st.warning(f"The filings could not be read: {exc}")
        return
    if events is None or events.empty:
        st.info("No saved filings in that window yet. Tick the box above to fetch a first batch "
                "from the SEC, or wait for the daily job.")
        return
    info = helper.summary(events)
    by_kind = info.get("by_kind", {}) or {}
    c1, c2, c3 = st.columns(3)
    c1.metric("Filings", f"{len(events):,}")
    c2.metric("8-K events", f"{int(by_kind.get('8-K', 0)):,}")
    c3.metric("Insider trades", f"{int(by_kind.get('Form 4', 0)):,}")
    st.caption("Only the names with a saved SEC page are covered. A name with no filing here "
               "may still have filed; the cache is built in small batches.")
    show = events.copy()
    if "Link" in show.columns:
        st.dataframe(show, width="stretch", hide_index=True,
                     column_config={"Link": st.column_config.LinkColumn("Filing")})
    else:
        st.dataframe(show, width="stretch", hide_index=True)


def render_test_leaders(df: pd.DataFrame) -> None:
    """Plain-English page: where each test stands, the top five, and the overlap."""
    fig = app_figures()
    if not fig:
        st.warning("The number file is missing (data/figures.json). Run tools/build_figures.py. "
                   "The page still ranks names, but it cannot quote a measured result.")
    st.markdown("### What each test has proved, and what it has not")
    st.caption(f"{len(LEADER_TESTS)} tests, each ranked inside today's scan. The spread beside a "
               "test comes from the last full test run: best fifth, held one year, after 10 basis "
               f"points a side, on {_fig_text(fig, 'panel_rows')} large-cap row-years and "
               f"{_fig_text(fig, 'mid_rows')} mid-cap row-years. No test has a corrected chance "
               "under 5% of being luck, so treat this as a short list to study, not a buy signal.")
    filled = {}
    for col in ("Ohlson O", "Altman Z", "GP/Assets %"):
        if col in df.columns:
            filled[col] = int(pd.to_numeric(df[col], errors="coerce").notna().sum())
    if filled:
        st.caption("Data filled today: " + ", ".join(f"{k} {v} of {len(df)}" for k, v in filled.items())
                   + ". A test that needs a missing number is hidden instead of guessed.")
    if fig:
        st.caption(f"Against the index fund: the four-signal mix earned "
                   f"{_fig_text(fig, 'four_signal_return')}% a year against "
                   f"{_fig_text(fig, 'index_return_pct')}% for the S&P 500 index. Most of that "
                   f"gap is the equal-weight and smaller-company tilt: after market, size and "
                   f"value are removed the gap is about {_fig_text(fig, 'alpha_pct')}%. The same "
                   f"mix adds {_fig_text(fig, 'four_signal_big')} points in large caps but only "
                   f"{_fig_text(fig, 'four_signal_mid')} on mid-caps.")
        st.caption(f"The configuration that holds best in both universes is "
                   f"{fig.get('best_method', 'not measured')}, at "
                   f"{_fig_text(fig, 'best_spread_big')} points in large caps and "
                   f"{_fig_text(fig, 'best_spread_mid')} in mid-caps. Chosen by a fixed rule: "
                   f"{fig.get('best_rule', 'the higher of the two weaker spreads')}. The best of "
                   f"the whole grid is {fig.get('search_best_method', 'not measured')} at "
                   f"{_fig_text(fig, 'search_best_big')} large caps and "
                   f"{_fig_text(fig, 'search_best_mid')} mid-caps, but that pick carries the "
                   f"correction for {_fig_text(fig, 'methods_tried')} methods and does not carry "
                   f"over. The method frozen for the forward record stays the four-signal mix.")
        st.caption(f"Three checks on the frozen method: {fig.get('walk_forward_windows_passed', 0)} "
                   f"of {fig.get('walk_forward_windows_total', 2)} frozen-weight windows pass, and "
                   f"the deflated Sharpe is {_fig_text(fig, 'deflated_prob_pct')}%, under the 95% "
                   "bar. So this is a ranking aid, not a proven edge.")
        st.caption(f"Fundamentals come from the latest filing, not a point-in-time feed. A check of "
                   f"{_fig_text(fig, 'pit_rows_checked')} company-years found "
                   f"{_fig_text(fig, 'pit_change_5_pct')}% changed by more than 5% after the first "
                   f"filing. The changes go both ways, so the backtest carries a small, "
                   f"two-way uncertainty.")

    per_test, board, counts = leader_tables(df)
    if not per_test:
        st.info("Run a scan first. The page needs the scan results to rank.")
        return

    if not board.empty:
        st.markdown("#### Names that appear in more than one top ten")
        st.caption("A name on several lists passes several different ideas at once. That is worth "
                   "more than a high score on one list.")
        st.bar_chart(board.head(12).set_index("Ticker")["Tests"])
        st.dataframe(board, width="stretch", hide_index=True,
                     column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                    "Composite Score": st.column_config.NumberColumn(format="%.1f")})
    else:
        st.caption("No name is in more than one top ten today.")

    kept = [b for b in per_test if b.get("verdict") == "kept"]
    failed = [b for b in per_test if b.get("verdict") != "kept"]
    st.markdown(f"#### {len(kept)} tests that beat the average member in both universes")
    for block in kept:
        st.markdown(f"#### {block['name']}")
        st.caption(_plain_test_line(block))
        st.caption(f"**How we tested it:** {block['proof']}")
        st.dataframe(block["rows"], width="stretch", hide_index=True,
                     column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                    "Score": st.column_config.NumberColumn(format="%.0f")})

    if failed:
        st.markdown(f"#### {len(failed)} tests with no edge in our data")
        st.caption("Kept on the page so you can see the names each one likes. The line under "
                   "each test is what it earned in our two test universes, after costs. A test "
                   "that works in only one of the two is listed here, not above.")
        for block in failed:
            st.markdown(f"#### {block['name']}")
            st.caption(_plain_test_line(block))
            st.caption(f"**How we tested it:** {block['proof']}")
            st.dataframe(block["rows"], width="stretch", hide_index=True,
                         column_config={"Price": st.column_config.NumberColumn(format="$%.2f"),
                                        "Score": st.column_config.NumberColumn(format="%.0f")})

    if not board.empty:
        st.markdown("#### The strongest names in detail")
        for _, r in board.head(5).iterrows():
            with st.expander(f"{r['Ticker']} — on {int(r['Tests'])} lists"):
                st.caption(f"{r['Company']} · {r['Status']} · action: {r['Action']}")
                st.dataframe(pd.DataFrame([
                    ["Price", f"${_fmt_value(_num(r['Price']), '')}", "", "what you pay today"],
                    ["Price / book", _fmt_value(_num(r.get('P/B')), 'x'), _lean(r.get('P/B'), "pb"),
                     "under 1.5 is cheap against the assets"],
                    ["Shareholder yield", _fmt_value(_num(r.get('Shareholder Yield %')), '%'),
                     _lean(r.get('Shareholder Yield %'), "yield"), "cash paid to owners each year"],
                    ["Free cash flow / EV", _fmt_value(_num(r.get('FCF/EV %')), '%'),
                     _lean(r.get('FCF/EV %'), "fcf"), "cash the business makes against its price"],
                    ["Altman Z", _fmt_value(_num(r.get('Altman Z')), ''),
                     _lean(r.get('Altman Z'), "z"), "above 3 is safe"],
                    ["Ohlson O", _fmt_value(_num(r.get('Ohlson O')), ''),
                     _lean(r.get('Ohlson O'), "o"), "below -3 is safe"],
                    ["ROIC spread", _fmt_value(_num(r.get('ROIC Spread %')), '%'),
                     _lean(r.get('ROIC Spread %'), "roic"), "return above the cost of money"],
                ], columns=["Number", "Value", "Lean", "What it means"]), width="stretch", hide_index=True)
                prof = _name_profile(df, str(r["Ticker"]))
                if not prof.empty:
                    st.caption("How it ranks in today's scan (0 = worst, 100 = best)")
                    st.bar_chart(prof)
                st.markdown(f"**Should you look at {r['Ticker']}?** {_name_verdict(r, prof)}")
                rank = _helper("industry_rank")
                if rank is not None:
                    try:
                        line = rank.sentence(df, str(r["Ticker"]))
                    except Exception:
                        line = ""
                    if line:
                        st.caption(f"**Against its own industry:** {line}")

    _render_forward_record()


def get_top_value_quality(df: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """Top passers of the value and quality check, by points, then score."""
    rows = []
    for _, r in df.iterrows():
        try:
            _, pts, top, verdict = value_quality_score(r)
        except Exception:
            continue
        if top // 2 < 4:  # fewer than four of the seven checks: not judgeable
            continue
        rows.append({"Ticker": r.get("Ticker"), "Price": r.get("Price"),
                     "Composite Score": r.get("Composite Score"),
                     "Status": r.get("Status"), "Test Record": r.get("Test Record"),
                     "Industry": r.get("Industry"), "Company": r.get("Company"),
                     "VQ Points": pts, "VQ Top": top, "Verdict": verdict})
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows).sort_values(
        by=["VQ Points", "Composite Score"], ascending=[False, False]
    ).head(top_n).copy()
    out["Test Rating"] = out["VQ Points"].astype(str) + "/" + out["VQ Top"].astype(str)
    out.insert(0, "Test Rank", range(1, len(out) + 1))
    return out


def scan_value_quality_rank(df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
    """Rank the whole scan on six signals, each scored against the others.

    Old-style tests use fixed cut-offs. This method puts every stock on a
    0-100 scale against today's scan, so a quiet market and a cheap market
    score the same. It needs all six numbers. On the full panel (see
    data/figures.json) this equal-weight six-signal mix measured about zero
    against the average member. The four-signal subset is the one frozen for the
    forward record, and it does not clear the correction for the number of
    tests. Use it to rank, not as a promise of extra return.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    pb = pd.to_numeric(df.get("P/B"), errors="coerce")
    ev = pd.to_numeric(df.get("EV / EBIT"), errors="coerce")
    tb = df.get("Test Breakdown")
    tb = tb if tb is not None else pd.Series([None] * len(df), index=df.index)

    def _pts(name):
        return tb.apply(lambda t: t.get(name) if isinstance(t, dict) else np.nan)

    sig = pd.DataFrame({
        "bm": np.where(pb > 0, 1.0 / pb, np.nan),
        "ey": np.where(ev > 0, 100.0 / ev, np.nan),
        "gpa": pd.to_numeric(df.get("GP/Assets %"), errors="coerce"),
        "f": pd.to_numeric(_pts("Piotroski"), errors="coerce"),
        "ac": pd.to_numeric(_pts("Accruals"), errors="coerce"),
        "oh": pd.to_numeric(df.get("Ohlson O"), errors="coerce"),
    }, index=df.index)
    ok = sig.dropna().index
    if len(ok) < 5:
        return pd.DataFrame()
    parts = sig.loc[ok]
    score = (
        parts["bm"].rank(pct=True) + parts["ey"].rank(pct=True)
        + parts["gpa"].rank(pct=True) + parts["f"].rank(pct=True)
        + parts["ac"].rank(pct=True) + parts["oh"].rank(pct=True, ascending=False)
    ) / 6.0 * 100.0
    out = df.loc[ok].copy()
    out["Method Score"] = score.round(1)
    out = out.sort_values("Method Score", ascending=False).head(top_n).copy()
    # The scan frame already has a Rank column: inserting a second one raises.
    out["Rank"] = range(1, len(out) + 1)
    return out


def build_test_top3_df(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t_name in TEST_NAMES:
        top_t = get_top_passers_for_test(df, t_name, top_n=3)
        if not top_t.empty:
            top_t.insert(0, "Test Name", t_name)
            rows.append(top_t)
    if not rows:
        return pd.DataFrame()
    return pd.concat(rows, ignore_index=True)

def to_excel_bytes(df: pd.DataFrame, top10: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    skip_cols = {"Test Breakdown", "Forecaster Breakdown", "Institutional Breakdown",
                 "Quant Edge", "_ret_tail", "_fundamentals", "Fair Value Methods",
                 "Growth Inputs", "_risk", "Quality Parts", "Test Detail Breakdown"}
    export_cols = [c for c in df.columns if c not in skip_cols]
    top10_export = [c for c in top10.columns if c not in skip_cols]
    ind_df = build_industry_top10_df(df)
    test_df = build_test_top3_df(df)
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df[df["Bucket"] == "Core Quality"][export_cols].to_excel(writer, sheet_name="1_Core_Quality", index=False)
        df[df["Bucket"] != "Core Quality"][export_cols].to_excel(writer, sheet_name="2_Tactical_Cyclical", index=False)
        top10[top10_export].to_excel(writer, sheet_name="3_Top10_Portfolio", index=False)
        if "Is International" in df.columns:
            intl_df = df[df["Is International"] == "Yes"]
            if not intl_df.empty:
                intl_df[export_cols].to_excel(writer, sheet_name="4_International_ADRs", index=False)
        if not ind_df.empty:
            ind_cols = ["Ind Rank", "Industry"] + [c for c in export_cols if c != "Industry"]
            ind_df[ind_cols].to_excel(writer, sheet_name="5_Top10_By_Industry", index=False)
        if not test_df.empty:
            test_cols = ["Test Name", "Test Rank", "Test Rating"] + export_cols
            test_df[test_cols].to_excel(writer, sheet_name="6_Top3_Test_Passers", index=False)
        df[export_cols].to_excel(writer, sheet_name="7_Full_Universe", index=False)
    return buf.getvalue()

def render_corridor_and_trend(item_data):
    px_now = _num(item_data.get("Price"), 0.0)
    hi_52 = _num(item_data.get("52W High"), px_now)
    lo_52 = _num(item_data.get("52W Low"), px_now)
    dma_val = _num(item_data.get("200-DMA"), px_now)
    _trend = item_data.get("200 Trend")
    trend_txt = str(_trend) if _trend else ("Above 200-DMA" if px_now >= dma_val else "Below 200-DMA")
    is_bull = "Above" in trend_txt

    st.markdown(
        f"**{item_data['Ticker']} — {item_data['Company']}** · ${item_data['Price']:.2f} · "
        f"<span style='color:{'#15803d' if is_bull else '#b45309'};font-weight:600;'>"
        f"{'▲' if is_bull else '▼'} {trend_txt} (200-DMA: ${dma_val:.2f})</span>",
        unsafe_allow_html=True,
    )

    span = max(hi_52 - lo_52, 0.01)
    _px = _num(item_data.get("Price"))
    pos_pct = (int(np.clip(((_px - lo_52) / span) * 100, 0, 100))
               if (np.isfinite(_px) and np.isfinite(span) and span > 0) else 0)
    st.progress(
        pos_pct / 100.0,
        text=f"52W Position: {pos_pct}% (Low ${lo_52:.2f} ── Buy {_money(item_data.get('Safe Buy / Stop'))} [{item_data['Status']}] ── High ${hi_52:.2f})",
    )

def render_fair_value_methods(item_data):
    """Show every fair-value method. The score uses the median of the 'Yes' rows."""
    rows = item_data.get("Fair Value Methods") if "Fair Value Methods" in item_data else None
    if not isinstance(rows, list) or not rows:
        return
    fair = _num(item_data.get("Fair Value"))
    used = [r["Value"] for r in rows
            if r.get("In median") == "Yes" and pd.notna(r.get("Value"))]
    spread = ((max(used) - min(used)) / fair * 100.0
              if len(used) >= 2 and np.isfinite(fair) and fair > 0 else np.nan)
    st.markdown(f"**💰 Fair value by method** — {item_data.get('Valuation Model', '')}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Fair value (median)", _money(fair))
    c2.metric("Safe buy", _money(item_data.get("Safe Buy / Stop")))
    c3.metric("Spread between methods", f"{spread:.0f}%" if np.isfinite(spread) else "N/A")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True,
                 column_config={"Value": st.column_config.NumberColumn("Value", format="$%.2f")})
    st.caption("The score and the buy zone use the median of the methods marked 'Yes'. "
               "With an even number of methods the median is the average of the middle two, "
               "so the highest and the lowest value do not set it. A wide spread means the "
               "value is less certain. Rows marked 'reference only' never enter the median.")
    gi = item_data.get("Growth Inputs") if "Growth Inputs" in item_data else None
    if isinstance(gi, dict) and gi:
        st.caption("**Growth inputs** — " + " · ".join(
            f"{k}: {_pct(v)}" for k, v in gi.items()))


KEY_NUMBER_FIELDS = [
    ("Quality score (0-100)", "Quality Score", ""),
    ("Price", "Price", "$"),
    ("52-week high", "52W High", "$"),
    ("52-week low", "52W Low", "$"),
    ("200-day average", "200-DMA", "$"),
    ("P/E", "P/E", "x"),
    ("P/B", "P/B", "x"),
    ("EV / EBIT", "EV / EBIT", "x"),
    ("FCF / EV", "FCF/EV %", "%"),
    ("ROE", "ROE %", "%"),
    ("ROIC spread", "ROIC Spread %", "%"),
    ("ROIIC", "ROIIC %", "%"),
    ("Owner EPS", "Owner EPS", "$"),
    ("Interest cover", "Interest Cov", "x"),
    ("12-1 momentum", "12-1M Mom %", "%"),
    ("Asset growth", "Asset Gr %", "%"),
    ("Cash conversion", "Cash Conv %", "%"),
    ("Altman Z", "Altman Z", ""),
    ("Stock pay / operating cash", "SEC SBC %", "%"),
    ("3-year revenue growth", "3Y Revenue Growth %", "%"),
    ("Beta", "Beta", ""),
    ("Dividend yield", "Div Yield %", "%"),
    ("3-year volatility", "3Y Vol %", "%"),
    ("Short % of float", "Short % Float", "%"),
    ("Days to cover", "Days to Cover", ""),
]


def _fmt_value(v, unit: str) -> str:
    x = _num(v)
    if not np.isfinite(x):
        return "N/A"
    if unit == "$":
        return f"${x:,.2f}"
    if unit == "%":
        return f"{x:,.1f}%"
    if unit == "x":
        return f"{x:,.2f}x"
    return f"{x:,.2f}"


def _api_json(url: str, params: dict, timeout: int = 10, issues: list | None = None):
    """GET a JSON API. Any failure returns None and adds one short reason to `issues`."""
    host = url.split("/")[2]
    try:
        r = requests.get(url, params=params, timeout=timeout)
    except Exception:
        if issues is not None:
            issues.append(f"{host}: network error")
        return None
    if r.status_code != 200:
        reason = {401: "key rejected", 403: "plan does not include this endpoint",
                  404: "endpoint not found", 429: "daily limit hit"}.get(
                      r.status_code, f"HTTP {r.status_code}")
        if issues is not None:
            issues.append(f"{host}: {reason}")
        return None
    try:
        body = r.json()
    except Exception:
        if issues is not None:
            issues.append(f"{host}: reply was not JSON")
        return None
    if isinstance(body, dict):
        bad = body.get("error") or body.get("Error Message") or body.get("message")
        if bad:
            if issues is not None:
                text = bad.get("message") if isinstance(bad, dict) else str(bad)
                issues.append(f"{host}: {str(text)[:80]}")
            return None
    return body


def _bq_estimate_rows(payload) -> list:
    """The estimate rows inside a Business Quant reply, whatever the nesting.

    The reply wraps its rows in `data`, and `data` holds an annual and a quarterly
    section. This walks the tree and keeps every dict with a numeric
    `value_estimate` and a period, so a change in the nesting cannot empty the panel.
    """
    data = payload.get("data") if isinstance(payload, dict) else payload
    rows, stack = [], [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if np.isfinite(_num(node.get("value_estimate"))) and node.get("period"):
                rows.append(node)
            else:
                stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return rows


def analyst_source_keys() -> dict:
    """Which outside data sources have a key on this deployment."""
    return {name: get_secret_default(env, "").strip()
            for name, env in (("FMP", "FMP_API_KEY"), ("Finnhub", "FINNHUB_API_KEY"),
                              ("Business Quant", "BUSINESSQUANT_API_KEY"))}


def _pick_num(items, names):
    """First numeric value found under any of `names` in a dict."""
    if not isinstance(items, dict):
        return np.nan
    for n in names:
        x = _num(items.get(n))
        if np.isfinite(x):
            return float(x)
    return np.nan


@st.cache_data(ttl=86400, show_spinner=False)
def analyst_snapshot(ticker: str, key_signature: str = "") -> dict:
    """Analyst estimates, targets, ratings and insider trades for one ticker.

    Three optional sources: FMP (estimates, targets, ratings), Finnhub (recommendation
    trends, insider trades, earnings surprises) and Business Quant (estimates). Each
    call is skipped when its key is absent. Every value keeps its source label and its
    as-of date; a value that a source did not return is left empty, never filled in.

    `key_signature` only names the sources that have a key. It is part of the cache
    key, so a key you add now takes effect at once instead of after the 24-hour cache.
    """
    keys = analyst_source_keys()
    out = {"ticker": ticker, "sources": [k for k, v in keys.items() if v], "errors": [],
           "rows": [], "estimates": {}, "cross_check": None}

    def row(label, value, unit, source, as_of=""):
        if np.isfinite(_num(value)):
            # Whole numbers are counts: do not print them as 1.00.
            text = (f"{int(value):,}" if (not unit and float(value).is_integer())
                    else _fmt_value(value, unit))
            out["rows"].append({"Metric": label, "Value": text,
                                "Source": source, "As of": as_of})

    if keys.get("FMP"):
        est = _api_json("https://financialmodelingprep.com/stable/analyst-estimates",
                        {"symbol": ticker, "period": "annual", "limit": 8, "apikey": keys["FMP"]},
                        issues=out["errors"])
        if isinstance(est, list) and est:
            today = pd.Timestamp.today().normalize()
            future = sorted([e for e in est if isinstance(e, dict) and e.get("date")
                             and pd.Timestamp(e["date"]) > today], key=lambda e: e["date"])
            if future:
                e = future[0]
                row(f"EPS estimate, FY {str(e['date'])[:4]}", _pick_num(e, ["epsAvg", "eps"]), "$",
                    "FMP", str(e["date"]))
                row("Analysts giving that estimate", _pick_num(e, ["numAnalystsEps", "numAnalysts"]),
                    "", "FMP", str(e["date"]))
                out["estimates"]["FMP"] = (str(e["date"])[:4],
                                           _pick_num(e, ["epsAvg", "eps"]))
        else:
            out["errors"].append("FMP estimates unavailable")
        tgt = _api_json("https://financialmodelingprep.com/stable/price-target-consensus",
                        {"symbol": ticker, "apikey": keys["FMP"]}, issues=out["errors"])
        if isinstance(tgt, list) and tgt and isinstance(tgt[0], dict):
            t = tgt[0]
            row("Analyst price target", _pick_num(t, ["targetConsensus", "targetMedian"]), "$", "FMP")
            row("Target range low", _pick_num(t, ["targetLow"]), "$", "FMP")
            row("Target range high", _pick_num(t, ["targetHigh"]), "$", "FMP")
        else:
            out["errors"].append("FMP price target unavailable")
        rat = _api_json("https://financialmodelingprep.com/stable/ratings-historical",
                        {"symbol": ticker, "limit": 1, "apikey": keys["FMP"]},
                        issues=out["errors"])
        if isinstance(rat, list) and rat and isinstance(rat[0], dict):
            r0 = rat[0]
            text = str(r0.get("rating") or r0.get("ratingRecommendation") or "").strip()
            if text:
                out["rows"].append({"Metric": "Latest analyst rating", "Value": text,
                                    "Source": "FMP", "As of": str(r0.get("date", ""))})

    if keys.get("Finnhub"):
        rec = _api_json("https://finnhub.io/api/v1/stock/recommendation",
                        {"symbol": ticker, "token": keys["Finnhub"]}, issues=out["errors"])
        if isinstance(rec, list) and rec:
            rec = sorted([r for r in rec if isinstance(r, dict)], key=lambda r: str(r.get("period", "")))
            def pos(r):
                b = _num(r.get("strongBuy")) + _num(r.get("buy"))
                tot = b + _num(r.get("hold")) + _num(r.get("sell")) + _num(r.get("strongSell"))
                return (b / tot * 100.0, tot) if (np.isfinite(b) and np.isfinite(tot) and tot > 0) else (np.nan, np.nan)
            p_now, n_now = pos(rec[-1])
            p_old, _ = pos(rec[max(0, len(rec) - 4)])
            row("Analysts positive", p_now, "%", "Finnhub", str(rec[-1].get("period", "")))
            if np.isfinite(p_now) and np.isfinite(p_old):
                row("Change in positive share over 3 months", p_now - p_old, "%", "Finnhub",
                    str(rec[-1].get("period", "")))
            row("Analysts covering", n_now, "", "Finnhub", str(rec[-1].get("period", "")))
        # Give Finnhub the date window: its free plan needs it to return rows.
        end_day = pd.Timestamp.today().normalize()
        ins = _api_json("https://finnhub.io/api/v1/stock/insider-transactions",
                        {"symbol": ticker, "token": keys["Finnhub"],
                         "from": (end_day - pd.Timedelta(days=180)).date().isoformat(),
                         "to": end_day.date().isoformat()}, issues=out["errors"])
        data = ins.get("data") if isinstance(ins, dict) else None
        if isinstance(data, list) and data:
            dates = [pd.Timestamp(d.get("transactionDate")) for d in data
                     if isinstance(d, dict) and d.get("transactionDate")]
            if dates:
                end = max(dates)
                start = end - pd.Timedelta(days=90)
                window = [d for d in data if d.get("transactionDate")
                          and start <= pd.Timestamp(d["transactionDate"]) <= end]
                buys = sum(1 for d in window if _num(d.get("change")) > 0)
                sells = sum(1 for d in window if _num(d.get("change")) < 0)
                net = sum(_num(d.get("change")) for d in window if np.isfinite(_num(d.get("change"))))
                row("Insider buys, last 90 days", buys, "", "Finnhub", end.date().isoformat())
                row("Insider sells, last 90 days", sells, "", "Finnhub", end.date().isoformat())
                row("Insider net shares, last 90 days", net, "", "Finnhub", end.date().isoformat())
        sur = _api_json("https://finnhub.io/api/v1/stock/earnings",
                        {"symbol": ticker, "token": keys["Finnhub"]}, issues=out["errors"])
        if isinstance(sur, list) and sur:
            q = sorted([x for x in sur if isinstance(x, dict)], key=lambda x: str(x.get("period", "")))[-4:]
            beat = [x for x in q if np.isfinite(_num(x.get("actual"))) and np.isfinite(_num(x.get("estimate")))
                    and _num(x["actual"]) > _num(x["estimate"])]
            if q:
                out["rows"].append({"Metric": f"Earnings beats, last {len(q)} quarters",
                                    "Value": f"{len(beat)} of {len(q)}", "Source": "Finnhub",
                                    "As of": str(q[-1].get("period", ""))})

    if keys.get("Business Quant"):
        bq = _api_json("https://data.businessquant.com/estimates",
                       {"ticker": ticker, "mode": "eps", "api_key": keys["Business Quant"]},
                       issues=out["errors"])
        rows_all = _bq_estimate_rows(bq)
        forward = [r for r in rows_all
                   if str(r.get("data_type", "")).lower() == "estimate"]
        annual = sorted([r for r in forward
                         if not str(r.get("period", "")).upper().startswith("Q")],
                        key=lambda r: str(r.get("period", "")))
        quarter = sorted([r for r in forward
                          if str(r.get("period", "")).upper().startswith("Q")],
                         key=lambda r: _num(r.get("sno"), 0.0))
        if annual:
            e = annual[0]
            row(f"Business Quant EPS estimate, FY {e.get('period')}", e.get("value_estimate"),
                "$", "Business Quant")
            row("Business Quant estimate high", e.get("high_estimate"), "$", "Business Quant")
            row("Business Quant estimate low", e.get("low_estimate"), "$", "Business Quant")
            out["estimates"]["Business Quant"] = (str(e.get("period")),
                                                  _num(e.get("value_estimate")))
        if quarter:
            q = quarter[0]
            row(f"Business Quant EPS estimate, {q.get('period')}", q.get("value_estimate"),
                "$", "Business Quant")
        if not annual and not quarter:
            out["errors"].append("Business Quant estimates unavailable")
        # Reported rows come in the same reply, so the beat rate costs no extra call.
        quarters = sorted([r for r in rows_all
                           if str(r.get("data_type", "")).lower() == "reported"
                           and str(r.get("period", "")).upper().startswith("Q")],
                          key=lambda r: _num(r.get("sno"), 0.0))[-4:]
        graded = [r for r in quarters if np.isfinite(_num(r.get("value_reported")))
                  and np.isfinite(_num(r.get("value_estimate")))]
        if graded:
            beats = sum(1 for r in graded
                        if _num(r.get("value_reported")) > _num(r.get("value_estimate")))
            out["rows"].append({"Metric": f"Earnings beats, last {len(graded)} quarters",
                                "Value": f"{beats} of {len(graded)}", "Source": "Business Quant",
                                "As of": str(graded[-1].get("period", ""))})

    # Cross-check: next-year EPS from two sources. Compare only the same fiscal
    # year, because two different years can look like disagreement.
    by_year: dict = {}
    for src, (year, val) in out["estimates"].items():
        if year and np.isfinite(_num(val)):
            by_year.setdefault(str(year), {})[src] = _num(val)
    shared = {y: d for y, d in by_year.items() if len(d) >= 2}
    if shared:
        year, pair = sorted(shared.items())[-1]
        vals = list(pair.values())
        mean = float(np.mean(vals))
        spread = (max(vals) - min(vals)) / abs(mean) * 100.0 if mean else np.nan
        if np.isfinite(spread):
            read = "agree" if spread <= 10 else ("near" if spread <= 25 else "differ")
            label = f"Cross-check, FY {year} EPS ({spread:.1f}% apart, {read})"
        else:
            read, label = "not comparable", f"Cross-check, FY {year} EPS"
        out["rows"].append({"Metric": label,
                            "Value": " · ".join(f"{k} {v:,.2f}" for k, v in pair.items()),
                            "Source": "cross-check", "As of": ""})
        out["cross_check"] = {"year": year, "sources": len(pair),
                              "spread": spread, "read": read}
    elif len(by_year) >= 2:
        out["rows"].append({
            "Metric": "Cross-check, next-year EPS (different fiscal years)",
            "Value": " · ".join(f"{src} FY {y} {v:,.2f}"
                                for src, (y, v) in out["estimates"].items()),
            "Source": "cross-check", "As of": ""})


    if not out["rows"] and not keys.get("FMP") and not keys.get("Finnhub") and not keys.get("Business Quant"):
        out["errors"].append("No outside key set")
    return out


def render_analyst_view(item_data):
    """Outside analyst and insider data, with the source and date of every value."""
    ticker = item_data.get("Ticker")
    if not ticker:
        return
    keys = analyst_source_keys()
    configured = [k for k, v in keys.items() if v]
    st.markdown("**🏦 Analyst and insider data**")
    if not configured:
        st.caption("No outside source is set. Add FMP_API_KEY, FINNHUB_API_KEY or "
                   "BUSINESSQUANT_API_KEY in Streamlit Secrets to fill this panel. "
                   "The score does not use these fields.")
        return
    snap = analyst_snapshot(str(ticker), ",".join(configured))
    counts = {}
    for r in snap.get("rows", []):
        counts[r.get("Source", "")] = counts.get(r.get("Source", ""), 0) + 1
    st.dataframe(pd.DataFrame([
        {"Source": name, "Key": "set" if keys[name] else "missing",
         "Values shown": counts.get(name, 0),
         "State": ("working" if counts.get(name, 0)
                   else ("no value returned" if keys[name] else "no key"))}
        for name in keys]), width="stretch", hide_index=True)
    cc = snap.get("cross_check")
    if cc:
        st.caption(f"Agreement: {cc['sources']} sources give an FY {cc['year']} EPS that is "
                   f"{cc['spread']:.1f}% apart ({cc['read']}).")
    elif len(configured) >= 2:
        st.caption("Agreement: no two sources returned an EPS for the same fiscal year, "
                   "so there is nothing to cross-check yet.")
    else:
        st.caption("Agreement: a cross-check needs two sources. Add another key to compare.")
    if snap.get("rows"):
        st.dataframe(pd.DataFrame(snap["rows"]), width="stretch", hide_index=True)
        price = _num(item_data.get("Price"))
        tgt = next((_num(r["Value"].replace("$", "").replace(",", ""))
                    for r in snap["rows"] if r["Metric"] == "Analyst price target"), np.nan)
        if np.isfinite(tgt) and np.isfinite(price) and price > 0:
            st.caption(f"Target is {(tgt / price - 1) * 100:+.1f}% versus the price of ${price:,.2f}. "
                       "Published studies find targets are about 15% too high and only about 38% "
                       "are met after 12 months, so treat this as one opinion.")
    else:
        st.caption(f"No data returned for {ticker} from {', '.join(configured)}. "
                   "Check the key, the daily limit, or the ticker format.")
    if snap.get("errors"):
        st.caption("Not available: " + "; ".join(snap["errors"]) + ".")
    st.caption(f"Sources in use: {', '.join(configured)}. Each value keeps its own date. "
               "These fields do not change the quality score or the buy rule.")


def value_quality_score(item_data):
    """(rows, points, top, verdict) for the value and quality check.

    The bands are the classic ones: Graham's P/B 1.5 and P/E 15, an 8% earnings
    yield on EV, Piotroski 7, Altman 3. Each row shows the number and the band it
    met, so a reader can disagree with the band and still use the number.
    """
    pb = _num(item_data.get("P/B"))
    ev_ebit = _num(item_data.get("EV / EBIT"))
    altman = _num(item_data.get("Altman Z"))
    scores = {str(r.get("Test")): str(r.get("Score")) for r in
              (item_data.get("Test Detail Breakdown") or [])}

    def tier(value, full, partial, unit="", label=""):
        v = _num(value)
        if not np.isfinite(v):
            return (label, "N/A", "no data", None)
        pts = 2 if v >= full else (1 if v >= partial else 0)
        return (label, _fmt_value(v, unit), f"{'>=' if pts == 2 else ('>=' if pts == 1 else '<')} "
                f"{_fmt_value(full if pts == 2 else partial, unit)}", pts)

    bm = (1.0 / pb) if (np.isfinite(pb) and pb > 0) else np.nan
    ey = (100.0 / ev_ebit) if (np.isfinite(ev_ebit) and ev_ebit > 0) else np.nan
    f_pts = None
    f_txt = scores.get("Piotroski", "")
    if "/" in f_txt:
        try:
            f_pts = int(float(f_txt.split("/")[0]))
        except ValueError:
            f_pts = None
    acc_pts = None
    acc_txt = scores.get("Accruals", "")
    if "/" in acc_txt:
        try:
            acc_pts = int(float(acc_txt.split("/")[0]))
        except ValueError:
            acc_pts = None

    o = _num(item_data.get("Ohlson O"))
    if np.isfinite(o):
        o_pts = 2 if o <= -3.2 else (1 if o <= -1.0 else 0)
        ohlson_row = ("Ohlson O (lower is safer)", f"{o:.2f}",
                      "<= -3.20" if o_pts == 2 else ("<= -1.00" if o_pts == 1 else "> -1.00"),
                      o_pts)
    else:
        ohlson_row = ("Ohlson O (lower is safer)", "N/A", "no data", None)

    rows = [
        tier(bm, 0.67, 0.33, "", "Book-to-market (1 / P/B)"),
        tier(ey, 8.0, 5.0, "%", "Earnings yield (1 / EV/EBIT)"),
        ("Piotroski F-score", f"{f_pts}/2" if f_pts is not None else "N/A",
         "pass at 2/2" if f_pts is not None else "no data", f_pts),
        tier(altman, 3.0, 1.8, "", "Altman Z (safety)"),
        ohlson_row,
        tier(_num(item_data.get("Shareholder Yield %")), 4.0, 2.0, "%",
             "Shareholder yield (div + buyback)"),
        ("Accruals quality", f"{acc_pts}/2" if acc_pts is not None else "N/A",
         "pass at 2" if acc_pts is not None else "no data", acc_pts),
    ]
    known = [r[3] for r in rows if r[3] is not None]
    total = sum(known)
    top = 2 * len(known)
    if not known:
        verdict = "No value or quality data"
    elif len(known) < 4:
        verdict = "Too little data to judge"  # one or two numbers cannot carry a verdict
    elif total >= 0.8 * top:
        verdict = "Strong on value and quality"
    elif total >= 0.6 * top:
        verdict = "Good on value and quality"
    elif total >= 0.4 * top:
        verdict = "Mixed on value and quality"
    else:
        verdict = "Weak on value and quality"

    return rows, total, top, verdict


def render_value_verdict(item_data):
    """Show the value and quality check with its pass bands."""
    rows, total, top, verdict = value_quality_score(item_data)
    known = [r[3] for r in rows if r[3] is not None]
    st.markdown(f"**💵 Value and quality check — {verdict}** "
                f"({total} of {top} points, {len(known)} of 7 checks)")
    st.dataframe(pd.DataFrame([{"Check": r[0], "Value": r[1], "Band": r[2],
                                "Points": "N/A" if r[3] is None else r[3]}
                               for r in rows]), width="stretch", hide_index=True)
    _fig = app_figures()
    st.caption("Bands: book-to-market 0.67 (P/B 1.5) and 0.33 (P/B 3); earnings yield 8% and 5%; "
               "Piotroski 7; Altman 3 and 1.8; Ohlson O -3.2 (3.8% distress) and -1.0; "
               "shareholder yield 4% and 2%. On "
               f"{_fig_text(_fig, 'panel_rows')} company-years, with delisted names included, "
               "the value-plus-quality subset (book/market, gross profit/assets, accruals, "
               f"Ohlson O) put the top fifth about {_fig_text(_fig, 'four_signal_mean')} points "
               "a year above the average member, in "
               f"{_fig.get('four_signal_mean_years', 'N/A')} years. That is the mean of the "
               "yearly rows; all years together compound to "
               f"{_fig_text(_fig, 'four_signal_big')} points. After six tests the correction "
               f"makes p about {_fig_p(_fig, 'four_signal_p_adj6')}: a ranking aid, not a "
               "proven edge.")


def render_key_numbers(item_data):
    """Every number the audit measured, with N/A where it is missing."""
    rows = [{"Metric": label, "Value": _fmt_value(item_data.get(key), unit)}
            for label, key, unit in KEY_NUMBER_FIELDS]
    known = sum(1 for r in rows if r["Value"] != "N/A")
    st.markdown(f"**📊 All numbers** ({known} of {len(rows)} measured, the rest show N/A)")
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)


def render_peers(item_data):
    """Sector peers from the last scan, and the sector P/E they set.

    Peers are the other companies in the same sector that your scan audited. Their
    middle P/E is what the fair value uses when the sector has five or more names.
    """
    scan_df = st.session_state.get("scan_df")
    sector = item_data.get("Sector")
    if not isinstance(scan_df, pd.DataFrame) or scan_df.empty or "Sector" not in scan_df.columns:
        st.markdown("**👥 Sector peers**")
        st.caption("Peers need one market scan. Run a scan, then open a ticker to see its "
                   "sector peers and the live sector P/E they set.")
        return
    peers = scan_df[(scan_df["Sector"] == sector)
                    & (scan_df["Ticker"] != item_data.get("Ticker"))]
    st.markdown(f"**👥 Sector peers — {sector}** ({len(peers)} in your last scan)")
    if peers.empty:
        st.caption("No other company in this sector was in the last scan.")
        return
    med = _num((st.session_state.get("sector_pe_table") or {}).get(sector))
    own_pe = _num(item_data.get("P/E"))
    c1, c2, c3 = st.columns(3)
    c1.metric("Peer median P/E", f"{med:.1f}x" if np.isfinite(med) else "N/A")
    c2.metric("This stock P/E", f"{own_pe:.1f}x" if np.isfinite(own_pe) else "N/A")
    c3.metric("Peers needed for a median", f"{MIN_SECTOR_PE_NAMES}")
    cols = [c for c in ("Ticker", "Company", "Composite Score", "P/E", "Bucket", "Status")
            if c in peers.columns]
    view = peers.sort_values("Composite Score", ascending=False).head(8)[cols]
    st.dataframe(view, width="stretch", hide_index=True)

def render_forecaster_signals(item_data):
    fb = item_data.get("Forecaster Breakdown") if "Forecaster Breakdown" in item_data else None
    if not isinstance(fb, dict) or not fb:
        return
    verdict = item_data.get("Forecaster", "Mixed")
    st.markdown(f"**🧭 5-Signal Rise/Fall Forecaster:** {verdict}")
    fc_rows = [
        {"Signal": k, "Read": "✅ Bullish" if pts == 1 else ("⚠️ Neutral" if pts == 0 else "🔻 Bearish"), "Metric": txt}
        for k, (pts, txt) in fb.items()
    ]
    st.dataframe(pd.DataFrame(fc_rows), width="stretch", hide_index=True)

def render_institutional_audit(item_data):
    action = item_data.get("Action") if "Action" in item_data else None
    reason = item_data.get("Sell Reason") if "Sell Reason" in item_data else ""
    if action:
        st.markdown(f"**🎯 Institutional Sell / Hold Discipline:** **{action}** — {reason}")
    q10 = item_data.get("10-Q Inflection") if "10-Q Inflection" in item_data else None
    f8k = item_data.get("8-K Red Flags") if "8-K Red Flags" in item_data else None
    f13 = item_data.get("13F Overlap") if "13F Overlap" in item_data else None
    spct = item_data.get("Short % Float") if "Short % Float" in item_data else np.nan
    ern = item_data.get("Next Earnings") if "Next Earnings" in item_data else "TBD"
    k10 = item_data.get("10-K URL") if "10-K URL" in item_data else ""
    p14 = item_data.get("DEF 14A URL") if "DEF 14A URL" in item_data else ""
    short_str = f"{spct:.1f}%" if pd.notna(spct) else "N/A (no data)"
    st.caption(f"10-Q: **{q10 or 'N/A'}** · 8-K: **{f8k or 'Clean'}** · 13F Superinvestors: **{f13 or 'None'}** · Short Float: **{short_str}** · Next Earnings: **{ern}**")
    if k10 or p14:
        links_md = " · ".join([lbl for lbl in ([f"[Latest 10-K]({k10})" if k10 else "", f"[DEF 14A Proxy]({p14})" if p14 else ""]) if lbl])
        st.markdown(links_md)
    qe = item_data.get("Quant Edge") if "Quant Edge" in item_data else None
    if isinstance(qe, dict) and qe:
        st.markdown("##### 🔬 Institutional Quant Edge & Forensic Audit")
        qc1, qc2, qc3, qc4, qc5 = st.columns(5)
        b_val = qe.get("beneish_score")
        d_val = qe.get("dupont_calc_roe")
        y_val = qe.get("total_yield")
        vp_val = qe.get("val_percentile")
        cs_val = qe.get("csuite_buys", 0)
        with qc1:
            b_str = f"{float(b_val):.2f}" if (b_val is not None and pd.notna(b_val)) else "N/A"
            st.metric("Beneish M-Score", b_str, qe.get('beneish_flag', 'N/A'))
        with qc2:
            d_str = f"{float(d_val):.1f}%" if (d_val is not None and pd.notna(d_val)) else "N/A"
            st.metric("DuPont 3-Way", d_str, qe.get('dupont_driver', 'Balanced'))
        with qc3:
            y_str = f"{float(y_val):.1f}%" if (y_val is not None and pd.notna(y_val)) else "N/A"
            st.metric("Shareholder Yield", y_str, qe.get('yield_rating', 'Moderate'))
        with qc4:
            vp_str = f"{int(round(float(vp_val)))}%" if (vp_val is not None and pd.notna(vp_val)) else "N/A"
            st.metric("5Y Valuation", vp_str, qe.get('val_rating', 'N/A'))
        with qc5:
            st.metric("C-Suite Buys", f"{int(cs_val or 0)} Execs", qe.get('csuite_conviction', 'Neutral'))
        with st.expander("🔎 Forensic Quant Edge Breakdown Details", expanded=False):
            st.markdown(
                f"""• **Beneish Forensic Radar:** {qe.get('beneish_summary', '')}

• **DuPont ROE Drivers:** {qe.get('dupont_summary', '')}

• **Comprehensive Yield:** {qe.get('yield_summary', '')}

• **5Y Historical Multiples:** {qe.get('val_summary', '')}

• **Form 4 C-Suite Conviction:** {qe.get('csuite_summary', '')}"""
            )
    ib = item_data.get("Institutional Breakdown") if "Institutional Breakdown" in item_data else None
    if not isinstance(ib, dict) or not ib:
        return
    rows = [
        {"Institutional Check": k, "Metric": txt, "Read": "✅ Strong" if pts == 1 else ("⚠️ Neutral" if pts == 0 else "🔻 Caution"), "Signal": badge}
        for k, (pts, txt, badge) in ib.items()
    ]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)

HOLDINGS_FILE = Path(__file__).with_name("holdings.json")


def parse_holdings_text(text: str) -> tuple[list[dict], list[str]]:
    """Read lines of 'TICKER shares average cost'. Returns the rows and the bad lines."""
    rows: list[dict] = []
    bad: list[str] = []
    for line in str(text or "").splitlines():
        clean = line.split("#")[0].strip().replace(",", " ").replace("$", "")
        if not clean:
            continue
        parts = clean.split()
        ticker = parts[0].upper().replace(".", "-") if parts else ""
        try:
            shares = float(parts[1])
            cost = float(parts[2]) if len(parts) > 2 else 0.0
        except (IndexError, ValueError):
            bad.append(line.strip())
            continue
        if not ticker or not ticker.replace("-", "").isalnum() or shares <= 0:
            bad.append(line.strip())
            continue
        rows.append({"ticker": ticker, "shares": shares, "avg_cost": cost})
    return rows, bad


def load_holdings() -> list[dict]:
    """The saved holdings file first, then the MY_HOLDINGS_JSON secret."""
    for raw in (HOLDINGS_FILE.read_text() if HOLDINGS_FILE.exists() else None,
                get_secret_default("MY_HOLDINGS_JSON", "[]")):
        try:
            data = json.loads(raw or "[]")
        except Exception:
            continue
        if not isinstance(data, list):
            continue
        clean = []
        for h in data:
            if not isinstance(h, dict) or not h.get("ticker"):
                continue
            try:
                clean.append({"ticker": str(h["ticker"]).upper().replace(".", "-"),
                              "shares": float(h.get("shares") or 0),
                              "avg_cost": float(h.get("avg_cost") or 0)})
            except (TypeError, ValueError):
                continue
        if clean:
            return clean
    return []


def save_holdings(rows: list[dict]) -> str:
    """Write the list to holdings.json, where the app and the tools both read it."""
    try:
        HOLDINGS_FILE.write_text(json.dumps(rows, indent=2) + chr(10))
        return f"Saved {len(rows)} holding(s) to holdings.json."
    except OSError as exc:
        return f"Could not save the holdings: {exc}"


def cash_cushion_pct(macro: dict) -> float:
    """Cash to hold, from the regime and the live risk inputs.

    The regime sets the base. A high VIX, a widening high-yield spread or an
    inverted curve add cash on top, because a calm label can still hide stress.
    The total is capped at 40%. A missing input never counts as calm: when the
    regime itself is unknown the answer is 20%.
    """
    regime_txt = str(macro.get("regime", ""))
    if "Defensive" in regime_txt:
        base = 30.0
    elif "Caution" in regime_txt:
        base = 20.0
    elif "Balanced" in regime_txt:
        base = 12.0
    elif "Risk-On" in regime_txt or "Favorable" in regime_txt:
        base = 5.0
    else:
        base = 20.0

    vix = _num(macro.get("vix"))
    hy = _num(macro.get("hyg_ief_chg"))
    curve = _num(macro.get("spread_10_2"))

    add = 0.0
    if np.isfinite(vix):
        if vix >= 30:
            add += 8.0
        elif vix >= 25:
            add += 5.0
        elif vix >= 20:
            add += 2.0
    if np.isfinite(hy):
        if hy <= -3.0:
            add += 8.0
        elif hy <= -2.0:
            add += 5.0
        elif hy <= -0.75:
            add += 2.0
    if np.isfinite(curve):
        if curve < 0:
            add += 3.0
        elif curve < 0.25:
            add += 1.0
    return float(np.clip(base + add, 0.0, 40.0))


def evaluate_user_holdings_list(holdings: list[dict], cik_map: dict, macro: dict) -> tuple[pd.DataFrame, list[dict]]:
    cash_pct = cash_cushion_pct(macro)
    rows = []
    sell_alerts = []
    for h in holdings:
        sym = str(h.get("ticker", "")).strip().upper()
        shares = float(h.get("shares", 0) or 0)
        avg_cost = float(h.get("avg_cost", 0) or 0)
        if not sym or shares <= 0:
            continue
        res = analyze_single_ticker(sym, cik_map)
        # No quote means no live value: showing the cost price as the market price
        # would report a 0% P&L that never happened.
        cur_p = float(res["Price"]) if res else np.nan
        val = cur_p * shares
        cost = avg_cost * shares
        pl_pct = ((val - cost) / cost * 100.0
                  if (cost > 0 and np.isfinite(val)) else np.nan)
        action = res["Action"] if res else "No Quote"
        reason = res["Sell Reason"] if res else "Audit failed; no live price."
        try:
            stop_at = float(str(get_secret_default("STOP_LOSS_PCT", "0")).strip().rstrip("%") or 0)
        except (TypeError, ValueError):
            stop_at = 0.0
        stopped = stop_at > 0 and pl_pct <= -stop_at
        if stopped:
            action, reason = "Stop-Loss Hit", f"Down {abs(pl_pct):.0f}% from your average cost (limit {stop_at:.0f}%)."
        tac_stop = bool(res and res["Bucket"] != "Core Quality" and avg_cost > 0 and cur_p <= avg_cost * 0.925)
        if tac_stop and not stopped:
            action, reason = "Tactical Stop Hit", f"Down {abs(pl_pct):.1f}% from your average cost (limit 7.5%)."
        is_sell = stopped or tac_stop or action in ("Review / Exit Risk", "Trim / Overvalued")
        if is_sell:
            log_sell(sym, cur_p, action)
            sell_alerts.append({"Ticker": sym, "Price": cur_p, "Action": action, "Reason": reason})
        rows.append({
            "Ticker": sym,
            "Shares": shares,
            "Avg Cost": round(avg_cost, 2),
            "Price": round(cur_p, 2),
            "Value ($)": round(val, 2),
            "P&L %": round(pl_pct, 1),
            "Action": f"SELL: {action}" if is_sell else action,
            "Reason": reason,
            "_cash_pct": cash_pct,
        })
    return pd.DataFrame(rows), sell_alerts

@st.cache_data(ttl=21600, show_spinner=False)
def run_failed_company_audit() -> dict:
    bankrupt_cases = []
    for cik, as_of in (
        ("0000719739", "2022-12-31"), ("0000886158", "2022-12-31"), ("0001813756", "2023-06-30"),
        ("0000867773", "2024-06-30"), ("0000084129", "2023-06-30"), ("0001657853", "2020-03-31"),
        ("0001592058", "2022-12-31"), ("0001483510", "2024-03-31"), ("0000768835", "2024-06-30"),
        ("0001008654", "2024-06-30"), ("0000895126", "2020-03-31"), ("0001498710", "2024-09-30"),
        ("0001720990", "2024-03-31"), ("0001820630", "2023-06-30"), ("0001759546", "2023-03-31"),
    ):
        row = {"CIK": cik, "Data filed by": as_of, "7-check score": np.nan, "Lost money": "N/A", "Negative op. cash": "N/A"}
        try:
            g = fetch_gaap_facts(cik)
            ni = list(annual_facts(g, ["NetIncomeLoss", "ProfitLoss"], as_of).values())
            cf = list(annual_facts(g, ["NetCashProvidedByUsedInOperatingActivities",
                                       "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"], as_of).values())
            row.update({
                "7-check score": pit_score(g, as_of),
                "Lost money": bool(ni[-1] < 0) if ni else "N/A",
                "Negative op. cash": bool(cf[-1] < 0) if cf else "N/A",
            })
        except Exception:
            pass
        bankrupt_cases.append(row)
    delistings = []
    try:
        dr = requests.get("https://efts.sec.gov/LATEST/search-index?forms=25,25-NSE,15-12B&startdt=2025-01-01", headers=SEC_HEADERS, timeout=8)
        if dr.status_code == 200:
            for h in dr.json().get("hits", {}).get("hits", [])[:6]:
                src = h.get("_source", {})
                delistings.append({
                    "Date": src.get("file_date", ""),
                    "Form": src.get("form", ""),
                    "Company": ", ".join(src.get("display_names", []))[:60],
                })
    except Exception:
        pass
    return {"bankrupt_df": pd.DataFrame(bankrupt_cases), "delist_df": pd.DataFrame(delistings)}

# ==============================================================================
# POINT-IN-TIME BACKTEST + FACTOR & CREDIT DATA
# ==============================================================================
PIT_UNIVERSE = ("AAPL MSFT INTC CSCO IBM ORCL QCOM TXN KLAC HPQ GE MMM BA CAT HON FDX UPS "
                "F GM KO PEP PG KHC CL KMB WMT TGT KSS M NKE SBUX MCD DIS T VZ CMCSA XOM CVX "
                "SLB HAL JNJ PFE MRK BMY ABT MDT UNH CVS NEM FCX DOW NUE AAL PARA WHR HAS")

# annual_facts: imported from sec_helpers

def pit_score(gaap: dict, as_of: str) -> float:
    """0-100 quality score using only what had been filed by as_of."""
    def get(*tags):
        return annual_facts(gaap, list(tags), as_of)
    assets = get("Assets")
    nis = get("NetIncomeLoss", "ProfitLoss")
    ocfs = get("NetCashProvidedByUsedInOperatingActivities",
               "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
    full = [d for d in assets if d in nis and d in ocfs]
    if not full:
        return np.nan
    end = full[-1]
    year_ago = [d for d in assets if 330 <= (pd.Timestamp(end) - pd.Timestamp(d)).days <= 400]
    if not year_ago or (pd.Timestamp(as_of) - pd.Timestamp(end)).days > 550:
        return np.nan  # no prior year, or stale filer
    prev, ni, ocf = year_ago[-1], nis[end], ocfs[end]
    op = get("OperatingIncomeLoss").get(end)
    eq = get("StockholdersEquity",
             "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest").get(end)
    sh = get("WeightedAverageNumberOfDilutedSharesOutstanding",
             "CommonStockSharesOutstanding")
    if assets[end] <= 0 or assets[prev] <= 0:
        return np.nan
    ta = assets[end]
    checks = [
        ni / ta > 0.06,
        ocf / ta > 0.10,
        ocf > ni,
        assets[end] / assets[prev] - 1 < 0.14,
        end in sh and prev in sh and sh[end] <= sh[prev] * 1.005,
        op is not None and op / ta > 0.10,
        eq is not None and eq > 0 and (ta - eq) / ta < 0.65,
    ]
    return 100.0 * sum(checks) / len(checks)

# fetch_gaap_facts: imported from sec_helpers

@st.cache_data(ttl=86400, show_spinner=False)
def fetch_french_factors() -> pd.DataFrame:
    """Monthly Fama-French 5 factors + momentum (Kenneth French Data Library)."""
    base = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
    frames = []
    for name in ("F-F_Research_Data_5_Factors_2x3_CSV.zip", "F-F_Momentum_Factor_CSV.zip"):
        r = requests.get(base + name, timeout=20)
        r.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            lines = z.read(z.namelist()[0]).decode("latin-1").splitlines()
        head = next(l for l in lines if l.startswith(","))
        rows = [l for l in lines if re.match(r"^\s*\d{6}\s*,", l)]
        df = pd.read_csv(io.StringIO("\n".join([head] + rows)), index_col=0)
        df.index = pd.to_datetime([str(i).strip() for i in df.index], format="%Y%m").to_period("M")
        df.columns = [c.strip() for c in df.columns]
        frames.append(df / 100.0)
    return frames[0].join(frames[1], how="inner")

def factor_attribution(monthly: pd.Series, factors: pd.DataFrame) -> dict:
    d = factors.join(monthly.rename("p"), how="inner").dropna()
    if len(d) < 36:
        return {}
    names = [c for c in d.columns if c not in ("RF", "p")]
    X = np.column_stack([np.ones(len(d)), d[names].values])
    y = (d["p"] - d["RF"]).values
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    resid = y - X @ coef
    cov = np.linalg.pinv(X.T @ X) * (resid @ resid) / (len(d) - X.shape[1])
    return {"months": len(d), "alpha_pct_yr": coef[0] * 1200, "alpha_t": coef[0] / np.sqrt(cov[0, 0]),
            "betas": dict(zip(names, np.round(coef[1:], 2)))}

def perf_stats(m: pd.Series) -> dict:
    curve = (1 + m).cumprod()
    dd = (curve / curve.cummax().clip(lower=1.0) - 1).min()
    return {"CAGR %": round((curve.iloc[-1] ** (12 / len(m)) - 1) * 100, 1),
            "Volatility %": round(m.std() * np.sqrt(12) * 100, 1),
            "Max Drawdown %": round(dd * 100, 1)}

def tie_fair_weights(scores: pd.Series, top_n: int, sectors: dict, cap: int) -> pd.Series:
    """Slots per stock. Names tied on score share the remaining slots equally."""
    left, used, w = float(top_n), {}, {}
    for _, tier in reversed(list(scores.groupby(scores))):
        if left <= 1e-9:
            break
        share = min(1.0, left / len(tier))
        keys = pd.Series({t: sectors.get(t, t) for t in tier.index})
        for sec, members in keys.groupby(keys):
            f = share
            if cap:
                f = min(share, max(cap - used.get(sec, 0.0), 0.0) / len(members))
            for t in members.index:
                if f > 0:
                    w[t] = f
            used[sec] = used.get(sec, 0.0) + f * len(members)
            left -= f * len(members)
    return pd.Series(w, dtype=float)

def plan_membership(m: pd.DataFrame, cik_map: dict, since: str = "2012-06-30"):
    """From ticker,start_date,end_date[,cik]: (entries to test, membership periods, rows needing a CIK)."""
    m = m.copy()
    m.columns = [c.strip().lower() for c in m.columns]
    if "cik" not in m:
        m["cik"] = np.nan
    m["ticker"] = m["ticker"].astype(str).str.upper().str.strip().str.replace(".", "-", regex=False)
    start = pd.to_datetime(m["start_date"])
    end = pd.to_datetime(m["end_date"])
    m["start_date"] = start.dt.strftime("%Y-%m-%d")
    m["end_date"] = end.dt.strftime("%Y-%m-%d").fillna("9999-12-31")
    m = m[m["end_date"] > since]
    entries, periods, need = [], [], []
    for t, g in m.groupby("ticker"):
        cik = pd.to_numeric(g["cik"], errors="coerce").dropna()
        if len(cik):
            entries.append(f"{t}:{int(cik.iloc[-1])}")
        elif (g["end_date"] == "9999-12-31").any() and t in cik_map:
            entries.append(t)
        else:  # left the index: the symbol may now belong to someone else, so never guess
            need.append({"ticker": t, "start_date": g["start_date"].iloc[-1],
                         "end_date": g["end_date"].iloc[-1], "cik": "",
                         "cik_using_symbol_today_VERIFY": cik_map.get(t, "")})
        periods += [(t, a, b) for a, b in zip(g["start_date"], g["end_date"])]
    return tuple(entries), tuple(periods), pd.DataFrame(need)

def tiingo_monthly(t: str, key: str):
    """(adjusted closes, split-adjusted closes, splits) by month, saved to disk."""
    path = CACHE_DIR / f"tiingo2_{t}.csv"
    if not path.exists():
        r = requests.get(f"https://api.tiingo.com/tiingo/daily/{t}/prices", timeout=20,
                         params={"startDate": "2010-01-01", "token": key})
        if r.status_code == 429 or "request allocation" in r.text[:300]:
            raise RuntimeError("tiingo limit")
        r.raise_for_status()
        try:
            pd.DataFrame(r.json())[["date", "adjClose", "close", "splitFactor"]].to_csv(path, index=False)
        except OSError:
            pass  # read-only deploy: use the prices, skip the save
    d = pd.read_csv(path)
    d.index = pd.to_datetime(d["date"], utc=True).dt.tz_localize(None).dt.to_period("M")
    later = d["splitFactor"].iloc[::-1].cumprod().iloc[::-1] / d["splitFactor"]
    g = d.assign(c=d["close"] / later).groupby(level=0)
    adj = g["adjClose"].last()
    adj.index = adj.index.to_timestamp()
    return adj, g["c"].last(), g["splitFactor"].prod()

def pit_fair_value(gaap: dict, as_of: str, splits: pd.Series) -> float:
    """Median of a filing DCF and a filing earnings-power value, on today's split basis.

    The live rule uses several methods and the median. A past month has no analyst
    estimate, so the backtest uses the two methods that a filing alone supports.
    """
    ocf = annual_facts(gaap, ["NetCashProvidedByUsedInOperatingActivities"], as_of)
    capex = annual_facts(gaap, ["PaymentsToAcquirePropertyPlantAndEquipment",
                                "PaymentsToAcquireProductiveAssets"], as_of)
    tag = "WeightedAverageNumberOfDilutedSharesOutstanding"
    sh = annual_facts(gaap, [tag], as_of)
    ni = annual_facts(gaap, ["NetIncomeLoss", "ProfitLoss"], as_of)
    rev = annual_facts(gaap, ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                              "SalesRevenueNet"], as_of)
    ends = [d for d in ocf if d in capex and d in sh]
    if not ends or (pd.Timestamp(as_of) - pd.Timestamp(ends[-1])).days > 550:
        return np.nan
    end = ends[-1]
    filed = max(x["filed"] for rows in gaap[tag]["units"].values() for x in rows
                if x.get("end") == end and x.get("filed", "9999") <= as_of)
    later = splits[(splits > 0) & (splits.index > pd.Period(filed, freq="M"))]
    shares = sh[end] * later.prod()
    if not (np.isfinite(shares) and shares > 0):
        return np.nan
    fcf_ps = (ocf[end] - capex[end]) / shares
    growth = _revenue_cagr({d: v for d, v in rev.items() if d <= end}, 3)
    dcf = _fv_dcf_value(fcf_ps, growth, COST_OF_EQUITY)
    eps = (ni[end] / shares) if end in ni else np.nan
    epv = (eps / COST_OF_EQUITY) if (np.isfinite(eps) and eps > 0) else np.nan
    return _fv_median([dcf, epv])

# ticker: (CIK confirmed against SEC filings or a CIK profile, last year it traded, bought out?)
DELISTED = {"ATVI": (718877, 2023, True), "TWTR": (1418091, 2022, True), "CELG": (816284, 2019, True),
            "XLNX": (743988, 2022, True), "CERN": (804753, 2022, True), "EMC": (790070, 2016, True),
            "RHT": (1087423, 2019, True), "SIVB": (719739, 2023, False)}

def _filed_10k_during(cik10: str, start: str, end: str) -> bool:
    """True if this CIK filed a 10-K while the company was in the index (guards against reused symbols)."""
    try:
        gaap = fetch_gaap_facts(cik10)
    except Exception:
        return False
    lo = pd.Timestamp(start)
    hi = pd.Timestamp(end) + pd.Timedelta(days=400)
    for tag in ("Assets", "NetIncomeLoss", "Revenues", "StockholdersEquity"):
        for rows in (gaap.get(tag) or {}).get("units", {}).values():
            for x in rows:
                if x.get("form", "").startswith("10-K") and x.get("filed"):
                    if lo <= pd.Timestamp(x["filed"]) <= hi:
                        return True
    return False

def edgar_name_candidates(name: str, limit: int = 4) -> list:
    r = sec_get("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&type=10-K&owner=include&count=40"
                "&company=" + requests.utils.quote(re.sub(r"[,.]| (Inc|Corp|Corporation|Co|Ltd|plc)\b.*$", "", name,
                                                          flags=re.I).strip()))
    if r is None or r.status_code != 200:
        return []
    seen = []
    for c in re.findall(r"CIK=(\d{10})", r.text):
        if c not in seen:
            seen.append(c)
    return seen[:limit]

def resolve_ciks(need: pd.DataFrame, cik_map: dict, names: dict, limit: int = 40) -> pd.DataFrame:
    """Try to fill in CIKs. A guess is accepted only if that company filed a 10-K while in the index."""
    rows = []
    for _, r in need.head(limit).iterrows():
        t, found, how = r["ticker"], "", "not found"
        guesses = []
        if t in cik_map:
            guesses.append((str(cik_map[t]).zfill(10), "same symbol still files with the SEC"))
        for c in edgar_name_candidates(names.get(t, "")) if names.get(t) else []:
            guesses.append((c, f"EDGAR name search ({names[t]})"))
        for c, why in guesses:
            if _filed_10k_during(c, r["start_date"], r["end_date"] if r["end_date"] != "9999-12-31"
                                 else datetime.date.today().isoformat()):
                found, how = str(int(c)), why
                break
        rows.append({"ticker": t, "cik": found, "how": how, "name_used": names.get(t, "")})
    return pd.DataFrame(rows)

def wikipedia_removed_names() -> dict:
    """ticker -> company name for companies removed from the S&P 500 (Wikipedia's changes table)."""
    try:
        r = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", timeout=20,
                         headers={"User-Agent": "StockGenie/1.0"})
        tables = pd.read_html(io.StringIO(r.text))
    except Exception:
        return {}
    for tb in tables:
        cols = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in tb.columns]
        tick = [i for i, c in enumerate(cols) if "Removed" in c and "Ticker" in c]
        name = [i for i, c in enumerate(cols) if "Removed" in c and "Security" in c]
        if tick and name:
            out = {}
            for tk, nm in zip(tb.iloc[:, tick[0]], tb.iloc[:, name[0]]):
                if isinstance(tk, str) and isinstance(nm, str):
                    out[tk.strip().upper().replace(".", "-")] = nm.strip()
            return out
    return {}

def financial_subsector(cik: str, ticker: str):
    """Subsector name for banks, insurers and other financials, else None (SEC industry code)."""
    r = sec_get(f"https://data.sec.gov/submissions/CIK{cik}.json", cache_name=f"sub_sic_{cik}.json")
    try:
        sic = int(r.json().get("sic") or 0)
    except Exception:
        sic = 0
    if not (6000 <= sic <= 6411) or sic == 6324:
        return "Diversified Financials" if ticker in FINANCIAL_TICKERS and not sic else None
    if sic < 6100:
        return "Banking & Custody"
    if sic == 6411:
        return "Insurance Brokers"
    if 6310 <= sic <= 6321:
        return "Life & Health Insurance"
    if 6330 <= sic <= 6399:
        return "P&C Insurance"
    return "Asset & Wealth Management" if 6200 <= sic <= 6299 else "Diversified Financials"

def pit_financial_inputs(gaap: dict, as_of: str, splits: pd.Series):
    """(eps, book value per share, roe, eps growth) from filings made by as_of."""
    tag = "WeightedAverageNumberOfDilutedSharesOutstanding"
    ni = annual_facts(gaap, ["NetIncomeLoss", "ProfitLoss"], as_of)
    eq = annual_facts(gaap, ["StockholdersEquity"], as_of)
    sh = annual_facts(gaap, [tag], as_of)
    ends = [d for d in ni if d in eq and d in sh]
    if not ends or (pd.Timestamp(as_of) - pd.Timestamp(ends[-1])).days > 550:
        return None

    def shares(end):
        filed = max(x["filed"] for rows in gaap[tag]["units"].values() for x in rows
                    if x.get("end") == end and x.get("filed", "9999") <= as_of)
        return sh[end] * splits[(splits > 0) & (splits.index > pd.Period(filed, freq="M"))].prod()

    end = ends[-1]
    n, eps = shares(end), ni[end] / shares(end)
    if n <= 0 or eq[end] <= 0:
        return None
    old = ends[-4] if len(ends) >= 4 else ends[0]
    before = ni[old] / shares(old)
    years = (pd.Timestamp(end) - pd.Timestamp(old)).days / 365.25
    growth = (eps / before) ** (1 / years) - 1 if years >= 1 and before > 0 and eps > 0 else 0.0
    return eps, eq[end] / n, ni[end] / eq[end], growth

def buy_zone_rows(window_start, names, facts, raw, rets, last_full, as_of, kinds, targets) -> list:
    """For each month of the year: did stocks in the buy zone beat the other stocks tested?"""
    base = {}
    for t in names:
        if t not in raw:
            continue
        splits = raw[t][1]
        if kinds.get(t):  # banks and insurers: P/E and P/B model
            f = pit_financial_inputs(facts[t], as_of, splits)
            if f and f[0] > 0 and f[2] >= COST_OF_EQUITY:
                base[t] = f
        elif pit_score(facts[t], as_of) >= 70:  # stand-in for Core Quality
            base[t] = pit_fair_value(facts[t], as_of, splits)
    rows = []
    for k in range(12):
        m = window_start - 1 + k
        hits = []
        for t, v in base.items():
            close = raw[t][0]
            price, hi = close.get(m, np.nan), close.loc[m - 11:m].max()
            known = [x for d, x in targets.get(t, []) if m - 5 <= d <= m]
            target = known[-1] if known else 0.0
            if kinds.get(t):
                eps, bvps, roe, growth = v
                fv = compute_pe_pb_fair_value(price, eps, bvps, roe, growth, kinds[t], target)["fair_val"]
                hit = price <= fv * FINANCIAL_MOS and (price <= hi * 0.95 or growth >= 0.08)
            else:
                # Same rule as the live app: the middle of the values it has.
                fv = (_fv_median([v, target]) if (pd.notna(v) and target > 0)
                      else (v if pd.notna(v) else target))
                hit = price <= fv * 0.78 and price <= hi * 0.90
            if hit:
                hits.append(t)
        if not hits:
            continue
        for h in (1, 3, 12):
            if m + h <= last_full:  # rets include the loss when a stock disappears
                move = (1 + rets.loc[m + 1:m + h, list(names)].fillna(0)).prod() - 1
                diff = move[hits].mean() - move.mean()
                if pd.notna(diff):
                    rows.append({"h": h, "diff": diff * 100, "n": len(hits)})
    return rows

def random_portfolio_cagrs(windows: list, top_n: int, cost: float, sims: int = 1000) -> np.ndarray:
    """CAGR of portfolios that pick top_n names at random from each year's same pool."""
    rng = np.random.default_rng(0)
    total, months = np.ones(sims), 0
    for win in windows:
        growth = (1 + win.fillna(0)).cumprod().values  # months x stocks
        idx = np.argsort(rng.random((sims, growth.shape[1])), axis=1)[:, :top_n]
        total *= growth[-1][idx].mean(axis=1) - cost * growth[0][idx].mean(axis=1)
        months += len(win)
    return (total ** (12 / months) - 1) * 100

@st.cache_data(ttl=86400, show_spinner=False)
def run_pit_backtest(tickers: tuple, top_n: int = 10, cost_bps: int = 20, tiingo_key: str = "",
                     inv_vol: bool = False, stop_pct: int = 0, sector_cap: int = 0,
                     delist_loss: int = 30, members: tuple = (),
                     target_rows: tuple = ()) -> dict:
    cik_map = load_sec_cik_map()
    facts, prices, skipped, limited, raw = {}, {}, [], False, {}
    for entry in tickers:
        t, _, given_cik = entry.partition(":")  # TICKER:CIK adds a delisted company
        try:
            if given_cik:  # Tiingo only, since Yahoo may reuse dead symbols
                h, close, splits = tiingo_monthly(t, tiingo_key)
                if t in DELISTED and h.index[-1].year > DELISTED[t][1] + 1:
                    raise ValueError("symbol now belongs to a different company")
                raw[t] = (close, splits)
            else:
                full = yf.Ticker(t).history(period="max", interval="1mo", auto_adjust=False)
                full = full.dropna(subset=["Close"])
                full.index = full.index.tz_localize(None).to_period("M")
                full = full[~full.index.duplicated(keep="last")]
                raw[t] = (full["Close"], full["Stock Splits"])
                h = full["Adj Close"].dropna()
                h.index = h.index.to_timestamp()
            if h.empty:
                raise ValueError("no prices")
            h.index = h.index.to_period("M")
            facts[t] = fetch_gaap_facts(given_cik.zfill(10) if given_cik else cik_map[t])
            prices[t] = h[~h.index.duplicated(keep="last")]
        except Exception as ex:
            limited = limited or str(ex) == "tiingo limit"
            skipped.append(t)
    sectors = {}
    if sector_cap:
        for t in prices:  # uses today's sector labels
            try:
                sectors[t] = yf.Ticker(t).info.get("sector") or t
            except Exception:
                sectors[t] = t
    spy = yf.Ticker("SPY").history(period="max", interval="1mo")["Close"].dropna()
    spy.index = spy.index.tz_localize(None).to_period("M")
    spy_m = spy[~spy.index.duplicated(keep="last")].pct_change()
    px = pd.DataFrame(prices)
    rets = px.pct_change(fill_method=None)
    last_full = pd.Timestamp.today().to_period("M") - 1
    for t in px:  # a series that just stops is not a flat stock
        end = px[t].last_valid_index()
        if t in DELISTED and DELISTED[t][2]:
            continue  # bought out: no failure penalty
        if end is not None and end < last_full and end + 1 in rets.index:
            rets.loc[end + 1, t] = -delist_loss / 100
    strat, equal, picks, gaps = [], [], [], []
    windows, yearly, coverage, zone = [], [], [], []
    ciks = dict((e.partition(":")[0], e.partition(":")[2]) for e in tickers)
    kinds = {t: financial_subsector(ciks[t].zfill(10) if ciks[t] else cik_map[t], t) for t in prices}
    targets = {}
    for t, month, value in sorted(target_rows, key=lambda x: x[1]):
        targets.setdefault(t, []).append((pd.Period(month, freq="M"), value))
    for year in range(2012, last_full.year + 1):
        start = pd.Period(f"{year}-07", freq="M")  # buy at June close
        if start > last_full:
            break
        as_of = f"{year}-06-30"
        scores = pd.Series({t: pit_score(facts[t], as_of) for t in facts
                            if pd.notna(px[t].get(start - 1))
                            and (not members or t in {m for m, a, b in members if a <= as_of < b})},
                           dtype=float).dropna()
        if members:
            total = len({m for m, a, b in members if a <= as_of < b})
            coverage.append({"June": year, "Members": total, "Tested": len(scores),
                             "Coverage %": round(100 * len(scores) / max(total, 1))})
        if len(scores) < top_n * 2:
            priced = sum(pd.notna(px[t].get(start - 1)) for t in facts)
            gaps.append(f"{year} ({priced} had prices, {len(scores)} had usable filings)")
            continue
        slots = tie_fair_weights(scores, top_n, sectors, sector_cap)
        chosen = slots.index
        window = rets.loc[start:min(start + 11, last_full)]
        for names, out in ((chosen, strat), (scores.index, equal)):
            growth = (1 + window[list(names)].fillna(0)).cumprod()  # buy and hold
            picked = out is strat
            if picked and stop_pct:  # month-end stop, then hold cash until next June
                hit = (growth <= 1 - stop_pct / 100).shift(1, fill_value=False).astype(int).cummax().astype(bool)
                growth = growth.mask(hit).ffill()
            w = slots.reindex(growth.columns) if picked else pd.Series(1.0, index=growth.columns)
            if picked and inv_vol:  # calmer stocks get more money
                iv = 1 / rets.loc[start - 12:start - 1, list(names)].std()
                iv = iv.replace(np.inf, np.nan)
                w = w * iv.fillna(iv.median()).fillna(1.0)
            value = growth.mul(w / w.sum(), axis=1).sum(axis=1)
            m = value / value.shift(1).fillna(1.0) - 1
            m.iloc[0] -= cost_bps / 10000  # annual rebalance cost
            out.append(m)
        picks.append({"Bought": as_of, "Holdings": ", ".join(
            f"{t} ({v:.0%})" if v < 0.995 else t for t, v in slots.items())})
        windows.append(window[list(scores.index)])
        try:
            zone += buy_zone_rows(start, scores.index, facts, raw, rets, last_full, as_of, kinds, targets)
        except Exception as ex:
            print(f"Buy zone test skipped {year}: {ex}")
        fwd = (1 + window[list(scores.index)].fillna(0)).prod() - 1
        s_yr, e_yr = ((1 + x[-1]).prod() - 1 for x in (strat, equal))
        spy_yr = (1 + spy_m.reindex(window.index).fillna(0)).prod() - 1
        yearly.append({"From July": year, "Months": len(window), "Picks %": round(s_yr * 100, 1),
                       "Universe %": round(e_yr * 100, 1), "SPY %": round(spy_yr * 100, 1),
                       "Excess %": round((s_yr - e_yr) * 100, 1),
                       "Rank IC": round(scores.rank().corr(fwd.rank()), 2)})
    if not strat:
        return {"error": "Not enough data. Check your connection or add more tickers.", "skipped": skipped,
                "limited": limited}
    s, e = pd.concat(strat), pd.concat(equal)
    series = {"Quality picks": s, "Equal-weight universe": e, "SPY": spy_m.reindex(s.index)}
    out = {"stats": pd.DataFrame({k: perf_stats(v.dropna()) for k, v in series.items()}).T,
           "curve": pd.DataFrame({k: (1 + v.fillna(0)).cumprod() for k, v in series.items()}),
           "picks": pd.DataFrame(picks), "gaps": gaps, "skipped": skipped, "attr": {}}
    out["curve"].index = out["curve"].index.astype(str)
    y = pd.DataFrame(yearly)
    out["yearly"] = y
    out["coverage"], out["limited"] = pd.DataFrame(coverage), limited
    z = pd.DataFrame(zone)
    out["zone"] = pd.DataFrame([{"Held for (months)": h, "Months with signals": len(g),
                                 "Signals": int(g["n"].sum()), "Average edge %": round(g["diff"].mean(), 1),
                                 "Months it won %": round((g["diff"] > 0).mean() * 100)}
                                for h, g in z.groupby("h")]) if not z.empty else z
    sims = random_portfolio_cagrs(windows, top_n, cost_bps / 10000)
    full = y[y["Months"] == 12]
    ic = full["Rank IC"].dropna()
    half = len(full) // 2
    out["tests"] = {
        "beat_random": float((out["stats"].loc["Quality picks", "CAGR %"] > sims).mean() * 100),
        "random_median": float(np.median(sims)),
        "ic_mean": float(ic.mean()),
        "ic_t": float(ic.mean() / ic.std() * np.sqrt(len(ic))) if len(ic) > 2 and ic.std() > 0 else np.nan,
        "early": float(full["Excess %"].iloc[:half].mean()),
        "late": float(full["Excess %"].iloc[half:].mean()),
        "wins": int((full["Excess %"] > 0).sum()), "years": len(full)}
    try:
        out["attr"] = factor_attribution(s, fetch_french_factors())
    except Exception:
        pass
    return out

@st.cache_data(ttl=86400, show_spinner=False)
def earnings_surprise_test(ticker: str, key: str) -> pd.DataFrame:
    """3-month return versus SPY after beats and misses (Alpha Vantage history)."""
    r = requests.get("https://www.alphavantage.co/query", timeout=20,
                     params={"function": "EARNINGS", "symbol": ticker, "apikey": key})
    q = r.json().get("quarterlyEarnings")
    if not q:
        raise ValueError("No data: check the ticker, key or 25-per-day limit.")
    px, spy = (yf.Ticker(t).history(period="max")["Close"] for t in (ticker, "SPY"))
    rows = []
    for x in q:
        s = pd.to_numeric(x.get("surprisePercentage"), errors="coerce")
        d = pd.Timestamp(x["reportedDate"], tz=px.index.tz) + pd.Timedelta(days=1)
        a, b = px[px.index > d], spy[spy.index >= d]
        if pd.notna(s) and d >= px.index[0] and len(a) > 63 and len(b) > 63:
            rows.append({"Result": "Beat" if s > 0 else "Miss or in line",
                         "vs SPY %": (a.iloc[63] / a.iloc[0] - b.iloc[63] / b.iloc[0]) * 100})
    return pd.DataFrame(rows).groupby("Result")["vs SPY %"].agg(["count", "mean", "median"]).round(1)

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_credit_stress() -> pd.DataFrame:
    rows = []
    for sid, label in (("BAA10Y", "Baa credit spread %"), ("T10Y3M", "10Y minus 3M %"),
                       ("NFCI", "Financial conditions (above 0 = tight)")):
        try:
            r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}", timeout=10)
            r.raise_for_status()
            d = pd.read_csv(io.StringIO(r.text))
            v = pd.to_numeric(d.iloc[:, 1], errors="coerce")
            d, v = d[v.notna()], v.dropna()
            rows.append({"Indicator": label, "Latest": round(float(v.iloc[-1]), 2),
                         "Percentile of history": int((v <= v.iloc[-1]).mean() * 100),
                         "As of": str(d.iloc[-1, 0])})
        except Exception:
            pass
    return pd.DataFrame(rows)

def render_buy_zone_metric(subset_df: pd.DataFrame, label: str = "Buy Zone"):
    if subset_df is None or subset_df.empty or "Status" not in subset_df.columns:
        n = 0
    else:
        n = len(subset_df[subset_df["Status"].astype(str).str.startswith("IN BUY ZONE")])
    st.metric(
        label,
        f"{n} Stocks",
        "Wait for Dips" if n == 0 else "Ready to Buy",
        delta_color="normal" if n > 0 else "off",
    )

def render_test_inspector(subset_df: pd.DataFrame, key_prefix: str):
    if subset_df.empty:
        return
    st.markdown("#### 🔎 Tap a Stock to Inspect Passed & Failed Tests")
    options = [
        f"{r['Ticker']} — {r['Company']} (Score {r['Composite Score']} • {r['Test Record']})"
        for _, r in subset_df.iterrows()
    ]
    choice = st.selectbox("Select stock", options, key=f"inspect_{key_prefix}", label_visibility="collapsed")
    # Index by position: a company name can hold " — ", which broke the lookup.
    row = subset_df.reset_index(drop=True).iloc[list(options).index(choice)]

    render_corridor_and_trend(row)
    render_fair_value_methods(row)
    render_forecaster_signals(row)
    render_institutional_audit(row)

    breakdown = row["Test Breakdown"] if "Test Breakdown" in row and isinstance(row["Test Breakdown"], dict) else {}

    passed = [k for k, v in breakdown.items() if v == 2]
    partial = [k for k, v in breakdown.items() if v == 1]
    failed = [k for k, v in breakdown.items() if v == 0]

    na = [k for k, v in breakdown.items() if v is None]
    st.markdown(
        f"**Evidence coverage:** {row.get('Evidence Coverage %', 0):.1f}%  |  "
        f"**Score before evidence adjustment:** {row.get('Pre-Evidence Score', 0):.1f}  |  "
        f"**Evidence adjustment:** {row.get('Evidence Adjustment %', 100):.1f}%"
    )
    detail_rows = row.get("Test Detail Breakdown", [])
    if isinstance(detail_rows, list) and detail_rows:
        st.dataframe(pd.DataFrame(detail_rows), width="stretch", hide_index=True)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"**✅ Passed ({len(passed)})**")
        st.caption(", ".join(passed) if passed else "None")
    with c2:
        st.markdown(f"**⚠️ Partial ({len(partial)})**")
        st.caption(", ".join(partial) if partial else "None")
    with c3:
        st.markdown(f"**❌ Failed ({len(failed)})**")
        st.caption(", ".join(failed) if failed else "None")
    with c4:
        st.markdown(f"**⚪ Not scored ({len(na)})**")
        st.caption(", ".join(na) if na else "None")

# ==============================================================================
# 7. HEADLESS SCHEDULED MODE (FOR GITHUB ACTIONS WEEKDAY CRON + HOLDINGS MONITOR)
# ==============================================================================
def run_scheduled_headless():
    print(f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] Starting scheduled discovery scan...")
    cik_map = load_sec_cik_map()
    candidates, meta_map = discover_market_candidates(max_candidates=1600)
    # The weekday job runs three times a day. Each run takes one third of the
    # list, so no run hits the 40 minute limit and the whole index is covered by
    # the last run. A single run of the app by hand takes a slice too.
    # The cron string decides the third. Choosing by wall-clock hour went wrong
    # when GitHub started the 20:05 run at 20:58, and that third was skipped.
    slot = os.environ.get("SCAN_SLOT", "").strip()
    hour = datetime.datetime.now(datetime.timezone.utc).hour
    if slot.startswith("30 14"):
        slice_no = 0
    elif slot.startswith("0 17") or slot.startswith("00 17"):
        slice_no = 1
    elif slot.startswith("30 19"):
        slice_no = 2
    else:
        slice_no = 0 if hour < 16 else (1 if hour < 18 else 2)
    override = os.environ.get("SCAN_SLICE", "").strip()
    if override.isdigit():
        slice_no = int(override) % 3
    if len(candidates) < 450:
        # A short list means the member page and the saved list both failed.
        raise SystemExit(f"Scan failed: only {len(candidates)} candidates, expected the S&P 500.")
    candidates = [c for i, c in enumerate(candidates) if i % 3 == slice_no]
    print(f"Scanning {len(candidates)} names (S&P 500 slice {slice_no + 1} of 3).")
    results = []
    for sym in candidates:
        row = analyze_single_ticker(sym, cik_map, meta_map=meta_map, pace=True)
        if row:
            results.append(row)

    if not results:
        # A green run that scanned nothing hides a blocked data feed. Fail loudly.
        raise SystemExit(f"Scan failed: 0 of {len(candidates)} audits returned data.")

    df = pd.DataFrame(results).sort_values(
        by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
        ascending=[False, False, False],
    ).reset_index(drop=True)
    df.insert(0, "Rank", df.index + 1)
    df, pe_table = apply_live_sector_pe(df)
    df = apply_quality_status(df)
    print("Live sector P/E:", pe_table or "none (fixed table used)")

    log_scan(df)
    # Keep the whole run as well as the log row. A later backtest needs every
    # number the screen saw that day, not only the first slice of the index.
    try:
        archive = _helper("scan_archive")
        if archive is not None:
            print(f"Full scan saved: {archive.save_scan(df, slot=f'slot{slice_no + 1}').name}")
    except Exception as exc:
        print(f"Full scan not saved: {exc}")
    top10 = build_top10_portfolio(df, budget=100.0)
    excel_data = to_excel_bytes(df, top10)
    excel_name = f"Stock_Genie_{datetime.date.today().isoformat()}.xlsx"

    try:
        min_score = float(get_secret_default("ALERT_MIN_SCORE", "70"))
    except (TypeError, ValueError):
        min_score = 70.0
    send_summary = get_secret_default("ALERT_DAILY_SUMMARY", "0") in {"1", "true", "True"}

    # Check the user's holdings once a day, not once per slice. The app writes
    # holdings.json, so it is read here as well as the MY_HOLDINGS_JSON secret.
    sell_hits = []
    if slice_no == 0:
        parsed_h = load_holdings()
        if parsed_h:
            try:
                macro_now = fetch_macro_regime()
                _, sell_hits = evaluate_user_holdings_list(parsed_h, cik_map, macro_now)
            except Exception as exc:
                print("holdings check skipped:", exc)

    buy_hits = df[
        (df["Bucket"] == "Core Quality")
        & (df["Status"].astype(str).str.startswith("IN BUY ZONE"))
        & (df["Composite Score"] >= min_score)
    ]

    # One alert per signal per day. Three crons a day would otherwise send the
    # same email again each time.
    alert_log = CACHE_DIR / f"alerted_{datetime.date.today().isoformat()}.txt"
    try:
        already = set(alert_log.read_text().split()) if alert_log.exists() else set()
    except OSError:
        already = set()
    buy_hits = buy_hits[~buy_hits["Ticker"].map(lambda t: f"B:{t}").isin(already)]
    sell_hits = [h for h in sell_hits if f"S:{h['Ticker']}:{h['Action']}" not in already]

    nl = chr(10)
    if buy_hits.empty and not sell_hits and not send_summary:
        print(f"Scan complete ({len(df)} corporations audited). No Buy Zone or Holdings Sell alerts triggered.")
        return

    sections = []
    subject_parts = []
    sms_parts = []
    if sell_hits:
        subject_parts.append(f"SELL ALERT: {', '.join(h['Ticker'] for h in sell_hits)}")
        sms_parts.append("SELL: " + "; ".join(f"{h['Ticker']} ({h['Action']})" for h in sell_hits))
        sections.append(
            f"HOLDINGS SELL / TRIM ALERTS ({datetime.date.today()}):{nl}"
            + nl.join(f"• {h['Ticker']} (${h['Price']:.2f}) -> {h['Action']}: {h['Reason']}" for h in sell_hits)
        )
    if not buy_hits.empty:
        subject_parts.append(f"Buy Zone: {', '.join(buy_hits['Ticker'].tolist())}")
        sms_parts.append("BUY ZONE: " + "; ".join(f"{r['Ticker']} ${r['Price']}" for _, r in buy_hits.iterrows()))
        sections.append(
            f"BUY-ZONE HITS ({datetime.date.today()}):{nl}"
            + nl.join(f"{r['Ticker']} ({r['Company']}) | Price: ${r['Price']} <= Buy: {_money(r.get('Safe Buy / Stop'))} | Score: {r['Composite Score']}/100 ({r['Test Record']})" for _, r in buy_hits.iterrows())
        )
    if not sections:
        top_core = df[df["Bucket"] == "Core Quality"].head(3)
        subject_parts.append(f"Stock Genie Daily Digest ({datetime.date.today()})")
        core_lines = [
            f"• {r['Ticker']}: ${r['Price']:.2f} | Buy Target {_money(r.get('Safe Buy / Stop'))} ({r['Status']}) | Score {r['Composite Score']}"
            for _, r in top_core.iterrows()
        ]
        sections.append(
            f"Stock Genie Daily Digest ({datetime.date.today()}):{nl}"
            f"{len(df)} corporations audited.{nl}Top Core Quality Watchlist:{nl}"
            + nl.join(core_lines)
        )
        sms_parts.append(f"Daily Scan: {len(df)} audited.")

    subject = " | ".join(subject_parts)
    body_txt = f"{nl}{nl}".join(sections) + f"{nl}{nl}Full 7-tab Excel scan workbook is attached."
    sms_txt = " | ".join(sms_parts)

    carrier_sel = get_secret_default("ALERT_CARRIER", "None (Push / Email Only)")
    logs = dispatch_alerts(
        subject=subject,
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
    )
    for l in logs:
        print(l)
    if any(l.startswith(("Email sent", "Phone push sent", "SMS text sent")) for l in logs):
        keys = [f"B:{t}" for t in buy_hits["Ticker"]] + [
            f"S:{h['Ticker']}:{h['Action']}" for h in sell_hits]
        try:
            with alert_log.open("a") as fh:
                for k in keys:
                    fh.write(k + chr(10))
        except OSError:
            pass

if "--scheduled" in sys.argv:
    run_scheduled_headless()
    sys.exit(0)

# ==============================================================================
# 8. MAIN MOBILE APP INTERFACE
# ==============================================================================
logo_b64 = base64.b64encode(LOGO_SVG.encode()).decode()
st.markdown(
    "<style>@import url('https://fonts.googleapis.com/css2?family=Bangers&display=swap');</style>"
    "<div style='display:flex;align-items:center;gap:12px'>"
    f"<img src='data:image/svg+xml;base64,{logo_b64}' width='72' alt='Masked cartoon cat'>"
    "<div><div style='font-size:2.2rem;font-weight:800;line-height:1.3;padding-top:0.15em'>Stock Genie</div>"
    "<div style=\"font-family:Bangers,cursive;font-size:1.35rem;letter-spacing:2px;color:#8b4fd6\">"
    "Catman Softworks</div></div></div>",
    unsafe_allow_html=True,
)
st.caption("16-Test Audit • Macro Forecaster • Pullback Guardrail • Excludes K-1 Partnerships")

# Ten tabs do not fit a phone. Let the tab strip scroll sideways, so it cannot
# push the page wider than the screen.
st.markdown(
    "<style>@media (max-width: 760px) {"
    "div[data-baseweb='tab-list'], div[role='tablist'] {"
    "flex-wrap: nowrap !important; overflow-x: auto !important;"
    "scrollbar-width: thin; padding-bottom: 4px; }"
    "div[data-baseweb='tab-list'] button, div[role='tablist'] button {"
    "flex: 0 0 auto; }"
    "}</style>",
    unsafe_allow_html=True,
)

macro = fetch_macro_regime()


def _macro_fmt(key: str, template: str, dash: str = "N/A") -> str:
    """Format one macro value, or show N/A when the feed gave nothing."""
    value = _num(macro.get(key))
    return template.format(value) if np.isfinite(value) else dash


with st.expander(f"🌍 Macro Market Forecaster — {macro['regime']} (Buffett {_macro_fmt('buffett_pct', '{:.1f}%')} | Curve {_macro_fmt('spread_10_2', '{:+.2f}%')})", expanded=True):
    buffett_now = _num(macro.get("buffett_pct"))
    spread_now = _num(macro.get("spread_10_2"))
    mc1, mc2 = st.columns(2)
    with mc1:
        st.metric("Buffett Mkt Cap/GDP", _macro_fmt("buffett_pct", "{:.1f}%"), macro["buffett_status"],
                  delta_color="inverse" if (np.isfinite(buffett_now) and buffett_now >= 135) else "normal")
        st.metric("Credit (HYG/IEF · VIX)", f"VIX {_macro_fmt('vix', '{:.1f}')}",
                  f"{macro['credit_status']} ({_macro_fmt('hyg_ief_chg', '{:+.1f}%')})")
    with mc2:
        st.metric("Treasury 10Y – 2Y", _macro_fmt("spread_10_2", "{:+.2f}%"),
                  f"{macro['curve_status']} (10Y {_macro_fmt('y10', '{:.2f}%')})",
                  delta_color="inverse" if (np.isfinite(spread_now) and spread_now < 0) else "normal")
        st.metric("Equity Risk Premium", _macro_fmt("erp_pct", "{:+.2f}%"),
                  f"{macro['erp_status']} (SPX {_macro_fmt('sp_vs_dma', '{:+.1f}%')} DMA)")
    st.caption(f"**Guidance:** {macro['guidance']} *(US Mkt ~{_macro_fmt('mkt_cap_t', '${:.1f}T')} vs GDP {_macro_fmt('gdp_t', '${:.1f}T')} · as of {macro['as_of']})*")

with st.container(border=True):
    st.subheader("🔍 Instant Single-Stock 16-Test Lookup")
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        lookup_ticker = st.text_input(
            "Enter any stock ticker",
            placeholder="e.g., SEIC, TEL, JKHY, AAPL, TSM",
            label_visibility="collapsed",
        )
    with col_t2:
        run_lookup = st.button("Audit Ticker", type="primary")

    # Tavily is configured once through Streamlit Cloud Secrets (or the
    # TAVILY_API_KEY environment variable). No key entry or checkbox is needed
    # in the app; research runs automatically on ticker audits when configured.
    tavily_api_key = get_secret_default("TAVILY_API_KEY", "").strip()

    if run_lookup and lookup_ticker.strip():
        with st.spinner(f"Auditing {lookup_ticker.upper()} across SEC EDGAR & Yahoo Finance..."):
            cik_map = load_sec_cik_map()
            res = analyze_single_ticker(lookup_ticker, cik_map)
        if not res:
            st.error(f"Could not find standard corporation data for '{lookup_ticker.upper()}' (or it is an L.P./MLP partnership).")
        else:
            # Use the live sector P/E from the last scan when that sector had enough peers.
            sector_pe_live = _num((st.session_state.get("sector_pe_table") or {}).get(res.get("Sector")))
            if np.isfinite(sector_pe_live):
                upd = reprice_row_values(res, sector_pe_live)
                if upd:
                    res.update(upd)
                    res["Sector P/E"] = f"live median {sector_pe_live:.1f}x from your last scan"
            if "Sector P/E" not in res:
                res["Sector P/E"] = (f"fixed table ({_sp(res.get('Sector'))['pe']:.0f}x). "
                                     "Run a scan and the lookup uses the live sector median.")

            st.success(f"**{res['Ticker']} — {res['Company']}** ({res['Sector']} • {res['Industry']} • {res['Valuation Model']})")
            m1, m2, m3 = st.columns(3)
            m1.metric("Score", f"{res['Composite Score']}/100", f"{res['Bucket']} ({res['Test Record']})")
            m2.metric("Price vs. Target", f"${res['Price']}", f"Buy/Stop: {_money(res.get('Safe Buy / Stop'))}")
            m3.metric("Status", res["Status"], f"Forecaster: {res['Forecaster']}")

            render_corridor_and_trend(res)
            st.caption(f"**Sector P/E used:** {res.get('Sector P/E')}")
            render_fair_value_methods(res)
            render_key_numbers(res)
            render_analyst_view(res)
            render_value_verdict(res)
            render_peers(res)
            render_forecaster_signals(res)
            render_institutional_audit(res)

            roiic_disp = f"{res['ROIIC %']}%" if pd.notna(res.get("ROIIC %")) else "N/A"
            alt_disp = f"{res['Altman Z']}" if pd.notna(res.get("Altman Z")) else "N/A"
            rev3_disp = (f"{res['3Y Revenue Growth %']:+.1f}%"
                         if pd.notna(res.get("3Y Revenue Growth %")) else "N/A")
            st.caption(
                f"Strategy: **{res['Strat Pts (/12)']}/12** | Institutional: **{res['Inst Pts (/20)']}/20** | "
                f"Moat: **{res['Moat Pillars (/5)']}/5** | ROE: **{res['ROE %']}%** | "
                f"3Y Rev Growth (SEC): **{rev3_disp}** | "
                f"ROIIC: **{roiic_disp}** | ROIC Spread: **{res['ROIC Spread %']}%** | Altman Z: **{alt_disp}** | Gates: **{res['Gates']}**"
            )
            st.markdown(
                f"**Evidence coverage:** {res.get('Evidence Coverage %', 0):.1f}%  |  "
                f"**Score before evidence adjustment:** {res.get('Pre-Evidence Score', 0):.1f}  |  "
                f"**Evidence adjustment:** {res.get('Evidence Adjustment %', 100):.1f}%"
            )
            st.caption(
                "Missing information is not treated as a failed business test. "
                "Instead, the score receives a bounded 30% maximum confidence haircut, "
                "weighted by each missing test's importance. Structurally inapplicable "
                "tests (such as Beneish for financial companies) are excluded."
            )
            breakdown_df = pd.DataFrame(res.get("Test Detail Breakdown", []))
            st.dataframe(breakdown_df, width="stretch", hide_index=True)

            if tavily_api_key:
                with st.spinner("Checking for missing financial information using Tavily..."):
                    tavily_result = tavily_research_missing_data(
                        res.get("Ticker", lookup_ticker), res.get("Company", ""),
                        res.get("Data Quality / Missing Inputs", ""), tavily_api_key,
                    )
                with st.expander("Tavily missing-data research results", expanded=True):
                    render_tavily_estimate(tavily_estimate_score(res, tavily_result))
                    render_tavily_research(tavily_result)
            else:
                st.caption("Tavily auto-research is not configured. Add TAVILY_API_KEY to Streamlit Cloud Secrets to enable it.")

            # Free headline links, no key. A headline is a lead, not a fact.
            news = _helper("news_links")
            if news is not None:
                with st.expander("📰 Headlines in the last 6 months", expanded=False):
                    try:
                        feed = news.recent(res.get("Ticker", lookup_ticker))
                    except Exception as exc:
                        feed = {"ok": False, "message": f"{type(exc).__name__}: {exc}"}
                    if not feed.get("ok"):
                        st.caption(f"No headline list right now. {feed.get('message', '')}")
                    elif not feed.get("items"):
                        st.caption("No headline in the last 6 months for this symbol.")
                    else:
                        st.caption(f"{len(feed['items'])} headlines from {feed['source']}, "
                                   "newest first. The feed is for this symbol, but a story can "
                                   "be about the whole market. Open the link and check it before "
                                   "you act. A headline is not a fact about the company.")
                        for item in feed["items"]:
                            when = item.get("date") or "date not given"
                            st.markdown(f"- [{item['title']}]({item['link']}) — {when}")
                        st.caption(f"Read at {feed['fetched']} UTC. The answer is cached for 24 "
                                   "hours, so a page refresh asks the feed again only once a day.")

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
            subject="Test Alert: Stock Genie",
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

with st.expander("💼 My Real Holdings & Sell-Alert Monitor", expanded=False):
    if "my_holdings" not in st.session_state:
        st.session_state["my_holdings"] = load_holdings()
    st.markdown("**Fastest way: paste one line for each holding, then press Save.**")
    st.caption("Write the ticker, the number of shares, and your average cost. "
               "Example: `PGR 25 180.50`. Commas are fine too.")
    h_paste = st.text_area("Your holdings, one per line", value="", height=130,
                           placeholder="PGR 25 180.50\nMSFT 10 380\nJPM 40 210.25",
                           key="h_paste_inp")
    hp1, hp2, _hp3 = st.columns([1, 1, 2])
    with hp1:
        if st.button("Save pasted holdings", type="primary"):
            rows, skipped = parse_holdings_text(h_paste)
            if rows:
                st.session_state["my_holdings"] = rows
                st.success(save_holdings(rows))
            else:
                st.warning("No line could be read. Use: TICKER shares average cost.")
            if skipped:
                st.warning("Skipped: " + "; ".join(skipped))
    with hp2:
        if st.button("Clear all holdings"):
            st.session_state["my_holdings"] = []
            st.info(save_holdings([]))
    if st.session_state["my_holdings"]:
        st.caption("Saved now: " + ", ".join(
            f"{h['ticker']} {h['shares']:g} @ ${h['avg_cost']:,.2f}"
            for h in st.session_state["my_holdings"]))
    st.markdown("**Or add them one at a time.**")
    hc1, hc2, hc3, hc4 = st.columns([1.2, 1, 1, 1])
    with hc1:
        h_sym = st.text_input("Holding Ticker", placeholder="PGR", key="h_sym_inp")
    with hc2:
        h_sh = st.number_input("Shares", min_value=0.0, value=0.0, step=1.0, key="h_sh_inp")
    with hc3:
        h_cost = st.number_input("Avg Cost ($)", min_value=0.0, value=0.0, step=1.0, key="h_cost_inp")
    with hc4:
        if st.button("Add Holding") and h_sym.strip() and h_sh > 0:
            st.session_state["my_holdings"].append({"ticker": h_sym.strip().upper().replace(".", "-"),
                                                  "shares": float(h_sh),
                                                  "avg_cost": float(h_cost)})
            st.success(save_holdings(st.session_state["my_holdings"]))
    if st.session_state["my_holdings"]:
        if st.button("🚨 Audit Holdings & Email Sell Alerts Now"):
            cik_map_h = load_sec_cik_map()
            h_df, h_sells = evaluate_user_holdings_list(st.session_state["my_holdings"], cik_map_h, macro)
            if not h_df.empty:
                st.caption(f"Recommended Macro T-Bill Cash Cushion: **{h_df['_cash_pct'].iloc[0]}%**")
                st.dataframe(h_df.drop(columns=["_cash_pct"]), width="stretch", hide_index=True)
            if h_sells:
                nl_h = chr(10)
                s_body = nl_h.join(f"• {s['Ticker']} (${s['Price']:.2f}) -> {s['Action']}: {s['Reason']}" for s in h_sells)
                for msg in dispatch_alerts(
                    subject=f"SELL ALERT: {', '.join(s['Ticker'] for s in h_sells)}",
                    body_text=s_body,
                    short_sms="SELL: " + "; ".join(s["Ticker"] for s in h_sells),
                    ntfy_topic=ntfy_topic,
                    recipient_email=recipient_email,
                    phone_digits=phone_digits,
                    carrier_domain=CARRIER_GATEWAYS[carrier_name],
                    sender_email=sender_email,
                    sender_app_pw=sender_app_pw,
                ):
                    st.warning(msg)
            else:
                st.success("All tracked holdings passed sell discipline and SEC 8-K checks.")

with st.expander("🔬 Backtest", expanded=False):
    st.caption("Tests a 7-check quality score (not the 16-test composite) using only 10-K data filed by each June. "
               "The ticker list is still chosen today and omits most delisted firms, so compare against "
               "the equal-weight universe, not just SPY. "
               "This panel loads its own prices from Yahoo, or from Tiingo when a name is delisted. "
               "The research reports in reports/ read the saved price files in cache/ instead. "
               "The two can differ by a fraction of a point a year, and a saved file that failed a "
               "data check is dropped by the reports but still used here.")
    pit_text = st.text_area("Test universe", PIT_UNIVERSE)
    pit_n = st.slider("Stocks held", 5, 20, 10)
    # Never prefill the server key. Before this, anyone who opened the page could
    # read the owner's key from the settings box. A typed key stays in this
    # session; a blank box falls back to the server key.
    _tk_server = get_secret_default("TIINGO_API_KEY")
    tk_key = st.text_input("Your Tiingo key (optional, for delisted TICKER:CIK entries)",
                           value="", type="password",
                           help="The server key is used when this box is blank; it is never "
                                "shown. Type your own key here to use it for this session.") or _tk_server
    inv_vol = st.checkbox("Size positions by volatility")
    stop = st.slider("Sell after a fall of % (0 = off)", 0, 50, 0, 5)
    cap = st.slider("Max stocks per sector (0 = no limit)", 0, 5, 0)
    cost = st.slider("Trading cost per yearly rebalance (bps)", 0, 100, 20, 5)
    dl = st.slider("Loss when a price series ends, % (also hits buyouts)", 0, 100, 30, 10)
    add_dead = st.checkbox("Add 8 delisted companies (7 buyouts, 1 failure; needs Tiingo key)", value=False)
    member_file = st.file_uploader("Index membership CSV (ticker, start_date, end_date, optional cik). "
                                   "Replaces the list above.", type="csv")
    universe, members = tuple(sorted(set(pit_text.upper().split()))), ()
    if member_file is not None:
        member_file.seek(0)
        raw_members = pd.read_csv(member_file)
        auto = st.session_state.get("auto_cik", {})
        if auto:
            if "cik" not in raw_members:
                raw_members["cik"] = np.nan
            tk = raw_members["ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
            raw_members["cik"] = raw_members["cik"].where(raw_members["cik"].notna(), tk.map(auto))
        universe, members, need = plan_membership(raw_members, load_sec_cik_map())
        st.write(f"{len(universe)} companies ready, {len(need)} need a CIK before they can be tested.")
        if not need.empty:
            st.download_button("Download the list needing CIKs", need.to_csv(index=False), "need_cik.csv", "text/csv")
            st.caption("Auto-find checks that the company filed a 10-K while it was in the index, 40 at a time "
                       "(SEC rate limit). Review what it finds.")
            if st.button("Try to find CIKs automatically"):
                names = wikipedia_removed_names()
                for col in ("name", "security", "company"):
                    if col in [c.lower() for c in raw_members.columns]:
                        src = next(c for c in raw_members.columns if c.lower() == col)
                        names.update(dict(zip(raw_members["ticker"].astype(str).str.upper().str.replace(".", "-", regex=False),
                                              raw_members[src].astype(str))))
                with st.spinner("Searching SEC records..."):
                    found = resolve_ciks(need, load_sec_cik_map(), names)
                st.session_state["auto_cik"] = {**st.session_state.get("auto_cik", {}),
                                                **{r.ticker: r.cik for r in found.itertuples() if r.cik}}
                st.dataframe(found, width="stretch", hide_index=True)
                st.info(f"Found {int((found['cik'] != '').sum())} of {len(found)}. Click again for the next 40, "
                        "then press Run Backtest.")
    target_file = st.file_uploader("Optional: past analyst targets CSV (date, ticker, target; split-adjusted)",
                                   type="csv")
    target_rows = ()
    if target_file is not None:
        target_file.seek(0)
        td = pd.read_csv(target_file).dropna()
        target_rows = tuple(zip(td["ticker"].str.upper(), pd.to_datetime(td["date"]).dt.strftime("%Y-%m"),
                                td["target"].astype(float)))
    if add_dead and member_file is None:
        universe = tuple(sorted({e for e in universe if e.partition(":")[0] not in DELISTED}
                                | {f"{t}:{v[0]}" for t, v in DELISTED.items()}))
    if st.button("Run Backtest"):
        with st.spinner("Downloading SEC filings and prices (a few minutes)..."):
            res = run_pit_backtest(universe, pit_n, cost, tk_key, inv_vol, stop, cap, dl, members, target_rows)
        if res.get("limited"):
            run_pit_backtest.clear()  # don't keep a partial result
            st.error("Tiingo limit reached: these results are incomplete. Run again later; saved prices are reused.")
        if "coverage" in res and not res["coverage"].empty:
            st.warning("Check coverage first. Low coverage means survivorship bias is still there.")
            st.dataframe(res["coverage"], width="stretch", hide_index=True)
        if "error" in res:
            st.warning(res["error"])
        else:
            if res["gaps"]:
                st.error("Incomplete test, years left out: " + "; ".join(res["gaps"]))
            st.dataframe(res["stats"], width="stretch")
            st.line_chart(res["curve"])
            x = res["tests"]
            st.write(f"Beat {x['beat_random']:.0f}% of 1,000 random portfolios (median CAGR {x['random_median']:.1f}%). "
                     "Below 95% could easily be luck.")
            st.write(f"Beat the universe in {x['wins']} of {x['years']} full years. Average excess: "
                     f"{x['early']:.1f}% in the first half, {x['late']:.1f}% in the second.")
            st.write(f"Rank IC {x['ic_mean']:.2f} (t = {x['ic_t']:.1f}): does a higher score mean a higher return?")
            st.dataframe(res["yearly"], width="stretch", hide_index=True)
            a = res["attr"]
            if a:
                st.write(f"Alpha after 6 factors: {a['alpha_pct_yr']:.1f}% per year (t = {a['alpha_t']:.1f}, "
                         f"{a['months']} months). A t-value under 2 is hard to tell apart from luck.")
                st.write(a["betas"])
            else:
                st.info("Factor data unavailable.")
            st.dataframe(res["picks"], width="stretch", hide_index=True)
            st.markdown("**Buy zone test**")
            st.caption(("Uses your target file where it has data. " if target_rows else "No analyst targets used. ")
                       + "Banks and insurers use the P/E and P/B model. Quality filters are stand-ins for the "
                       "live ones. Delisted stocks count only if listed as TICKER:CIK. Edge is against the "
                       "other stocks tested.")
            if res["zone"].empty:
                st.info("No buy signals found.")
            else:
                st.dataframe(res["zone"], width="stretch", hide_index=True)
        if res["skipped"]:
            st.caption("Skipped (no data): " + ", ".join(res["skipped"]))
        with st.spinner("Checking failed companies..."):
            bt = run_failed_company_audit()
        st.markdown("**Failed companies: scores from filings made before they failed**")
        st.dataframe(bt["bankrupt_df"], width="stretch", hide_index=True)
        if not bt["delist_df"].empty:
            st.markdown("**Recent SEC delisting filings**")
            st.dataframe(bt["delist_df"], width="stretch", hide_index=True)

with st.expander("🧰 Market Tools", expanded=False):
    av_key = st.text_input("Free Alpha Vantage key", get_secret_default("ALPHAVANTAGE_API_KEY"), type="password")
    es_t = st.text_input("Earnings surprise test ticker", "MSFT").upper().strip()
    if st.button("Test Earnings Surprises"):
        try:
            st.dataframe(earnings_surprise_test(es_t, av_key), width="stretch")
        except Exception as ex:
            st.warning(str(ex).replace(av_key or " ", "***"))
    if st.button("Check Credit Stress (FRED)"):
        st.dataframe(fetch_credit_stress(), width="stretch", hide_index=True)

with st.expander("📈 Live Track Record", expanded=False):
    st.caption("Each full scan is saved. Results appear once a scan is 30 days old. Overlapping scans are not "
               "independent, so expect to need a year or more. Download the log as a backup.")
    up = st.file_uploader("Restore a saved log", type="csv")
    if up is not None:
        restored = pd.read_csv(up, dtype={"Date": str})
        (merge_scan_log if "Version" in restored else merge_sell_log)(restored)
    sells = read_sell_log()
    if not sells.empty:
        st.download_button("Download sell log", sells.to_csv(index=False), "sell_log.csv", "text/csv")
    log = read_scan_log()
    if st.button("Check buy and sell signals"):
        sig_res = evaluate_signals(log, sells)
        if sig_res.empty:
            st.info("No signals are a month old yet.")
        else:
            st.caption("Good buy signals beat SPY afterwards. Good sell signals trail it.")
            st.dataframe(sig_res, width="stretch", hide_index=True)
    if log.empty:
        st.info("No scans saved yet.")
    else:
        st.download_button("Download scan log", log.to_csv(index=False), "scan_log.csv", "text/csv")
        if st.button("Check performance"):
            res_log = evaluate_scan_log(log)
            if res_log.empty:
                st.info("No scan is 30 days old yet.")
            else:
                st.dataframe(res_log, width="stretch", hide_index=True)

with st.expander("⚙️ Market Scan Parameters", expanded=False):
    c_b, c_m, c_s = st.columns(3)
    with c_b:
        budget = st.number_input("Budget ($)", min_value=10.0, value=100.0, step=10.0)
    with c_m:
        # The list now holds the S&P 500 plus the MidCap 400, about 900 names.
        max_stocks = st.slider("Max Stocks", min_value=25, max_value=1600, value=1600, step=5)
    with c_s:
        min_alert_score = st.slider("Alert Min Score", min_value=50, max_value=90, value=70, step=5)

if st.button("🚀 Run Full Market Discovery Scan", type="primary"):
    progress = st.progress(0, text="Discovering top U.S. corporations (excluding L.P. partnerships)...")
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

    if not results:
        st.error("No stocks returned data. Check your internet connection and retry.")
    else:
        df = pd.DataFrame(results).sort_values(
            by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
            ascending=[False, False, False],
        ).reset_index(drop=True)
        df.insert(0, "Rank", df.index + 1)
        # A single NaN score must not throw away a long scan at the last step.
        df["Percentile"] = (df["Composite Score"].rank(pct=True) * 100).round(0).fillna(-1).astype(int)
        df, pe_table = apply_live_sector_pe(df)
        df = apply_quality_status(df)
        st.session_state["sector_pe_table"] = pe_table

        log_scan(df)
        top10 = build_top10_portfolio(df, budget)
        st.session_state["scan_df"] = df
        st.session_state["top10_df"] = top10

        buy_hits = df[
            (df["Bucket"] == "Core Quality")
            & (df["Status"].astype(str).str.startswith("IN BUY ZONE"))
            & (df["Composite Score"] >= min_alert_score)
        ]
        if not buy_hits.empty:
            nl = chr(10)
            lines = [
                f"{r['Ticker']} (${r['Price']} <= Buy ${r['Safe Buy / Stop']}, Score {r['Composite Score']}/100, {r['Test Record']})"
                for _, r in buy_hits.iterrows()
            ]
            sms_txt = "BUY ZONE: " + "; ".join(lines)
            body_txt = f"Stock Genie Buy-Zone Alert ({datetime.date.today()}):{nl}{nl}" + nl.join(lines)
            alert_logs = dispatch_alerts(
                subject=f"Buy Zone Alert: {', '.join(buy_hits['Ticker'].tolist())}",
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
    if "Forecaster" not in df.columns or "Action" not in df.columns:
        df = df.copy()
        if "Forecaster" not in df.columns:
            df["Forecaster"] = "Mixed"
        if "Action" not in df.columns:
            df["Action"] = "Hold (Watch Valuation)"
        st.session_state["scan_df"] = df
    if "Forecaster" not in top10.columns or "Action" not in top10.columns:
        top10 = top10.copy()
        if "Forecaster" not in top10.columns:
            top10["Forecaster"] = "Mixed"
        if "Action" not in top10.columns:
            top10["Action"] = "Hold (Watch Valuation)"
        st.session_state["top10_df"] = top10

    COMPACT_COL_CFG = {
        "Ind #": st.column_config.NumberColumn("#", width="small"),
        "Ticker": st.column_config.TextColumn("Sym", width="small"),
        "Composite Score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
        "Evidence Coverage %": st.column_config.NumberColumn("Data %", format="%.0f%%", width="small"),
        "Price": st.column_config.NumberColumn("Price", format="$%.2f", width="small"),
        "Safe Buy / Stop": st.column_config.NumberColumn("Buy/Stop", format="$%.2f", width="small"),
        "Status": st.column_config.TextColumn("Status", width="medium"),
        "Action": st.column_config.TextColumn("Action", width="medium"),
        "Country": st.column_config.TextColumn("Country", width="small"),
        "Test Record": st.column_config.TextColumn("Test Record", width="small"),
        "Forecaster": st.column_config.TextColumn("Forecaster", width="medium"),
        "200 Trend": st.column_config.TextColumn("Trend", width="small"),
    }

    pe_live = st.session_state.get("sector_pe_table") or {}
    if pe_live:
        st.caption("**Live sector P/E in use** — " + ", ".join(
            f"{k} {v:.1f}x" for k, v in sorted(pe_live.items()))
            + f". A sector needs {MIN_SECTOR_PE_NAMES} scanned names for a live median; "
            "the other sectors use the fixed table.")
    else:
        st.caption(f"**Fixed sector P/E table in use** — no sector had {MIN_SECTOR_PE_NAMES} "
                   "names in this scan, so no live median was possible.")

    data_line = stored_data_status()
    if data_line:
        st.caption(f"**Saved data in the repo** — {data_line}. The daily update refreshes "
                   "these files.")

    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11 = st.tabs([
        "🏆 Top 10",
        "💎 Core Quality",
        "⚡ Tactical",
        "🌍 International",
        "🏭 Top 10 / Industry",
        "🧪 Top 3 / Test",
        "🕒 Scan History",
        "🏅 Test Leaders",
        "🏛️ The Whole Record",
        "📰 New Filings",
        "🧪 My Method",
    ])

    with tab8:
        render_test_leaders(df)

    with tab9:
        render_whole_record()

    with tab10:
        render_filings()

    with tab11:
        # One method, two views: today's scan, then the saved panel.
        helper = _helper("method_ui")
        if helper is None:
            st.info("The method page is missing (tools/method_ui.py).")
        else:
            helper.render_method_lab(df)

    with tab1:
        c_bz, c_div = st.columns([1, 2])
        with c_bz:
            render_buy_zone_metric(top10)
        with c_div:
            div_info = compute_portfolio_diversity(top10)
            st.metric("Portfolio Diversity", div_info["rating"], div_info["summary"])

        top10_display = top10[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop", "Status", "Action",
            "Forecaster", "Test Record", "Bucket", "Alloc ($)", "Weight %", "Industry", "Company", "Rank"
        ]]
        st.dataframe(top10_display, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        render_formula_screen(df)
        render_test_inspector(top10, "top10")

    with tab2:
        core_df = df[df["Bucket"] == "Core Quality"]
        render_buy_zone_metric(core_df)
        core_view = core_df[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop", "Status",
            "Forecaster", "Test Record", "Industry", "Company", "ROE %", "Altman Z", "Rank"
        ]]
        st.dataframe(core_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        render_test_inspector(core_df, "core")

    with tab3:
        tac_df = df[df["Bucket"] != "Core Quality"]
        render_buy_zone_metric(tac_df)
        tac_view = tac_df[[
            "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop", "Status",
            "Forecaster", "Test Record", "Industry", "Company", "3Y Vol %", "Gates", "Rank"
        ]]
        st.dataframe(tac_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
        render_test_inspector(tac_df, "tactical")

    with tab4:
        intl_df = df[df["Is International"] == "Yes"] if "Is International" in df.columns else pd.DataFrame()
        render_buy_zone_metric(intl_df)
        if intl_df.empty:
            st.info("No international ADRs found in the current scan universe. Use Instant Single-Stock Lookup above to audit global ADR tickers like TSM, ASML, NVO, SAP, AZN.")
        else:
            intl_view = intl_df[[
                "Ticker", "Composite Score", "Evidence Coverage %", "Price", "Safe Buy / Stop", "Status",
                "Forecaster", "Test Record", "Country", "Industry", "Company", "ROE %", "Currency Note", "Rank"
            ]]
            st.dataframe(intl_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            render_test_inspector(intl_df, "intl")

    with tab5:
        ind_counts = df["Industry"].value_counts()
        industries_sorted = ind_counts.index.tolist()
        view_mode = st.radio(
            "Industry View",
            ["All Industries Stacked (Top 10 Each)", "Single Industry (Top 10)"],
            horizontal=True,
            label_visibility="collapsed",
        )

        if view_mode == "Single Industry (Top 10)":
            ind_options = [f"{ind} ({ind_counts[ind]})" for ind in industries_sorted]
            sel_label = st.selectbox("Choose Industry", ind_options, label_visibility="collapsed")
            chosen_ind = sel_label.rsplit(" (", 1)[0]
            ind_sub = df[df["Industry"] == chosen_ind].sort_values(
                by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
                ascending=[False, False, False],
            ).head(10).copy()
            ind_sub.insert(0, "Ind #", range(1, len(ind_sub) + 1))
            render_buy_zone_metric(ind_sub)
            ind_view = ind_sub[[
                "Ind #", "Ticker", "Composite Score", "Price", "Safe Buy / Stop",
                "Status", "Test Record", "Bucket", "Company", "ROE %", "Rank"
            ]]
            st.dataframe(ind_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            render_test_inspector(ind_sub, "industry_single")
        else:
            render_buy_zone_metric(df)
            for ind in industries_sorted:
                ind_sub = df[df["Industry"] == ind].sort_values(
                    by=["Composite Score", "Inst Pts (/20)", "ROIC Spread %"],
                    ascending=[False, False, False],
                ).head(10).copy()
                ind_sub.insert(0, "Ind #", range(1, len(ind_sub) + 1))
                with st.expander(f"🏭 {ind} — Top {len(ind_sub)}", expanded=True):
                    ind_view = ind_sub[[
                        "Ind #", "Ticker", "Composite Score", "Price", "Safe Buy / Stop",
                        "Status", "Test Record", "Bucket", "Company"
                    ]]
                    st.dataframe(ind_view, width="stretch", hide_index=True, column_config=COMPACT_COL_CFG)
            render_test_inspector(df, "industry_all")

    with tab6:
        test_view_mode = st.radio(
            "Test View",
            ["All 16 Tests Stacked (Top 3 Passers Each)", "Single Test (Top 3 Passers)"],
            horizontal=True,
            label_visibility="collapsed",
        )

        TEST_COL_CFG = {
            "Test Rank": st.column_config.NumberColumn("#", width="small"),
            "Ticker": st.column_config.TextColumn("Sym", width="small"),
            "Price": st.column_config.NumberColumn("Price", format="$%.2f", width="small"),
            "Composite Score": st.column_config.NumberColumn("Score", format="%.0f", width="small"),
            "Test Rating": st.column_config.TextColumn("Result", width="small"),
            "Status": st.column_config.TextColumn("Status", width="medium"),
            "Test Record": st.column_config.TextColumn("Test Record", width="small"),
        }

        if test_view_mode == "Single Test (Top 3 Passers)":
            vq_label = "💵 Value + Quality (panel)"
            chosen_test = st.selectbox("Choose Test", TEST_NAMES + [vq_label],
                                       label_visibility="collapsed")
            if chosen_test == vq_label:
                top_passers = get_top_value_quality(df, top_n=3)
                render_buy_zone_metric(top_passers)
                if top_passers.empty:
                    st.info("No stock had 4 or more of the 7 value and quality checks in this scan.")
                else:
                    st.dataframe(top_passers[["Test Rank", "Ticker", "Price", "Composite Score",
                                              "Test Rating", "Status", "Test Record", "Industry",
                                              "Company", "Verdict"]],
                                 width="stretch", hide_index=True, column_config=TEST_COL_CFG)
                top_passers = pd.DataFrame()
            else:
                top_passers = get_top_passers_for_test(df, chosen_test, top_n=3)
                render_buy_zone_metric(top_passers)
            if top_passers.empty and chosen_test != vq_label:
                st.info(f"No stocks passed '{chosen_test}' in this scan.")
            elif not top_passers.empty:
                t_view = top_passers[[
                    "Test Rank", "Ticker", "Price", "Composite Score",
                    "Test Rating", "Status", "Test Record", "Industry", "Company"
                ]]
                st.dataframe(t_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
                render_test_inspector(top_passers, "test_single")
        else:
            render_buy_zone_metric(df)
            new_best = scan_value_quality_rank(df, top_n=10)
            with st.expander(f"🏅 Six-signal rank — best {len(new_best)}", expanded=True):
                if new_best.empty:
                    st.caption("Needs six numbers on at least five stocks: P/B, EV/EBIT, gross profit / "
                               "assets, Piotroski, accruals and Ohlson O.")
                else:
                    st.dataframe(new_best[["Rank", "Ticker", "Price", "Composite Score",
                                           "Method Score", "Status", "Industry", "Company"]],
                                 width="stretch", hide_index=True)
                    _fig = app_figures()
                    st.caption("Every stock is scored against the other stocks in today's scan, not "
                               "against a fixed cut-off. Measured on "
                               f"{_fig_text(_fig, 'panel_rows')} company-years (delisted names "
                               "included): the value-plus-quality subset (book/market, gross "
                               "profit/assets, accruals, Ohlson O) beat the average member by "
                               f"about {_fig_text(_fig, 'four_signal_mean')} points a year, in "
                               f"{_fig.get('four_signal_mean_years', 'N/A')} years. That is the "
                               "mean of the yearly rows; all years together compound to "
                               f"{_fig_text(_fig, 'four_signal_big')} points. After six tests the "
                               f"correction makes p about {_fig_p(_fig, 'four_signal_p_adj6')}, "
                               "so it is a ranking aid, not a proven edge. See data/figures.json "
                               "for the exact numbers.")
            vq_top = get_top_value_quality(df, top_n=3)
            with st.expander(f"💵 Value + Quality — Top {len(vq_top)} Passers", expanded=True):
                if vq_top.empty:
                    st.caption("No stock had 4 or more of the 7 value and quality checks in this scan.")
                else:
                    vq_view = vq_top[["Test Rank", "Ticker", "Price", "Composite Score",
                                      "Test Rating", "Status", "Test Record", "Industry",
                                      "Company", "Verdict"]]
                    st.dataframe(vq_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
            for t_name in TEST_NAMES:
                top_passers = get_top_passers_for_test(df, t_name, top_n=3)
                with st.expander(f"🧪 {t_name} — Top {len(top_passers)} Passers", expanded=True):
                    if top_passers.empty:
                        st.caption("No stocks passed this test in the current scan.")
                    else:
                        t_view = top_passers[[
                            "Test Rank", "Ticker", "Price", "Composite Score",
                            "Test Rating", "Status", "Test Record", "Industry", "Company"
                        ]]
                        st.dataframe(t_view, width="stretch", hide_index=True, column_config=TEST_COL_CFG)
            render_test_inspector(df, "test_all")

    with tab7:
        st.subheader("🕒 Scan History & Accuracy Scorecard")
        coverage = _helper("source_coverage")
        if coverage is not None:
            with st.expander("📚 What data this scan could read", expanded=False):
                st.dataframe(coverage.scan_fill(df), width="stretch", hide_index=True)
                st.caption("A blank field is a gap in the saved data, not a zero. Every saved "
                           "source and its fill rate is in reports/sources.md.")
        render_scan_changes()
        st.caption("Compare past scan buy/sell prices against current market data to verify valuation accuracy.")
        c_save, c_ref = st.columns([1, 1])
        with c_save:
            if st.button("💾 Save Current Scan Snapshot", key="save_snap_btn"):
                before = len(read_scan_log())
                log_scan(df)
                try:
                    archive = _helper("scan_archive")
                    if archive is not None:
                        saved = archive.save_scan(df, slot="manual")
                        st.caption(f"Full scan saved: {saved.name}")
                except Exception as exc:
                    st.warning(f"The full scan was not saved: {exc}")
                if len(read_scan_log()) > before:
                    st.success("Snapshot saved to scan_log.csv!")
                else:
                    st.info("Today's scan is already saved. The first scan of each day is kept.")
        s_log = read_scan_log()
        if not s_log.empty:
            dates = sorted(s_log["Date"].unique(), reverse=True)
            sel_d = st.selectbox("Historical Scan Snapshot", dates, key="sel_hist_scan")
            snap_sub = s_log[s_log["Date"] == sel_d].copy()
            cur_px_map = dict(zip(df["Ticker"], df["Price"]))
            snap_sub = snap_sub[pd.to_numeric(snap_sub["Price"], errors="coerce") > 0].copy()
            snap_sub["Price Now"] = snap_sub["Ticker"].map(cur_px_map)  # blank if not in today's scan
            snap_sub["% Change"] = ((snap_sub["Price Now"] - snap_sub["Price"]) / snap_sub["Price"] * 100).round(1)
            days_old = (datetime.date.today() - datetime.date.fromisoformat(str(sel_d)[:10])).days
            st.caption(f"{days_old} days since this scan. Only stocks in today's scan are counted, and nothing is "
                       "compared with SPY here: use Live Track Record for that. Under 30 days is too early to judge.")
            bz_recs = snap_sub[snap_sub["Status"].astype(str).str.startswith("IN BUY ZONE")
                               & snap_sub["% Change"].notna()]
            w_rate = round((bz_recs["% Change"] > 0).mean() * 100, 1) if not bz_recs.empty else np.nan
            avg_g = round(bz_recs["% Change"].mean(), 1) if not bz_recs.empty else np.nan
            k1, k2, k3 = st.columns(3)
            k1.metric("Buy Zone Win Rate", "N/A" if pd.isna(w_rate) else f"{w_rate}%", f"{len(bz_recs)} evaluated")
            k2.metric("Avg Buy Return", "N/A" if pd.isna(avg_g) else f"{avg_g:+.1f}%")
            k3.metric("Stocks Tracked", f"{len(snap_sub)}")
            st.dataframe(snap_sub[["Ticker", "Status", "Price", "Price Now", "% Change", "Composite Score", "Bucket"]], width="stretch", hide_index=True)
            st.download_button("📥 Export Snapshot CSV", snap_sub.to_csv(index=False).encode("utf-8"), f"snapshot_{sel_d}.csv", "text/csv")
        else:
            st.info("No snapshots saved yet. Click 'Save Current Scan Snapshot' above to record your first baseline.")
        st.caption("Every scan is kept in full under cache/scans, one file per run, with an index. "
                   "See reports/scans.md for the list. This is the data a later backtest reads.")

    st.caption(f"⚠️ {DISCLAIMER}")
    excel_data = to_excel_bytes(df, top10)
    st.download_button(
        label="📥 Download Full Excel Workbook (.xlsx)",
        data=excel_data,
        file_name=f"Stock_Genie_{datetime.date.today().isoformat()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
