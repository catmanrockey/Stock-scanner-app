#!/usr/bin/env python3
"""Asset-class fair-value signal backtest for REITs, banks and insurers.

Research only. Reads saved data; changes no frozen file.

Signal construction (all annual, July 1 cut-off):
  REIT equity:   FFO yield, book/market (NAV proxy), dividend yield, composite
  Bank:          book/market, tangible book/market, residual-income value/price,
                 earnings yield (E/P), composite
  Insurer:       book/market, residual-income value/price, earnings yield, composite

The forward test is the top fifth (cheapest) equal-weight basket for one year,
minus the average member that year, 10 bp a side on names that change. This is
the same simple test used in reports/factor_lab.md, but for asset classes.

Caveats:
  * Universe is today's scan names with cached SEC facts and a saved price file.
    It excludes delisted names, so it is survivorship-biased.
  * Facts are chosen from filings with `filed` date on or before 1 July.
    A later restatement before the cut-off can still be used.
  * FFO is a proxy: net income + D&A + real-estate impairment - property gains.
    Nareit FFO and company AFFO are not tagged in a standard XBRL way.
  * Residual income uses a fixed 9.5% cost of equity and 2.5% growth/fade.
    It is not a bank-specific cost of capital estimate.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from sec_helpers import annual_facts as sec_annual  # noqa: E402
from shares_basis import cumulative_factor  # noqa: E402

CACHE = ROOT / "cache"
OUT = ROOT / "reports" / "fair_value_research"
COST_RT = 0.002  # 10 bp a side on names that change
RF = 0.095
TERM_G = 0.025
YEARS = list(range(2010, 2026))

NI_TAGS = [
    "NetIncomeLossAvailableToCommonStockholdersBasic",
    "NetIncomeLossAvailableToCommonStockholdersDiluted",
    "NetIncomeLoss",
    "ProfitLoss",
]
COMMON_EQUITY_TAGS = ["CommonStockholdersEquity"]
EQUITY_TAGS = [
    "StockholdersEquity",
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
]
PREF_TAGS = [
    "PreferredStockIncludingAdditionalPaidInCapitalNetOfDiscount",
    "PreferredStockValue",
    "PreferredStockValueOutstanding",
    "PreferredStockLiquidationPreferenceValue",
]
DA_TAGS = [
    "DepreciationDepletionAndAmortization",
    "DepreciationAndAmortization",
    "DepreciationAmortizationAndAccretionNet",
    "Depreciation",
    "DepreciationAmortizationAndAccretion",
]
GAIN_TAGS = [
    "GainLossOnSaleOfProperties",
    "GainLossOnSaleOfRealEstate",
    "GainLossOnSaleOfPropertyPlantEquipment",
]
IMPAIR_TAGS = [
    "ImpairmentOfRealEstate",
    "AssetImpairmentCharges",
    "ImpairmentOfRealEstateInvestments",
]
DIV_TAGS = [
    "PaymentsOfDividendsCommonStock",
    "PaymentsOfDividends",
    "PaymentsOfDividendsMinorityInterest",
]
GOODWILL_TAGS = ["Goodwill"]
INTANG_TAGS = ["IntangibleAssetsNetExcludingGoodwill", "FiniteLivedIntangibleAssetsNet"]
SHARE_TAGS_US = ["CommonStockSharesOutstanding", "WeightedAverageNumberOfDilutedSharesOutstanding",
                 "WeightedAverageNumberOfSharesOutstandingBasic"]
SHARE_TAGS_DEI = ["EntityCommonStockSharesOutstanding"]


def _pick(series: dict[str, float], end: str | None, tol_days: int = 5) -> float:
    if not series or end is None:
        return float("nan")
    if end in series:
        return float(series[end])
    try:
        e = pd.Timestamp(end)
        near = [(abs((pd.Timestamp(k) - e).days), v) for k, v in series.items()]
        near = [(d, v) for d, v in near if d <= tol_days]
        if near:
            return float(min(near)[1])
    except Exception:
        pass
    return float("nan")


def _latest_end(series: dict[str, float], cutoff: pd.Timestamp,
                max_age_days: int = 1000) -> str | None:
    rows = []
    for k in series:
        try:
            e = pd.Timestamp(k)
        except Exception:
            continue
        if e <= cutoff and (cutoff - e).days <= max_age_days:
            rows.append(e)
    if not rows:
        return None
    return max(rows).date().isoformat()


def load_prices(ticker: str) -> pd.Series | None:
    """Split-adjusted close series from the saved daily or Tiingo cache."""
    paths = [CACHE / f"daily_{ticker}.csv", CACHE / f"tiingo2_{ticker}.csv"]
    for p in paths:
        if not p.exists():
            continue
        try:
            d = pd.read_csv(p, usecols=lambda c: c in ("date", "adjClose", "close"))
        except Exception:
            continue
        if "date" not in d.columns or ("adjClose" not in d.columns and "close" not in d.columns):
            continue
        d["date"] = pd.to_datetime(d["date"], errors="coerce", utc=True).dt.tz_localize(None)
        col = "adjClose" if "adjClose" in d.columns else "close"
        d = d.dropna(subset=["date", col]).sort_values("date")
        s = pd.Series(pd.to_numeric(d[col], errors="coerce").to_numpy(), index=d["date"])
        s = s[s > 0]
        if len(s):
            return s
    return None


def price_at(s: pd.Series, day: pd.Timestamp, tol_days: int = 10) -> float:
    """Last close on or before day, if it is within tol_days (else NaN)."""
    sub = s[s.index <= day]
    if sub.empty:
        return float("nan")
    dt = sub.index[-1]
    if (day - dt).days > tol_days:
        return float("nan")
    return float(sub.iloc[-1])


def adj_shares(ticker: str, shares: float, share_date: str, cik: int) -> float:
    if not (np.isfinite(shares) and shares > 0 and share_date):
        return float("nan")
    f = cumulative_factor(ticker, share_date, cik=cik)
    if not np.isfinite(f) or f <= 0:
        return float("nan")
    return float(shares) * float(f)


def _series(usg: dict, tags: list[str], cutoff: str) -> dict[str, float]:
    if not usg:
        return {}
    try:
        return sec_annual(usg, tags, as_of=cutoff)
    except Exception:
        return {}


def extract_ticker(ticker: str, cik: int, group: str) -> list[dict]:
    path = CACHE / f"facts_{cik:010d}.json"
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text())
    except Exception:
        return []
    facts = data.get("facts") or {}
    usg = facts.get("us-gaap") or {}
    dei = facts.get("dei") or {}
    if not usg:
        return []
    prices = load_prices(ticker)
    if prices is None or len(prices) < 100:
        return []

    rows = []
    for y in YEARS:
        cut = pd.Timestamp(year=y, month=7, day=1)
        cut_s = cut.date().isoformat()
        ni_s = _series(usg, NI_TAGS, cut_s)
        end = _latest_end(ni_s, cut)
        if end is None:
            continue
        ni = _pick(ni_s, end)
        pref_s = _series(usg, PREF_TAGS, cut_s)
        preferred = _pick(pref_s, end)
        if not np.isfinite(preferred) or preferred < 0:
            preferred = 0.0
        # CommonStockholdersEquity is already net of preferred. The broader
        # StockholdersEquity tags need preferred stock subtracted.
        equity_direct = _pick(_series(usg, COMMON_EQUITY_TAGS, cut_s), end)
        if np.isfinite(equity_direct):
            equity = equity_direct
        else:
            equity_total = _pick(_series(usg, EQUITY_TAGS, cut_s), end)
            equity = equity_total - preferred if np.isfinite(equity_total) else float("nan")
        if not (np.isfinite(ni) and np.isfinite(equity) and equity > 0):
            continue
        # Price 0 at cut-off; price 1 one year later.
        p0 = price_at(prices, cut)
        p1 = price_at(prices, cut + pd.DateOffset(years=1))
        if not (np.isfinite(p0) and p0 > 0 and np.isfinite(p1) and p1 > 0):
            continue
        fwd = p1 / p0 - 1.0

        # Shares: latest 10-K cover count before the cut-off, else weighted count.
        sh = float("nan")
        sh_date = None
        for tax, tags in ((dei, SHARE_TAGS_DEI), (usg, SHARE_TAGS_US)):
            if sh <= 0 or not np.isfinite(sh):
                ss = _series(tax, tags, cut_s)
                se = _latest_end(ss, cut, max_age_days=550)
                if se is not None:
                    sh = _pick(ss, se)
                    sh_date = se
        # Adjust to today's split basis. For a weighted count, the relevant date
        # is the filing; using the period end is close and conservative.
        ash = adj_shares(ticker, sh, sh_date, cik) if (np.isfinite(sh) and sh_date) else float("nan")
        if not (np.isfinite(ash) and ash > 0):
            continue
        mcap = p0 * ash
        if not (np.isfinite(mcap) and mcap > 0):
            continue

        da_s = _series(usg, DA_TAGS, cut_s) if group == "reit" else {}
        da = _pick(da_s, end) if da_s else float("nan")
        gain_s = _series(usg, GAIN_TAGS, cut_s) if group == "reit" else {}
        gain = _pick(gain_s, end) if gain_s else float("nan")
        imp_s = _series(usg, IMPAIR_TAGS, cut_s) if group == "reit" else {}
        imp = _pick(imp_s, end) if imp_s else float("nan")
        div_s = _series(usg, DIV_TAGS, cut_s)
        div = _pick(div_s, end)
        gw_s = _series(usg, GOODWILL_TAGS, cut_s)
        gw = _pick(gw_s, end)
        it_s = _series(usg, INTANG_TAGS, cut_s)
        it = _pick(it_s, end)
        # Bad tags: negative/absurd dividends, etc.
        if np.isfinite(div) and div < 0:
            div = float("nan")

        # Normalise common share metrics.
        bvps = equity / ash
        bm = equity / mcap                         # book/market; higher = cheaper
        tbv = equity - (gw if np.isfinite(gw) else 0.0) - (it if np.isfinite(it) else 0.0)
        tbvps = tbv / ash if tbv > 0 else float("nan")
        tbm = tbv / mcap if tbv > 0 else float("nan")
        eps = ni / ash
        ey = ni / mcap                             # earnings yield
        roe = ni / equity
        rotce = ni / tbv if tbv > 0 else float("nan")
        dy = div / mcap if (np.isfinite(div) and div >= 0) else float("nan")
        # FFO proxy: common NI + D&A + real-estate impairment - property gains.
        ffo = float("nan")
        if group == "reit" and np.isfinite(da) and da > 0:
            ffo = ni + da
            if np.isfinite(imp) and imp > 0:
                ffo += imp
            if np.isfinite(gain):
                ffo -= gain
        ffo_ps = ffo / ash if np.isfinite(ffo) else float("nan")
        ffo_yield = ffo / mcap if np.isfinite(ffo) and ffo > 0 else float("nan")
        p_ffo = mcap / ffo if np.isfinite(ffo) and ffo > 0 else float("nan")

        # Faded 10-year residual income value. ROE fades linearly to r; book
        # grows at ROE * retention (payout from dividends / NI, else 40%).
        ri_val = float("nan")
        if group in ("bank", "insurer") and np.isfinite(roe) and np.isfinite(bvps) and bvps > 0:
            payout = (div / ni) if (np.isfinite(div) and np.isfinite(ni) and ni > 0) else 0.40
            payout = float(np.clip(payout, 0.0, 0.95))
            b = bvps
            v = bvps
            for t in range(1, 11):
                roe_t = roe + (RF - roe) * (t / 10.0)
                v += (roe_t - RF) * b / (1.0 + RF) ** t
                b *= 1.0 + max(roe_t * (1.0 - payout), -0.2)
            ri_val = v
        ri_ratio = ri_val / p0 if (np.isfinite(ri_val) and p0 > 0) else float("nan")

        rows.append({
            "ticker": ticker, "cik": cik, "group": group, "year": y,
            "cutoff": cut_s, "fiscal_end": end, "price": p0, "price_next": p1,
            "fwd": fwd, "shares_adj": ash, "mcap": mcap, "ni": ni,
            "equity": equity, "preferred": preferred, "bvps": bvps, "tbvps": tbvps,
            "bm": bm, "tbm": tbm, "eps": eps, "ey": ey, "roe": roe,
            "rotce": rotce, "dy": dy, "da": da, "gain": gain, "impair": imp,
            "ffo": ffo, "ffo_ps": ffo_ps, "ffo_yield": ffo_yield, "p_ffo": p_ffo,
            "ri_val": ri_val, "ri_ratio": ri_ratio,
        })
    return rows


def rank_signal(df: pd.DataFrame, col: str) -> pd.Series:
    """Within-year percentile rank, higher = cheaper. NaN kept missing."""
    v = pd.to_numeric(df[col], errors="coerce")
    return v.groupby(df["year"]).rank(pct=True, ascending=True, method="average")


def composite(df: pd.DataFrame, cols: list[str], min_n: int = 2) -> pd.Series:
    """Mean percentile rank across available signals; require min_n."""
    ranks = pd.DataFrame({c: rank_signal(df, c) for c in cols})
    cnt = ranks.notna().sum(axis=1)
    out = ranks.mean(axis=1, skipna=True)
    out[cnt < min_n] = np.nan
    return out


def test_signal(df: pd.DataFrame, signal_col: str, min_names: int = 8,
                min_mcap: float = 0.0, min_price: float = 0.0,
                winsor: float | None = None, drop_years: tuple[int, ...] = (),
                cap_weight: bool = False) -> tuple[list[dict], dict]:
    """Top-fifth basket, one-year hold, vs average member.

    Spreads and CIs are in percentage points. Costs are 10 bp a side on names
    that change. `winsor` clips forward returns at plus/minus that fraction.
    """
    yearly = []
    prev = set()
    for y, g0 in df.groupby("year"):
        if int(y) in drop_years:
            continue
        g = g0[g0[signal_col].notna() & g0["fwd"].notna()
                & (g0["mcap"] >= min_mcap) & (g0["price"] >= min_price)].copy()
        n = len(g)
        if n < min_names:
            continue
        if winsor is not None:
            g["fwd2"] = g["fwd"].clip(-winsor, winsor)
        else:
            g["fwd2"] = g["fwd"]
        k = max(1, int(math.ceil(0.2 * n)))
        g = g.sort_values([signal_col, "ticker"], ascending=[False, True])
        basket = g.head(k)
        if cap_weight:
            r = float(np.average(basket["fwd2"], weights=basket["mcap"]))
        else:
            r = float(basket["fwd2"].mean())
        avg = float(g["fwd2"].mean())
        names = set(basket["ticker"])
        turnover = len(names - prev) / max(len(names), 1)
        cost = turnover * COST_RT
        prev = names
        yearly.append({
            "year": y, "n": n, "k": k, "ret": r, "avg": avg,
            "spread": (r - avg) * 100, "cost": cost * 100,
            "net": (r - avg - cost) * 100, "turnover": turnover,
        })
    if not yearly:
        return [], {"years": 0}
    yd = pd.DataFrame(yearly)
    nets = yd["net"].to_numpy() / 100.0
    mean = float(np.mean(nets)) * 100.0
    sd = float(np.std(nets, ddof=1)) if len(nets) > 1 else 0.0
    t = mean / 100.0 / (sd / math.sqrt(len(nets))) if sd > 0 else float("nan")
    comp = (float(np.prod(1.0 + nets) - 1.0) * 100.0) if len(nets) else float("nan")
    rng = np.random.default_rng(7)
    boots = []
    if len(nets) > 1:
        for _ in range(3000):
            boots.append(float(np.mean(rng.choice(nets, size=len(nets), replace=True))))
    ci = ((float(np.percentile(boots, 5)) * 100.0), (float(np.percentile(boots, 95)) * 100.0)) if boots else (float("nan"), float("nan"))
    half = len(nets) // 2
    summary = {
        "years": len(nets), "mean_net_pts": mean, "compounded_pts": comp,
        "years_beaten": int((nets > 0).sum()), "t": t,
        "p_one_sided": float(0.5 * (1 + math.erf(-t / math.sqrt(2)))) if np.isfinite(t) else float("nan"),
        "ci90_low_pts": ci[0], "ci90_high_pts": ci[1],
        "first_half_pts": (float(np.mean(nets[:half])) * 100.0) if half else float("nan"),
        "second_half_pts": (float(np.mean(nets[half:])) * 100.0) if len(nets) > half else float("nan"),
        "turnover": float(yd["turnover"].mean()),
    }
    return yearly, summary


def build() -> pd.DataFrame:
    sc = pd.read_csv(ROOT / "data" / "whole_market_scan.csv.gz", low_memory=False)
    sc["cik_int"] = pd.to_numeric(sc["CIK"], errors="coerce")
    sc = sc[~sc["Entity Type"].astype(str).str.contains("Preferred|Secondary", na=False)].copy()
    # One row per CIK; keep the first ticker (usually common).
    sc = sc.drop_duplicates("cik_int")

    sectors = sc["Sector"].astype(str)
    inds = sc["Industry"].astype(str)
    reit_mask = (sectors.str.contains("Real Estate", na=False) | inds.str.contains("REIT", na=False))
    # Keep REIT operating companies; exclude real-estate services for the FFO test.
    reit_mask &= ~inds.str.contains("Services", na=False)
    bank_mask = inds.str.contains("Bank", na=False)
    ins_mask = inds.str.contains("Insurance", na=False)

    rows = []
    for group, mask in (("reit", reit_mask), ("bank", bank_mask), ("insurer", ins_mask)):
        sub = sc[mask & sc["cik_int"].notna()].copy()
        # Facts file must exist.
        have = []
        for _, r in sub.iterrows():
            cik = int(r["cik_int"])
            if (CACHE / f"facts_{cik:010d}.json").exists():
                have.append((str(r["Ticker"]), cik, group, r.get("Industry", "")))
        print(f"{group}: {len(sub)} rows, {len(have)} with facts cache", flush=True)
        for ticker, cik, grp, industry in have:
            try:
                rr = extract_ticker(ticker, cik, grp)
            except Exception as e:
                print("  error", ticker, type(e).__name__, e, flush=True)
                rr = []
            for x in rr:
                x["industry"] = industry
            rows += rr
    return pd.DataFrame(rows)


def hand_check(df: pd.DataFrame) -> None:
    """Print a few concrete rows for sanity, not a pass/fail test."""
    for tk in ("O", "SPG", "JPM", "CB"):
        sub = df[(df["ticker"] == tk)].sort_values("year")
        if sub.empty:
            continue
        r = sub.iloc[-1]
        print(f"hand check {tk} {int(r.year)}: price {r.price:.2f}, "
              f"FFO/sh {r.ffo_ps:.2f}, P/FFO {r.p_ffo:.1f}, "
              f"BVPS {r.bvps:.2f}, RI val {r.ri_val:.2f}, M/B {r.bm:.2f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.check:
        # Arithmetic and saved-row checks.
        assert abs(0.10 / 0.05 - 2.0) < 1e-12
        rows_path = OUT / "acbt_rows.csv"
        if rows_path.exists():
            df = pd.read_csv(rows_path)
            o = df[(df["ticker"] == "O") & (df["year"] == 2025)].iloc[0]
            j = df[(df["ticker"] == "JPM") & (df["year"] == 2025)].iloc[0]
            assert abs(o["ffo_ps"] - 3.98) < 0.02, o["ffo_ps"]
            assert abs(o["bvps"] - 43.57) < 0.05, o["bvps"]
            assert j["preferred"] > 0, j["preferred"]
            assert abs(j["equity"] / j["shares_adj"] - j["bvps"]) < 1e-6
            # Composite ranks must be per year, not pooled across years.
            t = pd.DataFrame({"year": [2020, 2020, 2021, 2021],
                              "x": [1.0, 2.0, 100.0, 200.0]})
            assert np.allclose(rank_signal(t, "x").to_numpy(), [0.5, 1.0, 0.5, 1.0])
        print("asset-class checks ok")
        return 0
    if a.build_only:
        df = build()
        path = OUT / "acbt_rows.csv"
        df.to_csv(path, index=False)
        print("wrote", path, len(df))
        hand_check(df)
        return 0

    rows_path = OUT / "acbt_rows.csv"
    if rows_path.exists() and not a.build_only:
        df = pd.read_csv(rows_path)
    else:
        df = build()
        df.to_csv(rows_path, index=False)
    print("rows", len(df), "tickers", df["ticker"].nunique())
    print(df.groupby(["group", "year"]).size().unstack(fill_value=0).to_string())
    hand_check(df)

    specs = {
        "reit": {
            "FFO yield (higher=cheaper)": ["ffo_yield"],
            "Book/market (NAV proxy, higher=cheaper)": ["bm"],
            "Dividend yield (higher=cheaper)": ["dy"],
            "Composite: FFO + book/market + dividend": ["ffo_yield", "bm", "dy"],
        },
        "bank": {
            "Book/market (higher=cheaper)": ["bm"],
            "Tangible book/market (higher=cheaper)": ["tbm"],
            "Residual-income value/price (higher=cheaper)": ["ri_ratio"],
            "Earnings yield (higher=cheaper)": ["ey"],
            "Composite: B/M + TB/M + RI + E/P": ["bm", "tbm", "ri_ratio", "ey"],
        },
        "insurer": {
            "Book/market (higher=cheaper)": ["bm"],
            "Residual-income value/price (higher=cheaper)": ["ri_ratio"],
            "Earnings yield (higher=cheaper)": ["ey"],
            "Composite: B/M + RI + E/P": ["bm", "ri_ratio", "ey"],
        },
    }
    summaries = []
    yearly_all = []
    for group, methods in specs.items():
        g = df[df["group"] == group].copy()
        if g.empty:
            continue
        # Composite columns are built from ranks; store as new columns.
        for name, cols in methods.items():
            col = name if len(cols) > 1 else cols[0]
            if len(cols) > 1:
                g[col] = composite(g, cols, min_n=2)
            yearly, summ = test_signal(g, col)
            if yearly:
                summ.update(group=group, method=name, column=col)
                summaries.append(summ)
                for yr in yearly:
                    yr.update(group=group, method=name)
                    yearly_all.append(yr)
    if summaries:
        sdf = pd.DataFrame(summaries)
        col_order = ["group", "method", "years", "mean_net_pts", "compounded_pts", "years_beaten",
                     "t", "p_one_sided", "ci90_low_pts", "ci90_high_pts", "first_half_pts",
                     "second_half_pts", "turnover"]
        sdf = sdf[col_order].sort_values(["group", "mean_net_pts"], ascending=[True, False])
        sdf.to_csv(OUT / "acbt_methods.csv", index=False)
        pd.DataFrame(yearly_all).to_csv(OUT / "acbt_yearly.csv", index=False)
        print("\n", sdf.to_string(index=False))

        # Robustness table for the strongest result and its composite.
        rob = []
        bank = df[df["group"] == "bank"].copy()
        bank["composite"] = composite(bank, ["bm", "tbm", "ri_ratio", "ey"], min_n=2)
        variants = [
            ("base", {}),
            ("exclude 2020", {"drop_years": (2020,)}),
            ("winsor +/-100%", {"winsor": 1.0}),
            ("winsor +/-50%", {"winsor": 0.5}),
            ("mcap >= $300m", {"min_mcap": 3e8}),
            ("mcap >= $1b", {"min_mcap": 1e9}),
            ("min 15 names (2011+)", {"min_names": 15}),
            ("cap-weighted basket", {"cap_weight": True}),
        ]
        for label, kw in variants:
            for meth, col in [("Bank residual-income value/price", "ri_ratio"),
                              ("Bank composite (4 methods)", "composite")]:
                _, sm = test_signal(bank, col, **kw)
                if sm.get("years", 0):
                    rob.append({"variant": label, "method": meth, **sm})
        if rob:
            pd.DataFrame(rob).to_csv(OUT / "acbt_robustness.csv", index=False)
            print("\nRobustness (bank):")
            print(pd.DataFrame(rob)[["variant", "method", "years", "mean_net_pts",
                                     "t", "years_beaten"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
