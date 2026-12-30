#!/usr/bin/env python3
"""Forward paper record for each investor screen in tools/investor_methods.py.

Every saved scan records the top 5 names that each screen ranks highest, in the
screen's own order. Later this script reads the saved price files and measures
those picks at 3, 6 and 12 months against the equal-weight average of every name
scored that same day. A method with fewer than 10 finished picks is shown as too
few, not as a number. The pick order is the screen's ranking, not a promise: a
screen with no passing name still records the names it places first, and the
`Pass` flag shows which passed every rule.

Usage:
    python3 tools/investor_forward.py --record
    python3 tools/investor_forward.py --score
    python3 tools/investor_forward.py --record --score
    python3 tools/investor_forward.py --check
Writes data/investor_forward.csv and reports/investor_forward.md.
"""
from __future__ import annotations

import argparse
import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "tools"))
import investor_methods as im  # noqa: E402
import score_alerts as sa  # noqa: E402

SCANS = ROOT / "cache" / "scans"
FORWARD = ROOT / "data" / "investor_forward.csv"
REPORT = ROOT / "reports" / "investor_forward.md"
COLUMNS = ["Date", "Method", "Rank", "Ticker", "Price", "Pass"]
TOP_N = 5
HORIZONS = (3, 6, 12)
MIN_PICKS = 10


def newest_scan() -> tuple[pd.DataFrame | None, str, str]:
    """The newest saved scan file: its frame, its date and its file name."""
    if not SCANS.exists():
        return None, "", ""
    files = sorted(SCANS.glob("*.csv.gz"), key=lambda p: p.name)
    if not files:
        return None, "", ""
    path = files[-1]
    df = pd.read_csv(path, compression="gzip", keep_default_na=False, na_values=[""])
    date = path.name[:10]
    if "Date" in df.columns:
        vals = [str(v).strip()[:10] for v in df["Date"]
                if str(v).strip() and str(v).strip().lower() != "nan"]
        if vals:
            date = vals[0]
    return df, date, path.name


def picks_for(df: pd.DataFrame, date: str) -> pd.DataFrame:
    """Top 5 names a screen ranks highest, in the screen's own table order."""
    rows = []
    for m in im.METHODS:
        func = im.EVALUATORS.get(m.get("func") or "")
        if func is None:
            continue
        try:
            t = func(df)
        except Exception:
            continue
        if t is None or t.empty or "Ticker" not in t.columns:
            continue
        if "Scored" in t.columns:
            t = t[t["Scored"].astype(bool)]
        for rank, (_, r) in enumerate(t.head(TOP_N).iterrows(), start=1):
            price = pd.to_numeric(pd.Series([r.get("Price")]), errors="coerce").iloc[0]
            rows.append({"Date": date, "Method": m["name"], "Rank": rank,
                         "Ticker": str(r["Ticker"]).upper(),
                         "Price": round(float(price), 2) if np.isfinite(price) else np.nan,
                         "Pass": bool(r.get("Pass", False))})
    return pd.DataFrame(rows, columns=COLUMNS)


def _drop_recorded(new: pd.DataFrame, old: pd.DataFrame) -> pd.DataFrame:
    """Keep only screens not yet recorded for that date, so one date has 5 picks a screen."""
    if new.empty:
        return new
    have = set(zip(old["Date"].astype(str), old["Method"].astype(str)))
    return new[[k not in have for k in zip(new["Date"], new["Method"])]]


def record(df: pd.DataFrame | None = None, date: str = "") -> dict:
    """Add the picks of the newest saved scan to data/investor_forward.csv."""
    if df is None:
        df, date, name = newest_scan()
    else:
        name = f"given scan {date}"
    got = {"date": date, "scan": name, "added": 0, "methods": 0, "total": 0, "written": False}
    if df is None or df.empty or not date:
        return got
    if not _has_sec_data(df):
        print(f"investor_forward: skipped {name or date}: the scan has no SEC filing data")
        return got
    new = picks_for(df, date)
    if new.empty:
        return got
    old = pd.DataFrame(columns=COLUMNS)
    if FORWARD.exists():
        try:
            old = pd.read_csv(FORWARD, dtype={"Date": str, "Method": str, "Ticker": str},
                              keep_default_na=False, na_values=[""])
        except (OSError, ValueError):
            old = pd.DataFrame(columns=COLUMNS)
    for c in COLUMNS:
        if c not in old.columns:
            old[c] = np.nan
    new = _drop_recorded(new, old)
    if new.empty:
        return got
    out = pd.concat([old[COLUMNS], new[COLUMNS]], ignore_index=True)
    out = out.sort_values(["Date", "Method", "Rank"], kind="stable").reset_index(drop=True)
    FORWARD.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(FORWARD, index=False, columns=COLUMNS)
    got.update({"added": int(len(new)), "methods": int(new["Method"].nunique()),
                "total": int(len(out)), "written": True})
    return got


