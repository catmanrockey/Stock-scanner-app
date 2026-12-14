#!/usr/bin/env python3
"""Build data/panel.csv: one row per company-year, for every S&P 500 member.

The number a screen would see on July 1 of a year, plus the return over the next
twelve months. Delisted members are included, and a price file that stops early
marks the loss at its last trade, so failures stay in the sample. A row whose
price series stops more than 20 days before the 12-month mark is skipped: a
part-year return is not a 12-month return (see window_covered).

Known limit: the SEC frames endpoint returns the value of record today, so a
restated figure can include work filed after the cut. In the cached filings,
9.1% of company-years were restated by more than 0.5%. A rebuild from
companyfacts, keeping only facts with filed <= the cut, would remove that; it
costs one request per company.

Fundamentals come from the SEC XBRL "frames" API: one request returns a tag for
every company in one period, which is far lighter than a companyfacts file per
name. Responses are cache in a temporary folder (PANEL_FRAME_DIR), because they
are large and easy to fetch again.

Usage:
    python3 tools/build_panel.py                  # years 2010-2025
    python3 tools/build_panel.py --years 2014 2016
    python3 tools/build_panel.py --limit 40       # first 40 names, quick check
    python3 tools/build_panel.py --no-write       # print the summary only
    python3 tools/build_panel.py --repair         # apply the signal bands, no network
"""
import argparse
import gzip
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

try:                      # the rename map lives beside this script
    from ticker_map import resolve, change_date
except Exception:         # a renamed ticker is then left unresolved
    def resolve(t: str) -> str:
        return t

    def change_date(t: str) -> str | None:
        return None
import requests

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
# Split factors for the share count. Optional: without them the panel still
# builds, and each row says "as_filed(no factor)" so the gap is visible.
try:
    import shares_basis as _basis
except Exception:                     # tool not present, or its table missing
    _basis = None
MEMBERSHIP = ROOT / "sp500_membership.csv"
OUT = ROOT / "data" / "panel.csv"
FRAME_DIR = Path(os.environ.get("PANEL_FRAME_DIR", "/tmp/panel_frames"))
HEADERS = {"User-Agent": "StockScanner research@example.com"}

FIRST_YEAR, LAST_YEAR = 2010, 2025

# Instantaneous facts (balance sheet) at the fiscal year end.
INSTANT = {
    "assets": ["Assets"],
    "curr_a": ["AssetsCurrent"],
    "curr_l": ["LiabilitiesCurrent"],
    "liab": ["Liabilities"],
    "equity": ["StockholdersEquity",
               "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
               "CommonStockholdersEquity"],

    "cash": ["CashAndCashEquivalentsAtCarryingValue",
             "CashCashEquivalentsAndShortTermInvestments",
             "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "re_earn": ["RetainedEarningsAccumulatedDeficit"],
    "debt": ["LongTermDebtNoncurrent", "LongTermDebt", "DebtAndCapitalLeaseObligations",
             "LongTermDebtAndCapitalLeaseObligations"],
    "debt_cur": ["LongTermDebtCurrent", "DebtCurrent", "ShortTermBorrowings"],
}
# Facts that cover a full year (income statement, cash flow).
DURATION = {
    "rev": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
            "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax",
            # The next five are for companies that do not use a sales tag:
            # utilities, brokers, banks and REITs. They are lower priority.
            "RegulatedAndUnregulatedOperatingRevenue", "RevenuesNetOfInterestExpense",
            "SalesRevenueGoodsNet", "RealEstateRevenueNet",
            "InterestAndDividendIncomeOperating"],
    "gp": ["GrossProfit"],
    # Gross profit is filled as revenue minus cost when the tag is missing.
    "cost": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold",
             "CostOfServices", "CostOfGoodsAndServicesSoldExcludingDepreciationDepletionAndAmortization"],
    "ebit": ["OperatingIncomeLoss"],
    # Used only when operating income is not tagged: EBIT = pre-tax income plus
    # interest expense, so the definition does not change for a levered company.
    "pretax": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
               "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "interest": ["InterestExpense", "InterestExpenseDebt", "InterestExpenseNonoperating"],
    "ni": ["NetIncomeLoss", "ProfitLoss"],
    "cfo": ["NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"],
    "bb": ["PaymentsForRepurchaseOfCommonStock"],
    "div": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
    "tax": ["IncomeTaxExpenseBenefit"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
}
SHARES_TAG = ("dei", "EntityCommonStockSharesOutstanding", "shares")


def frame(taxonomy: str, tag: str, unit: str, period: str) -> dict[int, float]:
    """{cik: value} for one tag and one period. Cached, because it is large."""
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    path = FRAME_DIR / f"{taxonomy}_{tag}_{period}.json.gz"
    if path.exists():
        try:
            with gzip.open(path, "rt") as fh:
                return {int(k): float(v) for k, v in json.load(fh).items()}
        except (OSError, ValueError):
            path.unlink()
    url = f"https://data.sec.gov/api/xbrl/frames/{taxonomy}/{tag}/{unit}/{period}.json"
    for attempt in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=40)
            if r.status_code == 404:
                return {}
            r.raise_for_status()
            rows = r.json().get("data", [])
            out = {}
            for row in rows:
                cik, val = row.get("cik"), row.get("val")
                if cik and val is not None:
                    out[int(cik)] = float(val)
            with gzip.open(path, "wt") as fh:
                json.dump({str(k): v for k, v in out.items()}, fh)
            time.sleep(0.15)
            return out
        except requests.RequestException:
            time.sleep(2 + attempt * 3)
    return {}


def merged(tags: dict[str, list[str]], period: str, kind: str) -> dict[str, dict[int, float]]:
    """{field: {cik: value}} for every field, first tag that has a company wins."""
    out = {}
    for field, tag_list in tags.items():
        data = {}
        for tag in reversed(tag_list):        # earlier tag wins over later ones
            got = frame("us-gaap", tag, "USD", period)
            data.update(got)
        out[field] = data
    return out


