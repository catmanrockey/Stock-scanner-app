#!/usr/bin/env python3
"""Saved free market signals, shown as dated context, never added to a score.

Two free files are already saved in data/:
  * FINRA short interest, twice a month, latest settlement date in the file.
  * SEC Form 4 insider buys and sells, summed by month.

This module reads them for one ticker and formats short sentences with the
source date. It also reads FRED CSV series for macro context (high-yield spread,
VIX fallback). It does not change any score, rank, bucket or buy zone.

    python tools/market_signals.py --check     # offline hand-worked cases
    python tools/market_signals.py --report    # write reports/market_signals.md
"""
from __future__ import annotations

import datetime
import io
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SHORT_FILE = ROOT / "data" / "short_interest.csv.gz"
INSIDER_FILE = ROOT / "data" / "insider_monthly.csv.gz"
REPORT = ROOT / "reports" / "market_signals.md"


def _clean_ticker(ticker) -> str:
    return str(ticker or "").strip().upper().replace(".", "-")


def _num(value) -> float:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return out if np.isfinite(out) else float("nan")


@lru_cache(maxsize=1)
def _short_frame() -> pd.DataFrame:
    if not SHORT_FILE.exists():
        return pd.DataFrame(columns=["ticker", "short_shares", "days_to_cover", "change_pct", "settlement"])
    d = pd.read_csv(SHORT_FILE, dtype={"ticker": str},
                    keep_default_na=False, na_values=[""])
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["settlement"] = pd.to_datetime(d["settlement"], errors="coerce")
    for col in ("short_shares", "days_to_cover", "change_pct"):
        d[col] = pd.to_numeric(d[col], errors="coerce")
    # 999.99 is FINRA's "no volume" placeholder, not a days-to-cover value.
    d.loc[d["days_to_cover"] >= 999, "days_to_cover"] = np.nan
    return d.dropna(subset=["ticker", "settlement"])


@lru_cache(maxsize=1)
def _insider_frame() -> pd.DataFrame:
    cols = ["ticker", "month", "buy_dollars", "n_buyers", "sell_dollars", "n_sellers"]
    if not INSIDER_FILE.exists():
        return pd.DataFrame(columns=cols)
    d = pd.read_csv(INSIDER_FILE, dtype={"ticker": str},
                    keep_default_na=False, na_values=[""])
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["month"] = d["month"].astype(str).str[:7]
    for col in ("buy_dollars", "n_buyers", "sell_dollars", "n_sellers"):
        d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0.0)
    return d.dropna(subset=["ticker"])


def short_signal(ticker: str, si: pd.DataFrame | None = None,
                 shares_out: float | None = None) -> dict | None:
    """Latest FINRA report for one ticker, or None when the file has no row."""
    d = _short_frame() if si is None else si.copy()
    if d is None or d.empty:
        return None
    t = _clean_ticker(ticker)
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["settlement"] = pd.to_datetime(d["settlement"], errors="coerce")
    row = d[d["ticker"] == t].dropna(subset=["settlement"]).sort_values("settlement")
    if row.empty:
        return None
    r = row.iloc[-1]
    days = _num(r.get("days_to_cover"))
    if np.isfinite(days) and days >= 999:
        days = float("nan")
    shares = _num(r.get("short_shares"))
    chg = _num(r.get("change_pct"))
    pct_out = float("nan")
    so = _num(shares_out)
    if np.isfinite(shares) and np.isfinite(so) and so > 0:
        pct_out = round(shares / so * 100.0, 2)
    return {
        "ticker": t,
        "settlement": r["settlement"].date().isoformat(),
        "short_shares": shares if np.isfinite(shares) and shares >= 0 else float("nan"),
        "days_to_cover": round(days, 2) if np.isfinite(days) else float("nan"),
        "change_pct": round(chg, 2) if np.isfinite(chg) else float("nan"),
        "short_pct_shares_out": pct_out,
    }


