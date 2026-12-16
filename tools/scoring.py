#!/usr/bin/env python3
"""The score engine: one place, no Streamlit.

This code used to sit inside android_scanner_app.py under a note that called it
"single source of truth for the score". It was 986 lines in a 7,300-line page,
so nobody could test it alone. It is moved here with no change to its logic:
the same test names, the same weights, the same score.

The page imports it. Nothing here calls Streamlit or reads a file.

    python tools/scoring.py     # print the version and the test names
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

import numpy as np
import pandas as pd

# ==============================================================================
# THE SCORE ENGINE — one source of truth for the score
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
    negative_equity: bool = False     # stockholders' equity is zero or below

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
    # A missing EPS is unknown, not zero and not the current price. Using price
    # here made a loss-making or data-poor bank look fairly valued.
    pe_fair = (norm_eps * target_pe) if norm_eps > 0 else np.nan
    roe_spread = eff_roe - COST_OF_EQUITY if roe_known else np.nan
    growth_for_pb = max(eps_growth - 0.04, 0.0) if np.isfinite(_num(eps_growth)) else 0.0
    justified_pb = (float(np.clip(1.0 + max(roe_spread, -0.04) * 10.5 + growth_for_pb * 3.5, 0.85, 3.25))
                    if roe_known else np.nan)
    pb_fair = (bvps * justified_pb) if (bvps > 0 and np.isfinite(justified_pb)) else np.nan
    if bvps > 0 and np.isfinite(pb_fair) and np.isfinite(pe_fair) and pe_fair > pb_fair * bench["cap_vs_pb"]:
        pe_fair = pb_fair * bench["cap_vs_pb"]
    if analyst_target and analyst_target > 0:
        cap = analyst_target * 1.12
        if np.isfinite(pe_fair):
            pe_fair = min(pe_fair, cap)
        if np.isfinite(pb_fair):
            pb_fair = min(pb_fair, cap)
    # Weight only the methods that produced a real number. An unavailable
    # method must never poison the mean or get its weight counted.
    parts = []
    if np.isfinite(pe_fair):
        parts.append((bench["pe_w"], pe_fair))
    if np.isfinite(pb_fair):
        parts.append((bench["pb_w"], pb_fair))
    if analyst_target and analyst_target > 0:
        parts.append((bench["analyst_w"], analyst_target))
    w_sum = sum(w for w, _ in parts)
    fair_val = (sum(w * v for w, v in parts) / w_sum) if (parts and w_sum > 0) else np.nan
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
    """Growth estimates that need no invented number.

    The first three are shown as inputs. `Used in DCF` is the median of the
    forward EPS and sustainable-growth estimates; the 3-year revenue CAGR is the
    fallback when neither of those is available.
    """
    ttm, fwd = _num(f.eps_ttm), _num(f.eps_fwd)
    fwd_g = (fwd / ttm - 1.0) if (np.isfinite(ttm) and ttm > 0
                                 and np.isfinite(fwd) and fwd > 0) else np.nan
    roe, payout = _num(f.roe), _num(f.payout_ratio)
    sus_g = (roe * (1.0 - payout)) if (np.isfinite(roe) and np.isfinite(payout)
                                       and 0.0 <= payout <= 1.0) else np.nan
    vals = sorted(v for v in (fwd_g, sus_g) if np.isfinite(v))
    if not vals:
        # Prefer the 3-year filing CAGR over a single year's revenue growth;
        # the input table names the 3-year figure.
        rev_g = _num(f.rev_cagr_3y)
        if not np.isfinite(rev_g):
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


def _method_label(names: list[str]) -> str:
    """'A, B and C'. Used so the label names only the methods that ran."""
    names = [n for n in names if n]
    if not names:
        return "no method"
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + " and " + names[-1]


def fair_value_methods(f: Fundamentals, sector_pe=None) -> dict:
    """Every fair-value method the data supports. The score uses the median.

    `sector_pe` is the live median P/E of the sector from this scan. Without it the
    fixed SECTOR_PROFILE table is used, and the method label says which one ran.
    The label lists only the methods that entered the median: a stock with no free
    cash flow must not be described as a median that includes a DCF.
    """
    price = _num(f.price)
    rows = []  # (method, value, enters the median, short name)
    if f.is_financial:
        eps, bvps, norm_roe = _financial_eps(f)
        growth_in = _fv_growth_inputs(f)
        val = compute_pe_pb_fair_value(price, eps, bvps, norm_roe, growth_in["Used in DCF"],
                                       f.fin_subsector, _num(f.analyst_target, 0.0))
        rows.append(("P/E model (target P/E x EPS)", val["pe_fair"], True, "P/E model"))
        rows.append(("P/B model (justified P/B x book value)", val["pb_fair"], True, "P/B model"))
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
                     _fv_dcf_value(fcf_ps, growth, COST_OF_EQUITY), True, "DCF"))
        live_pe = _num(sector_pe)
        if np.isfinite(live_pe) and live_pe > 0:
            pe_used, pe_txt = live_pe, f"live median {live_pe:.1f}x"
        else:
            pe_used, pe_txt = sp["pe"], f"table {sp['pe']:.0f}x"
        rows.append((f"Sector P/E ({pe_txt}) x normalised EPS",
                     eps_n * pe_used if np.isfinite(eps_n) else np.nan, True, "sector P/E"))
        # A no-growth value must use current earnings, so it is not counting growth twice.
        eps_epv = _num(f.eps_ttm)
        if not (np.isfinite(eps_epv) and eps_epv > 0):
            eps_epv = eps_n
        rows.append((f"Earnings power value (current EPS / {COST_OF_EQUITY * 100:.1f}% cost of equity)",
                     eps_epv / COST_OF_EQUITY if np.isfinite(eps_epv) else np.nan, True,
                     "earnings power"))
        rows.append(("Graham floor (sqrt(22.5 x EPS x book value))",
                     _graham_number(_num(f.eps_ttm), _num(f.book_value_per_share)), False,
                     "Graham floor"))
    target = _num(f.analyst_target, 0.0)
    if target > 0:
        rows.append(("Analyst target", target, True, "analyst target"))
    used_rows = [r for r in rows if r[2] and np.isfinite(_num(r[1])) and _num(r[1]) > 0]
    used = [v for _, v, _, _ in used_rows]
    median = _fv_median(used)
    spread = (round((max(used) - min(used)) / median * 100.0, 1)
              if len(used) >= 2 and np.isfinite(median) and median > 0 else np.nan)
    label = "Median of " + _method_label([short for *_, short in used_rows])
    return {
        "median": median,
        "label": label,
        "count": len(used),
        "spread_pct": spread,
        "growth": growth_in,
        "rows": [{"Method": m,
                  "Value": (round(float(v), 2)
                            if np.isfinite(_num(v)) and _num(v) > 0 else np.nan),
                  "In median": ("Yes" if (use and np.isfinite(_num(v)) and _num(v) > 0)
                                else ("No (not available)" if use else "No (reference only)"))}
                 for m, v, use, _ in rows],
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
    # The published cutoff is -1.78: above it the model flags a likely
    # manipulator. The full pass is set tighter at -2.22 on purpose; -1.78 to
    # -2.22 is only a partial pass, so a weak screen never scores 2.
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
    # Negative equity is known leverage trouble, not a missing value. Score it
    # as a fail on the leverage tests so it never reads as a pass.
    neg_eq = bool(getattr(f, "negative_equity", False))
    moat = ctx["moat_count"]
    tests["Buffett Moat"] = _tier2(
        np.isfinite(rel_roe) and rel_roe >= 1.25 and de < 0.60 and moat >= 3
             and not neg_eq,
        np.isfinite(rel_roe) and rel_roe >= 1.00 and moat >= 2 and not neg_eq,
        np.isfinite(rel_roe) and (np.isfinite(de) or neg_eq),
    )

    # --- Low Disrupt: no shared inputs with Moat (was double counted) ------
    tests["Low Disrupt"] = _tier2(
        mstd <= 3.0 and de < 0.60 and rev_g >= -0.02 and not neg_eq,
        ((mstd <= 6.0) or (de < 0.80)) and not neg_eq,
        np.isfinite(mstd) and (np.isfinite(de) or neg_eq) and np.isfinite(rev_g),
    )

    ctx.update(rel_roe=rel_roe, rel_om=rel_om, rel_pe=rel_pe,
               roic_spread=spread, mom=mom, mstd=mstd, vol=vol)
    return tests


DIVIDEND_YIELD_FLOOR_PCT = 1.0  # dividend_yield is a percent, so this is 1%


def _moat_count(f: Fundamentals, ctx: dict) -> int:
    """Five moat signs. `dividend_yield` is a percent, not a fraction."""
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
        div_y >= DIVIDEND_YIELD_FLOOR_PCT,
    ])


def _balance_sheet_test(f: Fundamentals, ctx: dict):
    nd = _num(ctx["nd_ebitda"])
    if not np.isfinite(nd):
        return None
    altman = _num(f.altman_z)
    # Altman's safe zone starts at 2.99. Small caps get a higher bar (3.5)
    # because the same Z is noisier for them.
    z_req = 3.5 if f.cap_tier in ("Small-Cap", "Unknown") else 3.0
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

    neg_eq = bool(getattr(f, "negative_equity", False))
    gates = []
    if np.isfinite(eps) and eps <= 0:
        gates.append("NEG_EARNINGS")
    if neg_eq or (np.isfinite(de) and de > bench["max_de"] * 1.8):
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
        0 if neg_eq else (None if not np.isfinite(de)
        else (2 if de <= bench["max_de"] else (1 if de <= bench["max_de"] * 1.4 else 0)))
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
    mos = FINANCIAL_SMALL_MOS if f.cap_tier in ("Small-Cap", "Unknown") else FINANCIAL_MOS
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
    accruals, gross profit / assets, and Ohlson O. At least three of the six
    must be computable, else the test returns None instead of a low score. On the full panel (see data/figures.json), the equal-weight six-signal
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
    # EV needs both debt and cash. Treating a missing debt or cash number as
    # zero made the earnings yield look better than the data supports.
    ey = np.nan
    if (np.isfinite(mc) and np.isfinite(debt) and np.isfinite(cash)
            and np.isfinite(ebit)):
        ev = mc + debt - cash
        if ev > 0:
            ey = ebit / ev * 100.0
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
    if bool(getattr(f, "negative_equity", False)):
        gates.append("NEGATIVE_EQUITY")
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
    mos = 0.75 if f.cap_tier in ("Small-Cap", "Unknown") else 0.78
    return dict(tests=tests, gates=gates, fair_val=fair_val,
                roic_spread=ctx["roic_spread"] if np.isfinite(ctx["roic_spread"])
                else (roa - COST_OF_EQUITY) * 100.0,
                fcf_conv=fcf_conv, moat_count=ctx["moat_count"], is_core=is_core,
                mos=mos, val_model=fv["label"], weights=weights, fv=fv,
                no_val_basis=not np.isfinite(fair_val),
                eps_used=_num(f.eps_ttm), norm_roe=roe)


def _dip_text(x: float) -> str:
    """A dip percentage with enough digits that a small need never reads 0%."""
    v = abs(float(x))
    if v < 0.05:
        return "<0.1%"
    if v < 1.0:
        return f"{v:.1f}%"
    return f"{v:.0f}%"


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
    eps_val = _num(branch.get("eps_used"))
    if branch["is_core"] and np.isfinite(fair_val) and fair_val > 0:
        safe_buy = round(fair_val * branch["mos"], 2)
        diff_pct = ((safe_buy - price) / price) * 100.0
        if f.is_financial:
            pct_hi = _num(f.pct_from_hi())
            fin_ok = ((np.isfinite(pct_hi) and pct_hi <= -0.05)
                      or (np.isfinite(_num(f.eps_growth)) and _num(f.eps_growth) >= 0.08))
            if price <= safe_buy and not (np.isfinite(eps_val) and eps_val > 0):
                # No positive earnings estimate means no earnings-based buy.
                status = "No Buy Zone (no positive EPS)"
            elif price <= safe_buy and fin_ok:
                status = "IN BUY ZONE"
            elif price <= safe_buy and not np.isfinite(pct_hi):
                # Missing 52-week data cannot confirm the dip the buy rule
                # needs. Never label this as a buy zone.
                status = "No Buy Zone (no 52W data)"
            elif price <= safe_buy:
                # Cheap, but the buy trigger is not met yet. Do not claim a
                # buy zone or a 52-week high that was not measured.
                status = "Wait (needs dip or growth)"
            elif diff_pct >= -8.0:
                # diff_pct is negative while the price is above the safe buy, so
                # this is the dip still needed, not one already taken.
                status = f"Near (needs {_dip_text(diff_pct)} dip)"
            else:
                status = f"Wait ({_dip_text(diff_pct)} dip still needed)"
        else:
            pct_hi = _num(f.pct_from_hi())
            eps_ok = ((np.isfinite(_num(f.eps_ttm)) and _num(f.eps_ttm) > 0)
                      or (np.isfinite(_num(f.eps_fwd)) and _num(f.eps_fwd) > 0))
            # A missing 52-week range must not read as "at the high".
            if price <= safe_buy and not eps_ok:
                # No positive earnings estimate means no earnings-based buy.
                status = "No Buy Zone (no positive EPS)"
            elif price <= safe_buy and not np.isfinite(pct_hi):
                # Missing 52-week data cannot confirm the 10% dip. Never label
                # this as a buy zone.
                status = "No Buy Zone (no 52W data)"
            elif price <= safe_buy and pct_hi <= -0.10:
                status = "IN BUY ZONE"
            elif price <= safe_buy:
                # Cheap but still near the high: say how near, do not claim the high.
                off = abs(pct_hi) * 100.0
                status = f"Near 52W High ({off:.0f}% off)" if off >= 1.0 else f"Near 52W High ({off:.1f}% off)"
            elif diff_pct >= -8.0:
                status = f"Near (needs {_dip_text(diff_pct)} dip)"
            else:
                status = f"Wait ({_dip_text(diff_pct)} dip still needed)"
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


def pb_points(pb) -> int | None:
    """Graham's P/B bands: 2 points at 1.5 or less, 1 at 3.0 or less, else 0.

    The test is on P/B itself. Testing 1/P/B against 0.67 made P/B 1.5 a one
    point row, because 1/1.5 is 0.6666..., while the caption called 1.5 a full
    pass. None means the number is missing (or zero, which is not a P/B). A
    negative P/B is a real reading: the book value is negative, so the name
    scores 0 and stays in the denominator instead of vanishing from the verdict.
    """
    try:
        v = float(pb)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(v) or v == 0:
        return None
    if v < 0:
        return 0
    return 2 if v <= 1.5 else (1 if v <= 3.0 else 0)


def ey_points(ev_ebit) -> int | None:
    """An 8% earnings yield on EV is EV/EBIT 12.5; 5% is 20. Same edge rule."""
    try:
        v = float(ev_ebit)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(v) or v <= 0:
        return None
    return 2 if v <= 12.5 else (1 if v <= 20.0 else 0)


def _check() -> int:
    """Small hand-worked cases. Exit 1 on any wrong number.

    Each expected value is written out here on its own, so the code has to match
    arithmetic that a person can follow. No file, network or scan is needed.
    """
    import math

    fails: list[str] = []

    def same(label: str, got, want, tol: float = 1e-6) -> None:
        both_nan = (isinstance(want, float) and math.isnan(want)
                    and isinstance(got, float) and math.isnan(got))
        try:
            ok = both_nan or abs(float(got) - float(want)) <= tol
        except (TypeError, ValueError):
            ok = got == want
        print(f"  {'ok  ' if ok else 'FAIL'} {label}: {got!r} (want {want!r})")
        if not ok:
            fails.append(label)

    def fund(**kw) -> Fundamentals:
        base = dict(ticker="TEST", price=100.0, sector="Technology", is_financial=False)
        base.update(kw)
        return Fundamentals(**base)

    print("Graham number = sqrt(22.5 x EPS x BVPS)")
    same("graham(4, 25)", _graham_number(4, 25), math.sqrt(22.5 * 4 * 25))
    same("graham(-1, 25) is 0", _graham_number(-1, 25), 0.0)
    same("graham(4, nan) is 0", _graham_number(4, np.nan), 0.0)

    print("DCF: 5 years of cash flow, then a perpetuity")
    flat = sum(1.0 / 1.1 ** t for t in range(1, 6)) + (1.0 * 1.025 / 0.075) / 1.1 ** 5
    same("dcf(1, 0%, 10%)", _fv_dcf_value(1.0, 0.0, 0.10), flat)
    # One year at 2% and then 2.5% forever, by hand.
    same("dcf(1, 0%, 3%) has no basis", _fv_dcf_value(1.0, 0.0, 0.03), float("nan"))
    same("dcf(loss-making FCF) has no basis", _fv_dcf_value(-1.0, 0.05, 0.10), float("nan"))

    print("median")
    same("_fv_median([3,1,2])", _fv_median([3, 1, 2]), 2.0)
    same("_fv_median([4,1,3,2])", _fv_median([4, 1, 3, 2]), 2.5)
    same("_fv_median([0,-1,None])", _fv_median([0, -1, None]), float("nan"))

    print("3-year revenue CAGR from annual filings")
    same("100 -> 133.1 over 3 years is 10%",
         _revenue_cagr({"2021-12-31": 100.0, "2024-12-31": 133.1}, 3), 0.10, 1e-4)
    same("a 2-year gap is not a 3-year rate",
         _revenue_cagr({"2022-12-31": 100.0, "2024-12-31": 121.0}, 3), float("nan"))
    same("no filing near the target year is not a rate",
         _revenue_cagr({"2020-12-31": 100.0, "2024-12-31": 200.0}, 3), float("nan"))

    print("text")
    same("_money(None)", _money(None), "N/A")
    same("_money(12.3)", _money(12.3), "$12.30")
    same("_pct(0.094)", _pct(0.094), "+9.4%")
    same("_pct(None)", _pct(None), "N/A")

    print("tiers")
    same("_tier2 full", _tier2(True, True), 2)
    same("_tier2 partial", _tier2(False, True), 1)
    same("_tier2 fail", _tier2(False, False), 0)
    same("_tier2 unknown", _tier2(False, False, applicable=False), None)

    print("weights")
    same("weights sum to 1", sum(WEIGHTS.values()), 1.0, 1e-9)
    same("16 tests", float(len(TEST_NAMES)), 16.0)
    same("every test has a weight", set(WEIGHTS) == set(TEST_NAMES), True)
    same("every test says what data it needs", set(TEST_DATA_REQUIREMENTS) == set(TEST_NAMES), True)

    print("Piotroski thresholds (F-score 0-9)")
    same("9 -> 2", _piotroski_test(fund(f_score=9.0)), 2)
    same("7 -> 2", _piotroski_test(fund(f_score=7.0)), 2)
    same("6 -> 1", _piotroski_test(fund(f_score=6.0)), 1)
    same("4 -> 1", _piotroski_test(fund(f_score=4.0)), 1)
    same("3 -> 0", _piotroski_test(fund(f_score=3.0)), 0)
    same("unknown -> None", _piotroski_test(fund(f_score=np.nan)), None)

    print("Balance sheet (net debt / EBITDA, Altman Z)")
    same("0.4x and Z 3.5 (large) -> 2",
         _balance_sheet_test(fund(cap_tier="Large-Cap"), {"nd_ebitda": 0.4}), 2)
    same("0.4x and Z 3.5 (small) -> 2",
         _balance_sheet_test(fund(cap_tier="Small-Cap"), {"nd_ebitda": 0.4}), 2)
    same("0.4x and Z 3.2 (small) -> 1",
         _balance_sheet_test(fund(cap_tier="Small-Cap", altman_z=3.2), {"nd_ebitda": 0.4}), 1)
    same("unknown size uses the small-cap Z bar (3.2 -> 1)",
         _balance_sheet_test(fund(cap_tier="Unknown", altman_z=3.2), {"nd_ebitda": 0.4}), 1)
    same("1.5x -> 1", _balance_sheet_test(fund(), {"nd_ebitda": 1.5}), 1)
    same("2.5x -> 0", _balance_sheet_test(fund(), {"nd_ebitda": 2.5}), 0)
    same("no debt data -> None", _balance_sheet_test(fund(), {"nd_ebitda": np.nan}), None)

    print("Value + Quality: 11 of 12 points is a pass")
    good = fund(pb=2.0, market_cap=1000.0, total_debt=0.0, total_cash=0.0, ebit=90.0,
                f_score=7.0, accruals_ratio=-0.03, gp_assets_pct=35.0, ohlson_o=-4.0)
    same("11/12 -> 2", _value_quality_test(good), 2)
    same("thin data -> None",
         _value_quality_test(fund(pb=2.0, market_cap=1000.0, ebit=90.0)), None)
    # Without debt and cash, EV is unknown. The earnings yield must not be
    # invented as EBIT / market cap and turn two checks into a score.
    same("missing debt/cash leaves too few checks -> None",
         _value_quality_test(fund(pb=2.0, market_cap=1000.0, ebit=90.0, f_score=4.0)), None)

    print("Tests from one hand-worked company")
    # price 40, EPS 5, BVPS 25 -> Graham 53.03, so 40 is under it.
    f = fund(price=40.0, hi_52=45.0, eps_ttm=5.0, eps_fwd=5.0,
             book_value_per_share=25.0, current_ratio=2.0, roe=0.20, roa=0.12,
             pe=20.0, gross_margin=0.60, de_ratio=0.30, fcf=8.0, net_income=10.0,
             cfo=12.0, roic_pct=25.0, sec_margin_std=1.0, sec_sbc_ocf=5.0,
             eps_growth=0.20, rev_growth=0.10, dividend_yield=2.0,
             momentum_12_1=0.20, accruals_ratio=0.00, beneish_m=-2.5)
    ctx = dict(pe_val=f.pe_val(), pb_val=f.pb_val(), eps=5.0, bvps=25.0, ni=10.0,
               fcf_conv=1.2, profitable=True, nd_ebitda=np.nan, moat_count=0)
    ctx["moat_count"] = _moat_count(f, ctx)
    tests = _common_tests(f, ctx)
    # Graham: 40 <= 53.03 and current ratio 2.0 -> full.
    same("Ben Graham", tests["Ben Graham"], 2)
    # Price 11.1% under the 52-week high and EPS growth 20% -> full.
    same("CAN SLIM", tests["CAN SLIM"], 2)
    # ROIC 25% - 9.5% = 15.5 points -> full.
    same("ROIC Spread", tests["ROIC Spread"], 2)
    # CFO 12 / net income 10 = 1.2 -> full.
    same("Cash Conv", tests["Cash Conv"], 2)
    same("Accruals at 0", tests["Accruals"], 2)
    same("Beneish -2.5", tests["Beneish"], 2)
    same("Momentum 20%", tests["Momentum"], 2)
    same("Margin std 1 point", tests["Margin Stab"], 2)
    same("SBC 5% of CFO", tests["Low SBC"], 2)
    # roe 20% / sector 20% = 1.00, so moat is partial, not full.
    same("Buffett Moat partial", tests["Buffett Moat"], 1)
    # pe 20 / sector 28 = 0.71 with roe ratio 1.00: price ok, returns not.
    same("Quant Factor fail", tests["Quant Factor"], 0)
    # PEG = 20 / 20 = 1.0, growth 20%, cheap against sector -> full.
    same("GARP", tests["GARP"], 2)
    same("Low Disrupt", tests["Low Disrupt"], 2)

    print("Accounting tiers, one step either side")
    for value, want in ((0.0, 2), (0.05, 1), (0.06, 0)):
        t = _common_tests(fund(accruals_ratio=value, pe=20.0, hi_52=45.0),
                          dict(pe_val=20.0, pb_val=np.nan, eps=np.nan, bvps=np.nan,
                               ni=1.0, fcf_conv=np.nan, profitable=False,
                               nd_ebitda=np.nan, moat_count=0))
        same(f"accruals {value}", t["Accruals"], want)
    for value, want in ((0.15, 2), (0.0, 1), (-0.01, 0)):
        t = _common_tests(fund(momentum_12_1=value),
                          dict(pe_val=np.nan, pb_val=np.nan, eps=np.nan, bvps=np.nan,
                               ni=1.0, fcf_conv=np.nan, profitable=False,
                               nd_ebitda=np.nan, moat_count=0))
        same(f"momentum {value}", t["Momentum"], want)
    for value, want in ((-2.22, 2), (-1.78, 1), (-1.0, 0)):
        t = _common_tests(fund(beneish_m=value),
                          dict(pe_val=np.nan, pb_val=np.nan, eps=np.nan, bvps=np.nan,
                               ni=1.0, fcf_conv=np.nan, profitable=False,
                               nd_ebitda=np.nan, moat_count=0))
        same(f"beneish {value}", t["Beneish"], want)

    print("Growth inputs use the 3-year revenue CAGR as the fallback")
    growth_only = _fv_growth_inputs(fund(rev_cagr_3y=0.10, rev_growth=0.50))
    same("3Y revenue is shown", growth_only["3Y revenue (SEC filings)"], 0.10)
    same("3Y revenue is the fallback, not one-year growth", growth_only["Used in DCF"], 0.10)

    print("Fair-value label names only the methods that ran")
    only_eps = fund(price=40.0, eps_ttm=2.0, eps_fwd=2.0, shares_out=10.0,
                    fcf=np.nan, analyst_target=np.nan, sector="Technology")
    fv = fair_value_methods(only_eps)
    # Sector P/E 28 x EPS 2 = 56; earnings power 2 / 9.5% = 21.05; middle = 38.53.
    same("median of sector P/E and earnings power", fv["median"], (56.0 + 2.0 / 0.095) / 2, 1e-6)
    same("label without DCF", fv["label"],
         "Median of sector P/E and earnings power")
    full_methods = fair_value_methods(
        fund(price=40.0, eps_ttm=2.0, eps_fwd=2.0, shares_out=10.0, fcf=30.0,
             roe=0.10, payout_ratio=0.50, analyst_target=45.0, sector="Technology"))
    same("label with every method keeps the old words", full_methods["label"],
         "Median of DCF, sector P/E, earnings power and analyst target")
    same("four methods used", float(full_methods["count"]), 4.0)
    # A method whose value is missing did not enter the median. The table must
    # not tell the reader that it did.
    nan_row = next(r for r in fv["rows"] if r["Method"].startswith("Discounted"))
    same("missing DCF row says not available", nan_row["In median"], "No (not available)")
    same("only positive methods count in the median", float(fv["count"]), 2.0)

    print("Financial fair value with no EPS or book value")
    # Missing EPS is unknown, not the current price. With only an analyst target,
    # the fair value is the target, not a blend with today's price.
    bank_missing = compute_pe_pb_fair_value(40.0, np.nan, np.nan, np.nan, np.nan,
                                            "Banking & Custody", 30.0)
    same("no EPS/ROE -> P/E model unknown", np.isnan(bank_missing["pe_fair"]), True)
    same("no EPS/ROE -> fair value is the target", bank_missing["fair_val"], 30.0)
    bank_only = compute_pe_pb_fair_value(40.0, np.nan, np.nan, np.nan, np.nan,
                                         "Banking & Custody", 0.0)
    same("no inputs -> no fair value", np.isnan(bank_only["fair_val"]), True)

    print("Bank fair value, worked by hand")
    # EPS 2, book 20, ROE 12%, no growth, Banking & Custody row:
    # target P/E = 11.5 + 0 - 0.84 = 10.66 -> P/E value 21.32;
    # justified P/B = 1 + (12% - 9.5%) x 10.5 = 1.2625 -> P/B value 25.25;
    # no analyst target, so the two models weigh 0.40 and 0.40 -> 23.285.
    bank = compute_pe_pb_fair_value(40.0, 2.0, 20.0, 0.12, 0.0,
                                    "Banking & Custody", 0.0)
    same("target P/E", bank["target_pe"], 10.66, 1e-9)
    same("P/E value", bank["pe_fair"], 21.32, 1e-9)
    same("justified P/B", bank["justified_pb"], 1.26, 1e-9)
    same("P/B value", bank["pb_fair"], 25.25, 1e-9)
    same("fair value", bank["fair_val"], 23.285, 0.01)

    print("Financial EPS and normalised ROE")
    fe = _financial_eps(fund(price=40.0, eps_ttm=5.0, eps_fwd=5.0,
                             book_value_per_share=25.0, roe=0.30))
    same("EPS 5 trailing and 5 forward stays 5", fe[0], 5.0, 1e-9)
    # 5 / 25 = 20% ROE; 22% is the ceiling here, below the reported 30%.
    same("normalised ROE is capped by EPS / book", fe[2], 0.22, 1e-9)
    same("no EPS anywhere stays unknown",
         _financial_eps(fund(price=40.0, eps_ttm=np.nan, eps_fwd=np.nan,
                             book_value_per_share=np.nan, pe=np.nan))[0],
         float("nan"))

    print("Bank branch: weights and Beneish")
    fin = _score_financial(fund(is_financial=True, price=40.0, eps_ttm=5.0, eps_fwd=5.0,
                                book_value_per_share=25.0, roe=0.15, cfo=12.0,
                                net_income=10.0, de_ratio=0.5,
                                fin_subsector="Banking & Custody"))
    same("Beneish is not applicable", fin["tests"]["Beneish"], None)
    same("bank weights sum to 1", sum(fin["weights"].values()), 1.0, 1e-9)
    same("Beneish carries no weight for a bank", "Beneish" in fin["weights"], False)
    # ROE 15% - 9.5% = 5.5 points -> partial.
    same("bank ROIC spread uses ROE", fin["tests"]["ROIC Spread"], 1)

    print("Score assembly: all 16 tests at 2 -> 100.0")
    saved = _score_nonfinancial
    try:
        _score_nonfinancial_ = saved

        def fake(f2, sector_pe=None):
            return dict(tests={k: 2 for k in TEST_NAMES}, gates=[], fair_val=100.0,
                        roic_spread=15.0, fcf_conv=1.2, moat_count=4, is_core=True,
                        mos=0.78, val_model="test", weights={k: w for k, w in WEIGHTS.items()},
                        fv={"rows": [], "growth": {}, "label": "test"},
                        no_val_basis=False, eps_used=1.0, norm_roe=0.2)
        globals()["_score_nonfinancial"] = fake
        r = score_stock(fund(price=50.0, hi_52=100.0, eps_ttm=1.0, eps_fwd=1.0))
        same("composite", r.composite, 100.0, 1e-9)
        same("coverage", r.evidence_coverage, 1.0, 1e-9)
        same("safe buy = 78% of fair value", r.safe_buy, 78.0, 1e-9)
        same("status", r.status, "IN BUY ZONE")

        def fake_part(f2, sector_pe=None):
            d = fake(f2, sector_pe)
            d["tests"] = {k: (None if k in ("Beneish", "Low SBC", "Margin Stab") else 2)
                          for k in TEST_NAMES}
            return d
        globals()["_score_nonfinancial"] = fake_part
        r = score_stock(fund(price=50.0, hi_52=100.0, eps_ttm=1.0, eps_fwd=1.0))
        missing = sum(WEIGHTS[k] for k in ("Beneish", "Low SBC", "Margin Stab"))
        same("coverage with three missing", r.evidence_coverage, 1.0 - missing, 1e-9)
        same("haircut is 30% of the gap", r.evidence_adjustment, 1.0 - 0.30 * missing, 1e-9)
        same("composite after haircut", r.composite,
             round(100.0 * (1.0 - 0.30 * missing), 1), 1e-9)

        def fake_gate(f2, sector_pe=None):
            d = fake(f2, sector_pe)
            d["gates"] = ["Z<1.8"]
            return d
        globals()["_score_nonfinancial"] = fake_gate
        r = score_stock(fund(price=50.0, hi_52=100.0, eps_ttm=1.0, eps_fwd=1.0))
        same("a gate multiplies by 0.70", r.composite, 70.0, 1e-9)

        # Missing 52-week data must never create a buy-zone label.
        globals()["_score_nonfinancial"] = fake
        r = score_stock(fund(price=50.0, hi_52=np.nan, eps_ttm=1.0, eps_fwd=1.0))
        same("missing 52W data is not a buy zone", r.status.startswith("IN BUY ZONE"), False)
        same("missing 52W data status", r.status, "No Buy Zone (no 52W data)")
        r = score_stock(fund(price=50.0, hi_52=100.0))
        same("missing EPS is not a buy zone", r.status.startswith("IN BUY ZONE"), False)
        same("missing EPS status", r.status, "No Buy Zone (no positive EPS)")
    finally:
        globals()["_score_nonfinancial"] = saved

    saved_fin = _score_financial
    try:
        def fake_fin(f2, sector_pe=None):
            return dict(tests={k: (None if k == "Beneish" else 2) for k in TEST_NAMES},
                        gates=[], fair_val=100.0, roic_spread=15.0, fcf_conv=1.2,
                        moat_count=4, is_core=True, mos=0.85, val_model="test",
                        weights={k: w / sum(WEIGHTS[x] for x in TEST_NAMES if x != "Beneish")
                                 for k, w in WEIGHTS.items() if k != "Beneish"},
                        fv={"rows": [], "growth": {}, "label": "test"},
                        no_val_basis=False, eps_used=_num(f2.eps_ttm), norm_roe=0.2)
        globals()["_score_financial"] = fake_fin
        r = score_stock(fund(price=50.0, hi_52=np.nan, is_financial=True,
                             eps_ttm=1.0, eps_fwd=1.0, eps_growth=np.nan))
        same("bank with no 52W data and no growth is not a buy zone",
             r.status.startswith("IN BUY ZONE"), False)
        same("bank with no 52W data status", r.status, "No Buy Zone (no 52W data)")
        r = score_stock(fund(price=50.0, hi_52=100.0, is_financial=True))
        same("bank with no EPS is not a buy zone", r.status.startswith("IN BUY ZONE"), False)
        same("bank with no EPS status", r.status, "No Buy Zone (no positive EPS)")
    finally:
        globals()["_score_financial"] = saved_fin

    print("Unknown size class uses the tighter margin of safety")
    same("nonfinancial unknown cap MOS", _score_nonfinancial(
        fund(cap_tier="Unknown", price=40.0, eps_ttm=2.0, eps_fwd=2.0,
             book_value_per_share=10.0, f_score=5.0))["mos"], 0.75)
    same("financial unknown cap MOS", _score_financial(
        fund(cap_tier="Unknown", is_financial=True, price=40.0, eps_ttm=2.0,
             eps_fwd=2.0, book_value_per_share=10.0, roe=0.12))["mos"], FINANCIAL_SMALL_MOS)

    print("Graham P/B bands: 1.5 is a full pass and 3.0 is a half")
    same("P/B 1.5 -> 2", pb_points(1.5), 2)
    same("P/B 1.4 -> 2", pb_points(1.4), 2)
    same("P/B 3.0 -> 1", pb_points(3.0), 1)
    same("P/B 3.1 -> 0", pb_points(3.1), 0)
    same("P/B 0 has no band", pb_points(0.0) is None, True)
    # A negative book value is a real reading: 0 points, not a missing row.
    same("P/B -1 -> 0", pb_points(-1.0), 0)
    same("P/B missing -> None", pb_points(None) is None, True)
    print("Earnings yield bands: EV/EBIT 12.5 is a full pass and 20 is a half")
    same("EV/EBIT 12.5 -> 2", ey_points(12.5), 2)
    same("EV/EBIT 20 -> 1", ey_points(20.0), 1)
    same("EV/EBIT 20.1 -> 0", ey_points(20.1), 0)
    same("a negative EV/EBIT has no band", ey_points(-4.0) is None, True)

    print("A bad price is refused, not scored")
    try:
        score_stock(fund(price=0.0))
        same("price 0 raises", "no error", "ValueError")
    except ValueError:
        same("price 0 raises", "ValueError", "ValueError")

    print("\nscoring_check:", "PASS" if not fails else f"FAIL ({len(fails)}): {', '.join(fails)}")
    return 0 if not fails else 1


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        sys.exit(_check())
    print("scoring version:", SCORING_VERSION)
    print("tests:", len(TEST_NAMES))
    print("weights sum:", round(sum(WEIGHTS.values()), 3))
