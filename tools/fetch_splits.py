"""Split factors, so an as-filed share count can meet a split-adjusted price.

A filing states shares as of the day it was made. Every price series in
cache/daily_*.csv is adjusted for splits since. Multiply the two and the
market value is wrong by the cumulative split factor: Apple's 2013 share count
against a price adjusted for the 2014 seven-for-one and the 2020 four-for-one
gives a 2013 market value 28 times too small.

The factors come from the price sources we actually hold, not from restated
per-share figures in SEC XBRL (the old ZipLime source read an EPS restatement as
a 1,000-for-1 reverse split):
  * Yahoo chart split events, saved in cache/yahoo_splits.json, for names whose
    price file is cache/daily_<T>.csv and resolves to the same symbol;
  * Tiingo's splitFactor column, for names whose price file is
    cache/tiingo2_<T>.csv;
  * a persistent step in close / adjClose, for the frozen WIKI files and for
    old daily files that Yahoo no longer serves (the step matches the price
    series used by the panel);
  * checked rows in data/split_overrides.csv, applied last.

A ticker with evidence but no split after 2009 gets one span with factor 1.0.
A ticker with no usable evidence gets one row with a NaN factor and source
"unknown", so an unknown split can never silently count as 1.0.

Usage:
    python3 tools/fetch_splits.py              # build the cache from saved inputs
    python3 tools/fetch_splits.py --check      # read the cache back and report coverage
    python3 tools/fetch_splits.py --download   # refresh cache/yahoo_splits.json only
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
OUT = CACHE / "split_factors.parquet"
YAHOO_CACHE = CACHE / "yahoo_splits.json"
OVERRIDES = ROOT / "data" / "split_overrides.csv"
MEMBERSHIP = [ROOT / "sp500_membership.csv",
              ROOT / "data" / "sp400_membership.csv",
              ROOT / "data" / "sp600_membership.csv",
              ROOT / "data" / "sp600_membership_pit.csv"]
START = "2009-01-01"

try:
    from ticker_map import resolve
except Exception:                     # standalone use without tools/ on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from ticker_map import resolve
    except Exception:
        def resolve(t: str) -> str:
            return t


def _members() -> pd.DataFrame:
    """Unique {ticker, cik} pairs from all saved index lists, CIK as 10 digits."""
    rows = []
    for path in MEMBERSHIP:
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype=str).fillna("")
        if "ticker" not in d.columns or "cik" not in d.columns:
            continue
        d["ticker"] = d["ticker"].str.upper().str.strip()
        d["cik"] = d["cik"].str.split(".").str[0].str.strip()
        d = d[(d["ticker"] != "") & (d["cik"] != "")]
        if d.empty:
            continue
        d["cik"] = d["cik"].str.zfill(10)
        d["end_date"] = d["end_date"] if "end_date" in d.columns else ""
        rows.append(d[["ticker", "cik", "end_date"]])
    if not rows:
        return pd.DataFrame(columns=["ticker", "cik", "end_date"])
    return pd.concat(rows, ignore_index=True).drop_duplicates(["ticker", "cik"])


def tickers_by_cik() -> pd.DataFrame:
    m = _members()
    return m[["ticker", "cik"]].copy()


def _spell_ends() -> dict[tuple[str, str], pd.Timestamp | None]:
    """Last day of each ticker-CIK membership spell; None means still listed."""
    m = _members()
    out: dict[tuple[str, str], pd.Timestamp | None] = {}
    for r in m.itertuples(index=False):
        raw = str(r.end_date or "").strip()
        end = pd.to_datetime("2100-01-01" if raw in ("", "9999-12-31") else raw,
                             errors="coerce")
        if pd.isna(end) or end.year >= 2090:
            out[(r.ticker, r.cik)] = None
        else:
            key = (r.ticker, r.cik)
            old = out.get(key)
            if key not in out or (old is not None and end > old):
                out[key] = pd.Timestamp(end)
    return out


def _price_file(ticker: str) -> tuple[str, str, Path] | None:
    """The file build_panel.price_series uses: daily > tiingo2 > wiki."""
    names = [ticker]
    alt = resolve(ticker)
    if alt and alt != ticker:
        names.append(str(alt).upper())
    for sym in names:
        for kind, prefix in (("daily", "daily_"), ("tiingo", "tiingo2_"),
                             ("wiki", "wiki_")):
            path = CACHE / f"{prefix}{sym}.csv"
            if path.exists():
                return kind, sym.upper(), path
    return None


def _has_both_columns(path: Path) -> bool:
    try:
        with path.open() as fh:
            head = fh.readline()
    except OSError:
        return False
    cols = {c.strip().strip('"') for c in head.split(",")}
    return {"date", "close", "adjClose"}.issubset(cols)


def _drop_price_jumps(events: list, path: Path) -> list:
    """Drop events where the price file itself jumps by 50% or more.

    An adjusted series is continuous across a split or spin-off. A large jump
    at the event date means the event is not in this file's price basis (or the
    event date/ratio is wrong), so applying it to shares would double-count or
    mismatch the valuation.
    """
    try:
        d = pd.read_csv(path)
    except Exception:
        return events
    col = "adjClose" if "adjClose" in d.columns else ("close" if "close" in d.columns else None)
    if col is None or "date" not in d.columns:
        return events
    dates = (pd.to_datetime(d["date"], errors="coerce", utc=True)
             .dt.tz_localize(None).dt.normalize())
    vals = pd.to_numeric(d[col], errors="coerce")
    good = dates.notna() & (vals > 0)
    if int(good.sum()) < 2:
        return events
    x = pd.DataFrame({"date": dates[good], "v": vals[good]}).sort_values("date")
    days = x["date"].reset_index(drop=True)
    vs = x["v"].to_numpy(dtype=float)
    last = days.iloc[-1]
    out = []
    for day, factor in events:
        if day > last:
            continue
        i = int(days.searchsorted(day, side="left"))
        if 0 < i < len(vs):
            r = vs[i] / vs[i - 1]
            if r > 1.5 or r < 0.67:
                continue
        out.append((day, factor))
    return out


def _drop_local_jumps(events: list, path: Path, window: int = 5) -> list:
    """Drop events with a 50%+ move in the adjusted close near the date.

    A series adjusted for a split has no jump at the event. TGTX's file drops
    71% five days after the 2011 event date (a trading halt), so that event is
    not in this file's price basis and must not scale shares.
    """
    if not events:
        return events
    try:
        d = pd.read_csv(path)
    except Exception:
        return events
    col = "adjClose" if "adjClose" in d.columns else ("close" if "close" in d.columns else None)
    if col is None or "date" not in d.columns:
        return events
    dates = (pd.to_datetime(d["date"], errors="coerce", utc=True)
             .dt.tz_localize(None).dt.normalize())
    vals = pd.to_numeric(d[col], errors="coerce")
    good = dates.notna() & (vals > 0)
    if int(good.sum()) < 2:
        return events
    x = pd.DataFrame({"date": dates[good], "v": vals[good]}).sort_values("date")
    days = x["date"].reset_index(drop=True)
    vs = x["v"].to_numpy(dtype=float)
    out = []
    for day, factor in events:
        i = int(days.searchsorted(day, side="left"))
        lo = max(1, i - window)
        hi = min(len(vs), i + window + 1)
        seg = vs[lo - 1:hi]
        if len(seg) >= 2:
            r = seg[1:] / seg[:-1]
            if (r > 1.5).any() or (r < 0.67).any():
                continue
        out.append((day, factor))
    return out


def _event_rows(ticker: str) -> tuple[list[tuple[pd.Timestamp, float]], str, str]:
    """Verified split events for a symbol, plus source label and confidence."""
    got = _price_file(ticker)
    if got is None:
        return [], "unknown", "unknown"
    kind, sym, path = got
    if kind == "wiki":
        ev, _ok = ratio_step_events(path)
        return ev, "price_step", "verified (wiki close/adjClose step)"
    if kind == "tiingo":
        ev, ok = tiingo_events(path)
        if ok:
            return ev, "tiingo_splitFactor", "verified (Tiingo splitFactor)"
        return [], "unknown", "unknown"
    # Daily file with both close and adjClose: the file's own ratio step is the
    # adjustment actually applied to the series the panel reads (CYN, SAFE,
    # SPWR and VTOL are not adjusted for some Yahoo events, so those events
    # must not change the share basis).
    if _has_both_columns(path):
        ev, _ok = ratio_step_events(path)
        # A split before the saved price series starts cannot be tested against
        # the file; keep the Yahoo event so an early reverse split (IVT 2021)
        # still has its factor. For dates inside the file, a Yahoo event that
        # left no ratio step is still in the price basis when both columns were
        # adjusted for it together (SCOR's 1:20 reverse split on 2023-12-20:
        # close == adjClose across the date), and the share count needs it.
        y = _yahoo().get(sym)
        if y and int(y[0]) == 200 and str(y[2]).upper() == sym:
            try:
                ds = pd.read_csv(path, usecols=["date"])
                first = pd.to_datetime(ds["date"], errors="coerce", utc=True).min()
                first = pd.Timestamp(first).tz_localize(None).normalize() if pd.notna(first) else None
            except Exception:
                first = None
            if first is not None:
                early = [(d, f) for d, f in yahoo_events(y) if d < first]
                inside = [(d, f) for d, f in yahoo_events(y)
                          if d >= first and 0.01 <= f <= 100.0]
                inside = _drop_local_jumps(inside, path) if inside else inside
                have = [d for d, _ in ev]
                for d, f in inside:
                    if any(abs((d - h).days) <= 5 for h in have):
                        continue
                    ev.append((d, f))
                    have.append(d)
                if early:
                    ev = sorted(ev + early)
        return ev, "price_step", "verified (daily close/adjClose step)"
    # Daily file with adjClose only: use Yahoo events, but drop any event the
    # price series does not reflect as a continuous adjustment (its adjusted
    # close jumps 50% or more across the event date).
    y = _yahoo().get(sym)
    if y and int(y[0]) == 200 and str(y[2]).upper() == sym:
        ev = yahoo_events(y)
        ev = _drop_price_jumps(ev, path) if ev else ev
        return ev, "yahoo_splits", "verified (Yahoo chart splits)"
    tp = CACHE / f"tiingo2_{sym}.csv"
    if tp.exists():
        ev, ok = tiingo_events(tp)
        if ok:
            return ev, "tiingo_splitFactor", "verified (Tiingo splitFactor)"
    wp = CACHE / f"wiki_{sym}.csv"
    if wp.exists():
        ev, _ok = ratio_step_events(wp)
        return ev, "price_step", "verified (wiki close/adjClose step)"
    return [], "unknown", "unknown"


_YAHOO: dict | None = None


def _yahoo() -> dict:
    global _YAHOO
    if _YAHOO is None:
        _YAHOO = json.loads(YAHOO_CACHE.read_text()) if YAHOO_CACHE.exists() else {}
    return _YAHOO


def _fetch_yahoo(ticker: str) -> list:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(ticker)}"
    try:
        r = requests.get(url, params={"range": "max", "interval": "1d",
                                      "events": "split"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
        if r.status_code != 200:
            return [r.status_code, [], ticker]
        res = ((r.json().get("chart") or {}).get("result") or [None])[0]
        if not res:
            return [200, [], ticker]
        sym = str((res.get("meta") or {}).get("symbol") or ticker).upper()
        events = []
        for e in (((res.get("events") or {}).get("splits") or {}).values()):
            num, den = e.get("numerator"), e.get("denominator") or 1
            try:
                num, den = float(num), float(den)
                if num <= 0 or den <= 0:
                    continue
                day = pd.to_datetime(int(e.get("date")), unit="s", utc=True
                                     ).date().isoformat()
                events.append([day, num, den, str(e.get("splitRatio") or f"{num:g}:{den:g}")])
            except (TypeError, ValueError):
                continue
        events.sort()
        return [200, events, sym]
    except Exception:
        return [0, [], ticker]


def download(force: bool = False) -> dict:
    """Refresh cache/yahoo_splits.json for the saved universe, then return it."""
    cache = dict(_yahoo()) if not force else {}
    tickers = set(tickers_by_cik()["ticker"])
    for prefix in ("daily_", "tiingo2_", "wiki_"):
        for p in CACHE.glob(prefix + "*.csv"):
            tickers.add(p.stem[len(prefix):].upper())
    todo = sorted(t for t in tickers if t not in cache)
    if todo:
        print(f"fetching Yahoo split events for {len(todo)} tickers...", flush=True)
        with ThreadPoolExecutor(max_workers=8) as pool:
            for t, val in zip(todo, pool.map(_fetch_yahoo, todo)):
                cache[t] = val
        YAHOO_CACHE.write_text(json.dumps(cache, sort_keys=True, separators=(",", ":")))
        print(f"saved {len(cache)} tickers to {YAHOO_CACHE.relative_to(ROOT)}")
    return cache


def yahoo_events(y: list) -> list[tuple[pd.Timestamp, float]]:
    out = []
    for row in (y[1] if len(y) > 1 else []):
        try:
            day = pd.to_datetime(row[0], errors="coerce")
            num, den = float(row[1]), float(row[2])
        except (TypeError, ValueError, IndexError):
            continue
        if pd.isna(day) or num <= 0 or den <= 0:
            continue
        factor = num / den
        if 0.001 <= factor <= 1000 and day.date().isoformat() >= START:
            out.append((day.normalize(), factor))
    return sorted(out)


def tiingo_events(path: Path) -> tuple[list[tuple[pd.Timestamp, float]], bool]:
    try:
        d = pd.read_csv(path)
    except Exception:
        return [], False
    if "splitFactor" not in d.columns or "date" not in d.columns:
        return [], False
    v = pd.to_numeric(d["splitFactor"], errors="coerce").fillna(1.0)
    out = []
    for dt, x in zip(d.loc[v != 1.0, "date"], v[v != 1.0]):
        day = pd.to_datetime(dt, errors="coerce", utc=True)
        if pd.isna(day) or day.date().isoformat() < START:
            continue
        f = float(x)
        if np.isfinite(f) and 0.001 <= f <= 1000:
            out.append((day.tz_localize(None).normalize(), f))
    return sorted(out), True


def ratio_step_events(path: Path, jump: float = 1.15) -> tuple[list, bool]:
    """Persistent steps in close / adjClose.

    WIKI files are split-adjusted only, so the ratio is flat between splits.
    A daily file with both columns can also carry a large distribution; a step
    above 15% is kept because it changes the price basis the panel reads.
    """
    try:
        d = pd.read_csv(path)
    except Exception:
        return [], False
    if not {"date", "close", "adjClose"}.issubset(d.columns):
        return [], False
    dates = pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None)
    close = pd.to_numeric(d["close"], errors="coerce")
    adj = pd.to_numeric(d["adjClose"], errors="coerce")
    good = dates.notna() & (close > 0) & (adj > 0)
    if int(good.sum()) < 12:
        return [], True
    d = pd.DataFrame({"date": dates[good], "ratio": (close / adj)[good]}
                     ).sort_values("date").reset_index(drop=True)
    dates = d["date"].tolist()
    r = d["ratio"].to_numpy(dtype=float)
    out = []
    last = None
    day_step = r[1:] / r[:-1]
    cand = np.where((day_step > jump) | (day_step < 1.0 / jump))[0] + 1
    for i in cand:
        i = int(i)
        if i < 5 or i > len(r) - 5:
            continue
        pre = float(np.median(r[i - 5:i]))
        post = float(np.median(r[i:i + 5]))
        if pre <= 0 or post <= 0:
            continue
        step = post / pre
        if step > jump or step < 1.0 / jump:
            day = pd.Timestamp(dates[i]).normalize()
            if day.date().isoformat() < START:
                continue
            if last is not None and (day - last).days <= 15:
                continue
            factor = 1.0 / step
            if np.isfinite(factor) and 0.001 <= factor <= 200:
                out.append((day, factor))
                last = day
    return out, True


def apply_overrides(out: pd.DataFrame) -> pd.DataFrame:
    """Replace a ticker's spans with checked spans from data/split_overrides.csv."""
    if not OVERRIDES.exists():
        return out
    o = pd.read_csv(OVERRIDES, dtype=str).fillna("")
    if o.empty:
        return out
    o["ticker"] = o["ticker"].str.upper().str.strip()
    o["cik"] = o["cik"].str.strip().str.zfill(10)
    o["valid_from"] = pd.to_datetime(o["valid_from"].replace("", None), errors="coerce")
    o["valid_to"] = pd.to_datetime(o["valid_to"].replace("", None), errors="coerce")
    o["cumulative_split_factor"] = pd.to_numeric(o["cumulative_split_factor"], errors="coerce")
    o["splits_after"] = pd.to_numeric(o["splits_after"], errors="coerce").astype(int)
    o["source"] = "override (data/split_overrides.csv)"
    keys = set(o["ticker"] + "|" + o["cik"])
    out = out.loc[~(out["ticker"] + "|" + out["cik"]).isin(keys)].copy()
    cols = ["ticker", "cik", "valid_from", "valid_to", "cumulative_split_factor",
            "splits_after", "confidence", "source"]
    print(f"overrides: replaced {len(o)} span rows for {o['ticker'].nunique()} tickers "
          f"from {OVERRIDES.relative_to(ROOT)}")
    return pd.concat([out, o[cols]], ignore_index=True)


