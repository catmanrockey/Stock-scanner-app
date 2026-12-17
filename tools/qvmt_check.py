#!/usr/bin/env python3
"""Quality and solvency gate from the QVMT notes, for one company.

Checks the four Engine 1 thresholds from the saved audit fields:
  1. ROIC >= 15%
  2. Free cash flow / net income >= 0.80
  3. Net debt / EBITDA <= 2.5x (not applicable to financial companies)
  4. Average daily dollar volume >= $20 million

The app audit passes its live 20-day dollar volume into gate 4; a direct caller
without that value gets "Unknown". This is context only: it does not change the
score, bucket, buy zone, partnership board or frozen method.

    python tools/qvmt_check.py --check
"""
from __future__ import annotations

import math
import sys


def _num(value):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def _fmt_pct(v):
    return f"{v:.1f}%" if math.isfinite(v) else "N/A"


def _fmt_x(v):
    return f"{v:.2f}x" if math.isfinite(v) else "N/A"


def _row(check, value_txt, result, note=""):
    return {"Check": check, "Value": value_txt, "Result": result, "Note": note}


def _flag(value) -> bool:
    """A true/false field. Text 'false', '0' and 'no' mean False, not True."""
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


def quality_gate(fund: dict | None, dollar_volume=None) -> dict:
    """Evaluate the four QVMT quality gates for one company.

    `fund` is the app's audit fundamentals dict (or any dict with the same
    field names). A missing value is "Unknown", never a pass.
    """
    f = fund if isinstance(fund, dict) else {}
    is_fin = _flag(f.get("is_financial"))
    rows = []

    roic = _num(f.get("roic_pct"))
    if math.isfinite(roic):
        rows.append(_row("ROIC >= 15%", _fmt_pct(roic),
                         "Pass" if roic >= 15.0 else "Fail"))
    else:
        rows.append(_row("ROIC >= 15%", "N/A", "Unknown", "ROIC is not in the audit rows."))

    fcf, ni = _num(f.get("fcf")), _num(f.get("net_income"))
    if math.isfinite(fcf) and math.isfinite(ni) and ni > 0:
        conv = fcf / ni
        rows.append(_row("Free cash flow / Net income >= 0.80", f"{conv:.3f}",
                         "Pass" if conv >= 0.80 else "Fail",
                         "FCF / NI, not operating cash flow / NI."))
    elif math.isfinite(ni) and ni <= 0:
        rows.append(_row("Free cash flow / Net income >= 0.80", "N/A", "Unknown",
                         "Net income is zero or negative; the ratio has no meaning."))
    else:
        rows.append(_row("Free cash flow / Net income >= 0.80", "N/A", "Unknown",
                         "FCF or net income is missing."))

    nd = _num(f.get("net_debt_ebitda"))
    if is_fin:
        rows.append(_row("Net debt / EBITDA <= 2.5x", "N/A", "Not applicable",
                         "Financial companies: debt is funding, not leverage."))
    elif math.isfinite(nd):
        rows.append(_row("Net debt / EBITDA <= 2.5x", _fmt_x(nd),
                         "Pass" if nd <= 2.5 else "Fail"))
    else:
        rows.append(_row("Net debt / EBITDA <= 2.5x", "N/A", "Unknown",
                         "Net debt / EBITDA is missing."))

    adv = _num(dollar_volume)
    if math.isfinite(adv):
        rows.append(_row("Average daily dollar volume >= $20M",
                         f"${adv / 1e6:.1f}M", "Pass" if adv >= 20_000_000 else "Fail"))
    else:
        rows.append(_row("Average daily dollar volume >= $20M", "N/A", "Unknown",
                         "Saved prices have no volume; this gate cannot be checked."))

    evaluated = sum(1 for r in rows if r["Result"] in ("Pass", "Fail"))
    passed = sum(1 for r in rows if r["Result"] == "Pass")
    failed = sum(1 for r in rows if r["Result"] == "Fail")
    unknown = sum(1 for r in rows if r["Result"] == "Unknown")
    return {
        "rows": rows, "evaluated": evaluated, "passed": passed,
        "failed": failed, "unknown": unknown,
        "not_applicable": sum(1 for r in rows if r["Result"] == "Not applicable"),
        "all_pass": evaluated > 0 and failed == 0 and unknown == 0,
    }


