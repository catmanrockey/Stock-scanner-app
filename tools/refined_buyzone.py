#!/usr/bin/env python3
"""Research-only refined buy-zone label for one stock row.

This is a strict, non-scoring overlay. It only evaluates rows that the frozen
rule already labels exactly ``IN BUY ZONE``. It never opens a new name and
never raises the frozen safe buy. It does not read the network, import
Streamlit, or write any file.

The only saved price input is the highest saved close from the saved daily
history (and its date, start date and row count). The decision price is the
scan ``Price``, the same source the frozen rule uses.

Run the offline self-check with:

    .venv/bin/python tools/refined_buyzone.py --check
"""
from __future__ import annotations

import copy
import math
import re
import sys
from typing import Any

CLEAN_CONFIDENCE = 70.0
LOW_CONFIDENCE = 45.0
MAX_EXTRA_MOS = 0.20
MAX_TOTAL_MOS = 0.45
MIN_HISTORY_ROWS = 60
HISTORY_YEARS_FOR_CAP = 10.0
PRICE_CONFLICT_PCT = 5.0
HIGH_52_CONFLICT_PCT = 10.0
HIGH_52_PENALTY_PCT = 5.0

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
BLANK_TEXT = {"", "nan", "none", "<na>", "nat"}


def num(value: Any) -> float:
    """A finite float, or NaN. A blank is never zero."""
    if isinstance(value, bool):
        return float(value)
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if math.isfinite(out) else float("nan")


def text(value: Any) -> str:
    """A clean cell text, with blanks and NA-like strings turned into empty."""
    if value is None:
        return ""
    if isinstance(value, float) and not math.isfinite(value):
        return ""
    out = str(value).strip()
    return "" if out.lower() in BLANK_TEXT else out


def method_count(label: Any, fair_value_methods: Any = None) -> int:
    """Number of methods that entered the median.

    A live lookup may pass ``Fair Value Methods`` (a list of dict rows). It is
    more accurate than the saved display label. The saved scan only has the
    label, so the label parser is the fallback.
    """
    if isinstance(fair_value_methods, list) and fair_value_methods:
        count = 0
        for row in fair_value_methods:
            if not isinstance(row, dict):
                continue
            in_median = text(row.get("In median")).lower() == "yes"
            value = num(row.get("Value"))
            if in_median and math.isfinite(value):
                count += 1
        return count
    value = text(label)
    if not value or value.lower() == "median of no method":
        return 0
    if value.lower().startswith("median of "):
        value = value[10:]
    return len([part for part in re.split(r",| and ", value) if part.strip()])


def cap_group(cap_tier: Any) -> str:
    value = text(cap_tier).lower()
    if "large" in value:
        return "large"
    if "mid" in value:
        return "mid"
    if "small" in value:
        return "small"
    return "unknown"


def is_financial(row: Any) -> bool:
    value = f"{text(row.get('Sector'))} {text(row.get('Industry'))}".lower()
    return any(key in value for key in (
        "financial", "insurance", "bank", "asset management", "wealth",
        "capital market",
    ))


def _gate_tokens(value: Any) -> list[str] | None:
    """Gate labels from a saved Gates cell; None when blank or malformed.

    "PASS" returns an empty list. A blank cell is not gate evidence.
    """
    cleaned = text(value)
    if not cleaned:
        return None
    parts = [part.strip() for part in cleaned.split(",")]
    if not parts or any(not part for part in parts):
        return None
    return [part for part in parts if part.upper() != "PASS"]


def _debt_is_explicitly_false(value: Any) -> bool:
    if isinstance(value, bool):
        return value is False
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return math.isfinite(float(value)) and float(value) == 0.0
    return text(value).lower() in {"false", "0", "no"}


