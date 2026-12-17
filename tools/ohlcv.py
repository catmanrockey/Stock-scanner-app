#!/usr/bin/env python3
"""Free daily and intraday OHLCV, plus a current quote, cached from Yahoo.

Yahoo history comes through yfinance, which the app already uses. No API key and
no card are needed. Replies are cached under cache/ so a reading is a saved file
with a date. Nothing here changes a score, rank, bucket or buy zone.

    python tools/ohlcv.py --ticker AAPL --fetch
    python tools/ohlcv.py --ticker AAPL --fetch --period max --refresh
    python tools/ohlcv.py --ticker AAPL --fetch --full-history --refresh
    python tools/ohlcv.py --ticker AAPL --fetch --intraday 60m
    python tools/ohlcv.py --ticker AAPL --liquidity
    python tools/ohlcv.py --check

Daily history defaults to 2 years so existing callers keep the same behaviour.
Use `--period max` (or `--full-history`) to ask Yahoo for all daily history.
A cached file is returned unless `--refresh` is also passed, so full-history
requests must include `--refresh` to replace an older short cache file.
Intraday bars always use 60 days, because Yahoo limits intraday history.
"""
from __future__ import annotations

import datetime
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
QUOTE_TTL_SECONDS = 6 * 3600
SOURCE = "Yahoo Finance history via yfinance"


def _ticker(ticker: str) -> str:
    return str(ticker or "").strip().upper().replace(".", "-")


def _num(v) -> float:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return x if math.isfinite(x) else float("nan")