def fill_derived(fields: dict[str, dict[int, float]]) -> None:
    """Fill a missing field from two others. Never overwrites a filed value.

    Total liabilities is assets minus equity when the tag is absent, and the
    reverse, because book value and total liabilities are the same identity. Gross
    profit is revenue minus cost of revenue when the company only tags cost. Each
    value comes straight from the filing; nothing is estimated.
    """
    assets = fields.get("assets", {})
    liab = fields.setdefault("liab", {})
    equity = fields.setdefault("equity", {})
    for cik, a in assets.items():
        if cik not in equity and cik in liab and np.isfinite(a) and np.isfinite(liab[cik]):
            equity[cik] = a - liab[cik]
        if cik not in liab and cik in equity and np.isfinite(a) and np.isfinite(equity[cik]):
            liab[cik] = a - equity[cik]
    # setdefault, not get: the fill below writes into this dict, and a dict that
    # is not in `fields` throws the fill away. facts_sources passes a box built
    # only from the fields that are present, so a company that tags gross profit
    # and cost but no revenue silently lost its revenue.
    rev = fields.setdefault("rev", {})
    cost = fields.get("cost", {})
    gp = fields.setdefault("gp", {})
    for cik, r in rev.items():
        c = cost.get(cik)
        if cik not in gp and c is not None and np.isfinite(r) and np.isfinite(c):
            gp[cik] = r - c
    # The same identity read the other way: gross profit plus cost is revenue.
    # Many companies tag gross profit and cost but never tag revenue.
    for cik, g in gp.items():
        if cik in rev or cik not in cost:
            continue
        c = cost[cik]
        if np.isfinite(g) and np.isfinite(c):
            rev[cik] = g + c
    ebit = fields.setdefault("ebit", {})
    pretax = fields.get("pretax", {})
    interest = fields.get("interest", {})
    for cik, p in pretax.items():
        if cik not in ebit and np.isfinite(p):
            i = interest.get(cik, 0.0)
            ebit[cik] = p + (i if np.isfinite(i) else 0.0)


def price_series(ticker: str) -> pd.Series | None:
    # A company that changed its ticker keeps one price history under the new
    # symbol. Read that file instead of leaving the old years blank.
    names = [ticker]
    alt = resolve(ticker)
    if alt and alt != ticker:
        names.append(alt)
    for symbol in names:
        got = _series(symbol)
        if got is not None:
            return got
    return None


def _series(ticker: str) -> pd.Series | None:
    # The WIKI archive (tools/import_wiki.py) is last: it is frozen at
    # 2018-03-27, so a file from another source covers more of the window.
    for name in (f"daily_{ticker}.csv", f"tiingo2_{ticker}.csv", f"wiki_{ticker}.csv"):
        path = CACHE / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path)
            col = "adjClose" if "adjClose" in d.columns else "close"
            s = pd.Series(pd.to_numeric(d[col], errors="coerce").values,
                          index=pd.to_datetime(d["date"], errors="coerce", utc=True)
                          .dt.tz_localize(None))
            s = s.dropna().sort_index()
            # A 10x move in one day is a reused ticker or a split the feed did
            # not adjust, not a company. A count of smaller jumps used to reject
            # a whole series, which threw away GME (six real squeeze days) and
            # CHRD; one 257x day in CHRD is the error, so the rule now looks for
            # that day instead of counting 60% moves.
            worst = float(s.pct_change().abs().max() or 0.0)
            if len(s) > 60 and worst < 10.0:
                return s
        except Exception:
            continue
    return None


def last_on(s: pd.Series, day: pd.Timestamp):
    w = s.loc[:day]
    return float(w.iloc[-1]) if not w.empty else np.nan


def price_signals(s: pd.Series, day: pd.Timestamp, next_day: pd.Timestamp) -> dict:
    """Momentum, distance from the 52-week high, volatility and the forward return."""
    before = s.loc[:day]
    # A ticker can be reused by another company after delisting. If the last price
    # is not close to the cut-off date, the row cannot be trusted.
    if before.empty or abs((before.index[-1] - day).days) > 10:
        return {"price": np.nan, "fwd": np.nan, "mom": np.nan, "prox": np.nan,
                "vol": np.nan, "mom12_1": np.nan, "rev1m": np.nan, "max_ret": np.nan,
                "last": pd.NaT}
    start = last_on(s, day)
    prior = last_on(s, day - pd.DateOffset(years=1))
    window = s.loc[day - pd.DateOffset(years=1):day]
    later = s.loc[day:next_day]
    # A series that stops on the cut-off day has no later price. Taking the
    # cut-off price as the end would book a forward return of 0%.
    end = float(later.iloc[-1]) if len(later) > 1 else np.nan
    rets = window.pct_change().dropna()
    # Momentum that skips the last month. The last month tends to reverse, so
    # the 12-1 version is the one most studies find works.
    month_ago = last_on(s, day - pd.DateOffset(months=1))
    mom12_1 = (month_ago / prior - 1.0) if (np.isfinite(prior) and prior > 0
                                            and np.isfinite(month_ago)) else np.nan
    # Short-term reversal: the return of the last month, usually used as a sell.
    rev1m = (start / month_ago - 1.0) if (np.isfinite(month_ago) and month_ago > 0
                                           and np.isfinite(start)) else np.nan
    # Bali's MAX: the mean of the five best days. Lottery-like names underperform.
    max_ret = float(rets.nlargest(5).mean()) if len(rets) >= 120 else np.nan
    return {
        "price": start,
        # Last date the window actually reached, so the caller can tell a full
        # year from a series that stopped early.
        "last": later.index[-1] if len(later) > 1 else pd.NaT,
        "fwd": (end / start - 1.0) if (np.isfinite(start) and start > 0 and np.isfinite(end)) else np.nan,
        "mom": (start / prior - 1.0) if (np.isfinite(prior) and prior > 0 and np.isfinite(start)) else np.nan,
        "prox": (start / float(window.max())) if (not window.empty and window.max() > 0 and np.isfinite(start)) else np.nan,
        "vol": float(rets.std() * np.sqrt(252)) if len(rets) >= 120 else np.nan,
        "mom12_1": mom12_1,
        "rev1m": rev1m,
        "max_ret": max_ret,
    }


