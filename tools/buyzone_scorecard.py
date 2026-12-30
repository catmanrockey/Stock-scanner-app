#!/usr/bin/env python3
"""Research-only round-four buy-zone scorecard.

It answers the user's four questions with counts, not with a new rule:

1. How many saved tests does the stock pass? (13 snapshot checks; 2 historical
   checks have no snapshot field and fail closed.)
2. Is it in a dip? (15-45% below its 52-week high; group shown.)
3. Does the data show the company is doing well? (6 good-data checks, need
   at least 5 to pass.)
4. Are there bad-news flags? (hard = WAIT, caution = review, clean = none.)

It is NOT used by the app and changes no frozen score, rank, status, buy-zone
rule, alert or `reports/decisions.md`. The frozen Safe Buy / Stop and Status
are only shown. A price ceiling note reuses the round-three lab rule and never
raises the frozen safe buy.

    python tools/buyzone_scorecard.py --check
    python tools/buyzone_scorecard.py --run
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
OUT_DIR = ROOT / "reports" / "buyzone_research"
SCAN_DATE = "2026-12-28"
EXAMPLES = ("BBY", "HRB", "PRDO", "SAIC", "BRC", "UNH", "EVR", "MLI")
MANY_CHECKS_MIN = 9
WATCHLIST_CHECKS_MIN = 10
GOOD_DATA_MIN = 5

# Pre-registered snapshot checks (missing input fails closed).
CHECK_NAMES = (
    "ey8", "fcf_a6", "bm50", "fscore5", "roe_pos", "accruals3", "altman18",
    "roic8", "off15", "above200", "tsmom_pos", "cluster_buy", "buyback",
)
GOOD_CHECKS = ("fscore5", "roe_pos", "accruals3", "altman18", "fcf_a6", "roic8")
DIP_GROUPS = (
    ("not a dip (<15%)", -1e9, 15.0),
    ("moderate dip (15-30%)", 15.0, 30.0),
    ("deep dip (30-45%)", 30.0, 45.0),
    ("very deep (>=45%)", 45.0, 10_000.0),
)
HIGH_8K = {"1.03", "2.06", "3.01", "4.01", "4.02"}
DATE_ITEM = re.compile(r"(\d{4}-\d{2}-\d{2}) Item ([0-9]+\.[0-9]+)")
Q10_DATE = re.compile(r"\((\d{4}-\d{2}-\d{2})\)")
Q10_OPM = re.compile(r"OpM ([+-]?\d+) bps")
Q10_REV = re.compile(r"Rev ([+-]?\d+(?:\.\d+)?)% YoY")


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


def to_date(value: Any):
    import pandas as pd
    raw = text(value)[:10]
    return pd.to_datetime(raw, errors="coerce") if raw else pd.NaT


def checks_for(rec: dict) -> dict:
    """Return 13 boolean checks. NaN comparisons are False (fail closed)."""
    price = num(rec.get("Price"))
    high = num(rec.get("52W High"))
    pe = num(rec.get("P/E"))
    pb = num(rec.get("P/B"))
    dma = num(rec.get("200-DMA"))
    ins = text(rec.get("Insider Signal")).lower()
    off = (1.0 - price / high) * 100.0 if (price > 0 and high > 0) else float("nan")
    return {
        "ey8": math.isfinite(pe) and pe > 0 and 100.0 / pe >= 8.0,
        "fcf_a6": num(rec.get("FCF/EV %")) >= 6.0,
        "bm50": math.isfinite(pb) and pb > 0 and 1.0 / pb >= 0.50,
        "fscore5": num(rec.get("F-Score (0-9)")) >= 5.0,
        "roe_pos": num(rec.get("ROE %")) > 0.0,
        "accruals3": num(rec.get("Accruals %")) <= 3.0,
        "altman18": num(rec.get("Altman Z")) >= 1.8,
        "roic8": num(rec.get("ROIC Spread %")) >= 8.0,
        "off15": math.isfinite(off) and off >= 15.0,
        "above200": math.isfinite(dma) and dma > 0 and price > dma,
        "tsmom_pos": num(rec.get("12-1M Mom %")) > 0.0,
        "cluster_buy": "cluster buy" in ins,
        "buyback": num(rec.get("Payout %")) > 0.0,
    }


def good_available(rec: dict) -> int:
    fields = {
        "fscore5": "F-Score (0-9)", "roe_pos": "ROE %", "accruals3": "Accruals %",
        "altman18": "Altman Z", "fcf_a6": "FCF/EV %", "roic8": "ROIC Spread %",
    }
    return sum(1 for key in GOOD_CHECKS if math.isfinite(num(rec.get(fields[key]))))


def dip_group(off: float) -> str:
    if not math.isfinite(off):
        return "missing price data"
    for label, lo, hi in DIP_GROUPS:
        if lo <= off < hi:
            return label
    return "missing price data"


def news_flags(rec: dict, scan_date) -> dict:
    """Hard bad-news flags, caution flags and data notes for one scan row."""
    import pandas as pd
    hard: list[str] = []
    caution: list[str] = []
    positive: list[str] = []
    notes: list[str] = []

    q = text(rec.get("10-Q Inflection"))
    if q:
        m = re.match(r"^(Clean|Watch|Early Warning|Not checked)", q)
        kind = m.group(1) if m else "Other"
        dm = Q10_DATE.search(q)
        q_date = pd.to_datetime(dm.group(1), errors="coerce") if dm else pd.NaT
        if pd.notna(q_date):
            age = int((scan_date - q_date).days)
            fresh = 0 <= age <= 365
            if not fresh:
                caution.append(f"10-Q data stale ({age}d old)")
            if fresh and kind in ("Watch", "Early Warning"):
                hard.append(f"fresh 10-Q {kind}")
            if fresh and kind == "Clean":
                opm = Q10_OPM.search(q)
                rev = Q10_REV.search(q)
                opm_v = int(opm.group(1)) if opm else None
                rev_v = float(rev.group(1)) if rev else None
                if opm_v is not None and rev_v is not None and opm_v <= -100 and rev_v < 0:
                    caution.append(f"fresh 10-Q weakening (OpM {opm_v} bps, Rev {rev_v:+.1f}% YoY)")
        else:
            caution.append("10-Q data has no usable date")
    else:
        notes.append("10-Q Inflection missing")

    k = text(rec.get("8-K Red Flags"))
    high_recent: list[str] = []
    item502: list[str] = []
    for dstr, item in DATE_ITEM.findall(k):
        d = pd.to_datetime(dstr, errors="coerce")
        age = int((scan_date - d).days) if pd.notna(d) else None
        if age is not None and 0 <= age <= 90:
            if item in HIGH_8K:
                high_recent.append(item)
            if item == "5.02":
                item502.append(item)
    if high_recent:
        hard.append("high-severity 8-K in 90d: " + ", ".join(sorted(set(high_recent))))
    if item502:
        caution.append(f"{len(item502)} x 8-K 5.02 in 90d")
    if not k:
        notes.append("8-K Red Flags missing")

    ne = to_date(rec.get("Next Earnings"))
    if pd.isna(ne):
        notes.append("Next Earnings TBD")
        earnings_label = "TBD"
    else:
        days = int((ne - scan_date).days)
        earnings_label = str(days)
        if days < 0:
            caution.append("Next Earnings date is stale")
            notes.append("Next Earnings date is in the past")
        elif days <= 7:
            hard.append(f"earnings within {days}d")
        elif days <= 21:
            caution.append(f"earnings within {days}d")

    ins = text(rec.get("Insider Signal"))
    if "Heavy Selling" in ins:
        caution.append("insider heavy selling (weak history: caution only)")
    if "Cluster Buy" in ins:
        positive.append("insider cluster buy")
    csuite = num(rec.get("C-Suite Buys"))
    if math.isfinite(csuite) and csuite > 0:
        positive.append(f"C-Suite buys {int(csuite)}")
    if "ADR" in ins:
        notes.append("ADR 20-F filer (insider signal not comparable)")

    sf = num(rec.get("Short % Float"))
    dtc = num(rec.get("Days to Cover"))
    if math.isfinite(sf) and sf > 10:
        caution.append(f"short {sf:.1f}% of float")
    if math.isfinite(dtc) and dtc > 5:
        caution.append(f"days to cover {dtc:.1f}")
    if not math.isfinite(sf):
        notes.append("Short % Float missing")
    if not math.isfinite(dtc):
        notes.append("Days to Cover missing")

    ben = text(rec.get("Beneish Flag"))
    if ben == "Red Flag":
        hard.append("Beneish Red Flag")
    elif ben == "Watch":
        caution.append("Beneish Watch")
    elif not ben:
        notes.append("Beneish missing")

    lfd = to_date(rec.get("Latest Filing Date"))
    if pd.notna(lfd):
        age = int((scan_date - lfd).days)
        if age > 180:
            caution.append(f"latest filing {age}d old")

    ov = text(rec.get("13F Overlap"))
    if ov and not ov.startswith("None") and ov != "MISSING":
        positive.append("13F tracked-fund overlap")

    if hard:
        reading = "WAIT - bad news flag"
    elif caution:
        reading = "CAUTION - review"
    else:
        reading = "NO BAD NEWS FLAG"
    return {
        "News screen": reading,
        "Hard flags": "; ".join(hard),
        "Caution flags": "; ".join(caution),
        "Positive notes": "; ".join(positive),
        "Data notes": "; ".join(notes),
        "Hard count": len(hard),
        "Caution count": len(caution),
        "Earnings days": earnings_label,
    }


def price_ceiling(rec: dict) -> tuple[str, str]:
    """Research cap from the round-three lab; never raises the frozen safe."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.buyzone_lab import research_limit
    limit, block = research_limit(rec)
    if not math.isfinite(limit):
        if block == "missing price data":
            return "not checked", block
        return "ABOVE", block
    return "PASS", f"limit ${limit:,.2f}"