def insider_signal(ticker: str, months: int = 6, ins: pd.DataFrame | None = None,
                   as_of: str | None = None) -> dict | None:
    """SEC Form 4 buys and sells inside the latest N saved months.

    The window is anchored to the newest month in the saved file (or to as_of),
    not to today's date, so the output always shows how old the data is.
    """
    d = _insider_frame() if ins is None else ins.copy()
    if d is None or d.empty:
        return None
    t = _clean_ticker(ticker)
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["month"] = d["month"].astype(str).str[:7]
    mine = d[d["ticker"] == t].copy()
    if mine.empty:
        return None
    for col in ("buy_dollars", "n_buyers", "sell_dollars", "n_sellers"):
        mine[col] = pd.to_numeric(mine[col], errors="coerce").fillna(0.0)
    mine = mine[mine["month"].str.match(r"^\d{4}-\d{2}$")]
    if mine.empty:
        return None
    anchor = str(as_of)[:7] if as_of else str(mine["month"].max())
    mine = mine[mine["month"] <= anchor]
    if mine.empty:
        return None
    try:
        end = pd.Period(anchor, freq="M")
    except ValueError:
        return None
    start = end - (max(1, int(months)) - 1)
    win = mine[mine["month"] >= str(start)]
    buys = float(win["buy_dollars"].sum())
    sells = float(win["sell_dollars"].sum())
    last_buy = win.loc[win["buy_dollars"] > 0, "month"].max() if (win["buy_dollars"] > 0).any() else ""
    last_sell = win.loc[win["sell_dollars"] > 0, "month"].max() if (win["sell_dollars"] > 0).any() else ""
    return {
        "ticker": t,
        "months": int(months),
        "as_of": anchor,
        "first_month": str(start),
        "buy_dollars": buys,
        "sell_dollars": sells,
        "net_dollars": buys - sells,
        "n_buyers": int(round(float(win["n_buyers"].sum()))),
        "n_sellers": int(round(float(win["n_sellers"].sum()))),
        "last_buy_month": str(last_buy),
        "last_sell_month": str(last_sell),
    }


def short_history(ticker: str, months: int = 12, shares_out: float | None = None,
                  si: pd.DataFrame | None = None) -> pd.DataFrame:
    """FINRA short-interest rows for one ticker in the last N saved months."""
    cols = ["settlement", "short_shares", "days_to_cover", "change_pct",
            "short_pct_shares_out"]
    d = _short_frame() if si is None else si.copy()
    if d is None or d.empty:
        return pd.DataFrame(columns=cols)
    t = _clean_ticker(ticker)
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["settlement"] = pd.to_datetime(d["settlement"], errors="coerce")
    mine = d[d["ticker"] == t].dropna(subset=["settlement"]).sort_values("settlement")
    if mine.empty:
        return pd.DataFrame(columns=cols)
    anchor = mine["settlement"].max()
    cutoff = anchor - pd.DateOffset(months=max(1, int(months)))
    mine = mine[mine["settlement"] >= cutoff].copy()
    for col in ("short_shares", "days_to_cover", "change_pct"):
        mine[col] = pd.to_numeric(mine[col], errors="coerce")
    mine.loc[mine["days_to_cover"] >= 999, "days_to_cover"] = np.nan
    so = _num(shares_out)
    if np.isfinite(so) and so > 0:
        mine["short_pct_shares_out"] = (mine["short_shares"] / so * 100.0).round(2)
    else:
        mine["short_pct_shares_out"] = np.nan
    return mine[cols].reset_index(drop=True)


def insider_history(ticker: str, months: int = 12,
                    ins: pd.DataFrame | None = None) -> pd.DataFrame:
    """SEC Form 4 monthly buys and sells for one ticker in the last N months."""
    cols = ["month", "buy_dollars", "sell_dollars", "net_dollars",
            "n_buyers", "n_sellers"]
    d = _insider_frame() if ins is None else ins.copy()
    if d is None or d.empty:
        return pd.DataFrame(columns=cols)
    t = _clean_ticker(ticker)
    d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
    d["month"] = d["month"].astype(str).str[:7]
    mine = d[d["ticker"] == t].copy()
    if mine.empty:
        return pd.DataFrame(columns=cols)
    for col in ("buy_dollars", "sell_dollars", "n_buyers", "n_sellers"):
        mine[col] = pd.to_numeric(mine[col], errors="coerce").fillna(0.0)
    mine = mine[mine["month"].str.match(r"^\d{4}-\d{2}$")]
    if mine.empty:
        return pd.DataFrame(columns=cols)
    anchor = str(mine["month"].max())
    try:
        end = pd.Period(anchor, freq="M")
    except ValueError:
        return pd.DataFrame(columns=cols)
    start = end - (max(1, int(months)) - 1)
    win = mine[(mine["month"] >= str(start)) & (mine["month"] <= anchor)].copy()
    win["net_dollars"] = win["buy_dollars"] - win["sell_dollars"]
    return win[cols].sort_values("month").reset_index(drop=True)


