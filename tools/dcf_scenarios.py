#!/usr/bin/env python3
"""Bull, base and bear DCF values and a discount-rate/growth sensitivity grid.

These are reader scenarios only. They never feed the score, the buy zone, an
alert or the frozen forward record.

Usage:
    python3 tools/dcf_scenarios.py --check
"""
from __future__ import annotations

import math

import pandas as pd

SCENARIO_COLUMNS = [
    "Scenario", "Growth years 1-5", "Discount rate", "Growth after year 5",
    "Value per share",
]


def value_per_share(fcf_ps: float, growth: float, discount: float,
                    terminal: float) -> float:
    """Present value of free cash flow per share over 5 years plus a perpetuity.

    Rates are decimals (0.06 = 6%). Returns NaN when the inputs cannot give a
    finite value, for example a discount rate at or below terminal growth.
    """
    try:
        fcf_ps = float(fcf_ps)
        growth = float(growth)
        discount = float(discount)
        terminal = float(terminal)
    except (TypeError, ValueError):
        return float("nan")
    if not all(math.isfinite(x) for x in (fcf_ps, growth, discount, terminal)):
        return float("nan")
    if discount <= terminal + 0.005:
        return float("nan")
    pv = 0.0
    cf = fcf_ps
    for yr in range(1, 6):
        cf *= 1.0 + growth
        pv += cf / (1.0 + discount) ** yr
    pv += (cf * (1.0 + terminal) / (discount - terminal)) / (1.0 + discount) ** 5
    return pv


def scenarios(fcf_ps: float, growth: float = 0.06, discount: float = 0.095,
              terminal: float = 0.025) -> pd.DataFrame:
    """Three fixed scenarios around the reader's base case."""
    growth = float(growth)
    discount = float(discount)
    terminal = float(terminal)
    cases = [
        ("Bull", growth + 0.02, discount - 0.01, max(0.0, terminal + 0.005)),
        ("Base", growth, discount, terminal),
        ("Bear", growth - 0.02, discount + 0.01, max(0.0, terminal - 0.005)),
    ]
    rows = []
    for name, g, r, t in cases:
        rows.append({
            "Scenario": name,
            "Growth years 1-5": round(g * 100.0, 2),
            "Discount rate": round(r * 100.0, 2),
            "Growth after year 5": round(t * 100.0, 2),
            "Value per share": round(value_per_share(fcf_ps, g, r, t), 2),
        })
    return pd.DataFrame(rows, columns=SCENARIO_COLUMNS)


def sensitivity(fcf_ps: float, growth: float = 0.06, terminal: float = 0.025,
                discounts: tuple[float, ...] = (0.075, 0.085, 0.095, 0.105, 0.115),
                growth_shifts: tuple[float, ...] = (-0.02, 0.0, 0.02)) -> pd.DataFrame:
    """Value per share for growth rows against discount-rate columns (percent)."""
    growth = float(growth)
    terminal = float(terminal)
    rows = []
    for shift in growth_shifts:
        g = growth + shift
        row: dict = {"Growth years 1-5": round(g * 100.0, 2)}
        for r in discounts:
            v = value_per_share(fcf_ps, g, r, terminal)
            row[f"{r * 100.0:.1f}%"] = round(v, 2) if math.isfinite(v) else float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def _check() -> int:
    base = value_per_share(5.0, 0.06, 0.095, 0.025)
    assert abs(base - 84.940) < 0.05, base
    assert math.isnan(value_per_share(5.0, 0.06, 0.03, 0.025))
    assert math.isnan(value_per_share(float("nan"), 0.06, 0.095, 0.025))
    sc = scenarios(5.0, 0.06, 0.095, 0.025).set_index("Scenario")
    assert list(sc.index) == ["Bull", "Base", "Bear"]
    assert sc.at["Bull", "Value per share"] > sc.at["Base", "Value per share"] > sc.at["Bear", "Value per share"]
    assert abs(sc.at["Base", "Value per share"] - round(base, 2)) < 0.02
    # Base rates stay inside sensible bounds even at the slider edges.
    low = scenarios(5.0, -0.05, 0.16, 0.0).set_index("Scenario")
    assert low.at["Bear", "Growth after year 5"] >= 0.0
    sens = sensitivity(5.0, 0.06, 0.025)
    assert "9.5%" in sens.columns and len(sens) == 3
    mid = sens.set_index("Growth years 1-5").at[6.0, "9.5%"]
    assert abs(mid - round(base, 2)) < 0.02
    print("dcf_scenarios: PASS (value math, bull/base/bear order, sensitivity grid)")
    return 0


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        raise SystemExit(_check())
    print("Run with --check")
