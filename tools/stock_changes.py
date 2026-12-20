#!/usr/bin/env python3
"""What changed for one stock in the last 6 to 12 months.

This helper reads only saved data first: the price files, SEC company facts,
FINRA short interest, SEC Form 4 monthly totals, SEC submissions and the saved
scan archive. A live lookup may ask Yahoo for a fresh price history and SEC for
a fresh filing list; every network failure falls back to the saved copy.

Nothing here changes a score, rank, bucket or buy zone. It only shows what the
saved numbers were and how they moved.

    python tools/stock_changes.py --ticker AAPL --offline
    python tools/stock_changes.py --ticker AAPL --cik 320193
    python tools/stock_changes.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

CACHE = ROOT / "cache"
DATA = ROOT / "data"
WIDE_PRICES = DATA / "wide_prices.parquet"

PRICE_COLUMNS = ["date", "close"]
SHORT_COLUMNS = ["settlement", "short_shares", "days_to_cover", "change_pct",
                 "short_pct_shares_out"]
INSIDER_COLUMNS = ["month", "buy_dollars", "sell_dollars", "net_dollars",
                   "n_buyers", "n_sellers"]

REVENUE_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"]
NET_INCOME_TAGS = ["NetIncomeLoss", "ProfitLoss"]
EPS_TAGS = ["EarningsPerShareDiluted", "EarningsPerShareBasic"]
OCF_TAGS = ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
CAPEX_TAGS = ["PaymentsToAcquirePropertyPlantAndEquipment",
              "PaymentsToAcquireProductiveAssets"]
ASSET_TAGS = ["Assets"]
EQUITY_TAGS = ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
CASH_TAGS = ["CashAndCashEquivalentsAtCarryingValue",
             "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]
DEBT_TAGS = ["LongTermDebtNoncurrent", "LongTermDebt",
             "LongTermDebtAndCapitalLeaseObligations"]
SHARE_TAGS = ["CommonStockSharesOutstanding"]
DILUTED_SHARE_TAGS = ["WeightedAverageNumberOfDilutedSharesOutstanding"]
GROSS_PROFIT_TAGS = ["GrossProfit"]
OPERATING_INCOME_TAGS = ["OperatingIncomeLoss"]

FORM_PLAIN = {
    "3": "Insider initial holding (Form 3)",
    "4": "Insider trade (Form 4)",
    "5": "Insider annual holdings (Form 5)",
    "10-K": "Annual report",
    "10-Q": "Quarterly report",
    "8-K": "Current report (material event)",
    "8-K/A": "Amended current report",
    "DEF 14A": "Proxy statement",
    "DEFA14A": "Additional proxy material",
    "144": "Proposed insider sale (Form 144)",
    "SC 13G": "Passive large holder",
    "SC 13G/A": "Passive large holder (amended)",
    "SCHEDULE 13G": "Passive large holder",
    "SCHEDULE 13G/A": "Passive large holder (amended)",
    "13F-HR": "Institutional holdings",
    "424B2": "Prospectus supplement",
    "FWP": "Free writing prospectus",
    "SD": "Special dividend or distribution",
    "25-NSE": "Delisting notice",
    "PX14A6G": "Shareholder proxy solicitation",
}


def _num(value) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if np.isfinite(out) else float("nan")


def _ticker(value) -> str:
    return str(value or "").strip().upper().replace(".", "-")


def _cik10(value) -> str:
    """A CIK as 10 digits, even when a CSV read it as 12659.0."""
    s = str(value or "").strip()
    if not s or s.lower() == "nan":
        return ""
    try:
        s = str(int(float(s)))
    except (TypeError, ValueError):
        pass
    return s.zfill(10)


def _clean_price_frame(frame, date_col: str = "date", close_col: str = "close") -> pd.DataFrame:
    """A date/close frame with positive closes, one row a date, sorted."""
    if frame is None or not isinstance(frame, pd.DataFrame) or frame.empty:
        return pd.DataFrame(columns=PRICE_COLUMNS)
    if date_col not in frame.columns or close_col not in frame.columns:
        return pd.DataFrame(columns=PRICE_COLUMNS)
    d = frame[[date_col, close_col]].copy()
    d.columns = PRICE_COLUMNS
    d["date"] = (pd.to_datetime(d["date"], errors="coerce", utc=True)
                 .dt.tz_convert(None).dt.normalize())
    d["close"] = pd.to_numeric(d["close"], errors="coerce")
    d = d.dropna(subset=["date", "close"])
    d = d[d["close"] > 0]
    d = d.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)
    return d


def load_price_history(ticker: str, allow_network: bool = False,
                       cache_dir=None) -> tuple[pd.DataFrame, str]:
    """(date, close) history and a plain source label, or an empty frame."""
    t = _ticker(ticker)
    if not t:
        return pd.DataFrame(columns=PRICE_COLUMNS), ""
    base = Path(cache_dir) if cache_dir else CACHE
    ohlcv = None
    try:
        import ohlcv as _ol
        ohlcv = _ol
    except Exception:
        ohlcv = None
    if allow_network and ohlcv is not None:
        try:
            # Five years, so the 3-year chart and the last 3 calendar-year
            # returns have a full history to read.
            got = ohlcv.fetch_ohlcv(t, period="5y", refresh=True, cache_dir=cache_dir)
            if got.get("ok"):
                d = ohlcv.load_daily(t, cache_dir=cache_dir)
                out = _clean_price_frame(d, "datetime", "close")
                if not out.empty:
                    return out, "Yahoo Finance daily history (fresh)"
        except Exception:
            pass
    candidates: list[tuple[pd.DataFrame, str]] = []
    if ohlcv is not None:
        try:
            d = ohlcv.load_daily(t, cache_dir=cache_dir)
            out = _clean_price_frame(d, "datetime", "close")
            if out.empty:
                out = _clean_price_frame(d, "date", "close")
            if not out.empty:
                candidates.append((out, "Yahoo Finance daily history (saved)"))
        except Exception:
            pass
    try:
        if WIDE_PRICES.exists():
            try:
                d = pd.read_parquet(WIDE_PRICES, filters=[("ticker", "==", t)])
            except Exception:
                d = pd.read_parquet(WIDE_PRICES)
                d = d[d["ticker"].astype(str).str.upper().eq(t)]
            out = _clean_price_frame(d, "date", "adjClose")
            if not out.empty:
                candidates.append((out, "saved wide price file"))
    except Exception:
        pass
    for name, label in ((f"daily_{t}.csv", "saved daily price file"),
                        (f"tiingo2_{t}.csv", "saved Tiingo price file")):
        path = base / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else ("close" if "close" in d.columns else "")
            if col:
                out = _clean_price_frame(d, "date", col)
                if not out.empty:
                    candidates.append((out, label))
        except Exception:
            continue
    if not candidates:
        return pd.DataFrame(columns=PRICE_COLUMNS), ""
    # Prefer the longest saved history, then add any newer dates from another
    # source. A short wide-price file must not hide a full daily history.
    primary, primary_label = max(candidates, key=lambda x: (len(x[0]), x[0]["date"].iloc[-1]))
    out = primary.copy()
    label = primary_label
    last = out["date"].iloc[-1]
    newer = [(f, l) for f, l in candidates if f["date"].iloc[-1] > last]
    if newer:
        extra, extra_label = max(newer, key=lambda x: x[0]["date"].iloc[-1])
        add = extra[extra["date"] > last]
        if not add.empty:
            out = _clean_price_frame(pd.concat([out, add], ignore_index=True))
            label = f"{primary_label} + {extra_label} (newer dates)"
    return out, label


def price_changes(price_df, months=(1, 3, 6, 12, 36), level: float | None = None) -> dict:
    """Price moves over 1, 3, 6, 12 and 36 months, the 52-week range and month ends.

    When level is given, also count how many saved closes were at or above it.
    The result also carries 36 month-end closes and the price return for each
    of the last 3 calendar years plus the current year to date.
    """
    d = _clean_price_frame(price_df)
    if d.empty:
        return {"ok": False, "error": "No price history."}
    last = d.iloc[-1]
    last_date = pd.Timestamp(last["date"])
    last_close = float(last["close"])
    periods = []
    for m in months:
        target = last_date - pd.DateOffset(months=int(m))
        past = d[d["date"] <= target]
        if past.empty:
            periods.append({"months": int(m), "from_date": "", "from_close": np.nan,
                            "change_pct": np.nan})
            continue
        base_row = past.iloc[-1]
        base_close = float(base_row["close"])
        periods.append({
            "months": int(m),
            "from_date": pd.Timestamp(base_row["date"]).date().isoformat(),
            "from_close": base_close,
            "change_pct": ((last_close / base_close) - 1.0) * 100.0 if base_close > 0 else np.nan,
        })
    window = d[d["date"] >= last_date - pd.DateOffset(months=12)]
    if window.empty:
        window = d
    hi_row = window.loc[window["close"].idxmax()]
    lo_row = window.loc[window["close"].idxmin()]
    hi = float(hi_row["close"])
    lo = float(lo_row["close"])
    mdf = d.copy()
    mdf["month"] = mdf["date"].dt.to_period("M")
    month_end = mdf.groupby("month", as_index=False).tail(1).sort_values("date")

    def _month_rows(frame: pd.DataFrame) -> list[dict]:
        rows = []
        prev_close = np.nan
        for _, row in frame.iterrows():
            close = float(row["close"])
            rows.append({
                "month": str(row["month"]),
                "date": pd.Timestamp(row["date"]).date().isoformat(),
                "close": close,
                "change_pct": ((close / prev_close) - 1.0) * 100.0
                if np.isfinite(prev_close) and prev_close > 0 else np.nan,
            })
            prev_close = close
        return rows

    monthly = _month_rows(month_end.tail(12).reset_index(drop=True))
    monthly_long = _month_rows(month_end.tail(36).reset_index(drop=True))

    # Price return per calendar year: from the prior year's last close (or the
    # first saved close) to the last close of the year. The current year is
    # marked as year to date unless it ends on 31 December.
    year_returns = []
    years_seen = sorted({int(pd.Timestamp(x).year) for x in d["date"]})
    current_year = int(last_date.year)
    for y in [v for v in years_seen if v >= current_year - 3]:
        in_year = d[pd.to_datetime(d["date"]).dt.year == y]
        if in_year.empty:
            continue
        before = d[pd.to_datetime(d["date"]).dt.year < y]
        end_row = in_year.iloc[-1]
        if not before.empty:
            start_row, basis = before.iloc[-1], "prior year close"
        else:
            start_row, basis = in_year.iloc[0], "first saved close"
            # History that starts late in a year covers only part of it. Leave
            # that partial year out instead of showing a short window as a
            # full-year return.
            if pd.Timestamp(start_row["date"]).day_of_year > 60:
                continue
        start_close = float(start_row["close"])
        end_close = float(end_row["close"])
        ytd = y == current_year and not (last_date.month == 12 and last_date.day == 31)
        year_returns.append({
            "year": str(y),
            "label": f"{y} (year to date)" if ytd else str(y),
            "start_date": pd.Timestamp(start_row["date"]).date().isoformat(),
            "start_close": start_close,
            "end_date": pd.Timestamp(end_row["date"]).date().isoformat(),
            "end_close": end_close,
            "start_basis": basis,
            "return_pct": ((end_close / start_close) - 1.0) * 100.0
            if start_close > 0 else np.nan,
        })
    hist_hi_row = d.loc[d["close"].idxmax()]
    hist_lo_row = d.loc[d["close"].idxmin()]
    out = {
        "ok": True,
        "latest_date": last_date.date().isoformat(),
        "latest_close": last_close,
        "first_date": pd.Timestamp(d["date"].iloc[0]).date().isoformat(),
        "rows": int(len(d)),
        "periods": periods,
        "high_52": hi,
        "low_52": lo,
        "high_date": pd.Timestamp(hi_row["date"]).date().isoformat(),
        "low_date": pd.Timestamp(lo_row["date"]).date().isoformat(),
        "pct_from_high": ((last_close / hi) - 1.0) * 100.0 if hi > 0 else np.nan,
        "pct_above_low": ((last_close / lo) - 1.0) * 100.0 if lo > 0 else np.nan,
        "range_pos_pct": ((last_close - lo) / (hi - lo)) * 100.0 if hi > lo else np.nan,
        "history_high": float(hist_hi_row["close"]),
        "history_high_date": pd.Timestamp(hist_hi_row["date"]).date().isoformat(),
        "history_low": float(hist_lo_row["close"]),
        "history_low_date": pd.Timestamp(hist_lo_row["date"]).date().isoformat(),
        "history_rows": int(len(d)),
        "monthly": monthly,
        "monthly_long": monthly_long,
        "year_returns": year_returns,
    }
    lvl = _num(level)
    if np.isfinite(lvl) and lvl > 0:
        above = d[d["close"] >= lvl]
        out["level"] = float(lvl)
        out["days_above_level"] = int(len(above))
        out["pct_days_above_level"] = (len(above) / len(d) * 100.0) if len(d) else np.nan
        out["first_date_above_level"] = (pd.Timestamp(above["date"].iloc[0]).date().isoformat()
                                         if len(above) else "")
        out["last_date_above_level"] = (pd.Timestamp(above["date"].iloc[-1]).date().isoformat()
                                        if len(above) else "")
    return out


def _series_from_facts(us_gaap: dict, tags: list[str], kind: str, unit: str) -> pd.DataFrame:
    """All tags' facts for a period kind, latest filing wins per period end.

    A company can stop using one tag and start another (for example Revenues
    before 2018 and RevenueFromContractWithCustomerExcludingAssessedTax after).
    Merge every tag so the series does not stop at the old tag's last year.
    kind is 'q' (quarter), 'a' (year) or 'instant' (balance sheet).
    """
    empty = pd.DataFrame(columns=["period_end", "value", "filed", "form", "tag"])
    if not isinstance(us_gaap, dict):
        return empty
    best: dict[str, dict] = {}
    for rank, tag in enumerate(tags):
        units = (us_gaap.get(tag) or {}).get("units") or {}
        rows = units.get(unit) or []
        for x in rows:
            if not isinstance(x, dict):
                continue
            form = str(x.get("form", "") or "")
            end = str(x.get("end", "") or "")
            if not end or "val" not in x:
                continue
            if not form.startswith(("10-Q", "10-K", "20-F", "40-F")):
                continue
            if kind in ("q", "a"):
                start = x.get("start")
                if not start:
                    continue
                try:
                    days = (pd.Timestamp(end) - pd.Timestamp(start)).days
                except (TypeError, ValueError):
                    continue
                if kind == "q" and not (60 <= days <= 110):
                    continue
                if kind == "a" and not (330 <= days <= 400):
                    continue
            else:
                if x.get("start"):
                    continue
            filed = str(x.get("filed", "") or "")
            try:
                val = float(x["val"])
            except (TypeError, ValueError):
                continue
            if not np.isfinite(val):
                continue
            prev = best.get(end)
            if (prev is None or filed > prev["filed"]
                    or (filed == prev["filed"] and rank < prev["_rank"])):
                best[end] = {"period_end": end, "value": val, "filed": filed,
                             "form": form, "tag": tag, "_rank": rank}
    if not best:
        return empty
    out = pd.DataFrame(best.values()).sort_values("period_end").reset_index(drop=True)
    return out.drop(columns=["_rank"])


def _margin_series(rev: pd.DataFrame, num: pd.DataFrame) -> pd.DataFrame:
    """num / rev * 100 for period ends that match within 20 days."""
    empty = pd.DataFrame(columns=["period_end", "value", "filed", "form", "tag"])
    if rev is None or rev.empty or num is None or num.empty:
        return empty
    rows = []
    for _, r in rev.iterrows():
        try:
            end = pd.Timestamp(r["period_end"])
        except (TypeError, ValueError):
            continue
        near = num.copy()
        near["_gap"] = (pd.to_datetime(near["period_end"], errors="coerce") - end).abs().dt.days
        near = near.dropna(subset=["_gap"])
        near = near[near["_gap"] <= 20]
        if near.empty:
            continue
        n = near.sort_values("_gap").iloc[0]
        rev_val = _num(r["value"])
        num_val = _num(n["value"])
        if not (np.isfinite(rev_val) and rev_val > 0 and np.isfinite(num_val)):
            continue
        rows.append({
            "period_end": str(r["period_end"]),
            "value": (num_val / rev_val) * 100.0,
            "filed": max(str(r.get("filed", "")), str(n.get("filed", ""))),
            "form": str(r.get("form", "")),
            "tag": "margin",
        })
    return pd.DataFrame(rows).sort_values("period_end").reset_index(drop=True) if rows else empty


def _summarise_series(df: pd.DataFrame, metric: str, unit: str,
                      period_type: str, periods: int = 5) -> dict | None:
    if df is None or df.empty:
        return None
    d = df.sort_values("period_end").tail(max(2, int(periods))).reset_index(drop=True)
    latest = d.iloc[-1]
    latest_end = pd.Timestamp(latest["period_end"])
    latest_val = _num(latest["value"])
    prior = d.iloc[-2] if len(d) >= 2 else None
    prior_val = _num(prior["value"]) if prior is not None else np.nan
    year_row = None
    if len(d) >= 2:
        target = latest_end - pd.DateOffset(years=1)
        earlier = d.iloc[:-1].copy()
        earlier["_gap"] = (pd.to_datetime(earlier["period_end"], errors="coerce") - target).abs().dt.days
        earlier = earlier.dropna(subset=["_gap"])
        earlier = earlier[earlier["_gap"] <= 60]
        if not earlier.empty:
            year_row = earlier.sort_values("_gap").iloc[0]
    year_val = _num(year_row["value"]) if year_row is not None else np.nan
    is_pct = unit == "%"

    def change_pct(a, b):
        if np.isfinite(a) and np.isfinite(b) and b > 0:
            return ((a / b) - 1.0) * 100.0
        return np.nan

    def change_abs(a, b):
        if np.isfinite(a) and np.isfinite(b):
            return a - b
        return np.nan

    return {
        "metric": metric,
        "unit": unit,
        "period_type": period_type,
        "latest_period": str(latest["period_end"]),
        "latest_value": latest_val,
        "latest_filed": str(latest.get("filed", "") or ""),
        "prior_period": str(prior["period_end"]) if prior is not None else "",
        "prior_value": prior_val,
        "change_pct": change_abs(latest_val, prior_val) if is_pct else change_pct(latest_val, prior_val),
        "change_abs": change_abs(latest_val, prior_val),
        "year_ago_period": str(year_row["period_end"]) if year_row is not None else "",
        "year_ago_value": year_val,
        "year_change_pct": change_abs(latest_val, year_val) if is_pct else change_pct(latest_val, year_val),
        "year_change_abs": change_abs(latest_val, year_val),
        "change_unit": "pp" if is_pct else "%",
    }


def fundamental_changes(us_gaap: dict, periods: int = 5) -> dict:
    """Quarterly or yearly changes for the main filed numbers."""
    if not isinstance(us_gaap, dict) or not us_gaap:
        return {"ok": False, "error": "No SEC facts.", "rows": []}
    specs = [
        ("Revenue", "USD", [("q", REVENUE_TAGS), ("a", REVENUE_TAGS)]),
        ("Net income", "USD", [("q", NET_INCOME_TAGS), ("a", NET_INCOME_TAGS)]),
        ("Diluted EPS", "USD/shares", [("q", EPS_TAGS), ("a", EPS_TAGS)]),
        ("Operating cash flow", "USD", [("q", OCF_TAGS), ("a", OCF_TAGS)]),
        ("Capital spending", "USD", [("q", CAPEX_TAGS), ("a", CAPEX_TAGS)]),
        ("Total assets", "USD", [("instant", ASSET_TAGS)]),
        ("Equity", "USD", [("instant", EQUITY_TAGS)]),
        ("Cash", "USD", [("instant", CASH_TAGS)]),
        ("Long-term debt", "USD", [("instant", DEBT_TAGS)]),
        ("Shares outstanding", "shares", [("instant", SHARE_TAGS),
                                          ("q", DILUTED_SHARE_TAGS),
                                          ("a", DILUTED_SHARE_TAGS)]),
    ]
    rows = []
    series_cache: dict[tuple, pd.DataFrame] = {}

    def get_series(kind: str, tags: list[str], unit: str) -> pd.DataFrame:
        key = (kind, tuple(tags), unit)
        if key not in series_cache:
            series_cache[key] = _series_from_facts(us_gaap, tags, kind, unit)
        return series_cache[key]

    for metric, unit, options in specs:
        chosen = None
        chosen_kind = ""
        chosen_end = ""
        for kind, tags in options:
            s = get_series(kind, tags, unit)
            if s.empty:
                continue
            end = str(s["period_end"].max())
            if chosen is None or end > chosen_end:
                chosen, chosen_kind, chosen_end = s, kind, end
        if chosen is None:
            continue
        period_type = {"q": "Quarter", "a": "Year", "instant": "Balance"}.get(chosen_kind, chosen_kind)
        row = _summarise_series(chosen, metric, unit, period_type, periods=periods)
        if row:
            rows.append(row)

    # Margins use the more recent of the quarterly and yearly revenue series.
    q_rev = get_series("q", REVENUE_TAGS, "USD")
    a_rev = get_series("a", REVENUE_TAGS, "USD")
    if not q_rev.empty and (a_rev.empty or str(q_rev["period_end"].max()) >= str(a_rev["period_end"].max())):
        rev_kind = "q"
    else:
        rev_kind = "a"
    rev = get_series(rev_kind, REVENUE_TAGS, "USD")
    if not rev.empty:
        for label, tags in (("Gross margin", GROSS_PROFIT_TAGS),
                            ("Operating margin", OPERATING_INCOME_TAGS)):
            num = get_series(rev_kind, tags, "USD")
            margin = _margin_series(rev, num)
            row = _summarise_series(margin, label, "%",
                                    "Quarter" if rev_kind == "q" else "Year", periods=periods)
            if row:
                rows.append(row)
    if not rows:
        return {"ok": False, "error": "No usable SEC facts.", "rows": []}
    latest_filed = max((r.get("latest_filed", "") for r in rows), default="")
    return {"ok": True, "rows": rows, "latest_filed": latest_filed,
            "source": "SEC company facts"}


def statement_reports(us_gaap: dict, years: int = 3, quarters: int = 12) -> dict:
    """Annual and quarterly statement lines for the last N periods, from SEC facts.

    Only values tagged in a 10-K/10-Q/20-F/40-F are used. A line the filing does
    not tag stays blank; no value is filled in. Money is in millions of dollars,
    except the diluted EPS, which is dollars per share.

    Quarterly rows hold only the three-month periods that the filings tag.
    Many companies do not tag the fourth quarter on its own in a 10-K, so the
    fourth-quarter row can be blank. This is a data fact, not an error.
    """
    ann_cols = ["Fiscal year end", "Revenue ($m)", "Gross profit ($m)",
                "Operating income ($m)", "Net income ($m)", "Diluted EPS ($)",
                "Operating cash flow ($m)", "Capital spending ($m)",
                "Free cash flow ($m)", "Total assets ($m)", "Equity ($m)",
                "Cash ($m)", "Long-term debt ($m)"]
    qtr_cols = ["Quarter end", "Revenue ($m)", "Gross profit ($m)",
                "Operating income ($m)", "Net income ($m)", "Diluted EPS ($)",
                "Operating cash flow ($m)", "Free cash flow ($m)"]
    out = {"ok": False, "annual": pd.DataFrame(columns=ann_cols),
           "quarterly": pd.DataFrame(columns=qtr_cols)}
    if not isinstance(us_gaap, dict) or not us_gaap:
        return out
    flow_specs = [
        ("Revenue", REVENUE_TAGS, "USD"),
        ("Gross profit", GROSS_PROFIT_TAGS, "USD"),
        ("Operating income", OPERATING_INCOME_TAGS, "USD"),
        ("Net income", NET_INCOME_TAGS, "USD"),
        ("Diluted EPS", EPS_TAGS, "USD/shares"),
        ("Operating cash flow", OCF_TAGS, "USD"),
        ("Capital spending", CAPEX_TAGS, "USD"),
    ]
    inst_specs = [
        ("Total assets", ASSET_TAGS, "USD"),
        ("Equity", EQUITY_TAGS, "USD"),
        ("Cash", CASH_TAGS, "USD"),
        ("Long-term debt", DEBT_TAGS, "USD"),
    ]
    cache: dict[tuple, pd.DataFrame] = {}

    def series(kind: str, tags: list[str], unit: str) -> pd.DataFrame:
        key = (kind, tuple(tags), unit)
        if key not in cache:
            cache[key] = _series_from_facts(us_gaap, tags, kind, unit)
        return cache[key]

    def near(frame: pd.DataFrame, end: str, days: int = 10) -> float:
        if frame is None or frame.empty:
            return np.nan
        ends = pd.to_datetime(frame["period_end"], errors="coerce")
        gap = (ends - pd.Timestamp(end)).abs().dt.days.dropna()
        if gap.empty or gap.min() > days:
            return np.nan
        return _num(frame.iloc[int(gap.idxmin())]["value"])

    def build(kind: str, limit: int) -> pd.DataFrame:
        frame_map: dict[str, pd.DataFrame] = {}
        ends: set[str] = set()
        for label, tags, unit in flow_specs:
            f = series(kind, tags, unit)
            if not f.empty:
                frame_map[label] = f
                ends.update(str(x) for x in f["period_end"])
        if kind == "a":
            for label, tags, unit in inst_specs:
                f = series("instant", tags, unit)
                if not f.empty:
                    frame_map[label] = f
        if not ends:
            return pd.DataFrame()
        rows = []
        for end in sorted(ends)[-max(1, int(limit)):]:
            vals = {label: near(f, end) for label, f in frame_map.items()}
            ocf, capex = vals.get("Operating cash flow", np.nan), vals.get("Capital spending", np.nan)
            fcf = (ocf - abs(capex)) if (np.isfinite(ocf) and np.isfinite(capex)) else np.nan
            row: dict = {"Fiscal year end" if kind == "a" else "Quarter end": end}
            for label, col in (("Revenue", "Revenue ($m)"), ("Gross profit", "Gross profit ($m)"),
                               ("Operating income", "Operating income ($m)"),
                               ("Net income", "Net income ($m)"), ("Diluted EPS", "Diluted EPS ($)"),
                               ("Operating cash flow", "Operating cash flow ($m)"),
                               ("Capital spending", "Capital spending ($m)")):
                v = vals.get(label, np.nan)
                if label == "Diluted EPS":
                    row[col] = round(v, 2) if np.isfinite(v) else np.nan
                elif label == "Capital spending":
                    row[col] = round(abs(v) / 1e6, 1) if np.isfinite(v) else np.nan
                else:
                    row[col] = round(v / 1e6, 1) if np.isfinite(v) else np.nan
            row["Free cash flow ($m)"] = round(fcf / 1e6, 1) if np.isfinite(fcf) else np.nan
            if kind == "a":
                for label, col in (("Total assets", "Total assets ($m)"), ("Equity", "Equity ($m)"),
                                   ("Cash", "Cash ($m)"), ("Long-term debt", "Long-term debt ($m)")):
                    v = vals.get(label, np.nan)
                    row[col] = round(v / 1e6, 1) if np.isfinite(v) else np.nan
            rows.append(row)
        cols = ann_cols if kind == "a" else qtr_cols
        return pd.DataFrame(rows, columns=cols)

    annual = build("a", years)
    quarterly = build("q", quarters)
    if not annual.empty:
        annual = annual.reset_index(drop=True)
    if not quarterly.empty:
        quarterly = quarterly.reset_index(drop=True)
    out["annual"] = annual
    out["quarterly"] = quarterly
    out["ok"] = not (annual.empty and quarterly.empty)
    return out


def _cached_gaap(cik: str, cache_dir=None) -> dict:
    cik10 = _cik10(cik)
    if not cik10.strip("0"):
        return {}
    base = Path(cache_dir) if cache_dir else CACHE
    path = base / f"facts_{cik10}.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
        return data.get("facts", {}).get("us-gaap", {}) or {}
    except (OSError, ValueError, TypeError):
        return {}


def _filings_from_facts(cik10: str, months: int, cache_dir=None) -> dict | None:
    """Recent filing dates from saved company facts when no submissions list exists."""
    base = Path(cache_dir) if cache_dir else CACHE
    path = base / f"facts_{cik10}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError, TypeError):
        return None
    us = (data.get("facts") or {}).get("us-gaap") or {}
    if not isinstance(us, dict) or not us:
        return None
    cutoff = (pd.Timestamp.today().normalize() - pd.DateOffset(months=max(1, int(months)))).date().isoformat()
    cik_path = str(int(cik10)) if cik10.isdigit() else ""
    seen: dict[tuple, dict] = {}
    for body in us.values():
        if not isinstance(body, dict):
            continue
        for rows in (body.get("units") or {}).values():
            for x in rows or []:
                if not isinstance(x, dict):
                    continue
                filed = str(x.get("filed", "") or "")
                form = str(x.get("form", "") or "")
                if not filed or not form or filed < cutoff:
                    continue
                accn = str(x.get("accn", "") or "").replace("-", "")
                key = (filed, form, accn)
                if key in seen:
                    continue
                link = (f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{accn}/"
                        if accn and cik_path else "")
                seen[key] = {"filed": filed, "form": form, "period": "",
                             "description": FORM_PLAIN.get(form, form), "link": link}
    rows = sorted(seen.values(), key=lambda r: r["filed"], reverse=True)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["form"]] = counts.get(r["form"], 0) + 1
    return {"ok": True, "rows": rows[:1000], "total": len(rows), "counts": counts,
            "latest_date": rows[0]["filed"] if rows else "",
            "source": "SEC company facts"}


def recent_filings(cik: str, months: int = 12, payload: dict | None = None,
                   allow_fetch: bool = False, cache_dir=None) -> dict:
    """Recent SEC filings from the saved submissions list, or a fresh copy."""
    cik10 = _cik10(cik)
    if not cik10.strip("0"):
        return {"ok": False, "error": "No CIK.", "rows": [], "counts": {}}
    base = Path(cache_dir) if cache_dir else CACHE
    if payload is None:
        for name in (f"sub_sic_{cik10}.json", f"sub_{cik10}.json",
                     f"sub_{int(cik10)}.json"):
            path = base / name
            if not path.exists():
                continue
            try:
                payload = json.loads(path.read_text())
                break
            except (OSError, ValueError):
                continue
    if payload is None and allow_fetch:
        try:
            import sec_helpers as sh
            r = sh.sec_get(f"https://data.sec.gov/submissions/CIK{cik10}.json",
                           cache_name=f"sub_sic_{cik10}.json", timeout=15)
            if r is not None and r.status_code == 200:
                payload = r.json()
        except Exception:
            payload = None
    if not isinstance(payload, dict):
        fallback = _filings_from_facts(cik10, months, cache_dir=cache_dir)
        if fallback is not None:
            return fallback
        return {"ok": False, "error": "No saved SEC filing list.", "rows": [], "counts": {}}
    rec = payload.get("filings", {}).get("recent", {}) or {}
    forms = rec.get("form", []) or []
    dates = rec.get("filingDate", []) or []
    periods = rec.get("reportDate", []) or []
    accs = rec.get("accessionNumber", []) or []
    docs = rec.get("primaryDocument", []) or []
    items = rec.get("items", []) or []
    cutoff = (pd.Timestamp.today().normalize() - pd.DateOffset(months=max(1, int(months)))).date().isoformat()
    cik_path = str(int(cik10)) if cik10.isdigit() else ""
    rows = []
    for i, form in enumerate(forms):
        day = str(dates[i]) if i < len(dates) else ""
        if not day or day < cutoff:
            continue
        acc = str(accs[i]).replace("-", "") if i < len(accs) else ""
        doc = str(docs[i]) if i < len(docs) else ""
        link = (f"https://www.sec.gov/Archives/edgar/data/{cik_path}/{acc}/{doc}"
                if acc and doc and cik_path else "")
        desc = FORM_PLAIN.get(str(form), str(form))
        if str(form).startswith("8-K"):
            raw = [x.strip() for x in str(items[i] if i < len(items) else "").split(",") if x.strip()]
            try:
                from filing_events import EIGHT_K_ITEMS
                known = [f"Item {c}: {EIGHT_K_ITEMS[c][0]}" for c in raw if c in EIGHT_K_ITEMS]
                if known:
                    desc = f"{form} — " + "; ".join(known)
            except Exception:
                pass
        rows.append({"filed": day, "form": str(form),
                     "period": str(periods[i]) if i < len(periods) and periods[i] else "",
                     "description": desc, "link": link})
    rows.sort(key=lambda r: r["filed"], reverse=True)
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["form"]] = counts.get(r["form"], 0) + 1
    return {"ok": True, "rows": rows[:1000], "total": len(rows), "counts": counts,
            "latest_date": rows[0]["filed"] if rows else "",
            "source": "SEC submissions"}


def scan_history(ticker: str, months: int = 12, scans_dir=None) -> pd.DataFrame:
    """Score, status and price from saved scans in the last N months."""
    t = _ticker(ticker)
    folder = Path(scans_dir) if scans_dir else CACHE / "scans"
    index_path = folder / "index.csv"
    if not t or not index_path.exists():
        return pd.DataFrame()
    try:
        idx = pd.read_csv(index_path)
    except Exception:
        return pd.DataFrame()
    if idx.empty or "file" not in idx.columns:
        return pd.DataFrame()
    cutoff = pd.Timestamp.today().normalize() - pd.DateOffset(months=max(1, int(months)))
    rows = []
    for _, r in idx.iterrows():
        saved = pd.to_datetime(r.get("saved_utc"), errors="coerce", utc=True)
        if pd.isna(saved) or saved.tz_localize(None) < cutoff:
            continue
        path = folder / str(r["file"])
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path, dtype={"Ticker": str}, keep_default_na=False, na_values=[""])
        except Exception:
            continue
        if "Ticker" not in d.columns:
            continue
        hit = d[d["Ticker"].astype(str).str.upper().eq(t)]
        if hit.empty:
            continue
        row = hit.iloc[0]
        rows.append({
            "saved_utc": saved.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "slot": str(r.get("slot", "") or ""),
            "score": _num(row.get("Composite Score")),
            "status": str(row.get("Status", "") or ""),
            "price": _num(row.get("Price")),
            "safe_buy": _num(row.get("Safe Buy / Stop")),
            "action": str(row.get("Action", "") or ""),
            "test_record": str(row.get("Test Record", "") or ""),
            "evidence_coverage": _num(row.get("Evidence Coverage %")),
        })
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values("saved_utc").reset_index(drop=True)


def build_changes(ticker: str, cik: str = "", us_gaap: dict | None = None,
                  price_df=None, allow_network: bool = False,
                  shares_out: float | None = None, cache_dir=None,
                  scans_dir=None, safe_buy: float | None = None) -> dict:
    """All saved 6-12 month change sections for one stock."""
    t = _ticker(ticker)
    out = {"ticker": t, "ok": False, "price": {}, "fundamentals": {},
           "short": {}, "insider": {}, "filings": {}, "scans": {}, "notes": []}
    if price_df is None:
        price_df, price_source = load_price_history(t, allow_network=allow_network,
                                                    cache_dir=cache_dir)
    else:
        price_source = "supplied"
    pc = price_changes(price_df, level=safe_buy)
    if pc.get("ok"):
        pc["source"] = price_source
    out["price"] = pc

    if us_gaap is None and cik:
        if allow_network:
            try:
                import sec_helpers as sh
                us_gaap = sh.fetch_gaap_facts(_cik10(cik), max_age_days=1.0)
            except Exception:
                us_gaap = None
        if not us_gaap:
            us_gaap = _cached_gaap(cik, cache_dir=cache_dir)
    out["fundamentals"] = fundamental_changes(us_gaap or {})
    if shares_out is None:
        for r in out["fundamentals"].get("rows", []):
            if r.get("metric") == "Shares outstanding":
                v = _num(r.get("latest_value"))
                if np.isfinite(v) and v > 0:
                    shares_out = v
                break

    try:
        import market_signals as ms
        sh_df = ms.short_history(t, months=12, shares_out=shares_out)
        out["short"] = {"ok": not sh_df.empty, "rows": sh_df.to_dict("records")}
        ins_df = ms.insider_history(t, months=12)
        out["insider"] = {"ok": not ins_df.empty, "rows": ins_df.to_dict("records")}
    except Exception as exc:
        out["notes"].append(f"Market signals unavailable: {type(exc).__name__}")

    out["filings"] = (recent_filings(cik, months=36, allow_fetch=allow_network,
                                     cache_dir=cache_dir) if cik else
                      {"ok": False, "error": "No CIK.", "rows": [], "counts": {}})
    sh = scan_history(t, months=12, scans_dir=scans_dir)
    out["scans"] = {"ok": not sh.empty, "rows": sh.to_dict("records")}
    out["ok"] = bool(
        out["price"].get("ok") or out["fundamentals"].get("ok")
        or out["short"].get("ok") or out["insider"].get("ok")
        or out["filings"].get("ok") or out["scans"].get("ok")
    )
    return out


def self_check() -> bool:
    """Offline hand-worked cases. No network and no writes."""
    assert _cik10("12659.0") == "0000012659" and _cik10("0000320193") == "0000320193"
    # Price moves: 25 monthly closes from 100 to 124.
    dates = [pd.Timestamp("2024-01-31") + pd.DateOffset(months=i) for i in range(25)]
    closes = [100.0 + i for i in range(25)]
    px = pd.DataFrame({"date": dates, "close": closes})
    pc = price_changes(px)
    assert pc["ok"] and pc["latest_close"] == 124.0
    by_m = {p["months"]: p for p in pc["periods"]}
    assert abs(by_m[12]["change_pct"] - ((124.0 / 112.0 - 1) * 100)) < 1e-9
    assert abs(by_m[6]["change_pct"] - ((124.0 / 118.0 - 1) * 100)) < 1e-9
    assert abs(by_m[1]["change_pct"] - ((124.0 / 123.0 - 1) * 100)) < 1e-9
    assert pc["high_52"] == 124.0 and pc["low_52"] == 112.0
    assert len(pc["monthly"]) == 12
    assert pc["history_high"] == 124.0 and pc["history_low"] == 100.0
    pcl = price_changes(px, level=120.0)
    assert pcl["days_above_level"] == 5 and abs(pcl["pct_days_above_level"] - 20.0) < 1e-9
    assert pcl["first_date_above_level"] == "2025-09-30"
    assert price_changes(pd.DataFrame(columns=PRICE_COLUMNS))["ok"] is False
    assert len(pc["monthly_long"]) == 25
    yr = {r["year"]: r for r in pc["year_returns"]}
    assert abs(yr["2024"]["return_pct"] - 11.0) < 1e-9
    assert abs(yr["2025"]["return_pct"] - ((123.0 / 111.0 - 1) * 100)) < 1e-9
    assert abs(yr["2026"]["return_pct"] - ((124.0 / 123.0 - 1) * 100)) < 1e-9
    assert yr["2026"]["start_date"] == "2025-12-31"
    assert "year to date" in yr["2026"]["label"]
    late = pd.DataFrame({"date": pd.to_datetime(["2024-12-19", "2024-12-31", "2025-12-31"]),
                         "close": [100.0, 102.0, 110.0]})
    late_yr = {r["year"]: r for r in price_changes(late)["year_returns"]}
    assert "2024" not in late_yr and abs(late_yr["2025"]["return_pct"] - 7.8431372549) < 1e-6

    # SEC facts: quarterly revenue, a restated duplicate, assets and margins.
    def qrow(end, start, val, filed="2026-05-01", form="10-Q"):
        return {"end": end, "start": start, "val": val, "filed": filed, "form": form}

    us = {
        "Revenues": {"units": {"USD": [
            qrow("2025-03-31", "2025-01-01", 100e6, "2025-05-01"),
            qrow("2025-06-30", "2025-04-01", 110e6, "2025-08-01"),
            qrow("2025-09-30", "2025-07-01", 120e6, "2025-11-01"),
            qrow("2025-12-31", "2025-10-01", 130e6, "2026-02-01", "10-K"),
            qrow("2026-03-31", "2026-01-01", 140e6, "2026-05-01"),
            qrow("2026-03-31", "2026-01-01", 150e6, "2026-05-02"),
        ]}},
        "GrossProfit": {"units": {"USD": [
            qrow("2025-03-31", "2025-01-01", 40e6, "2025-05-01"),
            qrow("2025-06-30", "2025-04-01", 44e6, "2025-08-01"),
            qrow("2025-09-30", "2025-07-01", 48e6, "2025-11-01"),
            qrow("2025-12-31", "2025-10-01", 52e6, "2026-02-01", "10-K"),
            qrow("2026-03-31", "2026-01-01", 66e6, "2026-05-02"),
        ]}},
        "Assets": {"units": {"USD": [
            {"end": "2025-03-31", "val": 500e6, "filed": "2025-05-01", "form": "10-Q"},
            {"end": "2026-03-31", "val": 600e6, "filed": "2026-05-02", "form": "10-Q"},
        ]}},
    }
    fc = fundamental_changes(us)
    assert fc["ok"]
    rows = {r["metric"]: r for r in fc["rows"]}
    rev = rows["Revenue"]
    assert rev["latest_value"] == 150e6 and rev["prior_value"] == 130e6
    assert abs(rev["change_pct"] - ((150.0 / 130.0 - 1) * 100)) < 1e-9
    assert abs(rev["year_change_pct"] - 50.0) < 1e-9
    assert rows["Total assets"]["latest_value"] == 600e6
    assert abs(rows["Total assets"]["change_pct"] - 20.0) < 1e-9
    gm = rows["Gross margin"]
    assert abs(gm["latest_value"] - 44.0) < 1e-9
    assert abs(gm["change_abs"] - 4.0) < 1e-9
    assert gm["change_unit"] == "pp"
    assert fundamental_changes({})["ok"] is False

    # Three-year statements: yearly rows for the last 3 fiscal years only, the
    # free cash flow is operating cash flow minus capital spending, and a line
    # the filing does not tag stays blank instead of being filled in.
    us_stmt = {
        "Revenues": {"units": {"USD": [
            {"start": "2021-01-01", "end": "2021-12-31", "val": 900e6, "filed": "2022-02-10", "form": "10-K"},
            {"start": "2022-01-01", "end": "2022-12-31", "val": 1000e6, "filed": "2023-02-10", "form": "10-K"},
            {"start": "2023-01-01", "end": "2023-12-31", "val": 1100e6, "filed": "2024-02-10", "form": "10-K"},
            {"start": "2024-01-01", "end": "2024-12-31", "val": 1200e6, "filed": "2025-02-10", "form": "10-K"},
            {"start": "2025-01-01", "end": "2025-12-31", "val": 1300e6, "filed": "2026-02-10", "form": "10-K"},
        ]}},
        "EarningsPerShareDiluted": {"units": {"USD/shares": [
            {"start": "2025-01-01", "end": "2025-12-31", "val": 5.25, "filed": "2026-02-10", "form": "10-K"},
        ]}},
        "NetCashProvidedByUsedInOperatingActivities": {"units": {"USD": [
            {"start": "2025-01-01", "end": "2025-12-31", "val": 300e6, "filed": "2026-02-10", "form": "10-K"},
        ]}},
        "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": [
            {"start": "2025-01-01", "end": "2025-12-31", "val": 50e6, "filed": "2026-02-10", "form": "10-K"},
        ]}},
        "Assets": {"units": {"USD": [
            {"end": "2025-12-31", "val": 5000e6, "filed": "2026-02-10", "form": "10-K"},
        ]}},
    }
    st_r = statement_reports(us_stmt, years=3)
    assert st_r["ok"]
    a = st_r["annual"]
    assert list(a["Fiscal year end"]) == ["2023-12-31", "2024-12-31", "2025-12-31"]
    last_a = a.iloc[-1]
    assert last_a["Revenue ($m)"] == 1300.0 and last_a["Diluted EPS ($)"] == 5.25
    assert last_a["Free cash flow ($m)"] == 250.0 and last_a["Total assets ($m)"] == 5000.0
    assert np.isnan(a.iloc[0]["Free cash flow ($m)"]) and np.isnan(a.iloc[0]["Total assets ($m)"])
    assert statement_reports({})["ok"] is False
    assert statement_reports(us)["quarterly"]["Revenue ($m)"].iloc[-1] == 150.0

    # A company that moved to a new revenue tag must not stop at the old tag.
    us2 = {
        "Revenues": {"units": {"USD": [qrow("2025-03-31", "2025-01-01", 100e6)]}},
        "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [
            qrow("2026-03-31", "2026-01-01", 200e6),
        ]}},
    }
    fc2 = fundamental_changes(us2)
    rev2 = {r["metric"]: r for r in fc2["rows"]}["Revenue"]
    assert rev2["latest_value"] == 200e6 and rev2["latest_period"] == "2026-03-31"

    # Short interest and insider history use the saved frames.
    import market_signals as ms
    si = pd.DataFrame([
        {"ticker": "AAA", "short_shares": 1000, "days_to_cover": 2.0, "change_pct": 5.0, "settlement": "2025-11-30"},
        {"ticker": "AAA", "short_shares": 1200, "days_to_cover": 3.0, "change_pct": 20.0, "settlement": "2026-05-31"},
        {"ticker": "AAA", "short_shares": 1300, "days_to_cover": 999.99, "change_pct": 8.3, "settlement": "2026-11-30"},
    ])
    sh = ms.short_history("AAA", months=6, shares_out=100000, si=si)
    assert len(sh) == 2 and sh["settlement"].iloc[-1].date().isoformat() == "2026-11-30"
    assert abs(sh["short_pct_shares_out"].iloc[-1] - 1.3) < 1e-9
    assert np.isnan(sh["days_to_cover"].iloc[-1])
    ins = pd.DataFrame([
        {"ticker": "AAA", "month": "2025-12", "buy_dollars": 100.0, "n_buyers": 1, "sell_dollars": 0.0, "n_sellers": 0},
        {"ticker": "AAA", "month": "2026-11", "buy_dollars": 0.0, "n_buyers": 0, "sell_dollars": 500.0, "n_sellers": 2},
    ])
    ih = ms.insider_history("AAA", months=12, ins=ins)
    assert len(ih) == 2 and ih["net_dollars"].iloc[-1] == -500.0

    # Recent filings: an 8-K item and a 10-Q inside the window.
    today = pd.Timestamp.today().normalize()
    d1 = (today - pd.Timedelta(days=10)).date().isoformat()
    d2 = (today - pd.Timedelta(days=40)).date().isoformat()
    payload = {"filings": {"recent": {
        "form": ["8-K", "10-Q", "4"],
        "filingDate": [d1, d2, d2],
        "accessionNumber": ["0000000001-26-000001", "0000000001-26-000002", "0000000001-26-000003"],
        "primaryDocument": ["a.htm", "b.htm", "c.xml"],
        "items": ["4.02", "", ""],
    }}}
    rf = recent_filings("0000000001", months=12, payload=payload)
    assert rf["ok"] and rf["total"] == 3 and rf["counts"]["8-K"] == 1
    assert "Restatement" in rf["rows"][0]["description"]
    assert rf["rows"][0]["link"].startswith("https://www.sec.gov/Archives/edgar/data/1/")
    # A non-numeric CIK must not crash the list; it only leaves the link blank.
    rf_bad = recent_filings("ABC", months=12, payload=payload)
    assert rf_bad["ok"] and rf_bad["rows"][0]["link"] == ""
    # The 36 month window keeps a filing that is older than one year.
    d_old = (today - pd.Timedelta(days=800)).date().isoformat()
    payload3 = {"filings": {"recent": {
        "form": ["10-K", "10-Q"],
        "filingDate": [d_old, d2],
        "reportDate": ["2024-12-31", ""],
        "accessionNumber": ["0000000001-26-000011", "0000000001-26-000012"],
        "primaryDocument": ["a.htm", "b.htm"],
        "items": ["", ""],
    }}}
    rf3 = recent_filings("0000000001", months=36, payload=payload3)
    assert rf3["total"] == 2 and rf3["counts"]["10-K"] == 1
    assert any(r.get("period") == "2024-12-31" for r in rf3["rows"])

    # With no submissions list, saved company facts still give recent filing dates.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        Path(td, "facts_0000000001.json").write_text(json.dumps({"facts": {"us-gaap": {
            "Assets": {"units": {"USD": [
                {"filed": d1, "form": "10-Q", "accn": "0000000001-26-000001"},
            ]}},
        }}}))
        rf2 = recent_filings("0000000001", months=12, cache_dir=td)
        assert rf2["ok"] and rf2["rows"][0]["form"] == "10-Q"
        assert rf2["rows"][0]["link"].endswith("/000000000126000001/")

    # Saved scan history.
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        pd.DataFrame([{"saved_utc": "2026-12-15T03:44:13Z", "slot": "slot1",
                       "names": 1, "buy_zone": 0, "median_score": 50.0,
                       "file": "scan.csv.gz", "bytes": 1}]).to_csv(folder / "index.csv", index=False)
        pd.DataFrame([{"Ticker": "AAA", "Composite Score": 55.5, "Status": "Wait",
                       "Price": 10.0, "Safe Buy / Stop": 9.0, "Action": "Hold",
                       "Test Record": "1P/0M/0F+15NA", "Evidence Coverage %": 10.0}]
                     ).to_csv(folder / "scan.csv.gz", index=False, compression="gzip")
        hist = scan_history("AAA", months=12, scans_dir=folder)
        assert len(hist) == 1 and hist["score"].iloc[0] == 55.5
    print("stock_changes: all offline cases pass")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ticker", default="", help="ticker to inspect")
    ap.add_argument("--cik", default="", help="SEC CIK, if known")
    ap.add_argument("--offline", action="store_true", help="read saved files only")
    ap.add_argument("--check", action="store_true", help="run offline self-tests")
    args = ap.parse_args()
    if args.check:
        return 0 if self_check() else 1
    if not args.ticker:
        ap.print_help()
        return 0
    got = build_changes(args.ticker, args.cik, allow_network=not args.offline)
    print(json.dumps(got, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
