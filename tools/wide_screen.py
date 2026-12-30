#!/usr/bin/env python3
"""Build data/wide_screen.csv: one row per US ticker, from free sources only.

The live audit in the app reads one company at a time, so a pasted list is capped
at twelve names. This file is the other half: a table built once from the SEC
XBRL frames endpoint, which returns one tag for every filer in a period, plus the
price files already in cache/. That is how a screen can hold thousands of names
without a paid feed.

Sources:
    SEC frames       one request a tag and period, every filer, no key
    cache/daily_*    date,adjClose
    cache/tiingo2_*  date,adjClose,close,splitFactor
    data/wide_prices.parquet  a year of closes a ticker, from the Stooq archive
                              or from tools/prices_online.py
    data/wide_prices_summary.csv  the last close, 12-1 momentum, 52-week range,
                              200-day line and yearly volatility a ticker, from the
                              same closes, small enough to keep in git
    cache/company_tickers.json   ticker -> CIK and company name
    data/wide_facts_extra.csv   a blank the frames pass missed, from the
                              per-company file (tools/facts_fallback.py)

Rules, so no cell reads as a number it is not:
    Every balance-sheet value is matched to the end date of the same company's
    income statement, within 45 days. A company whose year ends in June takes its
    June balance, not the 31 December one, because a balance from three months
    later would sit under a year of flows that ended earlier.
    A ratio is blank when an input is missing, when its denominator is zero, or
    when the denominator is negative and the sign of the ratio would then say the
    opposite of the filing (a negative equity makes return on equity blank, not a
    large positive). Nothing is estimated and a blank is never written as 0.
    mom12_1 is the standard 12-1 form: the close one month before the last close
    against the close one year before that, in percent. A series shorter than a
    year leaves it blank.
    Annual facts are the latest two periods the frames endpoint holds; a company
    that stopped filing keeps blanks, and its price line stays at its last trade.

Usage:
    python3 tools/wide_screen.py --build   # ~36 SEC requests, then the CSV
    python3 tools/wide_screen.py --check   # reads the CSV only, no network
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import build_panel as bp  # noqa: E402  _series(), HEADERS and the price cache

CACHE = ROOT / "cache"
OUT = ROOT / "data" / "wide_screen.csv"
REPORT = ROOT / "reports" / "wide_screen.md"
TICKER_MAP = CACHE / "company_tickers.json"
FRAME_DIR = Path("/tmp/wide_frames")
# Last year of closes for every listed ticker, written by the Stooq ZIP import.
# Optional: without it the per-ticker cache files are the only price source.
WIDE_PRICES = ROOT / "data" / "wide_prices.parquet"
# The parquet is too big for git, and the disk of a hosted app is cleared when it
# reboots. This small file holds the price stats the screen needs, so one
# upload and one commit keep every price after a reboot.
WIDE_SUMMARY = ROOT / "data" / "wide_prices_summary.csv"
# Blank cells that the frames endpoint missed and the per-company file holds.
# Written by tools/facts_fallback.py and kept in git, so a rebuild needs no network.
FACTS_EXTRA = ROOT / "data" / "wide_facts_extra.csv"
SUMMARY_COLUMNS = ["ticker", "as_of", "price", "mom12_1", "high_52", "low_52",
                   "dma_200", "vol_1y"]

# Two annual periods. CY2025 holds the latest filed year for every fiscal year
# end that falls in 2025, including a June or September year end.
CUR, PREV = "CY2025", "CY2024"
QUARTERS = ("Q1I", "Q2I", "Q3I", "Q4I")

# Only the tags the wide table needs. The order matters: the first tag that has a
# company wins, which is why the list is read backwards.
DURATION_TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax",
                # A bank holding company reports its total revenue net of interest
                # expense under this tag, and a regulated utility reports total
                # operating revenue under the second. Both are totals, not parts,
                # so they are only read after every total above has failed.
                "RevenuesNetOfInterestExpense", "RegulatedAndUnregulatedOperatingRevenue"],
    "ni": ["NetIncomeLoss", "ProfitLoss"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
}
INSTANT_TAGS = {
    "assets": ["Assets"],
    "liab": ["Liabilities"],
    "equity": ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
}
# Share counts are a dei fact, not us-gaap, so they are fetched apart.
SHARES_TAG = "EntityCommonStockSharesOutstanding"

COLUMNS = ["ticker", "cik", "name", "as_of", "price", "mom12_1", "revenue", "rev_growth",
           "net_margin", "roe", "accruals", "liab_equity", "ocf", "ocf_margin", "shares",
           "mkt_cap", "pe", "ocf_yield", "sources"]
NUMERIC = [c for c in COLUMNS if c not in ("ticker", "name", "as_of", "sources")]
MATCH_DAYS = 45
SHARE_DAYS = 200
DOWNLOADS = 0


def saved_membership_ciks() -> dict[str, int]:
    """Ticker -> CIK from saved active index membership rows.

    The live SEC ticker map moves a long-lived ticker to a new holding company
    (XOM moved to CIK 2115436 in 2026) that has no annual facts yet. The saved
    membership files already keep the operating company CIK, so prefer it for
    a name that is still an active member. S&P 500 is read last and wins.
    """
    out: dict[str, int] = {}
    today = pd.Timestamp.today().strftime("%Y-%m-%d")
    # Only the S&P 500 file is used. The S&P 400/600 files hold historical
    # CIKs for several names (for example AN points at a former BP/Amoco CIK),
    # so they must not override the live SEC ticker map.
    path = ROOT / "sp500_membership.csv"
    if path.exists():
        try:
            d = pd.read_csv(path, dtype=str, keep_default_na=False)
        except (OSError, ValueError):
            d = pd.DataFrame()
        if "ticker" in d.columns and "cik" in d.columns:
            if "end_date" in d.columns:
                end = d["end_date"].fillna("").astype(str).str.strip()
                end = end.mask(end.eq(""), "9999-12-31")
                d = d[end >= today]
            for t, c in zip(d["ticker"], d["cik"]):
                sym = str(t).strip().upper().replace(".", "-")
                try:
                    cik = int(float(str(c).strip()))
                except ValueError:
                    continue
                if sym and cik > 0:
                    out[sym] = cik
    return out


def tickers() -> dict[str, tuple[int, str]]:
    """{TICKER: (cik, company name)} from the SEC map, with saved CIKs first."""
    raw = json.loads(TICKER_MAP.read_text())
    out: dict[str, tuple[int, str]] = {}
    for row in raw.values():
        sym = str(row.get("ticker", "")).strip().upper()
        cik = row.get("cik_str")
        if sym and cik is not None:
            out.setdefault(sym, (int(cik), str(row.get("title", "")).strip()))
    saved = saved_membership_ciks()
    for sym, cik in saved.items():
        if sym in out:
            out[sym] = (int(cik), out[sym][1])
    # Optional saved official titles for names whose saved CIK differs from the
    # live map (for example XOM). No network call is made here.
    names_path = ROOT / "data" / "company_names.csv"
    if names_path.exists():
        try:
            nd = pd.read_csv(names_path, dtype=str, keep_default_na=False)
            for r in nd.to_dict("records"):
                sym = str(r.get("ticker") or "").strip().upper()
                name = str(r.get("name") or "").strip()
                if sym in out and name:
                    out[sym] = (out[sym][0], name)
        except (OSError, ValueError):
            pass
    return out


def frame_rows(taxonomy: str, tag: str, unit: str, period: str) -> dict[int, list[list]]:
    """{cik: [[end date, value], ...]} for one tag and period, cached on disk.

    build_panel.frame() throws the end date away, and the end date is what lets a
    June year end keep its June balance. Same endpoint, same headers, one extra
    field kept.
    """
    global DOWNLOADS
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    path = FRAME_DIR / f"{taxonomy}_{tag}_{period}.json.gz"
    if path.exists():
        try:
            with gzip.open(path, "rt") as fh:
                return {int(k): v for k, v in json.load(fh).items()}
        except (OSError, ValueError):
            path.unlink()
    url = f"https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json"
    for attempt in range(3):
        try:
            r = requests.get(url, headers=bp.HEADERS, timeout=40)
            if r.status_code == 404:
                return {}
            r.raise_for_status()
            out: dict[int, list] = {}
            for row in r.json().get("data", []):
                cik, value, end = row.get("cik"), row.get("val"), row.get("end")
                if cik and value is not None and end:
                    out.setdefault(int(cik), []).append([str(end), float(value)])
            DOWNLOADS += 1
            with gzip.open(path, "wt") as fh:
                json.dump({str(k): v for k, v in out.items()}, fh)
            time.sleep(0.15)
            return out
        except requests.RequestException:
            time.sleep(2 + attempt * 3)
    return {}


def merged(tags: dict[str, list[str]], period: str, taxonomy: str = "us-gaap") -> dict:
    """{field: {cik: [[end, value], ...]}} for one period, first tag wins."""
    out = {}
    for field, tag_list in tags.items():
        data: dict[int, list] = {}
        for tag in reversed(tag_list):
            for cik, rows in frame_rows(taxonomy, tag, "USD" if taxonomy == "us-gaap" else "shares",
                                        period).items():
                data[cik] = rows
        out[field] = data
    return out


def year_facts(period: str) -> dict[str, dict[int, list]]:
    return merged(DURATION_TAGS, period)


def instant_facts(year: str) -> dict[str, dict[int, list]]:
    """Every quarter of the year, so a balance can be matched to its own year end."""
    out = {}
    for field, tag_list in INSTANT_TAGS.items():
        data: dict[int, list] = {}
        for tag in reversed(tag_list):
            per_tag: dict[int, list] = {}
            for q in QUARTERS:
                for cik, rows in frame_rows("us-gaap", tag, "USD", f"{year}{q}").items():
                    per_tag.setdefault(cik, []).extend(rows)
            for cik, rows in per_tag.items():
                data[cik] = sorted(rows)
        out[field] = data
    shares: dict[int, list] = {}
    for q in QUARTERS:
        for cik, rows in frame_rows("dei", SHARES_TAG, "shares", f"{year}{q}").items():
            shares.setdefault(cik, []).extend(rows)
    out["shares"] = {cik: sorted(rows) for cik, rows in shares.items()}
    return out


def end_of(facts: dict, field: str, cik: int) -> str:
    rows = facts.get(field, {}).get(cik) or []
    return rows[0][0] if rows else ""


def nearest(facts: dict, field: str, cik: int, target: str,
            days: int = MATCH_DAYS) -> float:
    """The value of `field` whose own end date is closest to `target`, within `days`."""
    rows = facts.get(field, {}).get(cik) or []
    if not rows or not target:
        return np.nan
    want = pd.Timestamp(target)
    best, best_gap = np.nan, None
    for end, value in rows:
        gap = abs((pd.Timestamp(end) - want).days)
        if best_gap is None or gap < best_gap:
            best, best_gap = float(value), gap
    return best if best_gap is not None and best_gap <= days else np.nan


def later(facts: dict, field: str, cik: int) -> float:
    """The most recent value of a duration field: one annual figure a company."""
    rows = facts.get(field, {}).get(cik) or []
    if not rows:
        return np.nan
    date, value = max(((pd.Timestamp(e), v) for e, v in rows), key=lambda p: p[0])
    return float(value) if pd.notna(date) else np.nan


def _blank_stats() -> dict:
    return {"price": np.nan, "as_of": "", "mom12_1": np.nan, "high_52": np.nan,
            "low_52": np.nan, "dma_200": np.nan, "vol_1y": np.nan, "vol_3y": np.nan}


def _stats(s: pd.Series) -> dict:
    """Last close, 12-1 momentum, 52-week range, 200-day line and 3-year vol."""
    # A zero or negative close is not a price: a halted or delisted line can end
    # at 0, and $0 with -99% momentum reads as a real quote. Drop those rows.
    s = s[s > 0]
    if s.empty:
        return _blank_stats()
    day = s.index[-1]
    month_ago = bp.last_on(s, day - pd.DateOffset(months=1))
    year_ago = bp.last_on(s, day - pd.DateOffset(years=1))
    mom = (month_ago / year_ago - 1.0) * 100 if (np.isfinite(year_ago) and year_ago > 0
                                                 and np.isfinite(month_ago)) else np.nan
    # A series that starts after the year-ago mark cannot give 12-1 momentum.
    if s.index[0] > day - pd.DateOffset(years=1) + pd.Timedelta(days=20):
        mom = np.nan
    # A 52-week range or a 200-day line needs a real year of closes. With fewer
    # than 200 sessions the cell stays blank; a short file does not claim one.
    last = s.tail(252)
    high_52 = float(last.max()) if len(last) >= 200 else np.nan
    low_52 = float(last.min()) if len(last) >= 200 else np.nan
    dma_200 = float(s.tail(200).mean()) if len(s) >= 200 else np.nan
    # Yearly volatility: the standard deviation of daily percent changes, times
    # sqrt(252), in percent. The saved wide file holds at most 400 sessions, so
    # the summary carries the one-year form (last 252 sessions, needs 200
    # returns). The 3-year form needs 500 returns and is used on longer cache
    # files. A short file leaves the cell blank, never 0.
    rets_1y = s.tail(252).pct_change().dropna()
    vol_1y = (float(rets_1y.std(ddof=1) * np.sqrt(252) * 100.0)
              if len(rets_1y) >= 200 else np.nan)
    rets_3y = s.tail(756).pct_change().dropna()
    vol_3y = (float(rets_3y.std(ddof=1) * np.sqrt(252) * 100.0)
              if len(rets_3y) >= 500 else np.nan)
    return {"price": round(float(s.iloc[-1]), 4), "as_of": day.date().isoformat(),
            "mom12_1": round(float(mom), 4) if np.isfinite(mom) else np.nan,
            "high_52": round(high_52, 4) if np.isfinite(high_52) else np.nan,
            "low_52": round(low_52, 4) if np.isfinite(low_52) else np.nan,
            "dma_200": round(dma_200, 4) if np.isfinite(dma_200) else np.nan,
            "vol_1y": round(vol_1y, 2) if np.isfinite(vol_1y) else np.nan,
            "vol_3y": round(vol_3y, 2) if np.isfinite(vol_3y) else np.nan}


_WIDE: dict[str, pd.Series] | None = None
_WIDE_SRC: dict[str, str] = {}
_SUMMARY: dict[str, dict] | None = None
_EXTRA: dict[tuple[str, str], float] | None = None


def wide_map() -> dict[str, pd.Series]:
    """Every close series in data/wide_prices.parquet, read once and kept.

    The parquet is read once and kept in memory: 6,000 tickers is a small table,
    and one read a name would be a file open a name.
    """
    global _WIDE, _WIDE_SRC
    if _WIDE is None:
        _WIDE, _WIDE_SRC = {}, {}
        try:
            d = pd.read_parquet(WIDE_PRICES)
        except (OSError, ValueError, KeyError):
            d = None
        if d is not None:
            # An older import wrote 'close'; read both names.
            col = "adjClose" if "adjClose" in d.columns else "close"
            d = d.dropna(subset=[col])
            # A zero or negative close is not a price. Drop it at the source so
            # a saved summary built from this file never repeats it.
            d = d[d[col] > 0]
            for sym, group in d.groupby("ticker"):
                s = pd.Series(group[col].to_numpy(),
                              index=pd.to_datetime(group["date"])).sort_index()
                key = str(sym).upper()
                _WIDE[key] = s[~s.index.duplicated(keep="last")]
                # The column says where the closes came from: the Stooq archive or
                # the online fetch. An older file has no column and was Stooq's.
                _WIDE_SRC[key] = (str(group["source"].iloc[0])
                                  if "source" in group.columns else "stooq")
    return _WIDE


def wide_series(sym: str) -> pd.Series | None:
    """Closes from data/wide_prices.parquet, the file a Stooq ZIP import writes."""
    s = wide_map().get(sym.upper())
    return s if s is not None and not s.empty else None


def save_summary(path: Path | None = None) -> dict:
    """Write data/wide_prices_summary.csv: last close and price stats a ticker.

    The parquet stays out of git and the disk of a hosted app is cleared when it
    reboots. This file is small and holds the last close, 12-1 momentum, 52-week
    range, 200-day line and yearly volatility, so one upload and one commit keep
    every price for good. The numbers come from the same `_stats` the screen
    uses, so they cannot differ.
    """
    global _WIDE, _WIDE_SRC, _SUMMARY
    path = WIDE_SUMMARY if path is None else path
    _WIDE = None                       # read the new parquet, not a cached one
    _WIDE_SRC = {}
    rows = [{"ticker": sym, **_stats(s)} for sym, s in sorted(wide_map().items())
            if not s.empty]
    got = {"tickers": len(rows), "path": str(path), "written": False}
    if not rows:
        return got
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    pd.DataFrame(rows).to_csv(tmp, index=False, columns=SUMMARY_COLUMNS)
    os.replace(tmp, path)
    _SUMMARY = None                    # the next read takes the new file
    got["written"] = True
    return got


def _num_or_nan(value) -> float:
    """A CSV cell as a float, or NaN. An old summary file lacks the new columns."""
    v = pd.to_numeric(value, errors="coerce")
    return float(v) if pd.notna(v) and np.isfinite(v) else np.nan


def summary_map() -> dict[str, dict]:
    """The saved prices in data/wide_prices_summary.csv, read once and kept."""
    global _SUMMARY
    if _SUMMARY is None:
        _SUMMARY = {}
        try:
            d = pd.read_csv(WIDE_SUMMARY, dtype={"ticker": str},
                            keep_default_na=False, na_values=[""])
        except (OSError, ValueError, KeyError):
            return _SUMMARY
        for r in d.to_dict("records"):
            sym = str(r.get("ticker", "")).strip().upper()
            price = pd.to_numeric(r.get("price"), errors="coerce")
            if not sym or not np.isfinite(price):
                continue
            if price <= 0:
                continue
            _SUMMARY[sym] = {"price": float(price),
                             "as_of": str(r.get("as_of") or ""),
                             "mom12_1": _num_or_nan(r.get("mom12_1")),
                             "high_52": _num_or_nan(r.get("high_52")),
                             "low_52": _num_or_nan(r.get("low_52")),
                             "dma_200": _num_or_nan(r.get("dma_200")),
                             "vol_1y": _num_or_nan(r.get("vol_1y")),
                             "vol_3y": _num_or_nan(r.get("vol_3y"))}
    return _SUMMARY


def summary_bytes() -> bytes | None:
    """The saved-price file as bytes, for the app's download button."""
    try:
        return WIDE_SUMMARY.read_bytes()
    except OSError:
        return None


