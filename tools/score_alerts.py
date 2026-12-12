#!/usr/bin/env python3
"""Score the app's own buy and sell alerts against the rest of the scan.

Every weekday the scanner saves what it said: cache/scan_log.csv holds one row
per name, day and scoring version, and cache/sell_log.csv holds the sell calls.
This script takes each alert, reads the saved price files, and measures what
happened 3, 6 and 12 months later against the equal-weight average of every name
scored that same day. The difference is the spread: did the alert beat the rest
of the scan, or not.

A horizon with fewer than 10 finished signals is reported as too few, not as a
number. A signal is finished only when its later date is in the past.

Usage:
    python3 tools/score_alerts.py

Writes reports/alerts.md.
"""
import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SCANS = CACHE / "scan_log.csv"
SELLS = CACHE / "sell_log.csv"
REPORT = ROOT / "reports" / "alerts.md"
HORIZONS = (3, 6, 12)
MIN_SIGNALS = 10
FILES = ("daily_{t}.csv", "tiingo2_{t}.csv", "nasdaq_{t}.csv", "td_{t}.csv")
TODAY = pd.Timestamp(datetime.date.today())


def price_series(ticker: str) -> pd.Series | None:
    """The best saved price file for a ticker: Yahoo, then Tiingo, Nasdaq, Twelve."""
    for pattern in FILES:
        path = CACHE / pattern.format(t=ticker)
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else "close"
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True)
                          .dt.tz_localize(None))
            s = s.dropna().sort_index()
            # Same guard as the panel builder: many 60% jumps is a broken series.
            if len(s) > 60 and int((s.pct_change().abs() > 0.6).sum()) <= 5:
                return s
        except Exception:
            continue
    return None


def price_at(s: pd.Series, day: pd.Timestamp):
    """The last price on or before `day`, with the gap in days."""
    window = s.loc[:day]
    if window.empty:
        return np.nan, None
    return float(window.iloc[-1]), window.index[-1]


def forward_return(s: pd.Series, day: pd.Timestamp, months: int):
    """Return from `day` to `day + months`, or NaN when that date is not here yet."""
    target = day + pd.DateOffset(months=months)
    if target > TODAY:
        return np.nan
    start, start_day = price_at(s, day)
    end, end_day = price_at(s, target)
    if not np.isfinite(start) or not np.isfinite(end) or start <= 0:
        return np.nan
    # A stale start or end would measure the wrong window.
    if start_day is None or end_day is None:
        return np.nan
    if abs((start_day - day).days) > 15 or abs((end_day - target).days) > 15:
        return np.nan
    return end / start - 1.0


