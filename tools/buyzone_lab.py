#!/usr/bin/env python3
"""Research-only layered buy-zone lab.

This tool combines the separate ideas from round-three research into ONE
readable check. It is not used by the app and changes no frozen score, rank,
status, buy-zone rule, alert or `reports/decisions.md`.

Layers:
1. Anchor: frozen Safe Buy / Stop and 52W High are required.
2. Limit: lower of the frozen safe buy, 85% of the 52W high, and the analyst
   target times the frozen margin of safety (when present). It never raises
   the frozen safe buy.
3. When: price must be above the 200-day average.
4. What: earnings yield >= 8%, ROE > 0 and F-Score >= 5 (missing fails closed).
5. How much: inverse-volatility relative weight among passed names, capped at
   10% per name (the rest stays cash). This is a risk control, not a return
   booster.
6. Market note: snapshot breadth and median distance from 52W high. This is a
   note only and never changes the reading.

The tool returns NO SAFE BUY or WAIT when a layer fails. A PASS is research
only and is not a proven edge or investment advice.

    python tools/buyzone_lab.py --check
    python tools/buyzone_lab.py --run
    python tools/buyzone_lab.py --run --out reports/buyzone_research/lab_readings.csv
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
OUT = ROOT / "reports" / "buyzone_research" / "lab_readings.csv"
EXAMPLES = ("BBY", "HRB", "PRDO", "SAIC", "BRC", "UNH", "EVR", "MLI")
MAX_WEIGHT = 0.10
REQUIRED_EY = 8.0
REQUIRED_FSCORE = 5.0


def num(value: Any) -> float:
    if isinstance(value, bool):
        return float(value)
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if math.isfinite(out) else float("nan")


def text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and not math.isfinite(value):
        return ""
    out = str(value).strip()
    return "" if out.lower() in ("nan", "none", "nat", "<na>") else out


def _clean_number(value: Any) -> float:
    return num(value)


def research_limit(row: Any) -> tuple[float, str]:
    """Return (cap, blocking_reason). cap is NaN on missing data."""
    frozen = num(row.get("Safe Buy / Stop"))
    price = num(row.get("Price"))
    high = num(row.get("52W High"))
    if not (math.isfinite(frozen) and frozen > 0
            and math.isfinite(price) and price > 0
            and math.isfinite(high) and high > 0):
        return float("nan"), "missing price data"
    caps = [frozen, 0.85 * high]
    labels = ["above frozen safe", "near 52W high"]
    fair = num(row.get("Fair Value"))
    target = num(row.get("Analyst Target"))
    if (math.isfinite(target) and target > 0
            and math.isfinite(fair) and fair > 0 and frozen > 0):
        cap_target = target * (frozen / fair)
        if cap_target > 0:
            caps.append(cap_target)
            labels.append("above analyst-target safe")
    limit = min(caps)
    if price > limit + 1e-9:
        for cap, label in zip(caps, labels):
            if price > cap + 1e-9:
                return float("nan"), label
        return float("nan"), "above strict limit"
    return float(limit), ""


def evaluate_row(row: Any) -> dict:
    """Evaluate one row without mutating it."""
    price = num(row.get("Price"))
    high = num(row.get("52W High"))
    frozen = num(row.get("Safe Buy / Stop"))
    dma = num(row.get("200-DMA"))
    mom = num(row.get("12-1M Mom %"))
    pe = num(row.get("P/E"))
    roe = num(row.get("ROE %"))
    fscore = num(row.get("F-Score (0-9)"))
    vol = num(row.get("3Y Vol %"))
    ey = 100.0 / pe if math.isfinite(pe) and pe > 0 else float("nan")
    off_high = (1.0 - price / high) * 100.0 if (price > 0 and high > 0) else float("nan")

    limit, block = research_limit(row)
    if not math.isfinite(limit):
        reading = "NO SAFE BUY - " + block if block != "missing price data" else "NO CHECK - missing price data"
        details = block
        limit_shown = float("nan")
    elif not (math.isfinite(dma) and dma > 0 and math.isfinite(mom)):
        reading = "WAIT - trend data missing"
        details = "need 200-DMA and 12-1 momentum"
        limit_shown = float("nan")
    elif price <= dma + 1e-9:
        reading = "WAIT - below 200-DMA"
        details = f"price ${price:,.2f} is below 200-DMA ${dma:,.2f}"
        limit_shown = float("nan")
    elif not (math.isfinite(pe) and pe > 0):
        reading = "WAIT - no P/E"
        details = "positive P/E is missing"
        limit_shown = float("nan")
    elif not (math.isfinite(ey) and ey >= REQUIRED_EY):
        reading = "WAIT - earnings yield below 8%"
        details = f"earnings yield {ey:.2f}%" if math.isfinite(ey) else "earnings yield missing"
        limit_shown = float("nan")
    elif not (math.isfinite(roe) and roe > 0):
        reading = "WAIT - ROE not positive"
        details = "ROE is missing or not positive"
        limit_shown = float("nan")
    elif not (math.isfinite(fscore) and fscore >= REQUIRED_FSCORE):
        reading = "WAIT - F-Score below 5"
        details = f"F-Score {fscore:.1f}" if math.isfinite(fscore) else "F-Score missing"
        limit_shown = float("nan")
    else:
        reading = "PASS (research)"
        details = f"limit ${limit:,.2f}; price ${price:,.2f}; earnings yield {ey:.2f}%"
        limit_shown = float(limit)

    return {
        "Ticker": text(row.get("Ticker")),
        "Company": text(row.get("Company")),
        "Status": text(row.get("Status")),
        "Price": price if math.isfinite(price) else float("nan"),
        "Frozen safe": frozen if math.isfinite(frozen) else float("nan"),
        "Research limit": limit_shown,
        "Off high %": off_high if math.isfinite(off_high) else float("nan"),
        "Above 200-DMA": bool(math.isfinite(dma) and dma > 0 and price > dma),
        "12-1 Mom %": mom if math.isfinite(mom) else float("nan"),
        "P/E": pe if math.isfinite(pe) else float("nan"),
        "Earnings yield %": ey if math.isfinite(ey) else float("nan"),
        "ROE %": roe if math.isfinite(roe) else float("nan"),
        "F-Score": fscore if math.isfinite(fscore) else float("nan"),
        "3Y Vol %": vol if math.isfinite(vol) else float("nan"),
        "Timing check": "above 200-DMA" if (math.isfinite(dma) and math.isfinite(price) and price > dma) else "below 200-DMA or missing",
        "Value/quality check": (
            "PASS" if (math.isfinite(ey) and ey >= REQUIRED_EY
                       and math.isfinite(roe) and roe > 0
                       and math.isfinite(fscore) and fscore >= REQUIRED_FSCORE)
            else "FAIL or missing"
        ),
        "Reading": reading,
        "Size weight %": float("nan"),
        "Details": details,
    }


def inverse_vol_weights(vols: list[float], cap: float = MAX_WEIGHT) -> list[float]:
    """Inverse-vol weights, normalised, then water-filled to the cap."""
    n = len(vols)
    if n == 0:
        return []
    inv = [1.0 / v if (math.isfinite(v) and v > 0) else float("nan") for v in vols]
    if any(not math.isfinite(x) for x in inv):
        return [float("nan")] * n
    total = sum(inv)
    if total <= 0:
        return [float("nan")] * n
    weights = [0.0] * n
    capped: set[int] = set()
    while True:
        free = [i for i in range(n) if i not in capped]
        if not free:
            break
        remaining = 1.0 - cap * len(capped)
        if remaining <= 0:
            break
        base = sum(inv[i] for i in free)
        if base <= 0:
            return [float("nan")] * n
        proposed = {i: remaining * inv[i] / base for i in free}
        over = [i for i, w in proposed.items() if w > cap + 1e-12]
        if not over:
            for i, w in proposed.items():
                weights[i] = w
            break
        for i in over:
            capped.add(i)
            weights[i] = cap
    return weights


def apply_weights(rows: list[dict]) -> None:
    passed = [i for i, r in enumerate(rows) if r["Reading"] == "PASS (research)"]
    if not passed:
        return
    vols = [num(rows[i].get("3Y Vol %")) for i in passed]
    weights = inverse_vol_weights(vols)
    for i, w in zip(passed, weights):
        rows[i]["Size weight %"] = float(w * 100.0)


def market_note(frame) -> tuple[float, float, str]:
    """Snapshot breadth and median off-high; a note only."""
    price = num_series(frame.get("Price"))
    dma = num_series(frame.get("200-DMA"))
    high = num_series(frame.get("52W High"))
    ok = price.notna() & (price > 0) & dma.notna() & (dma > 0)
    breadth = float((price[ok] > dma[ok]).mean() * 100.0) if ok.any() else float("nan")
    off = (1.0 - price / high).where((price > 0) & high.notna() & (high > 0))
    median_off = float(off.median() * 100.0) if off.notna().any() else float("nan")
    if not math.isfinite(breadth):
        note = "Market breadth missing."
    elif breadth < 40.0:
        note = f"Weak breadth ({breadth:.1f}% above 200-DMA): caution note only, not a block."
    elif breadth >= 60.0:
        note = f"Broad uptrend ({breadth:.1f}% above 200-DMA): normal market note."
    else:
        note = f"Mixed breadth ({breadth:.1f}% above 200-DMA): caution note only."
    return breadth, median_off, note


def num_series(series):
    import pandas as pd
    return pd.to_numeric(series, errors="coerce").replace([float("inf"), float("-inf")], float("nan"))


def _baseline_row() -> dict:
    return {
        "Ticker": "TEST",
        "Company": "Test Co",
        "Status": "IN BUY ZONE",
        "Price": 70.0,
        "Safe Buy / Stop": 80.0,
        "Fair Value": 100.0,
        "Analyst Target": 110.0,
        "52W High": 100.0,
        "200-DMA": 60.0,
        "12-1M Mom %": 10.0,
        "P/E": 12.5,
        "ROE %": 10.0,
        "F-Score (0-9)": 6.0,
        "3Y Vol %": 25.0,
    }


def self_check() -> bool:
    row = _baseline_row()
    res = evaluate_row(row)
    assert res["Reading"] == "PASS (research)", res
    assert abs(res["Research limit"] - 80.0) < 1e-9, res
    assert abs(res["Earnings yield %"] - 8.0) < 1e-9

    # A target cap below the frozen safe buy blocks a near-high name.
    bby = dict(row, Price=92.65, **{"Safe Buy / Stop": 95.10, "Fair Value": 121.92,
                                   "Analyst Target": 99.9524, "52W High": 107.54,
                                   "200-DMA": 80.01, "P/E": 13.2, "ROE %": 50.5,
                                   "F-Score (0-9)": 7.0})
    bby_res = evaluate_row(bby)
    assert bby_res["Reading"] == "NO SAFE BUY - near 52W high", bby_res
    assert not math.isfinite(bby_res["Research limit"]), bby_res

    hrb = dict(row, Price=48.21, **{"Safe Buy / Stop": 71.42, "Fair Value": 91.56,
                                   "Analyst Target": 54.6667, "52W High": 58.67,
                                   "200-DMA": 41.25, "P/E": 8.8, "ROE %": 687.9,
                                   "F-Score (0-9)": 7.0})
    hrb_res = evaluate_row(hrb)
    assert hrb_res["Reading"] == "NO SAFE BUY - above analyst-target safe", hrb_res

    wait_dma = dict(row, Price=55.0, **{"Safe Buy / Stop": 80.0, "52W High": 100.0,
                                        "200-DMA": 60.0})
    assert evaluate_row(wait_dma)["Reading"] == "WAIT - below 200-DMA"

    low_ey = dict(row, **{"P/E": 20.0})
    assert evaluate_row(low_ey)["Reading"] == "WAIT - earnings yield below 8%"

    neg_roe = dict(row, **{"ROE %": -1.0})
    assert evaluate_row(neg_roe)["Reading"] == "WAIT - ROE not positive"

    low_f = dict(row, **{"F-Score (0-9)": 4.0})
    assert evaluate_row(low_f)["Reading"] == "WAIT - F-Score below 5"

    missing = dict(row, **{"52W High": float("nan")})
    assert evaluate_row(missing)["Reading"] == "NO CHECK - missing price data"

    # The limit never raises the frozen safe buy.
    huge = dict(row, **{"Fair Value": 100.0, "Analyst Target": 1000.0,
                        "52W High": 1000.0, "Price": 70.0})
    assert abs(evaluate_row(huge)["Research limit"] - 80.0) < 1e-9

    # Inverse-vol weights: 20% and 40% vol -> 10% cap each, rest cash.
    weights = inverse_vol_weights([20.0, 40.0])
    assert abs(weights[0] - 0.10) < 1e-9 and abs(weights[1] - 0.10) < 1e-9, weights
    many = inverse_vol_weights([20.0] * 5 + [40.0] * 5)
    assert abs(sum(many) - 1.0) < 1e-9 and max(many) <= 0.10 + 1e-9, many

    before = dict(row)
    evaluate_row(row)
    assert row == before
    print("buyzone_lab: all offline cases pass")
    return True


def run(out_path: Path) -> int:
    import pandas as pd
    frame = pd.read_csv(SCAN, low_memory=False, keep_default_na=False, na_values=[""])
    breadth, median_off, note = market_note(frame)
    chosen = frame[(frame["Status"] == "IN BUY ZONE")
                   | (frame["Ticker"].astype(str).str.upper().isin(EXAMPLES))].copy()
    rows = [evaluate_row(r._asdict() if hasattr(r, "_asdict") else r)
            for r in chosen.to_dict("records")]
    apply_weights(rows)
    result = pd.DataFrame(rows)
    if not result.empty:
        result = result.sort_values(by="Ticker").reset_index(drop=True)
    result["Market breadth above 200-DMA %"] = breadth
    result["Market median off high %"] = median_off
    result["Market note"] = note
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(out_path, index=False)
    counts = result["Reading"].value_counts()
    print(f"rows={len(result)}")
    print(f"market breadth={breadth:.1f}% above 200-DMA; median off high={median_off:.1f}%")
    print(note)
    print(counts.to_string())
    passes = result[result["Reading"] == "PASS (research)"]
    if len(passes):
        print("\nResearch PASS names:")
        print(passes[["Ticker", "Price", "Research limit", "Size weight %", "Details"]].to_string(index=False))
    else:
        print("\nNo research PASS names. NO SAFE BUY / WAIT is a normal result.")
    print(f"\nWrote {out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path}")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if "--check" in args:
        return 0 if self_check() else 1
    if "--run" in args:
        out = OUT
        if "--out" in args:
            i = args.index("--out")
            if i + 1 >= len(args):
                print("Missing value for --out", file=sys.stderr)
                return 2
            out = Path(args[i + 1])
        return run(out)
    print(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
