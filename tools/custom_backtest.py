#!/usr/bin/env python3
"""Run your own method on the saved panel, with your own settings.

The app's test page ran a fixed set of methods at one basket size and one cost.
This tool runs any mix of the 23 saved signals, in either universe, over any
year range, at any basket size and any cost, so the user can check a method
before they trust it.

The math is the same as tools/method_search.py:
- one 0-100 rank per stock per year, the weighted mean of its signal ranks;
- a name missing any chosen signal is dropped, never scored as zero;
- the top share of names is held one year, equal weight;
- cost is charged on the share of the basket that changed.

Honesty rules:
- A mix built after looking at the data is a new trial. Its p is not corrected
  for that. The page says so, and shows the number of methods already tried.
- The engine refuses a basket thinner than eight names: a rank on six names is
  not a test.

Usage:
    python tools/custom_backtest.py            # the frozen mix, both universes
    python tools/custom_backtest.py --check    # the frozen mix must match the
                                               # saved factor_lab.csv result
"""
from __future__ import annotations

import importlib.util
import sys
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANELS = {"large": ROOT / "data" / "panel.csv", "mid": ROOT / "data" / "panel_mid.csv"}
RESULTS = ROOT / "reports" / "factor_lab.csv"
TOLERANCE = 0.15          # points a year between this engine and the saved CSV
MIN_HOLDINGS = 8          # same floor as method_search.py

from signals import FROZEN_MIX, SIGNALS as SHARED_SIGNALS  # noqa: E402

FROZEN = [(name, weight, SHARED_SIGNALS[name][1]) for name, weight in FROZEN_MIX.items()]

SIGNAL_HELP = {
    "book/market": "book value over price. A higher number means cheaper.",
    "earnings yield": "yearly earnings over price, in percent.",
    "gross profit/assets": "gross profit over total assets.",
    "Piotroski": "nine accounting checks, 0 to 9. Higher is stronger.",
    "accruals": "profit not backed by cash. Lower is better.",
    "Ohlson O": "bankruptcy score. Lower is safer.",
    "shareholder yield": "dividends plus buybacks, in percent.",
    "ROA": "profit over assets, in percent.",
    "momentum": "price change over the past year.",
    "low PEG": "price over growth. Lower is cheaper.",
    "low volatility": "smaller price swings over the year.",
    "near 52w high": "price close to its one-year high.",
    "momentum 12-1": "past year, skipping the last month.",
    "one-month reversal": "last month's price move.",
    "MAX lottery": "biggest one-day gains last month. Lower is calmer.",
    "low asset growth": "how fast the balance sheet grew. Lower is better.",
    "low net operating assets": "a lighter balance sheet.",
    "low share issuance": "fewer new shares sold.",
    "cash flow/assets": "cash from operations over assets.",
    "free cash flow/assets": "free cash over assets.",
    "ROIC": "return on invested capital, in percent.",
    "gross margin": "gross profit over sales.",
    "Altman Z": "bankruptcy test. Above 3 is safe.",
}


# Where a research signal has the same number in today's scan, this map lets one
# method be scored today as well as backtested. Only exact matches are here: a
# return on equity is not a return on assets, so it is not mapped. A signal with
# no row here is backtest only, and the page says so.
# name: (scan column, a bigger scan number is a better signal)
SCAN_MAP = {
    "book/market": ("P/B", False),          # a lower P/B is a higher book/market
    "earnings yield": ("P/E", False),       # a lower P/E is a higher earnings yield
    "gross profit/assets": ("GP/Assets %", True),
    "accruals": ("Accruals %", False),
    "Piotroski": ("F-Score (0-9)", True),
    "Ohlson O": ("Ohlson O", False),
    "shareholder yield": ("Shareholder Yield %", True),
    "Altman Z": ("Altman Z", True),
    "low volatility": ("3Y Vol %", False),
    "momentum 12-1": ("12-1M Mom %", True),
    "near 52w high": ("52W Pos %", True),
    "low asset growth": ("Asset Gr %", False),
}


