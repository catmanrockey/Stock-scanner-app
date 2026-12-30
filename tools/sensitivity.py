#!/usr/bin/env python3
"""Three tests an institution would run before it trusts the frozen mix.

1. A cost ladder: 0, 6, 10, 20, 40 and 60 basis points a side. AQR measured
   6.4 bp a side for US large-cap momentum, so 10 bp was already generous.
2. A size floor: the same method on names worth at least $500m and $2bn at the
   cut date. A small name is harder to trade than a large one.
3. A delisting bound: each missing member-year is counted when a member left the
   index. A name with no price cannot be picked, so the pick side is unaffected.
   The equal-weight member average is affected: it leaves the missing names out.
   The bound adds each missing exit-year back to that average at 0% and at -30%
   (CRSP's fallback for a New York exit) and shows how far the gap moves.

    python tools/sensitivity.py

Writes reports/sensitivity.md and reports/sensitivity.csv.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "sensitivity.md"
CSV = ROOT / "reports" / "sensitivity.csv"

COSTS = [0.0, 6.0, 10.0, 20.0, 40.0, 60.0]
FLOORS = [("all names", 0.0), ("$500m or more", 500e6), ("$2bn or more", 2e9)]
HAIRCUT = -0.30


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(ms, signals, d, cost_bps: float) -> dict | None:
    old = ms.SPREAD_BPS
    ms.SPREAD_BPS = cost_bps
    try:
        rows, skipped = ms.yearly(d, ms.score_frame(d, signals.FROZEN_MIX))
        st = ms.stats(rows, skipped)
    finally:
        ms.SPREAD_BPS = old
    if not st:
        return None
    return {"spread": st["net_spread"], "before": st["spread"], "beat": st["beat_net"],
            "years": st["years"], "turnover": st["turnover"], "rows": rows}


def market_cap(d: pd.DataFrame, bp, shares_basis, cik_of: dict[str, str]) -> pd.Series:
    """Price at the cut date times split-adjusted shares, per row."""
    cache: dict[str, pd.Series | None] = {}
    out = []
    share_dates = (pd.to_datetime(d["shares_date"], errors="coerce")
                   if "shares_date" in d.columns
                   else pd.Series(pd.NaT, index=d.index))
    for t, day, shares, sday in zip(d["ticker"], pd.to_datetime(d["date"]),
                                    d["shares_as_filed"], share_dates):
        if t not in cache:
            cache[t] = bp.price_series(str(t))
        s = cache[t]
        if s is None or pd.isna(shares):
            out.append(np.nan)
            continue
        # Use the last price on or before the cut date, as the panel does.
        price = bp.last_on(s, day)
        if not np.isfinite(price) or price <= 0:
            out.append(np.nan)
            continue
        # shares_as_filed is on the cover/filing date basis; the cached price
        # is on today's split basis. Multiply by the split factor for that date.
        basis_day = sday if pd.notna(sday) else day
        adjusted = shares_basis.adjusted_shares(str(t), float(shares), basis_day,
                                                cik_of.get(str(t).upper()))
        out.append(float(price) * float(adjusted)
                   if np.isfinite(adjusted) and adjusted > 0 else np.nan)
    return pd.Series(out, index=d.index)


def delisting_bounds(rows, panel: pd.DataFrame, members: pd.DataFrame,
                     scored: pd.Series) -> tuple[list[dict], dict]:
    """The gap when missing exits go back into the member average.

    A name with no price file cannot be picked, so only the benchmark moves. A
    missing name is added in the July-June year it left the index, at 0% (it did
    about as well as the average) and at -30% (a bad exit). A current member
    with no row did not leave, so it is not added. The member count is the
    number of *scored* names in the year, because that is what the yearly
    average is taken over; using every panel row would overstate the denominator
    when a signal is missing.
    """
    m = members.copy()
    cik_of: dict[str, int] = {}
    for t, c in zip(m["ticker"].astype(str).str.upper(), m["cik"]):
        if pd.notna(c):
            cik_of.setdefault(t, int(c))
    scored_by_year = scored.notna().groupby(panel["year"]).sum()
    have_by_year = {int(y): set(g["ticker"].str.upper())
                    for y, g in panel.groupby("year")}
    have_cik_by_year = {y: {cik_of.get(t) for t in names} - {None}
                        for y, names in have_by_year.items()}
    per_year = {}
    left_names, left_events = set(), 0
    for y in sorted(panel["year"].unique()):
        y = int(y)
        day = pd.Timestamp(year=y, month=7, day=1)
        nxt = day + pd.DateOffset(years=1)
        # A member must be in the index on the cut date: an in-and-out spell
        # between two cut dates is not a member-year (CMCSK 2015, MBC 2022).
        live = m[(m["start"] <= day) & (m["end"] >= day)]
        # Only the names that left during this window are a survivorship test. A
        # member that is still in the index but lacks a row is a filing gap, not
        # a company that vanished.
        left = live[(live["end"] < nxt) & (live["end"].dt.year < 9000)]
        have = have_by_year.get(y, set())
        have_c = have_cik_by_year.get(y, set())
        gone = set()
        for t in left["ticker"].str.upper():
            if t in have:
                continue
            # Another share class or the same company (UA/UAA; TYC's holding
            # CIK is JCI after 2016) already has a panel row for that year.
            c = cik_of.get(t)
            if c is not None and c in have_c:
                continue
            gone.add(t)
        per_year[y] = (len(gone), int(scored_by_year.get(y, 0)))
        left_names |= gone
        left_events += len(gone)
    out = []
    for label, ret in (("0% (average year)", 0.0), ("-30% (bad exit)", HAIRCUT)):
        picks, universe = [], []
        for r in rows:
            y, top, bot, k, turn = r
            miss, n = per_year.get(int(y), (0, 0))
            if miss and n:
                bot = (bot * n + ret * miss) / (n + miss)
            picks.append(top - turn * 2 * 10.0 / 10000.0)
            universe.append(bot)
        growth = lambda xs: float(np.prod([1 + x for x in xs]) ** (1 / len(xs)) - 1)
        out.append({"where": label, "spread": (growth(picks) - growth(universe)) * 100})
    stats = {"events": left_events, "names": len(left_names), "left_names": left_names}
    return out, stats


def main() -> int:
    ms = load("method_search")
    signals = load("signals")
    bp = load("build_panel")
    d = ms.load(ms.PANEL)
    lines = ["# Sensitivity of the frozen mix", "",
             "Measured on `data/panel.csv` with `FROZEN_MIX`, never re-optimised. "
             "A number that only works at one cost or one size is not a result.", ""]

    base = run(ms, signals, d, 10.0)
    if base is None:
        raise SystemExit("the frozen method produced no usable years")
    lines += ["## 1. Cost ladder", "",
              "| Cost a side | Spread a year | Years beaten | Turnover |",
              "|---|---|---|---|"]
    ladder = []
    for c in COSTS:
        r = run(ms, signals, d, c)
        if not r:
            continue
        ladder.append({"cost_bps": c, **{k: r[k] for k in ("spread", "beat", "turnover")}})
        mark = " **<- the record**" if c == 10.0 else ""
        lines.append(f"| {c:.0f} bp | {r['spread']:+.1f} pts | {r['beat']}/{r['years']} | "
                     f"{r['turnover']:.0f}% |{mark}")
    lines += ["", "AQR's live momentum cost 6.4 bp a side for US large cap and 18.3 bp "
              "for small cap. The record charges 10 bp a side, 20 bp for a round trip, "
              "which sits between the two.", ""]

    lines += ["## 2. Size floor", "",
              "Market cap at the cut date: the price then times the split-adjusted "
              "share count. Dollar volume cannot be tested: the Yahoo price files hold "
              "no volume column, and the Tiingo files hold volume only for the names "
              "that have one. All three size tests use the record's 10 bp a side, so the "
              "all-names row matches the record.", "",
              "| Floor | Rows | Names | Spread a year | Years beaten |",
              "|---|---|---|---|---|"]
    members = bp.apply_holding_map(bp.read_membership(ROOT / "sp500_membership.csv"))
    cik_of = {}
    for t, c in zip(members["ticker"].astype(str).str.upper(), members["cik"]):
        if np.isfinite(c):
            cik_of.setdefault(t, f"{int(c):010d}")
    shares_basis = load("shares_basis")
    cap = market_cap(d, bp, shares_basis, cik_of)
    size_rows = []
    for label, floor in FLOORS:
        sub = d if floor == 0 else d[cap >= floor]
        r = run(ms, signals, sub, 10.0)
        if not r:
            continue
        size_rows.append({"floor": label, "rows": len(sub), "names": sub["ticker"].nunique(),
                          "spread": r["spread"], "beat": r["beat"], "years": r["years"]})
        lines.append(f"| {label} | {len(sub):,} | {sub['ticker'].nunique()} | "
                     f"{r['spread']:+.1f} pts | {r['beat']}/{r['years']} |")
    unknown = int(cap.isna().sum())
    if unknown:
        note = (f"{unknown:,} rows have no market cap (no price at the cut date or no known "
                "split factor), so a floor drops them as well.")
    else:
        note = "0 rows have no market cap, so every row enters a floor test; rows below the floor are dropped."
    lines += ["", note, ""]

    member_years = bp._member_years(members)
    in_panel = set(d["ticker"].str.upper())
    panel_ciks = {cik_of.get(t) for t in in_panel} - {None}
    # A company with any panel row is present: UA is present as UAA, TYC as JCI.
    missing_names = {t for t in member_years
                     if t not in in_panel and cik_of.get(t) not in panel_ciks}
    missing_n = len(missing_names)
    scored = ms.score_frame(d, signals.FROZEN_MIX)
    bounds, bstats = delisting_bounds(base["rows"], d, members, scored)
    never_added = sorted(missing_names - bstats["left_names"])
    lines += ["## 3. Delisting bound", "",
              f"{missing_n} members have no row in any year. A name with no price cannot be "
              "picked, so the pick side does not change. The equal-weight member average "
              "is missing them, and that average is the benchmark, so the gap is too kind "
              "if the missing names did badly. Separately from those no-row names, this adds "
              "each member-year in which a name left the index and has no panel row for that "
              f"year: {bstats['events']} missing exit-years across {bstats['names']} names. "
              f"{len(never_added)} of the {missing_n} names with no row "
              f"never left during a sample window and are not added"
              + (f" ({', '.join(never_added)})" if never_added else "") + ". They stay "
              "outside the bound. Each added exit-year is put back at two rates:", "",
              "| Missing exit-year | Spread a year, 10 bp |",
              "|---|---|"]
    for b in bounds:
        lines.append(f"| {b['where']} | {b['spread']:+.1f} pts |")
    lines += ["", f"As measured, with the missing names left out: **{base['spread']:+.1f} pts**, "
              f"{base['beat']}/{base['years']} years.", ""]

    cost0 = next((r["spread"] for r in ladder if r["cost_bps"] == 0.0), np.nan)
    cost60 = next((r["spread"] for r in ladder if r["cost_bps"] == 60.0), np.nan)
    cost_txt = (f"from {cost0:+.1f} pts at no cost to {cost60:+.1f} pts at 60 bp a side"
                if np.isfinite(cost0) and np.isfinite(cost60) else "check the cost table")
    by_floor = {r["floor"]: r["spread"] for r in size_rows}
    all_s = by_floor.get("all names", np.nan)
    f500 = by_floor.get("$500m or more", np.nan)
    f2bn = by_floor.get("$2bn or more", np.nan)
    size_txt = (f"the $500m floor keeps {f500:+.1f} pts and the $2bn floor keeps {f2bn:+.1f} pts, "
                f"against {all_s:+.1f} for all names" if np.isfinite(f500) and np.isfinite(f2bn) and np.isfinite(all_s)
                else "check the size table")
    b0 = next((b["spread"] for b in bounds if b["where"].startswith("0%")), np.nan)
    b30 = next((b["spread"] for b in bounds if b["where"].startswith("-30%")), np.nan)
    delist_dir = ("too low, not too high" if np.isfinite(b0) and b0 >= base["spread"]
                  else "too high, not too low")
    lines += ["## What the three tests say", "",
              f"- Cost: the gap runs {cost_txt}; read the table for the full ladder.",
              f"- Size: {size_txt}; read the table for how thin the sample gets.",
              f"- Delisting: if the {bstats['events']} missing exit-years had bad returns, the "
              f"published gap is {delist_dir}. The bound shows by how much for exits; "
              f"{len(never_added)} no-row names that never left are outside it. This is the "
              "widest uncertainty in the project and a paid archive is the only way to close it.", ""]

    REPORT.write_text("\n".join(lines) + "\n")
    pd.DataFrame(ladder).to_csv(CSV, index=False)
    print(f"base {base['spread']:+.1f} pts at 10 bp a side; wrote {REPORT.name} and {CSV.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
