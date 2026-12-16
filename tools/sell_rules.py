#!/usr/bin/env python3
"""Compare ways to leave a position: hold, stop-loss, take-profit, time.

Buy rule is fixed: on the first trading day of July each year, take the best
fifth of the panel by the frozen four-signal mix (book/market, gross
profit/assets, accruals, Ohlson O), read from tools/signals.py. Then each exit
rule is applied to the same trades, so the rules are compared on identical
positions.

A price file that stops before the exit date means the company was delisted.
The trade then ends at the last price we have, which is how a real loss shows up.

Usage:
    python3 tools/sell_rules.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from signals import FROZEN_MIX, SIGNALS as SIGNAL_TABLE

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
PANEL = ROOT / "data" / "panel.csv"
REPORT = ROOT / "reports" / "sell_rules.md"
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "accruals": (-1, 1),
        "sy": (-20, 20)}
# Column name -> is a bigger number better, taken from the frozen mix. Before
# this, the file used Piotroski here and the frozen mix uses gross profit/assets,
# so the report called a different four-signal score "the four-signal score".
SIGNALS = {SIGNAL_TABLE[name][0]: SIGNAL_TABLE[name][1] for name in FROZEN_MIX}

RULES = {
    "hold 12 months": {},
    "stop -10%": {"stop": -0.10},
    "stop -20%": {"stop": -0.20},
    "stop -30%": {"stop": -0.30},
    "trailing stop -15%": {"trail": -0.15},
    "trailing stop -25%": {"trail": -0.25},
    "target +20%": {"target": 0.20},
    "target +30%": {"target": 0.30},
    "target +50%": {"target": 0.50},
    "stop -20% / target +30%": {"stop": -0.20, "target": 0.30},
    "exit after 3 months": {"months": 3},
    "exit after 6 months": {"months": 6},
    "exit after 9 months": {"months": 9},
}


def load_prices(ticker: str) -> pd.Series | None:
    for name in (f"daily_{ticker}.csv", f"tiingo2_{ticker}.csv"):
        path = CACHE / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else "close"
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None))
            s = s.dropna().sort_index()
            # Same rule as the panel builder: a 10x day is a reused ticker or an
            # unadjusted split, so the series is refused; real squeeze days are kept.
            if len(s) > 60 and float(s.pct_change().abs().max() or 0.0) < 10.0:
                return s
        except Exception:
            continue
    return None


def score(d: pd.DataFrame) -> pd.Series:
    parts = []
    for col, higher in SIGNALS.items():
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r)
    total = sum(parts)
    return total.where(pd.concat(parts, axis=1).notna().all(axis=1)) / len(parts)


def month_ends(prices: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    w = prices.loc[start:end]
    if w.empty:
        return w
    return w.groupby([w.index.year, w.index.month]).last()


# A price exactly on a stop or target must count. 90 / 100 - 1 is
# -0.09999999999999998, so a stop at -10% did not fire on the exact number.
EPS = 1e-9


def simulate(prices: pd.Series, entry: pd.Timestamp, rule: dict):
    """(return, month number, why the trade ended) for one name and one rule.

    The entry month is not checked: the first check is the last close of the
    first full month after entry. A stop is a monthly close rule, so a stock
    that gaps down through it is sold at that close, not at the stop price.
    """
    end = entry + pd.DateOffset(months=12)
    stops = month_ends(prices, entry, end).iloc[1:]
    entry_price = float(prices.loc[entry:].iloc[0])
    path = prices.loc[entry:end]
    if path.empty:
        return None
    last_date = path.index[-1]
    months = rule.get("months", 12)
    peak = entry_price
    for i, (_, px) in enumerate(stops.items(), start=1):
        ret = px / entry_price - 1
        peak = max(peak, float(px))
        if "trail" in rule and px / peak - 1 <= rule["trail"] + EPS:
            return ret, i, "stop"
        if "stop" in rule and ret <= rule["stop"] + EPS:
            return ret, i, "stop"
        if "target" in rule and ret >= rule["target"] - EPS:
            return ret, i, "target"
        if i >= months:
            return ret, i, "time"
    # Ran out of data: the company left, or its last month is not a full year.
    ret = float(path.iloc[-1]) / entry_price - 1
    return ret, len(stops), ("delisted" if last_date < end - pd.Timedelta(days=20) else "hold")


def main() -> None:
    d = pd.read_csv(PANEL).dropna(subset=["fwd"]).copy()
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in CLIP.items():
        if col in d.columns:
            d[col] = d[col].clip(lo, hi)
    d["score"] = score(d)
    prices = {}
    rows = []
    counts: dict[int, int] = {}
    # Every year the panel holds a complete forward return for. The cutoff used
    # to be 2024, which silently dropped a finished 2025 window.
    years = sorted(int(y) for y in d["year"].unique())
    for y in years:
        g = d[d["year"] == y].dropna(subset=["score"])
        if len(g) < 8:
            continue
        k = max(2, int(len(g) * 0.2))
        for _, stock in g.nlargest(k, "score").iterrows():
            t = stock["ticker"]
            if t not in prices:
                prices[t] = load_prices(t)
            px = prices[t]
            if px is None:
                continue
            entry = px.loc[px.index >= pd.Timestamp(year=y, month=7, day=1)]
            if entry.empty:
                continue
            rows.append((y, t, entry.index[0], px))
            counts[y] = counts.get(y, 0) + 1
    print(f"{len(rows)} trades with price data, {len(prices)} names checked", flush=True)
    if not rows:
        print("No trades have a saved price; no report was written.")
        return

    out = []
    per_rule = {}
    for label, rule in RULES.items():
        rets, beats, exits = [], 0, {"stop": 0, "target": 0, "time": 0, "hold": 0, "delisted": 0}
        by_year = {}
        for y, t, entry, px in rows:
            res = simulate(px, entry, rule)
            if res is None:
                continue
            ret, months, why = res
            rets.append(ret)
            exits[why] = exits.get(why, 0) + 1
            by_year.setdefault(y, []).append(ret)
        if not rets:
            continue
        # A year whose average return is -100% or worse would make the product
        # zero or negative; growth is floored so the root stays real.
        growth = [max(1.0 + float(np.mean(v)), 1e-6) for v in by_year.values()]
        yr_cagr = float(np.prod(growth)) ** (1 / len(by_year)) - 1
        per_rule[label] = {"mean": np.mean(rets), "median": np.median(rets), "worst": np.min(rets),
                           "share_down_20": np.mean([r < -0.2 for r in rets]),
                           "cagr": yr_cagr, "years": len(by_year), "trades": len(rets), "exits": exits}
    base = per_rule.get("hold 12 months", {}).get("cagr", 0)
    for label, s in per_rule.items():
        out.append({"rule": label, **s, "vs_hold": (s["cagr"] - base) * 100})
    res = pd.DataFrame(out).sort_values("cagr", ascending=False)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lo, hi = (min(counts.values()), max(counts.values())) if counts else (0, 0)
    per_year = len(rows) / max(len(counts), 1)
    lines = ["# Sell rules", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M} on {len(d):,} company-years, "
             f"{d['ticker'].nunique()} names. The buy rule is the frozen four-signal mix "
             "(book/market, gross profit/assets, accruals, Ohlson O).",
             f"Trades: {len(rows)}. One trade is one name, bought at the first July close and "
             f"held for up to a year. The buy rule takes the best fifth of the panel each July; "
             f"of those picks, {lo} to {hi} have a saved price each year, {per_year:.0f} on "
             f"average.",
             f"Years {min(counts)}-{max(counts)}, every year the panel has a complete 12-month "
             "return for. 2026 has no complete 12-month return yet, so it is not used.",
             "Rules are checked on the last close of each full month after entry. The entry "
             "month is not checked. A stock that gaps down through a stop is sold at the "
             "gapped close, so a stop cannot cap every loss.",
             "The ranking is the pooled one used in the rest of this project: every "
             "company-year is ranked against every other, not inside its own year.",
             "A price file that ends early means the company left the index. The trade then "
             "ends at the last price we have, which is how a real loss shows up.", "",
             "A rule that leaves early holds cash for the rest of the year at 0%, so its",
             "column is not an annual rate: the 3-month row is the return through the third",
             "full month after the entry month, not a year of it. Read those rows against",
             "hold within the same exposure.",
             "",
             "| Exit rule | Return a year (then cash) | Meaning | vs hold | Trades | Worst trade | "
             "Stops | Targets |", "|---|---|---|---|---|---|---|---|"]
    for _, r in res.iterrows():
        lines.append(f"| {r['rule']} | {r['cagr'] * 100:+.1f}% | {r['mean'] * 100:+.1f}% a trade | "
                     f"{r['vs_hold']:+.1f}% | {int(r['trades'])} | {r['worst'] * 100:+.0f}% | "
                     f"{int(r['exits'].get('stop', 0))} | {int(r['exits'].get('target', 0))} |")
    REPORT.write_text("\n".join(lines) + "\n")
    res.to_csv(ROOT / "reports" / "sell_rules.csv", index=False)
    print(res[["rule", "cagr", "mean", "worst", "trades"]].to_string(index=False))


def _check() -> int:
    """Hand-worked cases for the exit rules. Exit 1 on any wrong answer.

    One price per month end, so the month number in the answer can be counted
    by eye. The entry month is July; the first check is the end of August.
    """
    idx = pd.to_datetime(["2020-07-01", "2020-07-31", "2020-08-31", "2020-09-30",
                          "2020-10-30", "2020-11-30", "2020-12-31", "2021-01-29",
                          "2021-02-26", "2021-03-31", "2021-04-30", "2021-05-28",
                          "2021-06-30"])

    def run(values, rule):
        series = pd.Series(values, index=idx[:len(values)])
        return simulate(series, idx[0], rule)

    flat = [100, 100]
    cases = [
        # exactly -10% must fire, though 90 / 100 - 1 is -0.09999999999999998
        ("stop at exactly -10%", run(flat + [90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100],
                                     {"stop": -0.10}), (-0.10, 1, "stop")),
        # a gap through the stop is sold at the gapped close, not at -10%
        ("gap through -10%", run(flat + [80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90],
                                  {"stop": -0.10}), (-0.20, 1, "stop")),
        ("target +20% in month 2", run(flat + [105, 120, 121, 122, 123, 124, 125, 126, 127,
                                               128, 129], {"target": 0.20}), (0.20, 2, "target")),
        # peak 120, then 100: -16.7% from the peak, which is a -15% trailing stop
        ("trailing -15% from 120", run(flat + [110, 120, 100, 101, 102, 103, 104, 105, 106,
                                              107, 108], {"trail": -0.15}), (0.0, 3, "stop")),
        ("exit after 3 months", run(flat + [101, 102, 103, 104, 105, 106, 107, 108, 109, 110,
                                            111], {"months": 3}), (0.03, 3, "time")),
        # two closes: July is the entry month, so only August is a full month
        ("data ends early", run([100, 100, 101], {"months": 6}), (0.01, 1, "delisted")),
        ("stop -20 / target +30", run(flat + [105, 110, 115, 120, 125, 130, 131, 132, 133,
                                              134, 135], {"stop": -0.20, "target": 0.30}),
         (0.30, 6, "target")),
    ]
    bad = 0
    for label, got, want in cases:
        if got is None:
            print(f"FAIL {label}: no result")
            bad += 1
            continue
        ret, month, why = got
        ok = abs(ret - want[0]) < 1e-6 and month == want[1] and why == want[2]
        print(f"{'ok  ' if ok else 'FAIL'} {label}: {ret:+.4f} month {month} {why}"
              + ("" if ok else f"  (want {want[0]:+.4f} month {want[1]} {want[2]})"))
        bad += 0 if ok else 1
    print(f"sell_rules_check: {'PASS' if not bad else 'FAIL'} ({len(cases)} cases)")
    return 0 if not bad else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        raise SystemExit(_check())
    main()