def value_growth(fund: dict | None, five_year_growth_pct=None,
                 dividend_yield_pct=None) -> dict:
    """Engine 2 raw inputs for one company: earnings yield, FCF yield, PEGY.

    No percentile rank is made: a rank needs the whole universe, and the freeze
    blocks new scores on the 2010-2025 panel. The 5-year growth input is the
    caller's value (the app passes Yahoo's LTG estimate as a proxy).
    """
    f = fund if isinstance(fund, dict) else {}
    mc, ebit, fcf = _num(f.get("market_cap")), _num(f.get("ebit")), _num(f.get("fcf"))
    debt, cash = _num(f.get("total_debt")), _num(f.get("total_cash"))
    pe = _num(f.get("pe"))
    div_yield = _num(f.get("dividend_yield") if dividend_yield_pct is None else dividend_yield_pct)
    growth = _num(five_year_growth_pct)
    rows = []
    ey = float("nan")
    # EV needs both debt and cash. Treating a missing one as zero invents a
    # cheaper enterprise value and a higher earnings yield.
    if (math.isfinite(mc) and math.isfinite(ebit) and math.isfinite(debt)
            and math.isfinite(cash) and mc > 0):
        ev = mc + debt - cash
        if ev > 0:
            ey = ebit / ev * 100.0
            rows.append(_row("Earnings yield = EBIT / EV", f"{ey:.2f}%", "Shown",
                             "Higher is better. No fixed cut in the notes."))
    if not math.isfinite(ey):
        rows.append(_row("Earnings yield = EBIT / EV", "N/A", "Unknown",
                         "EBIT, market cap, debt or cash is missing."))
    fcfy = (fcf / mc * 100.0) if (math.isfinite(fcf) and math.isfinite(mc) and mc > 0) else float("nan")
    if math.isfinite(fcfy):
        rows.append(_row("FCF yield = FCF / market cap", f"{fcfy:.2f}%", "Shown",
                         "Higher is better. Not FCF / EV."))
    else:
        rows.append(_row("FCF yield = FCF / market cap", "N/A", "Unknown",
                         "FCF or market cap is missing."))
    pegy = float("nan")
    if math.isfinite(pe) and pe > 0 and math.isfinite(growth) and math.isfinite(div_yield):
        denom = growth + div_yield
        if denom > 0:
            pegy = pe / denom
            rows.append(_row("PEGY = P/E / (5Y growth + dividend yield)", f"{pegy:.2f}",
                             "Pass" if pegy < 1.2 else "Fail",
                             "Lower is better; target < 1.2. Growth is the Yahoo LTG proxy."))
    if not math.isfinite(pegy):
        rows.append(_row("PEGY = P/E / (5Y growth + dividend yield)", "N/A", "Unknown",
                         "P/E, 5Y growth or dividend yield is missing."))
    return {"rows": rows, "metrics": {"earnings_yield_pct": ey, "fcf_yield_pct": fcfy,
                                       "pegy": pegy, "five_year_growth_pct": growth,
                                       "dividend_yield_pct": div_yield},
            "error": ""}


