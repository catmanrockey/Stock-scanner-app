#!/usr/bin/env python3
"""Probe the candidate confidence-adjusted buy-zone formula on the saved scan.

Research only. This script does not change the app, the frozen scores, the
frozen buy-zone rule, or any saved panel. It reads the current whole-market
scan and saved daily prices, then prints what the candidate formula would do
to the 24 rows that are IN BUY ZONE today.

Run:
    .venv/bin/python scratch/buyzone_formula_probe.py
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import stock_changes as sc  # noqa: E402

SCAN = ROOT / "data" / "whole_market_scan.csv.gz"

# Clean-buy confidence floor. 45-64 is a low-confidence buy zone; below 45 is
# watch only. The app's quality gate already uses 50 and 65, so 65 is familiar.
CLEAN_CONFIDENCE = 70.0
LOW_CONFIDENCE = 45.0

# Base margin of safety before the uncertainty premium.
BASE_MOS = {
    ("financial", "large"): 0.15,
    ("financial", "mid"): 0.15,
    ("financial", "small"): 0.18,
    ("financial", "unknown"): 0.18,
    ("nonfinancial", "large"): 0.22,
    ("nonfinancial", "mid"): 0.22,
    ("nonfinancial", "small"): 0.25,
    ("nonfinancial", "unknown"): 0.25,
}
MAX_EXTRA_MOS = 0.18
MAX_TOTAL_MOS = 0.45


def num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return float("nan")
    return v if math.isfinite(v) else float("nan")


def method_count(label) -> int:
    """Count the methods named in the saved Valuation Model label."""
    s = str(label or "").strip()
    if not s or s.lower() == "median of no method":
        return 0
    if s.lower().startswith("median of "):
        s = s[10:]
    parts = [p.strip() for p in re.split(r",| and ", s) if p.strip()]
    return len(parts)


def cap_group(cap_tier) -> str:
    c = str(cap_tier or "").strip().lower()
    if "large" in c:
        return "large"
    if "mid" in c:
        return "mid"
    if "small" in c:
        return "small"
    return "unknown"


def is_financial(row) -> bool:
    text = f"{row.get('Sector', '')} {row.get('Industry', '')}".lower()
    return any(k in text for k in (
        "financial", "insurance", "bank", "asset management", "wealth",
        "capital market",
    ))


def confidence_score(row, ath: float, ath_proxy: bool = False) -> tuple[float, list[str]]:
    """0-100 confidence in the valuation and the buy-zone setup."""
    price = num(row.get("Price"))
    fair = num(row.get("Fair Value"))
    target = num(row.get("Analyst Target"))
    safe = num(row.get("Safe Buy / Stop"))
    quality = num(row.get("Quality Score"))
    vol = num(row.get("3Y Vol %"))
    dma = num(row.get("200-DMA"))
    mom = num(row.get("12-1M Mom %"))
    coverage = num(row.get("Evidence Coverage %"))
    val_pct = num(row.get("5Y Val Percentile"))
    short = num(row.get("Short % Float"))
    liq = num(row.get("Avg $ Vol 20D"))
    debt_eq = num(row.get("Debt / Equity"))
    fcf_ev = num(row.get("FCF/EV %"))
    roic = num(row.get("ROIC Spread %"))
    high_52 = num(row.get("52W High"))
    acc = str(row.get("Risk: Acc Flag", "") or "").strip().lower()
    interest_cov = num(row.get("Interest Cov"))
    financial = is_financial(row)

    score = 100.0
    notes: list[str] = []

    methods = method_count(row.get("Valuation Model"))
    if methods == 0:
        score -= 40
        notes.append("no valuation method")
    elif methods == 1:
        score -= 30
        notes.append("1 valuation method")
    elif methods == 2:
        score -= 15
        notes.append("2 valuation methods")
    elif methods >= 4:
        score += 5
        notes.append("4+ valuation methods")

    if target > 0 and fair > 0:
        ratio = fair / target
        if abs(ratio - 1.0) <= 0.02:
            score -= 35
            notes.append("fair value = analyst target")
        elif abs(ratio - 1.0) <= 0.10:
            score -= 10
            notes.append("fair value near analyst target")

    if ath_proxy and ath > 0:
        score -= 5
        notes.append("all-time high unavailable; 52W high proxy used")
    if ath > 0 and price > 0 and safe > 0:
        if safe > ath:
            score -= 35
            notes.append("safe buy above all-time high")
        elif price < 0.70 * ath and safe > 0.85 * ath:
            score -= 20
            notes.append("safe buy near old high in deep drawdown")
        elif high_52 > 0 and safe > high_52:
            score -= 15
            notes.append("safe buy above 52-week high")
        elif price < 0.80 * ath and safe > 0.90 * ath:
            score -= 10
            notes.append("safe buy high vs history")

    if dma > 0 and price > 0:
        if price < 0.70 * dma and mom < -20:
            score -= 20
            notes.append("falling knife")
        elif price < 0.80 * dma:
            score -= 10
            notes.append("price >20% below 200-DMA")
        elif price < dma and mom < 0:
            score -= 5
            notes.append("below 200-DMA with negative momentum")

    if vol > 45:
        score -= 15
        notes.append("3Y vol >45%")
    elif vol > 35:
        score -= 10
        notes.append("3Y vol >35%")
    elif vol > 30:
        score -= 5
        notes.append("3Y vol >30%")

    group = cap_group(row.get("Cap Tier"))
    if group == "small":
        score -= 5
        notes.append("small cap")
    elif group == "unknown":
        score -= 10
        notes.append("unknown cap")

    if coverage < 70:
        score -= 15
        notes.append("evidence coverage <70%")
    elif coverage < 85:
        score -= 5
        notes.append("evidence coverage <85%")

    if liq < 2_000_000:
        score -= 10
        notes.append("avg $ volume <$2m")
    elif liq < 5_000_000:
        score -= 5
        notes.append("avg $ volume <$5m")

    if val_pct <= 20:
        score += 5
        notes.append("cheap vs own 5Y")
    elif val_pct >= 80:
        score -= 5
        notes.append("rich vs own 5Y")

    if quality >= 80:
        score += 5
        notes.append("quality >=80")
    elif quality < 60:
        score -= 10
        notes.append("quality <60")

    if debt_eq > 10:
        score -= 30
        notes.append("debt/equity >10")
    elif debt_eq > 5:
        score -= 20
        notes.append("debt/equity >5")
    elif debt_eq > 2:
        score -= 10
        notes.append("debt/equity >2")
    if fcf_ev < 0:
        score -= 10
        notes.append("FCF/EV <0")
    if roic < 0:
        score -= 10
        notes.append("ROIC spread <0")
    if acc == "watch":
        score -= 10
        notes.append("accounting flag: watch")
    elif acc and acc not in ("clean", "pass", "ok"):
        score -= 20
        notes.append(f"accounting flag: {acc}")
    if not financial and not math.isfinite(interest_cov):
        score -= 5
        notes.append("interest coverage missing")

    if short > 30:
        score -= 10
        notes.append("short float >30%")
    elif short > 20:
        score -= 5
        notes.append("short float >20%")

    if mom < -30:
        score -= 10
        notes.append("12-1 momentum <-30%")
    elif mom > 20:
        score += 5
        notes.append("12-1 momentum >20%")

    return max(0.0, min(100.0, score)), notes


def refined_safe_buy(row, confidence: float, ath: float) -> tuple[float, float, float]:
    """Return (refined safe buy, required MOS, historical cap used)."""
    price = num(row.get("Price"))
    fair = num(row.get("Fair Value"))
    high_52 = num(row.get("52W High"))
    group = cap_group(row.get("Cap Tier"))
    kind = "financial" if is_financial(row) else "nonfinancial"
    base = BASE_MOS[(kind, group)]
    extra = (100.0 - confidence) / 100.0 * MAX_EXTRA_MOS
    required_mos = min(MAX_TOTAL_MOS, base + extra)
    safe = fair * (1.0 - required_mos) if fair > 0 else float("nan")
    cap = float("nan")
    if ath > 0 and price > 0 and safe > 0:
        if safe > ath:
            cap = 0.90 * ath
        elif price < 0.70 * ath and safe > 0.85 * ath:
            cap = 0.85 * ath
        elif high_52 > 0 and safe > high_52:
            cap = 0.95 * high_52
        if math.isfinite(cap):
            safe = min(safe, cap)
    return safe, required_mos, cap


def hard_gates(row) -> tuple[bool, list[str]]:
    """Fail-closed gates that do not depend on the confidence score."""
    reasons: list[str] = []
    price = num(row.get("Price"))
    fair = num(row.get("Fair Value"))
    safe = num(row.get("Safe Buy / Stop"))
    quality = num(row.get("Quality Score"))
    gate = str(row.get("Quality Gate", "") or "").strip().upper()
    bucket = str(row.get("Bucket", "") or "").strip()
    gates = str(row.get("Gates", "") or "").strip().upper()
    acc = str(row.get("Risk: Acc Flag", "") or "").strip().lower()
    debt_danger = str(row.get("Risk: Debt Danger", "") or "").strip().lower()
    action = str(row.get("Action", "") or "").strip()
    reason = str(row.get("Sell Reason", "") or "").strip()
    pe = num(row.get("P/E"))
    dma = num(row.get("200-DMA"))
    mom = num(row.get("12-1M Mom %"))
    liq = num(row.get("Avg $ Vol 20D"))
    fcf_ev = num(row.get("FCF/EV %"))
    roic = num(row.get("ROIC Spread %"))

    if gate != "PASS":
        reasons.append("quality gate not PASS")
    if bucket != "Core Quality":
        reasons.append("not Core Quality")
    if not (math.isfinite(quality) and quality >= 50):
        reasons.append("quality score <50")
    if not (math.isfinite(price) and price > 0):
        reasons.append("no positive price")
    if not (math.isfinite(fair) and fair > 0):
        reasons.append("no fair value")
    if not (math.isfinite(safe) and safe > 0):
        reasons.append("no safe buy")
    if gates != "PASS":
        reasons.append("risk gates not PASS")
    if acc not in ("clean", "watch", "pass", "ok"):
        reasons.append("accounting flag not clean or watch")
    if debt_danger not in ("false", "0", "no", ""):
        reasons.append("debt danger flag")
    if not (action or reason):
        reasons.append("missing risk evidence")
    if not (math.isfinite(fcf_ev)):
        reasons.append("FCF/EV missing")
    if not (math.isfinite(roic)):
        reasons.append("ROIC spread missing")
    if not (math.isfinite(pe) and pe > 0):
        reasons.append("no positive earnings")
    if not (math.isfinite(dma) and dma > 0):
        reasons.append("no 200-DMA")
    elif price < 0.70 * dma and (not math.isfinite(mom) or mom < -20):
        reasons.append("falling knife")
    if not (math.isfinite(liq) and liq >= 1_000_000):
        reasons.append("avg $ volume <$1m")
    return len(reasons) == 0, reasons


def decide(row, ath: float, ath_proxy: bool = False) -> dict:
    price = num(row.get("Price"))
    fair = num(row.get("Fair Value"))
    old_safe = num(row.get("Safe Buy / Stop"))
    conf, notes = confidence_score(row, ath, ath_proxy=ath_proxy)
    new_safe, required_mos, cap = refined_safe_buy(row, conf, ath)
    gates_ok, gate_reasons = hard_gates(row)
    if not gates_ok:
        status = "WAIT (" + "; ".join(gate_reasons[:2]) + ")"
    elif not (math.isfinite(new_safe) and new_safe > 0):
        status = "WAIT (no refined safe buy)"
    elif price > new_safe:
        status = "WAIT (above refined safe buy)"
    elif conf >= CLEAN_CONFIDENCE:
        status = "IN BUY ZONE"
    elif conf >= LOW_CONFIDENCE:
        status = "BUY ZONE - LOW CONFIDENCE"
    else:
        status = "WATCH (valuation confidence)"
    return {
        "Ticker": str(row.get("Ticker", "")),
        "Cap": str(row.get("Cap Tier", "")),
        "Methods": method_count(row.get("Valuation Model")),
        "Conf": round(conf, 0),
        "Price": round(price, 2) if math.isfinite(price) else None,
        "Fair": round(fair, 2) if math.isfinite(fair) else None,
        "OldSafe": round(old_safe, 2) if math.isfinite(old_safe) else None,
        "NewSafe": round(new_safe, 2) if math.isfinite(new_safe) else None,
        "ReqMOS%": round(required_mos * 100, 1) if math.isfinite(required_mos) else None,
        "ATH": round(ath, 2) if math.isfinite(ath) else None,
        "Safe/ATH%": round(old_safe / ath * 100, 1) if ath > 0 and math.isfinite(old_safe) else None,
        "Price/ATH%": round(price / ath * 100, 1) if ath > 0 and math.isfinite(price) else None,
        "Status": status,
        "Notes": "; ".join(notes),
    }


def main() -> None:
    d = pd.read_csv(SCAN, dtype={"Ticker": str}, keep_default_na=False, na_values=[""])
    buy = d[d["Status"].astype(str).str.strip().eq("IN BUY ZONE")].copy()
    rows = []
    for _, row in buy.iterrows():
        ticker = str(row.get("Ticker", ""))
        ath = float("nan")
        ath_proxy = False
        try:
            ch = sc.build_changes(
                ticker, str(row.get("CIK") or ""), allow_network=False,
                safe_buy=num(row.get("Safe Buy / Stop")),
            )
            pc = ch.get("price") or {}
            if pc.get("ok"):
                ath = num(pc.get("history_high"))
        except Exception:
            ath = float("nan")
        if not math.isfinite(ath):
            ath = num(row.get("52W High"))
            ath_proxy = True
        rows.append(decide(row, ath, ath_proxy=ath_proxy))
    out = pd.DataFrame(rows)
    print(out.to_string(index=False))
    print("\nStatus counts:")
    print(out["Status"].value_counts().to_string())
    print("\nEZPW detail:")
    ez = out[out["Ticker"] == "EZPW"]
    if len(ez):
        print(ez.to_string(index=False))


if __name__ == "__main__":
    main()
