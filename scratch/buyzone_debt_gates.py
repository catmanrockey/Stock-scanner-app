#!/usr/bin/env python3
"""Research-only tests of debt, refinancing and liquidity gates.

Reads the saved 2010-2025 panels and reconstructs point-in-time debt metrics
from saved SEC facts (cache/hf_slim.parquet and cache/hf_wide.parquet). Tests
fixed gates before the yearly frozen-mix top-fifth. Does not change any frozen
signal, weight, score, rank, buy-zone test, panel, report or app file, and
writes no files.

Run:
    .venv/bin/python scratch/buyzone_debt_gates.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scratch"))

import build_panel as bpm  # noqa: E402
import buyzone_panel as bp  # noqa: E402
import custom_backtest as cb  # noqa: E402
import method_search as ms  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
MEMBER_FILES = {
    "large": [ROOT / "data" / "sp500_membership_before_snapshot.csv"],
    "mid": [ROOT / "data" / "sp400_membership.csv"],
    "small": [
        ROOT / "data" / "sp600_membership_pit.csv",
        ROOT / "data" / "sp600_membership.csv",
    ],
}
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"
SECTORS = ROOT / "data" / "sectors.csv"
SP6CUR = ROOT / "data" / "sp600_membership.csv"
SP6PIT = ROOT / "data" / "sp600_membership_pit.csv"
HF_SLIM = ROOT / "cache" / "hf_slim.parquet"
HF_WIDE = ROOT / "cache" / "hf_wide.parquet"

DUR_TAGS = sorted(set(
    bpm.DURATION["rev"]
    + bpm.DURATION["ni"]
    + bpm.DURATION["ebit"]
    + bpm.DURATION["interest"]
    + bpm.DURATION["pretax"]
))
HF_TAGS = sorted(set(
    bpm.INSTANT["assets"]
    + bpm.INSTANT["curr_a"]
    + bpm.INSTANT["curr_l"]
    + bpm.INSTANT["debt"]
    + bpm.INSTANT["debt_cur"]
    + bpm.INSTANT["cash"]
    + bpm.INSTANT["equity"]
    + DUR_TAGS
))
WIDE_ANNUAL_FORMS = ("10-K", "20-F", "40-F", "10-KT")

_HF: dict[str, pd.DataFrame] | None = None
_HFW: dict[str, pd.DataFrame] | None = None
_METRIC_CACHE: dict[tuple[int, int, int], dict] = {}


# ------------------------------------------------------------------ inputs
def _read_members(universe: str) -> pd.DataFrame:
    frames = []
    for path in MEMBER_FILES[universe]:
        if not path.exists():
            continue
        d = pd.read_csv(path)
        d = d.rename(columns={"start_date": "start", "end_date": "end"})
        if "ticker" not in d.columns or "cik" not in d.columns:
            continue
        d = d.dropna(subset=["ticker"]).copy()
        d["ticker"] = d["ticker"].astype(str).str.upper().str.strip()
        if "start" not in d.columns:
            d["start"] = pd.NaT
        if "end" not in d.columns:
            d["end"] = pd.NaT
        d["start"] = pd.to_datetime(d["start"], errors="coerce")
        d["end"] = pd.to_datetime(
            d["end"].astype(str).str.replace("9999-12-31", "2100-01-01", regex=False),
            errors="coerce",
        )
        d["cik"] = pd.to_numeric(d["cik"], errors="coerce")
        frames.append(d[["ticker", "start", "end", "cik"]])
    if not frames:
        return pd.DataFrame(columns=["ticker", "start", "end", "cik"])
    out = pd.concat(frames, ignore_index=True).drop_duplicates()
    out["start"] = out["start"].fillna(pd.Timestamp("1900-01-01"))
    out["end"] = out["end"].fillna(pd.Timestamp("2100-01-01"))
    return out


def _map_ciks(d: pd.DataFrame, members: pd.DataFrame) -> tuple[pd.Series, dict]:
    by_ticker: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    m = members.dropna(subset=["ticker", "cik"]).copy()
    for ticker, g in m.groupby("ticker"):
        by_ticker[str(ticker)] = (
            g["start"].to_numpy(),
            g["end"].to_numpy(),
            g["cik"].to_numpy(dtype=float),
        )
    dates = pd.to_datetime(
        d["date"] if "date" in d.columns
        else d["year"].astype(str) + "-07-01",
        errors="coerce",
    )
    ciks: list[float] = []
    active = fallback = unmapped = 0
    for ticker, dt in zip(d["ticker"].astype(str).str.upper(), dates):
        if pd.isna(dt):
            ciks.append(np.nan)
            unmapped += 1
            continue
        got = by_ticker.get(ticker)
        chosen = np.nan
        if got is not None:
            starts, ends, cs = got
            active_mask = (starts <= np.datetime64(dt)) & (ends >= np.datetime64(dt))
            if active_mask.any():
                idx = np.flatnonzero(active_mask)
                vals = [x for x in cs[idx] if np.isfinite(x)]
                if vals:
                    chosen = float(vals[0])
                    active += 1
            if not np.isfinite(chosen):
                uniq = pd.unique(cs[np.isfinite(cs)])
                if len(uniq) == 1:
                    chosen = float(uniq[0])
                    fallback += 1
        if not np.isfinite(chosen):
            unmapped += 1
        ciks.append(chosen)
    return pd.Series(ciks, index=d.index), {
        "active": active, "fallback": fallback, "unmapped": unmapped,
    }


def _load_hf_slim(ciks: set[str]) -> dict[str, pd.DataFrame]:
    global _HF
    if _HF is not None:
        return _HF
    cols = [
        "cik", "tag", "value", "unit", "period_end", "period_kind",
        "quarters", "filed_date", "version",
    ]
    try:
        hf = pd.read_parquet(
            HF_SLIM,
            columns=cols,
            filters=[
                ("cik", "in", sorted(ciks)),
                ("tag", "in", HF_TAGS),
                ("unit", "==", "USD"),
            ],
        )
    except Exception:
        hf = pd.read_parquet(HF_SLIM, columns=cols)
        hf["cik"] = hf["cik"].astype(str).str.zfill(10)
        hf = hf[
            hf["cik"].isin(ciks)
            & hf["tag"].isin(HF_TAGS)
            & hf["unit"].eq("USD")
        ].copy()
    hf["cik"] = hf["cik"].astype(str).str.zfill(10)
    hf["period_end"] = pd.to_datetime(hf["period_end"], errors="coerce")
    hf["filed_date"] = pd.to_datetime(hf["filed_date"], errors="coerce")
    hf["value"] = pd.to_numeric(hf["value"], errors="coerce")
    hf["version"] = pd.to_numeric(hf.get("version"), errors="coerce").fillna(0)
    hf = hf.dropna(subset=["cik", "tag", "value", "period_end", "filed_date"])
    hf = hf.sort_values(["filed_date", "version"], kind="mergesort")
    _HF = {
        str(c): g.reset_index(drop=True)
        for c, g in hf.groupby("cik", sort=False)
    }
    return _HF


def _load_hf_wide(ciks: set[str]) -> dict[str, pd.DataFrame]:
    global _HFW
    if _HFW is not None:
        return _HFW
    cols = [
        "cik", "period_end", "filed_date", "form", "version",
        "current_assets", "current_liabilities", "operating_income",
        "interest_expense", "short_term_debt", "long_term_debt",
        "cash_and_equivalents", "total_equity", "total_assets",
        "depreciation_amortization", "pretax_income",
    ]
    w = pd.read_parquet(HF_WIDE, columns=cols)
    w["cik"] = w["cik"].astype(str).str.zfill(10)
    w = w[w["cik"].isin(ciks)].copy()
    w["period_end"] = pd.to_datetime(w["period_end"], errors="coerce")
    w["filed_date"] = pd.to_datetime(w["filed_date"], errors="coerce")
    form = w["form"].astype(str)
    w = w[
        form.str.startswith("10-K")
        | form.isin(WIDE_ANNUAL_FORMS)
    ].dropna(subset=["cik", "period_end", "filed_date"]).copy()
    w["version"] = pd.to_numeric(w["version"], errors="coerce").fillna(0)
    w = w.sort_values(["filed_date", "version"], kind="mergesort")
    _HFW = {
        str(c): g.reset_index(drop=True)
        for c, g in w.groupby("cik", sort=False)
    }
    return _HFW


# ------------------------------------------------------ classification
def _load_fin_set(all_tickers: set[str]) -> tuple[set[str], dict]:
    t = {str(x).upper() for x in all_tickers}
    scan = pd.read_csv(SCAN, usecols=["Ticker", "Sector"])
    scan_fin = set(
        scan.loc[
            scan["Ticker"].astype(str).str.upper().isin(t)
            & scan["Sector"].astype(str).eq("Financial Services"),
            "Ticker",
        ].astype(str).str.upper()
    )
    sectors = pd.read_csv(SECTORS)
    sec_fin = set(
        sectors.loc[
            sectors["ticker"].astype(str).str.upper().isin(t)
            & sectors["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    sp6cur = pd.read_csv(SP6CUR)
    sp6cur_fin = set(
        sp6cur.loc[
            sp6cur["ticker"].astype(str).str.upper().isin(t)
            & sp6cur["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    sp6pit = pd.read_csv(SP6PIT)
    sp6pit_fin = set(
        sp6pit.loc[
            sp6pit["ticker"].astype(str).str.upper().isin(t)
            & sp6pit["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    fin = scan_fin | sec_fin | sp6cur_fin | sp6pit_fin
    return fin, {
        "scan": len(scan_fin), "sectors": len(sec_fin),
        "sp600_current": len(sp6cur_fin), "sp600_pit": len(sp6pit_fin),
    }


# --------------------------------------------------- point-in-time facts
def _pick(frame: pd.DataFrame, tags: list[str]) -> float:
    for tag in tags:
        q = frame[frame["tag"] == tag]
        if not q.empty:
            return float(q.iloc[-1]["value"])
    return float("nan")


def _fallback(row: pd.Series | None, col: str) -> float:
    if row is None:
        return float("nan")
    v = row.get(col, np.nan)
    try:
        v = float(v)
    except (TypeError, ValueError):
        return float("nan")
    return v if np.isfinite(v) else float("nan")


def _row_metrics(cik: int, fiscal_year: int, asof: pd.Timestamp) -> dict:
    key = (int(cik), int(fiscal_year), int(np.datetime64(asof, "D").astype(int)))
    if key in _METRIC_CACHE:
        return _METRIC_CACHE[key]
    cik_s = str(int(cik)).zfill(10)
    gs = _HF.get(cik_s) if _HF is not None else None
    if gs is None or gs.empty:
        _METRIC_CACHE[key] = {}
        return {}
    gs = gs[gs["filed_date"] <= asof]
    if gs.empty:
        _METRIC_CACHE[key] = {}
        return {}
    dur = gs[gs["tag"].isin(DUR_TAGS)]
    if dur.empty:
        _METRIC_CACHE[key] = {}
        return {}
    annual = (
        dur["period_kind"].astype(str).str.lower().isin(["year", "annual"])
        | (pd.to_numeric(dur["quarters"], errors="coerce") == 4)
    )
    dur = dur[annual].copy()
    if dur.empty:
        _METRIC_CACHE[key] = {}
        return {}
    dur = dur.drop_duplicates(["tag", "period_end"], keep="last")
    cand = dur[
        (dur["period_end"].dt.year == fiscal_year)
        | ((dur["period_end"].dt.year == fiscal_year + 1)
           & (dur["period_end"].dt.month <= 3))
    ]
    if cand.empty:
        _METRIC_CACHE[key] = {}
        return {}
    end = cand["period_end"].mode().iloc[0]
    inst = gs[(gs["period_end"] - end).abs() <= pd.Timedelta(days=5)].copy()
    inst = inst.drop_duplicates(["tag", "period_end"], keep="last")
    ddur = dur[(dur["period_end"] - end).abs() <= pd.Timedelta(days=5)].copy()

    # hf_wide row for the same fiscal period, used only as fallback and for D&A.
    roww = None
    gw = _HFW.get(cik_s) if _HFW is not None else None
    if gw is not None and not gw.empty:
        qw = gw[
            (gw["filed_date"] <= asof)
            & ((gw["period_end"] - end).abs() <= pd.Timedelta(days=5))
        ]
        if not qw.empty:
            roww = qw.iloc[-1]

    def val(frame: pd.DataFrame, tags: list[str], fallback_col: str) -> float:
        v = _pick(frame, tags)
        if not np.isfinite(v):
            v = _fallback(roww, fallback_col)
        return v

    curr_a = val(inst, bpm.INSTANT["curr_a"], "current_assets")
    curr_l = val(inst, bpm.INSTANT["curr_l"], "current_liabilities")
    debt_lt = val(inst, bpm.INSTANT["debt"], "long_term_debt")
    debt_cur = val(inst, bpm.INSTANT["debt_cur"], "short_term_debt")
    cash = val(inst, bpm.INSTANT["cash"], "cash_and_equivalents")
    equity = val(inst, bpm.INSTANT["equity"], "total_equity")
    assets = val(inst, bpm.INSTANT["assets"], "total_assets")
    ebit = val(ddur, bpm.DURATION["ebit"], "operating_income")
    interest = val(ddur, bpm.DURATION["interest"], "interest_expense")
    pretax = val(ddur, bpm.DURATION["pretax"], "pretax_income")
    da = val(ddur, [], "depreciation_amortization")

    debt_parts = [v for v in (debt_lt, debt_cur) if np.isfinite(v)]
    total_debt = float(np.sum(debt_parts)) if debt_parts else float("nan")
    interest_abs = abs(interest) if np.isfinite(interest) else float("nan")
    if not np.isfinite(ebit) and np.isfinite(pretax) and np.isfinite(interest_abs):
        ebit = float(pretax + interest_abs)
    ebitda = (float(ebit + da) if np.isfinite(ebit) and np.isfinite(da)
              else float("nan"))
    net_debt = (float(total_debt - cash)
                if np.isfinite(total_debt) and np.isfinite(cash)
                else float("nan"))
    curr_ratio = (float(curr_a / curr_l)
                  if np.isfinite(curr_a) and np.isfinite(curr_l) and curr_l > 0
                  else float("nan"))
    interest_cov = (float(ebit / interest_abs)
                    if np.isfinite(ebit) and np.isfinite(interest_abs)
                    and interest_abs > 0 else float("nan"))
    debt_equity = (float(total_debt / equity)
                   if np.isfinite(total_debt) and np.isfinite(equity)
                   and equity != 0 else float("nan"))
    nd_ebitda = (float(net_debt / ebitda)
                 if np.isfinite(net_debt) and np.isfinite(ebitda)
                 and ebitda > 0 else float("nan"))
    out = {
        "fiscal_end": end,
        "curr_a": curr_a, "curr_l": curr_l, "curr_ratio": curr_ratio,
        "debt_lt": debt_lt, "debt_cur": debt_cur, "total_debt": total_debt,
        "cash": cash, "net_debt": net_debt, "equity": equity, "assets": assets,
        "ebit": ebit, "interest": interest_abs, "pretax": pretax,
        "da": da, "ebitda": ebitda,
        "interest_cov": interest_cov, "debt_equity": debt_equity,
        "nd_ebitda": nd_ebitda,
    }
    _METRIC_CACHE[key] = out
    return out


def _build_metrics(d: pd.DataFrame, ciks: pd.Series) -> pd.DataFrame:
    rows = []
    for r, cik in zip(d.itertuples(), ciks):
        if not np.isfinite(cik):
            rows.append({})
            continue
        asof = pd.Timestamp(r.date if hasattr(r, "date") else f"{int(r.year)}-07-01")
        rows.append(_row_metrics(int(cik), int(r.year) - 1, asof))
    out = pd.DataFrame(rows, index=d.index)
    for c in (
        "curr_a", "curr_l", "curr_ratio", "debt_lt", "debt_cur",
        "total_debt", "cash", "net_debt", "equity", "assets", "ebit",
        "interest", "pretax", "da", "ebitda", "interest_cov",
        "debt_equity", "nd_ebitda",
    ):
        if c not in out.columns:
            out[c] = np.nan
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


# ------------------------------------------------------------- gates
def _gates(d: pd.DataFrame, m: pd.DataFrame, fin_set: set[str]) -> tuple[dict[str, pd.Series], pd.Series]:
    is_fin = d["ticker"].astype(str).str.upper().isin(fin_set)
    cr = m["curr_ratio"]
    ebit = m["ebit"]
    interest = m["interest"]
    debt = m["total_debt"]
    net_debt = m["net_debt"]
    ebitda = m["ebitda"]
    equity = m["equity"]

    def cr_gate(thr: float, lenient: bool = False) -> pd.Series:
        bad = cr.notna() & (cr < thr)
        if lenient:
            return ~bad.fillna(False)
        return (cr.notna() & (cr >= thr)).fillna(False)

    def int_gate(thr: float, lenient: bool = False) -> pd.Series:
        covered = interest.notna() & (interest > 0) & ebit.notna()
        cov = ebit / interest.where(interest > 0)
        no_debt = interest.notna() & (interest == 0) & debt.notna() & (debt <= 0)
        missing_or_zero = interest.isna() | (interest == 0)
        if lenient:
            bad = covered & (cov < thr)
            return is_fin | ~bad.fillna(False)
        ok = (covered & (cov >= thr)) | (missing_or_zero & no_debt)
        return is_fin | ok.fillna(False)

    def nd_gate(thr: float, lenient: bool = False) -> pd.Series:
        positive = net_debt.notna() & (net_debt > 0)
        bad_ebitda = (
            positive & ebitda.notna()
            & ((ebitda <= 0)
               | ((ebitda > 0) & ((net_debt / ebitda.where(ebitda > 0)) > thr)))
        )
        if lenient:
            return is_fin | ~bad_ebitda.fillna(False)
        ok = (
            (net_debt.notna() & (net_debt <= 0))
            | (positive & ebitda.notna() & (ebitda > 0)
               & ((net_debt / ebitda.where(ebitda > 0)) <= thr))
        )
        return is_fin | ok.fillna(False)

    def de_gate(thr: float, lenient: bool = False) -> pd.Series:
        positive = debt.notna() & (debt > 0)
        bad = positive & equity.notna() & (
            (equity <= 0) | ((debt / equity.where(equity > 0)) > thr)
        )
        if lenient:
            return ~bad.fillna(False)
        ok = debt.notna() & (
            (debt <= 0)
            | (positive & equity.notna() & (equity > 0)
               & ((debt / equity.where(equity > 0)) <= thr))
        )
        return ok.fillna(False)

    gates = {
        "cr1": cr_gate(1.0),
        "cr12": cr_gate(1.2),
        "int3": int_gate(3.0),
        "int2": int_gate(2.0),
        "nd35": nd_gate(3.5),
        "nd30": nd_gate(3.0),
        "de2": de_gate(2.0),
        "de3": de_gate(3.0),
    }
    gates["combined"] = gates["cr1"] & gates["int3"] & gates["nd35"] & gates["de2"]
    gates["combined_lenient"] = (
        cr_gate(1.0, lenient=True)
        & int_gate(3.0, lenient=True)
        & nd_gate(3.5, lenient=True)
        & de_gate(2.0, lenient=True)
    )
    return gates, is_fin


# ------------------------------------------------------------- reporting
def _baseline_holds(d: pd.DataFrame, score: pd.Series) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for y in sorted(d["year"].astype(int).unique()):
        w = d[(d["year"].astype(int) == y) & d["fwd"].notna()
              & score.notna()]
        if len(w) < 8:
            continue
        k = max(2, int(len(w) * bp.FRAC))
        if k < bp.MIN_HOLDINGS:
            continue
        pick = w.nlargest(k, "_score") if "_score" in w.columns else None
        # caller supplies score via a temporary column in _run_universe
        out[y] = []
    return out


def _run_universe(universe: str, raw: pd.DataFrame, members: pd.DataFrame,
                  fin_set: set[str], scan_meta: dict) -> dict:
    d = ms.load(PANELS[universe]).copy()
    ciks, map_info = _map_ciks(d, members)
    m = _build_metrics(d, ciks)
    frozen = cb.score(d, cb.FROZEN, rank_by_year=True)
    d["_score"] = frozen
    gates, is_fin = _gates(d, m, fin_set)

    # Baseline picks by year for the blocked-holdings count.
    base_picks: dict[int, pd.Index] = {}
    for y in sorted(d["year"].astype(int).unique()):
        w = d[(d["year"].astype(int) == y) & d["fwd"].notna()
              & frozen.notna()]
        if len(w) < 8:
            continue
        k = max(2, int(len(w) * bp.FRAC))
        if k < bp.MIN_HOLDINGS:
            continue
        base_picks[y] = w.nlargest(k, "_score").index

    def blocked_holds(mask: pd.Series) -> int:
        total = 0
        for idx in base_picks.values():
            total += int((~mask.loc[idx].fillna(False)).sum())
        return total

    specs = [
        ("Frozen mix baseline", None),
        ("Current ratio < 1.0 block", gates["cr1"]),
        ("Interest coverage < 3.0 block", gates["int3"]),
        ("Net debt/EBITDA > 3.5 block", gates["nd35"]),
        ("Debt/equity > 2.0 block", gates["de2"]),
        ("Combined debt gate (strict)", gates["combined"]),
        ("Current ratio < 1.2 block (sens)", gates["cr12"]),
        ("Interest coverage < 2.0 block (sens)", gates["int2"]),
        ("Net debt/EBITDA > 3.0 block (sens)", gates["nd30"]),
        ("Debt/equity > 3.0 block (sens)", gates["de3"]),
        ("Combined gate (missing allowed)", gates["combined_lenient"]),
    ]
    results = []
    for label, mask in specs:
        res = bp.run_condition(d, frozen, mask)
        s = res.get("summary") or {}
        if mask is None:
            blocked = blocked_rows = blocked_fin = 0
            pass_all = pass_scored = 100.0
        else:
            blocked = blocked_holds(mask)
            blocked_rows = int((~mask).sum())
            blocked_fin = int((~mask & is_fin).sum())
            pass_all = float(mask.mean() * 100.0)
            sc = frozen.notna()
            pass_scored = float(mask[sc].mean() * 100.0) if sc.any() else float("nan")
        results.append({
            "label": label, "mask": mask, "res": res, "summary": s,
            "blocked_hold": blocked, "blocked_rows": blocked_rows,
            "blocked_fin_rows": blocked_fin, "pass_all": pass_all,
            "pass_scored": pass_scored,
        })

    # Yearly counts for the combined strict gate.
    yearly = []
    comb = gates["combined"]
    for y in sorted(d["year"].astype(int).unique()):
        w = d[(d["year"].astype(int) == y) & d["fwd"].notna()]
        base_e = w[frozen.loc[w.index].notna()]
        gate_e = base_e[comb.loc[base_e.index].fillna(False)]
        k = (max(2, int(len(base_e) * bp.FRAC))
             if len(base_e) >= 8 else 0)
        if k < bp.MIN_HOLDINGS:
            k = 0
        gk = (max(2, int(len(gate_e) * bp.FRAC))
              if len(gate_e) >= 8 else 0)
        if gk < bp.MIN_HOLDINGS:
            gk = 0
        if k:
            bpick = base_e.nlargest(k, "_score").index
            blocked_h = int((~comb.loc[bpick].fillna(False)).sum())
        else:
            bpick, blocked_h = pd.Index([]), 0
        gpick = gate_e.nlargest(gk, "_score").index if gk else pd.Index([])
        yearly.append({
            "year": int(y), "base_elig": len(base_e),
            "gate_elig": len(gate_e), "base_hold": len(bpick),
            "gate_hold": len(gpick), "blocked_hold": blocked_h,
            "fin_rows": int(is_fin.loc[w.index].sum()),
        })

    coverage = {
        "rows": len(d), "tickers": int(d["ticker"].nunique()),
        "years": f"{int(d['year'].min())}-{int(d['year'].max())}",
        "fin_tickers": int(d.loc[is_fin, 'ticker'].nunique()),
        "fin_rows": int(is_fin.sum()),
        "map": map_info,
        "finite": {c: int(m[c].notna().sum()) for c in
                   ("curr_ratio", "interest_cov", "nd_ebitda", "debt_equity")},
        "finite_pct": {c: round(float(m[c].notna().mean() * 100), 1) for c in
                       ("curr_ratio", "interest_cov", "nd_ebitda", "debt_equity")},
        "metric_rows": int(m["curr_ratio"].notna().sum()),
    }
    return {
        "d": d, "m": m, "frozen": frozen, "gates": gates,
        "is_fin": is_fin, "results": results, "yearly": yearly,
        "coverage": coverage, "ciks": ciks, "raw": raw,
    }


def _validate(universe: str, data: dict, n: int = 12) -> dict:
    """Compare a deterministic sample with tools/facts_sources.annual_facts."""
    try:
        import facts_sources as fs
    except Exception as exc:
        return {"tested": 0, "mismatched": 0, "fields_tested": 0,
                "fields_mismatched": 0, "error": str(exc)}
    d = data["d"]
    m = data["m"]
    ciks = data["ciks"]
    work = d.assign(_cik=ciks, _date=pd.to_datetime(
        d["date"] if "date" in d.columns else d["year"].astype(str) + "-07-01",
        errors="coerce",
    ))
    work = work[work["_cik"].notna() & m["curr_ratio"].notna()].sort_values(["ticker", "year"])
    if work.empty:
        return {"tested": 0, "mismatched": 0, "fields_tested": 0,
                "fields_mismatched": 0}
    step = max(1, len(work) // n)
    sample = work.iloc[::step].head(n)
    fields = [
        ("curr_a", "curr_a"), ("curr_l", "curr_l"), ("ebit", "ebit"),
        ("interest", "interest"), ("equity", "equity"), ("cash", "cash"),
    ]
    tested = mismatched = ftested = fmismatched = 0
    for idx, r in sample.iterrows():
        try:
            fld, _src = fs.annual_facts(
                int(r["_cik"]), int(r["year"]) - 1, pd.Timestamp(r["_date"])
            )
        except Exception:
            continue
        tested += 1
        row_bad = False
        for mc, fc in fields:
            hv = m.at[idx, mc]
            av = fld.get(fc)
            if not (isinstance(av, (int, float, np.floating)) and np.isfinite(av)):
                continue
            if not np.isfinite(hv):
                row_bad = True
                fmismatched += 1
                ftested += 1
                continue
            if mc == "interest":
                hv, av = abs(float(hv)), abs(float(av))
            tol = max(1e6, 0.005 * max(abs(float(hv)), abs(float(av)), 1.0))
            ftested += 1
            if abs(float(hv) - float(av)) > tol:
                fmismatched += 1
                row_bad = True
        if row_bad:
            mismatched += 1
    return {
        "tested": tested, "mismatched": mismatched,
        "fields_tested": ftested, "fields_mismatched": fmismatched,
    }


def _summary_line(label: str, r: dict) -> str:
    s = r["summary"]
    if not s or not s.get("years", 0):
        return f"| {label} | 0 | — | — | 0 | — | — | — | — | — | — | — | — |"
    return (
        f"| {label} | {s.get('years', 0)} | {r['pass_all']:.1f} | "
        f"{s.get('avg_eligible_n', float('nan')):.1f} | "
        f"{s.get('avg_holdings', float('nan')):.1f} | {r['blocked_hold']} | "
        f"{s.get('mean_spread', float('nan')):+.2f} | "
        f"{s.get('compounded_spread', float('nan')):+.2f} | "
        f"{s.get('hit_rate', float('nan')):.1f} | "
        f"{s.get('worst_year_net', float('nan')):+.2f} ({s.get('worst_year', '')}) | "
        f"{s.get('down_capture', float('nan')):.2f} | "
        f"{s.get('first_half', float('nan')):+.2f}/{s.get('second_half', float('nan')):+.2f} | "
        f"{s.get('t', float('nan')):.2f} | {s.get('p', float('nan')):.3f}"
    )


def _print_rank_table(data: dict) -> None:
    print("\n| Condition | Yrs | PassAll% | AvgElig | Hold | BlockHold | Mean | Comp | Hit% | Worst | Down | 1st/2nd | t | p |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---:|---:|")
    for r in data["results"]:
        print(_summary_line(r["label"], r))


def main() -> None:
    print("WARNING: research-only debt/liquidity tests; no rule is promoted.")
    raw_panels = {u: ms.load(p) for u, p in PANELS.items()}
    all_tickers: set[str] = set()
    for d in raw_panels.values():
        all_tickers |= set(d["ticker"].astype(str).str.upper())
    fin_set, fin_src = _load_fin_set(all_tickers)
    print(f"\nFinancial-sector exemption map: {len(fin_set)} tickers; sources {fin_src}")

    members = {u: _read_members(u) for u in PANELS}
    # Map CIKs once to know which HF slices to load.
    all_ciks: set[str] = set()
    map_infos = {}
    for u, d in raw_panels.items():
        ciks, info = _map_ciks(d, members[u])
        map_infos[u] = info
        all_ciks |= {str(int(x)).zfill(10) for x in ciks if np.isfinite(x)}
    print(f"Unique panel CIKs mapped: {len(all_ciks)}; mapping {map_infos}")

    _load_hf_slim(all_ciks)
    _load_hf_wide(all_ciks)
    print(f"Loaded HF slices: {len(_HF or {})} CIKs, wide slices: {len(_HFW or {})} CIKs")

    out = {}
    for u in PANELS:
        data = _run_universe(u, raw_panels[u], members[u], fin_set, fin_src)
        # Reuse already loaded HF dictionaries; _load_hf_slim is cached.
        out[u] = data
        c = data["coverage"]
        print(f"\n=== {u.upper()}: {c['rows']} rows, {c['tickers']} tickers, "
              f"{c['years']}, financial rows {c['fin_rows']} ({c['fin_tickers']} tickers) ===")
        print("CIK map:", c["map"])
        print("Metric finite coverage (all rows):", c["finite"], "pct:", c["finite_pct"])
        _print_rank_table(data)

    # Internal consistency checks.
    expected = {
        "large": (2.95, 2.40),
        "mid": (0.04, -0.40),
        "small": (-0.98, -1.20),
    }
    for u, (em, ec) in expected.items():
        s0 = out[u]["results"][0]["summary"]
        assert abs(float(s0["mean_spread"]) - em) < 0.02, (u, s0)
        assert abs(float(s0["compounded_spread"]) - ec) < 0.02, (u, s0)
        for r in out[u]["results"]:
            if r["label"].startswith(("Interest coverage", "Net debt/EBITDA")):
                assert r["blocked_fin_rows"] == 0, (u, r["label"])
    print("Self-checks passed: baseline summaries match panel_analysis; financial exemption blocks zero financial rows for interest coverage and ND/EBITDA.")

    # Validation against facts_sources on a deterministic sample.
    print("\n=== VALIDATION vs tools/facts_sources.annual_facts (sample) ===")
    for u in PANELS:
        v = _validate(u, out[u], n=12)
        print(u, v)

    # Yearly combined-gate counts.
    for u in PANELS:
        print(f"\n=== YEARLY COMBINED STRICT GATE, {u.upper()} ===")
        print("Year | baseElig | gateElig | baseHold | gateHold | blockedHold | finRows")
        for r in out[u]["yearly"]:
            print(f"{r['year']} | {r['base_elig']} | {r['gate_elig']} | "
                  f"{r['base_hold']} | {r['gate_hold']} | {r['blocked_hold']} | {r['fin_rows']}")

    # Coverage / blocked row table.
    print("\n=== BLOCKED ROW COUNTS ===")
    for u in PANELS:
        print(f"-- {u} --")
        for r in out[u]["results"]:
            print(f"{r['label']}: blocked_rows={r['blocked_rows']}, "
                  f"blocked_fin_rows={r['blocked_fin_rows']}, "
                  f"blocked_holdings={r['blocked_hold']}, "
                  f"pass_all={r['pass_all']:.1f}%, pass_scored={r['pass_scored']:.1f}%")

    # Print a small diagnostic distribution for metrics.
    print("\n=== METRIC DISTRIBUTIONS (finite) ===")
    for u in PANELS:
        m = out[u]["m"]
        print(f"-- {u} --")
        for col in ("curr_ratio", "interest_cov", "nd_ebitda", "debt_equity"):
            x = m[col].dropna()
            if x.empty:
                print(col, "no finite values")
                continue
            q = x.quantile([0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99])
            print(col, "n=", len(x), "min=", round(float(x.min()), 3),
                  "p1=", round(float(q.loc[0.01]), 3),
                  "p10=", round(float(q.loc[0.1]), 3),
                  "med=", round(float(q.loc[0.5]), 3),
                  "p90=", round(float(q.loc[0.9]), 3),
                  "p99=", round(float(q.loc[0.99]), 3),
                  "max=", round(float(x.max()), 3))

    print("\nDONE (research output only; no files written).")


if __name__ == "__main__":
    main()