def evaluate_row(rec: dict, scan_date) -> dict:
    price = num(rec.get("Price"))
    high = num(rec.get("52W High"))
    off = (1.0 - price / high) * 100.0 if (price > 0 and high > 0) else float("nan")
    checks = checks_for(rec)
    pass_count = sum(1 for v in checks.values() if v)
    good_pass = sum(1 for k in GOOD_CHECKS if checks[k])
    good_avail = good_available(rec)
    good_ok = good_pass >= GOOD_DATA_MIN and good_avail >= GOOD_DATA_MIN
    dip = dip_group(off)
    in_dip = 15.0 <= off < 45.0 if math.isfinite(off) else False
    many_ok = pass_count >= MANY_CHECKS_MIN
    news = news_flags(rec, scan_date)
    no_hard = news["Hard count"] == 0
    clean = news["Hard count"] == 0 and news["Caution count"] == 0
    above200 = checks["above200"]

    criteria = {
        "many checks": many_ok,
        "in dip": in_dip,
        "good data": good_ok,
        "no hard news": no_hard,
    }
    met = sum(1 for v in criteria.values() if v)
    names = [k for k, v in criteria.items() if v]
    missing = [k for k, v in criteria.items() if not v]
    if not no_hard:
        reading = "WAIT - bad news flag"
    elif met == 4:
        if clean and above200:
            reading = "WATCH - all 4 criteria + clean + above 200-DMA"
        elif clean:
            reading = "WATCH - all 4 criteria + clean; below 200-DMA"
        elif above200:
            reading = "WATCH - all 4 criteria; caution notes + above 200-DMA"
        else:
            reading = "WATCH - all 4 criteria; caution notes; below 200-DMA"
    else:
        reading = "PARTIAL (" + str(met) + "/4): missing " + ", ".join(missing)

    # Frozen app tests (16 columns, values 0/1/2).
    app_vals = [num(rec.get(c)) for c in rec if str(c).startswith("Test: ")]
    app_applic = sum(1 for v in app_vals if math.isfinite(v))
    app_two = sum(1 for v in app_vals if v == 2.0)
    ceiling, ceiling_note = price_ceiling(rec)

    out = {
        "Ticker": text(rec.get("Ticker")),
        "Company": text(rec.get("Company")),
        "Status": text(rec.get("Status")),
        "Price": price if math.isfinite(price) else float("nan"),
        "Frozen safe": num(rec.get("Safe Buy / Stop")),
        "52W High": high if math.isfinite(high) else float("nan"),
        "Off high %": off if math.isfinite(off) else float("nan"),
        "Dip group": dip,
        "In dip 15-45%": in_dip,
        "Above 200-DMA": above200,
        "Pass count": pass_count,
        "Checks total": len(CHECK_NAMES),
        "Good data pass": good_pass,
        "Good data available": good_avail,
        "Good data OK": good_ok,
        "App tests scored 2": app_two,
        "App tests applicable": app_applic,
        "Criteria met of 4": met,
        "Criteria met": "; ".join(names),
        "Criteria missing": "; ".join(missing),
        "No hard news": no_hard,
        "Clean news (no caution)": clean,
        "News screen": news["News screen"],
        "Hard flags": news["Hard flags"],
        "Caution flags": news["Caution flags"],
        "Positive notes": news["Positive notes"],
        "Data notes": news["Data notes"],
        "Earnings days": news["Earnings days"],
        "Price ceiling": ceiling,
        "Price ceiling note": ceiling_note,
        "Research reading": reading,
    }
    for name in CHECK_NAMES:
        out["chk_" + name] = checks[name]
    return out