def _has_sec_data(df: pd.DataFrame) -> bool:
    """True when the scan holds SEC filing links for at least half its names."""
    if df is None or df.empty:
        return False
    key = "CIK" if "CIK" in df.columns else ("Latest Filing Date" if "Latest Filing Date" in df.columns else "")
    if not key:
        return False
    raw = df[key]
    col = raw.astype(str).str.strip().str.lower()
    ok = raw.notna() & ~col.isin(["", "nan", "none", "<na>"])
    return float(ok.mean()) >= 0.5


def _incomplete_dates(dates: list[str]) -> list[str]:
    """Dates whose saved scan has no SEC filing data, so its picks are not fair to all screens."""
    bad: list[str] = []
    for date in dates:
        files = sorted(SCANS.glob(f"{date}*.csv.gz"))
        if not files:
            continue
        try:
            frame = pd.read_csv(files[-1], compression="gzip", low_memory=False,
                                keep_default_na=False, na_values=[""])
        except (OSError, ValueError):
            continue
        if not _has_sec_data(frame):
            bad.append(date)
    return bad


def _universe(date: str) -> set[str]:
    """Every ticker in the saved scan file(s) of that date."""
    names: set[str] = set()
    if not SCANS.exists():
        return names
    for path in sorted(SCANS.glob(f"{date}*.csv.gz")):
        try:
            d = pd.read_csv(path, compression="gzip",
                            keep_default_na=False, na_values=[""])
        except (OSError, ValueError):
            continue
        if "Ticker" in d.columns:
            names.update(str(t).strip().upper() for t in d["Ticker"] if str(t).strip())
    return names


def spreads(forward: pd.DataFrame, series_of, universe_returns: dict) -> pd.DataFrame:
    """One row a pick with its own return and the spread at each horizon.

    `series_of(ticker)` returns a price Series or None. `universe_returns` maps
    {date: {months: return}}. A spread needs both returns, so a missing price or
    an unfinished horizon leaves NaN, never zero.
    """
    rows = []
    for _, r in forward.iterrows():
        s = series_of(str(r["Ticker"]).upper())
        day = pd.Timestamp(r["Date"])
        row = {"Date": str(r["Date"]), "Method": r["Method"], "Ticker": r["Ticker"]}
        for h in HORIZONS:
            own = sa.forward_return(s, day, h) if s is not None else np.nan
            uni = universe_returns.get(str(r["Date"]), {}).get(h, np.nan)
            row[f"own_{h}"] = own
            row[f"spread_{h}"] = (own - uni) if (np.isfinite(own) and np.isfinite(uni)) else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def _universe_returns(dates: list[str], series_of) -> dict:
    out: dict[str, dict] = {}
    for date in dates:
        names = _universe(date)
        per_h = {}
        for h in HORIZONS:
            rets = []
            for t in names:
                s = series_of(t)
                if s is None:
                    continue
                v = sa.forward_return(s, pd.Timestamp(date), h)
                if np.isfinite(v):
                    rets.append(v)
            per_h[h] = float(np.mean(rets)) if rets else np.nan
        out[date] = per_h
    return out


def summarise(scored: pd.DataFrame) -> pd.DataFrame:
    """One row a method: picks recorded, finished picks and mean spread a horizon."""
    rows = []
    methods = scored["Method"].drop_duplicates().tolist()
    for method in methods:
        part = scored[scored["Method"] == method]
        row = {"Method": method, "Picks": int(len(part))}
        for h in HORIZONS:
            col = part[f"spread_{h}"].dropna()
            row[f"n{h}"] = int(col.size)
            row[f"mean{h}"] = float(col.mean()) if col.size >= MIN_PICKS else np.nan
        rows.append(row)
    return pd.DataFrame(rows)


