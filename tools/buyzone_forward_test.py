#!/usr/bin/env python3
"""Dated forward test for the frozen four-signal mix plus 12% off-high rule.

Research record only. It does not change the frozen score, weights, ranks,
bucket, buy-zone rule, alerts, reports/decisions.md or the app.

Rule, fixed on 2026-12-29 before any forward result exists:
  Universe  S&P 500 members active on the decision date (sp500_membership.csv)
            that are in data/whole_market_scan.csv.gz as a Corporation.
  Score     the frozen four-signal mix (book/market, gross profit/assets,
            accruals, Ohlson O; equal weight) from tools/custom_backtest.py.
            Each input is ranked inside the universe; missing any input gives
            no score. Top quintile = frozen score rank percentile >= 0.80.
  Dip       Price <= 0.88 * 52W High (at least 12% below the 52-week high).
  Picks     top quintile AND dip, equal weight.

Usage:
    python3 tools/buyzone_forward_test.py --record --date 2026-12-29
    python3 tools/buyzone_forward_test.py --score
    python3 tools/buyzone_forward_test.py --record --score --date ...
    python3 tools/buyzone_forward_test.py --check
Writes data/buyzone_forward_cohorts.csv, data/buyzone_forward_log.csv,
data/buyzone_forward_benchmarks.csv and
reports/buyzone_research/buyzone_forward_test.md.
"""
from __future__ import annotations

import argparse
import datetime
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
import custom_backtest as cb  # noqa: E402
import score_alerts as sa  # noqa: E402

SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
MEMBERSHIP = ROOT / "sp500_membership.csv"
COHORTS = ROOT / "data" / "buyzone_forward_cohorts.csv"
LOG = ROOT / "data" / "buyzone_forward_log.csv"
BENCH = ROOT / "data" / "buyzone_forward_benchmarks.csv"
REPORT = ROOT / "reports" / "buyzone_research" / "buyzone_forward_test.md"

HORIZONS = (3, 6, 12)
MIN_COHORTS = 6
MIN_PICKS = 5
WORST_BAR = -15.0
OFF_HIGH = 0.12
TOP_Q = 0.80
SET_TOP = "frozen_top"
SET_UNIV = "sp500_scored"

COHORT_COLS = ["Date", "Members", "InScan", "Scored", "TopQuintile", "Picks"]
LOG_COLS = ["Date", "Rank", "Ticker", "Company", "Sector", "CapTier",
            "Price", "High52", "OffHigh", "FrozenScore", "Status"]
BENCH_COLS = ["Date", "Set", "Ticker", "Price", "High52", "OffHigh", "FrozenScore"]


def norm_ticker(s: pd.Series) -> pd.Series:
    return (s.astype(str).str.upper().str.strip()
            .str.replace(".", "-", regex=False))


def active_members(frame: pd.DataFrame, date: str) -> set[str]:
    """Tickers whose membership spell covers the date."""
    m = frame.copy()
    m["ticker"] = norm_ticker(m["ticker"])
    for c in ("start_date", "end_date"):
        m[c] = m[c].astype(str).str[:10]
    ok = (m["start_date"] <= date) & (m["end_date"] >= date)
    return set(m.loc[ok, "ticker"])


def _row_dicts(d: pd.DataFrame, date: str, rank: bool = False) -> pd.DataFrame:
    rows = []
    for _, r in d.iterrows():
        rows.append({
            "Date": date,
            "Ticker": str(r.get("Ticker", "")),
            "Company": r.get("Company", ""),
            "Sector": r.get("Sector", ""),
            "CapTier": r.get("Cap Tier", ""),
            "Price": float(r["Price"]) if pd.notna(r.get("Price", np.nan)) else np.nan,
            "High52": float(r["52W High"]) if pd.notna(r.get("52W High", np.nan)) else np.nan,
            "OffHigh": float(r["OffHigh"]) if pd.notna(r.get("OffHigh", np.nan)) else np.nan,
            "FrozenScore": float(r["FrozenScore"]) if pd.notna(r.get("FrozenScore", np.nan)) else np.nan,
            "Status": r.get("Status", ""),
        })
    out = pd.DataFrame(rows)
    if rank and not out.empty:
        out.insert(1, "Rank", range(1, len(out) + 1))
    return out


