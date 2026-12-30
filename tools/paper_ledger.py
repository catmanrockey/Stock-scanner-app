#!/usr/bin/env python3
"""Local paper-trading ledger for saved Stock Genie alerts.

This is a free, offline-first simulator. It never places a real order and it
never changes a score, rank, bucket or buy zone. It reads alerts from
`cache/scan_log.csv` and `cache/sell_log.csv`, fills at the first daily open
after the signal, and uses the repo's written 0.05% slippage rule through
`tools/system_metrics.py`.

Files under `cache/paper/` (kept in git so the forward record survives a run):
    orders.csv  one row per simulated order
    fills.csv   one row per filled order
    runs.csv    one row per ledger update

A 30-day forward record needs 30 calendar days of new alerts. Until then the
report says "Too early". Backfilled alerts are marked is_replay=true.

Usage:
    python tools/paper_ledger.py --record
    python tools/paper_ledger.py --update --limit 2
    python tools/paper_ledger.py --report
    python tools/paper_ledger.py --check
"""
from __future__ import annotations

import argparse
import datetime as dt
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from system_metrics import next_open_fill  # noqa: E402
from quality_status import apply_quality_status, buy_alert_mask, enrich_from_archive  # noqa: E402

CACHE = ROOT / "cache"
PAPER_DIR = CACHE / "paper"
SCAN_LOG = CACHE / "scan_log.csv"
SELL_LOG = CACHE / "sell_log.csv"
SCANS_INDEX = CACHE / "scans" / "index.csv"
REPORT = ROOT / "reports" / "paper_ledger.md"

UTC = dt.timezone.utc
ET = ZoneInfo("America/New_York")
SLIPPAGE_PCT = 0.05
EARLIEST_HONEST_DATE = dt.date(2027, 1, 14)
MIN_FORWARD_DAYS = 30

ORDER_COLUMNS = [
    "order_id", "alert_id", "source", "signal_date", "signal_at_utc",
    "signal_at_estimated", "scan_slot", "ticker", "side", "qty", "notional",
    "signal_price", "order_type", "submitted_at_utc", "recorded_at_utc",
    "fill_at_utc", "next_open", "fill_price", "slippage_bps",
    "model_slippage_bps", "latency_seconds", "latency_trading_bars",
    "status", "data_source", "is_replay", "note",
]
FILL_COLUMNS = [
    "order_id", "alert_id", "ticker", "side", "signal_date", "signal_at_utc",
    "signal_at_estimated", "fill_at_utc", "next_open", "fill_price",
    "signal_price", "slippage_bps", "model_slippage_bps", "latency_seconds",
    "latency_trading_bars", "data_source", "is_replay", "note",
]
RUN_COLUMNS = [
    "run_utc", "event", "source", "orders_added", "orders_total",
    "orders_attempted", "fills_added", "filled_total", "no_fill",
    "fetch_error", "limit", "note",
]


# ---------------------------------------------------------------- file helpers
def _now_utc(now: dt.datetime | None = None) -> dt.datetime:
    if now is None:
        return dt.datetime.now(UTC).replace(microsecond=0)
    if now.tzinfo is None:
        return now.replace(tzinfo=UTC, microsecond=0)
    return now.astimezone(UTC).replace(microsecond=0)


def _iso(when: dt.datetime) -> str:
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_utc(value) -> dt.datetime | None:
    ts = pd.to_datetime(value, errors="coerce", utc=True)
    if pd.isna(ts):
        return None
    return ts.to_pydatetime().astimezone(UTC)


def _clean_ticker(value) -> str:
    text = str(value or "").strip().upper()
    if text in ("", "NAN", "NONE"):
        return ""
    return text.replace(".", "-")


def _read_table(path: Path) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return pd.DataFrame()
    try:
        # Object dtype, not pandas' string dtype: the ledger updates numeric
        # cells in place after reading, and a string column rejects a float.
        return pd.read_csv(path, dtype=str, keep_default_na=False).astype(object)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame()


