#!/usr/bin/env python3
"""Is the frozen four-signal mix anything more than value and quality?

The mix is book/market + gross profit/assets + accruals + Ohlson O, read from
tools/signals.py. This tool builds its yearly returns and regresses them on the Fama/French
five factors plus momentum, over the same July-to-June windows. The intercept
is the alpha: the part the factors do not explain. With twelve to sixteen
years the error bars are wide, so read the sign and the size, not the third
decimal.

Usage:
    python3 tools/factor_check.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from signals import FROZEN_MIX, SIGNALS as SIGNAL_TABLE

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
PANEL = ROOT / "data" / "panel.csv"
FACTORS = ROOT / "data" / "factors.csv"
REPORT = ROOT / "reports" / "factor_check.md"
CLIP = {"bm": (-0.5, 5.0), "ey": (-50, 50), "gpa": (-1, 2), "accruals": (-1, 1),
        "sy": (-20, 20)}
# Column name -> is a bigger number better, from the frozen mix. It used
# Piotroski here while the frozen mix uses gross profit/assets, so the alpha in
# this report belonged to a different method than the one on the record page.
SIGNALS = {SIGNAL_TABLE[name][0]: SIGNAL_TABLE[name][1] for name in FROZEN_MIX}
FACTOR_COLS = ["mkt_rf", "smb", "hml", "rmw", "cma", "umd"]


def load_prices(ticker: str):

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
        parts.append(r if higher else 1.0 - r)
    total = sum(parts)
    return total.where(pd.concat(parts, axis=1).notna().all(axis=1)) / len(parts)


def strategy_years() -> pd.Series:
    d = pd.read_csv(PANEL).dropna(subset=["fwd"]).copy()
    for col, (lo, hi) in CLIP.items():
        if col in d.columns:
            d[col] = d[col].clip(lo, hi)
    d["score"] = score(d)
    prices, per_year = {}, {}
    for y in sorted(y for y in d["year"].unique() if 2010 <= y <= 2024):
        g = d[d["year"] == y].dropna(subset=["score"])
        if len(g) < 8:
            continue
        for _, stock in g.nlargest(max(2, int(len(g) * 0.2)), "score").iterrows():
            t = stock["ticker"]
            if t not in prices:
                prices[t] = load_prices(t)
            px = prices[t]
            if px is None:
                continue
            start = px.loc[px.index >= pd.Timestamp(year=y, month=7, day=1)]
            if start.empty:
                continue
            entry, end = start.index[0], pd.Timestamp(year=y + 1, month=6, day=30)
            window = px.loc[entry:end]
            if window.empty:
                continue
            per_year.setdefault(y, []).append(float(window.iloc[-1]) / float(window.iloc[0]) - 1)
    return pd.Series({y: np.mean(v) for y, v in per_year.items()}).sort_index()


def ols(y: np.ndarray, x: np.ndarray):
    x = np.column_stack([np.ones(len(y)), x])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    dof = len(y) - x.shape[1]
    sigma2 = float(resid @ resid) / dof
    cov = sigma2 * np.linalg.inv(x.T @ x)
    t = beta / np.sqrt(np.diag(cov))
    r2 = 1 - float(resid @ resid) / float(((y - y.mean()) ** 2).sum())
    return beta, t, r2


def main() -> None:
    strat = strategy_years()
    f = pd.read_csv(FACTORS)
    f["year"] = f["yyyymm"] // 100
    f["month"] = f["yyyymm"] % 100
    windows, risk_free = {}, {}
    for y in strat.index:
        m = f[((f.year == y) & (f.month >= 7)) | ((f.year == y + 1) & (f.month <= 6))]
        windows[y] = m[FACTOR_COLS].sum() / 100.0
        risk_free[y] = m["rf"].sum() / 100.0
    df = pd.DataFrame(windows).T.join(strat.rename("strat"), how="inner").dropna()
    # The factors are excess returns, so the strategy must be excess too. Leaving
    # the T-bill rate inside the intercept inflated alpha by about 1.4 points a year.
    df["excess"] = df["strat"] - pd.Series(risk_free).reindex(df.index)
    beta, t, r2 = ols(df["excess"].values, df[FACTOR_COLS].values)
    panel = pd.read_csv(PANEL).dropna(subset=["fwd"])
    lines = ["# Factor check",
             f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Generated by "
             "tools/factor_check.py; do not edit by hand.", "",
             f"The method is the frozen four-signal mix: book/market, gross profit/assets, "
             f"accruals, Ohlson O. Panel: {len(panel):,} company-years, "
             f"{panel['ticker'].nunique()} names, 2010-2025.",
             f"Years: {len(df)} ({df.index.min()}-{df.index.max()}). "
             f"The factor file ends in {df.index.max()}, one year before the panel. "
             f"Strategy {df['strat'].mean() * 100:+.1f}% a year, market excess "
             f"{df['mkt_rf'].mean() * 100:+.1f}%.", "",
             "| Term | Alpha or beta | t |", "|---|---|---|"]
    # Alpha is a return in percent a year. A factor row is a beta: 1.18 means the
    # strategy moves 18% more than that factor. Printing a beta as "+118.3%"
    # read like a return.
    names = ["alpha"] + FACTOR_COLS
    for i, (n, b, ti) in enumerate(zip(names, beta, t)):
        cell = f"{b * 100:+.1f}% a year" if i == 0 else f"{b:+.2f}"
        lines.append(f"| {n} | {cell} | {ti:+.2f} |")
    lines += ["", f"R squared: {r2:.2f}.", "",
              "Alpha is what the value, quality, size, investment and momentum factors "
              "do not explain. A t below about 2 is inside the noise.", "",
              "Factor rows are betas, not returns: 1.00 means the strategy moves with "
              "that factor, 0.00 means it does not."]
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
