#!/usr/bin/env python3
"""Fetch up to 400 daily closes for every listed ticker, with no file upload.

The free Stooq archive of the whole US market is about 0.6 GB. A hosted app
refuses a file that large, so a phone cannot send it. This tool asks a public
endpoint for the closes instead: one request returns 20 tickers, needs no key,
and costs about 110 KB. It writes the same parquet the Stooq import writes, then
the small saved-price summary, so the wide screen needs no upload at all.

Rules, so no number is invented:
    A ticker the endpoint does not answer is left out, and a row already in the
    parquet keeps its old closes.
    A series shorter than MIN_ROWS is dropped, because a handful of rows cannot
    give a 12-1 momentum. Such a ticker keeps the price its cache already holds.
    The close is split-adjusted, but a dividend is not added back, so a 12-1
    momentum reads about the dividend yield lower than a total return.

Usage:
    python3 tools/prices_online.py --build
    python3 tools/prices_online.py --build --limit 100
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import wide_screen as ws  # noqa: E402

URL = "https://query2.finance.yahoo.com/v7/finance/spark"
# The second source, one request for every listed stock, is used only for a
# ticker the first source does not answer.
NASDAQ_URL = "https://api.nasdaq.com/api/screener/stocks"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "application/json"}
CHUNK = 20          # tickers a spark request
BATCH = 200         # tickers one batched Yahoo download
PAUSE = 0.25        # seconds between requests, so the endpoint is not flooded
RETRY = 3           # tries for a refusal such as 429
MIN_ROWS = 30       # fewer rows cannot give a price history worth a line
KEEP = 400          # the last sessions kept a ticker, the same as the Stooq import
# Two years, not one: the 12-1 momentum needs a close one year and one month back,
# and a one-year range can start a day after that mark, which blanks the column.
RANGE = "2y"
REPORT = ROOT / "reports" / "prices_online.md"


def wanted() -> list[str]:
    """Every ticker in the wide screen file, or the SEC map before a build."""
    try:
        d = pd.read_csv(ws.OUT, dtype=str)
        names = sorted({str(t).strip().upper() for t in d["ticker"].dropna()})
        if names:
            return names
    except (OSError, KeyError, ValueError):
        pass
    return sorted(ws.tickers())


def _clean_series(index, values) -> pd.Series | None:
    """Closes dated in New York, sorted and deduplicated, or None when too short."""
    try:
        idx = pd.to_datetime(pd.Series(index), errors="coerce", utc=True)
        idx = idx.dt.tz_convert("America/New_York").dt.normalize()
        vals = pd.to_numeric(pd.Series(values), errors="coerce")
        if len(idx) != len(vals):
            return None
        s = pd.Series(vals.to_numpy(), index=idx).dropna()
        s = s[s > 0]
        s = s[~s.index.duplicated(keep="last")].sort_index().tail(KEEP)
        return s if len(s) >= MIN_ROWS else None
    except (TypeError, ValueError):
        return None


def _series(row: dict | None) -> pd.Series | None:
    """The closes of one spark reply row, dated in New York, or None."""
    if not row:
        return None
    try:
        resp = (row.get("response") or [])[0]
        ts = resp.get("timestamp") or []
        quote = ((resp.get("indicators") or {}).get("quote") or [{}])[0] or {}
        close = quote.get("close") or []
    except (AttributeError, IndexError, TypeError):
        return None
    if not ts or len(ts) != len(close):
        return None
    return _clean_series(pd.to_datetime(pd.Series(ts), unit="s", utc=True), close)


def _series_from_download(raw, group: list[str]) -> dict[str, pd.Series]:
    """Read a yfinance download frame into {ticker: closes}."""
    out: dict[str, pd.Series] = {}
    if raw is None or not isinstance(raw, pd.DataFrame) or raw.empty:
        return out
    cols = raw.columns
    for sym in group:
        query = sym.replace(".", "-")
        sub = None
        if isinstance(cols, pd.MultiIndex):
            level0 = list(cols.get_level_values(0))
            level1 = list(cols.get_level_values(1))
            if query in level0:
                sub = raw[query]
            elif query in level1:
                sub = raw.xs(query, axis=1, level=1)
        elif len(group) == 1:
            sub = raw
        if sub is None or not isinstance(sub, pd.DataFrame) or sub.empty:
            continue
        close = None
        for name in ("Close", "Adj Close", "close", "adjClose"):
            if name in sub.columns:
                close = sub[name]
                break
        if close is None:
            continue
        s = _clean_series(sub.index, close.to_numpy())
        if s is not None:
            out[sym] = s
    return out


def fetch_batch(symbols: list[str], progress=None) -> tuple[dict[str, pd.Series], list[str]]:
    """Batch Yahoo daily closes with yfinance, falling back to the caller."""
    out: dict[str, pd.Series] = {}
    failed: list[str] = []
    if not symbols:
        return out, failed
    try:
        import yfinance as yf
    except Exception:
        return out, list(symbols)
    for start in range(0, len(symbols), BATCH):
        group = symbols[start:start + BATCH]
        query = [s.replace(".", "-") for s in group]
        try:
            raw = yf.download(
                tickers=query, period=RANGE, interval="1d", auto_adjust=False,
                progress=False, threads=True, group_by="ticker",
            )
        except Exception:
            raw = None
        got = _series_from_download(raw, group)
        for sym in group:
            if sym in got:
                out[sym] = got[sym]
            else:
                failed.append(sym)
        if progress is not None:
            progress(min(start + BATCH, len(symbols)), len(symbols), len(out))
    return out, failed


def _fetch_spark(symbols: list[str], progress=None) -> tuple[dict[str, pd.Series], list[str]]:
    """The older spark endpoint, used for names the batch download missed."""
    out: dict[str, pd.Series] = {}
    failed: list[str] = []
    for start in range(0, len(symbols), CHUNK):
        group = symbols[start:start + CHUNK]
        # Yahoo writes a share class with a dash: BRK.B is BRK-B there.
        query = ",".join(s.replace(".", "-") for s in group)
        rows = None
        for attempt in range(RETRY):
            try:
                r = requests.get(URL, params={"symbols": query, "range": RANGE,
                                              "interval": "1d"},
                                 headers=HEADERS, timeout=30)
            except requests.RequestException:
                time.sleep(2 + attempt * 2)
                continue
            if r.status_code == 200:
                try:
                    rows = r.json().get("spark", {}).get("result", [])
                except ValueError:
                    rows = None
                break
            time.sleep(4 + attempt * 4)       # a 429 needs a longer wait
        if rows is None:
            failed.extend(group)
            continue
        # The reply is keyed by the symbol the endpoint used, which is the dash
        # form. A dot ticker is looked up in both forms, or no dash-class name
        # ever matches and BRK-B is fetched and thrown away.
        back: dict[str, dict] = {}
        for row in rows:
            sym = str(row.get("symbol", "")).strip().upper()
            if sym:
                back[sym] = row
                back[sym.replace("-", ".")] = row
        for sym in group:
            s = _series(back.get(sym.replace(".", "-")) or back.get(sym))
            if s is None:
                failed.append(sym)
            else:
                out[sym] = s
        if progress is not None:
            progress(min(start + CHUNK, len(symbols)), len(symbols), len(out))
        time.sleep(PAUSE)
    return out, failed


def fetch(symbols: list[str], progress=None) -> tuple[dict[str, pd.Series], list[str]]:
    """{ticker: closes} for every ticker the sources answer, plus the rest."""
    out, failed = fetch_batch(symbols, progress=progress)
    if failed:
        more, still = _fetch_spark(failed, progress=None)
        out.update(more)
        failed = still
    return out, failed


def nasdaq_prices() -> dict[str, float]:
    """{ticker: last sale} for every stock the Nasdaq list holds, one request.

    The list carries a price and a market cap, and no history, so it fills a price
    and leaves momentum blank. That is the truth of what it holds.
    """
    try:
        r = requests.get(NASDAQ_URL,
                         params={"tableonly": "true", "limit": "10000", "offset": "0",
                                 "download": "true"},
                         headers=HEADERS, timeout=60)
        rows = r.json().get("data", {}).get("rows") or []
    except (requests.RequestException, ValueError, KeyError, TypeError):
        return {}
    out: dict[str, float] = {}
    for row in rows:
        sym = str(row.get("symbol", "")).strip().upper()
        text = str(row.get("lastsale", "")).replace("$", "").replace(",", "").strip()
        if not sym or not text:
            continue
        try:
            price = float(text)
        except ValueError:
            continue
        if price > 0:
            out[sym] = price
    return out


def build(path: Path | None = None, limit: int = 0, progress=None) -> dict:
    """Write data/wide_prices.parquet from the online closes, then the summary."""
    path = ws.WIDE_PRICES if path is None else path
    symbols = wanted()
    if limit:
        symbols = symbols[:limit]
    series, failed = fetch(symbols, progress=progress)
    # A ticker the first source did not answer can still have a last sale in the
    # Nasdaq list. It carries no history, so the row holds one date only.
    gaps = {s for s in symbols if s not in series}
    fill = {s: p for s, p in nasdaq_prices().items() if s in gaps}
    got = {"asked": len(symbols), "tickers": len(series), "nasdaq": len(fill),
           "missing": len(failed), "rows": int(sum(len(s) for s in series.values())),
           "path": str(path), "written": False, "examples": failed[:8]}
    # A zero or negative close is not a price. Drop it before it is saved.
    series = {sym: s[s > 0] for sym, s in series.items() if (s > 0).any()}
    new = [pd.DataFrame({"ticker": sym, "date": s.index.strftime("%Y-%m-%d"),
                         "adjClose": s.to_numpy(), "source": "yahoo"})
           for sym, s in series.items()]
    fill = {s: p for s, p in fill.items() if p > 0}
    # The Nasdaq list carries no date, so the row is stamped with a trading day.
    # A Saturday close would claim a session that never happened.
    stamp = pd.Timestamp.today().normalize()
    while stamp.weekday() >= 5:
        stamp -= pd.Timedelta(days=1)
    today = stamp.date().isoformat()
    new += [pd.DataFrame({"ticker": [sym], "date": [today], "adjClose": [price],
                          "source": ["nasdaq"]})
            for sym, price in fill.items()]
    if not new:
        return got
    # A ticker the fetch did not answer keeps the closes it already had.
    old = None
    if path.exists():
        try:
            old = pd.read_parquet(path)
            old = old[~old["ticker"].isin(list(series) + list(fill))]
            if "source" not in old.columns:
                old["source"] = "stooq"
        except (OSError, ValueError, KeyError):
            old = None
    frames = ([old] if old is not None and not old.empty else []) + new
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    pd.concat(frames, ignore_index=True).to_parquet(tmp, index=False)
    os.replace(tmp, path)
    got["written"] = True
    got["summary"] = ws.save_summary()
    return got


def report(got: dict, elapsed: float) -> None:
    lines = ["# Prices fetched online", "",
             f"Tickers asked: **{got['asked']:,}**. Tickers with closes: "
             f"**{got['tickers']:,}**. Last sales from the Nasdaq list: "
             f"**{got.get('nasdaq', 0):,}** (a price, no history, so no momentum). No "
             f"answer from either source: **{got['missing'] - got.get('nasdaq', 0):,}**. "
             f"Closes written: **{got['rows']:,}**.",
             f"File: `{Path(got['path']).name}` (up to {KEEP} sessions a ticker), and the small "
             "saved summary beside it.", ""]
    if got["examples"]:
        lines += [f"Names with no answer, first few: {', '.join(got['examples'])}.", ""]
    lines += [f"The run took {elapsed:.0f} seconds.", "",
              "A close is split-adjusted, but a dividend is not added back, so a 12-1 "
              "momentum reads about the dividend yield lower than a total return.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))


def self_check() -> bool:
    """Offline checks for the batched download parser and dot/dash names."""
    idx = pd.date_range("2026-01-01", periods=40, freq="B")
    cols = pd.MultiIndex.from_product([["BRK-B", "AAPL"], ["Open", "Close"]])
    raw = pd.DataFrame(
        [[100.0, 101.0, 200.0, 201.0]] * 40,
        index=idx, columns=cols,
    )
    got = _series_from_download(raw, ["BRK.B", "AAPL", "MISSING"])
    assert set(got) == {"BRK.B", "AAPL"}
    assert len(got["BRK.B"]) == 40 and float(got["BRK.B"].iloc[-1]) == 101.0
    assert "MISSING" not in got
    one = pd.DataFrame({"Close": [10.0] * 40}, index=idx)
    assert set(_series_from_download(one, ["ONE"])) == {"ONE"}
    assert _series_from_download(pd.DataFrame(), ["X"]) == {}
    print("prices_online: all offline cases pass")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", action="store_true", help="fetch the closes and write the files")
    ap.add_argument("--limit", type=int, default=0, help="only this many tickers, for a test")
    ap.add_argument("--check", action="store_true", help="run offline self-tests")
    args = ap.parse_args()
    if args.check:
        return 0 if self_check() else 1
    if not args.build:
        ap.print_help()
        return 0
    t0 = time.time()
    got = build(limit=args.limit)
    report(got, time.time() - t0)
    print(f"asked {got['asked']:,}, kept {got['tickers']:,}, last sales from the Nasdaq "
          f"list {got.get('nasdaq', 0):,}, no answer "
          f"{got['missing'] - got.get('nasdaq', 0):,}, {got['rows']:,} closes; "
          f"written: {got['written']}")
    summary = got.get("summary") or {}
    if summary.get("written"):
        print(f"saved {summary['tickers']:,} prices in {summary['path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
