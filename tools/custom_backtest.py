#!/usr/bin/env python3
"""Run your own method on the saved panel, with your own settings.

The app's test page ran a fixed set of methods at one basket size and one cost.
This tool runs any mix of the 23 saved signals, in either universe, over any
year range, at any basket size and any cost, so the user can check a method
before they trust it.

The math is the same as tools/method_search.py:
- one 0-1 percentile rank per stock per signal, then the weighted mean (the
  page multiplies by 100 for a 0-100 view);
- a name missing any chosen signal is dropped, never scored as zero;
- the top share of names is held one year, equal weight;
- the first year is a full build, so its turnover is 1.0;
- cost is charged on the share of the basket that changed.

Honesty rules:
- A mix built after looking at the data is a new trial. Its p is not corrected
  for that. The page says so, and shows the number of methods already tried.
- The engine refuses a basket thinner than eight names: a rank on six names is
  not a test.
- The p value is one-sided: the chance that a true zero reaches this t or more,
  in the one direction that says the method wins. A two-sided p is twice as
  large, and summarise() returns it as p_two_sided. The headline p uses the
  normal curve, the same as every saved report. With 16 years that is a little
  too small: the frozen mix read 0.033 by normal and 0.043 by the exact
  Student-t test on the 2026-12-13 panel, which summarise() returns as p_t.

Rank note (read this before quoting a number):
    By default the percentile rank is taken over every row of the panel, all
    years pooled, because every saved report was built that way. That is not
    the textbook cross-sectional basis: a 2010 name is compared with 2025
    names, so a signal whose level drifts over the years changes its weight.
    Ranked inside each year instead, the frozen mix scores about +3.4 points a
    year rather than +4.0, and the six-signal mix about +1.0 rather than 0.0.
    Pass rank_by_year=True to use that basis. Do not mix the two on one page.
    The per-year basis needs the same change in method_search.py and the reports
    before it can replace the frozen numbers.

Usage:
    python tools/custom_backtest.py            # the frozen mix, both universes
    python tools/custom_backtest.py --check    # the frozen mix must match the
                                               # saved factor_lab.csv result
"""
from __future__ import annotations

import importlib.util
import sys
from math import erfc, lgamma, log, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANELS = {"large": ROOT / "data" / "panel.csv", "mid": ROOT / "data" / "panel_mid.csv"}
RESULTS = ROOT / "reports" / "factor_lab.csv"
TOLERANCE = 0.02          # points a year between this engine and the saved CSV.
# Compared on the unrounded figure. The measured gap on the frozen mix is about
# 0.01, so 0.02 catches a real change. The old 0.15 was fifteen times that gap,
# and it was compared on a number already rounded to one decimal, where rounding
# alone can move the last digit by 0.05.
MIN_HOLDINGS = 8          # same floor as method_search.py
HALF = 2017               # the first half ends here; the second half starts in 2018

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