def make_cohort(scan: pd.DataFrame, membership: pd.DataFrame,
                date: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Picks, benchmark members and counts for one decision date."""
    members = active_members(membership, date)
    d = scan.copy()
    d["Ticker"] = d["Ticker"].astype(str).str.upper().str.strip()
    d["_key"] = norm_ticker(d["Ticker"])
    ent = (d["Entity Type"].astype(str) if "Entity Type" in d.columns
           else pd.Series("Corporation", index=d.index))
    d = d[d["_key"].isin(members) & (ent == "Corporation")].copy()
    for c in ("P/B", "GP/Assets %", "Accruals %", "Ohlson O", "Price", "52W High"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    score, used, missing = cb.score_today(d, cb.FROZEN)
    d["FrozenScore"] = score
    d["FrozenPct"] = d["FrozenScore"].rank(pct=True) if len(d) else pd.Series(dtype=float)
    good_px = (d["Price"] > 0) & (d["52W High"] > 0)
    ratio = d["Price"].where(good_px) / d["52W High"].where(good_px)
    d["OffHigh"] = 1.0 - ratio
    d["Scored"] = d["FrozenScore"].notna()
    d["Top"] = d["Scored"] & (d["FrozenPct"] >= TOP_Q)
    d["Pick"] = d["Top"] & d["OffHigh"].notna() & (d["OffHigh"] >= OFF_HIGH)
    info = {"Date": date, "Members": len(members), "InScan": len(d),
            "Scored": int(d["Scored"].sum()),
            "TopQuintile": int(d["Top"].sum()),
            "Picks": int(d["Pick"].sum())}
    order = ["FrozenScore", "Ticker"]
    picks = d[d["Pick"]].sort_values(order, ascending=[False, True])
    picks_out = _row_dicts(picks, date, rank=True)
    picks_out = (picks_out.reindex(columns=LOG_COLS) if not picks_out.empty
                 else pd.DataFrame(columns=LOG_COLS))
    top_rows = _row_dicts(d[d["Top"]].sort_values(order, ascending=[False, True]), date)
    univ_rows = _row_dicts(d[d["Scored"]].sort_values(order, ascending=[False, True]), date)
    top_rows["Set"] = SET_TOP
    univ_rows["Set"] = SET_UNIV
    bench_out = (pd.concat([top_rows, univ_rows], ignore_index=True)
                 .reindex(columns=BENCH_COLS))
    return picks_out, bench_out, info


def _read(path: Path, cols: list[str]) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=cols)
    try:
        out = pd.read_csv(path, dtype={"Date": str, "Ticker": str, "Set": str},
                          keep_default_na=False, na_values=[""])
        return out
    except (OSError, ValueError):
        return pd.DataFrame(columns=cols)


def _write(path: Path, frame: pd.DataFrame, cols: list[str], order: list[str]) -> None:
    out = frame.copy()
    for c in cols:
        if c not in out.columns:
            out[c] = np.nan
    text_cols = {"Date", "Ticker", "Company", "Sector", "CapTier", "Status", "Set"}
    for c in cols:
        if c not in text_cols:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    out = out[cols]
    if not out.empty:
        out = out.sort_values(order, kind="stable").reset_index(drop=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, float_format="%.6g")


def record(date: str = "") -> dict:
    """Add one dated cohort from the current saved scan. One cohort per date."""
    date = date or datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise SystemExit(f"buyzone_forward_test: bad date (want YYYY-MM-DD): {date}")
    old_coh = _read(COHORTS, COHORT_COLS)
    if not old_coh.empty and date in set(old_coh["Date"].astype(str)):
        return {"date": date, "written": False, "reason": "already recorded",
                "picks": 0}
    if not old_coh.empty and date < old_coh["Date"].astype(str).max():
        return {"date": date, "written": False,
                "reason": f"older than the latest recorded date {old_coh['Date'].max()}",
                "picks": 0}
    scan = pd.read_csv(SCAN, low_memory=False, keep_default_na=False, na_values=[""])
    memb = pd.read_csv(MEMBERSHIP, dtype=str)
    picks, bench, info = make_cohort(scan, memb, date)
    old_log = _read(LOG, LOG_COLS)
    old_bench = _read(BENCH, BENCH_COLS)
    coh = pd.concat([old_coh, pd.DataFrame([info], columns=COHORT_COLS)],
                    ignore_index=True)
    log = pd.concat([old_log, picks], ignore_index=True)
    bench_all = pd.concat([old_bench, bench], ignore_index=True)
    _write(COHORTS, coh, COHORT_COLS, ["Date"])
    _write(LOG, log, LOG_COLS, ["Date", "Rank"])
    _write(BENCH, bench_all, BENCH_COLS, ["Date", "Set", "Ticker"])
    return {"date": date, "written": True, **info}


def verdict(rows: list[dict]) -> tuple[str, str]:
    """Pre-registered 12-month verdict from finished and unfinished cohort rows."""
    fin = [r for r in rows if r["finished"]]
    if len(fin) < MIN_COHORTS:
        return ("too early",
                f"{len(fin)} of {MIN_COHORTS} needed finished 12-month cohorts. "
                "No verdict yet.")
    ex = [float(r["excess_pts"]) for r in fin]
    half = len(fin) // 2
    first = float(np.mean(ex[:half]))
    second = float(np.mean(ex[half:]))
    worst = float(np.min(ex))
    mean_ex = float(np.mean(ex))
    beat_n = sum(int(r["beat_n"]) for r in fin)
    pick_n = sum(int(r["n_picks"]) for r in fin)
    beat_share = beat_n / pick_n if pick_n else float("nan")
    checks = [
        ("mean 12-month excess is positive", mean_ex > 0),
        ("first half of finished cohorts is positive", first > 0),
        ("second half of finished cohorts is positive", second > 0),
        (f"worst cohort is no worse than {WORST_BAR:.0f} points", worst >= WORST_BAR),
        ("at least half of the picks beat the universe",
         bool(np.isfinite(beat_share) and beat_share >= 0.5)),
        ("every finished cohort has at least 5 priced picks",
         all(int(r["n_picks"]) >= MIN_PICKS for r in fin)),
    ]
    detail = (f"Mean excess {mean_ex:+.1f} pts; first half {first:+.1f}; second half "
              f"{second:+.1f}; worst cohort {worst:+.1f}; "
              f"{beat_share * 100:.0f}% of picks beat the universe; "
              f"{len(fin)} finished cohorts.")
    if all(v for _, v in checks):
        return "promising", detail
    failed = [k for k, v in checks if not v]
    return "failed", detail + " Failed: " + "; ".join(failed) + "."


def _score_close(cache: dict, ticker: str, date: str):
    """(close, close date) that forward_return uses as the start price."""
    t = str(ticker).upper()
    if t not in cache:
        cache[t] = sa.price_series(t)
    s = cache[t]
    if s is None:
        return None, None
    px, day = sa.price_at(s, pd.Timestamp(date))
    if day is None or not np.isfinite(px):
        return None, None
    return float(px), day


def _series_returns(tickers: list[str], date: str, h: int,
                    cache: dict) -> list[float]:
    vals: list[float] = []
    day = pd.Timestamp(date)
    for ticker in tickers:
        t = str(ticker).upper()
        if t not in cache:
            cache[t] = sa.price_series(t)
        s = cache[t]
        if s is None:
            continue
        r = sa.forward_return(s, day, h)
        if np.isfinite(r):
            vals.append(float(r))
    return vals


def score() -> dict:
    """Score every recorded cohort and write the report."""
    today = pd.Timestamp(datetime.date.today())
    coh = _read(COHORTS, COHORT_COLS)
    log = _read(LOG, LOG_COLS)
    bench = _read(BENCH, BENCH_COLS)
    cache: dict = {}
    stats: list[dict] = []
    dates = (sorted(coh["Date"].astype(str).unique())
             if not coh.empty else [])
    for date in dates:
        day = pd.Timestamp(date)
        pick_names = (log.loc[log["Date"].astype(str) == date, "Ticker"]
                      .astype(str).tolist()) if not log.empty else []
        for h in HORIZONS:
            target = day + pd.DateOffset(months=h)
            u_names = (bench.loc[(bench["Date"].astype(str) == date)
                                 & (bench["Set"].astype(str) == SET_UNIV), "Ticker"]
                       .astype(str).tolist()) if not bench.empty else []
            t_names = (bench.loc[(bench["Date"].astype(str) == date)
                                 & (bench["Set"].astype(str) == SET_TOP), "Ticker"]
                       .astype(str).tolist()) if not bench.empty else []
            u = _series_returns(u_names, date, h, cache)
            top = _series_returns(t_names, date, h, cache)
            picks = _series_returns(pick_names, date, h, cache)
            u_mean = float(np.mean(u)) if u else np.nan
            t_mean = float(np.mean(top)) if top else np.nan
            p_mean = float(np.mean(picks)) if picks else np.nan
            excess = p_mean - u_mean if (np.isfinite(p_mean) and np.isfinite(u_mean)) else np.nan
            top_excess = t_mean - u_mean if (np.isfinite(t_mean) and np.isfinite(u_mean)) else np.nan
            beat_n = (sum(1 for r in picks if np.isfinite(u_mean) and r > u_mean)
                      if np.isfinite(u_mean) else 0)
            finished = bool(target <= today and len(picks) >= MIN_PICKS
                            and np.isfinite(u_mean))
            stats.append({
                "Date": date, "h": h, "target": target.strftime("%Y-%m-%d"),
                "picks_total": len(pick_names), "n_picks": len(picks),
                "n_univ": len(u), "n_top": len(top),
                "pick_ret_pts": p_mean * 100 if np.isfinite(p_mean) else np.nan,
                "univ_ret_pts": u_mean * 100 if np.isfinite(u_mean) else np.nan,
                "top_ret_pts": t_mean * 100 if np.isfinite(t_mean) else np.nan,
                "excess_pts": excess * 100 if np.isfinite(excess) else np.nan,
                "top_excess_pts": top_excess * 100 if np.isfinite(top_excess) else np.nan,
                "beat_n": beat_n,
                "beat_share": beat_n / len(picks) if picks else np.nan,
                "finished": finished,
            })
    write_report(coh, log, bench, stats, today, cache)
    return {"cohorts": len(dates),
            "finished": {h: sum(1 for s in stats if s["h"] == h and s["finished"])
                         for h in HORIZONS}}


def _target(date: str, h: int) -> str:
    return (pd.Timestamp(date) + pd.DateOffset(months=h)).strftime("%Y-%m-%d")


def _fmt_pts(v: float) -> str:
    return f"{v:+.1f} pts" if np.isfinite(v) else "-"


def _fmt_ret(v: float) -> str:
    return f"{v:+.1f}%" if np.isfinite(v) else "-"


def write_report(coh: pd.DataFrame, log: pd.DataFrame, bench: pd.DataFrame,
                 stats: list[dict], today: pd.Timestamp, cache: dict) -> Path:
    dates = (sorted(coh["Date"].astype(str).unique().tolist())
             if not coh.empty else [])
    fin_all = [s for s in stats if s["finished"]]
    v12, detail12 = verdict([s for s in stats if s["h"] == 12])
    if not dates:
        status = "No cohort recorded yet."
    elif not fin_all:
        d0 = dates[0]
        status = (f"Too early. No horizon is finished as of {today:%Y-%m-%d}. "
                  f"First 3-month read: {_target(d0, 3)}. First 6-month read: "
                  f"{_target(d0, 6)}. First 12-month read: {_target(d0, 12)}.")
    else:
        status = (f"{len(fin_all)} cohort-horizon result(s) finished. "
                  f"12-month verdict: **{v12}**.")
    lines = [
        "# Forward test: frozen four-signal mix + 12% off-high (large caps)",
        "",
        f"Date: {today:%Y-%m-%d}. Research record only. The frozen score, buy-zone ",
        "rule, alerts, `reports/decisions.md` and the app are unchanged.",
        "",
        f"**Status:** {status}",
        "",
        "## Rule, fixed on 2026-12-29 before any forward result",
        "",
        "- **Universe:** S&P 500 members active on the record date (`sp500_membership.csv`)",
        "  that are in `data/whole_market_scan.csv.gz` as a Corporation.",
        "- **Score:** the frozen four-signal mix (book/market, gross profit/assets,",
        "  accruals, Ohlson O; equal weight) from `tools/custom_backtest.py`.",
        "  Each input is ranked inside the universe; a name missing any input gets",
        "  no score and is left out. Top quintile = score rank percentile >= 0.80.",
        "- **Dip:** Price <= 0.88 x 52W High (at least 12% below the 52-week high).",
        "- **Picks:** top quintile AND dip, equal weight. The rule may give zero names.",
        "- **Prices:** the scan Price is shown for reference. The score uses the saved",
        "  daily adjusted close on or before the record date (shown next to the scan",
        "  price); returns run from that close via `score_alerts.forward_return` at",
        "  3, 6 and 12 months (adjusted closes include dividends).",
        "- **Benchmarks:** the equal-weight S&P 500 scored universe (all four inputs)",
        "  and the frozen top quintile with no dip filter, same date and price method.",
        "",
        "## Recorded cohorts",
        "",
        "| Date | S&P 500 members | In scan | Scored | Top quintile | Picks | 3m | 6m | 12m |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for _, r in (coh.sort_values("Date").iterrows() if not coh.empty else []):
        d = str(r["Date"])
        lines.append(
            f"| {d} | {int(r['Members'])} | {int(r['InScan'])} | {int(r['Scored'])} "
            f"| {int(r['TopQuintile'])} | {int(r['Picks'])} | {_target(d, 3)} "
            f"| {_target(d, 6)} | {_target(d, 12)} |")
    for date in dates:
        sub = log[log["Date"].astype(str) == date] if not log.empty else log
        lines += ["", f"## Picks recorded {date}", ""]
        if sub is None or sub.empty:
            lines += ["No pick on this date.", ""]
            continue
        lines += [
            "| Rank | Ticker | Company | Scan price | Daily close used | Close date "
            "| 52W high | Off high | Frozen score | App status |",
            "| ---: | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | --- |",
        ]
        for _, r in sub.sort_values("Rank").iterrows():
            price = f"${r['Price']:,.2f}" if pd.notna(r.get("Price")) else "N/A"
            high = f"${r['High52']:,.2f}" if pd.notna(r.get("High52")) else "N/A"
            off = (f"{r['OffHigh'] * 100:.1f}%"
                   if pd.notna(r.get("OffHigh")) else "N/A")
            fs = f"{r['FrozenScore']:.1f}" if pd.notna(r.get("FrozenScore")) else "N/A"
            cpx, cday = _score_close(cache, str(r["Ticker"]), date)
            if cpx is None or cday is None:
                close_s, date_s = "N/A", "N/A"
            else:
                close_s = f"${cpx:,.2f}"
                date_s = cday.strftime("%Y-%m-%d")
                if abs((cday - pd.Timestamp(date)).days) > 15:
                    date_s += " (stale)"
            lines.append(
                f"| {int(r['Rank'])} | {r['Ticker']} | {r['Company']} | {price} "
                f"| {close_s} | {date_s} | {high} | {off} | {fs} | {r['Status']} |")
        lines.append("")
        bsub = bench[bench["Date"].astype(str) == date] if not bench.empty else bench
        if bsub is not None and not bsub.empty:
            nt = int((bsub["Set"] == SET_TOP).sum())
            nu = int((bsub["Set"] == SET_UNIV).sum())
            lines.append(
                f"Benchmark members on this date: frozen top quintile **{nt}** names; "
                f"scored S&P 500 universe **{nu}** names. They are saved in "
                "`data/buyzone_forward_benchmarks.csv`.")
    lines += ["", "## Results", ""]
    for h in HORIZONS:
        lines += [
            f"### {h} months",
            "",
            "| Date | Picks finished | Pick return | S&P 500 scored | Excess vs universe "
            "| Frozen top excess | Picks beating universe |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        hrows = [s for s in stats if s["h"] == h]
        if not hrows:
            lines.append("| - | no cohorts | - | - | - | - | - |")
        for s in hrows:
            if pd.Timestamp(s["target"]) > today:
                lines.append(
                    f"| {s['Date']} | too early (opens {s['target']}) | - | - | - | - | - |")
            elif not s["finished"]:
                if s["target"] <= today.strftime("%Y-%m-%d") and s["n_picks"] < MIN_PICKS:
                    why = f"too few priced picks ({s['n_picks']}/{s['picks_total']})"
                else:
                    why = (f"price gap ({s['n_picks']}/{s['picks_total']} picks, "
                           f"{s['n_univ']} benchmark names)")
                lines.append(f"| {s['Date']} | {why} | - | - | - | - | - |")
            else:
                beat = s["beat_share"] * 100 if np.isfinite(s["beat_share"]) else np.nan
                lines.append(
                    f"| {s['Date']} | {s['n_picks']}/{s['picks_total']} "
                    f"| {_fmt_ret(s['pick_ret_pts'])} | {_fmt_ret(s['univ_ret_pts'])} "
                    f"| {_fmt_pts(s['excess_pts'])} | {_fmt_pts(s['top_excess_pts'])} "
                    f"| {beat:.0f}% |" if np.isfinite(beat) else
                    f"| {s['Date']} | {s['n_picks']}/{s['picks_total']} "
                    f"| {_fmt_ret(s['pick_ret_pts'])} | {_fmt_ret(s['univ_ret_pts'])} "
                    f"| {_fmt_pts(s['excess_pts'])} | {_fmt_pts(s['top_excess_pts'])} | - |")
        lines.append("")
    lines += [
        "## Verdict and pass bar",
        "",
        f"**12-month verdict: {v12}.** {detail12}",
        "",
        "Fixed on 2026-12-29, before any result. The rule is **promising** only when "
        "all of these hold at 12 months among finished cohorts:",
        "",
        f"- at least {MIN_COHORTS} finished dated cohorts, each with at least {MIN_PICKS} priced picks;",
        "- mean 12-month excess vs the equal-weight scored S&P 500 universe is positive;",
        "- mean excess is positive in the first half and the second half of finished cohorts;",
        f"- no finished cohort is worse than {WORST_BAR:.0f} points;",
        "- at least half of the priced picks beat the equal-weight scored S&P 500 universe.",
        "",
        "Otherwise the forward test fails the rule. A pass makes the rule a candidate "
        "only; it does not change the app or the frozen rule. The test is before "
        "trading costs and taxes. Overlapping monthly cohorts are correlated, so a "
        "pass with only the minimum number of cohorts is weak evidence.",
        "",
        "## Price files and limits",
        "",
    ]
    if dates:
        dlast = dates[-1]
        lsub = log[log["Date"].astype(str) == dlast] if not log.empty else log
        missing_px, lag_dates, stale = [], [], []
        for t in (lsub["Ticker"].astype(str) if lsub is not None and not lsub.empty else []):
            s = cache.get(t)
            if s is None:
                s = sa.price_series(t)
                cache[t] = s
            if s is None:
                missing_px.append(t)
                continue
            _, last_day = sa.price_at(s, pd.Timestamp(dlast))
            if last_day is None:
                missing_px.append(t)
                continue
            lag_dates.append(last_day.strftime("%Y-%m-%d"))
            if abs((last_day - pd.Timestamp(dlast)).days) > 15:
                stale.append(t)
        counts = pd.Series(lag_dates).value_counts().to_dict() if lag_dates else {}
        if counts:
            parts = ", ".join(f"{k}: {v}" for k, v in sorted(counts.items()))
            lines.append(f"- Saved daily price files for the latest picks end on: {parts}.")
        if missing_px:
            lines.append("- No saved price file yet: " + ", ".join(missing_px) + ".")
        if stale:
            lines.append(
                "- Picks whose last saved close is more than 15 days before the record "
                "date stay blank until prices refresh: " + ", ".join(stale) + ".")
        dates_seen = sorted(set(lag_dates))
        if len(dates_seen) > 1:
            lines.append(
                "- Daily close dates differ (" + ", ".join(dates_seen) + "). Each "
                "pick's return starts from the close shown above.")
        lines.append("")
    lines += [
        "- The test starts with the scan snapshot saved on the record date; later "
        "cohorts use later scans. It is not point-in-time for restated fundamentals.",
        "- The selection universe is S&P 500 membership, not the app's Cap Tier field; "
        "a few S&P 500 names can be tagged Mid-Cap by market cap in the app scan.",
        "- The scan price and the daily close used for scoring come from different "
        "saved sources and can be on different dates; both are shown for each pick.",
        "- A pick that stops trading gets no later price and is left blank, which can "
        "flatter the average. Returns are before costs and taxes.",
        "- The test is research only. It does not feed the 16-test score, the frozen "
        "buy-zone rule or the app.",
        "",
        "## Files",
        "",
        "- `tools/buyzone_forward_test.py` - record and score the test.",
        "- `data/buyzone_forward_cohorts.csv` - one row per dated cohort.",
        "- `data/buyzone_forward_log.csv` - picks per dated cohort.",
        "- `data/buyzone_forward_benchmarks.csv` - benchmark members per dated cohort.",
        "- `reports/buyzone_research/buyzone_forward_test.md` - this report.",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    return REPORT


def _check() -> int:
    tickers = [f"T{i}" for i in range(10)]
    rows = []
    for i, t in enumerate(tickers):
        rows.append({
            "Ticker": t, "Company": f"Company {t}", "Sector": "Test",
            "Cap Tier": "Large-Cap", "Entity Type": "Corporation", "Status": "Test",
            "P/B": 1.0 + i, "GP/Assets %": 100.0 - 5 * i,
            "Accruals %": -10.0 + 2 * i, "Ohlson O": -5.0 + 0.4 * i,
            "Price": 80.0 if i == 0 else (95.0 if i == 1 else 100.0),
            "52W High": 100.0,
        })
    # Missing one input -> no score, no bench row, no pick.
    rows.append({
        "Ticker": "T10", "Company": "Missing input", "Sector": "Test",
        "Cap Tier": "Large-Cap", "Entity Type": "Corporation", "Status": "Test",
        "P/B": np.nan, "GP/Assets %": 100.0, "Accruals %": -10.0,
        "Ohlson O": -5.0, "Price": 50.0, "52W High": 100.0,
    })
    # Not an active member on the test date.
    rows.append({
        "Ticker": "OLD", "Company": "Old member", "Sector": "Test",
        "Cap Tier": "Large-Cap", "Entity Type": "Corporation", "Status": "Test",
        "P/B": 1.0, "GP/Assets %": 100.0, "Accruals %": -10.0, "Ohlson O": -5.0,
        "Price": 10.0, "52W High": 100.0,
    })
    scan = pd.DataFrame(rows)
    memb_rows = [{"ticker": t, "start_date": "2020-01-01", "end_date": "9999-12-31"}
                 for t in tickers + ["T10"]]
    memb_rows += [
        {"ticker": "OLD", "start_date": "2010-01-01", "end_date": "2020-01-01"},
        {"ticker": "FUT", "start_date": "2030-01-01", "end_date": "9999-12-31"},
    ]
    memb = pd.DataFrame(memb_rows)
    date = "2026-12-29"
    assert norm_ticker(pd.Series(["BRK.B"]))[0] == "BRK-B"
    assert "OLD" not in active_members(memb, date)
    assert "FUT" not in active_members(memb, date)
    picks, bench, info = make_cohort(scan, memb, date)
    assert info["Members"] == 11 and info["InScan"] == 11, info
    assert info["Scored"] == 10, info
    # rank(pct=True) >= 0.80 gives 3 of 10 (the same rule as _rule_frozen_mix).
    assert info["TopQuintile"] == 3 and info["Picks"] == 1, info
    assert picks["Ticker"].tolist() == ["T0"], picks
    assert abs(float(picks["OffHigh"].iloc[0]) - 0.20) < 1e-9
    assert "T10" not in set(bench["Ticker"]) and "OLD" not in set(bench["Ticker"])
    assert int((bench["Set"] == SET_TOP).sum()) == 3
    assert int((bench["Set"] == SET_UNIV).sum()) == 10
    assert set(bench.loc[bench["Set"] == SET_TOP, "Ticker"]) == {"T0", "T1", "T2"}
    # Too-few / pass bar logic.
    base = [{"finished": True, "excess_pts": 1.0, "beat_n": 6, "n_picks": 10,
             "date": f"2028-{m:02d}-01"} for m in range(1, 7)]
    assert verdict(base)[0] == "promising"
    bad = [dict(r) for r in base]
    bad[-1]["excess_pts"] = -20.0
    assert verdict(bad)[0] == "failed"
    assert verdict(base[:5])[0] == "too early"
    # A far-future horizon must stay blank.
    s = pd.Series([100.0, 101.0],
                  index=pd.to_datetime(["2026-12-01", "2026-12-28"]))
    far = sa.TODAY + pd.DateOffset(years=2)
    assert pd.isna(sa.forward_return(s, far, 3))
    px, pday = _score_close(
        {"T0": pd.Series([100.0, 101.0],
                         index=pd.to_datetime(["2026-12-23", "2026-12-29"]))},
        "T0", date)
    assert px == 101.0 and pday == pd.Timestamp("2026-12-29")
    assert _score_close({"T0": None}, "T0", date) == (None, None)
    print("buyzone_forward_test: PASS (universe, frozen quintile, 12% dip, "
          "missing input, membership dates, verdict bar, too-early horizon, "
          "scoring close)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true", help="add one dated cohort from the saved scan")
    ap.add_argument("--score", action="store_true", help="score recorded cohorts and write the report")
    ap.add_argument("--check", action="store_true", help="self-test, no files written")
    ap.add_argument("--date", default="", help="cohort date for --record (YYYY-MM-DD; default today)")
    args = ap.parse_args()
    if args.check:
        return _check()
    if not (args.record or args.score):
        ap.print_help()
        return 0
    if args.record:
        got = record(args.date)
        if got.get("written"):
            print(f"buyzone_forward_test: recorded {got['date']}: "
                  f"{got['Picks']} picks from {got['TopQuintile']} top-quintile names "
                  f"({got['Scored']} scored of {got['InScan']} in scan; "
                  f"{got['Members']} active S&P 500 members)")
        else:
            print(f"buyzone_forward_test: skipped {got.get('date', args.date)}: "
                  f"{got.get('reason', 'nothing added')}")
    if args.score or args.record:
        res = score()
        print(f"buyzone_forward_test: {res['cohorts']} cohort(s); finished "
              + ", ".join(f"{h}m={res['finished'][h]}" for h in HORIZONS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
