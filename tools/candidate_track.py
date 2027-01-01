#!/usr/bin/env python3
"""Separate shadow/candidate forward log for ideas tested beside the freeze.

The frozen method, its alerts, the score, the buy zone and reports/decisions.md
are not changed by this tool. It only saves the names that pass a rule you
choose from the latest saved scan into a separate CSV, so a new idea can collect
its own forward record while the frozen record keeps running.

The rule uses the same strict screen language as the custom screen
(tools/formula.py), for example:
    [P/B] < 1.5 and [F-Score (0-9)] >= 7

Usage:
    python3 tools/candidate_track.py --check
    python3 tools/candidate_track.py --log "Quality value" --rule "[P/B] < 1.5 and [F-Score (0-9)] >= 7"
    python3 tools/candidate_track.py --show
"""
from __future__ import annotations

import argparse
import datetime
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "data" / "candidate_forward_log.csv"
COLUMNS = ["Logged UTC", "Candidate", "Rule", "Scan date", "Ticker", "Price",
           "Composite Score", "Status"]


def _num(value) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if math.isfinite(out) else float("nan")


def build_rows(scan_df: pd.DataFrame, rule: str, candidate: str,
               scan_date: str = "", logged_utc: str = "") -> list[dict]:
    """Names in one saved scan that pass a candidate rule. No score is changed."""
    tools_dir = str(Path(__file__).resolve().parent)
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import formula
    ok, msg = formula.validate_formula(rule, columns=set(scan_df.columns))
    if not ok:
        raise ValueError(msg)
    matched = formula.apply_formula(scan_df, rule)
    stamp = logged_utc or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    name = str(candidate or "").strip()[:80] or "Candidate"
    rule_txt = str(rule or "").strip()
    date_txt = str(scan_date or "").strip()
    out = []
    for _, row in matched.iterrows():
        ticker = str(row.get("Ticker", "") or "").strip().upper()
        if not ticker:
            continue
        price = _num(row.get("Price"))
        score = _num(row.get("Composite Score"))
        out.append({
            "Logged UTC": stamp,
            "Candidate": name,
            "Rule": rule_txt,
            "Scan date": date_txt,
            "Ticker": ticker,
            "Price": round(price, 4) if math.isfinite(price) else "",
            "Composite Score": round(score, 2) if math.isfinite(score) else "",
            "Status": str(row.get("Status", "") or ""),
        })
    return out


def log_candidate(scan_df: pd.DataFrame, rule: str, candidate: str,
                  scan_date: str = "", path: Path = LOG_PATH,
                  logged_utc: str = "") -> tuple[int, int]:
    """Append new candidate rows to the separate log. Returns (added, total)."""
    rows = build_rows(scan_df, rule, candidate, scan_date, logged_utc)
    path = Path(path)
    if path.exists():
        try:
            old = pd.read_csv(path)
        except Exception:
            old = pd.DataFrame(columns=COLUMNS)
        old = old.reindex(columns=COLUMNS)
    else:
        old = pd.DataFrame(columns=COLUMNS)
    seen = {
        (str(r.get("Candidate", "")), str(r.get("Rule", "")),
         str(r.get("Scan date", "")), str(r.get("Ticker", "")))
        for r in old.to_dict("records")
    }
    fresh = []
    for r in rows:
        key = (str(r["Candidate"]), str(r["Rule"]), str(r["Scan date"]), str(r["Ticker"]))
        if key not in seen:
            seen.add(key)
            fresh.append(r)
    if fresh:
        out = pd.concat([old, pd.DataFrame(fresh, columns=COLUMNS)], ignore_index=True)
    else:
        out = old
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(path)
    return len(fresh), len(out)


def _check() -> int:
    import tempfile
    df = pd.DataFrame({
        "Ticker": ["AAA", "BBB", "CCC"],
        "P/B": [1.0, 2.5, 1.2],
        "F-Score (0-9)": [8, 9, 5],
        "Composite Score": [75.0, 82.0, 60.0],
        "Price": [10.0, 20.0, 30.0],
        "Status": ["IN BUY ZONE", "Watch", "Watch"],
    })
    rule = "[P/B] < 1.5 and [F-Score (0-9)] >= 7"
    rows = build_rows(df, rule, "Quality", "2026-12-28", "2027-01-01T00:00:00Z")
    assert [r["Ticker"] for r in rows] == ["AAA"], rows
    assert rows[0]["Candidate"] == "Quality" and rows[0]["Price"] == 10.0
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "candidate.csv"
        added, total = log_candidate(df, rule, "Quality", "2026-12-28", p, "2027-01-01T00:00:00Z")
        assert (added, total) == (1, 1)
        added2, total2 = log_candidate(df, rule, "Quality", "2026-12-28", p, "2027-01-02T00:00:00Z")
        assert (added2, total2) == (0, 1), (added2, total2)
        added3, total3 = log_candidate(df, rule, "Quality", "2027-01-04", p, "2027-01-04T00:00:00Z")
        assert (added3, total3) == (1, 2)
        saved = pd.read_csv(p)
        assert list(saved.columns) == COLUMNS
    bad = False
    try:
        build_rows(df, "[Not A Field] > 1", "Bad")
    except ValueError as exc:
        bad = "not in this scan" in str(exc) or "Unknown" in str(exc) or "field" in str(exc).lower()
    assert bad, "unknown field must be rejected"
    print("candidate_track: PASS (rule filter, separate log, dedupe, bad rule rejected)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="self-test, no project files touched")
    ap.add_argument("--log", metavar="NAME", help="log names from the latest saved scan for this candidate")
    ap.add_argument("--rule", default="", help="screen rule in [brackets], e.g. '[P/B] < 1.5'")
    ap.add_argument("--scan-date", default="", help="override the saved scan date label")
    ap.add_argument("--path", default=str(LOG_PATH), help="separate candidate log CSV path")
    ap.add_argument("--show", action="store_true", help="show the candidate log")
    args = ap.parse_args()
    if args.check:
        return _check()
    if args.show:
        p = Path(args.path)
        if not p.exists():
            print("No shadow candidates logged yet.")
            return 0
        print(pd.read_csv(p).to_string(index=False))
        return 0
    if args.log:
        if not args.rule.strip():
            print("Add --rule with a rule such as: [P/B] < 1.5 and [F-Score (0-9)] >= 7")
            return 2
        tools_dir = str(Path(__file__).resolve().parent)
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import watchlist_alerts as wa
        scans = wa.latest_saved_scans(ROOT, 1)
        if not scans:
            print("No saved scan found under cache/scans. Run a scan first.")
            return 2
        scan_date, scan_df = scans[0]
        try:
            added, total = log_candidate(scan_df, args.rule, args.log,
                                         args.scan_date or scan_date, Path(args.path))
        except ValueError as exc:
            print("That rule cannot run:", exc)
            return 2
        print(f"Logged {added} new row(s) for candidate '{args.log}' (total {total}) in {args.path}")
        print("Shadow track only: frozen alerts, score, buy zone and reports/decisions.md are unchanged.")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