def signals_for(ticker: str, shares_out: float | None = None, months: int = 6) -> dict:
    """Both saved free signals for one ticker. Missing data stays None."""
    short = short_signal(ticker, shares_out=shares_out)
    insider = insider_signal(ticker, months=months)
    return {"ticker": _clean_ticker(ticker), "short": short, "insider": insider}


def _money_short(value: float) -> str:
    v = _num(value)
    if not np.isfinite(v):
        return "N/A"
    sign = "-" if v < 0 else ""
    a = abs(v)
    if a >= 1e9:
        return f"{sign}${a / 1e9:.2f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:.1f}M"
    if a >= 1e3:
        return f"{sign}${a / 1e3:.0f}K"
    return f"{sign}${a:.0f}"


def format_signals(s: dict | None, i: dict | None) -> list[str]:
    """Plain sentences with source dates from two already-read signal dicts."""
    lines = []
    if s:
        shares = s["short_shares"]
        head = (f"FINRA short interest at {s['settlement']}: "
                f"{shares:,.0f} shares" if np.isfinite(shares) else
                f"FINRA short interest at {s['settlement']}: share count not given")
        if np.isfinite(s["short_pct_shares_out"]):
            head += f" ({s['short_pct_shares_out']:.1f}% of shares out)"
        tail = []
        if np.isfinite(s["days_to_cover"]):
            tail.append(f"days to cover {s['days_to_cover']:.1f}")
        if np.isfinite(s["change_pct"]):
            tail.append(f"change {s['change_pct']:+.1f}% from the prior report")
        if tail:
            head += ", " + ", ".join(tail)
        lines.append(head + ".")
    if i:
        buy_txt = (f"buys {_money_short(i['buy_dollars'])} by {i['n_buyers']} insiders"
                   if i["buy_dollars"] > 0 else "no buys")
        sell_txt = (f"sells {_money_short(i['sell_dollars'])} by {i['n_sellers']} insiders"
                    if i["sell_dollars"] > 0 else "no sells")
        lines.append(
            f"SEC Form 4 ownership filings, {i['months']} months to {i['as_of']}: "
            f"{buy_txt}; {sell_txt}; net {_money_short(i['net_dollars'])}."
        )
    return lines


def describe(ticker: str, shares_out: float | None = None, months: int = 6) -> list[str]:
    """Plain sentences with source dates. Empty list means no saved row."""
    sig = signals_for(ticker, shares_out=shares_out, months=months)
    return format_signals(sig.get("short"), sig.get("insider"))


def parse_fred_csv(text: str, series_id: str | None = None) -> dict:
    """Read a FRED graph CSV (date, value) and return latest value, date and 1-month change."""
    out = {"value": float("nan"), "date": "", "change": float("nan")}
    if not text:
        return out
    try:
        d = pd.read_csv(io.StringIO(text))
    except Exception:
        return out
    if d.shape[1] < 2:
        return out
    if series_id:
        hits = [c for c in d.columns if str(c).strip().upper() == series_id.upper()]
        if not hits:
            return out
        val_col = hits[0]
    else:
        val_col = d.columns[1]
    date_col = d.columns[0]
    d = d[[date_col, val_col]].copy()
    d[val_col] = pd.to_numeric(d[val_col].replace(".", np.nan), errors="coerce")
    d = d.dropna(subset=[val_col])
    if d.empty:
        return out
    out["value"] = float(d[val_col].iloc[-1])
    out["date"] = str(d[date_col].iloc[-1])[:10]
    if len(d) > 21:
        out["change"] = float(d[val_col].iloc[-1] - d[val_col].iloc[-22])
    return out


def fetch_fred_latest(series_id: str, session=None, timeout: int = 10) -> dict:
    """Fetch one FRED series CSV (no key needed). Fails soft to NaNs."""
    import requests

    get = session.get if session is not None else requests.get
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    try:
        # FRED stalls a browser-style user agent; a named research agent works.
        r = get(url, headers={"User-Agent": "Stock Genie research contact@example.com"}, timeout=timeout)
        if getattr(r, "status_code", 0) == 200:
            return parse_fred_csv(getattr(r, "text", ""), series_id)
    except Exception:
        pass
    return {"value": float("nan"), "date": "", "change": float("nan")}