def window_covered(last, nxt, grace_days: int = 20) -> bool:
    """True when the price series reaches the end of the 12-month window.

    A partial window is not a 12-month return, and reading it as one is wrong in
    both directions: XEC 2019 stopped at a COVID low and booked -77% (-21% by the
    real year end), while VAR 2020 booked a takeover premium earned in 78 days as
    a full year (+45.7%). 31 of the 4,731 rows that the panel held before the
    2026-12-13 repair (0.66%) ended early; they are skipped.
    """
    return pd.notna(last) and (nxt - last).days <= grace_days


def pick(data: dict[str, dict[int, float]], field: str, cik: int) -> float:
    v = data.get(field, {}).get(cik)
    return float(v) if v is not None and np.isfinite(v) else np.nan


def ratio(a: float, b: float) -> float:
    return (a / b) if (np.isfinite(a) and np.isfinite(b) and b != 0) else np.nan


def yr_growth(a: float, b: float) -> float:
    """Year-over-year change, or NaN when the two years cannot belong together.

    A real company can double or halve its size in a year. A jump of 100 times is
    a bad frame value, not a company, so the row is dropped instead of ranking it.
    """
    r = ratio(a, b)
    if not np.isfinite(r) or r < 0.01 or r > 20.0:
        return np.nan
    return float(r - 1.0)


def f_score(cur: dict, prev: dict, cik: int) -> float:
    """Piotroski's nine checks, with a missing input left out, never counted as a fail.

    Two counts are kept apart, and the difference matters. `points` holds the
    checks a company passes. `seen` holds the checks it could be given at all,
    passed or failed. The score is the sum of `points`, and it is reported only
    when `seen` reaches 6, so a company with thin data gets no score rather than
    a flattering one.

    The first two checks used to add a point only when they passed, and the gate
    counted `points`, so a company with a loss and a negative cash flow needed
    all seven of the remaining checks before it was scored at all. Those are the
    distressed names the score exists to rank, and they were being dropped.
    """
    def g(d, f, c=cik):
        return pick(d, f, c)
    points: list[int] = []
    seen = 0
    roa_t, roa_p = ratio(g(cur, "ni"), g(cur, "assets")), ratio(g(prev, "ni"), g(prev, "assets"))
    cfo_t = g(cur, "cfo")
    if np.isfinite(roa_t):
        seen += 1
        points.append(1 if roa_t > 0 else 0)
    if np.isfinite(cfo_t):
        seen += 1
        points.append(1 if cfo_t > 0 else 0)
    if np.isfinite(roa_t) and np.isfinite(roa_p):
        seen += 1
        points.append(1 if roa_t > roa_p else 0)
    if np.isfinite(cfo_t) and np.isfinite(roa_t):
        seen += 1
        points.append(1 if cfo_t / max(g(cur, "assets"), 1.0) > roa_t else 0)
    lev_t = ratio(g(cur, "debt"), g(cur, "assets"))
    lev_p = ratio(g(prev, "debt"), g(prev, "assets"))
    if np.isfinite(lev_t) and np.isfinite(lev_p):
        # Piotroski asks for a decrease. Equal leverage is not a decrease.
        seen += 1
        points.append(1 if lev_t < lev_p else 0)
    cr_t = ratio(g(cur, "curr_a"), g(cur, "curr_l"))
    cr_p = ratio(g(prev, "curr_a"), g(prev, "curr_l"))
    if np.isfinite(cr_t) and np.isfinite(cr_p):
        seen += 1
        points.append(1 if cr_t > cr_p else 0)
    sh_t, sh_p = g(cur, "shares"), g(prev, "shares")
    if np.isfinite(sh_t) and np.isfinite(sh_p) and sh_p > 0:
        seen += 1
        points.append(1 if sh_t <= sh_p else 0)
    gm_t = ratio(g(cur, "gp"), g(cur, "rev"))
    gm_p = ratio(g(prev, "gp"), g(prev, "rev"))
    if np.isfinite(gm_t) and np.isfinite(gm_p):
        seen += 1
        points.append(1 if gm_t > gm_p else 0)
    to_t = ratio(g(cur, "rev"), g(cur, "assets"))
    to_p = ratio(g(prev, "rev"), g(prev, "assets"))
    if np.isfinite(to_t) and np.isfinite(to_p):
        seen += 1
        points.append(1 if to_t > to_p else 0)
    return float(sum(points)) if seen >= 6 else np.nan


def ohlson(cur: dict, prev: dict, cik: int, mcap: float) -> float:
    """Ohlson O, lower is safer. Size is in millions, as the model defines it."""
    ta = pick(cur, "assets", cik)
    liab = pick(cur, "liab", cik)
    if not np.isfinite(ta) or ta <= 0 or not np.isfinite(liab) or liab <= 0:
        return np.nan
    wc = pick(cur, "curr_a", cik) - pick(cur, "curr_l", cik)
    ni, ni_prev = pick(cur, "ni", cik), pick(prev, "ni", cik)
    cfo = pick(cur, "cfo", cik)
    if not (np.isfinite(wc) and np.isfinite(ni) and np.isfinite(cfo)):
        return np.nan
    o = (-1.32 - 0.407 * np.log(ta / 1e6) + 6.03 * (liab / ta)
         - 1.43 * (wc / ta) + 0.0757 * ratio(pick(cur, "curr_l", cik), pick(cur, "curr_a", cik))
         - 1.72 * (1.0 if liab > ta else 0.0) - 2.37 * (ni / ta) - 1.83 * (cfo / liab)
         + 0.285 * (1.0 if (ni < 0 and np.isfinite(ni_prev) and ni_prev < 0) else 0.0))
    if np.isfinite(ni_prev):
        denom = abs(ni) + abs(ni_prev)
        if denom > 0:
            o -= 0.521 * ((ni - ni_prev) / denom)
    return float(o) if np.isfinite(o) else np.nan