def _true_flag(value: Any) -> bool:
    """A true/false flag, read strictly. Text 'false' or '0' is not true."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return math.isfinite(float(value)) and float(value) == 1.0
    return text(value).lower() in {"true", "1", "yes"}


def _price_history_dict(history: Any) -> dict:
    if not isinstance(history, dict):
        return {}
    price = history.get("price")
    if isinstance(price, dict):
        return price
    return history


def _history_summary(history: Any) -> dict:
    """Normalise saved price history, or return an empty missing record."""
    price = _price_history_dict(history)
    out = {
        "has_data": False,
        "saved_ok": False,
        "hist_high": float("nan"),
        "hist_date": "",
        "first_date": "",
        "latest_date": "",
        "latest_close": float("nan"),
        "rows": 0,
        "years": 0.0,
        "high_52": float("nan"),
    }
    if not price:
        return out
    out["high_52"] = num(price.get("high_52", price.get("hist_high_52")))
    rows = num(price.get("history_rows", price.get("rows")))
    out["rows"] = int(rows) if math.isfinite(rows) and rows > 0 else 0
    out["first_date"] = text(price.get("first_date"))
    out["latest_date"] = text(price.get("latest_date"))
    out["latest_close"] = num(price.get("latest_close"))
    out["hist_high"] = num(price.get("history_high", price.get("hist_high")))
    out["hist_date"] = text(price.get("history_high_date", price.get("hist_date")))
    years = num(price.get("years"))
    if not (math.isfinite(years) and years > 0) and out["first_date"] and out["latest_date"]:
        try:
            from datetime import date

            start = date.fromisoformat(out["first_date"][:10])
            end = date.fromisoformat(out["latest_date"][:10])
            years = max(0.0, (end - start).days / 365.25)
        except (TypeError, ValueError):
            years = 0.0
    out["years"] = float(years) if math.isfinite(years) else 0.0
    ok = _true_flag(price.get("ok"))
    out["has_data"] = ok
    out["saved_ok"] = bool(
        ok
        and out["rows"] >= MIN_HISTORY_ROWS
        and out["hist_high"] > 0
        and out["latest_close"] > 0
        and out["years"] > 0
    )
    if not out["saved_ok"]:
        out["hist_high"] = float("nan")
        out["hist_date"] = ""
    return out


def hard_gates(row: Any, highest_saved_close: float) -> list[str]:
    """Fail-closed hard gates. Every missing or malformed input is a failure."""
    failures: list[str] = []
    price = num(row.get("Price"))
    fair = num(row.get("Fair Value"))
    safe = num(row.get("Safe Buy / Stop"))
    quality = num(row.get("Quality Score"))
    quality_gate = text(row.get("Quality Gate")).upper()
    bucket = text(row.get("Bucket"))
    status = text(row.get("Status"))
    gates = _gate_tokens(row.get("Gates"))
    acc = text(row.get("Risk: Acc Flag")).lower()
    action = text(row.get("Action"))
    sell_reason = text(row.get("Sell Reason"))
    pe = num(row.get("P/E"))
    dma = num(row.get("200-DMA"))
    mom = num(row.get("12-1M Mom %"))
    liq = num(row.get("Avg $ Vol 20D"))
    fcf_ev = num(row.get("FCF/EV %"))
    roic = num(row.get("ROIC Spread %"))

    if status != "IN BUY ZONE":
        failures.append("not in the frozen buy zone")
    if quality_gate != "PASS":
        failures.append("quality gate not PASS")
    if bucket != "Core Quality":
        failures.append("not Core Quality")
    if not (math.isfinite(quality) and quality >= 50):
        failures.append("quality score below 50")
    if not (math.isfinite(price) and price > 0):
        failures.append("no positive price")
    if not (math.isfinite(fair) and fair > 0):
        failures.append("no positive fair value")
    if not (math.isfinite(safe) and safe > 0):
        failures.append("no positive safe buy")
    if gates is None:
        failures.append("missing risk gate evidence")
    elif gates:
        failures.append("risk gate failed")
    if row.get("Risk: Debt Danger") is None or not text(row.get("Risk: Debt Danger")):
        failures.append("missing debt danger flag")
    elif not _debt_is_explicitly_false(row.get("Risk: Debt Danger")):
        failures.append("debt danger")
    if not acc:
        failures.append("missing accounting flag")
    elif acc not in {"clean", "watch", "pass", "ok"}:
        failures.append("accounting flag not clean or watch")
    if not (action or sell_reason):
        failures.append("missing risk evidence")
    if "watch risk" in action.lower() or "exit risk" in action.lower():
        failures.append("risk watch action")
    if not math.isfinite(fcf_ev):
        failures.append("missing FCF/EV")
    if not math.isfinite(roic):
        failures.append("missing ROIC spread")
    elif roic < 0:
        failures.append("negative ROIC spread")
    if not (math.isfinite(pe) and pe > 0):
        failures.append("no positive earnings")
    if not (math.isfinite(dma) and dma > 0):
        failures.append("no 200-day average")
    if not math.isfinite(mom):
        failures.append("missing momentum")
    elif math.isfinite(price) and math.isfinite(dma) and dma > 0:
        if price < 0.70 * dma and mom < -20:
            failures.append("falling knife")
    if not (math.isfinite(liq) and liq >= 1_000_000):
        failures.append("liquidity below $1M")
    if not (math.isfinite(highest_saved_close) and highest_saved_close > 0):
        failures.append("missing saved price history")
    return failures


def confidence_score(
    row: Any,
    hist: dict,
    fair_value_methods: Any = None,
) -> tuple[float, list[dict], list[str]]:
    """Confidence score from 0 to 100, the matched reasons, and missing fields."""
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
    debt = num(row.get("Debt / Equity"))
    fcf_ev = num(row.get("FCF/EV %"))
    high_52 = num(row.get("52W High"))
    acc = text(row.get("Risk: Acc Flag")).lower()
    interest_cov = num(row.get("Interest Cov"))
    financial = is_financial(row)
    methods = method_count(row.get("Valuation Model"), fair_value_methods)
    score = 100.0
    reasons: list[dict] = []
    missing: list[str] = []

    def add(check: str, value: str, effect: int, reading: str) -> None:
        nonlocal score
        score += effect
        reasons.append({
            "check": check,
            "value": value,
            "effect": int(effect),
            "plain_reading": reading,
        })

    if methods <= 0:
        add("Valuation methods", "0", -40, "No valuation method entered the median.")
    elif methods == 1:
        add("Valuation methods", "1", -30, "Only one valuation method entered the median.")
    elif methods == 2:
        add("Valuation methods", "2", -15, "Only two valuation methods entered the median.")
    elif methods >= 4:
        add("Valuation methods", str(methods), 5, "Four or more valuation methods entered the median.")

    if target > 0 and fair > 0:
        ratio = fair / target
        if abs(ratio - 1.0) <= 0.02:
            if methods <= 1:
                add("Fair value = analyst target", f"${fair:,.2f} = ${target:,.2f}", -35,
                    "Fair value equals the analyst target with one method; this is a median-proxy warning.")
            elif methods == 2:
                add("Fair value = analyst target", f"${fair:,.2f} = ${target:,.2f}", -25,
                    "Fair value equals the analyst target with two methods; this is a median-proxy warning.")
            else:
                add("Fair value = analyst target", f"${fair:,.2f} = ${target:,.2f}", -15,
                    "Fair value equals the analyst target. Other models may be close, so this is a warning, not proof the value is wrong.")
        elif abs(ratio - 1.0) <= 0.10:
            add("Fair value near analyst target", f"${fair:,.2f} vs ${target:,.2f}", -5,
                "Fair value is within 10% of the analyst target.")
    else:
        missing.append("Analyst Target")
        add("Analyst target missing", "blank", -5, "The analyst target is missing.")

    hist_high = num(hist.get("hist_high"))
    years = float(hist.get("years") or 0.0)
    saved_ok = bool(hist.get("saved_ok"))
    if not saved_ok:
        missing.append("Saved price history")
        add("Saved history", "52W high proxy", -5,
            "No usable saved daily history; the 52-week high is used as a proxy.")
    elif years < HISTORY_YEARS_FOR_CAP:
        add("Saved history length", f"{years:.1f} years", -5,
            "Saved history is under 10 years old; the historical cap is not used.")

    if math.isfinite(safe) and safe > 0 and math.isfinite(price) and price > 0:
        if saved_ok and years >= HISTORY_YEARS_FOR_CAP and hist_high > 0:
            if safe > hist_high:
                add("Safe buy above highest saved close", f"${safe:,.2f} > ${hist_high:,.2f}", -35,
                    "The safe buy is above the highest saved close.")
            elif price < 0.70 * hist_high and safe > 0.85 * hist_high:
                add("Safe buy near highest saved close", f"${safe:,.2f} vs ${hist_high:,.2f}", -20,
                    "The price is in a deep drawdown and the safe buy is near the highest saved close.")
            elif high_52 > 0 and safe > high_52:
                add("Safe buy above 52-week high", f"${safe:,.2f} > ${high_52:,.2f}", -15,
                    "The safe buy is above the scan 52-week high.")
            elif price < 0.80 * hist_high and safe > 0.90 * hist_high:
                add("Safe buy high vs saved history", f"${safe:,.2f} vs ${hist_high:,.2f}", -10,
                    "The price is well below the highest saved close and the safe buy is high.")
        elif high_52 > 0 and safe > high_52:
            add("Safe buy above 52-week high", f"${safe:,.2f} > ${high_52:,.2f}", -15,
                "The safe buy is above the scan 52-week high.")

    hist_52 = num(hist.get("high_52"))
    if saved_ok and high_52 > 0 and hist_52 > 0:
        high_gap = abs(high_52 / hist_52 - 1.0) * 100.0
        if high_gap > HIGH_52_PENALTY_PCT:
            add("52-week high cross-source gap", f"{high_gap:.1f}%", -5,
                "The scan 52-week high differs from the saved-history 52-week high by more than 5%.")

    latest_close = num(hist.get("latest_close"))
    if latest_close > 0 and price > 0:
        gap = abs(price / latest_close - 1.0) * 100.0
        if gap > PRICE_CONFLICT_PCT:
            add("Scan vs history price gap", f"{gap:.1f}%", -10,
                "The scan price differs from the latest saved-history close by more than 5%.")
        elif gap > 2.0:
            add("Scan vs history price gap", f"{gap:.1f}%", -5,
                "The scan price differs from the latest saved-history close by more than 2%.")

    if dma > 0 and price > 0:
        if price < 0.80 * dma:
            add("Price >20% below 200-DMA", f"${price:,.2f} vs ${dma:,.2f}", -10,
                "Price is more than 20% below the 200-day average.")
        elif price < dma and math.isfinite(mom) and mom < 0:
            add("Below 200-DMA with negative momentum", f"${price:,.2f} vs ${dma:,.2f}", -5,
                "Price is below the 200-day average and 12-1 momentum is negative.")

    if math.isfinite(vol):
        if vol > 45:
            add("3Y volatility", f"{vol:.1f}%", -15, "Three-year volatility is above 45%.")
        elif vol > 35:
            add("3Y volatility", f"{vol:.1f}%", -10, "Three-year volatility is above 35%.")
        elif vol > 30:
            add("3Y volatility", f"{vol:.1f}%", -5, "Three-year volatility is above 30%.")
    else:
        missing.append("3Y Vol %")
        add("3Y volatility missing", "blank", -15, "Three-year volatility is missing.")

    group = cap_group(row.get("Cap Tier"))
    if group == "small":
        add("Size", "Small-Cap", -5, "Small-cap company.")
    elif group == "unknown":
        add("Size", "Unknown", -10, "Market-cap tier is unknown.")

    if math.isfinite(coverage):
        if coverage < 70:
            add("Evidence coverage", f"{coverage:.0f}%", -15, "Evidence coverage is below 70%.")
        elif coverage < 85:
            add("Evidence coverage", f"{coverage:.0f}%", -5, "Evidence coverage is below 85%.")
    else:
        missing.append("Evidence Coverage %")
        add("Evidence coverage missing", "blank", -15, "Evidence coverage is missing.")

    if math.isfinite(liq):
        if liq < 2_000_000:
            add("Liquidity", f"${liq:,.0f}", -10, "Average dollar volume is below $2 million.")
        elif liq < 5_000_000:
            add("Liquidity", f"${liq:,.0f}", -5, "Average dollar volume is below $5 million.")

    if math.isfinite(val_pct):
        if val_pct <= 20:
            add("Own-history valuation", f"{val_pct:.0f}", 5, "Cheap versus its own 5-year valuation range.")
        elif val_pct >= 80:
            add("Own-history valuation", f"{val_pct:.0f}", -5, "Rich versus its own 5-year valuation range.")
    else:
        missing.append("5Y Val Percentile")
        add("Own-history valuation missing", "blank", -5, "Five-year valuation percentile is missing.")

    if math.isfinite(quality):
        if quality >= 80:
            add("Quality", f"{quality:.1f}", 5, "Quality score is 80 or higher.")
        elif quality < 60:
            add("Quality", f"{quality:.1f}", -10, "Quality score is below 60.")

    if math.isfinite(debt):
        if debt > 10:
            add("Leverage", f"{debt:.1f}x", -30, "Debt to equity is above 10x.")
        elif debt > 5:
            add("Leverage", f"{debt:.1f}x", -20, "Debt to equity is above 5x.")
        elif debt > 2:
            add("Leverage", f"{debt:.1f}x", -10, "Debt to equity is above 2x.")
    else:
        missing.append("Debt / Equity")
        add("Leverage missing", "blank", -30, "Debt to equity is missing.")

    if math.isfinite(fcf_ev) and fcf_ev < 0:
        add("Cash flow", f"{fcf_ev:.2f}%", -10, "FCF/EV is negative.")

    if acc == "watch":
        add("Accounting flag", "Watch", -10, "Accounting flag is Watch.")

    if not financial:
        if not math.isfinite(interest_cov):
            add("Interest coverage missing", "blank", -5, "Interest coverage is missing for a nonfinancial company.")
    if math.isfinite(short):
        if short > 30:
            add("Short interest", f"{short:.1f}%", -10, "Short interest is above 30% of float.")
        elif short > 20:
            add("Short interest", f"{short:.1f}%", -5, "Short interest is above 20% of float.")
    else:
        missing.append("Short % Float")
        add("Short interest missing", "blank", -10, "Short interest is missing.")

    if math.isfinite(mom):
        if mom < -30:
            add("12-1 momentum", f"{mom:.1f}%", -10, "12-1 momentum is below -30%.")
        elif mom > 20:
            add("12-1 momentum", f"{mom:.1f}%", 5, "12-1 momentum is above 20%.")

    return max(0.0, min(100.0, score)), reasons, missing


def refined_safe_buy(
    row: Any,
    confidence: float,
    hist: dict,
) -> tuple[float, float, float, float, float, bool, float]:
    """Return refined safe, required MOS, base MOS, extra MOS, cap used, guard, old safe."""
    fair = num(row.get("Fair Value"))
    price = num(row.get("Price"))
    old_safe = num(row.get("Safe Buy / Stop"))
    high_52 = num(row.get("52W High"))
    hist_high = num(hist.get("hist_high"))
    years = float(hist.get("years") or 0.0)
    saved_ok = bool(hist.get("saved_ok"))
    kind = "financial" if is_financial(row) else "nonfinancial"
    base = BASE_MOS[(kind, cap_group(row.get("Cap Tier")))]
    extra = max(0.0, min(1.0, (100.0 - float(confidence)) / 100.0)) * MAX_EXTRA_MOS
    required = min(MAX_TOTAL_MOS, base + extra)
    safe = fair * (1.0 - required) if (math.isfinite(fair) and fair > 0) else float("nan")
    cap_used = float("nan")

    if saved_ok and years >= HISTORY_YEARS_FOR_CAP and hist_high > 0 and math.isfinite(safe):
        if safe > hist_high:
            cap_used = 0.90 * hist_high
        elif price < 0.70 * hist_high and safe > 0.85 * hist_high:
            cap_used = 0.85 * hist_high
        elif high_52 > 0 and safe > high_52:
            cap_used = 0.95 * high_52
    elif high_52 > 0 and math.isfinite(safe) and safe > high_52:
        cap_used = 0.95 * high_52

    if math.isfinite(cap_used):
        safe = min(safe, cap_used)

    guard_bound = False
    if math.isfinite(old_safe) and old_safe > 0 and math.isfinite(safe) and safe > old_safe:
        safe = old_safe
        guard_bound = True
    return safe, required, base, extra, cap_used, guard_bound, old_safe


def evaluate(
    row: Any,
    history: Any = None,
    fair_value_methods: Any = None,
) -> dict:
    """Evaluate one scan row. This never mutates ``row`` and never writes."""
    hist = _history_summary(history)
    scan_high_52 = num(row.get("52W High"))
    if hist["saved_ok"]:
        highest = hist["hist_high"]
        highest_date = hist["hist_date"]
        history_source = "saved daily"
        history_start = hist["first_date"]
        history_rows = int(hist["rows"] or 0)
    else:
        highest = scan_high_52 if scan_high_52 > 0 else float("nan")
        highest_date = "52W high proxy" if highest > 0 else ""
        history_source = "52W high proxy" if highest > 0 else "missing"
        history_start = hist["first_date"]
        history_rows = int(hist["rows"] or 0)

    failures = hard_gates(row, highest)
    confidence, reasons, missing = confidence_score(row, hist, fair_value_methods)
    safe, required, base, extra, cap_used, guard_bound, old_safe = refined_safe_buy(
        row, confidence, hist
    )
    price = num(row.get("Price"))
    latest_close = num(hist.get("latest_close"))
    price_gap = (abs(price / latest_close - 1.0) * 100.0
                 if (price > 0 and latest_close > 0) else float("nan"))
    hist_52 = num(hist.get("high_52"))
    high_gap = (abs(scan_high_52 / hist_52 - 1.0) * 100.0
                if (hist.get("saved_ok") and scan_high_52 > 0 and hist_52 > 0)
                else float("nan"))

    if failures:
        raw_label = "BLOCKED"
        display_label = "Research: blocked (" + "; ".join(failures[:2]) + ")"
    elif not (math.isfinite(safe) and safe > 0):
        raw_label = "BLOCKED"
        display_label = "Research: blocked (no refined safe buy)"
    elif math.isfinite(price) and price > safe:
        raw_label = "WAIT"
        display_label = "Research: wait (above refined safe)"
    elif math.isfinite(price_gap) and price_gap > PRICE_CONFLICT_PCT:
        raw_label = "DATA CONFLICT"
        display_label = "Research: data conflict (price)"
    elif math.isfinite(high_gap) and high_gap > HIGH_52_CONFLICT_PCT:
        raw_label = "DATA CONFLICT"
        display_label = "Research: data conflict (52W high)"
    elif confidence >= CLEAN_CONFIDENCE:
        raw_label = "CLEAN"
        display_label = "Research: clean"
    elif confidence >= LOW_CONFIDENCE:
        raw_label = "LOW CONFIDENCE"
        display_label = "Research: low confidence"
    else:
        raw_label = "WATCH"
        display_label = "Research: watch (valuation confidence)"

    notes = [f"{r['check']}: {r['plain_reading']}" for r in reasons]
    if guard_bound:
        notes.append("Research safe buy capped at the frozen safe buy.")
    if missing:
        notes.append("Missing confidence fields: " + ", ".join(sorted(set(missing))) + ".")

    return {
        "ok": len(failures) == 0 and math.isfinite(safe) and safe > 0,
        "ticker": text(row.get("Ticker")),
        "old_status": text(row.get("Status")),
        "raw_label": raw_label,
        "display_label": display_label,
        "confidence": float(confidence),
        "old_safe": old_safe,
        "refined_safe": safe,
        "required_mos": float(required),
        "base_mos": float(base),
        "extra_mos": float(extra),
        "cap_used": cap_used,
        "guard_bound": bool(guard_bound),
        "highest_saved_close": float(highest) if math.isfinite(highest) else float("nan"),
        "highest_saved_date": highest_date,
        "history_source": history_source,
        "history_start": history_start,
        "history_rows": history_rows,
        "history_years": float(hist.get("years") or 0.0),
        "history_latest_close": float(latest_close) if math.isfinite(latest_close) else float("nan"),
        "scan_high_52": float(scan_high_52) if math.isfinite(scan_high_52) else float("nan"),
        "history_high_52": float(hist_52) if math.isfinite(hist_52) else float("nan"),
        "price_gap_pct": float(price_gap) if math.isfinite(price_gap) else float("nan"),
        "high_gap_pct": float(high_gap) if math.isfinite(high_gap) else float("nan"),
        "hard_failures": failures,
        "reasons": reasons,
        "missing_fields": sorted(set(missing)),
        "notes": notes,
    }


def _baseline_row() -> dict:
    return {
        "Ticker": "TEST",
        "Status": "IN BUY ZONE",
        "Quality Gate": "PASS",
        "Bucket": "Core Quality",
        "Quality Score": 85.0,
        "Price": 70.0,
        "Fair Value": 100.0,
        "Analyst Target": 110.0,
        "Safe Buy / Stop": 80.0,
        "Gates": "PASS",
        "Risk: Debt Danger": False,
        "Risk: Acc Flag": "Clean",
        "Action": "Hold",
        "Sell Reason": "",
        "FCF/EV %": 5.0,
        "ROIC Spread %": 10.0,
        "P/E": 15.0,
        "200-DMA": 85.0,
        "12-1M Mom %": 10.0,
        "Avg $ Vol 20D": 10_000_000.0,
        "Valuation Model": "Median of P/E model, P/B model, DCF model, EV/EBIT model",
        "52W High": 110.0,
        "3Y Vol %": 25.0,
        "Cap Tier": "Large-Cap",
        "Evidence Coverage %": 95.0,
        "5Y Val Percentile": 50.0,
        "Debt / Equity": 0.5,
        "Short % Float": 5.0,
        "Interest Cov": 10.0,
        "Sector": "Technology",
        "Industry": "Software",
    }


def _baseline_history() -> dict:
    return {
        "ok": True,
        "high_52": 110.0,
        "history_high": 120.0,
        "history_high_date": "2024-01-02",
        "history_rows": 3000,
        "first_date": "2010-01-04",
        "latest_date": "2026-12-16",
        "latest_close": 70.0,
    }


def self_check() -> bool:
    """Offline checks with small synthetic rows."""
    row = _baseline_row()
    hist = _baseline_history()

    clean = evaluate(row, hist)
    assert clean["display_label"] == "Research: clean", clean
    assert clean["confidence"] == 100.0, clean
    assert abs(clean["refined_safe"] - 78.0) < 1e-9, clean
    assert clean["old_safe"] == 80.0

    low_row = copy.deepcopy(row)
    low_row.update({"Quality Score": 55.0, "Short % Float": 25.0, "3Y Vol %": 40.0,
                    "Debt / Equity": 3.0, "Evidence Coverage %": 80.0, "Price": 68.0})
    low_hist = copy.deepcopy(hist)
    low_hist["latest_close"] = 68.0
    low = evaluate(low_row, low_hist)
    assert low["confidence"] == 60.0, low
    assert low["display_label"] == "Research: low confidence", low

    above_row = copy.deepcopy(row)
    above_row["Price"] = 79.0
    above_hist = copy.deepcopy(hist)
    above_hist["latest_close"] = 79.0
    above = evaluate(above_row, above_hist)
    assert above["display_label"] == "Research: wait (above refined safe)", above

    conflict_row = copy.deepcopy(row)
    conflict_hist = copy.deepcopy(hist)
    conflict_hist["latest_close"] = 75.0
    conflict = evaluate(conflict_row, conflict_hist)
    assert conflict["display_label"] == "Research: data conflict (price)", conflict

    high_conflict_row = copy.deepcopy(row)
    high_conflict_row["52W High"] = 130.0
    high_conflict = evaluate(high_conflict_row, hist)
    assert high_conflict["display_label"] == "Research: data conflict (52W high)", high_conflict

    # A text false flag is not a valid saved-history signal.
    text_hist = copy.deepcopy(hist)
    text_hist["ok"] = "False"
    assert not _history_summary(text_hist)["saved_ok"]
    assert not _history_summary(text_hist)["has_data"]

    # Hard gates: every missing or bad field blocks, never cleans.
    missing_cases = [
        ("Status", "Wait"),
        ("Quality Gate", "FAIL"),
        ("Bucket", "Watch"),
        ("Quality Score", 40.0),
        ("Price", 0.0),
        ("Fair Value", 0.0),
        ("Safe Buy / Stop", 0.0),
        ("Gates", ""),
        ("Risk: Debt Danger", None),
        ("Risk: Debt Danger", True),
        ("Risk: Acc Flag", ""),
        ("Action", ""),
        ("FCF/EV %", float("nan")),
        ("ROIC Spread %", float("nan")),
        ("ROIC Spread %", -1.0),
        ("P/E", 0.0),
        ("200-DMA", 0.0),
        ("12-1M Mom %", float("nan")),
        ("Avg $ Vol 20D", 500_000.0),
        ("Action", "Hold (Watch Risk)"),
    ]
    for field, value in missing_cases:
        bad = copy.deepcopy(row)
        bad[field] = value
        if field == "Action" and value == "":
            bad["Sell Reason"] = ""
        result = evaluate(bad, hist)
        assert result["display_label"].startswith("Research: blocked"), (field, value, result)

    knife = copy.deepcopy(row)
    knife.update({"Price": 50.0, "200-DMA": 85.0, "12-1M Mom %": -25.0})
    knife_hist = copy.deepcopy(hist)
    knife_hist["latest_close"] = 50.0
    assert "falling knife" in evaluate(knife, knife_hist)["hard_failures"]

    # Proxy history and missing history.
    proxy = evaluate(row, None)
    assert proxy["history_source"] == "52W high proxy", proxy
    assert any(r["check"] == "Saved history" and r["effect"] == -5
               for r in proxy["reasons"])
    no_hist = copy.deepcopy(row)
    no_hist["52W High"] = float("nan")
    assert "missing saved price history" in evaluate(no_hist, None)["hard_failures"]

    # Historical caps and the no-loosening guard.
    cap_row = copy.deepcopy(row)
    cap_row.update({"Fair Value": 200.0, "Safe Buy / Stop": 120.0})
    cap = evaluate(cap_row, hist)
    assert abs(cap["refined_safe"] - 108.0) < 1e-9, cap  # 0.90 * 120

    deep_row = copy.deepcopy(row)
    deep_row.update({"Price": 100.0, "Fair Value": 230.0, "Safe Buy / Stop": 180.0})
    deep_hist = copy.deepcopy(hist)
    deep_hist.update({"latest_close": 100.0, "history_high": 200.0})
    deep = evaluate(deep_row, deep_hist)
    assert abs(deep["refined_safe"] - 170.0) < 1e-9, deep  # 0.85 * 200

    high52_row = copy.deepcopy(row)
    high52_row.update({"Fair Value": 210.0, "Safe Buy / Stop": 150.0, "52W High": 150.0})
    high52_hist = copy.deepcopy(hist)
    high52_hist.update({"history_high": 200.0, "high_52": 150.0})
    high52 = evaluate(high52_row, high52_hist)
    assert abs(high52["refined_safe"] - 142.5) < 1e-9, high52  # 0.95 * 150

    young_hist = copy.deepcopy(hist)
    young_hist.update({"first_date": "2020-01-02", "history_high": 120.0, "high_52": 200.0})
    young_row = copy.deepcopy(row)
    young_row.update({"Fair Value": 200.0, "Safe Buy / Stop": 160.0, "52W High": 200.0})
    young = evaluate(young_row, young_hist)
    assert abs(young["refined_safe"] - 156.0) < 1e-9, young  # no historical cap under 10y

    guard_row = copy.deepcopy(row)
    guard_row["Safe Buy / Stop"] = 70.0
    guard = evaluate(guard_row, hist)
    assert abs(guard["refined_safe"] - 70.0) < 1e-9 and guard["guard_bound"], guard

    # No mutation and no forbidden research label.
    before = copy.deepcopy(row)
    evaluate(row, hist)
    assert row == before
    all_labels = [clean["display_label"], low["display_label"], above["display_label"],
                  conflict["display_label"], high_conflict["display_label"]]
    assert all("IN BUY ZONE" not in label for label in all_labels)

    # Live Fair Value Methods list overrides the saved label count.
    methods = [
        {"Method": "P/E", "Value": 100.0, "In median": "Yes"},
        {"Method": "P/B", "Value": 101.0, "In median": "Yes"},
        {"Method": "Analyst target", "Value": 110.0, "In median": "Yes"},
        {"Method": "Graham", "Value": 80.0, "In median": "No (reference only)"},
    ]
    live = evaluate(row, hist, fair_value_methods=methods)
    assert live["display_label"] == "Research: clean", live
    print("refined_buyzone: all offline cases pass")
    return True


def main() -> int:
    if "--check" in sys.argv[1:]:
        return 0 if self_check() else 1
    print("Usage: .venv/bin/python tools/refined_buyzone.py --check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
