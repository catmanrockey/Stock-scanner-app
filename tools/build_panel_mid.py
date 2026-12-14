#!/usr/bin/env python3
"""Build data/panel_mid.csv: one row per company-year, for every S&P 400 member.

The same sample as data/panel.csv (the S&P 500), for the MidCap 400, so a method
can be tested on a second, smaller universe. Every rule is shared with
tools/build_panel.py: this file only differs in the membership list, the output
file and the calendar it accepts.

A price file that stops more than 20 days before the year end is skipped, because
a part-year is not a 12-month return.

Usage:
    python3 tools/build_panel_mid.py              # years 2010-2025
    python3 tools/build_panel_mid.py --years 2014 2016
    python3 tools/build_panel_mid.py --limit 40   # first 40 names, quick check
    python3 tools/build_panel_mid.py --no-write   # print the summary only
    python3 tools/build_panel_mid.py --repair     # apply the signal bands, no network
    python3 tools/build_panel_mid.py --check      # hand-worked cases, no data
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# One rule set for both builders. The math, the price window and the filing
# frames live in build_panel.py; a fix there reaches both panels at once.
from build_panel import (  # noqa: E402
    DURATION,
    INSTANT,
    SHARES_TAG,
    fill_derived,
    f_score,
    frame,
    guard_signal,
    merged,
    ohlson,
    pick,
    price_series,
    price_signals,
    ratio,
    repair_panel,
    repair_panel_windows,
    window_covered,
    yr_growth,
)

ROOT = Path(__file__).resolve().parent.parent
MEMBERSHIP = ROOT / "data" / "sp400_membership.csv"
OUT = ROOT / "data" / "panel_mid.csv"
# Split factors for the share count. Optional, as in build_panel.py: without
# them the panel still builds and every row says `as_filed(no factor)`.
try:
    import shares_basis as _basis
except Exception:                     # tool not present, or its table missing
    _basis = None

FIRST_YEAR, LAST_YEAR = 2010, 2025

# The tag lists are imported from build_panel.py. They used to be copied here,
# and the copies drifted: the mid-cap build was reading 4 revenue tags while the
# S&P 500 build read 9, so a name could have a margin in one panel and not the
# other. One list, one owner.


def dedupe(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (ticker, year), first one kept.

    Two overlapping membership spells would otherwise put a name in the same
    year twice and double its weight in every test. The S&P 500 builder relies
    on the rename cut-off for this; the MidCap list has had overlapping spells,
    so the drop stays here as well.
    """
    if df.empty:
        return df
    return df.drop_duplicates(["ticker", "year"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=(FIRST_YEAR, LAST_YEAR))
    ap.add_argument("--limit", type=int, default=0, help="first N members only")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--repair", action="store_true",
                    help="apply the signal bands and drop part-year rows, then stop")
    args = ap.parse_args()
    if args.repair:
        repair_panel(OUT)
        repair_panel_windows(OUT)
        return

    members = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    members["cik"] = pd.to_numeric(members["cik"], errors="coerce")
    members = members[members["ticker"] != ""]
    if args.limit:
        members = members.head(args.limit)
    members["start"] = pd.to_datetime(members["start_date"], errors="coerce")
    members["end"] = pd.to_datetime(members["end_date"].replace("9999-12-31", "2100-01-01"),
                                    errors="coerce")
    # A few saved rows hold the two dates the wrong way round. Swap them rather
    # than dropping a real membership.
    swapped = members["start"] > members["end"]
    if swapped.any():
        members.loc[swapped, ["start", "end"]] = members.loc[swapped, ["end", "start"]].values

    prices = {}
    rows, skipped, gaps = [], 0, 0
    for year in range(args.years[0], args.years[1] + 1):
        day = pd.Timestamp(year=year, month=7, day=1)
        nxt = day + pd.DateOffset(years=1)
        fy, fy2 = year - 1, year - 2
        instant = merged(INSTANT, f"CY{fy}Q4I", "instant")
        dur = merged(DURATION, f"CY{fy}", "duration")
        instant_p = merged(INSTANT, f"CY{fy2}Q4I", "instant")
        dur_p = merged(DURATION, f"CY{fy2}", "duration")
        shares = frame(*SHARES_TAG, f"CY{fy}Q4I")
        shares_p = frame(*SHARES_TAG, f"CY{fy2}Q4I")
        cur = {**dur, "shares": shares}
        prev = {**dur_p, "shares": shares_p}
        cur.update(instant)
        prev.update(instant_p)
        fill_derived(cur)
        fill_derived(prev)

        live = members[(members["start"] <= day) & (members["end"] >= day)]
        made = 0
        for ticker, cik in zip(live["ticker"].str.upper(), live["cik"]):
            if not np.isfinite(cik):
                skipped += 1
                continue
            cik = int(cik)
            if ticker not in prices:
                prices[ticker] = price_series(ticker)
            s = prices[ticker]
            if s is None:
                skipped += 1
                continue
            sig = price_signals(s, day, nxt)
            if not np.isfinite(sig["fwd"]):
                skipped += 1
                continue
            # A window that stops early is not a 12-month return.
            last = sig.pop("last", pd.NaT)
            if not window_covered(last, nxt):
                gaps += 1
                skipped += 1
                continue
            assets = pick(cur, "assets", cik)
            ni = pick(cur, "ni", cik)
            sh = pick(cur, "shares", cik)
            if not (np.isfinite(assets) and assets > 0 and np.isfinite(ni) and np.isfinite(sh)
                    and sh > 0 and np.isfinite(sig["price"])):
                skipped += 1
                continue
            # The price in cache/ is split-adjusted to today, but a share count
            # is as filed on the day. Multiplying the two is wrong by the split
            # factor: a 2-for-1 split halves the market cap and doubles
            # book/market, the earnings yield and shareholder yield, and it
            # shrinks the Altman and ROIC denominators. build_panel.py has
            # applied the factor since 2026-12-13; this builder did not, so 324
            # of its 2,571 rows (12.6%) carried a wrong market cap.
            sh_adj, basis = sh, "as_filed"
            if _basis is not None:
                got = _basis.adjusted_shares(ticker, sh, day)
                if np.isfinite(got) and got > 0:
                    sh_adj, basis = float(got), "split_adjusted"
                else:
                    basis = "as_filed(no factor)"
            mcap = sh_adj * sig["price"]
            debt = np.nansum([pick(cur, "debt", cik), pick(cur, "debt_cur", cik)]) or 0.0
            cash = pick(cur, "cash", cik)
            cash = cash if np.isfinite(cash) else 0.0
            ev = mcap + debt - cash
            ebit = pick(cur, "ebit", cik)
            gp = pick(cur, "gp", cik)
            cfo = pick(cur, "cfo", cik)
            ni_prev = pick(prev, "ni", cik)
            bb, div = pick(cur, "bb", cik), pick(cur, "div", cik)
            # No payout tag at all is unknown, not zero. A payout above half the
            # market value is a units error, so it is dropped as well.
            paid = np.nansum([bb, div]) if (np.isfinite(bb) or np.isfinite(div)) else np.nan
            sy_val = (paid / mcap * 100.0) if (np.isfinite(paid) and mcap > 0
                                               and 0 <= paid / mcap <= 0.5) else np.nan
            growth = (ni / ni_prev - 1.0) if (np.isfinite(ni_prev) and ni_prev > 0) else np.nan
            # A tiny enterprise value makes the yield meaningless.
            ey_val = (ratio(ebit, ev) * 100.0
                      if (np.isfinite(ev) and ev > 0 and ev >= 0.2 * mcap) else np.nan)
            # A distressed name can post an enormous yield when EV collapses.
            ey_val = guard_signal("ey", ey_val)
            # A growth rate near zero makes PEG explode. Only a real growth rate
            # gives a usable PEG.
            peg = ratio(mcap / ni, growth * 100.0) if (np.isfinite(ni) and ni > 0
                                                       and np.isfinite(growth)
                                                       and growth > 0.02) else np.nan
            if not (np.isfinite(peg) and 0 < peg <= 100):
                peg = np.nan
            bm = ratio(pick(cur, "equity", cik), mcap)
            if not (np.isfinite(bm) and 0 < bm < 10):
                bm = np.nan
            # New measures, each from the filing, no estimate.
            assets_p = pick(prev, "assets", cik)
            sh_p = pick(prev, "shares", cik)
            equity_now = pick(cur, "equity", cik)
            # Asset growth: the fastest growers earn less (Cooper, Gulen, Schill).
            asset_growth = yr_growth(assets, assets_p)
            # Net operating assets, scaled by last year's assets (Hirshleifer).
            noa = ratio((assets - cash) - (pick(cur, "liab", cik) - debt), assets_p) \
                if (np.isfinite(ratio(assets, assets_p)) and 0.01 <= ratio(assets, assets_p) <= 20) \
                else np.nan
            # Guards shared with build_panel.py: a thin equity base gives ROIC in
            # the thousands of percent, and a wrong revenue tag gives a margin
            # above 100%. One such row would top a rank.
            noa = guard_signal("noa", noa)
            # Net share issuance: companies that issue stock earn less.
            shares_chg = yr_growth(sh, sh_p)
            cfo_a = ratio(cfo, assets)
            fcf_a = ratio(cfo - pick(cur, "capex", cik), assets) if np.isfinite(cfo) else np.nan
            roic = ratio(ebit, equity_now + debt - cash) \
                if (np.isfinite(equity_now) and equity_now + debt - cash > 0) else np.nan
            roic = guard_signal("roic", roic)
            gp_margin = guard_signal("gp_margin", ratio(gp, pick(cur, "rev", cik)))
            # Altman Z: higher is safer. Needs working capital and retained earnings.
            wc = pick(cur, "curr_a", cik) - pick(cur, "curr_l", cik)
            re_e = pick(cur, "re_earn", cik)
            liab_now = pick(cur, "liab", cik)
            sales = pick(cur, "rev", cik)
            altman = np.nan
            if (np.isfinite(wc) and np.isfinite(assets) and assets > 0
                    and np.isfinite(liab_now) and liab_now > 0 and np.isfinite(sales)
                    and np.isfinite(re_e) and np.isfinite(ebit)):
                altman = (1.2 * wc / assets + 1.4 * re_e / assets + 3.3 * ebit / assets
                          + 0.6 * mcap / liab_now + 1.0 * sales / assets)
                altman = guard_signal("altman", altman)
            rows.append({
                "date": day.date().isoformat(), "year": year, "ticker": ticker,
                "fwd": sig["fwd"],
                "fscore": f_score(cur, prev, cik),
                "accruals": ratio(ni - cfo, assets) if np.isfinite(cfo) else np.nan,
                "gpa": guard_signal("gpa", ratio(gp, assets)),
                "ey": ey_val,
                "bm": bm,
                "ohlson": ohlson(cur, prev, cik, mcap),
                "sy": sy_val,
                "peg": peg,
                "mom": sig["mom"], "prox": sig["prox"], "vol": sig["vol"],
                "roa": ratio(ni, assets),
                "mom12_1": sig["mom12_1"], "rev1m": sig["rev1m"],
                "max_ret": sig["max_ret"],
                "asset_growth": asset_growth, "noa": noa, "shares_chg": shares_chg,
                "cfo_a": cfo_a, "fcf_a": fcf_a, "roic": roic,
                "gp_margin": gp_margin, "altman": altman,
                # Both bases are written, as in build_panel.py, so a reader can
                # see which one a market value used.
                "shares_as_filed": float(sh), "shares_basis": basis,
                # This builder reads the SEC frames endpoint only, so every row
                # has one source. The column exists because the S&P 500 panel has
                # it: without it a mid-cap row could not be audited from the file.
                "facts_source": "frames",
            })
            made += 1
        print(f"{year}: {made} rows from {len(live)} members", flush=True)

    df = dedupe(pd.DataFrame(rows))
    if not df.empty:
        df = df.sort_values(["year", "ticker"]).reset_index(drop=True)
    if not df.empty and "accruals" in df.columns:
        # The same rule as build_panel.py: accruals are earnings minus operating
        # cash flow over assets, so a value outside -1 to +1 is a merger-year
        # balance sheet, not a company. The row goes rather than being clipped.
        bad = df["accruals"].notna() & ~df["accruals"].between(-1.0, 1.0)
        if bad.any():
            gone = ", ".join(f"{t} {y}" for t, y in zip(df.loc[bad, "ticker"],
                                                    df.loc[bad, "year"]))
            print(f"dropped {int(bad.sum())} rows with an unusable balance sheet "
                  f"(accruals outside -1 to +1): {gone}")
            df = df.loc[~bad].reset_index(drop=True)
    listed = members["ticker"].str.upper().nunique()
    names = df["ticker"].nunique() if not df.empty else 0
    # A dry run with no rows must say so, not raise a KeyError on an empty frame.
    print(f"\n{len(df)} rows, {names} names of {listed} in the list, "
          f"{skipped} company-years skipped for missing data ({gaps} because the "
          f"price file stopped more than 20 days before the year ended)")
    if not df.empty:
        print(df.groupby("year")["fwd"].agg(["count", "mean"]).round(3).to_string())
        # A name that drops out for years looks like a company that was never in
        # the index. Print the worst holes, so a rebuild cannot hide them.
        holes = []
        for ticker, g in df.groupby("ticker"):
            ys = set(g["year"])
            missing = [y for y in range(min(ys), max(ys) + 1) if y not in ys]
            if missing:
                holes.append((len(missing), ticker, min(ys), max(ys)))
        holes.sort(reverse=True)
        if holes:
            worst = ", ".join(f"{t} {a}-{b} ({n} year gap)" for n, t, a, b in holes[:5])
            print(f"coverage: {len(holes)} names have a missing year inside their span: {worst}")
    if not args.no_write and not df.empty:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(OUT, index=False)
        print(f"wrote {OUT.relative_to(ROOT)}")


