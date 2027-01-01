#!/usr/bin/env python3
"""End-of-day watchlist checks from saved scans and saved prices.

Alerts are context only. They never change a score, rank, buy zone, alert rule
or the frozen forward record.

Checks:
- your target price: latest saved close at or below your target;
- buy zone: a name in the latest saved scan that was not in the buy zone in the
  previous saved scan (or the first saved scan we have);
- new 8-K flag text in the latest saved scan (a lead to read, not a red-flag verdict).

Every row prints its data date. Missing prices are skipped, never treated as a
hit.

Usage:
    python3 tools/watchlist_alerts.py --check
    python3 tools/watchlist_alerts.py --write
    MY_WATCHLIST_JSON='[...]' python3 tools/watchlist_alerts.py --write
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "reports" / "watchlist_alerts.md"
ALERT_COLUMNS = ["Data date", "Ticker", "Alert", "Price", "Target", "Detail", "Source"]


def _num(value) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if math.isfinite(out) else float("nan")


def _records(frame) -> list[dict]:
    if isinstance(frame, pd.DataFrame):
        return [dict(r) for r in frame.to_dict("records")]
    if isinstance(frame, list):
        return [dict(r) for r in frame if isinstance(r, dict)]
    return []


def _status(row: dict) -> str:
    return str(row.get("Status") or "").strip().upper()


def _flag(row: dict) -> str:
    raw = str(row.get("8-K Red Flags") or "").strip()
    if raw.lower() in {"", "nan", "none", "nat", "0", "-", "—"}:
        return ""
    return raw


def build_alerts(watch_rows: list[dict], latest, previous=None,
                 prices: dict | None = None) -> list[dict]:
    """Compare the watchlist with the newest saved scan, previous scan and prices.

    `prices` maps TICKER to {"price": number, "date": "YYYY-MM-DD", "source": str}.
    A target hit works from either the latest scan or a saved price. Buy-zone and
    8-K checks need the latest saved scan. Missing prices never make a hit.
    """
    latest_rows = {str(r.get("Ticker", "")).upper(): r for r in _records(latest)}
    prev_rows = {str(r.get("Ticker", "")).upper(): r for r in _records(previous)}
    prices = prices or {}
    out: dict[tuple[str, str], dict] = {}

    def add(ticker, alert, price, target, detail, source, data_date):
        key = (ticker, alert)
        if key not in out:
            out[key] = {
                "Data date": data_date,
                "Ticker": ticker,
                "Alert": alert,
                "Price": price,
                "Target": target,
                "Detail": detail,
                "Source": source,
            }

    for w in watch_rows or []:
        ticker = str(w.get("ticker") or "").strip().upper().replace(".", "-")
        target = _num(w.get("target"))
        if not ticker or not math.isfinite(target) or target <= 0:
            continue
        row = latest_rows.get(ticker) or {}
        px_row = prices.get(ticker) or {}
        price = _num(row.get("Price"))
        date_txt = str(row.get("saved_utc") or "").strip()
        source = "latest saved scan"
        if not math.isfinite(price) or price <= 0:
            price = _num(px_row.get("price"))
            date_txt = str(px_row.get("date") or "").strip()
            source = str(px_row.get("source") or "saved price")
        if math.isfinite(price) and price > 0:
            if price <= target:
                add(ticker, "Target hit", round(price, 2), round(target, 2),
                    f"${price:,.2f} is at or below target ${target:,.2f}",
                    source, date_txt or "date unknown")
        if row:
            now_status = _status(row)
            prev = prev_rows.get(ticker)
            prev_status = _status(prev) if prev else ""
            if "IN BUY ZONE" in now_status and "IN BUY ZONE" not in prev_status:
                label = "In buy zone (first scan)" if not prev else "Entered buy zone"
                add(ticker, label, round(price, 2) if math.isfinite(price) else float("nan"),
                    round(target, 2),
                    f"Status {now_status} in the latest saved scan",
                    "latest saved scan", date_txt or "date unknown")
            now_flag = _flag(row)
            prev_flag = _flag(prev) if prev else ""
            if now_flag and now_flag != prev_flag:
                add(ticker, "New 8-K flag", round(price, 2) if math.isfinite(price) else float("nan"),
                    round(target, 2), now_flag[:240],
                    "latest saved scan", date_txt or "date unknown")
    return sorted(out.values(), key=lambda r: (r["Data date"], r["Ticker"], r["Alert"]), reverse=True)


def alerts_frame(alerts: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(alerts or [], columns=ALERT_COLUMNS)


def format_report(alerts: list[dict], latest_date: str = "", previous_date: str = "",
                  watch_count: int = 0, written: str = "") -> str:
    """Markdown report. It always names the data date and the watchlist size."""
    written = written or pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Watchlist end-of-day check",
        "",
        f"Written {written}. Context only: this never changes a score, rank, buy zone, "
        "alert rule or the frozen forward record.",
        "",
        f"- Watchlist names checked: **{watch_count}**",
        f"- Latest saved scan date: **{latest_date or 'date unknown'}**",
        f"- Previous saved scan date: **{previous_date or 'none saved'}**",
        "",
    ]
    if not watch_count:
        lines.append("No watchlist is set. Put your list in the `MY_WATCHLIST_JSON` secret "
                     "or pass `--watchlist` to this tool, then run it again.")
        return "\n".join(lines) + "\n"
    if not alerts:
        lines.append("No alerts right now. A blank price is never a hit; a target hit needs "
                     "a dated price at or below your target.")
        return "\n".join(lines) + "\n"
    lines += [
        "| Data date | Ticker | Alert | Price | Target | Detail | Source |",
        "|---|---|---|---:|---:|---|---|",
    ]
    for r in alerts:
        price = r.get("Price")
        target = r.get("Target")
        p_txt = f"${price:,.2f}" if isinstance(price, (int, float)) and math.isfinite(price) else "—"
        t_txt = f"${target:,.2f}" if isinstance(target, (int, float)) and math.isfinite(target) else "—"
        detail = str(r.get("Detail") or "").replace("|", "/").replace("\n", " ")[:240]
        lines.append(f"| {r.get('Data date', '')} | {r.get('Ticker', '')} | {r.get('Alert', '')} | "
                     f"{p_txt} | {t_txt} | {detail} | {r.get('Source', '')} |")
    lines += ["", "A target hit is your own price, not a buy signal. A buy-zone entry is the "
              "app's frozen label, not a promise. Check the filing and the data date before you act."]
    return "\n".join(lines) + "\n"


def latest_saved_scans(root: Path = ROOT, count: int = 2) -> list[tuple[str, pd.DataFrame]]:
    """Newest saved scans from cache/scans/index.csv, newest first."""
    idx_path = Path(root) / "cache" / "scans" / "index.csv"
    if not idx_path.exists():
        return []
    try:
        idx = pd.read_csv(idx_path)
    except Exception:
        return []
    if idx.empty or "file" not in idx.columns or "saved_utc" not in idx.columns:
        return []
    idx = idx.sort_values("saved_utc", ascending=False)
    out = []
    base = idx_path.parent
    for _, row in idx.head(max(1, int(count))).iterrows():
        path = base / str(row["file"])
        try:
            if not path.exists():
                continue
            df = pd.read_csv(path)
        except Exception:
            continue
        out.append((str(row["saved_utc"]), df))
    return out


def saved_price_lookup(root: Path = ROOT, tickers: list[str] | None = None) -> dict:
    """Latest saved close and date for watchlist tickers, using saved files only."""
    out: dict[str, dict] = {}
    if not tickers:
        return out
    if str(Path(__file__).resolve().parent) not in sys.path:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import stock_changes as sc
    except Exception:
        return out
    for ticker in tickers:
        try:
            hist, src = sc.load_price_history(
                str(ticker), allow_network=False, cache_dir=Path(root) / "cache")
            if hist is None or len(hist) == 0:
                continue
            row = hist.iloc[-1]
            date_txt = str(pd.Timestamp(row.get("date")).date())
            out[str(ticker).upper()] = {
                "price": float(row.get("close")),
                "date": date_txt,
                "source": str(src or "saved price file"),
            }
        except Exception:
            continue
    return out


def parse_watchlist_file(path: str | None = None) -> list[dict]:
    if path:
        raw = Path(path).read_text()
    else:
        raw = os.environ.get("MY_WATCHLIST_JSON", "[]")
    if not raw.strip():
        return []
    helper_path = str(Path(__file__).resolve().parent)
    if helper_path not in sys.path:
        sys.path.insert(0, helper_path)
    import watchlist as wl
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return wl.parse_json(raw)
    except ValueError:
        pass
    rows, _ = wl.parse_watchlist(raw)
    return rows


def run(root: Path = ROOT, watch_rows: list[dict] | None = None) -> tuple[str, list[dict]]:
    """Build the report text from saved files. No network, no file writes."""
    rows = watch_rows if watch_rows is not None else parse_watchlist_file()
    scans = latest_saved_scans(root, 2)
    latest_date = scans[0][0] if scans else ""
    previous_date = scans[1][0] if len(scans) > 1 else ""
    latest = scans[0][1] if scans else pd.DataFrame()
    previous = scans[1][1] if len(scans) > 1 else pd.DataFrame()
    prices = saved_price_lookup(root, [str(r.get("ticker", "")).upper() for r in rows])
    alerts = build_alerts(rows, latest, previous, prices)
    report = format_report(alerts, latest_date, previous_date, len(rows))
    return report, alerts


def _check() -> int:
    latest = pd.DataFrame([
        {"Ticker": "AAA", "Price": 90.0, "Status": "IN BUY ZONE", "8-K Red Flags": "",
         "saved_utc": "2026-12-28T23:19:34Z"},
        {"Ticker": "BBB", "Price": 120.0, "Status": "IN BUY ZONE", "8-K Red Flags": "Going concern",
         "saved_utc": "2026-12-28T23:19:34Z"},
        {"Ticker": "CCC", "Price": float("nan"), "Status": "Watch", "8-K Red Flags": "",
         "saved_utc": "2026-12-28T23:19:34Z"},
    ])
    previous = pd.DataFrame([
        {"Ticker": "AAA", "Price": 95.0, "Status": "Watch", "8-K Red Flags": ""},
        {"Ticker": "BBB", "Price": 118.0, "Status": "IN BUY ZONE", "8-K Red Flags": ""},
    ])
    watch = [
        {"ticker": "AAA", "target": 100.0, "note": ""},
        {"ticker": "BBB", "target": 100.0, "note": ""},
        {"ticker": "CCC", "target": 50.0, "note": ""},
        {"ticker": "DDD", "target": 10.0, "note": ""},
    ]
    prices = {"DDD": {"price": 9.5, "date": "2026-12-31", "source": "saved price file"}}
    got = build_alerts(watch, latest, previous, prices)
    by = {(r["Ticker"], r["Alert"]): r for r in got}
    assert ("AAA", "Target hit") in by and by[("AAA", "Target hit")]["Price"] == 90.0
    assert ("AAA", "Entered buy zone") in by
    assert ("BBB", "Target hit") not in by
    assert ("BBB", "Entered buy zone") not in by
    assert ("BBB", "New 8-K flag") in by
    assert ("CCC", "Target hit") not in by  # missing price is never a hit
    assert ("DDD", "Target hit") in by and by[("DDD", "Target hit")]["Data date"] == "2026-12-31"
    text = format_report(got, "2026-12-28", "2026-12-21", 4)
    assert "2026-12-28" in text and "AAA" in text and "Watchlist names checked: **4**" in text
    empty = format_report([], "", "", 0)
    assert "No watchlist is set" in empty
    clean = format_report([], "2026-12-28", "", 2)
    assert "No alerts right now" in clean
    print("watchlist_alerts: PASS (target hits, buy-zone entries, 8-K flags, missing prices, data date)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="self-test, no files read")
    ap.add_argument("--write", action="store_true", help="write reports/watchlist_alerts.md")
    ap.add_argument("--watchlist", default=None, help="JSON list or text file of ticker target lines")
    args = ap.parse_args()
    if args.check:
        return _check()
    rows = parse_watchlist_file(args.watchlist)
    report, alerts = run(ROOT, rows)
    print(report)
    if args.write:
        REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report)
        print(f"Wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