def _atomic_csv(frame: pd.DataFrame, path: Path, columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = frame.reindex(columns=columns).copy()
    tmp = path.with_name(path.name + ".part")
    out.to_csv(tmp, index=False, lineterminator="\n")
    os.replace(tmp, path)


def _atomic_text(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _load_orders(paper_dir: Path | None = None) -> pd.DataFrame:
    d = _read_table(Path(paper_dir or PAPER_DIR) / "orders.csv")
    return d.reindex(columns=ORDER_COLUMNS) if not d.empty else pd.DataFrame(columns=ORDER_COLUMNS)


def _load_fills(paper_dir: Path | None = None) -> pd.DataFrame:
    d = _read_table(Path(paper_dir or PAPER_DIR) / "fills.csv")
    return d.reindex(columns=FILL_COLUMNS) if not d.empty else pd.DataFrame(columns=FILL_COLUMNS)


def _load_runs(paper_dir: Path | None = None) -> pd.DataFrame:
    d = _read_table(Path(paper_dir or PAPER_DIR) / "runs.csv")
    return d.reindex(columns=RUN_COLUMNS) if not d.empty else pd.DataFrame(columns=RUN_COLUMNS)


def _write_fills(orders: pd.DataFrame, paper_dir: Path) -> None:
    filled = orders[orders["fill_price"].astype(str).str.strip().ne("")
                    & orders["status"].astype(str).str.strip().eq("filled")].copy()
    if filled.empty:
        out = pd.DataFrame(columns=FILL_COLUMNS)
    else:
        out = filled.reindex(columns=[
            "order_id", "alert_id", "ticker", "side", "signal_date",
            "signal_at_utc", "signal_at_estimated", "fill_at_utc", "next_open",
            "fill_price", "signal_price", "slippage_bps",
            "model_slippage_bps", "latency_seconds", "latency_trading_bars",
            "data_source", "is_replay", "note",
        ]).copy()
    _atomic_csv(out, paper_dir / "fills.csv", FILL_COLUMNS)


def _append_run(paper_dir: Path, run: dict) -> None:
    old = _load_runs(paper_dir)
    row = pd.DataFrame([{c: run.get(c, "") for c in RUN_COLUMNS}], columns=RUN_COLUMNS)
    new = pd.concat([old, row], ignore_index=True) if not old.empty else row
    _atomic_csv(new, paper_dir / "runs.csv", RUN_COLUMNS)


# --------------------------------------------------------------- alert parsing
def _signal_index(index_path: Path) -> dict[str, tuple[str, str]]:
    """One exact saved UTC per signal date when the index has no ambiguity."""
    out: dict[str, tuple[str, str]] = {}
    x = _read_table(index_path)
    if x.empty or "saved_utc" not in x.columns:
        return out
    times = pd.to_datetime(x["saved_utc"], errors="coerce", utc=True)
    by_day: dict[str, list[tuple[str, str]]] = {}
    for i, row in x.iterrows():
        ts = times.loc[i]
        if pd.isna(ts):
            continue
        when = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
        slot = str(row.get("slot", "")).strip()
        by_day.setdefault(ts.strftime("%Y-%m-%d"), []).append((when, slot))
    for day, values in by_day.items():
        unique_times = {v[0] for v in values}
        if len(unique_times) == 1:
            slot = next((v[1] for v in values if v[1]), "")
            out[day] = (next(iter(unique_times)), slot)
    return out


def _date_text(value) -> str:
    ts = pd.to_datetime(value, errors="coerce")
    if pd.isna(ts):
        return ""
    return ts.strftime("%Y-%m-%d")


def _action_slug(value) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return text or "sell"


def _signal_fields(day: str, exact: dict[str, tuple[str, str]]) -> tuple[str, bool, str]:
    if day in exact:
        when, slot = exact[day]
        return when, False, slot
    # Date-only signal: use the end of that UTC day so a same-day open cannot
    # look ahead of an unknown signal time.
    return f"{day}T23:59:59Z", True, ""


def _new_order(order_id: str, alert_id: str, source: str, day: str,
               signal_at_utc: str, estimated: bool, scan_slot: str,
               ticker: str, side: str, price: float, recorded_at: str,
               is_replay: bool) -> dict:
    note_parts = ["replay seed" if is_replay else "forward alert"]
    if estimated:
        note_parts.append("date-only signal time; end-of-day UTC used")
    return {
        "order_id": order_id, "alert_id": alert_id, "source": source,
        "signal_date": day, "signal_at_utc": signal_at_utc,
        "signal_at_estimated": str(bool(estimated)).lower(),
        "scan_slot": scan_slot, "ticker": ticker, "side": side, "qty": 1,
        "notional": round(float(price), 6), "signal_price": round(float(price), 6),
        "order_type": "market_next_open", "submitted_at_utc": signal_at_utc,
        "recorded_at_utc": recorded_at, "fill_at_utc": "", "next_open": "",
        "fill_price": "", "slippage_bps": "", "model_slippage_bps": "",
        "latency_seconds": "", "latency_trading_bars": "", "status": "recorded",
        "data_source": "", "is_replay": str(bool(is_replay)).lower(),
        "note": "; ".join(note_parts),
    }


# ---------------------------------------------------------------------- record
def record(scan_log_path: Path | None = None, sell_log_path: Path | None = None,
           index_path: Path | None = None, paper_dir: Path | None = None,
           now: dt.datetime | None = None,
           scan_dir: Path | None = None) -> dict:
    """Add new buy and sell alerts to the local ledger. Safe to run again."""
    scan_log_path = Path(scan_log_path or SCAN_LOG)
    sell_log_path = Path(sell_log_path or SELL_LOG)
    index_path = Path(index_path or SCANS_INDEX)
    paper_dir = Path(paper_dir or PAPER_DIR)
    paper_dir.mkdir(parents=True, exist_ok=True)

    when = _now_utc(now)
    recorded_at = _iso(when)
    old_orders = _load_orders(paper_dir)
    old_runs = _load_runs(paper_dir)
    prior_record = (not old_runs.empty
                    and old_runs.get("event", pd.Series(dtype=str)).astype(str).eq("record").any())
    is_replay = not prior_record
    existing_ids = set(old_orders["order_id"].astype(str)) if not old_orders.empty else set()
    exact = _signal_index(index_path)
    seen_counts: dict[str, int] = {}
    new_rows: list[dict] = []
    skipped = 0

    def next_id(base: str) -> str:
        seen_counts[base] = seen_counts.get(base, 0) + 1
        n = seen_counts[base]
        return base if n == 1 else f"{base}-{n}"

    buys = _read_table(scan_log_path)
    if not buys.empty and {"Date", "Ticker"} <= set(buys.columns):
        # A scoring-version change can leave the same alert twice on one day.
        # Keep the newest version, or one buy becomes two paper orders.
        if "Version" in buys.columns:
            def _version_key(v):
                nums = [int(x) for x in re.findall(r"\d+", str(v))]
                return tuple((nums + [0, 0, 0])[:3])
            buys = (buys.assign(_vk=buys["Version"].map(_version_key))
                    .sort_values("_vk")
                    .drop_duplicates(["Date", "Ticker"], keep="last")
                    .drop(columns="_vk"))
        else:
            buys = buys.drop_duplicates(["Date", "Ticker"], keep="last")
    if not buys.empty:
        # The same guard as the app, with risk evidence from the complete saved
        # scan for each day: only a valid guarded buy becomes an order.
        buys = apply_quality_status(enrich_from_archive(buys, scans_dir=scan_dir))
        eligible = buy_alert_mask(buys)
        for idx, row in buys.iterrows():
            if not bool(eligible.loc[idx]):
                continue
            day = _date_text(row.get("Date", ""))
            ticker = _clean_ticker(row.get("Ticker", ""))
            price = pd.to_numeric(pd.Series([row.get("Price", "")]), errors="coerce").iloc[0]
            if not day or not ticker or not math.isfinite(float(price)) or float(price) <= 0:
                skipped += 1
                continue
            rank_txt = str(row.get("Rank", "")).strip()
            try:
                rank = str(int(float(rank_txt)))
            except (TypeError, ValueError):
                rank = rank_txt or "0"
            base = f"buy-{day}-{rank}-{ticker}"
            order_id = next_id(base)
            if order_id in existing_ids:
                continue
            signal_at, estimated, slot = _signal_fields(day, exact)
            new_rows.append(_new_order(order_id, order_id, "scan_log_core_quality",
                                       day, signal_at, estimated, slot, ticker,
                                       "buy", float(price), recorded_at, is_replay))
            existing_ids.add(order_id)

    sells = _read_table(sell_log_path)
    if not sells.empty and {"Date", "Ticker"} <= set(sells.columns):
        sells = sells.drop_duplicates(["Date", "Ticker"], keep="last")
    if not sells.empty:
        for _, row in sells.iterrows():
            day = _date_text(row.get("Date", ""))
            ticker = _clean_ticker(row.get("Ticker", ""))
            price = pd.to_numeric(pd.Series([row.get("Price", "")]), errors="coerce").iloc[0]
            if not day or not ticker or not math.isfinite(float(price)) or float(price) <= 0:
                skipped += 1
                continue
            action = str(row.get("Action", "")).strip()
            base = f"sell-{day}-{ticker}-{_action_slug(action)}"
            order_id = next_id(base)
            if order_id in existing_ids:
                continue
            signal_at, estimated, slot = _signal_fields(day, exact)
            new_rows.append(_new_order(order_id, order_id, "sell_log", day,
                                       signal_at, estimated, slot, ticker, "sell",
                                       float(price), recorded_at, is_replay))
            existing_ids.add(order_id)

    new_df = pd.DataFrame(new_rows, columns=ORDER_COLUMNS)
    all_orders = (pd.concat([old_orders, new_df], ignore_index=True)
                  if not old_orders.empty else new_df)
    all_orders = all_orders.reindex(columns=ORDER_COLUMNS)
    _atomic_csv(all_orders, paper_dir / "orders.csv", ORDER_COLUMNS)
    _write_fills(all_orders, paper_dir)
    run = {
        "run_utc": recorded_at, "event": "record",
        "source": "scan_log_core_quality+sell_log",
        "orders_added": len(new_df), "orders_total": len(all_orders),
        "orders_attempted": 0, "fills_added": 0,
        "filled_total": int(all_orders["status"].astype(str).eq("filled").sum()),
        "no_fill": 0, "fetch_error": 0, "limit": "",
        "note": (("no new alerts" if len(new_df) == 0 else
                  ("replay seed" if is_replay else "new forward alerts"))
                 + (f"; skipped {skipped} invalid rows" if skipped else "")),
    }
    _append_run(paper_dir, run)
    return {"added": int(len(new_df)), "total": int(len(all_orders)),
            "replay": bool(is_replay), "skipped": int(skipped),
            "orders": all_orders}


# ---------------------------------------------------------------------- update
def _session_utc(day: dt.date, hour: int, minute: int) -> dt.datetime:
    return dt.datetime(day.year, day.month, day.day, hour, minute,
                       tzinfo=ET).astimezone(UTC)


def _bar_table(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    d = frame.copy()
    if "datetime" not in d.columns:
        if isinstance(d.index, pd.DatetimeIndex):
            d = d.reset_index().rename(columns={d.index.name or "index": "datetime"})
        else:
            return pd.DataFrame()
    ts = pd.to_datetime(d["datetime"], errors="coerce")
    d["date"] = ts.dt.date
    if "open" not in d.columns:
        return pd.DataFrame()
    d["open"] = pd.to_numeric(d["open"], errors="coerce")
    d = d.dropna(subset=["date", "open"])
    d = d[d["open"] > 0]
    d = d.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
    if d.empty:
        return d
    d["open_utc"] = [_session_utc(x, 9, 30) for x in d["date"]]
    d["close_utc"] = [_session_utc(x, 16, 0) for x in d["date"]]
    return d


def _pick_fill_bar(bars: pd.DataFrame | None, signal_dt: dt.datetime) -> dict | None:
    """First daily bar whose open is after the signal, plus bar-count latency."""
    d = _bar_table(bars)
    if d.empty:
        return None
    eligible = d[d["open_utc"] > signal_dt]
    if eligible.empty:
        return None
    fill = eligible.iloc[0]
    fill_idx = int(eligible.index[0])
    prior = d[d["close_utc"] <= signal_dt]
    prior_idx = int(prior.index[-1]) if not prior.empty else -1
    bars_waited = fill_idx - prior_idx if prior_idx >= 0 else fill_idx + 1
    return {
        "fill_at_utc": _iso(fill["open_utc"]),
        "next_open": float(fill["open"]),
        "latency_trading_bars": int(bars_waited),
    }


def _fetch_daily_bars(ticker: str) -> tuple[pd.DataFrame | None, str]:
    try:
        import ohlcv
        # A forward fill needs the newest daily bar. A saved file can be old,
        # so ask Yahoo again; a network error stays a fetch_error for a retry.
        got = ohlcv.fetch_ohlcv(ticker, period="max", refresh=True)
        if not got.get("ok"):
            error = str(got.get("error", "unknown error"))
            # A valid symbol with no history has no bar to fill. A network or
            # data error is different: keep it as fetch_error and retry later.
            if "no history" in error.lower():
                return pd.DataFrame(columns=["datetime", "open"]), "Yahoo returned no history"
            return None, f"fetch failed: {error}"
        bars = ohlcv.load_daily(ticker)
        if bars is None or bars.empty:
            return None, "fetch failed: no daily bars"
        return bars, str(got.get("source") or ohlcv.SOURCE)
    except Exception as exc:  # network or data error: retry on a later update
        return None, f"fetch failed: {type(exc).__name__}: {exc}"


def update(paper_dir: Path | None = None, limit: int = 0,
           now: dt.datetime | None = None, fetch_bars_fn=None) -> dict:
    """Fill unfilled orders at the first daily open after their signal."""
    paper_dir = Path(paper_dir or PAPER_DIR)
    when = _now_utc(now)
    orders = _load_orders(paper_dir)
    counts = {"orders_attempted": 0, "filled": 0, "no_fill": 0,
              "fetch_error": 0, "error": 0, "total": int(len(orders))}
    if orders.empty:
        _atomic_csv(pd.DataFrame(columns=ORDER_COLUMNS), paper_dir / "orders.csv", ORDER_COLUMNS)
        _atomic_csv(pd.DataFrame(columns=FILL_COLUMNS), paper_dir / "fills.csv", FILL_COLUMNS)
        return counts

    orders = orders.copy()
    open_mask = (orders["status"].astype(str).str.strip().ne("filled")
                 & orders["fill_price"].astype(str).str.strip().eq(""))
    open_idx = list(orders.index[open_mask])
    if limit and limit > 0:
        open_idx = open_idx[:int(limit)]
    counts["orders_attempted"] = len(open_idx)
    bar_cache: dict[str, tuple[pd.DataFrame | None, str]] = {}
    fetch = fetch_bars_fn or _fetch_daily_bars

    for idx in open_idx:
        row = orders.loc[idx]
        ticker = _clean_ticker(row.get("ticker", ""))
        if not ticker:
            orders.at[idx, "status"] = "error"
            orders.at[idx, "note"] = "empty ticker"
            counts["error"] += 1
            continue
        if ticker not in bar_cache:
            try:
                bars, source = fetch(ticker)
            except Exception as exc:
                bars, source = None, f"fetch failed: {type(exc).__name__}: {exc}"
            bar_cache[ticker] = (bars, source)
        bars, source = bar_cache[ticker]
        if bars is None:
            orders.at[idx, "status"] = "fetch_error"
            orders.at[idx, "note"] = str(source)
            counts["fetch_error"] += 1
            continue
        signal_dt = _parse_utc(row.get("signal_at_utc", ""))
        signal_price = pd.to_numeric(pd.Series([row.get("signal_price", "")]),
                                     errors="coerce").iloc[0]
        side = str(row.get("side", "")).strip().lower()
        if (signal_dt is None or not math.isfinite(float(signal_price))
                or float(signal_price) <= 0 or side not in ("buy", "sell")):
            orders.at[idx, "status"] = "error"
            orders.at[idx, "note"] = "bad signal time, price or side"
            counts["error"] += 1
            continue
        pick = _pick_fill_bar(bars, signal_dt)
        if pick is None:
            orders.at[idx, "status"] = "no_fill"
            orders.at[idx, "note"] = "no daily bar after signal timestamp"
            counts["no_fill"] += 1
            continue
        got = next_open_fill(float(signal_price), float(pick["next_open"]),
                             side, SLIPPAGE_PCT)
        if not got.get("ok"):
            orders.at[idx, "status"] = "error"
            orders.at[idx, "note"] = str(got.get("error") or "fill rule failed")
            counts["error"] += 1
            continue
        fill_price = float(got["fill"])
        fill_dt = _parse_utc(pick["fill_at_utc"])
        if fill_dt is None:
            orders.at[idx, "status"] = "error"
            orders.at[idx, "note"] = "bad fill timestamp"
            counts["error"] += 1
            continue
        if side == "buy":
            slip_bps = (fill_price / float(signal_price) - 1.0) * 10000.0
        else:
            slip_bps = (float(signal_price) - fill_price) / float(signal_price) * 10000.0
        latency = (fill_dt - signal_dt).total_seconds()
        orders.at[idx, "fill_at_utc"] = pick["fill_at_utc"]
        orders.at[idx, "next_open"] = round(float(pick["next_open"]), 6)
        orders.at[idx, "fill_price"] = round(fill_price, 6)
        orders.at[idx, "slippage_bps"] = round(slip_bps, 4)
        orders.at[idx, "model_slippage_bps"] = round(float(got["slippage_pct"]) * 100.0, 4)
        orders.at[idx, "latency_seconds"] = round(latency, 3)
        orders.at[idx, "latency_trading_bars"] = pick["latency_trading_bars"]
        orders.at[idx, "data_source"] = str(source or "Yahoo Finance daily OHLCV")
        orders.at[idx, "status"] = "filled"
        orders.at[idx, "note"] = ("fill at first daily open after signal; "
                                   "0.05% modeled slippage")
        counts["filled"] += 1

    orders = orders.reindex(columns=ORDER_COLUMNS)
    _atomic_csv(orders, paper_dir / "orders.csv", ORDER_COLUMNS)
    _write_fills(orders, paper_dir)
    filled_total = int(orders["status"].astype(str).eq("filled").sum())
    run = {
        "run_utc": _iso(when), "event": "update", "source": "daily bars",
        "orders_added": 0, "orders_total": len(orders),
        "orders_attempted": counts["orders_attempted"],
        "fills_added": counts["filled"], "filled_total": filled_total,
        "no_fill": counts["no_fill"], "fetch_error": counts["fetch_error"],
        "limit": int(limit or 0), "note": "local simulator; no real orders",
    }
    _append_run(paper_dir, run)
    counts["total"] = int(len(orders))
    return counts


# ---------------------------------------------------------------------- report
def _latency_lines(filled: pd.DataFrame) -> list[str]:
    if filled.empty:
        return ["Latency: no fills yet."]
    lines = []
    estimated = filled["signal_at_estimated"].astype(str).str.lower().eq("true")
    for label, subset in (("Exact signal timestamps", filled[~estimated]),
                          ("Estimated signal timestamps", filled[estimated])):
        if subset.empty:
            lines.append(f"- {label}: n=0.")
            continue
        sec = pd.to_numeric(subset["latency_seconds"], errors="coerce").dropna()
        bars = pd.to_numeric(subset["latency_trading_bars"], errors="coerce").dropna()
        if sec.empty or bars.empty:
            lines.append(f"- {label}: n=0 with usable latency.")
            continue
        lines.append(
            f"- {label}: n={len(sec)}, median={float(np.median(sec)):.1f} s "
            f"(p95={float(np.percentile(sec, 95)):.1f} s); "
            f"median={float(np.median(bars)):.1f} bars "
            f"(p95={float(np.percentile(bars, 95)):.1f} bars)."
        )
    if estimated.any():
        lines.append("- Estimated signal times are date-only and use end-of-day "
                     "UTC; their latency is not a true signal-to-fill clock.")
    return lines


def build_report(paper_dir: Path | None = None, as_of: dt.date | None = None) -> str:
    """Build the paper-ledger report text without writing a file."""
    paper_dir = Path(paper_dir or PAPER_DIR)
    orders = _load_orders(paper_dir)
    today = as_of or dt.date.today()
    total = len(orders)
    if total:
        status = orders["status"].astype(str)
        filled = orders[orders["fill_price"].astype(str).str.strip().ne("")
                        & status.eq("filled")].copy()
        replay_mask = orders["is_replay"].astype(str).str.lower().eq("true")
        replay_n = int(replay_mask.sum())
        forward = orders[~replay_mask]
        forward_n = int(len(forward))
    else:
        filled = orders.copy()
        replay_n = 0
        forward_n = 0
        status = pd.Series(dtype=str)

    fill_n = int(len(filled))
    fill_rate = (100.0 * fill_n / total) if total else 0.0
    attempted_n = (total - int(status.eq("recorded").sum())) if total else 0
    attempted_rate = (100.0 * fill_n / attempted_n) if attempted_n else 0.0
    forward_dates = pd.to_datetime(forward["signal_date"], errors="coerce").dt.date.dropna() if forward_n else pd.Series(dtype=object)
    first_forward = min(forward_dates) if len(forward_dates) else None
    days_elapsed = max(0, (today - first_forward).days) if first_forward else 0
    ready = (first_forward is not None and days_elapsed >= MIN_FORWARD_DAYS
             and today >= EARLIEST_HONEST_DATE)
    if ready:
        clock_line = (f"**Day 30 reached.** {days_elapsed} days elapsed since the "
                      f"first forward order on {first_forward:%Y-%m-%d}.")
    elif first_forward is not None:
        due = first_forward + dt.timedelta(days=MIN_FORWARD_DAYS)
        clock_line = (f"**Too early.** {days_elapsed} of {MIN_FORWARD_DAYS} days "
                      f"elapsed since the first forward order on "
                      f"{first_forward:%Y-%m-%d}; earliest honest review is "
                      f"{max(due, EARLIEST_HONEST_DATE):%Y-%m-%d}.")
    else:
        earliest_possible = max(today + dt.timedelta(days=MIN_FORWARD_DAYS),
                                EARLIEST_HONEST_DATE)
        clock_line = (f"**Too early.** No forward orders recorded yet; the clock "
                      f"has not started. Earliest possible day 30 is "
                      f"{earliest_possible:%Y-%m-%d} if the first forward order "
                      "is recorded today.")
    if today < EARLIEST_HONEST_DATE and ready:
        ready = False
        clock_line = (f"**Too early.** The 30-day clock cannot end before "
                      f"{EARLIEST_HONEST_DATE:%Y-%m-%d}.")

    slip = pd.to_numeric(filled["slippage_bps"], errors="coerce").dropna() if not filled.empty else pd.Series(dtype=float)
    avg_slip = f"{float(slip.mean()):.2f} bps" if not slip.empty else "N/A"
    med_slip = f"{float(np.median(slip)):.2f} bps" if not slip.empty else "N/A"
    status_counts = ", ".join(f"{k}: {int(v)}" for k, v in status.value_counts().sort_index().items()) if total else "none"

    lines = [
        "# Local paper-trading ledger",
        "",
        f"Generated {today:%Y-%m-%d} from `cache/paper/`. This is a free local "
        "simulator, not a broker record. It places no real orders and does not "
        "change any score, rank, bucket or buy zone.",
        "",
        "## Status",
        "",
        f"- {clock_line}",
        f"- Orders: **{total}** ({replay_n} replay, {forward_n} forward). "
        f"Filled: **{fill_n}** ({fill_rate:.1f}% of all orders; "
        f"{attempted_rate:.1f}% of {attempted_n} attempted).",
        f"- Status counts: {status_counts}.",
        f"- Slippage vs signal price on filled orders: average {avg_slip}, "
        f"median {med_slip}. Positive means worse than the signal price.",
        "",
        "## Fill model",
        "",
        "Simulated fill at the first daily open after the signal timestamp, "
        "using `system_metrics.next_open_fill` with 0.05% slippage. Daily opens "
        "come from the free Yahoo daily OHLCV cache (`tools/ohlcv.py`). No live "
        "NBBO, queue position, market impact or partial fills are modeled. "
        "`signal_at_estimated=true` marks date-only signals; those use end-of-day "
        "UTC and their latency is not a true signal-to-fill clock.",
        "",
        "## Latency",
        "",
        *_latency_lines(filled),
        "",
        "## Files and commands",
        "",
        "- `cache/paper/orders.csv`: one row per simulated order.",
        "- `cache/paper/fills.csv`: one row per filled order.",
        "- `cache/paper/runs.csv`: update log.",
        "- Seed or add alerts: `.venv/bin/python tools/paper_ledger.py --record`",
        "- Fill open orders: `.venv/bin/python tools/paper_ledger.py --update` "
        "(add `--limit 2` to test on two orders)",
        "- Refresh this report: `.venv/bin/python tools/paper_ledger.py --report`",
        "- Offline tests: `.venv/bin/python tools/paper_ledger.py --check`",
        "",
    ]
    return "\n".join(lines)


def write_report(text: str | None = None, paper_dir: Path | None = None,
                 path: Path | None = None, as_of: dt.date | None = None) -> Path:
    body = text if text is not None else build_report(paper_dir=paper_dir, as_of=as_of)
    target = Path(path or REPORT)
    _atomic_text(body, target)
    return target


# ----------------------------------------------------------------------- check
def self_check() -> bool:
    """Offline checks with hand-worked buy, sell, fresh-order and clock cases."""
    try:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cache = base / "cache"
            paper = base / "paper"
            cache.mkdir(parents=True)
            scan = cache / "scan_log.csv"
            sells = cache / "sell_log.csv"
            index = cache / "index.csv"
            scans = base / "scans"
            scans.mkdir(parents=True)
            pd.DataFrame([{
                "Ticker": "MSFT", "Status": "IN BUY ZONE", "Bucket": "Core Quality",
                "Quality Score": 85, "Quality Gate": "PASS", "Price": 439.91,
                "Fair Value": 450.0, "Safe Buy / Stop": 450.0,
                "Action": "Hold / Accumulate",
                "Sell Reason": "Strong economic spread with valuation cushion at or near institutional accumulation levels.",
                "Gates": "PASS", "Accounting": "Clean", "ROIC Spread %": 10.0,
                "FCF/EV %": 5.0, "EV / EBIT": 15.0, "Interest Cov": 20.0,
                "Risk: RF %": 4.2, "Entity Type": "Corporation",
            }]).to_csv(scans / "2026-12-15_034413_slot1.csv", index=False)
            scan.write_text(
                "Date,Rank,Ticker,Price,Bucket,Status,Quality Score,Quality Gate,Safe Buy / Stop,Action,Sell Reason,Interest Cov,Gates,Accounting,FCF/EV %,EV / EBIT,ROIC Spread %\n"
                "2026-12-12,1,HIG,126.02,Core Quality,IN BUY ZONE,85,PASS,130,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n"
                "2026-12-15,2,MSFT,439.91,Core Quality,IN BUY ZONE,85,PASS,450,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n"
                "2026-12-12,3,OTHER,10.00,Tactical / Cyclical,IN BUY ZONE,85,PASS,12,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n"
                "2026-12-12,4,BAD,10.00,Core Quality,IN BUY ZONE,,PASS,12,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n"
                "2026-12-12,5,NOEVID,10.00,Core Quality,IN BUY ZONE,85,PASS,12,,,20,PASS,Clean,5.0,15.0,5.0\n"
                "2026-12-12,1,HIG,126.02,Core Quality,IN BUY ZONE,85,PASS,130,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n",
                encoding="utf-8",
            )
            sells.write_text(
                "Date,Ticker,Price,Action\n"
                "2026-12-12,JPM,302.9,Review / Exit Risk\n",
                encoding="utf-8",
            )
            index.write_text(
                "saved_utc,slot,names,buy_zone,median_score,file,bytes\n"
                "2026-12-15T03:44:13Z,slot1,505,21,42.7,x,1\n",
                encoding="utf-8",
            )
            first = record(scan, sells, index, paper, now=dt.datetime(2026, 12, 15, 12, tzinfo=UTC),
                           scan_dir=scans)
            assert first["added"] == 3 and first["total"] == 3, first
            assert first["replay"] is True
            assert not list(paper.glob("*.part")), "a partial file was left behind"
            orders = _load_orders(paper)
            assert len(orders) == 3 and orders["order_id"].is_unique
            assert orders["is_replay"].astype(str).str.lower().eq("true").all()
            by_id = orders.set_index("order_id")
            assert by_id.loc["buy-2026-12-12-1-HIG", "signal_at_estimated"] == "true"
            assert by_id.loc["buy-2026-12-12-1-HIG", "signal_at_utc"] == "2026-12-12T23:59:59Z"
            assert by_id.loc["buy-2026-12-15-2-MSFT", "signal_at_estimated"] == "false"
            assert by_id.loc["buy-2026-12-15-2-MSFT", "signal_at_utc"] == "2026-12-15T03:44:13Z"
            assert by_id.loc["sell-2026-12-12-JPM-review-exit-risk", "side"] == "sell"
            assert by_id.loc["sell-2026-12-12-JPM-review-exit-risk", "signal_at_estimated"] == "true"
            assert "OTHER" not in set(by_id["ticker"])
            assert "BAD" not in set(by_id["ticker"]), "a buy without a quality score was seeded"
            assert "NOEVID" not in set(by_id["ticker"]), "a buy without risk evidence was seeded"

            again = record(scan, sells, index, paper, now=dt.datetime(2026, 12, 15, 12, 5, tzinfo=UTC),
                           scan_dir=scans)
            assert again["added"] == 0 and len(_load_orders(paper)) == 3
            assert len(_load_fills(paper)) == 0

            bars = {
                "HIG": pd.DataFrame({"datetime": ["2026-12-11", "2026-12-14"],
                                     "open": [125.0, 126.55]}),
                "MSFT": pd.DataFrame({"datetime": ["2026-12-14", "2026-12-15"],
                                      "open": [441.0, 440.0]}),
                "JPM": pd.DataFrame({"datetime": ["2026-12-14"], "open": [300.0]}),
            }
            def fake_fetch(ticker):
                return bars.get(ticker), "test daily bars"
            up = update(paper, fetch_bars_fn=fake_fetch,
                        now=dt.datetime(2026, 12, 15, 12, 10, tzinfo=UTC))
            assert up["filled"] == 3 and up["no_fill"] == 0 and up["fetch_error"] == 0, up
            orders = _load_orders(paper).set_index("order_id")
            assert orders["status"].eq("filled").all()
            hig = orders.loc["buy-2026-12-12-1-HIG"]
            msft = orders.loc["buy-2026-12-15-2-MSFT"]
            jpm = orders.loc["sell-2026-12-12-JPM-review-exit-risk"]
            want_hig = round(126.55 * 1.0005, 6)
            want_msft = round(440.0 * 1.0005, 6)
            want_jpm = round(300.0 * 0.9995, 6)
            assert abs(float(hig["fill_price"]) - want_hig) < 1e-9
            assert abs(float(msft["fill_price"]) - want_msft) < 1e-9
            assert abs(float(jpm["fill_price"]) - want_jpm) < 1e-9
            assert hig["fill_at_utc"] == "2026-12-14T14:30:00Z"
            assert msft["fill_at_utc"] == "2026-12-15T14:30:00Z"
            assert jpm["fill_at_utc"] == "2026-12-14T14:30:00Z"
            assert abs(float(msft["latency_seconds"]) - 38747.0) < 1e-6
            assert int(msft["latency_trading_bars"]) == 1
            assert float(hig["slippage_bps"]) > 0 and float(jpm["slippage_bps"]) > 0
            assert float(msft["model_slippage_bps"]) == 5.0
            assert len(_load_fills(paper)) == 3

            up2 = update(paper, fetch_bars_fn=fake_fetch,
                         now=dt.datetime(2026, 12, 15, 12, 15, tzinfo=UTC))
            assert up2["filled"] == 0 and up2["orders_attempted"] == 0
            assert len(_load_fills(paper)) == 3

            # A signal during the US session skips that day's open and waits for
            # the next daily bar. The prior completed daily bar is the day before.
            mid = _pick_fill_bar(
                pd.DataFrame({"datetime": ["2026-12-15", "2026-12-16"],
                              "open": [100.0, 110.0]}),
                _parse_utc("2026-12-15T17:00:00Z"),
            )
            assert mid is not None and mid["fill_at_utc"] == "2026-12-16T14:30:00Z"
            assert mid["latency_trading_bars"] == 2
            assert _pick_fill_bar(pd.DataFrame({"datetime": ["2026-12-14"], "open": [10.0]}),
                                  _parse_utc("2026-12-15T03:44:13Z")) is None

            # New alerts after the first record are forward, even without an
            # exact clock time. A missing bar leaves status no_fill.
            with scan.open("a", encoding="utf-8") as fh:
                fh.write("2026-12-16,3,AAPL,100.00,Core Quality,IN BUY ZONE,85,PASS,110,Hold / Accumulate,Strong economic spread with valuation cushion at or near institutional accumulation levels.,20,PASS,Clean,5.0,15.0,5.0\n")
            with sells.open("a", encoding="utf-8") as fh:
                fh.write("2026-12-16,NOPE,5.0,Review / Exit Risk\n")
            fresh = record(scan, sells, index, paper, now=dt.datetime(2026, 12, 16, 12, tzinfo=UTC),
                           scan_dir=scans)
            assert fresh["added"] == 2 and fresh["total"] == 5 and fresh["replay"] is False
            orders = _load_orders(paper).set_index("order_id")
            assert orders.loc["buy-2026-12-16-3-AAPL", "is_replay"] == "false"
            assert orders.loc["buy-2026-12-16-3-AAPL", "signal_at_estimated"] == "true"
            assert orders.loc["buy-2026-12-12-1-HIG", "is_replay"] == "true"
            bars["AAPL"] = pd.DataFrame({"datetime": ["2026-12-17"], "open": [102.0]})
            bars["NOPE"] = pd.DataFrame({"datetime": ["2026-12-14"], "open": [5.0]})
            up3 = update(paper, fetch_bars_fn=fake_fetch,
                         now=dt.datetime(2026, 12, 17, 22, tzinfo=UTC))
            assert up3["filled"] == 1 and up3["no_fill"] == 1, up3
            orders = _load_orders(paper).set_index("order_id")
            assert orders.loc["buy-2026-12-16-3-AAPL", "status"] == "filled"
            assert orders.loc["sell-2026-12-16-NOPE-review-exit-risk", "status"] == "no_fill"
            assert len(_load_fills(paper)) == 4
            assert not list(paper.glob("*.part"))

            early = build_report(paper, as_of=dt.date(2026, 12, 17))
            assert "Too early" in early
            assert "4" in early and "80.0%" in early
            ready = build_report(paper, as_of=dt.date(2027, 1, 20))
            assert "Too early" not in ready and "Day 30 reached" in ready
            assert "Exact signal timestamps" in early and "Estimated signal timestamps" in early
            assert "No live NBBO" in early
        print("paper_ledger: all offline cases pass")
        return True
    except AssertionError as exc:
        print(f"paper_ledger: FAIL {exc}")
        return False


# ------------------------------------------------------------------------- CLI
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--record", action="store_true", help="add new saved alerts")
    group.add_argument("--update", action="store_true", help="fill open orders")
    group.add_argument("--report", action="store_true", help="write reports/paper_ledger.md")
    group.add_argument("--check", action="store_true", help="offline self-tests")
    ap.add_argument("--limit", type=int, default=0,
                    help="with --update, stop after this many orders (0 = all)")
    args = ap.parse_args()
    if args.check:
        return 0 if self_check() else 1
    if args.record:
        got = record()
        label = ("no new alerts" if got["added"] == 0 else
                 ("replay seed" if got["replay"] else "forward alerts"))
        print(f"paper ledger: {got['added']} orders added, {got['total']} total "
              f"({label})")
        return 0
    if args.update:
        got = update(limit=args.limit)
        print(f"paper ledger: attempted {got['orders_attempted']}, "
              f"filled {got['filled']}, no_fill {got['no_fill']}, "
              f"fetch_error {got['fetch_error']}, error {got['error']}; "
              f"{got['total']} total")
        return 0
    if args.report:
        body = build_report()
        target = write_report(body)
        print(body)
        print(f"wrote {target}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
