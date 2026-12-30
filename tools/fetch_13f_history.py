#!/usr/bin/env python3
"""Fetch and save tracked big-investor 13F history for the biweekly refresh.

The saved smart-money files cover only the latest quarter (plus one prior share
change). This tool keeps a compact multi-quarter history for the 30 managers in
tools/smart_money.py using SEC EDGAR Form 13F-HR filings (free, no API key).

Outputs (both compact, gzip CSV):
  data/investor_13f_history.csv.gz
      One row per manager, period, ticker and option type. Covers all mapped
      US-listed stock and option positions. Includes shares, reported value,
      weight, reported price per share at quarter end, filed date and form.
  data/investor_trade_outcomes.csv.gz
      One row per meaningful trade (>= $1m by default) between two consecutive
      reported quarters: NEW, ADD, TRIM or SELL. Includes report-date forward
      returns and excess return versus the Fama-French US market (percent).
      Report-date returns are from quarter end; they are NOT filing-date
      returns and NOT purchase prices. A 13F has no cost basis and no shorts.

Raw filing JSON is cached under cache/smart_money/history_raw/ (ignored by
git). A legacy raw folder from the earlier investor audit can be read with
--raw-dir; the old pre-scaled raw files are detected and not scaled twice.

Usage:
    python tools/fetch_13f_history.py --check
    python tools/fetch_13f_history.py --dry-run --quarters 8
    python tools/fetch_13f_history.py --refresh --quarters 6
    python tools/fetch_13f_history.py --refresh --quarters 8 --limit-managers 2
    python tools/fetch_13f_history.py --no-fetch --raw-dir scratch/worker_investor_trades/raw
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import stat
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import smart_money as sm  # noqa: E402

DATA_DIR = Path(os.environ.get("SCANNER_DATA", ROOT / "data"))
CACHE_DIR = Path(os.environ.get("SCANNER_CACHE", ROOT / "cache"))
RAW_CACHE_DIR = CACHE_DIR / "smart_money" / "history_raw"
LEGACY_RAW_DIR = ROOT / "scratch" / "worker_investor_trades" / "raw"
HISTORY_PATH = DATA_DIR / "investor_13f_history.csv.gz"
TRADES_PATH = DATA_DIR / "investor_trade_outcomes.csv.gz"

FILING_FORMS = ("13F-HR", "13F-HR/A")
HORIZONS = (3, 6, 12)
MIN_TRADE_VALUE = 1_000_000.0
CHANGE_EPS = 0.005
PRICE_TOL_DAYS = 14

HISTORY_COLUMNS = [
    "fund_id", "period", "filed", "form", "accession", "ticker", "put_call",
    "shares", "value_usd", "weight_pct", "reported_price_per_share",
]
TRADE_COLUMNS = [
    "fund_id", "ticker", "option_type", "action", "prior_period", "period",
    "filed", "cur_shares", "share_change_pct", "value_usd",
    "reported_price_per_share", "excess_ff_report_3m", "excess_ff_report_6m",
    "excess_ff_report_12m",
]


def parse_date(value) -> pd.Timestamp:
    try:
        return pd.Timestamp(str(value)[:10])
    except Exception:
        return pd.NaT


# ------------------------------------------------------------------ name maps
def build_name_map() -> tuple[dict, list[str]]:
    base, keys = sm._name_maps()
    mapping = dict(base)
    extra_sets: dict[str, set[str]] = defaultdict(set)

    def add(nm: str, tick: str) -> None:
        nm = sm._norm_issuer_name(nm)
        tick = sm._ticker_key(tick)
        if not nm or not tick or len(tick) > 5:
            return
        extra_sets[nm].add(tick)

    for path, name_col, tick_col in (
        (ROOT / "data" / "whole_market_scan.csv.gz", "Company", "Ticker"),
        (ROOT / "data" / "wide_screen.csv", "name", "ticker"),
    ):
        try:
            frame = pd.read_csv(path, usecols=[name_col, tick_col], low_memory=False,
                                keep_default_na=False, na_values=[""])
        except Exception:
            continue
        for _, row in frame.iterrows():
            add(row.get(name_col), row.get(tick_col))
    try:
        cached = json.loads((CACHE_DIR / "smart_money" / "company_tickers.json").read_text())
        for item in (cached.get("items") or {}).values():
            if isinstance(item, dict):
                add(item.get("title", ""), item.get("ticker", ""))
    except Exception:
        pass
    for nm, ticks in extra_sets.items():
        plain = sorted(t for t in ticks if "-" not in t)
        if nm not in mapping:
            if len(ticks) == 1:
                mapping[nm] = next(iter(ticks))
            elif len(plain) == 1:
                mapping[nm] = plain[0]
    return mapping, sorted(mapping)


def build_cusip_map() -> dict[str, str]:
    cmap: dict[str, str] = {}
    try:
        saved = json.loads((CACHE_DIR / "smart_money" / "cusip_tickers.json").read_text())
        for cusip, tick in saved.items():
            if tick:
                cmap[str(cusip).upper()] = sm._ticker_key(tick)
    except Exception:
        pass
    for path in (CACHE_DIR / "smart_money").glob("portfolio_*.json"):
        try:
            d = json.loads(path.read_text())
        except Exception:
            continue
        for h in d.get("holdings", []) or []:
            cusip = str(h.get("cusip") or "").upper()
            tick = sm._ticker_key(h.get("ticker"))
            if cusip and tick:
                cmap[cusip] = tick
    return cmap


def resolve_ticker(holding: dict, cmap: dict, mapping: dict, keys: list[str]) -> str:
    cusip = str(holding.get("cusip") or "").upper()
    tick = cmap.get(cusip, "")
    if tick:
        return tick
    if not sm._is_common_title(holding.get("title", "")):
        return ""
    nm = sm._norm_issuer_name(holding.get("issuer", ""))
    tick = sm._lookup_name(nm, mapping, keys) or sm._class_ticker(nm, holding.get("title", ""))
    if tick:
        return tick
    return mapping.get(nm, "")


# ------------------------------------------------------------------ prices
class PriceBook:
    """Lazy price lookup from wide_prices.parquet (if present) or cache files."""

    def __init__(self) -> None:
        self.series: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self.wp_by_ticker: dict[str, pd.DataFrame] = {}
        self.split_events: list[tuple[str, str, float]] = []
        self.ff: dict[pd.Period, float] = {}
        wp_path = ROOT / "data" / "wide_prices.parquet"
        if wp_path.exists():
            try:
                wp = pd.read_parquet(wp_path, columns=["ticker", "date", "adjClose"])
                wp["ticker"] = wp["ticker"].astype(str).str.upper()
                wp["date"] = pd.to_datetime(wp["date"])
                wp = wp[wp["adjClose"] > 0].sort_values(["ticker", "date"])
                wp = wp.drop_duplicates(["ticker", "date"], keep="last")
                self.wp_by_ticker = {k: g for k, g in wp.groupby("ticker", sort=False)}
            except Exception:
                self.wp_by_ticker = {}
        try:
            ff = pd.read_csv(ROOT / "data" / "factors.csv").dropna(subset=["mkt_rf", "rf"])
            for _, row in ff.iterrows():
                ym = int(row["yyyymm"])
                self.ff[pd.Period(year=ym // 100, month=ym % 100, freq="M")] = (
                    float(row["mkt_rf"]) + float(row["rf"])) / 100.0
        except Exception:
            self.ff = {}

    @staticmethod
    def _rebase_splits(dates: np.ndarray, closes: np.ndarray):
        if len(closes) < 2:
            return closes.astype(float), []
        out = closes.astype(float).copy()
        events = []
        ratios = closes[1:] / closes[:-1]
        for idx in np.where(ratios > 4.0)[0]:
            factor = float(ratios[idx])
            if not np.isfinite(factor) or factor <= 0:
                continue
            out[: idx + 1] *= factor
            events.append((str(pd.Timestamp(dates[idx + 1]).date()), round(factor, 3)))
        return out, events

    def _load_long(self, ticker: str):
        frames = []
        for fname in (f"daily_{ticker}.csv", f"tiingo2_{ticker}.csv"):
            path = CACHE_DIR / fname
            if not path.exists():
                continue
            try:
                d = pd.read_csv(path)
                col = "adjClose" if "adjClose" in d.columns else "close"
                d["date"] = pd.to_datetime(d["date"].astype(str).str[:10], errors="coerce")
                d = d[["date", col]].dropna()
                d.columns = ["date", "close"]
                d["close"] = pd.to_numeric(d["close"], errors="coerce")
                d = d[d["close"] > 0]
                if not d.empty:
                    frames.append(d)
            except Exception:
                continue
        if not frames:
            return None
        return (pd.concat(frames, ignore_index=True)
                .drop_duplicates("date", keep="last").sort_values("date"))

    def get(self, ticker: str):
        ticker = sm._ticker_key(ticker)
        if ticker in self.series:
            return self.series[ticker]
        g = self.wp_by_ticker.get(ticker)
        d = None
        if g is not None and not g.empty:
            d = g[["date", "adjClose"]].rename(columns={"adjClose": "close"})
        long = self._load_long(ticker)
        if long is not None and not long.empty:
            if d is None or d.empty:
                d = long
            else:
                lo, hi = d["date"].min(), d["date"].max()
                extra = long[(long["date"] < lo) | (long["date"] > hi)]
                if not extra.empty:
                    d = pd.concat([extra, d], ignore_index=True).sort_values("date")
        if d is None or d.empty:
            self.series[ticker] = (np.array([], dtype="datetime64[ns]"), np.array([], dtype=float))
        else:
            d = d.sort_values("date").drop_duplicates("date", keep="last")
            dates = d["date"].to_numpy(dtype="datetime64[ns]")
            closes, events = self._rebase_splits(dates, d["close"].to_numpy(dtype=float))
            for dt, factor in events:
                self.split_events.append((ticker, dt, factor))
            self.series[ticker] = (dates, closes)
        return self.series[ticker]

    def close_before(self, ticker: str, date: pd.Timestamp):
        dates, closes = self.get(ticker)
        if len(dates) == 0 or pd.isna(date):
            return np.nan, pd.NaT
        target = np.datetime64(pd.Timestamp(date).normalize(), "ns")
        i = int(np.searchsorted(dates, target, side="right")) - 1
        if i < 0:
            return np.nan, pd.NaT
        gap = (pd.Timestamp(date).normalize() - pd.Timestamp(dates[i])).days
        if gap > PRICE_TOL_DAYS:
            return np.nan, pd.NaT
        return float(closes[i]), pd.Timestamp(dates[i])

    def close_after(self, ticker: str, date: pd.Timestamp):
        dates, closes = self.get(ticker)
        if len(dates) == 0 or pd.isna(date):
            return np.nan, pd.NaT
        target = np.datetime64(pd.Timestamp(date).normalize(), "ns")
        i = int(np.searchsorted(dates, target, side="left"))
        if i >= len(dates):
            return np.nan, pd.NaT
        gap = (pd.Timestamp(dates[i]) - pd.Timestamp(date).normalize()).days
        if gap > PRICE_TOL_DAYS:
            return np.nan, pd.NaT
        return float(closes[i]), pd.Timestamp(dates[i])

    def ff_return(self, period_date: pd.Timestamp, months: int) -> float:
        if pd.isna(period_date) or not self.ff:
            return float("nan")
        p0 = pd.Period(period_date, freq="M")
        vals = [self.ff.get(p0 + k) for k in range(1, months + 1)]
        if any(v is None for v in vals):
            return float("nan")
        cum = 1.0
        for v in vals:
            cum *= 1.0 + float(v)
        return (cum - 1.0) * 100.0


def filing_scale(raw_rows: list[dict], period: str, book: PriceBook,
                 cmap: dict, mapping: dict, keys: list[str], cover: dict) -> float:
    """Pick 1 or 1000 so value / shares is near the report-date share price."""
    pdate = parse_date(period)
    ratios = []
    for h in raw_rows:
        if str(h.get("share_type") or "SH").upper() != "SH":
            continue
        shares = float(h.get("shares") or 0.0)
        value = float(h.get("value") or 0.0)
        if shares <= 0 or value <= 0:
            continue
        tick = resolve_ticker(h, cmap, mapping, keys)
        if not tick:
            continue
        px, _ = book.close_before(tick, pdate)
        if np.isfinite(px) and px > 0:
            ratios.append((value / shares) / px)
        if len(ratios) >= 60:
            break
    if len(ratios) >= 3:
        med = float(np.median(ratios))
        if 0.0002 <= med <= 0.05:
            return 1000.0
        if 0.05 < med <= 20.0:
            return 1.0
    raw_sum = sum(float(h.get("value") or 0.0) for h in raw_rows)
    cover_total = float((cover or {}).get("table_value_total") or 0.0)
    if raw_sum > 0 and cover_total > 0:
        ratio = raw_sum / cover_total
        if 0.0005 <= ratio <= 0.01:
            return 1000.0
    return 1.0


# ------------------------------------------------------------------ filings
def raw_path(fund_id: str, period: str) -> Path:
    return RAW_CACHE_DIR / f"{fund_id}__{period}.json"


def find_raw(fund_id: str, period: str, raw_dirs: list[Path]) -> Path | None:
    for folder in raw_dirs:
        p = folder / f"{fund_id}__{period}.json"
        if p.exists():
            return p
    return None


def _pick_by_period(rows: list[dict]) -> dict[str, dict]:
    """Pick one filing per report period.

    Prefer the latest full 13F-HR over a 13F-HR/A. Many amendments restate
    only a few lines (for example Berkshire's 2025-03-31 amendment has 4
    rows, not the full portfolio), so using the amendment as the base would
    lose most holdings. A 13F-HR/A is used only when no full 13F-HR exists.
    """
    by_period: dict[str, dict] = {}
    for row in rows or []:
        form = str(row.get("form") or "")
        period = str(row.get("report") or row.get("period") or "")[:10]
        if form not in FILING_FORMS or not period:
            continue
        old = by_period.get(period)
        def _rank(r):
            f = str(r.get("form") or "")
            return (f == "13F-HR", str(r.get("filed") or ""))
        if old is None or _rank(row) > _rank(old):
            by_period[period] = row
    return by_period


def selected_periods(inv: dict, quarters: int, raw_dirs: list[Path],
                     refresh_metadata: bool, allow_network: bool) -> list[dict]:
    """Return filing dicts for the latest `quarters` report periods for one manager."""
    fund_id = str(inv["id"])
    cik = str(inv["cik"]).zfill(10)
    local_path = CACHE_DIR / "smart_money" / f"filings_{cik}.json"
    cache = {}
    if allow_network and refresh_metadata:
        got = sm._filings_13f(cik, refresh=True)
        cache = got or {}
    if not cache and local_path.exists():
        try:
            cache = json.loads(local_path.read_text())
        except Exception:
            cache = {}
    by_period = _pick_by_period(cache.get("filings", []) if isinstance(cache, dict) else [])
    # Include periods with saved raw files even if metadata is missing or stale.
    for folder in raw_dirs:
        if not folder.exists():
            continue
        for path in folder.glob(f"{fund_id}__*.json"):
            period = path.stem.split("__", 1)[1][:10]
            if period in by_period:
                continue
            try:
                rec = json.loads(path.read_text())
            except Exception:
                continue
            by_period[period] = {
                "report": period,
                "period": period,
                "filed": rec.get("filed", ""),
                "form": rec.get("form", "13F-HR"),
                "accession": rec.get("accession", ""),
            }
    today = datetime.date.today().isoformat()
    dates = sorted((p for p in by_period if p <= today), reverse=True)
    return [by_period[p] for p in dates[:max(1, int(quarters))]]


def load_or_fetch(inv: dict, period: str, filing: dict, raw_dirs: list[Path],
                  allow_fetch: bool, refresh: bool) -> dict | None:
    fund_id = str(inv["id"])
    path = find_raw(fund_id, period, raw_dirs)
    if path is not None and not refresh:
        try:
            rec = json.loads(path.read_text())
            wanted_acc = str(filing.get("accession") or "")
            rec_acc = str(rec.get("accession") or "")
            if rec.get("holdings") and (not wanted_acc or not rec_acc or wanted_acc == rec_acc):
                return rec
        except Exception:
            pass
    if not allow_fetch:
        return None
    cik = str(inv["cik"]).zfill(10)
    data = sm._fetch_filing(cik, filing)
    if not data or not data.get("holdings"):
        return None
    rec = {
        "fund_id": fund_id, "name": inv.get("name", ""), "firm": inv.get("firm", ""),
        "style": inv.get("style", ""), "cik": cik, "period": period,
        "filed": str(filing.get("filed") or ""), "form": str(filing.get("form") or "13F-HR"),
        "accession": str(filing.get("accession") or ""),
        "source_url": data.get("source_url", ""), "cover": data.get("cover") or {},
        "values_prescaled": False, "holdings": data.get("holdings", []),
    }
    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RAW_CACHE_DIR / f".{fund_id}__{period}.tmp"
    tmp.write_text(json.dumps(rec))
    os.replace(tmp, raw_path(fund_id, period))
    return rec


def load_snapshots(records: list[dict], book: PriceBook, cmap: dict,
                   mapping: dict, keys: list[str]) -> tuple[list[dict], list[dict]]:
    snapshots: list[dict] = []
    coverage: list[dict] = []
    for rec in records:
        fund_id = str(rec.get("fund_id") or "")
        period = str(rec.get("period") or "")[:10]
        raw_rows = rec.get("holdings", []) or []
        if not fund_id or not period or not raw_rows:
            continue
        prescaled = bool(rec.get("values_prescaled"))
        if not prescaled and "value_scale" in rec and "values_prescaled" not in rec:
            # Legacy audit raw files already multiplied values by value_scale.
            prescaled = True
        scale = 1.0 if prescaled else filing_scale(
            raw_rows, period, book, cmap, mapping, keys, rec.get("cover") or {})
        agg: dict[tuple, dict] = {}
        unmapped_rows = 0
        unmapped_value = 0.0
        total_value = 0.0
        non_sh_value = 0.0
        for h in raw_rows:
            shares = float(h.get("shares") or 0.0)
            value = float(h.get("value") or 0.0) * scale
            if shares <= 0 or value <= 0:
                continue
            total_value += value
            stype = str(h.get("share_type") or "SH").upper()
            put_call = str(h.get("put_call") or "").upper().strip()
            if stype != "SH":
                non_sh_value += value
                continue
            tick = resolve_ticker(h, cmap, mapping, keys)
            if not tick:
                unmapped_rows += 1
                unmapped_value += value
                continue
            key = (str(h.get("cusip") or "").upper(), put_call, tick)
            item = agg.get(key)
            if item is None:
                agg[key] = {
                    "issuer": h.get("issuer", ""), "title": h.get("title", ""),
                    "cusip": h.get("cusip", ""), "ticker": tick, "put_call": put_call,
                    "shares": shares, "value": value,
                }
            else:
                item["shares"] += shares
                item["value"] += value
        merged: dict[tuple, dict] = {}
        for item in agg.values():
            key = (item["ticker"], item["put_call"])
            cur = merged.get(key)
            if cur is None:
                merged[key] = dict(item)
            else:
                cur["shares"] += item["shares"]
                cur["value"] += item["value"]
        total_holdings_value = total_value if total_value > 0 else sum(
            float(h.get("value") or 0.0) * scale for h in raw_rows)
        rows = []
        for (ticker, put_call), item in merged.items():
            rows.append({
                "fund_id": fund_id, "period": period, "filed": str(rec.get("filed") or ""),
                "form": str(rec.get("form") or ""), "accession": str(rec.get("accession") or ""),
                "ticker": ticker, "put_call": put_call, "issuer": item.get("issuer", ""),
                "shares": item["shares"], "value": item["value"],
                "weight_pct": 100.0 * item["value"] / total_holdings_value if total_holdings_value else np.nan,
            })
        snapshots.append({
            "fund_id": fund_id, "name": rec.get("name", ""), "firm": rec.get("firm", ""),
            "style": rec.get("style", ""), "cik": rec.get("cik", ""), "period": period,
            "filed": str(rec.get("filed") or ""), "form": str(rec.get("form") or ""),
            "accession": str(rec.get("accession") or ""), "rows": rows,
            "total_value": total_holdings_value,
        })
        coverage.append({
            "fund_id": fund_id, "period": period, "filed": str(rec.get("filed") or ""),
            "value_scale": scale, "mapped_holdings_rows": len(rows),
            "unmapped_rows": unmapped_rows,
            "unmapped_value_pct": 100.0 * unmapped_value / total_holdings_value if total_holdings_value else np.nan,
            "non_sh_value_pct": 100.0 * non_sh_value / total_holdings_value if total_holdings_value else np.nan,
        })
    return snapshots, coverage


def classify(prior_shares: float, cur_shares: float) -> str:
    if prior_shares <= 0 and cur_shares > 0:
        return "NEW"
    if prior_shares > 0 and cur_shares <= 0:
        return "SELL"
    if prior_shares <= 0 and cur_shares <= 0:
        return ""
    change = (cur_shares / prior_shares) - 1.0
    if change >= CHANGE_EPS:
        return "ADD"
    if change <= -CHANGE_EPS:
        return "TRIM"
    return "HOLD"


def history_frame(snapshots: list[dict]) -> pd.DataFrame:
    rows = []
    for snap in snapshots:
        for r in snap["rows"]:
            shares = float(r.get("shares") or 0.0)
            value = float(r.get("value") or 0.0)
            rows.append({
                "fund_id": snap["fund_id"], "period": snap["period"],
                "filed": snap.get("filed", ""),
                "form": snap.get("form", ""),
                "accession": snap.get("accession", ""),
                "ticker": r.get("ticker", ""), "put_call": r.get("put_call", ""),
                "shares": round(shares),
                "value_usd": round(value),
                "weight_pct": round(100.0 * value / snap["total_value"], 2) if snap.get("total_value") else np.nan,
                "reported_price_per_share": round(value / shares, 2) if shares > 0 else np.nan,
            })
    out = pd.DataFrame(rows)
    if out.empty:
        out = pd.DataFrame(columns=HISTORY_COLUMNS)
    for c in HISTORY_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
    return out[HISTORY_COLUMNS]


def trades_frame(snapshots: list[dict], book: PriceBook,
                 min_value: float = MIN_TRADE_VALUE) -> pd.DataFrame:
    by_fund: dict[str, list[dict]] = defaultdict(list)
    for snap in snapshots:
        by_fund[snap["fund_id"]].append(snap)
    rows = []
    for fund_id, snaps in sorted(by_fund.items()):
        snaps = sorted(snaps, key=lambda x: x["period"])
        for prev, cur in zip(snaps, snaps[1:]):
            prev_map = {(r["ticker"], r["put_call"]): r for r in prev["rows"]}
            cur_map = {(r["ticker"], r["put_call"]): r for r in cur["rows"]}
            for opt in ("", "CALL", "PUT"):
                keys = {k[0] for k, r in prev_map.items() if r["put_call"] == opt}
                keys.update(k[0] for k, r in cur_map.items() if r["put_call"] == opt)
                for ticker in sorted(keys):
                    pr = prev_map.get((ticker, opt))
                    cr = cur_map.get((ticker, opt))
                    prior_shares = float(pr["shares"]) if pr else 0.0
                    cur_shares = float(cr["shares"]) if cr else 0.0
                    action = classify(prior_shares, cur_shares)
                    if action not in ("NEW", "ADD", "TRIM", "SELL"):
                        continue
                    prior_value = float(pr["value"]) if pr else 0.0
                    cur_value = float(cr["value"]) if cr else 0.0
                    value_usd = cur_value if cr else prior_value
                    if value_usd < min_value:
                        continue
                    price_cur = cur_value / cur_shares if cur_shares > 0 else np.nan
                    c_period = parse_date(cur["period"])
                    start_close, start_used = book.close_before(ticker, c_period)
                    excess = {}
                    for h in HORIZONS:
                        target = c_period + pd.DateOffset(months=h)
                        end_close, _ = book.close_after(ticker, target)
                        ret = ((end_close / start_close - 1.0) * 100.0
                               if (np.isfinite(start_close) and start_close > 0
                                   and np.isfinite(end_close)) else np.nan)
                        ff = book.ff_return(c_period, h)
                        excess[h] = ret - ff if (np.isfinite(ret) and np.isfinite(ff)) else np.nan
                    rows.append({
                        "fund_id": fund_id, "ticker": ticker,
                        "option_type": opt, "action": action,
                        "prior_period": prev["period"], "period": cur["period"],
                        "filed": cur.get("filed", ""),
                        "cur_shares": round(cur_shares),
                        "share_change_pct": round((cur_shares / prior_shares - 1.0) * 100.0, 1)
                        if prior_shares > 0 else np.nan,
                        "value_usd": round(value_usd),
                        "reported_price_per_share": round(price_cur, 2)
                        if np.isfinite(price_cur) else np.nan,
                        "excess_ff_report_3m": round(excess.get(3), 1) if np.isfinite(excess.get(3, np.nan)) else np.nan,
                        "excess_ff_report_6m": round(excess.get(6), 1) if np.isfinite(excess.get(6, np.nan)) else np.nan,
                        "excess_ff_report_12m": round(excess.get(12), 1) if np.isfinite(excess.get(12, np.nan)) else np.nan,
                    })
    out = pd.DataFrame(rows)
    if out.empty:
        out = pd.DataFrame(columns=TRADE_COLUMNS)
    for c in TRADE_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
    return out[TRADE_COLUMNS]


# ------------------------------------------------------------------ storage
def _key_strings(frame: pd.DataFrame, key_cols: list[str]) -> pd.Series:
    """Stable key strings that treat blank and NaN text the same."""
    parts = []
    for c in key_cols:
        s = frame[c] if c in frame.columns else pd.Series("", index=frame.index)
        parts.append(s.where(s.notna(), "").astype(str).str.strip())
    return pd.concat(parts, axis=1).agg("|".join, axis=1)


def merge_existing(new: pd.DataFrame, path: Path, key_cols: list[str]) -> pd.DataFrame:
    """Keep older rows and replace rebuilt rows with the same key."""
    if not path.exists() or new is None or new.empty:
        return new
    try:
        old = pd.read_csv(path, low_memory=False)
    except Exception:
        return new
    old = old.copy()
    new = new.copy()
    for c in new.columns:
        if c not in old.columns:
            old[c] = np.nan
    for c in old.columns:
        if c not in new.columns:
            new[c] = np.nan
    cols = list(new.columns)
    old = old[cols]
    new = new[cols]
    if all(c in old.columns for c in key_cols) and all(c in new.columns for c in key_cols):
        old_key = _key_strings(old, key_cols)
        new_key = _key_strings(new, key_cols)
        new_set = set(new_key)
        keep = old[~old_key.isin(new_set)].copy()
        combined = pd.concat([keep, new], ignore_index=True)
        combined_key = _key_strings(combined, key_cols)
        combined = combined[~combined_key.duplicated(keep="last")]
    else:
        combined = new
    return combined.reset_index(drop=True)[cols]


def write_gzip_csv(frame: pd.DataFrame, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    try:
        frame.to_csv(tmp, index=False, compression="gzip")
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o644)
        except OSError:
            pass
    finally:
        if tmp.exists():
            tmp.unlink()
    return path.stat().st_size


# ------------------------------------------------------------------ commands
def _manager_list(args) -> list[dict]:
    managers = list(sm.INVESTORS)
    wanted = [s.strip().lower() for s in str(getattr(args, "managers", "") or "").split(",") if s.strip()]
    if wanted:
        managers = [m for m in managers if str(m["id"]).lower() in wanted
                    or str(m.get("name", "")).lower() in wanted
                    or str(m.get("firm", "")).lower() in wanted]
    limit = int(getattr(args, "limit_managers", 0) or 0)
    if limit > 0:
        managers = managers[:limit]
    return managers


def cmd_check() -> int:
    assert classify(0, 100) == "NEW"
    assert classify(100, 0) == "SELL"
    assert classify(100, 110) == "ADD"
    assert classify(100, 90) == "TRIM"
    assert classify(100, 100.1) == "HOLD"
    assert HISTORY_COLUMNS and TRADE_COLUMNS
    assert len(sm.INVESTORS) >= 20, len(sm.INVESTORS)
    # no secret values are ever read or printed by this tool
    raw_legacy = len(list(LEGACY_RAW_DIR.glob("*__*.json"))) if LEGACY_RAW_DIR.exists() else 0
    raw_cache = len(list(RAW_CACHE_DIR.glob("*__*.json"))) if RAW_CACHE_DIR.exists() else 0
    for path, cols in ((HISTORY_PATH, HISTORY_COLUMNS), (TRADES_PATH, TRADE_COLUMNS)):
        if path.exists():
            d = pd.read_csv(path, nrows=3, low_memory=False)
            missing = [c for c in cols if c not in d.columns]
            assert not missing, (path, missing)
    # Offline merge check: blank vs NaN text keys must replace, not duplicate.
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "merge_test.csv.gz"
        old = pd.DataFrame([
            {"fund_id": "x", "period": "2026-06-30", "ticker": "AAA", "put_call": np.nan, "shares": 1},
            {"fund_id": "x", "period": "2026-06-30", "ticker": "BBB", "put_call": "CALL", "shares": 2},
        ])
        new = pd.DataFrame([
            {"fund_id": "x", "period": "2026-06-30", "ticker": "AAA", "put_call": "", "shares": 3},
            {"fund_id": "x", "period": "2026-09-30", "ticker": "CCC", "put_call": "", "shares": 4},
        ])
        write_gzip_csv(old, p)
        merged = merge_existing(new, p, ["fund_id", "period", "ticker", "put_call"])
        assert len(merged) == 3, merged
        assert int(merged.loc[merged["ticker"] == "AAA", "shares"].iloc[0]) == 3
    print(f"13F history check: PASS (managers={len(sm.INVESTORS)}, legacy_raw={raw_legacy}, cache_raw={raw_cache})")
    print(f"  history={HISTORY_PATH.relative_to(ROOT)} exists={HISTORY_PATH.exists()}")
    print(f"  trades={TRADES_PATH.relative_to(ROOT)} exists={TRADES_PATH.exists()}")
    return 0


def cmd_dry_run(args) -> int:
    raw_dirs = ([Path(args.raw_dir)] if args.raw_dir else [RAW_CACHE_DIR, LEGACY_RAW_DIR])
    managers = _manager_list(args)
    total = cached = missing = periods = 0
    for inv in managers:
        filings = selected_periods(inv, args.quarters, raw_dirs,
                                   refresh_metadata=False, allow_network=False)
        periods += len(filings)
        for f in filings:
            total += 1
            p = str(f.get("report") or f.get("period") or "")[:10]
            if find_raw(str(inv["id"]), p, raw_dirs) is not None:
                cached += 1
            else:
                missing += 1
        label = str(inv.get("firm") or inv["id"])
        got = [str(f.get("report") or f.get("period") or "")[:10] for f in filings]
        print(f"{inv['id']:12s} {label[:34]:34s} periods={len(got)} {got[-1] if got else '-'}..{got[0] if got else '-'} "
              f"raw={sum(1 for p in got if find_raw(str(inv['id']), p, raw_dirs) is not None)}/{len(got)}")
    print(f"DRY RUN: managers={len(managers)} periods={periods} cached={cached} missing={missing} "
          f"would_fetch={missing if args.refresh else 0}")
    return 0


def cmd_refresh(args) -> int:
    started = time.time()
    raw_dirs = ([Path(args.raw_dir)] if args.raw_dir else [RAW_CACHE_DIR, LEGACY_RAW_DIR])
    allow_fetch = bool(args.refresh) and not bool(args.no_fetch)
    managers = _manager_list(args)
    records = []
    selected = skipped = fetched = 0
    for inv in managers:
        filings = selected_periods(inv, args.quarters, raw_dirs,
                                   refresh_metadata=allow_fetch, allow_network=allow_fetch)
        for filing in filings:
            selected += 1
            period = str(filing.get("report") or filing.get("period") or "")[:10]
            path = find_raw(str(inv["id"]), period, raw_dirs)
            usable = False
            if path is not None:
                try:
                    _r = json.loads(path.read_text())
                    _wa = str(filing.get("accession") or "")
                    _ra = str(_r.get("accession") or "")
                    usable = bool(_r.get("holdings") and
                                  (not _wa or not _ra or _wa == _ra))
                except Exception:
                    usable = False
            rec = load_or_fetch(inv, period, filing, raw_dirs, allow_fetch=allow_fetch,
                                refresh=False)
            if rec is None:
                skipped += 1
                print(f"SKIP {inv['id']} {period} (no saved raw and fetch unavailable/failed)")
                continue
            if not usable:
                fetched += 1
                print(f"FETCHED {inv['id']} {period} holdings={len(rec.get('holdings', []))}")
            records.append(rec)
    print(f"selected={selected} records={len(records)} fetched={fetched} skipped={skipped}")
    if not records:
        print("No records found; nothing written.")
        return 1
    book = PriceBook()
    cmap = build_cusip_map()
    mapping, keys = build_name_map()
    snapshots, coverage = load_snapshots(records, book, cmap, mapping, keys)
    hist = history_frame(snapshots)
    trades = trades_frame(snapshots, book, min_value=args.min_trade_value)
    hist_path = Path(args.output_history) if args.output_history else HISTORY_PATH
    trades_path = Path(args.output_trades) if args.output_trades else TRADES_PATH
    if not args.no_merge:
        hist = merge_existing(hist, hist_path, ["fund_id", "period", "ticker", "put_call"])
        trades = merge_existing(trades, trades_path,
                                ["fund_id", "prior_period", "period", "ticker", "option_type"])
    hsize = write_gzip_csv(hist, hist_path) if not hist.empty else 0
    tsize = write_gzip_csv(trades, trades_path) if not trades.empty else 0
    periods = sorted({r["period"] for r in records})
    managers_done = sorted({r["fund_id"] for r in records})
    print(f"history: {len(hist):,} rows, {hsize / 1e6:.2f} MB, {hist_path}")
    print(f"trades:  {len(trades):,} rows (>= ${args.min_trade_value:,.0f}), "
          f"{tsize / 1e6:.2f} MB, {trades_path}")
    print(f"managers={len(managers_done)} periods={len(periods)} "
          f"({periods[0]}..{periods[-1] if periods else '-'}) elapsed={time.time() - started:.1f}s")
    if coverage:
        cov = pd.DataFrame(coverage)
        print(f"coverage: mapped_rows={int(cov['mapped_holdings_rows'].sum()):,} "
              f"unmapped_value_pct={cov['unmapped_value_pct'].mean():.2f}% "
              f"scales={sorted(set(cov['value_scale'].astype(float).round(6)))}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="offline self-check")
    parser.add_argument("--dry-run", action="store_true", help="list selected filings, no fetch/write")
    parser.add_argument("--refresh", action="store_true", help="fetch missing filings from SEC and write")
    parser.add_argument("--no-fetch", action="store_true", help="use only saved raw files")
    parser.add_argument("--quarters", type=int, default=8, help="latest report periods per manager (default 8)")
    parser.add_argument("--limit-managers", type=int, default=0, help="only first N managers")
    parser.add_argument("--managers", default="", help="comma list of manager ids or names")
    parser.add_argument("--raw-dir", default="", help="use only this folder for saved raw filing JSON")
    parser.add_argument("--min-trade-value", type=float, default=MIN_TRADE_VALUE)
    parser.add_argument("--output-history", default="")
    parser.add_argument("--output-trades", default="")
    parser.add_argument("--no-merge", action="store_true", help="replace output instead of keeping old rows")
    args = parser.parse_args()
    if args.check:
        return cmd_check()
    if args.dry_run:
        return cmd_dry_run(args)
    if args.refresh or args.no_fetch:
        return cmd_refresh(args)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
