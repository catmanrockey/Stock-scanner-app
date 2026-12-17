#!/usr/bin/env python3
"""What successful investors and firms look for, and what today's scan can check.

Every rule below comes from a primary source or a published rule book. A screen
uses only numbers the scan already holds: a missing number fails its check and
is never filled in. Rules that need data the scan does not hold are marked
"Not in this data" and are not guessed.

The screens rank and filter today's scan. They are not backtests. The project's
measured tests of factor mixes live in reports/factor_lab.md and
reports/preset_methods.md; reports/decisions.md freezes new searches on the
saved panel.

Usage:
    python3 tools/investor_methods.py --check     # hand-worked cases
    python3 tools/investor_methods.py --report    # write reports/investor_methods.md
"""
from __future__ import annotations

import argparse
import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "investor_methods.md"


# --------------------------------------------------------------------- helpers
def _n(df: pd.DataFrame, col: str) -> pd.Series:
    """A numeric column, or a column of NaN when the scan does not hold it."""
    if col not in df.columns:
        return pd.Series(np.nan, index=df.index, dtype=float)
    return pd.to_numeric(df[col], errors="coerce")


def _text(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series("", index=df.index, dtype=object)
    return df[col].astype(str).where(df[col].notna(), "")


def _rank(s: pd.Series, higher: bool = True) -> pd.Series:
    """Percentile rank 0-100 inside the list. NaN stays NaN.

    higher=True: the biggest number gets 100. higher=False: the smallest gets 100.
    """
    return s.rank(ascending=higher, pct=True) * 100.0


def _row_mean(cols: list[pd.Series]) -> pd.Series:
    """Row mean that needs every part. A blank part gives a blank score."""
    return pd.concat(cols, axis=1).mean(axis=1, skipna=False)


def _z(s: pd.Series) -> pd.Series:
    """Standard deviations from the list average, clipped at -3 and +3."""
    sd = s.std(ddof=0)
    if not np.isfinite(sd) or sd == 0:
        return pd.Series(np.nan, index=s.index, dtype=float)
    return ((s - s.mean()) / sd).clip(-3.0, 3.0)


def _derived(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Numbers the scan implies: EPS, book per share, PEG, discount to the high."""
    price = _n(df, "Price")
    pe = _n(df, "P/E").where(lambda s: s > 0)
    pb = _n(df, "P/B").where(lambda s: s > 0)
    growth = _n(df, "EPS Growth %")
    div = _n(df, "Div Yield %")
    hi = _n(df, "52W High")
    off_high = (hi - price) / hi * 100.0
    off_high = off_high.where((hi > 0) & (price > 0))
    return {
        "price": price, "pe": pe, "pb": pb,
        "eps": price / pe, "bvps": price / pb,
        "growth": growth, "div": div,
        "peg": pe / growth.where(lambda s: s > 0),
        "off_high": off_high,
        "hi": hi,
    }


def _finish(t: pd.DataFrame, scored: pd.Series) -> pd.DataFrame:
    """Add the two truth columns every screen carries: Scored and Pass."""
    t["Scored"] = scored.fillna(False).astype(bool)
    if "Pass" in t.columns:
        t["Pass"] = t["Pass"].fillna(False).astype(bool) & t["Scored"]
    return t


def _base(df: pd.DataFrame) -> dict[str, pd.Series]:
    out = {"Ticker": _text(df, "Ticker")}
    if "Company" in df.columns:
        out["Company"] = _text(df, "Company")
    return out


def _checks(t: pd.DataFrame, checks: dict[str, pd.Series]) -> None:
    """Add one True/False column per check and a count of the checks passed."""
    for name, ok in checks.items():
        t[name] = ok.fillna(False).astype(bool)
    t["Checks"] = t[list(checks)].sum(axis=1).astype(int)


# ------------------------------------------------------------------- the screens
def graham(df: pd.DataFrame) -> pd.DataFrame:
    """Graham: Graham Number, P/E <= 15, P/B <= 1.5, current ratio >= 2."""
    d = _derived(df)
    price, pe, pb = d["price"], d["pe"], d["pb"]
    cr = _n(df, "Current Ratio")
    # Graham Number = sqrt(22.5 * EPS * BVPS). EPS and book per share come from
    # the row's own P/E and P/B, so the number needs no extra input.
    gn = np.sqrt(22.5 * d["eps"] * d["bvps"])
    t = pd.DataFrame({**_base(df),
                      "Price": price, "P/E": pe, "P/B": pb, "P/E x P/B": pe * pb,
                      "Current Ratio": cr, "Graham Number": gn,
                      "Buy at or below": gn,
                      "Deep buy (2/3 of Graham Number)": gn * 2.0 / 3.0})
    _checks(t, {
        "Price <= Graham Number": price <= gn,
        "P/E <= 15": pe <= 15,
        "P/B <= 1.5": pb <= 1.5,
        "Current Ratio >= 2": cr >= 2,
    })
    t["Pass"] = t["Checks"] == 4
    t = _finish(t, gn.notna())
    return t.sort_values(["Pass", "Checks", "P/E x P/B"], ascending=[False, False, True])


def buffett(df: pd.DataFrame) -> pd.DataFrame:
    """Berkshire: good returns, little debt, owner cash, and a margin of safety."""
    price, roe = _n(df, "Price"), _n(df, "ROE %")
    ic, fcf = _n(df, "Interest Cov"), _n(df, "FCF/EV %")
    roic = _n(df, "ROIC Spread %")
    fv, sb = _n(df, "Fair Value"), _n(df, "Safe Buy / Stop")
    t = pd.DataFrame({**_base(df),
                      "Price": price, "Fair Value": fv, "Safe Buy": sb,
                      "ROE %": roe, "Interest Cov": ic, "FCF/EV %": fcf,
                      "ROIC Spread %": roic, "Status": _text(df, "Status")})
    _checks(t, {
        "ROE >= 15% (one year)": roe >= 15,
        "Interest cover >= 5x": ic >= 5,
        "FCF/EV > 0": fcf > 0,
        "ROIC spread > 0": roic > 0,
        "Price <= Safe Buy": price <= sb,
    })
    t["Pass"] = t["Checks"] == 5
    t = _finish(t, price.notna() & roe.notna() & fv.notna() & sb.notna())
    return t.sort_values(["Pass", "Checks", "ROE %"], ascending=[False, False, False])


def vanguard(df: pd.DataFrame) -> pd.DataFrame:
    """Vanguard factors: value, quality, momentum, after dropping the top 20% most volatile."""
    d = _derived(df)
    value = _row_mean([_rank(d["pe"], False), _rank(d["pb"], False),
                       _rank(_n(df, "FCF/EV %"), True)])
    quality = _row_mean([_rank(_n(df, "ROE %"), True), _rank(_n(df, "GP/Assets %"), True),
                         _rank(_n(df, "Accruals %"), False),
                         _rank(_n(df, "Debt / Equity"), False)])
    momentum = _rank(_n(df, "12-1M Mom %"), True)
    lowvol = _rank(_n(df, "3Y Vol %"), False)
    vol = _n(df, "3Y Vol %")
    cut = vol.quantile(0.80)
    dropped = vol > cut
    comp = _row_mean([value, quality, momentum]).where(~dropped)
    pct = _rank(comp, True)
    t = pd.DataFrame({**_base(df),
                      "Price": d["price"], "Value (0-100)": value,
                      "Quality (0-100)": quality, "Momentum (0-100)": momentum,
                      "Low volatility (0-100)": lowvol, "Vol rank cut (80%)": cut,
                      "Dropped (top 20% volatile)": dropped,
                      "Composite (0-100)": comp, "Percentile": pct})
    t["Pass"] = pct >= 2.0 / 3.0 * 100.0 - 1e-9
    t = _finish(t, comp.notna())
    return t.sort_values(["Pass", "Composite (0-100)"], ascending=[False, False])


def blackrock(df: pd.DataFrame) -> pd.DataFrame:
    """BlackRock factor box: Z-scores for value, quality, momentum, low volatility."""
    d = _derived(df)
    ep = 100.0 / d["pe"]
    z_ep, z_div = _z(ep), _z(d["div"])
    # A missing input must fail the composite, not be averaged away. The old
    # skipna mean let a name pass with only one half of value or quality.
    value = pd.concat([z_ep, z_div], axis=1).mean(axis=1, skipna=False)
    roe, de = _n(df, "ROE %"), _n(df, "Debt / Equity")
    quality = pd.concat([_z(roe), _z(-de)], axis=1).mean(axis=1, skipna=False)
    momentum = _z(_n(df, "12-1M Mom %"))
    lowvol = _z(-_n(df, "3Y Vol %"))
    comp = _row_mean([value, quality, momentum, lowvol])
    t = pd.DataFrame({**_base(df),
                      "Price": d["price"], "Value Z": value, "Quality Z": quality,
                      "Momentum Z": momentum, "Low volatility Z": lowvol,
                      "Composite Z": comp})
    t["Pass"] = comp > 0
    t = _finish(t, comp.notna())
    return t.sort_values(["Pass", "Composite Z"], ascending=[False, False])


def blackstone(df: pd.DataFrame) -> pd.DataFrame:
    """Blackstone's public-stock part: cash yield, interest cover, low distress risk."""
    fcf, ic, z = _n(df, "FCF/EV %"), _n(df, "Interest Cov"), _n(df, "Altman Z")
    med = fcf.median()
    t = pd.DataFrame({**_base(df), "Price": _n(df, "Price"),
                      "FCF/EV %": fcf, "Scan median FCF/EV %": med,
                      "Interest Cov": ic, "Altman Z": z})
    _checks(t, {
        "FCF/EV >= scan median": fcf >= med,
        "Interest cover >= 2.3x": ic >= 2.3,
        "Altman Z >= 3": z >= 3,
    })
    t["Pass"] = t["Checks"] == 3
    t = _finish(t, fcf.notna() & ic.notna())
    return t.sort_values(["Pass", "Checks", "FCF/EV %"], ascending=[False, False, False])


def _peg_call(peg: pd.Series) -> pd.Series:
    out = pd.Series("No PEG", index=peg.index, dtype=object)
    out[peg <= 1] = "Cheap (PEG <= 1)"
    out[(peg > 1) & (peg < 2)] = "Fair (1 to 2)"
    out[peg >= 2] = "Too expensive (PEG >= 2)"
    return out


def cramer(df: pd.DataFrame) -> pd.DataFrame:
    """Cramer: PEG bands, a 5-10% pullback, a covered 2.5% dividend, low debt."""
    d = _derived(df)
    price, pe, peg = d["price"], d["pe"], d["peg"]
    off = d["off_high"]
    div, payout = d["div"], _n(df, "Payout %")
    ic, fcf = _n(df, "Interest Cov"), _n(df, "FCF/EV %")
    t = pd.DataFrame({**_base(df),
                      "Price": price, "52W High": d["hi"], "Off 52W High %": off,
                      "PEG": peg, "PEG call": _peg_call(peg),
                      "Div Yield %": div, "Payout %": payout,
                      "Interest Cov": ic, "FCF/EV %": fcf})
    _checks(t, {
        "PEG <= 1": peg <= 1,
        "In 5-10% pullback zone": (off >= 5) & (off <= 10),
        "Dividend >= 2.5% and payout <= 100%": (div >= 2.5) & (payout <= 100),
        "Interest cover >= 5x": ic >= 5,
        "FCF/EV > 0": fcf > 0,
    })
    t["Pass"] = t["Checks"] >= 4
    t = _finish(t, price.notna() & (peg.notna() | off.notna()))
    return t.sort_values(["Pass", "Checks", "PEG"], ascending=[False, False, True])


def lynch(df: pd.DataFrame) -> pd.DataFrame:
    """Lynch: PEG, the dividend-adjusted test, and net cash per share."""
    d = _derived(df)
    price, pe, growth, div = d["price"], d["pe"], d["growth"], d["div"]
    peg = d["peg"]
    div_adj = (growth + div) / pe
    net_cash = _n(df, "Net Cash / Sh ($)")
    t = pd.DataFrame({**_base(df),
                      "Price": price, "P/E": pe, "EPS Growth %": growth,
                      "Div Yield %": div, "PEG": peg, "PEG call": _peg_call(peg),
                      "Dividend-adjusted test": div_adj,
                      "Net Cash / Sh ($)": net_cash,
                      "Price less net cash ($)": price - net_cash})
    _checks(t, {
        "PEG <= 1": peg <= 1,
        "Dividend-adjusted test >= 2": div_adj >= 2,
    })
    t["Pass"] = (t["PEG <= 1"]) | (t["Dividend-adjusted test >= 2"])
    t = _finish(t, price.notna() & growth.notna() & pe.notna())
    return t.sort_values(["Pass", "PEG", "Dividend-adjusted test"],
                         ascending=[False, True, False])


def greenblatt(df: pd.DataFrame) -> pd.DataFrame:
    """Greenblatt Magic Formula: rank earnings yield and return on capital."""
    d = _derived(df)
    ev_ebit = _n(df, "EV / EBIT").where(lambda s: s > 0)
    ey = 100.0 / ev_ebit
    gpa = _n(df, "GP/Assets %")
    r_ey, r_gpa = _rank(ey, True), _rank(gpa, True)
    combined = _row_mean([r_ey, r_gpa])
    t = pd.DataFrame({**_base(df),
                      "Price": d["price"], "EV / EBIT": ev_ebit,
                      "Earnings yield % (EBIT/EV)": ey,
                      "GP/Assets % (ROC stand-in)": gpa,
                      "Earnings yield rank": r_ey, "Return on capital rank": r_gpa,
                      "Combined score": combined})
    t["Rank"] = combined.rank(ascending=False, method="min")
    t["Pass"] = t["Rank"] <= 30
    t = _finish(t, combined.notna())
    return t.sort_values(["Pass", "Combined score"], ascending=[False, False])


def piotroski(df: pd.DataFrame) -> pd.DataFrame:
    """Piotroski: high F-score inside cheap stocks (book/price high, P/B low)."""
    f = _n(df, "F-Score (0-9)")
    d = _derived(df)
    t = pd.DataFrame({**_base(df), "Price": d["price"],
                      "F-Score (0-9)": f, "P/B": d["pb"],
                      "Cheap (P/B <= 1.5)": d["pb"] <= 1.5})
    t["Pass"] = (f >= 7) & (d["pb"] <= 1.5)
    t = _finish(t, f.notna() & d["pb"].notna())
    return t.sort_values(["Pass", "F-Score (0-9)"], ascending=[False, False])


def oneil(df: pd.DataFrame) -> pd.DataFrame:
    """O'Neil CANSLIM: earnings growth, ROE, relative strength, uptrend, cash."""
    d = _derived(df)
    price = d["price"]
    growth, roe = d["growth"], _n(df, "ROE %")
    mom = _n(df, "12-1M Mom %")
    dma = _n(df, "200-DMA")
    fcf = _n(df, "FCF/EV %")
    rs = _rank(mom, True)
    t = pd.DataFrame({**_base(df),
                      "Price": price, "EPS Growth %": growth, "ROE %": roe,
                      "12-1M Mom %": mom, "RS percentile": rs,
                      "200-DMA": dma, "FCF/EV %": fcf,
                      "Stop (-7.5%)": price * 0.925,
                      "Target (+20%)": price * 1.20,
                      "Target (+25%)": price * 1.25})
    _checks(t, {
        "C: EPS growth >= 25%": growth >= 25,
        "A: ROE >= 17%": roe >= 17,
        "L: RS percentile >= 80": rs >= 80,
        "M: Price above 200-DMA": price > dma,
        "Positive cash flow": fcf > 0,
    })
    t["Pass"] = t["Checks"] == 5
    t = _finish(t, price.notna() & growth.notna() & roe.notna() & dma.notna())
    return t.sort_values(["Pass", "Checks", "RS percentile"], ascending=[False, False, False])


def neff(df: pd.DataFrame) -> pd.DataFrame:
    """Neff: low P/E against the market and a total return ratio near twice the market."""
    d = _derived(df)
    pe, growth, div = d["pe"], d["growth"], d["div"]
    ratio = (growth + div) / pe
    market_pe = pe.median()
    market_ratio = ratio.median()
    t = pd.DataFrame({**_base(df), "Price": d["price"], "P/E": pe,
                      "EPS Growth %": growth, "Div Yield %": div,
                      "Total return ratio": ratio,
                      "Scan median P/E": market_pe,
                      "Scan median ratio": market_ratio})
    _checks(t, {
        "P/E 40-60% of scan median": (pe >= 0.40 * market_pe) & (pe <= 0.60 * market_pe),
        "EPS growth 7-20%": (growth >= 7) & (growth <= 20),
        "Ratio >= 2x scan median ratio": ratio >= 2.0 * market_ratio,
    })
    t["Pass"] = t["Checks"] == 3
    t = _finish(t, pe.notna() & growth.notna() & ratio.notna())
    return t.sort_values(["Pass", "Total return ratio"], ascending=[False, False])


def dreman(df: pd.DataFrame) -> pd.DataFrame:
    """Dreman: cheap against the list, a real dividend, moderate debt, some growth."""
    d = _derived(df)
    pe, div = d["pe"], d["div"]
    de, growth = _n(df, "Debt / Equity"), d["growth"]
    pe_pct = _rank(pe, False)
    med_pe = pe.median()
    med_de = de.median()
    t = pd.DataFrame({**_base(df), "Price": d["price"], "P/E": pe,
                      "P/E cheap rank": pe_pct, "Div Yield %": div,
                      "Debt / Equity": de, "EPS Growth %": growth,
                      "Scan median P/E": med_pe, "Scan median Debt/Equity": med_de})
    _checks(t, {
        "P/E in cheapest 40%": pe_pct >= 60,
        "P/E <= scan median": pe <= med_pe,
        "Div Yield >= 1.5%": div >= 1.5,
        "Debt/Equity <= scan median": de <= med_de,
        "EPS Growth > 0": growth > 0,
    })
    t["Pass"] = t["Checks"] == 5
    t = _finish(t, pe.notna() & div.notna() & de.notna() & growth.notna())
    return t.sort_values(["Pass", "Checks", "P/E"], ascending=[False, False, True])


def oshaughnessy(df: pd.DataFrame) -> pd.DataFrame:
    """O'Shaughnessy: percentile scores across the value ratios we hold."""
    d = _derived(df)
    parts = [_rank(d["pe"], False), _rank(d["pb"], False),
             _rank(_n(df, "FCF/EV %"), True), _rank(_n(df, "Shareholder Yield %"), True)]
    comp = _row_mean(parts)
    t = pd.DataFrame({**_base(df),
                      "Price": d["price"], "P/E": d["pe"], "P/B": d["pb"],
                      "FCF/EV %": _n(df, "FCF/EV %"),
                      "Shareholder Yield %": _n(df, "Shareholder Yield %"),
                      "Composite value (0-100)": comp})
    t["Rank"] = comp.rank(ascending=False, method="min")
    t["Pass"] = t["Rank"] <= 50
    t = _finish(t, comp.notna())
    return t.sort_values(["Pass", "Composite value (0-100)"], ascending=[False, False])


def weiss(df: pd.DataFrame) -> pd.DataFrame:
    """Weiss: dividend-yield channel cannot be built; show the other checks we hold."""
    d = _derived(df)
    div, payout = d["div"], _n(df, "Payout %")
    cr, de = _n(df, "Current Ratio"), _n(df, "Debt / Equity")
    t = pd.DataFrame({**_base(df), "Price": d["price"], "Div Yield %": div,
                      "Payout %": payout, "Current Ratio": cr, "Debt / Equity": de})
    _checks(t, {
        "Dividend paid (yield > 0)": div > 0,
        "Payout <= 50%": payout <= 50,
        "Current Ratio >= 2": cr >= 2,
        "Debt/Equity <= 0.5": de <= 0.5,
    })
    t["Pass"] = t["Checks"] == 4
    t = _finish(t, div.notna())
    return t.sort_values(["Pass", "Checks", "Div Yield %"], ascending=[False, False, False])


def fama_french(df: pd.DataFrame) -> pd.DataFrame:
    """Fama-French five factors: value, profitability, conservative investment in this scan."""
    d = _derived(df)
    bm = 1.0 / d["pb"]
    gpa = _n(df, "GP/Assets %")
    ag = _n(df, "Asset Gr %")
    parts = [_rank(bm, True), _rank(gpa, True), _rank(ag, False)]
    comp = _row_mean(parts)
    t = pd.DataFrame({**_base(df), "Price": d["price"],
                      "Book/market (1 / P/B)": bm,
                      "Profitability (GP/Assets % source)": gpa,
                      "Asset growth % (investment, lower is better)": ag,
                      "Composite (0-100)": comp})
    t["Pass"] = _rank(comp, True) >= 2.0 / 3.0 * 100.0 - 1e-9
    t = _finish(t, comp.notna())
    return t.sort_values(["Pass", "Composite (0-100)"], ascending=[False, False])


def pabrai(df: pd.DataFrame) -> pd.DataFrame:
    """Pabrai: buy at least 50% below intrinsic value (the app's fair value)."""
    price, fv = _n(df, "Price"), _n(df, "Fair Value")
    gap = (fv - price) / fv * 100.0
    t = pd.DataFrame({**_base(df), "Price": price, "Fair Value": fv,
                      "Discount to fair value %": gap,
                      "Buy at or below (50% of fair value)": fv * 0.5})
    t["Pass"] = price <= 0.5 * fv
    t = _finish(t, price.notna() & fv.notna())
    return t.sort_values(["Pass", "Discount to fair value %"], ascending=[False, False])


def zweig(df: pd.DataFrame) -> pd.DataFrame:
    """Zweig (AAII approach): strong growth, a P/E band, positive momentum, no ADR/REIT."""
    d = _derived(df)
    price, pe, growth = d["price"], d["pe"], d["growth"]
    rev3 = _n(df, "3Y Revenue Growth %")
    mom = _n(df, "12-1M Mom %")
    de = _n(df, "Debt / Equity")
    med_pe, med_de = pe.median(), de.median()
    sector, industry = _text(df, "Sector"), _text(df, "Industry")
    intl = _text(df, "Is International")
    not_adr = ~intl.str.contains("Yes", case=False, na=False)
    not_reit = ~(sector.str.contains("Real Estate", case=False, na=False)
                 | industry.str.contains("REIT", case=False, na=False))
    t = pd.DataFrame({
        **_base(df), "Price": price, "EPS Growth %": growth,
        "3Y Revenue Growth %": rev3, "P/E": pe, "Scan median P/E": med_pe,
        "12-1M Mom %": mom, "Debt / Equity": de,
        "Scan median Debt/Equity": med_de,
    })
    _checks(t, {
        "EPS growth >= 30%": growth >= 30,
        "3Y revenue growth >= 15%": rev3 >= 15,
        "P/E between 5 and 1.5x scan median": (pe > 5) & (pe < 1.5 * med_pe),
        "Momentum > 0": mom > 0,
        "Not an ADR or a REIT": not_adr & not_reit,
        "Debt/Equity <= scan median": de <= med_de,
    })
    t["Pass"] = t["Checks"] == 6
    t = _finish(t, price.notna() & pe.notna() & growth.notna() & rev3.notna()
                & mom.notna() & de.notna())
    return t.sort_values(["Pass", "Checks", "12-1M Mom %", "P/E"],
                         ascending=[False, False, False, True])


def acquirers_multiple(df: pd.DataFrame) -> pd.DataFrame:
    """Carlisle: the Acquirer's Multiple (EV / operating earnings), with cash and debt floors."""
    d = _derived(df)
    price = d["price"]
    am = _n(df, "EV / EBIT").where(lambda s: s > 0)
    fcf = _n(df, "FCF/EV %")
    de = _n(df, "Debt / Equity")
    sector = _text(df, "Sector")
    not_fin = ~sector.str.contains("Financ", case=False, na=False)
    t = pd.DataFrame({**_base(df), "Price": price,
                      "Acquirer's Multiple (EV/EBIT)": am,
                      "FCF/EV %": fcf, "Debt / Equity": de,
                      "Not a financial company": not_fin})
    _checks(t, {
        "EV/EBIT < 12": am < 12,
        "Positive FCF yield": fcf > 0,
        "Debt/Equity < 0.50": de < 0.50,
        "Not a financial company": not_fin,
    })
    t["Pass"] = t["Checks"] == 4
    t = _finish(t, price.notna() & am.notna() & fcf.notna() & de.notna())
    return t.sort_values(["Pass", "Checks", "Acquirer's Multiple (EV/EBIT)"],
                         ascending=[False, False, True])


def fundsmith(df: pd.DataFrame) -> pd.DataFrame:
    """Fundsmith: high returns on capital, cash-backed, little debt, in the screen's sectors."""
    d = _derived(df)
    price, eps = d["price"], d["eps"]
    roe, fcf = _n(df, "ROE %"), _n(df, "FCF/EV %")
    ic, net_cash = _n(df, "Interest Cov"), _n(df, "Net Cash / Sh ($)")
    # Net debt per share is minus net cash per share. Divide by EPS (= price / P/E)
    # to get net debt against net profit, the same ratio Stockopedia's screen uses.
    net_debt_to_profit = (-net_cash) / eps.where(eps > 0)
    sector = _text(df, "Sector")
    allowed = {"Consumer Cyclical", "Consumer Defensive", "Technology",
               "Communication Services", "Healthcare", "Industrials"}
    in_sector = sector.isin(allowed)
    t = pd.DataFrame({**_base(df), "Price": price,
                      "ROE % (ROCE stand-in)": roe, "FCF/EV %": fcf,
                      "Interest Cov": ic,
                      "Net debt / net profit": net_debt_to_profit,
                      "Sector in the screen list": in_sector})
    _checks(t, {
        "ROE >= 14%": roe >= 14,
        "FCF/EV >= 3.3%": fcf >= 3.3,
        "Interest cover >= 10x": ic >= 10,
        "Net debt <= 5x net profit": net_debt_to_profit <= 5,
        "Sector in the screen list": in_sector,
    })
    t["Pass"] = t["Checks"] == 5
    t = _finish(t, price.notna() & roe.notna() & fcf.notna() & ic.notna()
                & net_cash.notna())
    return t.sort_values(["Pass", "Checks", "FCF/EV %"],
                         ascending=[False, False, False])


def rule_of_thumb(df: pd.DataFrame) -> pd.DataFrame:
    """AAII Fundamental Rule of Thumb: earnings yield + retained/book + dividend yield."""
    d = _derived(df)
    price, pe, pb, div = d["price"], d["pe"], d["pb"], d["div"]
    eps, bvps = price / pe, price / pb
    dps = price * div / 100.0
    ey = 100.0 / pe
    retained = (eps - dps) / bvps * 100.0
    score = ey + retained + div
    de = _n(df, "Debt / Equity")
    med_de = de.median()
    sector, industry = _text(df, "Sector"), _text(df, "Industry")
    intl = _text(df, "Is International")
    not_adr = ~intl.str.contains("Yes", case=False, na=False)
    not_reit = ~(sector.str.contains("Real Estate", case=False, na=False)
                 | industry.str.contains("REIT", case=False, na=False))
    eligible = not_adr & not_reit & (de <= med_de) & score.notna()
    rank = score.where(eligible).rank(ascending=False, method="min")
    t = pd.DataFrame({**_base(df), "Price": price,
                      "Earnings yield %": ey,
                      "Earnings retained / book %": retained,
                      "Div Yield %": div, "Rule of Thumb score": score,
                      "Debt / Equity": de, "Scan median Debt/Equity": med_de,
                      "Score rank": rank})
    t["Pass"] = eligible & (rank <= 50)
    t = _finish(t, price.notna() & pe.notna() & pb.notna() & div.notna() & de.notna())
    return t.sort_values(["Pass", "Rule of Thumb score"], ascending=[False, False])


def schloss(df: pd.DataFrame) -> pd.DataFrame:
    """Schloss: below book, profitable, modest debt, neglected and near the low."""
    d = _derived(df)
    price, pe, pb = d["price"], d["pe"], d["pb"]
    de = _n(df, "Debt / Equity")
    pos = _n(df, "52W Pos %")
    med_de = de.median()
    low_cut = pos.quantile(1.0 / 3.0)
    t = pd.DataFrame({**_base(df), "Price": price, "P/B": pb, "P/E": pe,
                      "Debt / Equity": de, "Scan median Debt/Equity": med_de,
                      "52W Pos %": pos, "Near-low cut (bottom third)": low_cut})
    _checks(t, {
        "Below book (P/B < 1)": pb < 1.0,
        "Positive earnings (P/E > 0)": pe > 0,
        "Debt/Equity below scan median": de < med_de,
        "In bottom third of 52W range": pos <= low_cut,
    })
    t["Pass"] = t["Checks"] == 4
    t = _finish(t, price.notna() & pe.notna() & pb.notna() & de.notna() & pos.notna())
    return t.sort_values(["Pass", "Checks", "P/B"], ascending=[False, False, True])


def minervini(df: pd.DataFrame) -> pd.DataFrame:
    """Minervini trend template: the four parts today's scan can check."""
    d = _derived(df)
    price = d["price"]
    low, high = _n(df, "52W Low"), _n(df, "52W High")
    mom = _n(df, "12-1M Mom %")
    trend = _text(df, "200 Trend")
    trend_known = trend.isin(["Above 200-DMA", "Below 200-DMA"])
    above_200 = trend == "Above 200-DMA"
    rs = _rank(mom, True)
    in_range = (low > 0) & (high > 0)
    t = pd.DataFrame({**_base(df), "Price": price, "52W Low": low, "52W High": high,
                      "12-1M Mom %": mom, "RS percentile": rs, "200 Trend": trend})
    _checks(t, {
        "Price above 200-DMA": above_200,
        "At least 30% above 52-week low": in_range & (price >= 1.3 * low),
        "Within 25% of 52-week high": in_range & (price >= 0.75 * high),
        "RS percentile >= 70": rs >= 70,
    })
    t["Pass"] = t["Checks"] == 4
    t = _finish(t, price.notna() & low.notna() & high.notna() & mom.notna() & trend_known)
    return t.sort_values(["Pass", "Checks", "RS percentile"], ascending=[False, False, False])


def qmj(df: pd.DataFrame) -> pd.DataFrame:
    """AQR Quality minus Junk, using the scan's stand-ins for each part."""
    roe, gpa, acc = _n(df, "ROE %"), _n(df, "GP/Assets %"), _n(df, "Accruals %")
    eg, rev3 = _n(df, "EPS Growth %"), _n(df, "3Y Revenue Growth %")
    de, vol, beta = _n(df, "Debt / Equity"), _n(df, "3Y Vol %"), _n(df, "Beta")
    sy = _n(df, "Shareholder Yield %")
    profit = _row_mean([_rank(roe, True), _rank(gpa, True), _rank(acc, False)])
    growth = _row_mean([_rank(eg, True), _rank(rev3, True)])
    safety = _row_mean([_rank(de, False), _rank(vol, False), _rank(beta, False)])
    payout = _rank(sy, True)
    comp = _row_mean([profit, growth, safety, payout])
    pct = _rank(comp, True)
    n_scored = int(comp.notna().sum())
    top_cut = max(1, n_scored // 3)
    t = pd.DataFrame({**_base(df), "Price": _derived(df)["price"],
                      "Profitability (0-100)": profit, "Growth (0-100)": growth,
                      "Safety (0-100)": safety, "Payout (0-100)": payout,
                      "Quality composite (0-100)": comp, "Percentile": pct})
    t["Pass"] = comp.rank(ascending=False, method="min") <= top_cut
    t = _finish(t, comp.notna())
    return t.sort_values(["Pass", "Quality composite (0-100)"], ascending=[False, False])


EVALUATORS = {
    "buffett": buffett, "graham": graham, "lynch": lynch, "greenblatt": greenblatt,
    "piotroski": piotroski, "oneil": oneil, "cramer": cramer, "vanguard": vanguard,
    "blackrock": blackrock, "blackstone": blackstone, "neff": neff, "dreman": dreman,
    "oshaughnessy": oshaughnessy, "weiss": weiss, "fama_french": fama_french,
    "pabrai": pabrai, "zweig": zweig, "carlisle": acquirers_multiple,
    "fundsmith": fundsmith, "rule_of_thumb": rule_of_thumb,
    "schloss": schloss, "minervini": minervini, "qmj": qmj,
}


# --------------------------------------------------------------------- the methods
METHODS: list[dict] = [
    {
        "key": "berkshire",
        "name": "Berkshire Hathaway — Buffett & Munger",
        "who": "Warren Buffett and Charlie Munger",
        "what": "A wonderful business at a fair price, run with little debt, bought with a "
                "margin of safety below what its cash is worth.",
        "status": "Part in this data",
        "pass": "5 of 5 checks (ROE, interest cover, free cash flow, ROIC spread, price at or below the safe-buy line, a margin below fair value).",
        "rules": [
            ("Owner earnings", "Reported earnings + non-cash charges - maintenance capex. "
             "The scan holds FCF (operating cash - total capex) as the stand-in.", "1986 letter"),
            ("Return on equity", "The Fortune study Buffett cites: average ROE above 20% over "
             "10 years, no year below 15%. The scan holds one year, so 15% is the floor used.", "1987 letter"),
            ("Low debt", "Good returns on equity with little or no debt. No fixed number in the "
             "letters. The app uses interest cover >= 5x.", "1989 and 2014 letters"),
            ("Margin of safety", "Buy only when value is clearly above price. No fixed percent "
             "is published. The app uses its own fair value.", "1992 letter"),
            ("Wonderful at a fair price", "Better a wonderful company at a fair price than a "
             "fair company at a wonderful price.", "1989 letter"),
        ],
        "source": "berkshirehathaway.com/letters (1986, 1987, 1989, 1992, 2014); Owner's Manual",
        "needs": "10 years of ROE and the full cash-flow statement for exact owner earnings",
        "buy": "At or below the safe-buy price (a margin of safety below fair value).",
        "sell": "When the price is above fair value, the business no longer earns good returns, "
                "or the money has a better place to go.",
        "func": "buffett",
    },
    {
        "key": "graham",
        "name": "Benjamin Graham",
        "who": "Benjamin Graham, The Intelligent Investor",
        "what": "Buy a dollar of assets and earnings for well under a dollar, with a strong "
                "balance sheet.",
        "status": "Part in this data",
        "pass": "4 of 4 checks (price at or below the Graham Number, P/E <= 15, P/B <= 1.5, current ratio >= 2).",
        "rules": [
            ("Graham Number", "sqrt(22.5 x EPS x book value per share). Buy at or below it. "
             "22.5 is P/E 15 x P/B 1.5.", "The Intelligent Investor ch. 14"),
            ("Moderate P/E", "Price <= 15 x average earnings of the past 3 years. The scan "
             "holds trailing P/E.", "ch. 14, rule 6"),
            ("Moderate P/B", "Price <= 1.5 x book value. P/E x P/B <= 22.5.", "ch. 14, rule 7"),
            ("Financial condition", "Current assets >= 2 x current liabilities.", "ch. 14, rule 2"),
            ("Earnings stability and dividends", "Some earnings in each of 10 years; dividends "
             "for 20 years.", "ch. 14, rules 3 and 4"),
        ],
        "source": "The Intelligent Investor (1973 ed.), ch. 14; grahamvalue.com",
        "needs": "10-year EPS history and 20-year dividend record for the full defensive list",
        "buy": "At or below the Graham Number. A common rule of thumb is two-thirds of it.",
        "sell": "Above the Graham Number the stock is no longer a Graham buy.",
        "func": "graham",
    },
    {
        "key": "lynch",
        "name": "Peter Lynch",
        "who": "Peter Lynch, One Up on Wall Street",
        "what": "Know what you own, and pay a P/E below the growth rate.",
        "status": "Part in this data",
        "pass": "PEG at or below 1, or the dividend-adjusted test at 2 or more.",
        "rules": [
            ("PEG", "P/E / earnings growth. Half the growth rate is very attractive; twice "
             "the growth rate is poor.", "One Up on Wall Street"),
            ("Dividend-adjusted test", "(growth % + dividend yield %) / P/E. 2 or more is what "
             "he wants; under 1 is poor.", "One Up on Wall Street"),
            ("Net cash per share", "(cash + securities - long-term debt) / shares. Subtract it "
             "from the price to see what you pay for the business.", "One Up on Wall Street"),
            ("Sell rule", "Sell a slow grower or stalwart after a 30-50% gain, or when the "
             "story breaks.", "One Up on Wall Street"),
        ],
        "source": "One Up on Wall Street; AAII Lynch screen notes",
        "needs": "long-term earnings growth estimate; the scan holds one-year EPS growth only",
        "buy": "PEG at or below 1; at 0.5 the stock is very attractive by his rule.",
        "sell": "PEG at or above 2, the story breaks, or a stalwart has gained 30-50%.",
        "func": "lynch",
    },
    {
        "key": "greenblatt",
        "name": "Joel Greenblatt — Magic Formula",
        "who": "Joel Greenblatt",
        "what": "Cheap on earnings and high on return on capital. Rank both, buy the best, "
                "hold one year.",
        "status": "Part in this data",
        "pass": "Combined rank in the top 30 of today's scan.",
        "rules": [
            ("Earnings yield", "EBIT / enterprise value. The scan holds EV/EBIT, its inverse.", "The Little Book That Still Beats the Market"),
            ("Return on capital", "EBIT / (net working capital + net fixed assets). The scan "
             "holds no working-capital or fixed-asset lines; gross profit/assets is the "
             "tested stand-in.", "The Little Book That Still Beats the Market"),
            ("Portfolio", "20-30 stocks, bought 5-7 at a time; sell after one year.", "The Little Book"),
        ],
        "source": "The Little Book That Still Beats the Market; AAII Magic Formula notes",
        "needs": "net working capital and net fixed assets for the exact return on capital",
        "buy": "Top 30 of the combined rank (earnings yield rank + return on capital rank).",
        "sell": "Sell after one year and re-rank. No stop loss in the book.",
        "func": "greenblatt",
    },
    {
        "key": "piotroski",
        "name": "Joseph Piotroski — F-score",
        "who": "Joseph Piotroski",
        "what": "Nine accounting checks from two years of filings. Buy the high scores among "
                "cheap stocks.",
        "status": "Applied",
        "pass": "F-score 7 or more and P/B at or below 1.5.",
        "rules": [
            ("F-score", "9 tests: ROA > 0, cash flow > 0, ROA up, cash flow > ROA, debt down, "
             "current ratio up, no new shares, gross margin up, asset turnover up.", "Piotroski (2000)"),
            ("Use", "Buy high F-score names inside the cheap (high book/market) group.", "Piotroski (2000)"),
        ],
        "source": "Piotroski, 'Value Investing: The Use of Historical Financial Statement Information' (2000)",
        "needs": "the scan already computes the F-score from two 10-K years",
        "buy": "F-score 7 or more, with P/B <= 1.5 as the cheap test.",
        "sell": "Yearly rebalance: the paper measures one-year returns.",
        "func": "piotroski",
    },
    {
        "key": "oneil",
        "name": "William O'Neil — CANSLIM",
        "who": "William O'Neil, Investor's Business Daily",
        "what": "Fast-growing leaders at a new high in a rising market, with a hard 7-8% stop.",
        "status": "Part in this data",
        "pass": "5 of 5 checks (EPS growth, ROE, relative strength, 200-day trend, positive cash flow).",
        "rules": [
            ("C — current earnings", "Quarterly EPS up 25% or more from a year earlier.", "How to Make Money in Stocks"),
            ("A — annual earnings", "Earnings up each year; ROE at least 17%.", "How to Make Money in Stocks"),
            ("L — leader", "Relative strength rating at least 80. Here it is the percentile inside "
             "today's scan list.", "How to Make Money in Stocks"),
            ("M — market direction", "Buy only in a confirmed uptrend (price above its 200-day line).", "IBD"),
            ("S — supply and demand", "Breakout volume 40-50% above the 50-day average.", "How to Make Money in Stocks"),
            ("Sell rule", "Stop loss at 7-8% below the buy price; take most profit at +20-25%.", "How to Make Money in Stocks"),
        ],
        "source": "How to Make Money in Stocks; IBD University",
        "needs": "daily base shape, pivot point and breakout volume for the buy point",
        "buy": "At the breakout pivot on volume. The scan has no base shape, so it marks the "
               "7.5% stop and the 20-25% target instead.",
        "sell": "Stop at 7-8% below the buy price; take profit at +20-25%; sell on a high-volume "
                "break of the 50-day line.",
        "func": "oneil",
    },
    {
        "key": "cramer",
        "name": "Jim Cramer",
        "who": "Jim Cramer, Mad Money",
        "what": "Multiple against growth, buy on a pullback, capped position size, and no "
                "excuses when the story breaks.",
        "status": "Part in this data",
        "pass": "4 of 5 checks (PEG, 5-10% pullback, covered 2.5% dividend, interest cover, cash flow).",
        "rules": [
            ("PEG", "PEG <= 1 is cheap; PEG >= 2 is too expensive. P/E twice the growth rate "
             "is too much.", "CNBC, TheStreet"),
            ("Entry", "Wait for a 5-10% pullback from the high; do not buy at a 52-week high.", "CNBC"),
            ("Dividend", "Blue chip with a yield of 2.5% or more, covered by earnings.", "Real Money"),
            ("Debt", "Prefers little or no debt.", "Real Money"),
            ("Position size", "No more than 20% of the portfolio in one stock or sector; 5-25 names.", "CNBC, TheStreet"),
            ("Sell discipline", "Accounting irregularity or a broken thesis: sell. Wait two good "
             "quarters after a miss, and 30 days after a warning.", "CNBC, Get Rich Carefully"),
        ],
        "source": "CNBC articles; Real Money; Get Rich Carefully; Action Alerts PLUS rules",
        "needs": "earnings warning dates, analyst upgrades, same-store sales and sector news",
        "buy": "In a 5-10% pullback from the 52-week high, with PEG at or below 1.",
        "sell": "PEG at or above 2, thesis broken, accounting problem, or a better name to fund.",
        "func": "cramer",
    },
    {
        "key": "vanguard",
        "name": "Vanguard — factor funds",
        "who": "Vanguard Quantitative Equity",
        "what": "Low-cost index core, plus factor funds that rank value, quality and momentum.",
        "status": "Part in this data",
        "pass": "Top third of the composite, after dropping the most volatile fifth.",
        "rules": [
            ("Value", "Book/price, earnings/price, cash flow/price.", "Vanguard factor fund fact sheets"),
            ("Quality", "Profitability (ROE), low leverage, low accruals, low share issuance.", "Vanguard / FTSE factor rules"),
            ("Momentum", "Return over months 12 to 1.", "FTSE factor rules"),
            ("Low volatility", "Lowest return volatility.", "Vanguard VFMV"),
            ("Multifactor", "Drop the 20% most volatile names, then rank momentum + quality + value "
             "in equal weight, inside size buckets.", "Vanguard VFMF fact sheet"),
            ("Cost", "Gross return minus costs = the return the owner keeps.", "John Bogle"),
        ],
        "source": "Vanguard factor fact sheets; FTSE Global Factor Index Series Ground Rules; Bogle",
        "needs": "sales/price, share issuance and size buckets for the full Vanguard model",
        "buy": "Top third of this scan's composite. Vanguard targets the best-scoring third "
               "and weights by factor score (Morningstar description).",
        "sell": "When a name falls out of the top third at a rebalance.",
        "func": "vanguard",
    },
    {
        "key": "blackrock",
        "name": "BlackRock — factor risk (Aladdin)",
        "who": "BlackRock and iShares",
        "what": "Factor exposures as Z-scores against the market: value, quality, momentum, "
                "low volatility. Aladdin adds a risk model and stress tests.",
        "status": "Part in this data",
        "pass": "Composite Z above zero (better than the scan average).",
        "rules": [
            ("Value", "Earnings yield and dividend yield.", "BlackRock Fundamental Risk for Equities"),
            ("Quality", "Profitability and low leverage. The sign on leverage is negative.", "BlackRock BFRE"),
            ("Momentum", "12-month return, with short-term reversal as a risk.", "BlackRock BFRE"),
            ("Low volatility", "Return volatility.", "BlackRock BFRE"),
            ("Z-score", "Standard deviations from the universe average, clipped at -3 and +3.", "Aladdin factor box"),
            ("Risk model", "Aladdin runs thousands of risk factors and stress tests; this page "
             "runs the four public factor scores only.", "BlackRock Aladdin"),
        ],
        "source": "BlackRock equity factor exposure methodology; Aladdin Risk page",
        "needs": "the factor covariance matrix and risk model for Aladdin itself",
        "buy": "A positive composite Z (better than the list average).",
        "sell": "At a factor review, when a name's composite Z turns negative or leaves the index.",
        "func": "blackrock",
    },
    {
        "key": "blackstone",
        "name": "Blackstone — private markets",
        "who": "Blackstone (Blackstone PE, BREIT, BCRED)",
        "what": "Buy whole businesses and property with debt, improve them, and sell. This is "
                "not a public-stock screen; only the cash-flow and debt checks carry over.",
        "status": "Part in this data",
        "pass": "3 of 3 checks (cash yield at or above the scan median, interest cover, Altman Z).",
        "rules": [
            ("Cash flow yield", "Cash flow against the price paid. No public threshold is "
             "published; the scan compares with its own median.", "Blackstone 10-K"),
            ("Interest cover", "BCRED reports average interest cover of 2.3x at underwriting.", "BCRED 2026 report"),
            ("Leverage", "BREIT targets about 60% leverage; BCRED runs 0.8x fund debt/equity.", "BREIT prospectus; BCRED"),
            ("Return", "IRR on dated cash flows and MOIC = value / invested capital.", "Blackstone 10-K"),
            ("Buy and improve", "Operational work, follow-on deals, NOI and margin growth.", "Blackstone calls"),
        ],
        "source": "Blackstone 10-K and reports; BREIT prospectus; BXPE/BXMT/BCRED filings",
        "needs": "deal cash flows, appraisals and loan terms; a public stock has none of these",
        "buy": "Private deal only. The public screen marks stocks with cash yield above the "
               "list median, interest cover >= 2.3x and Altman Z >= 3.",
        "sell": "Private exit. No public price rule is published.",
        "func": "blackstone",
    },
    {
        "key": "neff",
        "name": "John Neff",
        "who": "John Neff",
        "what": "Low P/E against the market with a growing dividend; total return near twice "
                "the market.",
        "status": "Part in this data",
        "pass": "3 of 3 checks (P/E band, EPS growth band, total return ratio).",
        "rules": [
            ("Total return ratio", "(EPS growth % + dividend yield %) / P/E. He wanted it about "
             "twice the market average.", "Morningstar; AAII"),
            ("P/E", "40-60% of the market's P/E; growth of 7-20%.", "AAII Neff screen"),
        ],
        "source": "AAII John Neff screen; Morningstar",
        "needs": "long-term growth estimates; the scan median is used as the market stand-in",
        "buy": "P/E 40-60% of the scan median, EPS growth 7-20%, and total return ratio at "
               "least twice the scan median ratio.",
        "sell": "No fixed sell price; he sold when the low P/E closed or the dividend was cut.",
        "func": "neff",
    },
    {
        "key": "dreman",
        "name": "David Dreman",
        "who": "David Dreman",
        "what": "Contrarian low P/E, with a dividend and a balance sheet no worse than the list.",
        "status": "Part in this data",
        "pass": "5 of 5 checks (cheap P/E, below median P/E, dividend, debt, growth).",
        "rules": [
            ("P/E", "Bottom 40% of the list and below the market P/E.", "AAII Dreman screen"),
            ("Dividend", "Yield of 1.5% or more.", "AAII"),
            ("Debt", "Liabilities below the sector median. The scan uses its own median.", "AAII"),
            ("Growth", "EPS growth at or above the median.", "AAII"),
        ],
        "source": "AAII Dreman contrarian screen notes",
        "needs": "sector medians and analyst estimates",
        "buy": "Passes the low P/E, dividend, debt and growth filters.",
        "sell": "When the P/E gap closes or the dividend is cut.",
        "func": "dreman",
    },
    {
        "key": "oshaughnessy",
        "name": "James O'Shaughnessy",
        "who": "James O'Shaughnessy, What Works on Wall Street",
        "what": "A composite of value ratios, ranked across the market.",
        "status": "Part in this data",
        "pass": "Composite value rank in the top 50 of today's scan.",
        "rules": [
            ("Composite value", "Average percentile across P/S, P/E, P/B, P/CF, EBITDA/EV and "
             "shareholder yield. The scan holds P/E, P/B, FCF/EV and shareholder yield.", "What Works on Wall Street"),
            ("Cornerstone value", "Large cap, high dividend yield, ranked.", "OSAM"),
        ],
        "source": "What Works on Wall Street; OSAM research",
        "needs": "P/S and EV/EBITDA; FCF/EV stands in for P/CF here",
        "buy": "Top 50 by the composite value score.",
        "sell": "Yearly rebalance.",
        "func": "oshaughnessy",
    },
    {
        "key": "weiss",
        "name": "Geraldine Weiss — dividend yield",
        "who": "Geraldine Weiss, IQ Trends",
        "what": "Buy a blue chip when its dividend yield is at the high end of its own history; "
                "sell when the yield is at the low end.",
        "status": "Not in this data",
        "pass": "4 of 4 listed filters. The yield channel (the main rule) is not computed.",
        "rules": [
            ("Buy zone", "Yield at or above the stock's own historical high yield. Price = "
             "dividend / high yield.", "AAII Weiss screen"),
            ("Sell zone", "Yield at or below its historical low yield. Price = dividend / low yield.", "AAII"),
            ("Blue-chip filters", "Dividend raised at least 5 times in 12 years; earnings up in "
             "7 of 12 years; 25 years of dividends; payout <= 50%.", "AAII"),
        ],
        "source": "AAII Geraldine Weiss screens; IQ Trends",
        "needs": "7-20 years of annual dividends and prices per stock; the scan holds today's "
                 "yield only",
        "buy": "Not computed: the yield channel needs years of dividend history.",
        "sell": "Not computed: same reason. The payout, current ratio and debt filters are shown.",
        "func": "weiss",
    },
    {
        "key": "fama_french",
        "name": "Fama-French five factors",
        "who": "Eugene Fama and Kenneth French; AQR",
        "what": "The academic factor model: value, profitability, conservative investment, "
                "size and market.",
        "status": "Part in this data",
        "pass": "Top third of the three-factor composite.",
        "rules": [
            ("Value (HML)", "Book/market.", "Fama-French (2015)"),
            ("Profitability (RMW)", "Operating profit / book equity. Gross profit/assets is the "
             "closest scan field.", "Fama-French (2015)"),
            ("Investment (CMA)", "Asset growth: conservative (low growth) is better.", "Fama-French (2015)"),
            ("Momentum (UMD)", "12-1 return; not in the five-factor model but tested beside it.", "Fama-French data library"),
            ("Quality minus junk", "Profitability, growth and safety, from AQR.", "AQR QMJ"),
        ],
        "source": "Fama-French (2015); French data library; AQR QMJ and BAB papers",
        "needs": "size and market factors need the whole market, not one index scan",
        "buy": "Top third of the three-factor composite.",
        "sell": "Yearly rebalance. The project's measured results are in reports/factor_lab.md.",
        "func": "fama_french",
    },
    {
        "key": "pabrai",
        "name": "Mohnish Pabrai — Dhandho",
        "who": "Mohnish Pabrai",
        "what": "Buy at least 50% below intrinsic value, in a simple business you understand.",
        "status": "Applied",
        "pass": "Price at or below 50% of the app's fair value.",
        "rules": [
            ("Discount", "Price at least 50% below intrinsic value, today and in 2-3 years.", "The Dhandho Investor"),
            ("Questions", "Circle of competence, a moat, able and honest managers, minimal downside.", "The Dhandho Investor"),
        ],
        "source": "The Dhandho Investor; Pabrai interviews",
        "needs": "your own intrinsic value; the app's fair value is the median of its models",
        "buy": "At or below 50% of the app's fair value.",
        "sell": "When price reaches intrinsic value or the business changes.",
        "func": "pabrai",
    },
    {
        "key": "zweig",
        "name": "Martin Zweig — GARP growth",
        "who": "Martin Zweig, Winning on Wall Street",
        "what": "Strong earnings and sales growth at a P/E that is not too low and not too "
                "high, with positive price strength and moderate debt.",
        "status": "Part in this data",
        "pass": "6 of 6 checks (EPS growth >= 30%, 3-year sales growth >= 15%, P/E band, "
                "momentum, ADR/REIT exclusion, debt at or below the scan median).",
        "rules": [
            ("Earnings growth", "Same-quarter EPS growth positive for four quarters and "
             "3-year annualized EPS growth of at least 15%; the last quarter's growth should "
             "also be at least 30% or above the 3-year rate. The scan holds one EPS growth "
             "number, so 30% or more is the floor used.", "AAII Zweig screen; Winning on Wall Street (1997)"),
            ("Sales growth", "Annualized sales growth of at least 15% over the last three "
             "fiscal years.", "AAII Zweig screen"),
            ("P/E band", "P/E above 5.0 and below 1.5 times the median P/E of the stock "
             "universe. The scan's own median P/E is the universe here.", "AAII Zweig screen"),
            ("Relative price strength", "Positive relative strength against the S&P 500 over "
             "the last 26 weeks. Stand-in: 12-1 price momentum above zero.", "AAII Zweig screen"),
            ("Exclusions", "No ADR or ADS, and no REIT or closed-end fund. The scan checks "
             "Is International = No and the Sector/Industry label for REIT.", "AAII Zweig screen"),
            ("Debt and liquidity", "Debt moderate against industry norms, volume in the top "
             "75% of the universe and no heavy insider selling. Stand-in: Debt/Equity at or "
             "below the scan median; volume and insider selling are not checked.", "AAII Zweig screen"),
        ],
        "source": "AAII Journal, 'Martin Zweig's Winning Approach to Investing in Long-Term "
                  "Growth Stocks' (May 2008); Martin Zweig, Winning on Wall Street (1997)",
        "needs": "four quarters of EPS and sales growth, 3-year EPS growth, 26-week "
                 "relative strength against the S&P 500, average trading volume and insider selling data",
        "buy": "Passes all six checks; the P/E ceiling is 1.5 times the scan median P/E times EPS.",
        "sell": "No fixed price sell rule in the AAII summary; it is a monthly re-ranked list. "
                "A momentum turn negative fails a check.",
        "func": "zweig",
    },
    {
        "key": "carlisle",
        "name": "Tobias Carlisle — Acquirer's Multiple",
        "who": "Tobias Carlisle, The Acquirer's Multiple",
        "what": "Buy the whole business cheap: enterprise value against operating earnings, "
                "with cash-backed earnings, modest debt and no financials.",
        "status": "Part in this data",
        "pass": "4 of 4 checks (EV/EBIT under 12, positive FCF yield, Debt/Equity under "
                "0.50, not a financial company).",
        "rules": [
            ("Acquirer's Multiple", "Enterprise value / operating earnings. The scan holds "
             "EV / EBIT, which is close but uses reported EBIT rather than operating earnings "
             "built from the income statement.", "The Acquirer's Multiple (2017); acquirersmultiple.com"),
            ("Cheapness", "Carlisle's site screen used a multiple below 12x in its November "
             "2026 update; in a 2019 podcast interview he said he likes to buy below 10x.", "acquirersmultiple.com screen update (Nov 2026); DIY Investing podcast (2019)"),
            ("Cash and debt", "Positive free cash flow yield and debt/equity below 50%, from "
             "the site's filters. He also asks for solvency and liquid assets, with earnings "
             "backed by cash.", "acquirersmultiple.com screen update (Nov 2026); The Acquirer's Multiple"),
            ("Universe", "Financial companies are left out because debt is part of how they "
             "operate, so enterprise value is not comparable.", "acquirersmultiple.com FAQ"),
            ("5-year return on assets", "The site includes five-year average return on "
             "assets above 15%. The scan holds one year of ROE, not five-year ROA, so this "
             "check is not run.", "acquirersmultiple.com screen update (Nov 2026)"),
        ],
        "source": "Tobias Carlisle, The Acquirer's Multiple (2017); acquirersmultiple.com FAQ, "
                  "formula page and November 2026 screen update; DIY Investing podcast (2019)",
        "needs": "operating earnings built from the income statement and five-year average "
                 "return on assets; EV/EBIT is the app's stand-in",
        "buy": "EV/EBIT below 12x (he prefers below 10x), positive free cash flow yield, "
               "debt/equity under 0.50, and not a financial company.",
        "sell": "No fixed sell rule in the book. In the 2019 podcast he said he may sell as "
                "the multiple moves to 15-20x.",
        "func": "carlisle",
    },
    {
        "key": "fundsmith",
        "name": "Terry Smith — Fundsmith quality",
        "who": "Terry Smith, Fundsmith",
        "what": "Own high-quality businesses that earn high returns on capital in cash, need "
                "little debt, and grow at a price that is not too high.",
        "status": "Part in this data",
        "pass": "5 of 5 checks (ROE >= 14%, FCF yield >= 3.3%, interest cover >= 10x, "
                "net debt <= 5x net profit, sector in the screen list).",
        "rules": [
            ("Return on capital", "High return on operating capital employed, in cash. The "
             "Stockopedia Fundsmith screen asks for ROCE above 14%; the scan holds ROE, "
             "which is the stand-in.", "Fundsmith Owner's Manual; Stockopedia Terry Smith screen"),
            ("Valuation", "Attractive free cash flow valuation: the Stockopedia screen asks "
             "for price/free cash flow below 30, which is a free cash flow yield of at least "
             "3.3%.", "Stockopedia Terry Smith screen; Fundsmith Owner's Manual"),
            ("Leverage", "No significant leverage: interest cover above 10x and net debt "
             "below 5 times net profit in the screen. Net debt per share is minus the scan's "
             "net cash per share; net profit is EPS from P/E times shares.", "Fundsmith Owner's Manual; Stockopedia Terry Smith screen"),
            ("Sectors", "The Stockopedia screen covers consumer, technology, communication, "
             "healthcare and industrial companies. Fundsmith also excludes several sectors "
             "outright (such as tobacco and defence); the scan's sector labels do not map to "
             "that list exactly.", "Stockopedia Terry Smith screen; Fundsmith fund factsheet"),
            ("Growth", "Growth from reinvesting cash at high returns. The screen asks for "
             "five-year free cash flow growth above 0%; the scan holds no five-year cash "
             "flow history.", "Fundsmith Owner's Manual"),
            ("Other filters", "Market capitalisation above 500 million pounds and operating "
             "margin above 15% in the Stockopedia screen; the scan holds neither field.", "Stockopedia Terry Smith screen"),
        ],
        "source": "Fundsmith Owner's Manual and fund criteria (fundsmith.co.uk); Stockopedia, "
                  "'Building a Terry Smith Portfolio with UK Shares' (Dec 2023)",
        "needs": "return on operating capital employed, operating margin, five-year free cash "
                 "flow growth and the Fundsmith sector exclusion list; ROE and FCF/EV are the "
                 "app's stand-ins",
        "buy": "All five checks: ROE at or above 14%, FCF yield at or above 3.3%, interest "
               "cover at or above 10x, net debt at or below 5 times net profit, and a sector "
               "in the screen list.",
        "sell": "Fundsmith is a long-term buy-and-hold fund and publishes no price sell rule. "
                "In this app a name leaves the list when a check fails.",
        "func": "fundsmith",
    },
    {
        "key": "rule_of_thumb",
        "name": "AAII — Fundamental Rule of Thumb",
        "who": "AAII Journal (2004), Fundamental Rule of Thumb screen",
        "what": "Add the earnings yield, the earnings kept in the business against book "
                "value, and the dividend yield; take the highest scores with modest debt.",
        "status": "Part in this data",
        "pass": "Top 50 scores of today's scan among the eligible names (ADR and REIT "
                "excluded, Debt/Equity at or below the scan median).",
        "rules": [
            ("Score", "Earnings yield (EPS / price) + earnings retained to book value "
             "((EPS - dividends per share) / book per share) + dividend yield. The screen "
             "takes the highest 50 scores.", "AAII Journal, 'Screening for Value Using the Fundamental Rule of Thumb' (Nov 2004)"),
            ("Balance sheet", "Total liabilities / total assets below the industry median. "
             "The scan holds Debt/Equity only, so Debt/Equity at or below the scan median is "
             "the stand-in.", "AAII Journal (Nov 2004)"),
            ("Exclusions", "No OTC stocks, ADRs, REITs or closed-end funds. The scan checks "
             "Is International = No and the Sector/Industry label for REIT; OTC and "
             "closed-end fund flags are not checked.", "AAII Journal (Nov 2004)"),
        ],
        "source": "AAII Journal, 'Screening for Value Using the Fundamental Rule of Thumb' "
                  "(November 2004)",
        "needs": "total liabilities and total assets by industry, and closed-end fund and OTC "
                 "flags; only names with a dividend yield on file are scored",
        "buy": "Top 50 scores among the names that pass the exclusions and debt check.",
        "sell": "The AAII article gives no sell rule; it tracks a monthly list.",
        "func": "rule_of_thumb",
    },
    {
        "key": "schloss",
        "name": "Walter Schloss — deep value",
        "who": "Walter Schloss",
        "what": "Buy neglected stocks below asset value, keep debt low, own a basket, "
                "and wait for price to close the gap to value.",
        "status": "Part in this data",
        "pass": "4 of 4 checks (P/B under 1, positive earnings, Debt/Equity below the scan "
                "median, 52-week range position in the bottom third of today's scan).",
        "rules": [
            ("Below asset value", "He looked for stocks selling below book or asset value, "
             "often at new lows. The app uses P/B below 1.0 as the price-below-book test.", "AAII Schloss profile; Ivey interview (2008)"),
            ("Neglected stocks", "Stocks at or near new lows and out of favour. The app "
             "takes the bottom third of today's scan by 52-week range position as the "
             "stand-in; he gave no fixed rule.", "AAII Schloss profile; Outstanding Investor Digest (1989)"),
            ("Debt and survival", "Check the balance sheet and avoid heavy debt. The app "
             "requires Debt/Equity below the scan median; he published no fixed number.", "AAII Schloss profile"),
            ("Diversification", "Own a basket: AAII reports up to about 100 holdings and no "
             "more than 20% in one stock.", "AAII Schloss profile"),
            ("Sell rule", "Sell when price reaches what he judged reasonable or fair value. "
             "He said he sometimes sold too soon; there is no fixed percentage rule.", "Outstanding Investor Digest (1989)"),
            ("Reported record", "AAII reports 15.7% a year for 1956-2000 against 11.2% for "
             "the market. That is a reported record, not a test of this screen.", "AAII Schloss profile"),
        ],
        "source": "AAII, 'Stock Screening With Walter Schloss'; Walter Schloss interviews in "
                  "Outstanding Investor Digest (1989) and Ivey Business Journal (2008)",
        "needs": "a net-net test needs current assets, all liabilities and preferred stock; "
                 "the scan holds P/B and current ratio only",
        "buy": "P/B below 1.0, positive earnings, Debt/Equity below the scan median, and a "
               "52-week range position in the bottom third of today's scan.",
        "sell": "When price approaches your estimate of value; no published fixed multiple.",
        "func": "schloss",
    },
    {
        "key": "minervini",
        "name": "Mark Minervini — trend template",
        "who": "Mark Minervini",
        "what": "Buy leaders in a confirmed uptrend, close to their 52-week high and well "
                "above their 52-week low; sell into strength and cut risk fast.",
        "status": "Part in this data",
        "pass": "4 of 4 available checks (price above the 200-DMA, at least 30% above the "
                "52-week low, within 25% of the 52-week high, 12-1 momentum percentile >= 70).",
        "rules": [
            ("Trend template (8 parts)", "Price above the 50-, 150- and 200-day averages; "
             "150 above 200; 200-day rising at least one month; 50 above 150 and 200; at "
             "least 30% above the 52-week low; within 25% of the 52-week high; relative "
             "strength rank 70 or more.", "Trade Like a Stock Market Wizard (2013)"),
            ("What the scan can check", "Price above 200-DMA, at least 30% above the 52-week "
             "low, within 25% of the 52-week high, and the 12-1 momentum percentile at 70 "
             "or more as the relative strength stand-in.", "Trade Like a Stock Market Wizard; app adaptation"),
            ("Not in the scan", "The 50-day and 150-day averages, their order against the "
             "200-day average, the 200-day slope, and the IBD relative strength rating.", "Trade Like a Stock Market Wizard; IBD"),
            ("Risk and sell", "Average gain about 10% with risk about 7%; sell half at +20%; "
             "move the stop to breakeven at 2R; in hostile markets tighten stops to 5-6% "
             "and take 10-12% profits.", "Think & Trade Like a Champion (2017)"),
        ],
        "source": "Mark Minervini, Trade Like a Stock Market Wizard (2013) and Think & Trade "
                  "Like a Champion (2017)",
        "needs": "50-day and 150-day moving averages, the 200-day slope and the IBD relative "
                 "strength rating",
        "buy": "All four available trend tests pass. The full template needs the two missing "
               "moving averages and the RS rating.",
        "sell": "He sells half at +20% and moves the stop to breakeven at 2R. This repo's "
                "2010-2025 test found holding 12 months did better than tight stops and targets.",
        "func": "minervini",
    },
    {
        "key": "qmj",
        "name": "AQR — Quality minus Junk",
        "who": "AQR (Asness, Frazzini and Pedersen)",
        "what": "Own profitable, growing, safe companies that pay cash to owners; avoid junk.",
        "status": "Part in this data",
        "pass": "Top third of today's scored names by the four-part quality composite "
                "(profitability, growth, safety, payout).",
        "rules": [
            ("Quality score", "Quality = profitability + growth + safety + payout. AQR scores "
             "each part from many accounting and market inputs.", "Asness, Frazzini & Pedersen, 'Quality Minus Junk' (2019)"),
            ("Profitability (stand-in)", "AQR uses gross profits, margins, return on equity and "
             "low accruals. The app averages the percentile ranks of ROE %, GP/Assets % and "
             "low Accruals %.", "'Quality Minus Junk' (2019)"),
            ("Growth (stand-in)", "AQR uses five-year growth in profitability. The app uses "
             "EPS growth and 3-year revenue growth.", "'Quality Minus Junk' (2019)"),
            ("Safety (stand-in)", "AQR uses low beta, low leverage and low volatility. The "
             "app ranks Debt/Equity, 3Y Vol % and Beta from low to high.", "'Quality Minus Junk' (2019)"),
            ("Payout (stand-in)", "AQR uses dividends, buybacks and low share issuance. The "
             "app uses Shareholder Yield % only.", "'Quality Minus Junk' (2019)"),
            ("Evidence", "US July 1957-December 2016: quality minus junk earned 0.29% a month "
             "(t 3.62) and was positive in 23 of 24 countries. Much of the gain reflects "
             "profitability.", "'Quality Minus Junk', Review of Accounting Studies (2019)"),
        ],
        "source": "Asness, Frazzini & Pedersen, 'Quality Minus Junk', Review of Accounting "
                  "Studies (2019)",
        "needs": "five-year profitability growth, share issuance and the full AQR inputs; "
                 "one-year growth and shareholder yield are the stand-ins",
        "buy": "Top third of today's scan by the composite quality score.",
        "sell": "AQR rebalances periodically and publishes no single-stock sell rule. In this "
                "app a name leaves when it drops out of the top third.",
        "func": "qmj",
    },
    {
        "key": "fisher",
        "name": "Philip Fisher — 15 points",
        "who": "Philip Fisher, Common Stocks and Uncommon Profits",
        "what": "Find exceptional growth companies through scuttlebutt research on products, "
                "management, margins and integrity; buy for the long term.",
        "status": "No numeric screen",
        "pass": "",
        "rules": [
            ("1-5: products, R&D and sales", "Products with years of sales potential; "
             "management committed to new products; effective R&D for its size; an "
             "above-average sales team; worthwhile margins.", "Common Stocks and Uncommon Profits"),
            ("6-10: operations and people", "A plan to keep or improve margins; strong "
             "employee and executive relations; management depth; good cost analysis and "
             "accounting controls; industry-specific strengths.", "Common Stocks and Uncommon Profits"),
            ("11-15: outlook and integrity", "A long-range profit outlook; future growth "
             "without heavy share dilution; candid management about problems; unquestioned "
             "integrity.", "Common Stocks and Uncommon Profits"),
            ("Scuttlebutt", "Check the business with customers, suppliers, competitors and "
             "former employees, not with market gossip.", "Common Stocks and Uncommon Profits"),
            ("Sell rule", "Sell when the reasons for owning the company no longer hold, not "
             "simply because the price rose. No PEG, target or fixed stop.", "Common Stocks and Uncommon Profits"),
        ],
        "source": "Philip Fisher, Common Stocks and Uncommon Profits (1958, revised 2003)",
        "needs": "judgment and company research; no numeric screen was published",
        "buy": "Not a formula. The scan shows the numbers; the 15 points need your own research.",
        "sell": "When the business or management quality deteriorates or the reason to own it "
                "no longer holds.",
        "func": None,
    },
    {
        "key": "spier",
        "name": "Guy Spier — mistake checklist",
        "who": "Guy Spier, Aquamarine Fund",
        "what": "Run a fixed checklist of past mistakes before buying and while holding; "
                "keep new positions small and avoid leverage and promotional management.",
        "status": "No numeric screen",
        "pass": "",
        "rules": [
            ("Debt and expansion", "Has the company taken on new debt, and why? Has leverage "
             "changed materially? Is it building a large new plant?", "Aquamarine Fund 2015 annual report"),
            ("Management and business", "Is it a roll-up? Does it have a promotional manager? Is "
             "it price-gouging customers?", "Aquamarine Fund 2015 annual report; YIS interview (2016)"),
            ("Motive check", "Does the investment produce a psychic rather than a financial "
             "gain?", "Aquamarine Fund 2015 annual report"),
            ("Sizing", "Limit a new position to 5-7% of the portfolio at purchase.", "Aquamarine Fund 2015 annual report"),
            ("Holdings list", "Run the checklist on existing holdings too, not only new buys. "
             "Sell when accounting or leverage deteriorates or the thesis changes.", "Aquamarine Fund 2015 annual report"),
            ("Reported record", "About 9.4% a year from September 1997 to 2025 against 9.2% "
             "for the S&P 500; 2008 was -46.7%. The fund wound down in 2026.", "Opalesque (2026); Aquamarine Fund reports"),
        ],
        "source": "Guy Spier, Aquamarine Fund 2015 annual report; YIS interview (2016); "
                  "Opalesque report on the 2026 wind-down",
        "needs": "judgment; Debt/Equity and Current Ratio are proxies for the leverage questions",
        "buy": "Not a formula. Use the checklist, and keep a new position at 5-7% of the portfolio.",
        "sell": "When accounting or leverage deteriorates or the reason you own it changes.",
        "func": None,
    },
    {
        "key": "judgment",
        "name": "Howard Marks, Seth Klarman, John Templeton",
        "who": "Three more well-known investors",
        "what": "They publish a process, not a formula. Read them for judgment, not for a threshold.",
        "status": "No numeric screen",
        "pass": "",
        "rules": [
            ("Howard Marks", "Second-level thinking: how much optimism is already in the price? "
             "Risk is the chance of permanent loss, not volatility. You cannot predict; you can "
             "prepare. He warns against selling just because a stock is up or down.", "Oaktree memos, 'Risk' (2006), 'Selling Out' (2022)"),
            ("Seth Klarman", "Margin of safety with room to be wrong; no single margin percentage. "
             "Buy in stages, keep cash as optionality, and sell when price against value and "
             "alternatives makes holding unattractive.", "Margin of Safety (1991); Goldman Sachs interview; 'Margin of Safety' excerpt"),
            ("John Templeton", "Buy at the point of maximum pessimism, when price is a fraction "
             "of appraised worth; sell when others are avidly buying or a much better bargain "
             "appears. Keep a wish list with prices set in advance.", "Templeton 1979 address; Templeton Foundation biography"),
        ],
        "source": "Oaktree memos; Margin of Safety; Templeton 1979 address and Foundation biography",
        "needs": "judgment",
        "buy": "No formula.",
        "sell": "No formula.",
        "func": None,
    },
]

NOT_IN_DATA = [
    ("Geraldine Weiss yield bands", "7-20 years of dividends and prices per stock",
     "The scan holds today's dividend yield only."),
    ("Buffett 10-year ROE record", "10 years of ROE per company",
     "The scan holds one year of ROE. The 15% floor is a one-year stand-in."),
    ("Graham 10-year earnings and 20-year dividends", "10 years of EPS, 20 years of dividends",
     "Not in the scan."),
    ("Greenblatt exact return on capital", "net working capital and net fixed assets",
     "Gross profit/assets is the tested stand-in."),
    ("O'Neil pivot, base shape and breakout volume", "daily bars, base shape, 50-day average volume",
     "The scan holds the 52-week range and the 200-day average only."),
    ("Cramer 30-day wait and two good quarters", "warning and earnings-miss dates",
     "The scan holds the next earnings date only."),
    ("Blackstone private deals (IRR, MOIC, LTV)", "deal cash flows, appraisals, loan terms",
     "Private markets. Only cash yield, interest cover and Altman Z carry over."),
    ("Vanguard and BlackRock optimizers", "covariance matrix, size buckets, risk model",
     "The page runs the public factor ranks and Z-scores across one list only."),
    ("BlackRock / MSCI quality variability", "5 years of EPS growth",
     "The quality Z uses ROE and leverage only; earnings variability is not in the scan."),
    ("Marks, Klarman, Fisher, Templeton", "judgment",
     "They publish no numeric screen."),
    ("Zweig four-quarter EPS and sales growth, 26-week relative strength vs the S&P 500, "
     "volume rank and insider selling",
     "quarterly history, index-relative strength, trading volume, insider trades",
     "The scan holds one EPS growth, one 3-year sales growth and 12-1 momentum."),
    ("Carlisle five-year average return on assets", "5 years of ROA per company",
     "The scan holds one year of ROE. EV/EBIT is the app's stand-in for operating earnings."),
    ("Fundsmith ROCE, operating margin, five-year free cash flow growth and excluded sectors",
     "ROCE, operating margin, 5-year free cash flow history, exact sector list",
     "The scan holds ROE, FCF/EV and sector labels only."),
    ("AAII Rule of Thumb liabilities/assets by industry",
     "total liabilities, total assets and industry medians",
     "The scan holds Debt/Equity only; the scan median Debt/Equity is the stand-in."),
    ("Schloss net-net value", "current assets, all liabilities and preferred stock",
     "The scan holds P/B and current ratio only; P/B under 1 is the asset-value stand-in."),
    ("Minervini 50- and 150-day averages, 200-day slope and IBD RS rating",
     "daily prices and the IBD relative strength rank",
     "The scan holds the 200-DMA, 52-week range and 12-1 momentum only."),
    ("AQR full quality inputs", "five-year profitability growth, share issuance and the full "
     "factor set",
     "The scan holds one-year growth, shareholder yield and the safety proxies."),
    ("Marks, Klarman, Templeton, Fisher, Spier", "judgment",
     "They publish no numeric screen. The checklist cards say so and do not guess."),
]

# Documented trade history and evidence that changes how a screen should be read.
LESSONS = [
    ("13F filings are a lagged snapshot",
     "Form 13F reports long US-listed holdings at quarter-end and is due up to 45 days "
     "later. It has no cost basis, no short positions and no reason for a trade.",
     "SEC Form 13F FAQ"),
    ("A 13F cut can be a size decision",
     "Berkshire sold a small part of Apple in 2020 and still raised its ownership share from "
     "5.2% to 5.4%, because Apple bought back stock. A change in a 13F is not always a "
     "changed view.", "Berkshire 2020 annual letter"),
    ("Even Buffett sells",
     "Berkshire sold its US Airways preferred stock after 'sloppy analysis', and sold all "
     "four airline holdings in 2020 when the outlook changed.",
     "Berkshire 1994, 1996 and 2007 letters; 2020 annual meeting"),
    ("Concentration can lag for a decade",
     "Pabrai's funds lagged the S&P 500 over the 10 years to 2025 (6.9%, 8.9% and 4.0% a "
     "year against 13.1%). A concentrated manager can underperform for a long time.",
     "Pabrai Funds 2025 annual report"),
    ("Trim at value",
     "Ackman named failing to trim or sell positions near his estimate of intrinsic value "
     "as a 2015 lesson after the Valeant loss.", "Pershing Square 2015 annual letter"),
    ("Check the reasons, not the crowd",
     "Einhorn called MDC Holdings 'bad analysis' after a roughly 40% loss over nearly five "
     "years. A famous buyer does not make a thesis right.",
     "Greenlight 2009 Value Investing Congress speech"),
    ("Stops and targets cost return in our tests",
     "On the saved 2010-2025 panels, holding 12 months beat all 19 tested stop, trailing-stop, "
     "target and trim rules in all three size groups. Tight stops cut the worst trade but cost "
     "more in return.", "reports/buyzone_research/sell_rules_extended.md"),
    ("Targets cut the winners",
     "Selling at +20% to +25% takes profit where the few large winners begin. Our large-panel "
     "test: a +25% target cut average return by 6.7 points.",
     "reports/buyzone_research/sell_rules_extended.md; Bessembinder (2018)"),
    ("Published factors weaken after publication",
     "Across 97 predictors, returns were 26% lower out-of-sample and 58% lower after "
     "publication. Treat a screen as a filter, not a promise.",
     "McLean & Pontiff, Journal of Finance (2016)"),
    ("Factor timing is hard",
     "AQR found contrarian factor timing hard to profit from after costs. This repo's macro "
     "overlays cut compounded return in every test.",
     "Asness, Chandra, Israel & Moskowitz (2017); reports/buyzone_research/macro_adjusted_mos.md"),
]


# --------------------------------------------------------------- summary and zones
def summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row a method: how many names it scored and how many pass."""
    rows = []
    for m in METHODS:
        func = EVALUATORS.get(m.get("func") or "")
        if func is None:
            rows.append({"Method": m["name"], "Status": m["status"],
                         "Scored": 0, "Pass": np.nan,
                         "Buy zone": m["buy"], "Sell rule": m["sell"]})
            continue
        t = func(df)
        rows.append({"Method": m["name"], "Status": m["status"],
                     "Scored": int(t["Scored"].sum()),
                     "Pass": int(t["Pass"].sum()),
                     "Buy zone": m["buy"], "Sell rule": m["sell"]})
    return pd.DataFrame(rows)


def _one(row: pd.Series) -> pd.Series:
    """A single scan row as a one-row frame, so the screens can run on it."""
    return row.to_frame().T.reset_index(drop=True)


def _fmt_money(x) -> str:
    return f"${x:,.2f}" if pd.notna(x) and np.isfinite(x) else "N/A"


def _first_num(series: pd.Series) -> float:
    """The first value of a numeric series as a float, or NaN."""
    value = pd.to_numeric(series, errors="coerce").iloc[0]
    return float(value) if pd.notna(value) else np.nan


def zones(df: pd.DataFrame, ticker: str, market_pe: float | None = None) -> pd.DataFrame:
    """Buy and sell zones for one stock, from its own numbers and each method's rule.

    `market_pe` is the market median P/E for the Neff rule. Leave it None on a
    full scan and the scan's own median is used; a one-row frame has no median
    to give, so the Neff zone is left out unless the caller supplies one.
    """
    if df is None or df.empty:
        return pd.DataFrame()
    match = df[df["Ticker"].astype(str).str.upper() == str(ticker).upper()]
    if match.empty:
        return pd.DataFrame()
    row = match.iloc[0]
    r = _one(row)
    d = _derived(r)
    price = _first_num(d["price"])
    eps = _first_num(d["eps"])
    growth = _first_num(d["growth"])
    bvps = _first_num(d["bvps"])
    gn = (float(np.sqrt(22.5 * eps * bvps))
          if np.isfinite(eps) and np.isfinite(bvps) and eps > 0 and bvps > 0 else np.nan)
    hi = _first_num(d["hi"])
    fv = _first_num(_n(r, "Fair Value"))
    sb = _first_num(_n(r, "Safe Buy / Stop"))
    ev_ebit = _first_num(_n(r, "EV / EBIT"))
    net_cash_ps = _first_num(_n(r, "Net Cash / Sh ($)"))
    low = _first_num(_n(r, "52W Low"))
    high = _first_num(_n(r, "52W High"))
    dma = _first_num(_n(r, "200-DMA"))
    if market_pe is None:
        pe_scan = _n(df, "P/E").where(lambda s: s > 0)
        market_pe = (float(pe_scan.median())
                     if (len(df) >= 3 and pe_scan.notna().any()) else np.nan)
    else:
        market_pe = float(market_pe) if pd.notna(market_pe) and np.isfinite(market_pe) else np.nan
    out = []

    out.append({"Investor": "Berkshire (Buffett)", "Buy zone": _fmt_money(sb),
                "Sell / trim": f"Above fair value {_fmt_money(fv)}" if np.isfinite(fv) else "N/A",
                "Basis": "Safe-buy line below the app's fair value (median of its models)."})
    out.append({"Investor": "Graham", "Buy zone": _fmt_money(gn),
                "Sell / trim": "Above the Graham Number" if np.isfinite(gn) else "N/A",
                "Basis": "sqrt(22.5 x EPS x book/share) from the row's P/E and P/B. "
                         "Deep buy: 2/3 of it = " + _fmt_money(gn * 2 / 3) + "."})
    if np.isfinite(eps) and np.isfinite(growth) and growth > 0:
        out.append({"Investor": "Lynch", "Buy zone": f"At or below {_fmt_money(eps * growth)} (PEG 1); "
                    f"very attractive at {_fmt_money(eps * growth * 0.5)} (PEG 0.5)",
                    "Sell / trim": f"PEG 2 = {_fmt_money(eps * growth * 2)}; or after a 30-50% gain",
                    "Basis": "PEG 1 means P/E equals the EPS growth rate %."})
    if np.isfinite(hi) and hi > 0:
        out.append({"Investor": "Cramer", "Buy zone": f"{_fmt_money(hi * 0.90)} to {_fmt_money(hi * 0.95)}",
                    "Sell / trim": (f"PEG 2 = {_fmt_money(eps * growth * 2)}" if np.isfinite(eps) and np.isfinite(growth) and growth > 0 else "Thesis broken; PEG 2 needs EPS growth"),
                    "Basis": "5-10% pullback from the 52-week high; do not buy at the high."})
    stop = price * 0.925 if np.isfinite(price) else np.nan
    out.append({"Investor": "O'Neil (CANSLIM)", "Buy zone": "At the breakout pivot (needs the daily base; not in the scan)",
                "Sell / trim": (f"Stop {_fmt_money(stop)} (-7.5%); take profit {_fmt_money(price * 1.20)} to {_fmt_money(price * 1.25)}"
                                if np.isfinite(price) else "N/A"),
                "Basis": "Hard 7-8% stop below the buy price; sell most at +20-25%. "
                         "The current price is used as the entry here."})
    out.append({"Investor": "Greenblatt", "Buy zone": "Top 30 of the Magic Formula rank",
                "Sell / trim": "Sell after one year; re-rank",
                "Basis": "Time rule, not a price rule."})
    if np.isfinite(fv):
        out.append({"Investor": "Pabrai (Dhandho)", "Buy zone": _fmt_money(fv * 0.5),
                    "Sell / trim": f"At fair value {_fmt_money(fv)}",
                    "Basis": "At least 50% below intrinsic value; fair value is the app's median."})
    if np.isfinite(eps) and np.isfinite(market_pe):
        out.append({"Investor": "Neff", "Buy zone": _fmt_money(0.60 * market_pe * eps),
                    "Sell / trim": "When the P/E gap to the market closes",
                    "Basis": "P/E at or below 60% of the market median P/E (latest scan or wide screen)."})
    if np.isfinite(eps) and np.isfinite(market_pe) and eps > 0 and market_pe > 0:
        out.append({"Investor": "Zweig",
                    "Buy zone": f"At or below {_fmt_money(eps * 1.5 * market_pe)} "
                                f"(P/E 1.5x the market median); P/E floor 5 = {_fmt_money(eps * 5)}",
                    "Sell / trim": "No fixed price sell rule in the AAII summary",
                    "Basis": "AAII Zweig P/E band: more than 5x and less than 1.5x the market median P/E."})
    if np.isfinite(ev_ebit) and ev_ebit > 0 and np.isfinite(price) and np.isfinite(net_cash_ps):
        ebit_ps = (price - net_cash_ps) / ev_ebit
        out.append({"Investor": "Carlisle (Acquirer's Multiple)",
                    "Buy zone": f"At or below {_fmt_money(12.0 * ebit_ps + net_cash_ps)} (12x); "
                                f"below {_fmt_money(10.0 * ebit_ps + net_cash_ps)} at 10x",
                    "Sell / trim": "No fixed sell rule; the 2019 podcast named 15-20x as a selling range",
                    "Basis": "EV/EBIT from the row, with its EBIT per share and net cash per share held fixed."})
    out.append({"Investor": "Schloss",
                "Buy zone": (f"At or below {_fmt_money(bvps)} (book value, P/B 1)"
                             if np.isfinite(bvps) else "N/A"),
                "Sell / trim": "When price approaches your estimate of value; no fixed multiple",
                "Basis": "Below book value per share, from the row's P/B; also needs low debt "
                         "and a 52-week position in the bottom third of the scan."})
    floor = (max(1.3 * low, 0.75 * high, dma)
             if low > 0 and high > 0 and np.isfinite(dma) else np.nan)
    out.append({"Investor": "Minervini",
                "Buy zone": (f"At or above {_fmt_money(floor)} (30% above 52W low, within "
                             "25% of 52W high, above 200-DMA)" if np.isfinite(floor) else "N/A"),
                "Sell / trim": (f"Sell half at +20% = {_fmt_money(price * 1.20)}; "
                                "stop 5-8% below entry" if np.isfinite(price) else "N/A"),
                "Basis": "Price floor is the highest of 1.3 x 52-week low, 0.75 x 52-week "
                         "high and the 200-DMA. His 50/150-day averages and relative strength "
                         "rank are not price zones."})
    out.append({"Investor": "AQR Quality minus Junk",
                "Buy zone": "Top third of today's quality composite (rank, not a price)",
                "Sell / trim": "Drops out of the top third at a rebalance",
                "Basis": "Profitability, growth, safety and payout percentile ranks; a scan "
                         "rank, not a price formula."})
    out.append({"Investor": "Weiss", "Buy zone": "Not in this data",
                "Sell / trim": "Not in this data",
                "Basis": "Needs 7-20 years of dividends and prices per stock."})
    return pd.DataFrame(out)


# ---------------------------------------------------------------------- report
def _newest_scan() -> tuple[pd.DataFrame | None, str]:
    files = sorted(glob.glob(str(ROOT / "cache" / "scans" / "*.csv.gz")),
                   key=lambda p: Path(p).stat().st_mtime)
    if not files:
        return None, ""
    path = Path(files[-1])
    try:
        d = pd.read_csv(path)
    except Exception:
        return None, path.name
    try:
        import sys
        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        from scan_archive import read_index  # noqa: E402
        idx = read_index()
        if not idx.empty:
            idx = idx.sort_values("saved_utc")
            saved = idx.iloc[-1].get("saved_utc", "")
            if saved:
                return d, f"{path.name} (saved {saved})"
    except Exception:
        pass
    return d, path.name


def write_report(df: pd.DataFrame | None = None) -> Path:
    src = ""
    if df is None:
        df, src = _newest_scan()
    if df is None or df.empty:
        raise SystemExit("No saved scan to build the report from.")
    df = df.copy()
    n = len(df)
    for col, default in (("Ticker", ""), ("Company", ""), ("Status", "")):
        if col not in df.columns:
            df[col] = default
    sm = summary(df)
    lines = [
        "# Investor methods: what they look for, and what this app can check",
        "",
        f"Built from the saved scan `{src}`: **{n} names**. The app runs the same screens on "
        "today's live scan. A name needs every number a rule asks for; a missing number fails "
        "its check and is never filled in.",
        "",
        "These screens filter today's list. They are not backtests. The project's measured "
        "tests of factor mixes on 2010-2025 data are in `reports/factor_lab.md` and "
        "`reports/preset_methods.md`; `reports/decisions.md` freezes new searches on that "
        "panel. New screens are measured only by the forward paper record in "
        "`reports/investor_forward.md`.",
        "",
        "## What the saved scan passes",
        "",
        "| Method | Status in this app | Names scored | Names that pass |",
        "|---|---|---:|---:|",
    ]
    for _, r in sm.iterrows():
        passed = "-" if pd.isna(r["Pass"]) else f"{int(r['Pass'])}"
        lines.append(f"| {r['Method']} | {r['Status']} | {int(r['Scored'])} | {passed} |")
    lines += ["", "Methods with no numeric screen show 0 scored; their pass cell is '-'. "
              "They are judgment cards, not filters.", "",
              "## The methods, rule by rule", ""]
    for m in METHODS:
        lines += [f"### {m['name']}", "",
                  f"**Who:** {m['who']}. **What they look for:** {m['what']}", "",
                  "| Rule | Number or test | Source |", "|---|---|---|"]
        for rule, number, source in m["rules"]:
            lines.append(f"| {rule} | {number} | {source} |")
        lines += ["",
                  f"- **Status in this app:** {m['status']}.",
                  f"- **What 'pass' means here:** {m['pass'] or 'no numeric screen'}",
                  f"- **Buy zone:** {m['buy']}",
                  f"- **Sell rule:** {m['sell']}",
                  f"- **Needs:** {m['needs']}",
                  f"- **Source:** {m['source']}",
                  ""]
    lines += ["## What trade history and the evidence teach", "",
              "| Lesson | Evidence | Source |", "|---|---|---|"]
    for subject, body, source in LESSONS:
        lines.append(f"| {subject} | {body} | {source} |")
    lines += ["", "## Not in this data", "",
              "| Rule | Needs | Why it is not run |", "|---|---|---|"]
    for rule, needs, why in NOT_IN_DATA:
        lines.append(f"| {rule} | {needs} | {why} |")
    lines += ["", "## How a check is counted", "",
              "- Schloss, Minervini and AQR QMJ are app adaptations of published rules. "
              "Their missing inputs are listed on each card; the stand-ins use only scan fields.",
              "- Minervini's RS percentile is the 12-1 momentum percentile inside today's scan, "
              "not the IBD relative strength rating. His 50- and 150-day averages are not in the scan.",
              "- AQR QMJ averages percentile ranks of ROE %, GP/Assets % and low Accruals % "
              "(profitability), EPS growth and 3-year revenue growth (growth), low Debt/Equity, "
              "3Y Vol % and Beta (safety), and Shareholder Yield % (payout).",
              "- Schloss uses the bottom third of today's scan by 52-week range position as the "
              "'near lows' stand-in; his published profiles give no fixed threshold.",
              "- A check turns true only when the number is present and meets the rule. "
              "A blank number counts as a failed check, never as a pass.",
              "- Graham Number = sqrt(22.5 x EPS x book value per share). EPS and book per share "
              "come from the row's own P/E and P/B, so the number needs no extra input.",
              "- Vanguard, BlackRock, Neff and Dreman compare a name with today's scan list "
              "(percentile or Z-score). The list is the S&P 500 scan, not the whole market.",
              "- Lynch's PEG uses the scan's one-year EPS growth (last quarter against a year "
              "earlier, clipped at 60%). It is a rough screen, not his long-term growth rate.",
              "- Zweig and the AAII Rule of Thumb compare a name with today's scan list: the scan "
              "median P/E and the scan median Debt/Equity are their market or industry stand-ins.",
              "- Zweig's 30% EPS floor uses the scan's single EPS growth number; the 3-year sales "
              "growth check uses the scan's own 3Y Revenue Growth % field. Four-quarter persistence, "
              "volume rank and insider selling are not in the scan.",
              "- Carlisle's Acquirer's Multiple uses EV/EBIT as the stand-in for operating earnings. "
              "His 5-year ROA filter is not in the scan.",
              "- Fundsmith's checks follow the published Stockopedia Terry Smith screen: ROCE above "
              "14% (ROE stands in), price/FCF below 30 (FCF yield at least 3.3%), interest cover "
              "above 10x, net debt below 5x net profit, and the screen's sector list. Five-year "
              "cash flow growth and market cap are not checked.",
              "- The AAII Rule of Thumb score is in percent: earnings yield + earnings retained "
              "to book + dividend yield. A name needs a dividend yield on file to score.",
              ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    return REPORT


# ----------------------------------------------------------------------- check
def _check() -> int:
    nan = np.nan
    base = {
        "Company": ["Alpha", "Beta", "Gamma"],
        "Status": ["IN BUY ZONE", "Wait", "Near"],
        "Fair Value": [120.0, 50.0, 50.0],
        "Safe Buy / Stop": [110.0, 30.0, 37.5],
        "ROE %": [25.0, 5.0, 12.0],
        "Interest Cov": [10.0, 1.0, 6.0],
        "FCF/EV %": [10.0, -2.0, 5.0],
        "ROIC Spread %": [10.0, -5.0, 2.0],
        "EPS Growth %": [30.0, 5.0, 10.0],
        "Div Yield %": [3.0, 0.0, 2.0],
        "Payout %": [40.0, 0.0, 60.0],
        "Current Ratio": [3.0, 0.8, 1.5],
        "Debt / Equity": [0.2, 3.0, 0.8],
        "Altman Z": [5.0, 1.0, 3.5],
        "52W High": [110.0, 101.0, 70.0],
        "200-DMA": [90.0, 120.0, 55.0],
        "12-1M Mom %": [15.0, -20.0, 0.0],
        "3Y Vol %": [20.0, 60.0, 35.0],
        "EV / EBIT": [8.0, 35.0, 15.0],
        "F-Score (0-9)": [9.0, 2.0, 6.0],
        "GP/Assets %": [30.0, 10.0, 20.0],
        "Accruals %": [1.0, 8.0, 2.0],
        "Shareholder Yield %": [4.0, 0.0, 1.0],
        "Net Cash / Sh ($)": [5.0, -10.0, 0.0],
        "3Y Revenue Growth %": [20.0, 14.0, 16.0],
        "Is International": ["No", "No", "Yes"],
        "Sector": ["Technology", "Financial Services", "Consumer Cyclical"],
        "Industry": ["Software", "Banks", "Retail"],
        "52W Low": [60.0, 95.0, 40.0],
        "52W Pos %": [10.0, 80.0, 50.0],
        "200 Trend": ["Above 200-DMA", "Below 200-DMA", "N/A (history <200d)"],
        "Beta": [0.8, 2.0, 1.0],
    }
    df = pd.DataFrame({
        "Ticker": ["AAA", "BBB", "CCC"],
        "Price": [100.0, 100.0, 50.0],
        "P/E": [10.0, 40.0, 20.0],
        "P/B": [1.0, 8.0, 2.0],
        **base,
    })
    bad = []

    def want(label, got, exp):
        if isinstance(exp, float) and np.isnan(exp):
            if not (pd.isna(got)):
                bad.append(f"{label}: got {got}, want blank")
        elif isinstance(exp, str):
            if str(got) != exp:
                bad.append(f"{label}: got {got!r}, want {exp!r}")
        elif isinstance(exp, bool):
            if bool(got) != exp:
                bad.append(f"{label}: got {bool(got)}, want {exp}")
        elif abs(float(got) - float(exp)) > 1e-6:
            bad.append(f"{label}: got {got}, want {exp}")

    g = graham(df).set_index("Ticker")
    want("AA Graham Number", g.loc["AAA", "Graham Number"], 150.0)
    want("BB Graham Number", g.loc["BBB", "Graham Number"], 100 * np.sqrt(22.5 / 320))
    want("AA Graham pass", g.loc["AAA", "Pass"], True)
    want("BB Graham pass", g.loc["BBB", "Pass"], False)
    want("BB Graham checks", g.loc["BBB", "Checks"], 0)
    want("CC Graham deep buy", g.loc["CCC", "Deep buy (2/3 of Graham Number)"], 25.0)

    b = buffett(df).set_index("Ticker")
    want("AA Berkshire pass", b.loc["AAA", "Pass"], True)
    want("BB Berkshire checks", b.loc["BBB", "Checks"], 0)

    v = vanguard(df).set_index("Ticker")
    want("AA Vanguard composite", v.loc["AAA", "Composite (0-100)"], 100.0)
    want("BB Vanguard dropped", v.loc["BBB", "Dropped (top 20% volatile)"], True)
    want("BB Vanguard pass", v.loc["BBB", "Pass"], False)

    br = blackrock(df).set_index("Ticker")
    want("AA BlackRock pass", br.loc["AAA", "Pass"], True)
    want("BB BlackRock pass", br.loc["BBB", "Pass"], False)

    bs = blackstone(df).set_index("Ticker")
    want("AA Blackstone pass", bs.loc["AAA", "Pass"], True)
    want("BB Blackstone pass", bs.loc["BBB", "Pass"], False)

    c = cramer(df).set_index("Ticker")
    want("AA Cramer checks", c.loc["AAA", "Checks"], 5)
    want("AA Cramer off high", c.loc["AAA", "Off 52W High %"], 100 * 10 / 110)
    want("BB Cramer checks", c.loc["BBB", "Checks"], 0)
    want("CC Cramer PEG call", c.loc["CCC", "PEG call"], "Too expensive (PEG >= 2)")

    ly = lynch(df).set_index("Ticker")
    want("AA Lynch PEG", ly.loc["AAA", "PEG"], 10 / 30)
    want("AA Lynch div test", ly.loc["AAA", "Dividend-adjusted test"], 33 / 10)
    want("AA Lynch price less cash", ly.loc["AAA", "Price less net cash ($)"], 95.0)
    want("BB Lynch pass", ly.loc["BBB", "Pass"], False)

    gr = greenblatt(df).set_index("Ticker")
    want("AA Greenblatt EY", gr.loc["AAA", "Earnings yield % (EBIT/EV)"], 12.5)
    want("AA Greenblatt pass", gr.loc["AAA", "Pass"], True)

    p = piotroski(df).set_index("Ticker")
    want("AA Piotroski pass", p.loc["AAA", "Pass"], True)
    want("BB Piotroski pass", p.loc["BBB", "Pass"], False)

    o = oneil(df).set_index("Ticker")
    want("AA O'Neil checks", o.loc["AAA", "Checks"], 5)
    want("AA O'Neil stop", o.loc["AAA", "Stop (-7.5%)"], 92.5)
    want("AA O'Neil target", o.loc["AAA", "Target (+25%)"], 125.0)
    want("CC O'Neil checks", o.loc["CCC", "Checks"], 1)

    nf = neff(df).set_index("Ticker")
    # AAA: P/E is 50% of the 20x scan median, but growth 30% is outside 7-20%.
    want("AA Neff P/E check", nf.loc["AAA", "P/E 40-60% of scan median"], True)
    want("AA Neff growth check", nf.loc["AAA", "EPS growth 7-20%"], False)
    want("AA Neff pass", nf.loc["AAA", "Pass"], False)
    want("CC Neff pass", nf.loc["CCC", "Pass"], False)

    dr = dreman(df).set_index("Ticker")
    want("AA Dreman pass", dr.loc["AAA", "Pass"], True)
    want("BB Dreman pass", dr.loc["BBB", "Pass"], False)

    pa = pabrai(df).set_index("Ticker")
    want("AA Pabrai pass", pa.loc["AAA", "Pass"], False)
    want("AA Pabrai buy", pa.loc["AAA", "Buy at or below (50% of fair value)"], 60.0)
    want("CC Pabrai pass", pa.loc["CCC", "Pass"], False)

    w = weiss(df).set_index("Ticker")
    want("AA Weiss checks", w.loc["AAA", "Checks"], 4)
    want("BB Weiss pass", w.loc["BBB", "Pass"], False)

    zw = zweig(df).set_index("Ticker")
    want("AA Zweig checks", zw.loc["AAA", "Checks"], 6)
    want("AA Zweig pass", zw.loc["AAA", "Pass"], True)
    want("BB Zweig checks", zw.loc["BBB", "Checks"], 1)
    want("CC Zweig checks", zw.loc["CCC", "Checks"], 3)
    want("CC Zweig exclusion", zw.loc["CCC", "Not an ADR or a REIT"], False)

    am = acquirers_multiple(df).set_index("Ticker")
    want("AA Carlisle multiple", am.loc["AAA", "Acquirer's Multiple (EV/EBIT)"], 8.0)
    want("AA Carlisle checks", am.loc["AAA", "Checks"], 4)
    want("AA Carlisle pass", am.loc["AAA", "Pass"], True)
    want("BB Carlisle checks", am.loc["BBB", "Checks"], 0)
    want("CC Carlisle checks", am.loc["CCC", "Checks"], 2)

    fu = fundsmith(df).set_index("Ticker")
    want("AA Fundsmith checks", fu.loc["AAA", "Checks"], 5)
    want("AA Fundsmith pass", fu.loc["AAA", "Pass"], True)
    want("BB Fundsmith checks", fu.loc["BBB", "Checks"], 1)
    want("CC Fundsmith net debt", fu.loc["CCC", "Net debt / net profit"], 0.0)
    want("CC Fundsmith pass", fu.loc["CCC", "Pass"], False)

    rt = rule_of_thumb(df).set_index("Ticker")
    want("AA Rule of Thumb score", rt.loc["AAA", "Rule of Thumb score"], 20.0)
    want("BB Rule of Thumb score", rt.loc["BBB", "Rule of Thumb score"], 22.5)
    want("CC Rule of Thumb retained", rt.loc["CCC", "Earnings retained / book %"], 6.0)
    want("AA Rule of Thumb pass", rt.loc["AAA", "Pass"], True)
    want("BB Rule of Thumb pass", rt.loc["BBB", "Pass"], False)
    want("CC Rule of Thumb pass", rt.loc["CCC", "Pass"], False)

    # Schloss: a separate 3-name frame, so the medians and cut-offs are exact.
    sch = pd.DataFrame({
        "Ticker": ["S1", "S2", "S3"],
        "Price": [50.0, 50.0, 50.0], "P/E": [8.0, -5.0, 30.0],
        "P/B": [0.8, 0.6, 2.0], "Debt / Equity": [0.1, 0.2, 3.0],
        "52W Pos %": [7.0, 20.0, 90.0],
    })
    sc = schloss(sch).set_index("Ticker")
    # Median D/E = 0.2; bottom-third cut of [7, 20, 90] = 15.67.
    want("S1 Schloss pass", sc.loc["S1", "Pass"], True)
    want("S1 Schloss checks", sc.loc["S1", "Checks"], 4)
    want("S2 Schloss negative P/E fails", sc.loc["S2", "Positive earnings (P/E > 0)"], False)
    want("S2 Schloss scored", sc.loc["S2", "Scored"], False)
    want("S3 Schloss below book fails", sc.loc["S3", "Below book (P/B < 1)"], False)
    want("S3 Schloss checks", sc.loc["S3", "Checks"], 1)

    # Minervini: AAA is above the 200-DMA, 67% above its low, 9% below its high, top RS.
    mi = minervini(df).set_index("Ticker")
    want("AA Minervini checks", mi.loc["AAA", "Checks"], 4)
    want("AA Minervini pass", mi.loc["AAA", "Pass"], True)
    want("AA Minervini 30% above low", mi.loc["AAA", "At least 30% above 52-week low"], True)
    want("BB Minervini above 200 fails", mi.loc["BBB", "Price above 200-DMA"], False)
    want("BB Minervini checks", mi.loc["BBB", "Checks"], 1)
    want("CC Minervini N/A history unscored", mi.loc["CCC", "Scored"], False)
    want("CC Minervini RS", mi.loc["CCC", "RS percentile"], 200.0 / 3.0)

    # QMJ: AAA is best on every field, BBB worst, CCC middle.
    q = qmj(df).set_index("Ticker")
    want("AA QMJ composite", q.loc["AAA", "Quality composite (0-100)"], 100.0)
    want("AA QMJ profit", q.loc["AAA", "Profitability (0-100)"], 100.0)
    want("AA QMJ pass", q.loc["AAA", "Pass"], True)
    want("BB QMJ composite", q.loc["BBB", "Quality composite (0-100)"], 100.0 / 3.0)
    want("BB QMJ pass", q.loc["BBB", "Pass"], False)
    want("CC QMJ safety", q.loc["CCC", "Safety (0-100)"], 200.0 / 3.0)
    want("CC QMJ pass (only top third)", q.loc["CCC", "Pass"], False)

    # A zero 52-week range is not a real low or high, so it must not pass.
    zr = minervini(pd.DataFrame({
        "Ticker": ["Z"], "Price": [10.0], "52W Low": [0.0], "52W High": [0.0],
        "12-1M Mom %": [5.0], "200 Trend": ["Above 200-DMA"],
    })).iloc[0]
    want("zero range fails low check", bool(zr["At least 30% above 52-week low"]), False)
    want("zero range fails high check", bool(zr["Within 25% of 52-week high"]), False)

    # A missing column must not stop a screen: every name is then unscored.
    blank = pd.DataFrame({"Ticker": ["ZZZ"], "Price": [10.0]})
    for name, func in EVALUATORS.items():
        t = func(blank)
        if len(t) != 1 or bool(t["Pass"].iloc[0]):
            bad.append(f"{name}: a blank row must give one unscored row, not a pass")

    z = zones(df, "AAA").set_index("Investor")
    want("Graham zone", z.loc["Graham", "Buy zone"], "$150.00")
    want("Lynch zone has PEG 1", z.loc["Lynch", "Buy zone"].startswith("At or below $300.00"), True)
    want("Cramer zone", z.loc["Cramer", "Buy zone"], "$99.00 to $104.50")
    want("Pabrai zone", z.loc["Pabrai (Dhandho)", "Buy zone"], "$60.00")
    want("O'Neil stop", z.loc["O'Neil (CANSLIM)", "Sell / trim"].startswith("Stop $92.50"), True)
    want("Zweig zone", z.loc["Zweig", "Buy zone"],
         "At or below $300.00 (P/E 1.5x the market median); P/E floor 5 = $50.00")
    want("Carlisle zone", z.loc["Carlisle (Acquirer's Multiple)", "Buy zone"],
         "At or below $147.50 (12x); below $123.75 at 10x")
    want("Schloss zone", z.loc["Schloss", "Buy zone"],
         "At or below $100.00 (book value, P/B 1)")
    want("Minervini zone", z.loc["Minervini", "Buy zone"],
         "At or above $90.00 (30% above 52W low, within 25% of 52W high, above 200-DMA)")
    want("QMJ zone", z.loc["AQR Quality minus Junk", "Buy zone"],
         "Top third of today's quality composite (rank, not a price)")

    sm = summary(df)
    want("summary rows", len(sm), len(METHODS))
    want("summary has every method", sm["Method"].notna().all(), True)

    if bad:
        for line in bad:
            print("FAIL:", line)
        print(f"investor_methods --check: FAIL ({len(bad)})")
        return 1
    print(f"investor_methods --check: PASS ({len(EVALUATORS)} screens, {len(METHODS)} methods)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", action="store_true")
    args = ap.parse_args()
    if args.check:
        return _check()
    if args.report:
        path = write_report()
        print(f"wrote {path.relative_to(ROOT)}")
        return 0
    df, src = _newest_scan()
    if df is None:
        print("No saved scan to screen.")
        return 1
    print(f"saved scan: {src} ({len(df)} names)")
    print(summary(df).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