def self_check() -> bool:
    good = {"roic_pct": 20.0, "fcf": 120.0, "net_income": 100.0,
            "net_debt_ebitda": 1.5, "is_financial": False}
    g = quality_gate(good)
    assert g["evaluated"] == 3 and g["passed"] == 3 and g["failed"] == 0
    assert g["unknown"] == 1 and not g["all_pass"]
    assert [r["Result"] for r in g["rows"]] == ["Pass", "Pass", "Pass", "Unknown"]

    bad = {"roic_pct": 10.0, "fcf": 50.0, "net_income": 100.0,
           "net_debt_ebitda": 3.0, "is_financial": False}
    b = quality_gate(bad)
    assert b["failed"] == 3 and b["passed"] == 0
    assert [r["Result"] for r in b["rows"]][:3] == ["Fail", "Fail", "Fail"]

    bank = {"roic_pct": 18.0, "fcf": 90.0, "net_income": 100.0,
            "net_debt_ebitda": float("nan"), "is_financial": True}
    bk = quality_gate(bank)
    assert bk["passed"] == 2 and bk["not_applicable"] == 1 and bk["unknown"] == 1
    # Text "False" is not a financial company; the leverage gate still runs.
    text_false = quality_gate({**good, "is_financial": "False"})
    assert text_false["rows"][2]["Result"] == "Pass" and text_false["not_applicable"] == 0
    text_true = quality_gate({**good, "is_financial": "True"})
    assert text_true["rows"][2]["Result"] == "Not applicable"

    loss = {"roic_pct": 20.0, "fcf": -10.0, "net_income": -5.0,
            "net_debt_ebitda": 1.0, "is_financial": False}
    ls = quality_gate(loss)
    assert ls["rows"][1]["Result"] == "Unknown"

    adv = quality_gate(good, dollar_volume=25_000_000)
    assert adv["all_pass"] and adv["rows"][3]["Result"] == "Pass"
    low_adv = quality_gate(good, dollar_volume=5_000_000)
    assert low_adv["rows"][3]["Result"] == "Fail"
    empty = quality_gate(None)
    assert empty["passed"] == 0 and empty["unknown"] == 4

    vg_fund = {"market_cap": 1000.0, "total_debt": 100.0, "total_cash": 50.0,
               "ebit": 120.0, "fcf": 80.0, "pe": 20.0}
    vg = value_growth(vg_fund, five_year_growth_pct=10.0, dividend_yield_pct=2.0)
    m = vg["metrics"]
    assert abs(m["earnings_yield_pct"] - 120.0 / 1050.0 * 100.0) < 1e-9
    assert abs(m["fcf_yield_pct"] - 8.0) < 1e-9
    assert abs(m["pegy"] - 20.0 / 12.0) < 1e-9
    assert vg["rows"][2]["Result"] == "Fail"
    vg2 = value_growth(vg_fund, five_year_growth_pct=8.0, dividend_yield_pct=3.0)
    assert abs(vg2["metrics"]["pegy"] - 20.0 / 11.0) < 1e-9
    assert vg2["rows"][2]["Result"] == "Fail"
    vg3 = value_growth(vg_fund, five_year_growth_pct=18.0, dividend_yield_pct=2.0)
    assert vg3["rows"][2]["Result"] == "Pass"
    vg_missing = value_growth(vg_fund)
    assert vg_missing["rows"][2]["Result"] == "Unknown"
    vg_zero = value_growth(vg_fund, five_year_growth_pct=0.0, dividend_yield_pct=0.0)
    assert vg_zero["rows"][2]["Result"] == "Unknown"
    # Missing debt or cash leaves EV unknown; do not treat it as zero.
    vg_no_debt = value_growth({**vg_fund, "total_debt": float("nan")},
                              five_year_growth_pct=10.0, dividend_yield_pct=2.0)
    assert vg_no_debt["rows"][0]["Result"] == "Unknown"
    assert not math.isfinite(vg_no_debt["metrics"]["earnings_yield_pct"])
    vg_no_cash = value_growth({**vg_fund, "total_cash": None},
                              five_year_growth_pct=10.0, dividend_yield_pct=2.0)
    assert vg_no_cash["rows"][0]["Result"] == "Unknown"
    print("qvmt_check: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
