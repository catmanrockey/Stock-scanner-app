#!/usr/bin/env python3
"""Quality and solvency gate from the QVMT notes, for one company.

Checks the four Engine 1 thresholds from the saved audit fields:
  1. ROIC >= 15%
  2. Free cash flow / net income >= 0.80
  3. Net debt / EBITDA <= 2.5x (not applicable to financial companies)
  4. Average daily dollar volume >= $20 million

The saved audit does not hold dollar volume, so gate 4 shows "Unknown" unless a
value is passed in. This is context only: it does not change the score, bucket,
buy zone, partnership board or frozen method.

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


def quality_gate(fund: dict | None, dollar_volume=None) -> dict:
    """Evaluate the four QVMT quality gates for one company.

    `fund` is the app's audit fundamentals dict (or any dict with the same
    field names). A missing value is "Unknown", never a pass.
    """
    f = fund if isinstance(fund, dict) else {}
    is_fin = bool(f.get("is_financial"))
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
    print("qvmt_check: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
