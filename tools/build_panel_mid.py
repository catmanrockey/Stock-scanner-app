#!/usr/bin/env python3
"""Build data/panel.csv: one row per company-year, for every S&P 500 member.

The number a screen would see on July 1 of a year, plus the return over the next
twelve months. Delisted members are included. A price file that stops more
than 20 days before the year end is skipped, because a part-year is not a
12-month return; the loss is not invented from a shorter window.

Fundamentals come from the SEC XBRL "frames" API: one request returns a tag for
every company in one period, which is far lighter than a companyfacts file per
name. Responses are cache in a temporary folder (PANEL_FRAME_DIR), because they
are large and easy to fetch again.

Usage:
    python3 tools/build_panel.py                  # years 2010-2025
    python3 tools/build_panel.py --years 2014 2016
    python3 tools/build_panel.py --limit 40       # first 40 names, quick check
    python3 tools/build_panel.py --no-write       # print the summary only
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

# One window rule for both builders: a part-year is not a 12-month return.
from build_panel import window_covered  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "data" / "sp400_membership.csv"
OUT = ROOT / "data" / "panel_mid.csv"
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
            "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "gp": ["GrossProfit"],
    # Gross profit is filled as revenue minus cost when the tag is missing.
    "cost": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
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
    rev = fields.get("rev", {})
    cost = fields.get("cost", {})
    gp = fields.setdefault("gp", {})
    for cik, r in rev.items():
        c = cost.get(cik)
        if cik not in gp and c is not None and np.isfinite(r) and np.isfinite(c):
            gp[cik] = r - c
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
    for name in (f"daily_{ticker}.csv", f"tiingo2_{ticker}.csv"):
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
            # A series with many 60%+ daily jumps is a reused ticker or a broken
            # feed, not a company. One jump can be a reverse split; five cannot.
            jumps = int((s.pct_change().abs() > 0.6).sum())
            if len(s) > 60 and jumps <= 5:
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
                "vol": np.nan, "mom12_1": np.nan, "rev1m": np.nan, "max_ret": np.nan}
    start = last_on(s, day)
    prior = last_on(s, day - pd.DateOffset(years=1))
    window = s.loc[day - pd.DateOffset(years=1):day]
    later = s.loc[day:next_day]
    end = float(later.iloc[-1]) if not later.empty else np.nan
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
    # A series that stops before the 12-month mark is not a 12-month return.
    # Same rule and same trap as build_panel.py (XEC 2019, VAR 2020).
    if not later.empty and not window_covered(later.index[-1], next_day):
        end = np.nan
    return {
        "price": start,
        "fwd": (end / start - 1.0) if (np.isfinite(start) and start > 0 and np.isfinite(end)) else np.nan,
        "mom": (start / prior - 1.0) if (np.isfinite(prior) and prior > 0 and np.isfinite(start)) else np.nan,
        "prox": (start / float(window.max())) if (not window.empty and window.max() > 0 and np.isfinite(start)) else np.nan,
        "vol": float(rets.std() * np.sqrt(252)) if len(rets) >= 120 else np.nan,
        "mom12_1": mom12_1,
        "rev1m": rev1m,
        "max_ret": max_ret,
    }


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
    """Piotroski's nine checks, with a missing input left out, never counted as a fail."""
    def g(d, f, c=cik):
        return pick(d, f, c)
    checks = []
    roa_t, roa_p = ratio(g(cur, "ni"), g(cur, "assets")), ratio(g(prev, "ni"), g(prev, "assets"))
    cfo_t = g(cur, "cfo")
    if np.isfinite(roa_t) and roa_t > 0:
        checks.append(1)
    if np.isfinite(cfo_t) and cfo_t > 0:
        checks.append(1)
    if np.isfinite(roa_t) and np.isfinite(roa_p):
        checks.append(1 if roa_t > roa_p else 0)
    if np.isfinite(cfo_t) and np.isfinite(roa_t):
        checks.append(1 if cfo_t / max(g(cur, "assets"), 1.0) > roa_t else 0)
    lev_t = ratio(g(cur, "debt"), g(cur, "assets"))
    lev_p = ratio(g(prev, "debt"), g(prev, "assets"))
    if np.isfinite(lev_t) and np.isfinite(lev_p):
        # A decrease only: equal leverage is not an improvement (Piotroski).
        checks.append(1 if lev_t < lev_p else 0)
    cr_t = ratio(g(cur, "curr_a"), g(cur, "curr_l"))
    cr_p = ratio(g(prev, "curr_a"), g(prev, "curr_l"))
    if np.isfinite(cr_t) and np.isfinite(cr_p):
        checks.append(1 if cr_t > cr_p else 0)
    sh_t, sh_p = g(cur, "shares"), g(prev, "shares")
    if np.isfinite(sh_t) and np.isfinite(sh_p) and sh_p > 0:
        checks.append(1 if sh_t <= sh_p else 0)
    gm_t = ratio(g(cur, "gp"), g(cur, "rev"))
    gm_p = ratio(g(prev, "gp"), g(prev, "rev"))
    if np.isfinite(gm_t) and np.isfinite(gm_p):
        checks.append(1 if gm_t > gm_p else 0)
    to_t = ratio(g(cur, "rev"), g(cur, "assets"))
    to_p = ratio(g(prev, "rev"), g(prev, "assets"))
    if np.isfinite(to_t) and np.isfinite(to_p):
        checks.append(1 if to_t > to_p else 0)
    return float(sum(checks)) if len(checks) >= 6 else np.nan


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs=2, type=int, default=(FIRST_YEAR, LAST_YEAR))
    ap.add_argument("--limit", type=int, default=0, help="first N members only")
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args()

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

    # A renamed company must not be counted twice under two symbols.
    cut = pd.to_datetime(members["ticker"].str.upper().map(change_date), errors="coerce")
    members["end"] = pd.concat([members["end"], cut], axis=1).min(axis=1)

    prices = {}
    rows, skipped = [], 0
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
            assets = pick(cur, "assets", cik)
            ni = pick(cur, "ni", cik)
            sh = pick(cur, "shares", cik)
            if not (np.isfinite(assets) and assets > 0 and np.isfinite(ni) and np.isfinite(sh)
                    and sh > 0 and np.isfinite(sig["price"])):
                skipped += 1
                continue
            mcap = sh * sig["price"]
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
            if np.isfinite(ey_val):
                ey_val = float(np.clip(ey_val, -200.0, 200.0))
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
            debt_p = np.nansum([pick(prev, "debt", cik), pick(prev, "debt_cur", cik)]) or 0.0
            equity_now = pick(cur, "equity", cik)
            # Asset growth: the fastest growers earn less (Cooper, Gulen, Schill).
            asset_growth = yr_growth(assets, assets_p)
            # Net operating assets, scaled by last year's assets (Hirshleifer).
            noa = ratio((assets - cash) - (pick(cur, "liab", cik) - debt), assets_p) \
                if (np.isfinite(ratio(assets, assets_p)) and 0.01 <= ratio(assets, assets_p) <= 20) \
                else np.nan
            # Net share issuance: companies that issue stock earn less.
            shares_chg = yr_growth(sh, sh_p)
            cfo_a = ratio(cfo, assets)
            fcf_a = ratio(cfo - pick(cur, "capex", cik), assets) if np.isfinite(cfo) else np.nan
            roic = ratio(ebit, equity_now + debt - cash) \
                if (np.isfinite(equity_now) and equity_now + debt - cash > 0) else np.nan
            # Guards copied from build_panel.py: a thin equity base gives ROIC in
            # the thousands of percent, and a wrong revenue tag gives a margin
            # above 100%. One such row would top a rank.
            if np.isfinite(roic):
                roic = float(np.clip(roic, -2.0, 2.0))
            if np.isfinite(noa):
                noa = float(np.clip(noa, -3.0, 3.0))
            gp_margin = ratio(gp, pick(cur, "rev", cik))
            if np.isfinite(gp_margin) and not (-1.0 < gp_margin < 1.0):
                gp_margin = np.nan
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
                altman = float(np.clip(altman, -50.0, 50.0)) if np.isfinite(altman) else np.nan
            rows.append({
                "date": day.date().isoformat(), "year": year, "ticker": ticker,
                "fwd": sig["fwd"],
                "fscore": f_score(cur, prev, cik),
                "accruals": ratio(ni - cfo, assets) if np.isfinite(cfo) else np.nan,
                "gpa": ratio(gp, assets),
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
            })
            made += 1
        print(f"{year}: {made} rows from {len(live)} members", flush=True)

    df = pd.DataFrame(rows)
    # A name must never appear twice in one year. Two overlapping membership
    # spells would double its weight in every test.
    before = len(df)
    df = df.drop_duplicates(["ticker", "year"])
    if before != len(df):
        print(f"dropped {before - len(df)} rows where a name appeared twice in one year")
    df = df.sort_values(["year", "ticker"]).reset_index(drop=True)
    listed = members["ticker"].str.upper().nunique()
    print(f"\n{len(df)} rows, {df['ticker'].nunique()} names of {listed} in the list, "
          f"{skipped} company-years skipped for missing data")
    if not df.empty:
        print(df.groupby("year")["fwd"].agg(["count", "mean"]).round(3).to_string())
    if not args.no_write and not df.empty:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(OUT, index=False)
        print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
