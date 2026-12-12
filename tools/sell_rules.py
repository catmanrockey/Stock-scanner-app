#!/usr/bin/env python3
"""Compare ways to leave a position: hold, stop-loss, take-profit, time.

Buy rule is fixed: on the first trading day of July each year, take the best
fifth of the panel by the four-signal score (book/market, Piotroski, accruals,
Ohlson O). Then each exit rule is applied to the same trades, so the rules are
compared on identical positions.

A price file that stops before the exit date means the company was delisted.
The trade then ends at the last price we have, which is how a real loss shows up.

Usage:
    python3 tools/sell_rules.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
PANEL = ROOT / "data" / "panel.csv"
REPORT = ROOT / "reports" / "sell_rules.md"
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "accruals": (-1, 1),
        "sy": (-20, 20)}
SIGNALS = {"bm": True, "fscore": True, "accruals": False, "ohlson": False}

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
            # Same guard as the panel builder: five 60% jumps is a broken series.
            if len(s) > 60 and int((s.pct_change().abs() > 0.6).sum()) <= 5:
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


def simulate(prices: pd.Series, entry: pd.Timestamp, rule: dict):
    end = entry + pd.DateOffset(months=12)
    stops = month_ends(prices, entry, end).iloc[1:]  # check after the first month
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
        if "trail" in rule and px / peak - 1 <= rule["trail"]:
            return ret, i, "stop"
        if "stop" in rule and ret <= rule["stop"]:
            return ret, i, "stop"
        if "target" in rule and ret >= rule["target"]:
            return ret, i, "target"
        if i >= months:
            return ret, i, "time"
    # ran out of data: delisted, or 12 months reached
    ret = float(path.iloc[-1]) / entry_price - 1
    return ret, 12, ("delisted" if last_date < end - pd.Timedelta(days=20) else "hold")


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
    years = sorted(y for y in d["year"].unique() if y <= 2024)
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
    print(f"{len(rows)} trades with price data, {len(prices)} names checked", flush=True)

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
        yr_cagr = np.prod([1 + np.mean(v) for v in by_year.values()]) ** (1 / len(by_year)) - 1
        per_rule[label] = {"mean": np.mean(rets), "median": np.median(rets), "worst": np.min(rets),
                           "share_down_20": np.mean([r < -0.2 for r in rets]),
                           "cagr": yr_cagr, "years": len(by_year), "trades": len(rets), "exits": exits}
    base = per_rule.get("hold 12 months", {}).get("cagr", 0)
    for label, s in per_rule.items():
        out.append({"rule": label, **s, "vs_hold": (s["cagr"] - base) * 100})
    res = pd.DataFrame(out).sort_values("cagr", ascending=False)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Sell rules", "",
             f"Trades: {len(rows)}. Buy rule: best fifth of the panel each July.",
             "A price file that ends early means delisting; the trade ends there.",
             "Rules are checked once a month, on the last close. A stock that gaps down "
             "through a stop is sold at the gapped price, so a stop cannot cap every loss.",
             "The sample is small: about 9 trades a year, survivors only until the "
             "delisted prices are all in.", "",
             "| Exit rule | Return a year | Meaning | vs hold | Trades | Worst trade | Stops | Targets |", "|---|---|---|---|---|---|---|---|"]
    for _, r in res.iterrows():
        lines.append(f"| {r['rule']} | {r['cagr'] * 100:+.1f}% | {r['mean'] * 100:+.1f}% a trade | "
                     f"{r['vs_hold']:+.1f}% | {int(r['trades'])} | {r['worst'] * 100:+.0f}% | "
                     f"{int(r['exits'].get('stop', 0))} | {int(r['exits'].get('target', 0))} |")
    REPORT.write_text("\n".join(lines) + "\n")
    res.to_csv(ROOT / "reports" / "sell_rules.csv", index=False)
    print(res[["rule", "cagr", "mean", "worst", "trades"]].to_string(index=False))


if __name__ == "__main__":
    main()