def _clean_ohlcv(raw: pd.DataFrame) -> pd.DataFrame:
    d = raw.copy()
    if isinstance(d.index, pd.DatetimeIndex):
        d = d.reset_index()
    rename = {}
    for c in d.columns:
        lc = str(c).strip().lower().replace(" ", "_")
        if lc in ("date", "datetime", "index"):
            rename[c] = "datetime"
        elif lc in ("open", "high", "low", "close", "volume"):
            rename[c] = lc
    d = d.rename(columns=rename)
    need = ["datetime", "open", "high", "low", "close", "volume"]
    if not all(c in d.columns for c in need):
        raise ValueError("missing OHLCV columns")
    d = d[need].copy()
    ts = pd.to_datetime(d["datetime"], errors="coerce", utc=True)
    d["datetime"] = ts.dt.tz_convert(None)
    for c in ("open", "high", "low", "close", "volume"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.dropna(subset=["datetime", "open", "high", "low", "close", "volume"])
    d = d[(d["open"] > 0) & (d["high"] > 0) & (d["low"] > 0) & (d["close"] > 0)]
    d = d[(d["high"] >= d["low"]) & (d["volume"] >= 0)]
    # An OHLC bar must also contain its open and close; drop impossible rows.
    d = d[(d["high"] >= d[["open", "close"]].max(axis=1))
          & (d["low"] <= d[["open", "close"]].min(axis=1))]
    d["datetime"] = d["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    d = d.drop_duplicates("datetime", keep="last").sort_values("datetime").reset_index(drop=True)
    return d


def _cache_dir(cache_dir) -> Path:
    return Path(cache_dir) if cache_dir is not None else CACHE


def _cli_period(argv: list[str]) -> str:
    """Daily period from the CLI. `--full-history` means max; `--period` wins."""
    period = "max" if "--full-history" in argv else "2y"
    if "--period" in argv:
        j = argv.index("--period")
        if j + 1 < len(argv) and not argv[j + 1].startswith("-"):
            period = argv[j + 1].strip().lower() or period
    return period


def fetch_ohlcv(ticker: str, period: str = "2y", interval: str = "1d",
                refresh: bool = False, downloader=None, cache_dir=None) -> dict:
    """Download one ticker's history and save it as CSV. `downloader(ticker)` is injectable."""
    t = _ticker(ticker)
    if not t:
        return {"ok": False, "error": "Ticker is empty."}
    base = _cache_dir(cache_dir)
    iv = str(interval or "1d").lower().replace("60m", "1h")
    fname = f"ohlcv_{t}.csv" if iv == "1d" else f"intraday_{t}_{iv}.csv"
    path = base / fname
    if path.exists() and not refresh:
        try:
            old = pd.read_csv(path)
            if len(old) > 0:
                out = {"ok": True, "ticker": t, "rows": int(len(old)),
                       "first_date": str(old["datetime"].iloc[0])[:10],
                       "last_date": str(old["datetime"].iloc[-1])[:10],
                       "interval": iv, "cached": True, "path": str(path),
                       "requested_period": period, "source": SOURCE, "error": ""}
                if iv == "1d" and str(period).lower() not in ("2y", ""):
                    out["cached_note"] = "Cached file returned; pass --refresh to fetch the requested period."
                return out
        except Exception:
            pass
    try:
        if downloader is None:
            import yfinance as yf
            raw = yf.Ticker(t).history(period=period, interval=interval, auto_adjust=True)
        else:
            raw = downloader(t)
        if raw is None or len(raw) == 0:
            return {"ok": False, "ticker": t, "error": "Yahoo returned no history.", "cached": False}
        d = _clean_ohlcv(raw)
        if len(d) < 20:
            return {"ok": False, "ticker": t, "error": "Fewer than 20 usable bars.", "cached": False}
        base.mkdir(parents=True, exist_ok=True)
        d.to_csv(path, index=False)
        return {"ok": True, "ticker": t, "rows": int(len(d)),
                "first_date": str(d["datetime"].iloc[0])[:10],
                "last_date": str(d["datetime"].iloc[-1])[:10],
                "interval": iv, "cached": False, "path": str(path),
                "requested_period": period, "source": SOURCE, "error": ""}
    except Exception as exc:
        return {"ok": False, "ticker": t, "cached": False,
                "error": f"History fetch failed: {type(exc).__name__}."}


def fetch_quote(ticker: str, refresh: bool = False, info_getter=None,
                growth_getter=None, cache_dir=None) -> dict:
    """Save a current quote snapshot and the long-term growth estimate."""
    t = _ticker(ticker)
    if not t:
        return {"ok": False, "error": "Ticker is empty."}
    base = _cache_dir(cache_dir)
    path = base / f"quote_{t}.json"
    if path.exists() and not refresh:
        try:
            old = json.loads(path.read_text())
            if time.time() - float(old.get("saved_epoch", 0)) <= QUOTE_TTL_SECONDS:
                out = dict(old)
                out["cached"] = True
                return out
        except Exception:
            pass
    try:
        if info_getter is None or growth_getter is None:
            import yfinance as yf
            tk = yf.Ticker(t)
            info = info_getter(tk) if info_getter else (tk.info or {})
            growth = growth_getter(tk) if growth_getter else tk.growth_estimates
        else:
            info = info_getter(t) or {}
            growth = growth_getter(t) or {}
        g_pct = float("nan")
        try:
            if isinstance(growth, pd.DataFrame) and "LTG" in growth.index:
                for col in ("stockTrend", "indexTrend"):
                    if col in growth.columns:
                        v = _num(growth.loc["LTG", col])
                        if math.isfinite(v):
                            g_pct = v * 100.0 if abs(v) <= 2.0 else v
                            break
            elif isinstance(growth, dict):
                v = _num(growth.get("LTG"))
                if not math.isfinite(v):
                    v = _num(growth.get("five_year_growth_pct"))
                if math.isfinite(v):
                    g_pct = v * 100.0 if abs(v) <= 2.0 else v
        except Exception:
            g_pct = float("nan")
        out = {
            "ok": True, "ticker": t, "saved_epoch": time.time(),
            "fetched_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "bid": _num(info.get("bid")), "ask": _num(info.get("ask")),
            "price": _num(info.get("regularMarketPrice") or info.get("currentPrice")),
            "averageVolume": _num(info.get("averageVolume")),
            "averageDailyVolume10Day": _num(info.get("averageDailyVolume10Day")),
            "marketCap": _num(info.get("marketCap")),
            "trailingPE": _num(info.get("trailingPE") or info.get("forwardPE")),
            "dividendYield": _num(info.get("dividendYield")),
            "five_year_growth_est_pct": g_pct,
            "five_year_growth_source": "Yahoo growth estimates LTG",
            "source": "Yahoo quote via yfinance", "cached": False, "error": "",
        }
        base.mkdir(parents=True, exist_ok=True)
        clean = {k: (None if isinstance(v, float) and not math.isfinite(v) else v)
                 for k, v in out.items()}
        path.write_text(json.dumps(clean, indent=2))
        return out
    except Exception as exc:
        return {"ok": False, "ticker": t, "cached": False,
                "error": f"Quote fetch failed: {type(exc).__name__}."}


def load_daily(ticker: str, cache_dir=None) -> pd.DataFrame | None:
    path = _cache_dir(cache_dir) / f"ohlcv_{_ticker(ticker)}.csv"
    if not path.exists():
        return None
    try:
        d = pd.read_csv(path)
        d["datetime"] = pd.to_datetime(d["datetime"], errors="coerce")
        return d.dropna(subset=["datetime"]).sort_values("datetime").reset_index(drop=True)
    except Exception:
        return None


def load_intraday(ticker: str, interval: str = "1h", cache_dir=None) -> pd.DataFrame | None:
    iv = str(interval or "1h").lower().replace("60m", "1h")
    path = _cache_dir(cache_dir) / f"intraday_{_ticker(ticker)}_{iv}.csv"
    if not path.exists():
        return None
    try:
        d = pd.read_csv(path)
        d["datetime"] = pd.to_datetime(d["datetime"], errors="coerce")
        return d.dropna(subset=["datetime"]).sort_values("datetime").reset_index(drop=True)
    except Exception:
        return None


def load_quote(ticker: str, cache_dir=None) -> dict | None:
    path = _cache_dir(cache_dir) / f"quote_{_ticker(ticker)}.json"
    if not path.exists():
        return None
    try:
        out = json.loads(path.read_text())
        return out if isinstance(out, dict) and out.get("ok") else None
    except Exception:
        return None


def liquidity_stats(ticker: str, cache_dir=None) -> dict:
    """ADV (20 days), average dollar volume, and current bid-ask spread."""
    t = _ticker(ticker)
    d = load_daily(t, cache_dir)
    q = load_quote(t, cache_dir)
    if d is None or len(d) < 20:
        return {"ok": False, "ticker": t, "error": "No saved daily OHLCV (need 20+ bars)."}
    if q is None:
        return {"ok": False, "ticker": t, "error": "No saved quote snapshot."}
    last = d.tail(20)
    adv = float(pd.to_numeric(last["volume"], errors="coerce").fillna(0).mean())
    dollar = float((pd.to_numeric(last["close"], errors="coerce")
                    * pd.to_numeric(last["volume"], errors="coerce").fillna(0)).mean())
    bid, ask = _num(q.get("bid")), _num(q.get("ask"))
    spread = float("nan")
    if math.isfinite(bid) and math.isfinite(ask) and bid > 0 and ask > 0 and ask >= bid:
        spread = (ask - bid) / ((ask + bid) / 2.0) * 100.0
    adv_pass = adv > 1_000_000
    spread_pass = None if not math.isfinite(spread) else bool(spread < 0.05)
    both = None if spread_pass is None else bool(adv_pass and spread_pass)
    return {
        "ok": True, "ticker": t, "as_of": str(d["datetime"].iloc[-1])[:10],
        "quote_time": q.get("fetched_utc", ""), "adv_shares": adv,
        "dollar_volume": dollar, "bid": bid if math.isfinite(bid) else float("nan"),
        "ask": ask if math.isfinite(ask) else float("nan"),
        "spread_pct": spread, "adv_pass": bool(adv_pass), "spread_pass": spread_pass,
        "pass": both, "source": SOURCE, "error": "",
    }


def max_overnight_gap(df: pd.DataFrame, years: float = 3.0) -> dict:
    """Largest absolute overnight gap (open vs prior close) in the last N years."""
    if df is None or len(df) < 2:
        return {"ok": False, "error": "Need at least 2 bars."}
    d = df.copy()
    bars = int(round(252 * float(years)))
    d = d.tail(max(2, bars))
    o = pd.to_numeric(d["open"], errors="coerce")
    c = pd.to_numeric(d["close"], errors="coerce").shift(1)
    gap = (o / c - 1.0).abs()
    gap = gap.replace([np.inf, -np.inf], np.nan).dropna()
    if gap.empty:
        return {"ok": False, "error": "No overnight gap could be measured."}
    idx = gap.idxmax()
    return {"ok": True, "max_gap_pct": float(gap.max() * 100.0),
            "date": str(d.loc[idx, "datetime"])[:10], "bars": int(len(d))}


def self_check() -> bool:
    import tempfile

    idx = pd.date_range("2025-01-01", periods=40, freq="B")
    raw = pd.DataFrame({
        "Open": np.arange(100.0, 140.0), "High": np.arange(101.0, 141.0),
        "Low": np.arange(99.0, 139.0), "Close": np.arange(100.5, 140.5),
        "Volume": np.full(40, 2_000_000.0),
    }, index=idx)
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        got = fetch_ohlcv("TEST", downloader=lambda t: raw, cache_dir=base)
        assert got["ok"] and got["rows"] == 40 and not got["cached"]
        again = fetch_ohlcv("TEST", downloader=lambda t: (_ for _ in ()).throw(AssertionError("no fetch")),
                             cache_dir=base)
        assert again["ok"] and again["cached"] and again["rows"] == 40
        long = fetch_ohlcv("TESTLONG", period="max", downloader=lambda t: raw, cache_dir=base)
        assert long["ok"] and long["requested_period"] == "max" and not long["cached"]
        cached_long = fetch_ohlcv("TESTLONG", period="max",
                                  downloader=lambda t: (_ for _ in ()).throw(AssertionError("no fetch")),
                                  cache_dir=base)
        assert cached_long["cached"] and "cached_note" in cached_long
        assert _cli_period(["--ticker", "X", "--fetch"]) == "2y"
        assert _cli_period(["--ticker", "X", "--fetch", "--full-history"]) == "max"
        assert _cli_period(["--ticker", "X", "--fetch", "--period", "10y"]) == "10y"
        d = load_daily("TEST", cache_dir=base)
        assert d is not None and len(d) == 40
        bad = raw.copy()
        bad.loc[bad.index[1], "High"] = bad.loc[bad.index[1], "Open"] - 5.0  # close above high
        cleaned_bad = _clean_ohlcv(bad)
        assert len(cleaned_bad) == 39
        bad2 = raw.copy()
        bad2.loc[bad2.index[2], "Low"] = bad2.loc[bad2.index[2], "Close"] + 5.0  # low above close
        assert len(_clean_ohlcv(bad2)) == 39
        gap = max_overnight_gap(d, years=3)
        assert gap["ok"] and gap["bars"] == 40

        q = fetch_quote("TEST", info_getter=lambda tk: {
            "bid": 99.99, "ask": 100.01, "regularMarketPrice": 100.0,
            "averageVolume": 2_000_000},
            growth_getter=lambda tk: {"LTG": 0.125}, cache_dir=base)
        assert q["ok"] and abs(q["five_year_growth_est_pct"] - 12.5) < 1e-9
        with tempfile.TemporaryDirectory() as td2:
            q0 = fetch_quote("ZERO", info_getter=lambda tk: {"bid": 9.99, "ask": 10.01,
                                                           "regularMarketPrice": 10.0},
                             growth_getter=lambda tk: {"LTG": 0.0}, cache_dir=td2)
            assert q0["ok"] and q0["five_year_growth_est_pct"] == 0.0
        liq = liquidity_stats("TEST", cache_dir=base)
        assert liq["ok"] and liq["adv_pass"] and liq["pass"]
        want_dv = float(np.arange(120.5, 140.5).mean() * 2_000_000.0)
        assert abs(liq["dollar_volume"] - want_dv) < 1e-3
        assert abs(liq["spread_pct"] - 0.02) < 1e-6
        assert not liquidity_stats("MISSING", cache_dir=base)["ok"]
    print("ohlcv: all offline cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    elif "--ticker" in sys.argv:
        i = sys.argv.index("--ticker")
        tick = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        if "--fetch" in sys.argv:
            print(fetch_ohlcv(tick, period=_cli_period(sys.argv),
                             refresh="--refresh" in sys.argv))
            print(fetch_quote(tick, refresh="--refresh" in sys.argv))
            if "--intraday" in sys.argv:
                j = sys.argv.index("--intraday")
                iv = sys.argv[j + 1] if len(sys.argv) > j + 1 else "60m"
                print(fetch_ohlcv(tick, period="60d", interval=iv,
                                  refresh="--refresh" in sys.argv))
        if "--liquidity" in sys.argv:
            print(liquidity_stats(tick))
        if "--fetch" not in sys.argv and "--liquidity" not in sys.argv:
            d = load_daily(tick)
            q = load_quote(tick)
            print({"daily_rows": 0 if d is None else int(len(d)),
                   "last_date": None if d is None or d.empty else str(d["datetime"].iloc[-1])[:10],
                   "quote": q})
    else:
        print(__doc__)