# ------------------------------------------------------------------- checks
def self_check() -> bool:
    si = pd.DataFrame([
        {"ticker": "AAA", "short_shares": 1000, "days_to_cover": 2.0, "change_pct": 5.0, "settlement": "2026-10-31"},
        {"ticker": "AAA", "short_shares": 1200, "days_to_cover": 3.0, "change_pct": -2.5, "settlement": "2026-11-15"},
        {"ticker": "AAA", "short_shares": 1300, "days_to_cover": 999.99, "change_pct": 1.0, "settlement": "2026-11-30"},
    ])
    s = short_signal("aaa", si=si, shares_out=100000)
    assert s and s["settlement"] == "2026-11-30"
    assert abs(s["short_pct_shares_out"] - 1.3) < 1e-9
    assert np.isnan(s["days_to_cover"]), "999.99 must stay blank"
    assert short_signal("ZZZ", si=si) is None

    ins = pd.DataFrame([
        {"ticker": "AAA", "month": "2026-03", "buy_dollars": 999.0, "n_buyers": 1, "sell_dollars": 0, "n_sellers": 0},
        {"ticker": "AAA", "month": "2026-08", "buy_dollars": 1000.0, "n_buyers": 2, "sell_dollars": 500.0, "n_sellers": 1},
        {"ticker": "AAA", "month": "2026-09", "buy_dollars": 0.0, "n_buyers": 0, "sell_dollars": 2500.0, "n_sellers": 3},
    ])
    i = insider_signal("AAA", months=6, ins=ins)
    assert i and i["as_of"] == "2026-09" and i["first_month"] == "2026-04"
    assert i["buy_dollars"] == 1000.0 and i["sell_dollars"] == 3000.0
    assert i["net_dollars"] == -2000.0 and i["n_sellers"] == 4
    assert i["last_buy_month"] == "2026-08" and i["last_sell_month"] == "2026-09"
    assert insider_signal("AAA", months=6, ins=ins, as_of="2026-08")["first_month"] == "2026-03"
    assert insider_signal("ZZZ", ins=ins) is None

    csv = "observation_date,BAMLH0A0HYM2\n2026-11-10,4.00\n" + "".join(
        f"2026-11-{d:02d},{3.5 + d / 100:.2f}\n" for d in range(11, 31)
    ) + "2026-12-10,3.80\n2026-12-11,.\n"
    f = parse_fred_csv(csv, "BAMLH0A0HYM2")
    assert abs(f["value"] - 3.80) < 1e-9 and f["date"] == "2026-12-10"
    assert abs(f["change"] - (3.80 - 4.00)) < 1e-9
    assert np.isnan(parse_fred_csv("bad", "BAMLH0A0HYM2")["value"])
    assert np.isnan(parse_fred_csv(csv, "VIXCLS")["value"])

    lines = format_signals(s, i)
    assert len(lines) == 2 and "2026-11-30" in lines[0] and "999" not in lines[0]
    assert "2026-09" in lines[1] and "-$2K" in lines[1]
    assert format_signals(None, None) == []

    sh = short_history("AAA", months=12, shares_out=100000, si=si)
    assert len(sh) == 3 and sh["settlement"].iloc[-1].date().isoformat() == "2026-11-30"
    assert abs(sh["short_pct_shares_out"].iloc[-1] - 1.3) < 1e-9
    assert np.isnan(sh["days_to_cover"].iloc[-1])
    assert short_history("ZZZ", si=si).empty
    ih = insider_history("AAA", months=6, ins=ins)
    assert len(ih) == 2 and ih["net_dollars"].iloc[-1] == -2500.0
    assert insider_history("ZZZ", ins=ins).empty
    print("market_signals: all hand-worked cases pass")
    return True


def write_report() -> None:
    si = _short_frame()
    ins = _insider_frame()
    lines = [
        "# Saved free market signals",
        "",
        f"Written {datetime.date.today().isoformat()}. These are context only and are "
        "not inputs to any score, rank, bucket or buy zone.",
        "",
        f"- FINRA short interest rows: {len(si):,}. Latest settlement: "
        f"{si['settlement'].max().date() if not si.empty else 'none'}.",
        f"- SEC Form 4 monthly rows: {len(ins):,}. Latest month: "
        f"{ins['month'].max() if not ins.empty else 'none'}.",
        "",
        "The app shows these in the single-stock audit under **Saved free market "
        "signals**. Missing data is shown as not available, not as zero.",
        "",
    ]
    REPORT.write_text("\n".join(lines))
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--report" in sys.argv:
        write_report()
    else:
        for arg in sys.argv[1:]:
            for line in describe(arg):
                print(line)