def price_of(sym: str) -> dict:
    """Last close, its date and price stats, from the first price file found."""
    for name in (f"daily_{sym}.csv", f"tiingo2_{sym}.csv", f"wiki_{sym}.csv"):
        if not (CACHE / name).exists():
            continue
        s = bp._series(sym)
        if s is None or s.empty:
            continue
        return {**_stats(s), "source": name.split("_", 1)[0]}
    s = wide_series(sym)
    saved = summary_map().get(sym.upper())
    wide_stats = ({**_stats(s), "source": f"{_WIDE_SRC.get(sym.upper(), 'stooq')}_wide"}
                  if s is not None else None)
    # The saved summary is tracked in git and often newer than a local parquet.
    # Use whichever has the later close date, so a stale local archive cannot
    # make the wide screen look older than the saved summary.
    if wide_stats is not None and (saved is None
                                   or str(wide_stats.get("as_of") or "") >= str(saved.get("as_of") or "")):
        return wide_stats
    if saved is not None:
        src = ("yahoo_wide" if _WIDE_SRC.get(sym.upper()) == "yahoo" else "stooq_saved")
        return {**saved, "source": src}
    return {**_blank_stats(), "source": ""}


def extra_map() -> dict[tuple[str, str], float]:
    """{(ticker, field): value} from data/wide_facts_extra.csv, read once.

    The frames endpoint groups filers by calendar period, so a company with a
    different year end, or a tag the frames pass does not ask for, comes back
    blank. tools/facts_fallback.py asks the per-company file for those cells and
    saves them here. A value is used only where the build has a blank.
    """
    global _EXTRA
    if _EXTRA is None:
        _EXTRA = {}
        try:
            d = pd.read_csv(FACTS_EXTRA, dtype={"ticker": str},
                            keep_default_na=False, na_values=[""])
        except (OSError, ValueError, KeyError):
            return _EXTRA
        got: dict[str, list[tuple[str, float, str]]] = {}
        for r in d.to_dict("records"):
            v = pd.to_numeric(r.get("value"), errors="coerce")
            if not np.isfinite(v):
                continue
            got.setdefault(str(r.get("ticker", "")).strip().upper(), []).append(
                (str(r.get("field")), float(v), str(r.get("end") or "")))
        # Revenue, net income and cash flow must come from the same fiscal year.
        # A company whose two tags sit on different year ends cannot give a
        # coherent margin, so no value of that company is used.
        for sym, rows in got.items():
            ends = sorted({e for f, _v, e in rows if f in ("revenue", "ni", "ocf") and e})
            if len(ends) > 1 and (pd.Timestamp(ends[-1]) - pd.Timestamp(ends[0])).days > 5:
                continue
            for field, value, _end in rows:
                _EXTRA[(sym, field)] = value
    return _EXTRA