def write_report(forward: pd.DataFrame | None, scored: pd.DataFrame | None,
                 summary: pd.DataFrame | None, skipped_dates: list[str] | None = None) -> Path:
    lines = ["# Investor methods: forward paper record", "",
             "Each saved scan adds the top 5 names that each screen ranks highest, in the "
             "screen's own order. Spread is the equal-weight average of the picks' returns "
             "minus the equal-weight average of every name in the same day's saved scan, in "
             "percentage points. A horizon needs price files for both the pick and the scan.",
             ""]
    if forward is None or forward.empty:
        lines += ["No picks recorded yet. The next saved scan adds them.", ""]
    else:
        n_days = forward["Date"].nunique()
        n_methods = forward["Method"].nunique()
        lines += [f"Pick rows recorded: **{len(forward):,}** from **{n_days}** scan day(s), "
                  f"**{n_methods}** method(s).", ""]
        if skipped_dates:
            lines += ["Skipped picks from " + str(len(skipped_dates)) + " scan day(s) with no "
                      "SEC filing data (not fair to every screen): " + ", ".join(skipped_dates) + ".", ""]
        lines += ["## By method", "",
                  f"A mean spread is shown only after **{MIN_PICKS}** finished picks at that "
                  "horizon; before that the cell says too few.", "",
                  "| Method | Picks | Finished 3m | Mean spread 3m | Finished 6m | "
                  "Mean spread 6m | Finished 12m | Mean spread 12m |",
                  "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
        for _, r in (summary if summary is not None else pd.DataFrame()).iterrows():
            cells = [f"**{r['Method']}**", f"{int(r['Picks'])}"]
            for h in HORIZONS:
                cells.append(f"{int(r[f'n{h}'])}")
                mean = r[f"mean{h}"]
                cells.append(f"{mean:+.1f} pts" if pd.notna(mean) else "too few")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
        fin = {h: int(scored[f"spread_{h}"].notna().sum()) if scored is not None else 0
               for h in HORIZONS}
        lines += ["## All methods together", "",
                  "Finished pick spreads: "
                  + ", ".join(f"{fin[h]} at {h} months" for h in HORIZONS) + ".",
                  ""]
        for h in HORIZONS:
            col = scored[f"spread_{h}"].dropna() if scored is not None else pd.Series(dtype=float)
            if col.size >= MIN_PICKS:
                lines.append(f"- **{h} months:** mean {col.mean():+.1f} pts, median "
                             f"{np.median(col):+.1f} pts, {col.gt(0).mean() * 100:.0f}% of "
                             f"{col.size} picks beat the same-day scan.")
            else:
                lines.append(f"- **{h} months:** {col.size} finished picks, too few for a number "
                             f"(needs {MIN_PICKS}).")
        lines += ["", "A price file that stops early gives no return, so a delisted pick is "
                  "counted only while its file reaches the horizon. This record is a paper "
                  "exercise and is not part of the 16-test score.", ""]
        latest = forward.sort_values(["Date", "Method", "Rank"], ascending=[False, True, True])
        latest_date = latest["Date"].iloc[0]
        lines += [f"## Latest picks ({latest_date})", "",
                  "| Method | Rank | Ticker | Price | Pass |", "| --- | ---: | --- | ---: | --- |"]
        for _, r in latest[latest["Date"] == latest_date].iterrows():
            price = f"${r['Price']:,.2f}" if pd.notna(r.get("Price")) else "N/A"
            passed = "yes" if bool(r.get("Pass")) else "no"
            lines.append(f"| {r['Method']} | {int(r['Rank'])} | {r['Ticker']} | {price} | {passed} |")
        lines.append("")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    return REPORT


def score() -> dict:
    """Read the recorded picks and the price files, then write the report."""
    if not FORWARD.exists():
        write_report(None, None, None)
        return {"picks": 0, "finished": {h: 0 for h in HORIZONS}}
    forward = pd.read_csv(FORWARD, dtype={"Date": str, "Method": str, "Ticker": str},
                          keep_default_na=False, na_values=[""])
    if forward.empty:
        write_report(None, None, None)
        return {"picks": 0, "finished": {h: 0 for h in HORIZONS}}
    cache: dict[str, pd.Series | None] = {}

    def series_of(t: str):
        if t not in cache:
            cache[t] = sa.price_series(t)
        return cache[t]

    dates = sorted(forward["Date"].astype(str).unique())
    skipped_dates = _incomplete_dates(dates)
    if skipped_dates:
        forward = forward[~forward["Date"].astype(str).isin(skipped_dates)].copy()
        dates = [d for d in dates if d not in skipped_dates]
    if forward.empty:
        write_report(None, None, None, skipped_dates=skipped_dates)
        return {"picks": 0, "finished": {h: 0 for h in HORIZONS}}
    universe = _universe_returns(dates, series_of)
    scored = spreads(forward, series_of, universe)
    summary = summarise(scored)
    write_report(forward, scored, summary, skipped_dates=skipped_dates)
    fin = {h: int(scored[f"spread_{h}"].notna().sum()) for h in HORIZONS}
    return {"picks": int(len(forward)), "finished": fin}


def _check() -> int:
    # Pick order: the screen's own table order, with the Pass flag kept.
    table = pd.DataFrame({"Ticker": ["A", "B", "C", "D", "E", "F"],
                          "Pass": [True, True, False, False, False, False],
                          "Price": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]})
    assert table.head(TOP_N)["Ticker"].tolist() == ["A", "B", "C", "D", "E"]
    # Spread math with hand-worked prices: 100 -> 110 is +10%, universe +5% = +5 pts.
    s = pd.Series([100.0, 110.0],
                  index=pd.to_datetime(["2025-01-02", "2025-04-02"]))
    fwd = pd.DataFrame({"Date": ["2025-01-02"], "Method": ["M"], "Rank": [1],
                        "Ticker": ["X"], "Price": [100.0], "Pass": [True]})
    uni = {"2025-01-02": {3: 0.05, 6: np.nan, 12: np.nan}}
    got = spreads(fwd, lambda t: s, uni)
    assert abs(got.at[0, "own_3"] - 0.10) < 1e-9
    assert abs(got.at[0, "spread_3"] - 0.05) < 1e-9
    assert not np.isfinite(got.at[0, "spread_12"])
    # A missing price gives no spread, never zero.
    got2 = spreads(fwd, lambda t: None, uni)
    assert got2["spread_3"].isna().all()
    # A date and screen already recorded is skipped, so a second run cannot add
    # extra picks to an old screen.
    old = pd.DataFrame({"Date": ["2025-01-02"], "Method": ["M"], "Ticker": ["X"]})
    new = pd.DataFrame({"Date": ["2025-01-02", "2025-01-02"],
                        "Method": ["M", "N"], "Ticker": ["Y", "Z"]})
    assert _drop_recorded(new, old)["Method"].tolist() == ["N"]
    # Fewer than MIN_PICKS finished picks: no mean, count still shown.
    s3 = pd.DataFrame({"Method": ["M"] * 3, "spread_3": [0.01, 0.02, 0.03],
                       "spread_6": [np.nan] * 3, "spread_12": [np.nan] * 3})
    one = summarise(s3)
    assert int(one.at[0, "n3"]) == 3 and pd.isna(one.at[0, "mean3"])
    s10 = pd.DataFrame({"Method": ["M"] * MIN_PICKS, "spread_3": [0.01] * MIN_PICKS,
                        "spread_6": [np.nan] * MIN_PICKS, "spread_12": [np.nan] * MIN_PICKS})
    assert abs(summarise(s10).at[0, "mean3"] - 0.01) < 1e-12
    # The live scan path: every numeric screen gets at most 5 picks, and a
    # screen that can score names on this scan must appear in the picks. A scan
    # with missing SEC columns leaves its SEC-only screens unscored, which is a
    # data gap for that scan, not a failed screen.
    df, date, _name = newest_scan()
    if df is not None and date:
        picks = picks_for(df, date)
        if not picks.empty:
            assert picks.groupby("Method").size().max() <= TOP_N
        for m in im.METHODS:
            func = im.EVALUATORS.get(m.get("func") or "")
            if func is None:
                continue
            t = func(df)
            scored = (int(t["Scored"].astype(bool).sum())
                      if t is not None and not t.empty and "Scored" in t.columns else 0)
            n_picked = int((picks["Method"] == m["name"]).sum()) if not picks.empty else 0
            assert n_picked <= TOP_N
            if scored > 0:
                assert n_picked > 0, f"a scored screen has no picks: {m['name']}"
    print("investor_forward: PASS (spread math, too-few rule, dedupe key, pick cap, all screens)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true", help="save the newest scan's picks")
    ap.add_argument("--score", action="store_true", help="score the picks and write the report")
    ap.add_argument("--check", action="store_true", help="self-test, no files written")
    args = ap.parse_args()
    if args.check:
        return _check()
    if not (args.record or args.score):
        ap.print_help()
        return 0
    if args.record:
        got = record()
        if got["written"]:
            print(f"investor_forward: added {got['added']} picks from {got['scan']} "
                  f"({got['methods']} methods, {got['total']} rows in the file)")
        else:
            print(f"investor_forward: no new picks from {got['scan'] or 'no saved scan'}")
    if args.score or args.record:
        res = score()
        print(f"investor_forward: {res['picks']} pick rows, finished spreads "
              + ", ".join(f"{h}m={res['finished'][h]}" for h in HORIZONS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