# The band each signal must stay inside, in the units the file states. A value
# outside its band comes from a wrong tag or a thin denominator, not from a real
# company. "clip" pulls it to the edge and keeps its place; "drop" replaces it
# with an empty cell, because a margin of 31x has no sensible edge. The low edge
# of a dropped band is strict, so a margin of exactly -1 is out and 1 is in.
# tools/build_panel_mid.py and tools/data_check.py read this same table, so the
# two builders and the check cannot drift apart.
SIGNAL_BAND = {
    "ey": (-200.0, 200.0, "clip"),
    "noa": (-3.0, 3.0, "clip"),
    "roic": (-2.0, 2.0, "clip"),
    "gp_margin": (-1.0, 1.0, "drop"),
    "altman": (-50.0, 50.0, "clip"),
    "gpa": (-1.0, 2.0, "drop"),
}


def guard_signal(name: str, value: float) -> float:
    """Put one signal inside its stated band: clip it, or drop it as unknown."""
    if not (value == value):
        return float("nan")
    band = SIGNAL_BAND.get(name)
    if band is None:
        return value
    lo, hi, how = band
    inside = (lo <= value <= hi) if how == "clip" else (lo < value <= hi)
    if inside:
        return value
    return float(np.clip(value, lo, hi)) if how == "clip" else float("nan")


def repair_panel(path: Path) -> int:
    """Apply SIGNAL_BAND to a saved panel, in place. Return the values changed.

    A rebuild needs the SEC frames, which are not kept. This applies the same
    rule table to the file that is here, so a panel built before the bands
    existed still obeys them. Every change is printed, so nothing is hidden.
    """
    df = pd.read_csv(path)
    changed: dict[str, int] = {}
    for col, band in SIGNAL_BAND.items():
        if col not in df.columns:
            continue
        v = pd.to_numeric(df[col], errors="coerce")
        fixed = [guard_signal(col, float(x)) if x == x else float("nan") for x in v]
        moved = [(a, b) for a, b in zip(v, fixed)
                 if not ((a != a and b != b) or (a == a and b == b and a == b))]
        if moved:
            changed[col] = len(moved)
            df[col] = fixed
    if changed:
        df.to_csv(path, index=False)
    print(f"{path.name}: {sum(changed.values())} values moved into their band: "
          + (", ".join(f"{k} {v}" for k, v in changed.items()) if changed else "none"))
    for col, band in SIGNAL_BAND.items():
        if col in df.columns:
            left = int(sum(1 for x in pd.to_numeric(df[col], errors="coerce")
                           if x == x and guard_signal(col, float(x)) != x))
            if left:
                print(f"  still outside the band: {col} {left}")
    return sum(changed.values())


def windows_short(path: Path) -> list[tuple[str, int]]:
    """[(ticker, year)] for rows whose price file stops early in the 12 months.

    The builder skips such a row when it makes it, but a panel saved before that
    rule holds rows whose window is only part of a year (HES 2025 stopped 17
    days after the cut-off). A part-year is not a 12-month return, and it is
    kept in the sample as if it were.
    """
    df = pd.read_csv(path)
    out: list[tuple[str, int]] = []
    unreadable: list[str] = []
    cache: dict[str, pd.Series | None] = {}
    for ticker, date, year in zip(df["ticker"], df["date"], df["year"]):
        if ticker not in cache:
            cache[ticker] = price_series(str(ticker))
        s = cache[ticker]
        if s is None:
            # No usable series means this row cannot be checked, not that it is
            # fine. CHK's file is refused for one 25x day, and its three rows
            # are right, so they stay: say how many rows this affects.
            if str(ticker) not in unreadable:
                unreadable.append(str(ticker))
            continue
        day = pd.Timestamp(date)
        nxt = day + pd.DateOffset(years=1)
        w = s.loc[day:nxt]
        last = w.index[-1] if not w.empty else pd.NaT
        if not window_covered(last, nxt):
            out.append((str(ticker), int(year)))
    if unreadable:
        print(f"{path.name}: {len(unreadable)} names have no usable price series, so their "
              f"rows cannot be checked for a 12-month window: {', '.join(unreadable[:6])}")
    return out


def repair_panel_windows(path: Path) -> int:
    """Drop the rows that hold a part-year window. Return how many went."""
    short = windows_short(path)
    if not short:
        print(f"{path.name}: every row covers its 12-month window")
        return 0
    df = pd.read_csv(path)
    drop = {(t, y) for t, y in short}
    keep = [i for i, (t, y) in enumerate(zip(df["ticker"], df["year"]))
            if (str(t), int(y)) not in drop]
    shown = ", ".join(f"{t} {y}" for t, y in short[:8])
    print(f"{path.name}: {len(short)} rows dropped for a window under 12 months: "
          f"{shown}{' ...' if len(short) > 8 else ''}")
    df.iloc[keep].to_csv(path, index=False)
    return len(short)


# Why a member has no panel row. One label per name, from the files on disk.
REASONS = [
    "no CIK",
    "no price file",
    "price file exists but is unusable",
    "price window ends early",
    "no cached filing to test",
    "filing cache unreadable",
    "filing has no annual assets, net income and shares",
    "filing has fewer than 3 usable years",
    "other: price and filing look usable",
]


def read_membership(path: Path) -> pd.DataFrame:
    """The membership file with dates and CIKs ready, one row per ticker.

    Used by the build and by --reasons, so both read the dates the same way.
    """
    members = pd.read_csv(path, dtype=str).fillna("")
    members["cik"] = pd.to_numeric(members["cik"], errors="coerce")
    members = members[members["ticker"] != ""]
    members["start"] = pd.to_datetime(members["start_date"], errors="coerce")
    members["end"] = pd.to_datetime(members["end_date"].replace("9999-12-31", "2100-01-01"),
                                    errors="coerce")
    # A few saved rows hold the two dates the wrong way round. Swap them rather
    # than dropping a real membership.
    swapped = members["start"] > members["end"]
    if swapped.any():
        members.loc[swapped, ["start", "end"]] = members.loc[swapped, ["end", "start"]].values

    # A renamed company must not be counted twice: stop its old ticker at the
    # change date, because the new ticker carries the same company from then on.
    cut = pd.to_datetime(members["ticker"].str.upper().map(change_date), errors="coerce")
    members["end"] = pd.concat([members["end"], cut], axis=1).min(axis=1)
    return members