def scan_date_ts(scan_date: str):
    import pandas as pd
    return pd.Timestamp(scan_date)


def run(out_dir: Path = OUT_DIR, scan_date: str = SCAN_DATE) -> int:
    import pandas as pd
    frame = pd.read_csv(SCAN, low_memory=False,
                        keep_default_na=False, na_values=[""])
    stamp = scan_date_ts(scan_date)
    records = frame.to_dict("records")
    scorecard = pd.DataFrame([evaluate_row(r, stamp) for r in records])
    # 1) Frozen buy-zone list plus the eight example names (dedupe).
    scorecard["Entity Type"] = [text(r.get("Entity Type")) for r in records]
    focus_mask = (scorecard["Status"] == "IN BUY ZONE") | scorecard["Ticker"].str.upper().isin(EXAMPLES)
    focus = scorecard[focus_mask].sort_values(
        by=["Criteria met of 4", "Pass count", "Off high %"],
        ascending=[False, False, True]).reset_index(drop=True)
    # 2) Whole-market research watchlist: dipped, good data, many checks, no
    # hard bad-news flag. Not a buy signal and not the frozen list.
    watch_mask = (
        scorecard["In dip 15-45%"]
        & scorecard["Good data OK"]
        & (scorecard["Pass count"] >= WATCHLIST_CHECKS_MIN)
        & scorecard["No hard news"]
        & (scorecard["Entity Type"] == "Corporation")
    )
    watch = scorecard[watch_mask].sort_values(
        by=["Clean news (no caution)", "Above 200-DMA", "Pass count", "Good data pass"],
        ascending=[False, False, False, False]).reset_index(drop=True)
    # Keep columns readable: checks at the end.
    drop_checks = ["chk_" + n for n in CHECK_NAMES]
    focus_cols = [c for c in focus.columns if c not in drop_checks] + drop_checks
    watch_cols = [c for c in watch.columns if c not in drop_checks] + drop_checks
    out_dir.mkdir(parents=True, exist_ok=True)
    focus[focus_cols].to_csv(out_dir / "scorecard_buyzone.csv", index=False)
    watch[watch_cols].to_csv(out_dir / "scorecard_watchlist.csv", index=False)

    bz = focus[focus["Status"] == "IN BUY ZONE"]
    print(f"scan rows={len(scorecard)}; scan date={scan_date}")
    print(f"IN BUY ZONE rows={len(bz)}")
    print("Buy-zone criteria met (of 4):", bz["Criteria met of 4"].value_counts().sort_index().to_dict())
    print("Buy-zone news screen:", bz["News screen"].value_counts().to_dict())
    print("\nBuy-zone scorecard (sorted):")
    show = ["Ticker", "Status", "Off high %", "Above 200-DMA", "Pass count",
            "Good data pass", "Criteria met of 4", "News screen", "Price ceiling",
            "Research reading"]
    print(bz[show].round(1).to_string(index=False))
    print(f"\nWhole-market research watchlist rows={len(watch)}")
    print("Watchlist clean (no caution) rows:", int(watch["Clean news (no caution)"].sum()))
    print("Watchlist above 200-DMA rows:", int(watch["Above 200-DMA"].sum()))
    if len(watch):
        wshow = ["Ticker", "Company", "Status", "Off high %", "Above 200-DMA",
                 "Pass count", "Good data pass", "Caution flags", "Positive notes"]
        print(watch[wshow].head(25).to_string(index=False))
    else:
        print("No research watchlist names. An empty list is a normal result.")
    print(f"\nWrote {out_dir / 'scorecard_buyzone.csv'}")
    print(f"Wrote {out_dir / 'scorecard_watchlist.csv'}")
    return 0


