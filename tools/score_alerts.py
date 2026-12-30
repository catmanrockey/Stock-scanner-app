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

The pass bar is written down before the answers arrive, in BAR below, so the
goalposts cannot move later.

Usage:
    python3 tools/score_alerts.py

Writes reports/alerts.md and reports/alerts.csv.
"""
import datetime
import re
from pathlib import Path

import numpy as np
import pandas as pd

from quality_status import apply_quality_status, buy_alert_mask, enrich_from_archive

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
SCANS = CACHE / "scan_log.csv"
SELLS = CACHE / "sell_log.csv"
REPORT = ROOT / "reports" / "alerts.md"
TABLE = ROOT / "reports" / "alerts.csv"
HORIZONS = (3, 6, 12)
MIN_SIGNALS = 10
FILES = ("daily_{t}.csv", "tiingo2_{t}.csv", "nasdaq_{t}.csv", "td_{t}.csv")
TODAY = pd.Timestamp(datetime.date.today())

# Fixed on 2026-12-13, before any horizon finished. Do not change it later.
PRECOMMIT_DATE = "2026-12-13"
BAR = {"signals": 30, "mean_above": 0.0, "beat_share": 0.55, "fail_share": 0.45,
       "horizon": 12}


# Files that would not read, named once each. The same broken file is probed for
# every alert on that name, and a line per probe would bury the report.
_WARNED: set[str] = set()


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
            if len(s) < 2:
                continue
            # Same guard as the panel builder: many 60% jumps is a broken series.
            # A newly listed name has few rows, so the guard needs 60 rows first.
            if len(s) > 60 and int((s.pct_change().abs() > 0.6).sum()) > 5:
                continue
            return s
        except Exception as exc:
            if str(path) not in _WARNED:
                _WARNED.add(str(path))
                print(f"note: {path.name} will not read as prices ({type(exc).__name__}); "
                      "the next source is tried", flush=True)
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


def load_alerts() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    if not SCANS.exists():
        raise SystemExit("cache/scan_log.csv is missing. Run the scan first.")
    scans = pd.read_csv(SCANS, dtype={"Date": str},
                        keep_default_na=False, na_values=[""])
    scans["Date"] = pd.to_datetime(scans["Date"], errors="coerce")
    scans = scans.dropna(subset=["Date", "Ticker"])
    for col in ("Status", "Bucket", "Version"):
        if col not in scans.columns:
            scans[col] = ""
    scans["Ticker"] = scans["Ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
    # A scoring version change can leave the same name twice on the same day.
    # Keep the newest version, or one alert counts twice. Compare the numbers
    # in the version as numbers so 2026.10 sorts after 2026.5.
    def _version_key(v):
        nums = [int(x) for x in re.findall(r"\d+", str(v))]
        return tuple((nums + [0, 0, 0])[:3])

    scans = (scans.assign(_vk=scans["Version"].map(_version_key))
             .sort_values("_vk")
             .drop_duplicates(["Date", "Ticker"], keep="last")
             .drop(columns="_vk")
             .reset_index(drop=True))
    # Apply the same buy guard as the app, with risk evidence from the complete
    # saved scan for each day. Old raw IN BUY ZONE rows that fail quality,
    # price, safe-buy or risk discipline are not buy alerts.
    scans = apply_quality_status(enrich_from_archive(scans))
    buys = scans[buy_alert_mask(scans)].copy()
    if SELLS.exists():
        sells = pd.read_csv(SELLS, dtype={"Date": str},
                            keep_default_na=False, na_values=[""])
        sells["Date"] = pd.to_datetime(sells["Date"], errors="coerce")
        sells["Ticker"] = sells["Ticker"].astype(str).str.upper().str.replace(".", "-", regex=False)
        sells = (sells.dropna(subset=["Date", "Ticker"])
                 .drop_duplicates(["Date", "Ticker"], keep="last"))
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
        missing = 0
        for _, r in signals.iterrows():
            s = cache.get(r["Ticker"])
            if s is None:
                missing += 1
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
            "no_price_file": missing,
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


def verdict(buy_stats: dict) -> str:
    """Plain English read of the fixed bar, or a note that it is too early."""
    st = buy_stats[BAR["horizon"]]
    if st["n"] < BAR["signals"]:
        return (f"Too early. The bar needs {BAR['signals']} finished buy alerts at "
                f"{BAR['horizon']} months; there are {st['n']}. No verdict yet.")
    if st["mean"] > BAR["mean_above"] and st["above"] >= BAR["beat_share"]:
        return (f"Passed. {st['n']} finished alerts, {st['mean'] * 100:+.1f} points on "
                f"average, {st['above'] * 100:.0f}% beat the scan.")
    if st["mean"] <= BAR["mean_above"] or st["above"] < BAR["fail_share"]:
        return (f"Failed. {st['n']} finished alerts, {st['mean'] * 100:+.1f} points on "
                f"average, {st['above'] * 100:.0f}% beat the scan.")
    return (f"Draw. {st['n']} finished alerts, {st['mean'] * 100:+.1f} points, "
            f"{st['above'] * 100:.0f}% beat the scan. That is between the pass and "
            "fail bars, so the answer is more waiting.")


def write_table(buys: pd.DataFrame, sells: pd.DataFrame,
                buy_stats: dict, sell_stats: dict) -> pd.DataFrame:
    """One row per signal type and horizon, for other tools to read."""
    rows = []
    for name, sig, stats in (("buy", buys, buy_stats), ("sell", sells, sell_stats)):
        for h in HORIZONS:
            st = stats[h]
            ok = st["n"] >= MIN_SIGNALS
            rows.append({
                "signal": name,
                "horizon_months": h,
                "signals": int(len(sig)),
                "finished": st["n"],
                "mean_spread_pts": round(st["mean"] * 100, 2) if ok else "",
                "pct_beat": round(st["above"] * 100, 1) if ok else "",
                "status": "ok" if ok else "too few",
            })
    df = pd.DataFrame(rows)
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(TABLE, index=False)
    return df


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
    no_price = int(sum(1 for t in buys["Ticker"].unique() if cache.get(t) is None))
    weak = int(buys["Status"].astype(str).str.contains("no 52W data").sum())

    lines = ["# Alert scorecard", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. "
             f"Sources: {len(scans)} scored rows on {len(days)} day(s) "
             f"({oldest} to {days[-1] if days else '-'}), "
             f"{len(buys)} buy alerts, {len(sells)} sell alerts.", "",
             "A buy alert is `IN BUY ZONE` in `Core Quality` after the shared quality, "
             "risk and price guard with archived scan evidence. Older raw `IN BUY ZONE` rows that fail the current guard "
             "are excluded. "
             "The spread is the alert's return minus the equal-weight average of "
             "every name scored that day, so a rising market does not flatter it. "
             "A sell alert is good when the spread is negative.", ""]

    if sum(finished.values()) == 0:
        lines += ["## Result", "",
                  "No horizon has finished yet. A 3-month result needs a scan that is "
                  "at least 3 months old, and the log starts on "
                  f"{oldest}. The scorecard fills in as scans run: a scan adds a row per "
                  "name, and this script needs no network.", ""]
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

    lines += ["", "## The bar, written before the answers arrive", "",
              f"Fixed on {PRECOMMIT_DATE}, before any horizon had finished. It does not move.", "",
              f"- At least {BAR['signals']} finished buy alerts at {BAR['horizon']} months.",
              f"- The average spread at {BAR['horizon']} months is above zero.",
              f"- At least {BAR['beat_share'] * 100:.0f}% of those alerts beat the average "
              "name in the same scan.", "",
              "Read it this way:",
              "- **Passed** when all three hold.",
              f"- **Failed** when the average spread is zero or below, or fewer than "
              f"{BAR['fail_share'] * 100:.0f}% beat the scan.",
              "- **Draw** in between. A draw means more waiting, not a new search.", "",
              "The 3-month and 6-month numbers are shown for information. They are not the test.", "",
              f"**Current verdict: {verdict(buy_stats)}**", "",
              "## What this shows", "",
              line("Buy alerts at 3, 6 and 12 months", buy_stats, True),
              line("Sell alerts at 3, 6 and 12 months", sell_stats, False), ""]

    notes = ["A horizon is 3, 6 or 12 calendar months after the scan date, not 30, 60 "
             "or 360 trading days.",
             "A horizon under 10 finished signals is not reported as a number. "
             "Spreads use the saved price files and skip a name when its start or "
             "end price is more than 15 days from the date asked for.",
             "The benchmark is the names scanned that day, not the S&P 500 index. "
             "The scan runs in three parts a day, so a day holds all three parts."]
    if no_price:
        notes.append(f"{no_price} buy alerts have no saved price file yet, so they "
                     "cannot be measured. They stay in the log and are counted when "
                     "their price file arrives.")
    if weak:
        notes.append(f"{weak} of the buy alerts carry `IN BUY ZONE (no 52W data)`. "
                     "They are included because the app showed them as a buy.")
    notes.append("One alert counts once per name per day.")
    lines += ["How to read the numbers:", ""] + [f"- {n}" for n in notes] + [""]

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    table = write_table(buys, sells, buy_stats, sell_stats)
    try:
        shown = REPORT.relative_to(ROOT)
    except ValueError:
        shown = REPORT
    print(f"[{'PASS' if sum(finished.values()) else 'WAIT'}] alerts: "
          f"{len(buys)} buy and {len(sells)} sell signals over {len(days)} day(s); "
          f"finished 3m={finished[3]}, 6m={finished[6]}, 12m={finished[12]}. "
          f"Wrote {shown} and {len(table)} CSV rows.")


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    main()