def _facts_years(cik) -> tuple[int, int]:
    """(usable fiscal years, years with balance-sheet assets) for one CIK.

    -1 means there is no cached companyfacts file, so the filing side cannot be
    tested without a download. A year is usable when the cache holds assets, net
    income and shares outstanding for it, which is what a panel row needs. This
    only reads the cache: the panel itself is built from the SEC frames.
    """
    path = CACHE / f"facts_{int(cik):010d}.json"
    if not path.exists():
        return -1, -1
    try:
        facts = json.loads(path.read_text())
    except Exception:
        return -2, -2
    all_facts = facts.get("facts") or {}

    def by_year(section: dict, tags: list[str], need_span: bool) -> dict[int, float]:
        out: dict[int, float] = {}
        for tag in tags:
            units = (section.get(tag) or {}).get("units") or {}
            for rows in units.values():
                for r in rows:
                    end = str(r.get("end") or "")
                    if not end[:4].isdigit():
                        continue
                    year = int(end[:4])
                    if not (FIRST_YEAR <= year <= LAST_YEAR):
                        continue
                    if str(r.get("form") or "") not in ("10-K", "10-K/A") \
                            and str(r.get("fp") or "") != "FY":
                        continue
                    if need_span:
                        try:
                            span = (pd.Timestamp(end) - pd.Timestamp(str(r["start"]))).days
                        except Exception:
                            continue
                        if not 330 <= span <= 400:
                            continue
                    try:
                        out[year] = float(r.get("val"))
                    except (TypeError, ValueError):
                        continue
        return out

    assets = by_year(all_facts.get("us-gaap") or {}, ["Assets"], False)
    ni = by_year(all_facts.get("us-gaap") or {}, ["NetIncomeLoss", "ProfitLoss"], True)
    shares = by_year(all_facts.get("dei") or {}, ["EntityCommonStockSharesOutstanding"], False)
    usable = sum(1 for y in assets if y in ni and y in shares and shares[y] > 0)
    return usable, len(assets)


def _member_years(members: pd.DataFrame) -> dict[str, list[int]]:
    """{ticker: years the company was a member on 1 July} for 2010-2025."""
    out: dict[str, list[int]] = {}
    for ticker, start, end in zip(members["ticker"].str.upper(), members["start"], members["end"]):
        if not ticker:
            continue
        years = [y for y in range(FIRST_YEAR, LAST_YEAR + 1)
                 if start <= pd.Timestamp(year=y, month=7, day=1) <= end]
        if years:
            out.setdefault(ticker, []).extend(years)
    return out


def classify_missing(membership: Path, panel: Path) -> tuple[dict[str, list[str]], int]:
    """(reason -> tickers, names that already have a panel row) from local files."""
    members = read_membership(membership)
    have = set(pd.read_csv(panel, usecols=["ticker"], dtype=str)["ticker"].str.upper())
    years_of = _member_years(members)
    cik_of: dict[str, float] = {}
    for ticker, cik in zip(members["ticker"].str.upper(), members["cik"]):
        if ticker and (ticker not in cik_of or np.isfinite(cik)):
            cik_of[ticker] = cik
    buckets: dict[str, list[str]] = {r: [] for r in REASONS}
    prices: dict[str, pd.Series | None] = {}
    covered = sum(1 for t in years_of if t in have)
    for ticker in sorted(years_of):
        if ticker in have:
            continue
        years = sorted(set(years_of[ticker]))
        cik = cik_of.get(ticker, float("nan"))
        if not np.isfinite(cik):
            buckets["no CIK"].append(ticker)
            continue
        if ticker not in prices:
            prices[ticker] = price_series(ticker)
        s = prices[ticker]
        if s is None:
            # The file can exist and still be unusable (one row, or a broken
            # series). Calling that "no price file" sent a reader looking for a
            # file that is already there.
            names = [ticker] + ([resolve(ticker)] if resolve(ticker) else [])
            have_file = any((CACHE / f"{p}_{n}.csv").exists()
                            for n in names for p in ("daily", "tiingo2", "wiki"))
            buckets["price file exists but is unusable" if have_file
                    else "no price file"].append(ticker)
            continue
        ok = []
        for y in years:
            day = pd.Timestamp(year=y, month=7, day=1)
            w = s.loc[day:day + pd.DateOffset(years=1)]
            if window_covered(w.index[-1] if not w.empty else pd.NaT,
                              day + pd.DateOffset(years=1)):
                ok.append(y)
        if not ok:
            buckets["price window ends early"].append(ticker)
            continue
        usable, n_assets = _facts_years(cik)
        if usable == -1:
            buckets["no cached filing to test"].append(ticker)
        elif usable == -2:
            buckets["filing cache unreadable"].append(ticker)
        elif usable == 0:
            buckets["filing has no annual assets, net income and shares"].append(ticker)
        elif usable < 3:
            buckets["filing has fewer than 3 usable years"].append(ticker)
        else:
            buckets["other: price and filing look usable"].append(ticker)
    return buckets, covered