def _check() -> int:
    """Hand-worked cases for the shared rules and the two MidCap differences.

    No file, network or scan is needed. Run: python tools/build_panel_mid.py --check
    """
    import math

    fails: list[str] = []
    seen = [0]      # the printed total is the number of cases that ran, not a guess

    def same(label, got, want, tol=1e-9):
        seen[0] += 1

        def missing(v):
            return v is None or v is pd.NaT or (isinstance(v, float) and v != v)

        if missing(want):
            ok = missing(got)
        elif isinstance(want, (int, float)) and not isinstance(want, bool):
            ok = (not missing(got)) and abs(float(got) - float(want)) <= tol
        else:
            ok = got == want
        if not ok:
            fails.append(f"{label}: got {got!r}, want {want!r}")

    def panel(values):
        return {k: {1: v} for k, v in values.items()}

    # Nine signals. ROA 5.0% -> 8.3%, margin 30% -> 34.6%, turnover 2.0 -> 2.17,
    # debt/assets 0.40 -> 0.33, current ratio 2.0 -> 2.5, no new shares.
    base_cur = dict(ni=10, assets=120, cfo=12, debt=40, curr_a=50, curr_l=20,
                    shares=100, gp=90, rev=260)
    base_prev = dict(ni=5, assets=100, cfo=6, debt=40, curr_a=40, curr_l=20,
                     shares=100, gp=60, rev=200)
    same("F-score 9/9", f_score(panel(base_cur), panel(base_prev), 1), 9.0)
    # Sales +30%, gross profit +17%: the margin falls to 23.3%, so signal 8 fails.
    same("F-score margin trap",
         f_score(panel({**base_cur, "gp": 70, "rev": 300}), panel(base_prev), 1), 8.0)
    # Assets double, profit stays 10: ROA 5.0% against 5.0% is no improvement.
    same("F-score ROA trap",
         f_score(panel({**base_cur, "assets": 200, "rev": 420, "gp": 150}),
                 panel(base_prev), 1), 8.0)
    same("F-score thin data",
         f_score(panel(dict(ni=10, assets=120)), panel(dict(ni=5, assets=100)), 1), None)
    # Equal leverage (0.30 both years) is not a decrease, so that check must
    # fail and the other eight pass: 8 of 9.
    same("F-score equal leverage",
         f_score(panel({**base_cur, "debt": 36}), panel({**base_prev, "debt": 30}), 1), 8.0)

    # Ohlson O by hand: assets 1,000, liabilities 600, working capital 100,
    # net income 50 (40 last year), cash flow 80.
    o = ohlson(panel(dict(assets=1000, liab=600, curr_a=300, curr_l=200, ni=50, cfo=80)),
               panel(dict(ni=40)), 1, mcap=800.0)
    want = (-1.32 - 0.407 * math.log(1000 / 1e6) + 6.03 * 0.6 - 1.43 * 0.1
            + 0.0757 * (200 / 300) - 2.37 * 0.05 - 1.83 * (80 / 600) - 0.521 * (10 / 90))
    same("Ohlson O", o, want, tol=1e-6)

    # The price window. A full year is used; 78 days short is not.
    nxt = pd.Timestamp("2022-07-01")
    same("window full", window_covered(pd.Timestamp("2022-06-30"), nxt), True)
    same("window 19 days short", window_covered(pd.Timestamp("2022-06-12"), nxt), True)
    same("window 78 days short", window_covered(pd.Timestamp("2022-04-14"), nxt), False)
    same("window no date", window_covered(pd.NaT, nxt), False)

    # A series that ends on the cut-off day must not book a 0% year: it has no
    # later price at all. 100 -> 110 over the year is a +10% return.
    day = pd.Timestamp("2021-07-01")
    cut_only = pd.Series(100.0, index=pd.date_range("2020-06-01", "2021-07-01", freq="D"))
    full = pd.Series([100.0 if d <= day else 110.0
                      for d in pd.date_range("2020-06-01", "2022-06-30", freq="D")],
                     index=pd.date_range("2020-06-01", "2022-06-30", freq="D"))
    sig_cut = price_signals(cut_only, day, pd.Timestamp("2022-07-01"))
    sig_full = price_signals(full, day, pd.Timestamp("2022-07-01"))
    same("series ending on the cut-off gives no return", sig_cut["fwd"], None)
    same("series ending on the cut-off has no last date", sig_cut["last"], None)
    same("full year 100 -> 110", sig_full["fwd"], 0.10, tol=1e-9)
    same("full year last date", sig_full["last"], pd.Timestamp("2022-06-30"))

    # Two ways into one year must not double the weight.
    dup = pd.DataFrame({"ticker": ["AA", "AA", "BB"], "year": [2021, 2021, 2021],
                        "fwd": [0.1, 0.2, 0.3]})
    same("duplicate rows dropped", float(len(dedupe(dup))), 2.0)
    same("first row kept", float(dedupe(dup)["fwd"].iloc[0]), 0.1, tol=1e-12)

    # The MidCap file obeys the same band table as the S&P 500 file.
    same("band drops a 9x margin", guard_signal("gp_margin", 9.57), None)
    same("band clips a low noa", guard_signal("noa", -7.0), -3.0)

    for line in fails:
        print("FAIL", line)
    print(f"panel_mid_check: {'PASS' if not fails else 'FAIL'} "
          f"({seen[0] - len(fails)} of {seen[0]})")
    return 0 if not fails else 1


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        sys.exit(_check())
    main()