def _spans(ticker: str, cik: str, events: list, source: str,
           confidence: str) -> list[dict]:
    if source == "unknown":
        return [{"ticker": ticker, "cik": cik, "valid_from": pd.NaT,
                 "valid_to": pd.NaT, "cumulative_split_factor": np.nan,
                 "splits_after": 0, "confidence": confidence, "source": source}]
    # Combine events on the same day.
    by_day: dict[pd.Timestamp, float] = {}
    for day, factor in events:
        by_day[day] = by_day.get(day, 1.0) * float(factor)
    ev = sorted(by_day.items())
    if not ev:
        return [{"ticker": ticker, "cik": cik, "valid_from": pd.NaT,
                 "valid_to": pd.NaT, "cumulative_split_factor": 1.0,
                 "splits_after": 0, "confidence": confidence, "source": source}]
    factors = [f for _, f in ev]
    n = len(ev)
    rows = []
    # First span: before the first split, all splits apply.
    for i in range(n):
        later = float(np.prod(factors[i:]))
        rows.append({"ticker": ticker, "cik": cik,
                     "valid_from": pd.NaT if i == 0 else ev[i - 1][0],
                     "valid_to": ev[i][0],
                     "cumulative_split_factor": later,
                     "splits_after": n - i,
                     "confidence": confidence, "source": source})
    rows.append({"ticker": ticker, "cik": cik, "valid_from": ev[-1][0],
                 "valid_to": pd.NaT, "cumulative_split_factor": 1.0,
                 "splits_after": 0, "confidence": confidence, "source": source})
    return rows