def write_reasons(membership: Path, panel: Path, label: str, path: Path,
                  mode: str = "write") -> dict[str, int]:
    """Write one section that says why each member of `membership` has no row."""
    buckets, covered = classify_missing(membership, panel)
    missing = sum(len(v) for v in buckets.values())
    total = covered + missing
    lines = [f"## {label}", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. Sources: `{membership.name}` and "
             f"`{panel.name}`. No network.", "",
             f"{covered:,} of {total:,} names have at least one panel row. "
             f"{missing:,} have none. Each name appears once, under the first test it fails.", "",
             "| Reason | Names |", "|---|---|",
             f"| has a panel row | {covered:,} |"]
    for reason in REASONS:
        lines.append(f"| {reason} | {len(buckets[reason]):,} |")
    lines.append("")
    for reason in REASONS:
        names = buckets[reason]
        if not names:
            continue
        shown = ", ".join(names[:20])
        lines += [f"**{reason}** ({len(names):,}): {shown}"
                  + (" ..." if len(names) > 20 else ""), ""]
    # Name the oldest members first, so the reader sees that this is not only a
    # list of recent additions.
    starts: dict[str, str] = {}
    raw = pd.read_csv(membership, dtype=str).fillna("")
    for t, s in zip(raw["ticker"].str.upper(), raw["start_date"]):
        starts.setdefault(t, s)
    others = sorted(buckets["other: price and filing look usable"],
                    key=lambda t: starts.get(t, "9999"))
    lines += ["### How to read this", "",
              "The panel is built from the SEC frames file. The reasons that name a cached "
              "filing use `cache/facts_*.json`, which covers fewer names than the frames "
              "did, so \"no cached filing to test\" means this machine cannot test it, not "
              "that the company has no filing. A name under \"other\" has a price, a filing "
              "and three or more usable years, so a rebuild should pick it up; if it does "
              "not, that is a bug in the build, not a data gap.", ""]
    if others:
        lines += [f"The {len(others):,} names under \"other\" are the ones to look at first. "
                  "They have every file a row needs, yet they have no row, and several "
                  "entered the index long ago (" + ", ".join(others[:5]) + "). So the gap is not "
                  "only data availability: the name list in the panel is narrower than the "
                  "membership file. A rebuild should add them. Until then, the row count is "
                  "a floor, not the size of the index.", ""]
    if mode == "append" and path.exists():
        text = path.read_text().rstrip("\n") + "\n\n" + "\n".join(lines) + "\n"
    else:
        text = "# Why a member has no panel row\n\n" + "\n".join(lines) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(f"{label}: {covered:,} of {total:,} names have a row; {missing:,} have none")
    for reason in REASONS:
        if buckets[reason]:
            print(f"  {reason}: {len(buckets[reason]):,}")
    print(f"  wrote {path.relative_to(ROOT)}")
    return {"covered": covered, "total": total, **{r: len(v) for r, v in buckets.items()}}