def score(d: pd.DataFrame, picks: list[tuple[str, float, bool]],
          rank_by_year: bool = False) -> pd.Series:
    """Weighted mean percentile, 0-1. A name missing a signal gets no score.

    rank_by_year=True ranks each signal inside its own year, which is the usual
    cross-section. The default pools every year, to match the saved reports.
    """
    parts, total = [], 0.0
    for name, weight, higher in picks:
        col = SHARED_SIGNALS[name][0]
        s = pd.to_numeric(d[col], errors="coerce")
        r = s.groupby(d["year"]).rank(pct=True) if rank_by_year else s.rank(pct=True)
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
    """(one row per year, years skipped for a thin basket).

    The first year is a full build, so it pays one full round trip. A year that
    cannot hold the floor is skipped and the next year is charged against the
    last basket actually held.
    """
    tmp = d.assign(_s=rank)
    rows, skipped, prev = [], 0, set()
    for year in sorted(tmp["year"].unique()):
        g = tmp[tmp["year"] == year]
        g = g[g["_s"].notna()]
        if len(g) < MIN_HOLDINGS:
            skipped += 1
            continue
        k = max(2, int(len(g) * frac))
        if k < max(MIN_HOLDINGS, min_holdings):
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


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Lentz method)."""
    tiny, eps, most = 1e-300, 3e-14, 300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, most + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        step = d * c
        h *= step
        if abs(step - 1.0) < eps:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta I_x(a, b), 0 to 1."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = np.exp(lgamma(a + b) - lgamma(a) - lgamma(b)
                   + a * log(x) + b * log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_p_one_sided(t: float, df: int) -> float:
    """Exact one-sided p from Student's t, for a t built on `df` years.

    16 yearly spreads are not a normal sample. The normal p that every saved
    report uses is a little too small: the frozen mix shows 0.033 by normal and
    0.043 by t on the 2026-12-13 panel. Both are reported so the gap is visible.
    """
    if df <= 0:
        return 1.0
    if t == 0:
        return 0.5
    p = 0.5 * _betai(df / 2.0, 0.5, df / (df + t * t))
    return float(p if t > 0 else 1.0 - p)


def summarise(rows: list[dict], skipped: int) -> dict | None:
    """Headline numbers for the yearly rows.

    mean_spread is the plain average of the yearly after-cost spreads, in
    points. compounded_spread is the after-cost yearly return compounded, minus
    the member return compounded, also in points. They answer different
    questions, so both are kept. t and p come from the yearly spreads: one
    observation a year, a one-sided normal p, and p_two_sided beside it.
    """
    if not rows:
        return None
    net = [r["net_pct"] / 100.0 for r in rows]
    member = [r["member_pct"] / 100.0 for r in rows]
    spreads = np.array([r["spread_pts"] / 100.0 for r in rows], dtype=float)
    mean_spread = float(spreads.mean()) * 100
    compounded = (_growth(net) - _growth(member)) * 100
    t, p, p2, p_t = 0.0, 1.0, 1.0, 1.0
    if len(spreads) >= 3 and spreads.std(ddof=1) > 0:
        t = float(spreads.mean() / (spreads.std(ddof=1) / np.sqrt(len(spreads))))
        p = 0.5 * erfc(t / sqrt(2))          # same basis as every saved report
        p2 = 0.5 * erfc(abs(t) / sqrt(2)) * 2
        p_t = t_p_one_sided(t, len(spreads) - 1)   # exact for this many years
    halves = []
    for lo, hi in ((rows[0]["year"], HALF), (HALF + 1, rows[-1]["year"])):
        part = [r for r in rows if lo <= r["year"] <= hi]
        # A half with no years has no spread. It used to print 0.0, which reads
        # as a measured flat year for a range that does not reach it.
        halves.append(round((_growth([r["net_pct"] / 100.0 for r in part])
                             - _growth([r["member_pct"] / 100.0 for r in part])) * 100, 1)
                      if part else float("nan"))
    return {
        "years": len(rows), "skipped": skipped, "mean_spread": round(mean_spread, 1),
        "compounded_spread": round(compounded, 1),
        # Unrounded copies, for the check against the saved CSV: a rounded 4.0
        # cannot be held to 0.02 of 4.0115.
        "mean_spread_exact": round(mean_spread, 4),
        "compounded_exact": round(compounded, 4),
        "beat": int(sum(r["beaten"] for r in rows)),
        "turnover": round(float(np.mean([r["turnover_pct"] for r in rows])), 0),
        "trades": int(sum(round(r["turnover_pct"] / 100 * r["holdings"]) for r in rows)),
        "t": round(t, 2), "p": round(p, 3), "p_two_sided": round(p2, 3),
        "p_t": round(p_t, 3),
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
        min_holdings: int = MIN_HOLDINGS, rank_by_year: bool = False) -> dict:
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
    rank = score(d, picks, rank_by_year=rank_by_year)
    rows, skipped = yearly(d, rank, frac, cost_bps, min_holdings)
    return {
        "years": pd.DataFrame(rows),
        "summary": summarise(rows, skipped),
        "data": {"rows": total_rows, "names": total_names,
                 "from": int(d["year"].min()), "to": int(d["year"].max()),
                 "scored": int(rank.notna().sum()),
                 "rank": "within year" if rank_by_year else "pooled years",
                 "fill": {name: round(float(
                     pd.to_numeric(d[SHARED_SIGNALS[name][0]],
                                   errors="coerce").notna().mean()) * 100, 0)
                     for name, _, _ in picks}},
    }


def frozen_baseline(universe: str = "large", frac: float = 0.2, cost_bps: float = 10.0,
                    start: int | None = None, end: int | None = None,
                    rank_by_year: bool = False) -> dict:
    return run(FROZEN, universe=universe, frac=frac, cost_bps=cost_bps,
               start=start, end=end, rank_by_year=rank_by_year)


def check_against_saved() -> tuple[bool, str]:
    """The frozen mix at the fixed settings must match the saved research result.

    Three things are compared, not one: the after-cost yearly compounding, the
    number of years tested, and the number of years beaten. A change in the
    ranking can keep the headline close while quietly picking other names.
    """
    got = frozen_baseline("large", frac=0.2, cost_bps=10.0)
    summary = got["summary"]
    if not summary:
        return False, "the frozen mix returned nothing"
    try:
        saved = pd.read_csv(RESULTS).set_index("label")
    except Exception as exc:
        return False, f"reports/factor_lab.csv will not read: {type(exc).__name__}"
    if "App four-signal mix" not in saved.index:
        return False, "reports/factor_lab.csv has no row named 'App four-signal mix'"
    want = float(saved.loc["App four-signal mix", "spread"])
    if abs(summary["compounded_exact"] - want) > TOLERANCE:
        return False, (f"this engine says {summary['compounded_exact']:+.4f}, the saved CSV "
                       f"says {want:+.4f} (allowed gap {TOLERANCE})")
    want_years = int(float(saved.loc["App four-signal mix", "years"]))
    want_beat = int(float(saved.loc["App four-signal mix", "beat"]))
    if summary["years"] != want_years or summary["beat"] != want_beat:
        return False, (f"this engine held {summary['years']} years and beat {summary['beat']}, "
                       f"the saved CSV says {want_years} years and {want_beat} beaten")
    return True, (f"frozen mix {summary['compounded_exact']:+.4f} points, {summary['beat']}/"
                  f"{summary['years']} years, equals the saved {want:+.4f}, "
                  f"{want_beat}/{want_years} within {TOLERANCE}")


def selftest() -> int:
    """Prove the small pieces of maths on their own.

    Known critical values of Student's t, the cost arithmetic, the direction of
    a lower-is-better signal, and the rank scale. No saved file is read, so a
    broken panel cannot hide a broken formula.
    """
    checks = []

    def near(name, got, want, tol=2e-3):
        checks.append((name, abs(got - want) <= tol, f"{got:.4f} vs {want}"))

    near("t p, df 15, 0.05 tail", t_p_one_sided(1.7531, 15), 0.05)
    near("t p, df 15, 0.025 tail", t_p_one_sided(2.1314, 15), 0.025)
    near("t p, df 15, 0.005 tail", t_p_one_sided(2.9467, 15), 0.005)
    near("t p, df 10, 0.05 tail", t_p_one_sided(1.8125, 10), 0.05)
    near("t p, zero", t_p_one_sided(0.0, 15), 0.5)
    near("t p, negative mirrors", t_p_one_sided(-1.5, 10),
         1.0 - t_p_one_sided(1.5, 10), 1e-12)

    toy = pd.DataFrame({"year": [2020] * 4, "ticker": list("ABCD"), "accruals": [0.1, -0.1, 0.0, 0.05]})
    s = score(toy, [("accruals", 1.0, False)])
    checks.append(("low accruals ranks first", s.idxmax() == 1, f"best row {s.idxmax()}"))
    checks.append(("score stays 0-1", 0.0 <= s.min() and s.max() <= 1.0,
                   f"{s.min():.2f} to {s.max():.2f}"))

    # Ten rows, so the eight-name floor lets the year run.
    one = pd.DataFrame({"year": [2020] * 10, "ticker": list("ABCDEFGHIJ"),
                        "fwd": [0.10, 0.08, 0.06, 0.04, 0.02, 0.00, -0.02, -0.04, -0.06, -0.08],
                        "bm": [3.0, 2.5, 2.2, 2.0, 1.8, 1.6, 1.4, 1.2, 1.0, 0.8]})
    rows, _ = yearly(one.assign(_s=None), score(one, [("book/market", 1.0, True)]), 1.0, 10.0,
                     min_holdings=2)
    checks.append(("full build costs 20 bp", bool(rows) and abs(rows[0]["cost_pts"] - 0.20) < 1e-9,
                   rows[0]["cost_pts"] if rows else "no row"))
    checks.append(("net equals basket minus cost",
                   bool(rows) and abs(rows[0]["net_pct"] - (rows[0]["basket_pct"] - 0.20)) < 1e-9,
                   "ok" if rows else "no row"))

    checks.append(("check tolerance is tight", TOLERANCE <= 0.05, f"{TOLERANCE}"))
    bad = [name for name, ok, _ in checks if not ok]
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    print(f"selftest: {len(checks) - len(bad)}/{len(checks)} pass")
    return 0 if not bad else 1


def main() -> None:
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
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
              f"p {s['p']:.3f} normal one side ({s['p_t']:.3f} exact t, "
              f"{s['p_two_sided']:.3f} two sides), "
              f"{got['data']['rows']} rows, {got['data']['names']} names, "
              f"rank {got['data']['rank']}")


if __name__ == "__main__":
    import sys as _sys
    # --help used to run the full backtest, which takes minutes.
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