def method_search():
    path = Path(__file__).resolve().parent / "method_search.py"
    spec = importlib.util.spec_from_file_location("cb_method_search", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_panel(universe: str = "large") -> pd.DataFrame:
    """The saved panel for one universe, cleaned the same way as the research."""
    ms = method_search()
    return ms.load(PANELS[universe])


def signal_names() -> list[str]:
    """The shared table, in its own order, not a second copy."""
    return list(SHARED_SIGNALS)


def score(d: pd.DataFrame, picks: list[tuple[str, float, bool]]) -> pd.Series:
    """Weighted mean percentile, 0-100. A name missing a signal gets no score."""
    ms = method_search()
    parts, total = [], 0.0
    for name, weight, higher in picks:
        col = ms.SIGNALS[name][0]
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
        if not higher:
            r = 1.0 - r
        parts.append(r * float(weight))
        total += float(weight)
    if not parts or total <= 0:
        return pd.Series(np.nan, index=d.index)
    complete = pd.concat(parts, axis=1).notna().all(axis=1)
    return (sum(parts) / total).where(complete)


def score_today(df: pd.DataFrame, picks: list[tuple[str, float, bool]]):
    """(0-100 score, signals used, signals with no scan field) for today's rows.

    Only the mapped fields are used. The score is renormalised over the weights
    that could be used, so a signal with no scan field does not push every name
    down. The page names the missing signals beside the list.
    """
    ms = method_search()
    parts, weights, used, missing = [], [], [], []
    for name, weight, higher in picks:
        spec = SCAN_MAP.get(name)
        col = spec[0] if spec else None
        if not col or col not in df.columns:
            missing.append(name)
            continue
        s = pd.to_numeric(df[col], errors="coerce")
        if col in ("P/E", "P/B"):
            # A negative P/E is a loss and a negative P/B is negative book value.
            # Neither means "very cheap", so neither gets a rank.
            s = s.where(s > 0)
        pct = s.rank(pct=True) * 100.0
        if not spec[1]:
            pct = 100.0 - pct
        if bool(higher) != bool(ms.SIGNALS[name][1]):
            pct = 100.0 - pct
        parts.append(pct * float(weight))
        weights.append(float(weight))
        used.append(name)
    if not parts or sum(weights) <= 0:
        return pd.Series(np.nan, index=df.index), used, missing
    table = pd.concat(parts, axis=1)
    complete = table.notna().all(axis=1)
    return (sum(parts) / sum(weights)).where(complete), used, missing


def yearly(d: pd.DataFrame, rank: pd.Series, frac: float, cost_bps: float,
           min_holdings: int = MIN_HOLDINGS):
    """(one row per year, years skipped for a thin basket)."""
    tmp = d.assign(_s=rank)
    rows, skipped, prev = [], 0, set()
    for year in sorted(tmp["year"].unique()):
        g = tmp[tmp["year"] == year]
        g = g[g["_s"].notna()]
        if len(g) < MIN_HOLDINGS:
            skipped += 1
            continue
        k = max(2, int(len(g) * frac))
        if k < min_holdings:
            skipped += 1
            continue
        pick = g.nlargest(k, "_s")
        held = set(pick["ticker"].astype(str))
        turnover = 1.0 if not prev else 1.0 - len(held & prev) / max(len(held), 1)
        prev = held
        basket = float(pick["fwd"].mean())
        member = float(g["fwd"].mean())
        cost = turnover * 2 * cost_bps / 10000.0
        rows.append({"year": int(year), "basket_pct": basket * 100, "cost_pts": cost * 100,
                     "net_pct": (basket - cost) * 100, "member_pct": member * 100,
                     "spread_pts": (basket - cost - member) * 100,
                     "holdings": int(len(pick)), "turnover_pct": turnover * 100,
                     "beaten": bool(basket - cost > member)})
    return rows, skipped


def _growth(values: list[float]) -> float:
    return float(np.prod([1 + v for v in values]) ** (1 / len(values)) - 1)


def summarise(rows: list[dict], skipped: int) -> dict | None:
    if not rows:
        return None
    net = [r["net_pct"] / 100.0 for r in rows]
    member = [r["member_pct"] / 100.0 for r in rows]
    spreads = np.array([r["spread_pts"] / 100.0 for r in rows], dtype=float)
    mean_spread = float(spreads.mean()) * 100
    compounded = (_growth(net) - _growth(member)) * 100
    t, p = 0.0, 1.0
    if len(spreads) >= 3 and spreads.std(ddof=1) > 0:
        t = float(spreads.mean() / (spreads.std(ddof=1) / np.sqrt(len(spreads))))
        p = 0.5 * erfc(t / sqrt(2))
    halves = []
    for lo, hi in ((rows[0]["year"], 2017), (2018, rows[-1]["year"])):
        part = [r for r in rows if lo <= r["year"] <= hi]
        halves.append(round((_growth([r["net_pct"] / 100.0 for r in part])
                             - _growth([r["member_pct"] / 100.0 for r in part])) * 100, 1)
                      if part else 0.0)
    return {
        "years": len(rows), "skipped": skipped, "mean_spread": round(mean_spread, 1),
        "compounded_spread": round(compounded, 1),
        "beat": int(sum(r["beaten"] for r in rows)),
        "turnover": round(float(np.mean([r["turnover_pct"] for r in rows])), 0),
        "trades": int(sum(round(r["turnover_pct"] / 100 * r["holdings"]) for r in rows)),
        "t": round(t, 2), "p": round(p, 3),
        "first_half": halves[0], "second_half": halves[1],
    }


def methods_tried() -> int:
    """How many methods the saved search tried. One more must be added by the user."""
    try:
        return int(len(pd.read_csv(RESULTS)))
    except Exception:
        return 0


def run(picks: list[tuple[str, float, bool]], universe: str = "large", frac: float = 0.2,
        cost_bps: float = 10.0, start: int | None = None, end: int | None = None,
        min_holdings: int = MIN_HOLDINGS) -> dict:
    """Run one mix and return {"years": DataFrame, "summary": dict, "data": dict}."""
    d = load_panel(universe)
    total_rows, total_names = len(d), int(d["ticker"].nunique())
    if start is not None:
        d = d[d["year"] >= int(start)]
    if end is not None:
        d = d[d["year"] <= int(end)]
    if d.empty:
        return {"years": pd.DataFrame(), "summary": None,
                "data": {"rows": 0, "names": 0, "from": start, "to": end}}
    rank = score(d, picks)
    rows, skipped = yearly(d, rank, frac, cost_bps, min_holdings)
    return {
        "years": pd.DataFrame(rows),
        "summary": summarise(rows, skipped),
        "data": {"rows": total_rows, "names": total_names,
                 "from": int(d["year"].min()), "to": int(d["year"].max()),
                 "scored": int(rank.notna().sum()),
                 "fill": {name: round(float(
                     pd.to_numeric(d[method_search().SIGNALS[name][0]],
                                   errors="coerce").notna().mean()) * 100, 0)
                     for name, _, _ in picks}},
    }


def frozen_baseline(universe: str = "large", frac: float = 0.2, cost_bps: float = 10.0,
                    start: int | None = None, end: int | None = None) -> dict:
    return run(FROZEN, universe=universe, frac=frac, cost_bps=cost_bps,
               start=start, end=end)


def check_against_saved() -> tuple[bool, str]:
    """The frozen mix at the fixed settings must match the saved research result."""
    got = frozen_baseline("large", frac=0.2, cost_bps=10.0)
    summary = got["summary"]
    if not summary:
        return False, "the frozen mix returned nothing"
    try:
        saved = pd.read_csv(RESULTS).set_index("label")
        want = float(saved.loc["App four-signal mix", "spread"])
    except Exception as exc:
        return False, f"reports/factor_lab.csv will not read: {type(exc).__name__}"
    if abs(summary["compounded_spread"] - want) > TOLERANCE:
        return False, (f"this engine says {summary['compounded_spread']:+.2f}, the saved CSV "
                       f"says {want:+.2f}")
    return True, (f"frozen mix {summary['compounded_spread']:+.2f} points equals the saved "
                  f"{want:+.2f} within {TOLERANCE}")


def main() -> None:
    if "--check" in sys.argv:
        ok, message = check_against_saved()
        print(("PASS " if ok else "FAIL ") + message)
        raise SystemExit(0 if ok else 1)
    for universe in ("large", "mid"):
        got = frozen_baseline(universe)
        s = got["summary"]
        if not s:
            print(f"{universe}: no usable years")
            continue
        print(f"{universe}: {s['mean_spread']:+.1f} points a year, {s['beat']}/{s['years']} "
              f"years, compounded {s['compounded_spread']:+.1f}, t {s['t']:+.2f}, "
              f"p {s['p']:.3f}, {got['data']['rows']} rows, {got['data']['names']} names")


if __name__ == "__main__":
    main()