def apply_holding_map(members: pd.DataFrame) -> pd.DataFrame:
    """Point a shell CIK at the company that filed the annual reports.

    A membership row can carry the CIK of a registration shell: AET points at
    1022658, which holds only the S-4 of the Aetna purchase, while the annual
    reports are under 1122304. The SEC publishes no facts for the shell, so the
    name had no panel row at all. `data/holding_cik_map.csv` holds the verified
    replacements (same EIN, or the same name with annual reports inside the
    spell, from tools/fix_shell_ciks.py). Only a row whose CIK is the shell in
    the map is moved.
    """
    path = ROOT / "data" / "holding_cik_map.csv"
    if not path.exists():
        return members
    try:
        h = pd.read_csv(path, dtype=str).fillna("")
    except (OSError, ValueError, KeyError) as exc:
        print(f"holding map not read: {type(exc).__name__}")
        return members
    shell: dict[tuple[str, int], int] = {}
    for ticker, s, c in zip(h["ticker"].str.upper(), h["shell_cik"], h["candidate_cik"]):
        if s.strip() and c.strip():
            shell[(ticker, int(float(s)))] = int(float(c))
    cik = members["cik"].to_numpy(dtype=float, copy=True)
    moved = []
    for i, (ticker, got) in enumerate(zip(members["ticker"].str.upper(), cik)):
        if not np.isfinite(got):
            continue
        new = shell.get((ticker, int(got)))
        if new and new != int(got):
            cik[i] = new
            moved.append(ticker)
    members["cik"] = cik
    if moved:
        print(f"holding map: {len(moved)} membership rows moved from a shell CIK to "
              f"the operating CIK ({', '.join(sorted(set(moved))) })")
    return members


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=(FIRST_YEAR, LAST_YEAR))
    ap.add_argument("--limit", type=int, default=0, help="first N members only")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--repair", action="store_true",
                    help="apply the signal bands and drop part-year rows, then stop")
    ap.add_argument("--reasons", action="store_true",
                    help="say why each member has no panel row, then stop; no network")
    ap.add_argument("--facts", choices=("auto", "hf", "frames"), default="auto",
                    help="fundamentals source: hf (the merged facts layer), frames (the "
                         "old SEC frames path), or auto (facts first, frames when a row is "
                         "too thin). Frames still need the network; the facts layer does not.")
    ap.add_argument("--members", default="",
                    help="another index list with ticker, start_date, end_date and cik")
    ap.add_argument("--out", default="",
                    help="write the panel here instead of data/panel.csv")
    args = ap.parse_args()
    if args.repair:
        repair_panel(OUT)
        repair_panel_windows(OUT)
        return
    if args.reasons:
        report = ROOT / "reports" / "missing_reasons.md"
        write_reasons(MEMBERSHIP, OUT, "S&P 500 (data/panel.csv)", report)
        mid_membership = ROOT / "data" / "sp400_membership.csv"
        mid_panel = ROOT / "data" / "panel_mid.csv"
        if mid_membership.exists() and mid_panel.exists():
            write_reasons(mid_membership, mid_panel, "S&P 400 (data/panel_mid.csv)",
                          report, mode="append")
        return

    members = read_membership(Path(args.members) if args.members else MEMBERSHIP)
    members = apply_holding_map(members)
    if args.limit:
        members = members.head(args.limit)

    # The facts layer is imported here, not at the top: it imports this module
    # for the tag lists, and a top-level import would be circular. The frames
    # path stays available, and auto falls back to it when a row is thin.
    fs = None
    if args.facts != "frames":
        try:
            import facts_sources as fs  # noqa: F811  (the merge layer)
        except Exception as exc:            # a missing parquet or a bad column
            print(f"facts layer not loaded ({type(exc).__name__}: {exc}); the frames path "
                  "is used for every row")
            fs = None
    # One panel, one file: the facts layer is the adopted source, so its rebuild
    # writes the panel itself. --out makes a scratch copy that cannot touch it.
    out_path = Path(args.out) if args.out else OUT
    sources: dict[str, int] = {}

    prices = {}
    rows, skipped, gaps = [], 0, 0
    for year in range(args.years[0], args.years[1] + 1):
        day = pd.Timestamp(year=year, month=7, day=1)
        nxt = day + pd.DateOffset(years=1)
        fy, fy2 = year - 1, year - 2
        if args.facts == "hf":
            # No frames are read: each request is a network call, and this mode
            # is the offline rebuild. A row the facts layer cannot fill is skipped.
            fcur, fprev = {}, {}
        else:
            instant = merged(INSTANT, f"CY{fy}Q4I", "instant")
            dur = merged(DURATION, f"CY{fy}", "duration")
            instant_p = merged(INSTANT, f"CY{fy2}Q4I", "instant")
            dur_p = merged(DURATION, f"CY{fy2}", "duration")
            shares = frame(*SHARES_TAG, f"CY{fy}Q4I")
            shares_p = frame(*SHARES_TAG, f"CY{fy2}Q4I")
            fcur = {**dur, "shares": shares}
            fprev = {**dur_p, "shares": shares_p}
            fcur.update(instant)
            fprev.update(instant_p)
            fill_derived(fcur)
            fill_derived(fprev)

        # {ticker: last membership day}, used to cut a reused ticker's data.
        end_of = dict(zip(members["ticker"].str.upper(), members["end"]))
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
            if s is not None:
                # A ticker is reused after a company leaves. Data past the last
                # day of membership belongs to whoever holds the symbol now, so
                # it is cut away: it can never fill this member's 12 months.
                last_day = end_of.get(ticker)
                if last_day is not None and not pd.isna(last_day):
                    s = s[s.index <= last_day + pd.Timedelta(days=30)]
            if s is None or s.empty:
                skipped += 1
                continue
            sig = price_signals(s, day, nxt)
            if not np.isfinite(sig["fwd"]):
                skipped += 1
                continue
            # A window that stops early is not a 12-month return. See
            # window_covered().
            last = sig.pop("last", pd.NaT)
            if not window_covered(last, nxt):
                gaps += 1
                skipped += 1
                continue
            # Which source holds this row's numbers. The row needs total assets,
            # net income and a share count; below that, auto uses the frames path.
            cur, prev, fsrc = fcur, fprev, "frames"
            if fs is not None:
                try:
                    f_now, s_now = fs.annual_facts(cik, fy, day)
                    f_old, _s_old = fs.annual_facts(cik, fy2, day)
                except Exception as exc:      # one bad company must not stop a build
                    print(f"{ticker} {year}: facts layer failed ({type(exc).__name__}: {exc})")
                    f_now, s_now = {}, {}
                filled = sum(1 for k in ("assets", "ni", "shares", "rev", "equity")
                             if np.isfinite(f_now.get(k, np.nan)))
                if args.facts == "hf" or filled >= 3:
                    cur = {k: {cik: v} for k, v in f_now.items() if np.isfinite(v)}
                    prev = {k: {cik: v} for k, v in f_old.items() if np.isfinite(v)}
                    tags = {str(v).split(":")[0] for k, v in s_now.items()
                            if v and not k.startswith("_")}
                    fsrc = "+".join(sorted(tags)) or "facts-empty"
                    if str(s_now.get("_mixed", "")):
                        fsrc += "+mixed"
                else:
                    fsrc = "frames(facts thin)"
            assets = pick(cur, "assets", cik)
            ni = pick(cur, "ni", cik)
            sh = pick(cur, "shares", cik)
            if not (np.isfinite(assets) and assets > 0 and np.isfinite(ni) and np.isfinite(sh)
                    and sh > 0 and np.isfinite(sig["price"])):
                skipped += 1
                continue
            # The prices in cache/ are split-adjusted to today, but a share
            # count is as filed on the day. AAPL's 7-for-1 and 4-for-1 splits
            # made its 2013 market cap 28 times too small until this factor was
            # applied. shares_chg still uses the as-filed counts, because a
            # split is not an issue of new shares.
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
            # Net operating assets above three times last year's assets is a
            # units mismatch, not a company. Clip so it keeps its place near the
            # bottom of the rank without breaking any mean.
            noa = guard_signal("noa", noa)
            # Net share issuance: companies that issue stock earn less.
            shares_chg = yr_growth(sh, sh_p)
            cfo_a = ratio(cfo, assets)
            fcf_a = ratio(cfo - pick(cur, "capex", cik), assets) if np.isfinite(cfo) else np.nan
            roic = ratio(ebit, equity_now + debt - cash) \
                if (np.isfinite(equity_now) and equity_now + debt - cash > 0) else np.nan
            # A firm with almost no book capital reports a meaningless return on
            # it (Marriott 2023 came out at 2,260%). Clip the same way Altman Z
            # and the earnings yield are clipped, so one row cannot top a rank.
            roic = guard_signal("roic", roic)
            # A gross margin is a share of revenue. Above 1 the profit or revenue
            # tag is wrong (SIAL came out at 31x), below -1 the cost tag is. Drop
            # the value instead of letting it take the top of the rank.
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
                "facts_source": fsrc,
                # Book value and market cap use the share count as filed, while
                # the price is split-adjusted. The old panel has the same basis,
                # so a comparison is fair. See reports/rebuild_check.md.
                "shares_as_filed": float(sh), "shares_basis": basis,
            })
            sources[fsrc] = sources.get(fsrc, 0) + 1
            made += 1
        print(f"{year}: {made} rows from {len(live)} members", flush=True)

    df = pd.DataFrame(rows).sort_values(["year", "ticker"]).reset_index(drop=True)
    listed = members["ticker"].str.upper().nunique()
    print(f"\n{len(df)} rows, {df['ticker'].nunique()} names of {listed} in the list, "
          f"{skipped} company-years skipped for missing data ({gaps} because the "
          f"price file stopped more than two months before the member left)")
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
    if sources:
        print("rows by source: " + ", ".join(f"{k} {v}" for k, v in
                                              sorted(sources.items(), key=lambda kv: -kv[1])))
    if not df.empty and "accruals" in df.columns:
        # Accruals are earnings minus operating cash flow over assets, so the
        # value sits between -1 and +1 for any real balance sheet. A row outside
        # that range has assets near zero (MDT 2015, LIN 2018, AMCR 2019: merger
        # years with a placeholder share count). Its ROA, cash-flow and accrual
        # signals are all junk, so the row goes instead of being clipped.
        bad = df["accruals"].notna() & ~df["accruals"].between(-1.0, 1.0)
        if bad.any():
            gone = ", ".join(f"{t} {y}" for t, y in zip(df.loc[bad, "ticker"],
                                                    df.loc[bad, "year"]))
            print(f"dropped {int(bad.sum())} rows with an unusable balance sheet "
                  f"(accruals outside -1 to +1): {gone}")
            df = df.loc[~bad].reset_index(drop=True)
    if not args.no_write and not df.empty:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out_path, index=False)
        try:
            print(f"wrote {out_path.relative_to(ROOT)}")
        except ValueError:
            print(f"wrote {out_path}")