def _base_row() -> dict:
    return {
        "Ticker": "TEST", "Company": "Test Co", "Status": "IN BUY ZONE",
        "Price": 70.0, "Safe Buy / Stop": 80.0, "Fair Value": 100.0,
        "Analyst Target": 110.0, "52W High": 100.0, "200-DMA": 60.0,
        "P/E": 12.5, "P/B": 1.6, "FCF/EV %": 8.0, "F-Score (0-9)": 6.0,
        "ROE %": 10.0, "Accruals %": -2.0, "Altman Z": 3.0,
        "ROIC Spread %": 10.0, "12-1M Mom %": 10.0, "Payout %": 20.0,
        "Insider Signal": "Cluster Buy", "C-Suite Buys": 0,
        "10-Q Inflection": "Clean: 10-Q OpM +50 bps YoY · Rev +5.0% YoY (2026-10-31)",
        "8-K Red Flags": "Clean (No Item 4.01/4.02/5.02)",
        "Next Earnings": "2027-02-25",
        "Short % Float": 3.0, "Days to Cover": 3.0, "Beneish Flag": "Clean",
        "Latest Filing Date": "2026-11-15", "13F Overlap": "None",
        "Test: Piotroski": 2.0, "Test: Momentum": 1.0,
    }


def self_check() -> bool:
    import pandas as pd
    stamp = pd.Timestamp(SCAN_DATE)
    row = _base_row()
    res = evaluate_row(row, stamp)
    assert res["Pass count"] == 13, res["Pass count"]
    assert res["Good data pass"] == 6 and res["Good data OK"]
    assert res["Criteria met of 4"] == 4, res["Research reading"]
    assert res["News screen"] == "NO BAD NEWS FLAG", res["News screen"]
    assert res["Price ceiling"] == "PASS", res["Price ceiling"]

    # BBY is near high, so the dip check fails and the ceiling blocks it.
    bby = dict(row, Price=92.65, **{"Safe Buy / Stop": 95.10, "Fair Value": 121.92,
                                   "Analyst Target": 99.9524, "52W High": 107.54,
                                   "200-DMA": 80.01, "P/E": 13.2})
    bby_res = evaluate_row(bby, stamp)
    assert not bby_res["In dip 15-45%"], bby_res["Dip group"]
    assert bby_res["Price ceiling"] == "ABOVE" and "near 52W high" in bby_res["Price ceiling note"]
    assert bby_res["Criteria met of 4"] == 3, bby_res["Research reading"]

    # A fresh 10-Q warning is a hard bad-news flag.
    bad = dict(row, **{"10-Q Inflection": "Watch: 10-Q OpM -300 bps YoY · Rev -2.0% YoY (2026-10-31)"})
    bad_res = evaluate_row(bad, stamp)
    assert bad_res["News screen"] == "WAIT - bad news flag", bad_res["Hard flags"]
    assert bad_res["Hard flags"] == "fresh 10-Q Watch"
    assert bad_res["Criteria met of 4"] == 3

    # Stale 10-Q data is a caution, not a hard flag.
    stale = dict(row, **{"10-Q Inflection": "Watch: 10-Q OpM -300 bps YoY (2019-01-01)"})
    stale_res = evaluate_row(stale, stamp)
    assert stale_res["News screen"] == "CAUTION - review", stale_res["News screen"]
    assert "stale" in stale_res["Caution flags"]

    # Missing inputs fail closed.
    missing = dict(row, **{"P/E": float("nan"), "Altman Z": float("nan"),
                          "FCF/EV %": float("nan")})
    miss_res = evaluate_row(missing, stamp)
    assert not miss_res["chk_ey8"] and not miss_res["chk_altman18"]
    assert not miss_res["chk_fcf_a6"]
    assert miss_res["Good data OK"] is False

    # The price ceiling never raises the frozen safe buy.
    huge = dict(row, **{"Analyst Target": 1000.0, "52W High": 1000.0,
                        "Price": 70.0})
    assert evaluate_row(huge, stamp)["Price ceiling"] == "PASS"
    assert "limit $80.00" in evaluate_row(huge, stamp)["Price ceiling note"]

    # Missing price anchor fails closed.
    noanchor = dict(row, **{"52W High": float("nan")})
    noanchor_res = evaluate_row(noanchor, stamp)
    assert noanchor_res["Price ceiling"] == "not checked"

    # Very deep dips are outside the 15-45% dip band.
    deep = dict(row, Price=40.0)
    deep_res = evaluate_row(deep, stamp)
    assert deep_res["Dip group"] == "very deep (>=45%)"
    assert deep_res["In dip 15-45%"] is False

    # A price above its 52W high is not a dip and not missing data.
    above = dict(row, Price=120.0, **{"52W High": 100.0})
    above_res = evaluate_row(above, stamp)
    assert above_res["Dip group"] == "not a dip (<15%)", above_res["Dip group"]
    assert above_res["In dip 15-45%"] is False

    before = dict(row)
    evaluate_row(row, stamp)
    assert row == before
    print("buyzone_scorecard: all offline cases pass")
    return True


def main() -> int:
    args = sys.argv[1:]
    if "--check" in args:
        return 0 if self_check() else 1
    if "--run" in args:
        scan_date = SCAN_DATE
        if "--date" in args:
            i = args.index("--date")
            if i + 1 >= len(args):
                print("Missing value for --date", file=sys.stderr)
                return 2
            scan_date = args[i + 1]
        return run(OUT_DIR, scan_date)
    print(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