def build() -> pd.DataFrame:
    if not YAHOO_CACHE.exists():
        download()
    pairs = _members()
    base: dict[str, tuple[list, str, str]] = {}
    rows: list[dict] = []
    for r in pairs.itertuples(index=False):
        t, c = r.ticker, r.cik
        if t not in base:
            base[t] = _event_rows(t)
        events, source, confidence = base[t]
        rows += _spans(t, c, events, source, confidence)
    out = pd.DataFrame(rows, columns=["ticker", "cik", "valid_from", "valid_to",
                                      "cumulative_split_factor", "splits_after",
                                      "confidence", "source"])
    out = apply_overrides(out)
    out = out.sort_values(["ticker", "cik", "valid_from"], na_position="first")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(OUT, index=False)
    return out


def check() -> int:
    if not OUT.exists():
        print(f"FAIL no {OUT.relative_to(ROOT)}: run without --check first")
        return 1
    d = pd.read_parquet(OUT)
    unknown = d["source"] == "unknown"
    known = ~unknown
    real = d["cumulative_split_factor"].notna() & (d["cumulative_split_factor"] != 1.0)
    has_split = set(d.loc[real, "ticker"])
    all_tickers = set(d["ticker"])
    unk_tickers = set(d.loc[unknown, "ticker"])
    no_split = all_tickers - has_split - unk_tickers
    print(f"rows {len(d):,}, tickers {d.ticker.nunique():,}, CIKs {d.cik.nunique():,}")
    print(f"tickers with a split after 2009: {len(has_split):,}")
    print(f"tickers with no split after 2009 (factor 1.0): {len(no_split):,}")
    print(f"tickers with unknown split data: {len(unk_tickers):,}")
    print(f"spans by confidence: {d.confidence.value_counts().to_dict()}")
    print(f"factors outside 0.001-200: "
          f"{int((d['cumulative_split_factor'].notna() & ~d['cumulative_split_factor'].between(0.001, 200)).sum())}")
    # A ticker must not have two CIKs whose spans cover the same day.
    clash = 0
    for ticker, g in d[known].groupby("ticker"):
        g = g.sort_values("valid_from", na_position="first")
        prev_end, prev_cik = None, None
        for r in g.itertuples():
            start = r.valid_from if pd.notna(r.valid_from) else pd.Timestamp("1990-01-01")
            if prev_end is not None and prev_cik != r.cik and start < prev_end:
                clash += 1
            prev_end = r.valid_to if pd.notna(r.valid_to) else pd.Timestamp("2100-01-01")
            prev_cik = r.cik
    print(f"tickers where two CIKs claim the same day: {clash}")
    for t in ("AAPL", "KO", "MSFT", "CMG", "VFC", "AEO", "COP"):
        rows = d[(d.ticker == t) & known]
        print(f"  {t}: " + (", ".join(
            f"{r.valid_from.date() if pd.notna(r.valid_from) else 'before'} to "
            f"{r.valid_to.date() if pd.notna(r.valid_to) else 'today'} = x{r.cumulative_split_factor:g}"
            for r in rows.itertuples()) or "no verified factor row"))
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true", help="refresh Yahoo split cache")
    ap.add_argument("--force", action="store_true", help="fetch every ticker again")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        raise SystemExit(check())
    if a.download:
        download(force=a.force)
        return
    if not YAHOO_CACHE.exists() or a.force:
        download(force=a.force)
    out = build()
    unknown = out["source"] == "unknown"
    known = ~unknown
    real = out["cumulative_split_factor"].notna() & (out["cumulative_split_factor"] != 1.0)
    has_split = set(out.loc[real, "ticker"])
    unk = set(out.loc[unknown, "ticker"])
    no_split = set(out["ticker"]) - has_split - unk
    print(f"wrote {OUT.relative_to(ROOT)}: {len(out):,} rows, "
          f"{len(has_split):,} tickers with a split after 2009, "
          f"{len(no_split):,} with none, {len(unk):,} unknown")
    print(f"{out.cik.nunique():,} CIKs, sources {out.loc[known, 'source'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