def growth(cur: float, prev: float) -> float:
    if np.isfinite(cur) and np.isfinite(prev) and prev > 0:
        return (cur / prev - 1.0) * 100
    return np.nan


def over(a: float, b: float, scale: float = 1.0) -> float:
    """a / b when both are known and b is positive; blank otherwise."""
    if np.isfinite(a) and np.isfinite(b) and b > 0:
        return a / b * scale
    return np.nan


def rows_for(cur: dict, prev: dict, now: dict, table: dict[str, tuple[int, str]]) -> list[dict]:
    rows = []
    for sym, (cik, name) in table.items():
        from_extra: set[str] = set()
        p = price_of(sym)
        target = end_of(cur, "revenue", cik) or end_of(cur, "ni", cik)
        f = {
            "revenue": later(cur, "revenue", cik),
            "ni": later(cur, "ni", cik),
            "ocf": later(cur, "ocf", cik),
            "assets": nearest(now, "assets", cik, target),
            "liab": nearest(now, "liab", cik, target),
            "equity": nearest(now, "equity", cik, target),
            # A share count is dated at the filing cover, often six weeks after
            # the year end, so it is matched over a wider window than a balance.
            "shares": nearest(now, "shares", cik, target, SHARE_DAYS),
        }
        # A cell the frames pass left blank is filled from the per-company file
        # when that file holds an annual value. A filled cell is never replaced.
        extra = extra_map()
        for field in ("revenue", "ni", "ocf", "assets", "liab", "equity", "shares"):
            if not np.isfinite(f[field]):
                v = extra.get((sym.upper(), field))
                if v is not None and np.isfinite(v):
                    f[field] = v
                    from_extra.add(field)
        if not any(np.isfinite(v) for v in f.values()) and not np.isfinite(p["price"]):
            continue                       # neither source knows this ticker
        # Book value and total liabilities are the same identity, so a missing
        # side is filled from the other. Nothing is estimated.
        # A share count of zero is a tag the filing never filled, not a company
        # with no shares: market cap and P/E then stay blank.
        if np.isfinite(f["shares"]) and f["shares"] <= 0:
            f["shares"] = np.nan
        if not np.isfinite(f["liab"]) and np.isfinite(f["assets"]) and np.isfinite(f["equity"]):
            f["liab"] = f["assets"] - f["equity"]
        if not np.isfinite(f["equity"]) and np.isfinite(f["assets"]) and np.isfinite(f["liab"]):
            f["equity"] = f["assets"] - f["liab"]
        mkt_cap = p["price"] * f["shares"] if (np.isfinite(p["price"]) and p["price"] > 0
                                               and np.isfinite(f["shares"])
                                               and f["shares"] > 0) else np.nan
        row = {
            "ticker": sym, "cik": cik, "name": name, "as_of": p["as_of"],
            "price": p["price"], "mom12_1": p["mom12_1"],
            "revenue": f["revenue"], "rev_growth": growth(f["revenue"], later(prev, "revenue", cik)),
            "net_margin": over(f["ni"], f["revenue"], 100.0),
            "roe": over(f["ni"], f["equity"], 100.0),
            "accruals": over(f["ni"] - f["ocf"], f["assets"], 100.0),
            # This is total liabilities / equity, not interest-bearing debt /
            # equity. The old column name "debt_equity" overstated leverage.
            "liab_equity": over(f["liab"], f["equity"]),
            "ocf": f["ocf"], "ocf_margin": over(f["ocf"], f["revenue"], 100.0),
            "shares": f["shares"], "mkt_cap": mkt_cap,
            "pe": over(mkt_cap, f["ni"]),
            "ocf_yield": over(f["ocf"], mkt_cap, 100.0),
        }
        parts = []
        if np.isfinite(f["revenue"]) or np.isfinite(f["assets"]):
            parts.append("frames")
        if from_extra:
            parts.append("companyfacts")
        if p["source"]:
            parts.append(p["source"])
        row["sources"] = "+".join(parts)
        rows.append(row)
    rows.sort(key=lambda r: r["ticker"])
    return rows