def load_alerts() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not SCANS.exists():
        raise SystemExit("cache/scan_log.csv is missing. Run the scan first.")
    scans = pd.read_csv(SCANS, dtype={"Date": str})
    scans["Date"] = pd.to_datetime(scans["Date"], errors="coerce")
    scans = scans.dropna(subset=["Date", "Ticker"])
    scans["Ticker"] = scans["Ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
    buys = scans[scans["Status"].astype(str).str.startswith("IN BUY ZONE")
                 & (scans["Bucket"].astype(str) == "Core Quality")]
    if SELLS.exists():
        sells = pd.read_csv(SELLS, dtype={"Date": str})
        sells["Date"] = pd.to_datetime(sells["Date"], errors="coerce")
        sells["Ticker"] = sells["Ticker"].astype(str).str.upper()
        sells = sells.dropna(subset=["Date", "Ticker"])
    else:
        sells = pd.DataFrame(columns=["Date", "Ticker", "Action", "Price"])
    return scans, buys, sells


def universe_returns(scans: pd.DataFrame, cache: dict) -> dict:
    """{date: {months: equal-weight forward return of every name scored that day}}."""
    out = {}
    for day, rows in scans.groupby("Date"):
        per_h = {}
        for h in HORIZONS:
            rets = []
            for t in rows["Ticker"].unique():
                s = cache.get(t)
                if s is None:
                    continue
                r = forward_return(s, day, h)
                if np.isfinite(r):
                    rets.append(r)
            per_h[h] = float(np.mean(rets)) if rets else np.nan
        out[day] = per_h
    return out


def score(signals: pd.DataFrame, universe: dict, cache: dict) -> dict:
    """Spread against the universe, per horizon."""
    rows = {}
    for h in HORIZONS:
        spreads, names = [], []
        for _, r in signals.iterrows():
            s = cache.get(r["Ticker"])
            if s is None:
                continue
            own = forward_return(s, r["Date"], h)
            uni = universe.get(r["Date"], {}).get(h, np.nan)
            if np.isfinite(own) and np.isfinite(uni):
                spreads.append(own - uni)
                names.append(r["Ticker"])
        arr = np.array(spreads, dtype=float)
        rows[h] = {
            "n": int(arr.size),
            "mean": float(arr.mean()) if arr.size else np.nan,
            "median": float(np.median(arr)) if arr.size else np.nan,
            "worst": float(arr.min()) if arr.size else np.nan,
            "best": float(arr.max()) if arr.size else np.nan,
            "above": float((arr > 0).mean()) if arr.size else np.nan,
            "names": names,
        }
    return rows


def line(label: str, stats: dict, good_when_above: bool) -> str:
    h_list = []
    for h in HORIZONS:
        st = stats[h]
        if st["n"] < MIN_SIGNALS:
            h_list.append(f"{h}m: too few finished signals ({st['n']})")
            continue
        hit = st["above"] if good_when_above else 1.0 - st["above"]
        h_list.append(f"{h}m: {st['mean'] * 100:+.1f} points on average, "
                      f"beat the scan in {hit * 100:.0f}% of {st['n']} cases")
    return f"- {label} — " + "; ".join(h_list) + "."


def main() -> None:
    scans, buys, sells = load_alerts()
    tickers = sorted(set(scans["Ticker"]) | set(sells["Ticker"]))
    cache = {t: price_series(t) for t in tickers}
    universe = universe_returns(scans, cache)
    buy_stats = score(buys, universe, cache)
    sell_stats = score(sells, universe, cache)

    days = sorted(scans["Date"].dt.date.unique())
    oldest = days[0] if days else None
    finished = {h: buy_stats[h]["n"] for h in HORIZONS}

    lines = ["# Alert scorecard", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. "
             f"Sources: {len(scans)} scored rows on {len(days)} day(s) "
             f"({oldest} to {days[-1] if days else '-'}), "
             f"{len(buys)} buy alerts, {len(sells)} sell alerts.", "",
             "A buy alert is `IN BUY ZONE` in `Core Quality`. "
             "The spread is the alert's return minus the equal-weight average of "
             "every name scored that day, so a rising market does not flatter it. "
             "A sell alert is good when the spread is negative.", ""]

    if sum(finished.values()) == 0:
        lines += ["## Result", "",
                  "No horizon has finished yet. A 3-month result needs a scan that is "
                  "at least 3 months old, and the log starts on "
                  f"{oldest}. The scorecard will fill in on its own: the weekday scan "
                  "adds a row per name each day, and this script needs no network.", ""]
    else:
        lines += ["## Buy alerts", "",
                  "| Horizon | Signals | Average spread | Median | Best | Worst | Above the scan |",
                  "|---|---|---|---|---|---|---|"]
        for h in HORIZONS:
            st = buy_stats[h]
            if st["n"] < MIN_SIGNALS:
                lines.append(f"| {h} months | {st['n']} | too few | - | - | - | - |")
                continue
            lines.append(f"| {h} months | {st['n']} | {st['mean'] * 100:+.1f} pts | "
                         f"{st['median'] * 100:+.1f} pts | {st['best'] * 100:+.1f}% | "
                         f"{st['worst'] * 100:+.1f}% | {st['above'] * 100:.0f}% |")
        lines += ["", "## Sell alerts", "",
                  "| Horizon | Signals | Average spread | Share that lagged the scan |",
                  "|---|---|---|---|"]
        for h in HORIZONS:
            st = sell_stats[h]
            if st["n"] < MIN_SIGNALS:
                lines.append(f"| {h} months | {st['n']} | too few | - |")
                continue
            lines.append(f"| {h} months | {st['n']} | {st['mean'] * 100:+.1f} pts | "
                         f"{(1 - st['above']) * 100:.0f}% |")

    lines += ["", "## What this shows", "",
              line("Buy alerts at 3, 6 and 12 months", buy_stats, True),
              line("Sell alerts at 3, 6 and 12 months", sell_stats, False), ""]
    lines += ["A horizon under 10 finished signals is not reported as a number. "
              "Spreads use the saved price files and skip a name when its start or "
              "end price is more than 15 days from the date asked for.", ""]

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    try:
        shown = REPORT.relative_to(ROOT)
    except ValueError:
        shown = REPORT
    print(f"[{'PASS' if sum(finished.values()) else 'WAIT'}] alerts: "
          f"{len(buys)} buy and {len(sells)} sell signals over {len(days)} day(s); "
          f"finished 3m={finished[3]}, 6m={finished[6]}, 12m={finished[12]}. "
          f"Wrote {shown}.")


if __name__ == "__main__":
    main()