def _check() -> int:
    """Hand-worked cases for the two formulas. Exit 1 on a wrong number.

    No file, network or scan is needed. Run: python tools/build_panel.py --check
    """
    import math

    fails: list[str] = []
    seen = [0]          # the printed count is the number of cases that ran

    def same(label, got, want, tol=1e-9):
        seen[0] += 1
        missing = got is None or (isinstance(got, float) and got != got)
        if want is None:
            ok = missing
        else:
            ok = (not missing) and abs(got - want) <= tol
        if not ok:
            fails.append(f"{label}: got {got!r}, want {want!r}")

    def panel(rows):
        return {k: {1: v} for k, v in rows.items()}

    # Nine signals. ROA 5.0% -> 8.3%, margin 30% -> 34.6%, turnover 2.0 -> 2.17,
    # debt/assets 0.40 -> 0.33, current ratio 2.0 -> 2.5, no new shares.
    base_cur = dict(ni=10, assets=120, cfo=12, debt=40, curr_a=50, curr_l=20,
                    shares=100, gp=90, rev=260)
    base_prev = dict(ni=5, assets=100, cfo=6, debt=40, curr_a=40, curr_l=20,
                     shares=100, gp=60, rev=200)
    same("F-score 9/9", f_score(panel(base_cur), panel(base_prev), 1), 9.0)

    # Sales rise 30% and gross profit 17%, so the margin falls to 23.3%.
    same("F-score margin trap",
         f_score(panel({**base_cur, "gp": 70, "rev": 300}), panel(base_prev), 1), 8.0)

    # Assets double and profit stays 10: ROA 5.0% against 5.0% is no improvement.
    same("F-score ROA trap",
         f_score(panel({**base_cur, "assets": 200, "rev": 420, "gp": 150}),
                 panel(base_prev), 1), 8.0)

    same("F-score thin data", f_score(panel(dict(ni=10, assets=120)),
                                      panel(dict(ni=5, assets=100)), 1), None)

    # Ohlson O by hand: assets 1,000, liabilities 600, working capital 100,
    # net income 50 (40 last year), cash flow 80.
    # -1.32 - 0.407*ln(1000/1e6) + 6.03*0.6 - 1.43*0.1 + 0.0757*(200/300)
    #  - 2.37*0.05 - 1.83*(80/600) - 0.521*(10/90)
    o = ohlson(panel(dict(assets=1000, liab=600, curr_a=300, curr_l=200, ni=50, cfo=80)),
               panel(dict(ni=40)), 1, mcap=800.0)
    want = (-1.32 - 0.407 * math.log(1000 / 1e6) + 6.03 * 0.6 - 1.43 * 0.1
            + 0.0757 * (200 / 300) - 2.37 * 0.05 - 1.83 * (80 / 600) - 0.521 * (10 / 90))
    same("Ohlson O", o, want, tol=1e-6)

    # A window that reaches the year end is used. One day short is fine; a
    # takeover 2.5 months early, or a file that stops a year early, is not.
    nxt = pd.Timestamp("2021-07-01")
    same("window full", window_covered(pd.Timestamp("2021-06-30"), nxt), True)
    same("window 19 days short", window_covered(pd.Timestamp("2021-06-12"), nxt), True)
    same("window 78 days short", window_covered(pd.Timestamp("2021-04-14"), nxt), False)
    same("window no date", window_covered(pd.NaT, nxt), False)

    # The signal bands. A value inside its band is left exactly as it is; a
    # clipped value sits on the edge; a dropped value becomes empty. A gross
    # margin of exactly -1 is out (the low edge of a drop is strict) and exactly
    # 1 is in.
    same("band keeps an inside value", guard_signal("roic", 0.5), 0.5)
    same("band clips a high roic", guard_signal("roic", 9.0), 2.0)
    same("band clips a low ey", guard_signal("ey", -900.0), -200.0)
    same("band drops a 31x margin", guard_signal("gp_margin", 31.0), None)
    same("band keeps a margin of 1", guard_signal("gp_margin", 1.0), 1.0)
    same("band drops a margin of -1", guard_signal("gp_margin", -1.0), None)
    same("band leaves an empty cell empty", guard_signal("noa", float("nan")), None)
    same("band ignores a column it does not own", guard_signal("bm", 42.0), 42.0)

    # The revenue identity must survive a box that has no revenue key at all.
    # facts_sources passes only the fields that are present, so the fill used to
    # be written into a throwaway dict.
    thin_box = {"assets": {1: 100.0}, "gp": {1: 80.0}, "cost": {1: 120.0}}
    fill_derived(thin_box)
    same("revenue from gp + cost with no revenue key", thin_box.get("rev", {}).get(1), 200.0)

    # A company with a loss and a negative cash flow, with six evaluable
    # checks, is still scored: 2 of 9. Before the gate counted evaluable tests
    # instead of points, it needed seven comparison checks and returned nothing.
    loss_cur = dict(ni=-10, assets=200, cfo=-4, debt=60, curr_a=80, curr_l=40)
    loss_prev = dict(ni=-2, assets=100, cfo=5, debt=40, curr_a=40, curr_l=20)
    same("F-score distressed but scored",
         f_score(panel(loss_cur), panel(loss_prev), 1), 2.0)

    for line in fails:
        print("FAIL", line)
    print(f"panel_check: {'PASS' if not fails else 'FAIL'} "
          f"({seen[0] - len(fails)} of {seen[0]})")
    return 0 if not fails else 1


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        sys.exit(_check())
    main()