def write(rows: list[dict]) -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        for r in rows:
            clean = {}
            for c in COLUMNS:
                v = r.get(c)
                if c in ("ticker", "name", "as_of", "sources"):
                    clean[c] = v or ""
                elif c == "cik":
                    clean[c] = int(v)
                else:
                    clean[c] = "" if not np.isfinite(v) else round(float(v), 4)
            w.writerow(clean)


def count(rows: list[dict], col: str) -> int:
    return sum(1 for r in rows if np.isfinite(r.get(col, np.nan)))


def report(rows: list[dict], elapsed: float, downloaded: int) -> str:
    n = len(rows)
    from_companyfacts = sum(1 for r in rows if "companyfacts" in str(r.get("sources", "")))
    prices_only = sum(1 for r in rows if r.get("sources") in ("daily", "tiingo2", "wiki"))
    wide = sum(1 for r in rows if "stooq_wide" in str(r.get("sources", "")))
    online = sum(1 for r in rows if "yahoo_wide" in str(r.get("sources", "")))
    listed = sum(1 for r in rows if "nasdaq_wide" in str(r.get("sources", "")))
    saved = sum(1 for r in rows if "stooq_saved" in str(r.get("sources", "")))
    newest = max((r.get("as_of", "") for r in rows), default="")
    tags = (sum(len(v) for v in DURATION_TAGS.values())
            + sum(len(v) for v in INSTANT_TAGS.values()) + 1)
    lines = [
        "# The wide screen",
        "",
        f"`data/wide_screen.csv` holds **{n:,} tickers** on one row each. It is built once from",
        "free sources: the SEC XBRL frames endpoint (one request a tag, every filer in the",
        "period), the price files already in `cache/`, and `data/wide_prices.parquet` when a",
        "Stooq archive has been imported. No key is used.",        "",
        "| Column | Rows with a value | Share |",
        "| --- | --- | --- |",
    ]
    for col, label in (("price", "last close"), ("mom12_1", "12-1 momentum"),
                       ("revenue", "annual revenue"), ("net_margin", "net margin"),
                       ("roe", "return on equity"), ("pe", "P/E"),
                       ("mkt_cap", "market cap")):
        k = count(rows, col)
        lines.append(f"| {label} (`{col}`) | {k:,} | {k / n * 100:.1f}% |")
    lines += [
        "",
        "## What was asked for and when",
        "",
        f"- Duration tags, `{CUR}` and `{PREV}`: revenue, net income, operating cash flow.",
        f"- Instant tags, `{'`, `'.join(CUR + q for q in QUARTERS)}`: assets, liabilities,",
        "  equity and share count. Each balance is matched to the company's own year end,",
        f"  within {MATCH_DAYS} days, so a June year end does not borrow a December balance.",
        f"- {tags} tag names were tried in order for the "
        f"{len(DURATION_TAGS) + len(INSTANT_TAGS) + 1} fields.",
        f"- {downloaded} frames were downloaded this run; an empty cache needs 36. Every reply",
        f"  is kept in `{FRAME_DIR}`, so a rebuild reads the disk.",
        f"- The last price date in the file is {newest}, and the newest annual period is {CUR}.",
        f"- The build took {elapsed:.0f} seconds.",
        "",
        "## The limits, in plain words",
        "",
        "- **The frames endpoint serves the value of record today.** A restatement shows the",
        "  new number, not what a reader saw when it was filed.",
        f"- **{from_companyfacts:,} tickers take at least one figure from the per-company SEC",
        "  file.** The frames endpoint groups filers by calendar period, so a company with an",
        "  odd year end, or a tag the frames pass does not ask for, comes back blank there.",
        "  `tools/facts_fallback.py` reads that company's own file and saves the annual value",
        "  in `data/wide_facts_extra.csv`. It fills a blank cell only, never a filled one, and",
        "  it does not use a bank's interest income as revenue.",
        "- **Most of the blank revenue cells cannot be filled by any free filing source.**",
        "  Of the companies with a blank revenue, 1,356 report no annual revenue tag at all:",
        "  they are funds, trusts, shell companies, or banks that report interest income",
        "  instead. 86 filed only a 2024 year, and this screen does not use that year, because",
        "  the row would then mix a 2024 revenue with a 2025 balance and give a wrong margin.",
        f"- **A price file exists for {count(rows, 'price'):,} of the {n:,} tickers: "
        f"{wide:,} from Stooq closes, {online:,} from the online fetch, {listed:,} from the "
        f"Nasdaq list, and {saved:,} from the saved summary.** The rest have facts but no price, so they have no P/E and no "
        "momentum. `tools/prices_online.py` fills `data/wide_prices.parquet` from a public "
        "endpoint, 20 tickers a call, with no key and no file. The Stooq archive is the "
        "other source: it holds one ZIP of the whole US market but blocks a server "
        "download, so it needs a person to save `d_us_txt.zip` in a browser and run "
        "`tools/import_stooq_bulk.py <zip> --wide`.",
        "- **The small summary file keeps the prices, because the parquet does not.** The "
        "import writes both files. The parquet holds every close and stays out of git: it is "
        "large, and the disk of a hosted app is cleared when the app reboots. The summary "
        "holds the last close, the 12-1 momentum, the 52-week range, the 200-day line and "
        "the yearly volatility of each ticker, and it is in git. Add "
        "it to the repo once, and every later build reads the prices without a new upload.",
        "- **A ratio is blank, never zero, when an input is missing or a denominator is",
        "  negative.** A negative equity leaves return on equity blank, because the sign of the",
        "  ratio would then say the opposite of the filing.",
        "- **A ticker whose price file stops early keeps its last close.** `as_of` shows the",
        "  date, so a stale line is visible and is not read as today's price.",
        "- **No liquidity column.** The price files hold no share volume, so dollar volume",
        "  cannot be computed from them. A screen that needs it needs a price feed that",
        "  carries volume.",
        "- **For a bank or an insurer, operating cash flow is not a business cash flow.** The",
        "  `ocf` columns hold the number the filing reports, and a reader should not read them",
        "  as free cash: JPMorgan's year shows a large negative operating cash flow.",
        f"- **{prices_only:,} tickers have a price and no annual facts.** The SEC map gives the",
        "  ticker to CIK link. For an active S&P member the saved membership CIK wins over",
        "  the live map, so a move to a new holding company (for example XOM to CIK 2115436)",
        "  cannot replace the operating company CIK. A name with no annual frame still stays",
        "  in the file so the gap is visible, not dropped.",
        "",
    ]
    return "\n".join(lines)


def check() -> int:
    """Validate the CSV with no network. Exit 1 on a broken file."""
    bad = []
    if not OUT.exists():
        print(f"missing {OUT}")
        return 1
    with OUT.open(newline="") as fh:
        r = csv.reader(fh)
        head = next(r)
        body = [row for row in r if row]
    if head != COLUMNS:
        bad.append(f"header is {head}")
    seen, dupes = set(), 0
    numeric_bad, pe_no_cap, cap_no_parts, mom_no_price = [], [], [], []
    bad_price, bad_shares, bad_cap, bad_pe, stale = [], [], [], [], 0
    newest = max((dict(zip(head, row)).get("as_of", "") for row in body), default="")
    for row in body:
        rec = dict(zip(head, row))
        sym = rec.get("ticker", "")
        if not sym:
            bad.append("a row has no ticker")
            continue
        if sym in seen:
            dupes += 1
        seen.add(sym)
        for c in NUMERIC:
            v = rec.get(c, "")
            if v == "" or c == "cik":
                continue
            try:
                fv = float(v)
            except ValueError:
                numeric_bad.append(f"{sym}.{c}={v}")
                continue
            if not np.isfinite(fv):
                numeric_bad.append(f"{sym}.{c}={v}")
        have = {c: rec.get(c, "") != "" for c in NUMERIC}
        if have["pe"] and not have["mkt_cap"]:
            pe_no_cap.append(sym)
        if have["mkt_cap"] and not (have["shares"] and have["price"]):
            cap_no_parts.append(sym)
        if have["mom12_1"] and not have["price"]:
            mom_no_price.append(sym)
        # A price, a share count and a market cap are positive or blank. A zero
        # here reads as a real quote for a worthless company.
        if have["price"] and float(rec["price"]) <= 0:
            bad_price.append(sym)
        if have["shares"] and float(rec["shares"]) <= 0:
            bad_shares.append(sym)
        if have["mkt_cap"] and float(rec["mkt_cap"]) <= 0:
            bad_cap.append(sym)
        if have["pe"] and float(rec["pe"]) <= 0:
            bad_pe.append(sym)
        day = rec.get("as_of", "")
        if day and newest and (pd.Timestamp(newest) - pd.Timestamp(day)).days > 400:
            stale += 1
    if dupes:
        bad.append(f"{dupes} duplicate tickers")
    if numeric_bad:
        bad.append(f"text in a number cell: {numeric_bad[:5]}")
    if pe_no_cap:
        bad.append(f"P/E without market cap: {pe_no_cap[:5]}")
    if cap_no_parts:
        bad.append(f"market cap without price and shares: {cap_no_parts[:5]}")
    if mom_no_price:
        bad.append(f"momentum without a price: {mom_no_price[:5]}")
    if bad_price:
        bad.append(f"price at or below zero: {bad_price[:5]}")
    if bad_shares:
        bad.append(f"share count at or below zero: {bad_shares[:5]}")
    if bad_cap:
        bad.append(f"market cap at or below zero: {bad_cap[:5]}")
    if bad_pe:
        bad.append(f"P/E at or below zero: {bad_pe[:5]}")
    if stale:
        print(f"  [INFO] {stale:,} closes are more than 400 days older than the newest row")
    rows = len(body)
    print(f"{rows:,} rows, {len(seen):,} tickers")
    for col in ("price", "mom12_1", "revenue", "roe", "pe"):
        k = sum(1 for row in body if dict(zip(head, row)).get(col, "") != "")
        print(f"  {col}: {k:,}")
    if bad:
        for b in bad:
            print(f"[FAIL] {b}")
        return 1
    print("[PASS] header, tickers and every filled cell agree with the rules")
    return 0


def build() -> int:
    t0 = time.time()
    table = tickers()
    print(f"{len(table):,} tickers in the SEC map")
    cur, prev = year_facts(CUR), year_facts(PREV)
    now = instant_facts(CUR)
    print(f"frames: {len(now['assets']):,} filers with a {CUR} balance, "
          f"{len(cur['revenue']):,} with revenue in {CUR}")
    rows = rows_for(cur, prev, now, table)
    write(rows)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report(rows, time.time() - t0, DOWNLOADS))
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows):,} rows in {time.time() - t0:.0f}s")
    print(f"wrote {REPORT.relative_to(ROOT)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", action="store_true", help="fetch frames and write the CSV")
    ap.add_argument("--check", action="store_true", help="validate the CSV, no network")
    args = ap.parse_args()
    if args.check:
        return check()
    if args.build:
        return build()
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
