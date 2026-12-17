#!/usr/bin/env python3
"""Research-only test of quarterly fundamental deterioration and falling-knife gates.

This tests the pasted falling-knife rule that uses two quarters of gross-margin
contraction (and a proxy for EPS deterioration using quarterly net income) on
the saved 2010-2025 panels. There are no analyst EPS estimates/revisions in the
saved data, so the EPS-revision part is only proxied by net-income contraction.

Files read:
- data/panel.csv, data/panel_mid.csv, data/panel_sp600.csv
- cache/hf_slim.parquet (quarterly facts)
- saved membership and sector maps

This script changes no frozen signal, weight, score, rank, buy-zone test,
report, panel or app file.

Run:
    .venv/bin/python scratch/buyzone_quarterly_deterioration.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scratch"))

import build_panel as bpm  # noqa: E402
import buyzone_financial_gates as fg  # noqa: E402
import buyzone_panel as bp  # noqa: E402
import custom_backtest as cb  # noqa: E402
import method_search as ms  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
HF_SLIM = ROOT / "cache" / "hf_slim.parquet"
SCAN = ROOT / "data" / "whole_market_scan.csv.gz"

# Tag priority follows tools/build_panel.py where these tags exist in the slim
# extract. Gross profit uses GrossProfit first, then revenue - cost.
REV_TAGS = list(bpm.DURATION["rev"])
GP_TAGS = list(bpm.DURATION["gp"])
COST_TAGS = list(bpm.DURATION["cost"])
NI_TAGS = list(bpm.DURATION["ni"])
NEEDED_TAGS = sorted(set(REV_TAGS + GP_TAGS + COST_TAGS + NI_TAGS))

FORMS_OK = ("10-Q", "10-K")
GAP_MIN, GAP_MAX = 60, 120
YOY_MIN, YOY_MAX = 330, 400


def _norm_cik(x) -> str | None:
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return None
    s = str(x).strip()
    if not s or s.lower() in ("nan", "none"):
        return None
    try:
        return str(int(float(s))).zfill(10)
    except (TypeError, ValueError):
        return None


def _load_quarterly() -> tuple[dict[str, pd.DataFrame], dict]:
    d = pd.read_parquet(
        HF_SLIM,
        columns=["cik", "tag", "value", "unit", "period_end", "period_kind",
                 "quarters", "form", "filed_date"],
    )
    d["cik"] = d["cik"].map(_norm_cik)
    d["period_end"] = pd.to_datetime(d["period_end"], errors="coerce")
    d["filed_date"] = pd.to_datetime(d["filed_date"], errors="coerce")
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    form = d["form"].fillna("").astype(str).str.upper()
    kind = d["period_kind"].fillna("").astype(str).str.lower()
    raw_quarter = int((kind == "quarter").sum())
    qtrs = pd.to_numeric(d["quarters"], errors="coerce")
    keep = (
        kind.eq("quarter")
        & d["unit"].eq("USD")
        & form.str.startswith(FORMS_OK)
        & d["tag"].isin(NEEDED_TAGS)
        & d["cik"].notna()
        & d["period_end"].notna()
        & d["filed_date"].notna()
        & d["value"].notna()
    )
    d = d[keep].copy()
    before_q = len(d)
    # period_kind='quarter' should be one quarter. A few rows may have a
    # missing quarters tag; do not drop those silently, report them.
    q1 = qtrs[keep]
    q_bad = int((q1.notna() & (q1 != 1)).sum())
    if q_bad:
        d = d.loc[~(q_bad_mask := (qtrs[keep].notna() & (qtrs[keep] != 1)))]
    d = d.sort_values(["cik", "tag", "period_end", "filed_date"])
    by_cik = {str(c): g for c, g in d.groupby("cik")}
    info = {
        "raw_quarter_rows": raw_quarter,
        "filtered_rows": int(len(d)),
        "before_quarters_filter": before_q,
        "quarters_ne_1_dropped": q_bad,
        "ciks": len(by_cik),
    }
    return by_cik, info


def _series_priority(ga: pd.DataFrame, tags: list[str]) -> pd.Series:
    """Latest filing <= asof for each (tag, period_end), earlier tag wins."""
    ga = ga.drop_duplicates(["tag", "period_end"], keep="last")
    out = pd.Series(dtype=float)
    for tag in tags:
        s = ga.loc[ga["tag"] == tag, ["period_end", "value"]].set_index("period_end")["value"]
        if s.empty:
            continue
        out = s.astype(float) if out.empty else out.combine_first(s.astype(float))
    return out


def _lookup(series: pd.Series, end: pd.Timestamp) -> float:
    if series.empty or end not in series.index:
        return float("nan")
    v = float(series.loc[end])
    return v if np.isfinite(v) else float("nan")


def _prior_year(series: pd.Series, end: pd.Timestamp) -> float:
    if series.empty:
        return float("nan")
    diffs = np.array([(end - x).days for x in series.index], dtype=float)
    ok = (diffs >= YOY_MIN) & (diffs <= YOY_MAX)
    if not ok.any():
        return float("nan")
    idx = np.where(ok)[0]
    best = idx[np.argmin(np.abs(diffs[idx] - 365.0))]
    v = float(series.iloc[best])
    return v if np.isfinite(v) else float("nan")


def _previous_quarter(ends: list[pd.Timestamp], end: pd.Timestamp) -> pd.Timestamp | None:
    """Latest older quarter end 60-120 days before `end`."""
    best = None
    for x in reversed(ends):
        if x >= end:
            continue
        gap = (end - x).days
        if GAP_MIN <= gap <= GAP_MAX:
            best = x
            break
        if gap > GAP_MAX:
            break
    return best


def _quarter_metrics(g: pd.DataFrame, asof: pd.Timestamp) -> dict:
    """Gross-margin and net-income two-quarter deterioration at one panel date."""
    out = {
        "cik": None, "asof": asof,
        "e1": pd.NaT, "e0": pd.NaT, "e2": pd.NaT, "p1": pd.NaT, "p0": pd.NaT,
        "gap10_days": np.nan, "gap20_days": np.nan,
        "gm_e1": np.nan, "gm_e0": np.nan, "gm_p1": np.nan, "gm_p0": np.nan,
        "gm_yoy_avail": False, "gm_yoy_contract": np.nan,
        "gm_seq_avail": False, "gm_seq_contract": np.nan,
        "ni_e1": np.nan, "ni_e0": np.nan, "ni_p1": np.nan, "ni_p0": np.nan,
        "ni_yoy_avail": False, "ni_yoy_contract": np.nan,
        "extreme_gm": 0, "neg_rev_dropped": 0,
    }
    if g is None or g.empty:
        return out
    ga = g[(g["filed_date"] <= asof) & (g["period_end"] <= asof)]
    if ga.empty:
        return out
    rev = _series_priority(ga, REV_TAGS)
    gp = _series_priority(ga, GP_TAGS)
    cost = _series_priority(ga, COST_TAGS)
    ni = _series_priority(ga, NI_TAGS)

    # Revenue must be positive for a gross margin. Cost can be negative for a
    # few odd filers; do not clip. Extreme margins are counted as validation.
    rev_pos = rev[rev > 0]
    out["neg_rev_dropped"] = int((rev <= 0).sum())
    gp_from_cost = rev_pos.sub(cost.reindex(rev_pos.index)) if not cost.empty else pd.Series(dtype=float)
    gross = gp.reindex(rev_pos.index).combine_first(gp_from_cost)
    gm = (gross / rev_pos).replace([np.inf, -np.inf], np.nan).dropna()
    out["extreme_gm"] = int((gm.abs() > 2.0).sum())
    ni = ni.dropna().astype(float)

    # The latest two reported quarters are taken from all relevant quarterly
    # facts known at asof, so the same quarters are used for every test.
    ends = sorted(set(rev_pos.index) | set(gm.index) | set(ni.index))
    if not ends:
        return out
    e1 = ends[-1]
    e0 = _previous_quarter(ends, e1)
    out.update({"e1": e1, "e0": e0 if e0 is not None else pd.NaT})
    if e0 is None:
        return out
    out["gap10_days"] = float((e1 - e0).days)

    # Prior-year same quarters for gross margin and net income.
    gm_p1 = _prior_year(gm, e1)
    gm_p0 = _prior_year(gm, e0)
    gm_e1 = _lookup(gm, e1)
    gm_e0 = _lookup(gm, e0)
    out.update({"gm_e1": gm_e1, "gm_e0": gm_e0, "gm_p1": gm_p1, "gm_p0": gm_p0})
    if all(np.isfinite(x) for x in [gm_e1, gm_e0, gm_p1, gm_p0]):
        out["gm_yoy_avail"] = True
        out["gm_yoy_contract"] = bool(gm_e1 < gm_p1 and gm_e0 < gm_p0)

    # Sequential two-quarter decline needs the quarter before e0.
    e2 = _previous_quarter(ends, e0)
    if e2 is not None:
        out["e2"] = e2
        out["gap20_days"] = float((e0 - e2).days)
        gm_e2 = _lookup(gm, e2)
        if all(np.isfinite(x) for x in [gm_e1, gm_e0, gm_e2]):
            out["gm_seq_avail"] = True
            out["gm_seq_contract"] = bool(gm_e1 < gm_e0 and gm_e0 < gm_e2)

    ni_p1 = _prior_year(ni, e1)
    ni_p0 = _prior_year(ni, e0)
    ni_e1 = _lookup(ni, e1)
    ni_e0 = _lookup(ni, e0)
    out.update({"ni_e1": ni_e1, "ni_e0": ni_e0, "ni_p1": ni_p1, "ni_p0": ni_p0})
    if all(np.isfinite(x) for x in [ni_e1, ni_e0, ni_p1, ni_p0]):
        out["ni_yoy_avail"] = True
        out["ni_yoy_contract"] = bool(ni_e1 < ni_p1 and ni_e0 < ni_p0)

    # Record prior-year period ends used, for spacing validation.
    def _py_end(series: pd.Series, end: pd.Timestamp) -> pd.Timestamp | None:
        if series.empty:
            return None
        diffs = np.array([(end - x).days for x in series.index], dtype=float)
        ok = (diffs >= YOY_MIN) & (diffs <= YOY_MAX)
        if not ok.any():
            return None
        idx = np.where(ok)[0]
        best = idx[np.argmin(np.abs(diffs[idx] - 365.0))]
        return series.index[best]

    p1 = _py_end(ni if not ni.empty else gm, e1)
    p0 = _py_end(ni if not ni.empty else gm, e0)
    out["p1"] = p1 if p1 is not None else pd.NaT
    out["p0"] = p0 if p0 is not None else pd.NaT
    return out


def _attach_metrics(raw: pd.DataFrame, by_cik: dict[str, pd.DataFrame],
                    members: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Compute quarter metrics for every raw panel row, point-in-time."""
    work = raw[["ticker", "date", "year"]].copy()
    work["ticker"] = work["ticker"].astype(str).str.upper()
    work["date"] = pd.to_datetime(work["date"], errors="coerce")
    ciks, map_info = fg._map_ciks(work, members)
    work["_cik"] = ciks.map(_norm_cik)
    rows = []
    for r in work.rename(columns={"_cik": "cik_map"}).itertuples():
        g = by_cik.get(r.cik_map) if isinstance(r.cik_map, str) else None
        m = _quarter_metrics(g, pd.Timestamp(r.date)) if g is not None else None
        if m is None:
            m = _quarter_metrics(pd.DataFrame(), pd.Timestamp(r.date))
        m["ticker"] = r.ticker
        m["year"] = int(r.year)
        rows.append(m)
    out = pd.DataFrame(rows)
    out["_cik"] = work["_cik"].values
    return out, map_info


def _baseline_holdings(d: pd.DataFrame, frozen: pd.Series) -> set[tuple[str, int]]:
    held: set[tuple[str, int]] = set()
    tmp = d.copy()
    tmp["_score"] = frozen
    for year in sorted(tmp["year"].dropna().unique()):
        y = tmp[(tmp["year"] == year) & tmp["fwd"].notna() & tmp["_score"].notna()]
        if len(y) < bp.MIN_HOLDINGS:
            continue
        k = max(2, int(len(y) * bp.FRAC))
        if k < bp.MIN_HOLDINGS:
            continue
        pick = y.nlargest(k, "_score")
        for t in pick["ticker"].astype(str).str.upper():
            held.add((t, int(year)))
    return held


def _row_stats(name: str, res: dict, mask: pd.Series, avail: pd.Series,
               d: pd.DataFrame, held: set[tuple[str, int]], frozen: pd.Series,
               desc: str) -> dict:
    mask = mask.fillna(False).astype(bool)
    avail = avail.fillna(False).astype(bool)
    s = res.get("summary") or {}
    years = int(s.get("years", 0) or 0)
    held_flag = pd.Series(
        [(str(t).upper(), int(y)) in held for t, y in zip(d["ticker"], d["year"])],
        index=d.index,
    )
    row = {
        "Condition": name,
        "Desc": desc,
        "Yrs": years,
        "InputFill%": round(float(avail.mean() * 100.0), 1) if len(avail) else float("nan"),
        "GatePass%": round(float(mask.mean() * 100.0), 1) if len(mask) else float("nan"),
        "Blocked": int((~mask).sum()),
        "HeldBlocked": int((held_flag & ~mask).sum()),
        "FrozenEligBlocked": int((~mask & frozen.notna()).sum()),
    }
    if years == 0:
        row.update({
            "AvgElig": f"{s.get('eligible_min', 0)}-{s.get('eligible_max', 0)}",
            "Hold": "—", "Mean": "—", "MeanAll": "—", "Comp": "—", "Hit%": "—",
            "Worst": "—", "WorstYr": "—", "Down": "—", "1st": "—", "2nd": "—",
            "t": "—", "p": "—", "SkippedYrs": len(s.get("skipped_years", [])),
        })
        return row
    row.update({
        "AvgElig": round(float(s.get("avg_eligible_n", float("nan"))), 1),
        "Hold": round(float(s.get("avg_holdings", float("nan"))), 1),
        "Mean": round(float(s.get("mean_spread", float("nan"))), 2),
        "MeanAll": round(float(s.get("mean_spread_all", float("nan"))), 2),
        "Comp": round(float(s.get("compounded_spread", float("nan"))), 2),
        "Hit%": round(float(s.get("hit_rate", float("nan"))), 1),
        "Worst": round(float(s.get("worst_year_net", float("nan"))), 2),
        "WorstYr": str(s.get("worst_year", "")),
        "Down": round(float(s.get("down_capture", float("nan"))), 2),
        "1st": round(float(s.get("first_half", float("nan"))), 2),
        "2nd": round(float(s.get("second_half", float("nan"))), 2),
        "t": round(float(s.get("t", float("nan"))), 2),
        "p": round(float(s.get("p", float("nan"))), 3),
        "SkippedYrs": len(s.get("skipped_years", [])),
    })
    return row


def _build_gates(d: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series, str]]:
    """Pre-specified gates; missing required inputs fail closed."""
    fin = d["_fin"].fillna(False).astype(bool)
    mom = pd.to_numeric(d["mom12_1"], errors="coerce")
    mom_ok = mom.notna()
    mom_low = mom_ok & (mom < -0.20)

    gm_avail = d["gm_yoy_avail"].fillna(False).astype(bool)
    gm_contract = d["gm_yoy_contract"].fillna(False).astype(bool) & gm_avail
    gm_seq_avail = d["gm_seq_avail"].fillna(False).astype(bool)
    gm_seq_contract = d["gm_seq_contract"].fillna(False).astype(bool) & gm_seq_avail
    ni_avail = d["ni_yoy_avail"].fillna(False).astype(bool)
    ni_contract = d["ni_yoy_contract"].fillna(False).astype(bool) & ni_avail

    # Financials are exempt from gross-margin tests. Net-income tests apply to
    # all names. Strict gates require the needed inputs for the relevant names.
    gm1_strict_avail = fin | gm_avail
    gm1_strict = gm1_strict_avail & ~(gm_contract & ~fin)
    gm1_missing = ~(gm_contract & ~fin)

    gm2_strict_avail = fin | gm_seq_avail
    gm2_strict = gm2_strict_avail & ~(gm_seq_contract & ~fin)
    gm2_missing = ~(gm_seq_contract & ~fin)

    ni_strict = ni_avail & ~ni_contract
    ni_missing = ~ni_contract

    # Combined pasted falling-knife proxy: mom < -20 AND (GM contraction OR NI
    # contraction). For financials the GM leg is not applicable, so they need
    # momentum and NI. Strict requires all applicable inputs.
    comp_avail = mom_ok & ni_avail & (fin | gm_avail)
    knife_block = mom_low & ((~fin & gm_contract) | ni_contract)
    knife_strict = comp_avail & ~knife_block
    knife_missing = ~knife_block

    # Simpler momentum + gross-margin contraction gate (financials exempt).
    mg_avail = fin | (mom_ok & gm_avail)
    mg_block = ~fin & mom_low & gm_contract
    mg_strict = mg_avail & ~mg_block
    mg_missing = ~mg_block

    return {
        "Gross margin YoY contraction in latest 2 quarters (strict)": (
            gm1_strict, gm1_strict_avail,
            "nonfinancial: GM lower YoY in each of latest two reported quarters; missing fails; financials exempt",
        ),
        "Gross margin YoY contraction (missing allowed)": (
            gm1_missing, gm1_strict_avail,
            "same, but missing GM data passes; only observed contraction blocks",
        ),
        "Gross margin sequential decline for 2 quarters (strict)": (
            gm2_strict, gm2_strict_avail,
            "nonfinancial: latest GM < prior quarter < quarter before; missing fails; financials exempt",
        ),
        "Net income YoY contraction in latest 2 quarters (strict)": (
            ni_strict, ni_avail,
            "all names: NI lower YoY in each of latest two reported quarters; missing fails",
        ),
        "Net income YoY contraction (missing allowed)": (
            ni_missing, ni_avail,
            "same, but missing NI data passes; only observed contraction blocks",
        ),
        "Falling-knife proxy: mom < -20% AND (GM or NI contraction) (strict)": (
            knife_strict, comp_avail,
            "block when mom < -20% and either nonfinancial GM YoY or NI YoY contracted in latest two quarters; all applicable inputs needed",
        ),
        "Falling-knife proxy (missing allowed)": (
            knife_missing, comp_avail,
            "same, but missing components pass; only observed mom < -20% plus observed contraction blocks",
        ),
        "Momentum < -20% AND GM contraction (strict)": (
            mg_strict, mg_avail,
            "nonfinancial: block when mom < -20% and GM contracted YoY in latest two quarters; financials exempt; missing fails",
        ),
        "Momentum < -20% AND GM contraction (missing allowed)": (
            mg_missing, mg_avail,
            "same, but missing components pass; only observed combined condition blocks",
        ),
    }


def main() -> None:
    by_cik, load_info = _load_quarterly()
    print("=== QUARTERLY DATA ===")
    print(load_info)
    print("Revenue tags:", REV_TAGS)
    print("Gross profit tags:", GP_TAGS)
    print("Cost tags:", COST_TAGS)
    print("Net income tags:", NI_TAGS)
    print("Forms accepted starting:", FORMS_OK)
    print(f"Quarter spacing rule: {GAP_MIN}-{GAP_MAX} days; prior-year rule: {YOY_MIN}-{YOY_MAX} days")

    scan = pd.read_csv(SCAN, usecols=["Ticker", "Sector", "Industry"], low_memory=False)
    sectors = pd.read_csv(ROOT / "data" / "sectors.csv")
    sp6cur = pd.read_csv(ROOT / "data" / "sp600_membership.csv")
    sp6pit = pd.read_csv(ROOT / "data" / "sp600_membership_pit.csv")

    for universe, path in PANELS.items():
        raw = pd.read_csv(path)
        raw["ticker"] = raw["ticker"].astype(str).str.upper()
        fin_info = fg._load_classification(
            set(raw["ticker"].astype(str)), scan, sectors, sp6cur, sp6pit)
        fin = fin_info["fin"]
        members = fg._read_members(universe)
        q, map_info = _attach_metrics(raw, by_cik, members)
        q["_fin"] = q["ticker"].astype(str).str.upper().isin(fin)
        q = q.set_index(["ticker", "year"]).sort_index()

        d = ms.load(path)
        d["ticker"] = d["ticker"].astype(str).str.upper()
        d["year"] = pd.to_numeric(d["year"], errors="coerce").astype(int)
        join_cols = ["ticker", "year"]
        d = d.merge(q.reset_index(), on=join_cols, how="left", suffixes=("", "_q"))
        d["_fin"] = d["ticker"].isin(fin)
        # Restore any duplicate column names if merge produced suffix conflicts.
        for col in ["e1", "e0", "e2", "p1", "p0", "gm_yoy_avail", "gm_yoy_contract",
                    "gm_seq_avail", "gm_seq_contract", "ni_yoy_avail", "ni_yoy_contract",
                    "gap10_days", "gap20_days", "extreme_gm", "neg_rev_dropped"]:
            if col + "_q" in d.columns and col not in d.columns:
                d[col] = d[col + "_q"]
        frozen = cb.score(d, cb.FROZEN, rank_by_year=True)
        held = _baseline_holdings(d, frozen)
        base = bp.run_condition(d, frozen, None)

        print(f"\n=== {universe.upper()} ===")
        print(f"rows {len(d)}, tickers {d['ticker'].nunique()}, years {int(d['year'].min())}-{int(d['year'].max())}")
        print(f"financial rows {int(d['_fin'].sum())}, tickers {len(fin)}")
        print("CIK map:", map_info)
        base_row = _row_stats("Frozen mix baseline", base, pd.Series(True, index=d.index),
                              pd.Series(True, index=d.index), d, held, frozen,
                              "bm + gpa + accruals + ohlson, yearly ranks, top fifth, 10 bp/side")
        base_row.update({"Blocked": 0, "HeldBlocked": 0, "FrozenEligBlocked": 0,
                         "InputFill%": 100.0, "GatePass%": 100.0})

        # Coverage and validation summary.
        gm_avail_nonfin = (q["gm_yoy_avail"].fillna(False) & ~q["_fin"].fillna(False))
        gm_cont_nonfin = (q["gm_yoy_contract"].fillna(False) & gm_avail_nonfin)
        gm_seq_avail_nonfin = (q["gm_seq_avail"].fillna(False) & ~q["_fin"].fillna(False))
        gm_seq_cont_nonfin = (q["gm_seq_contract"].fillna(False) & gm_seq_avail_nonfin)
        ni_avail_all = q["ni_yoy_avail"].fillna(False)
        ni_cont_all = q["ni_yoy_contract"].fillna(False) & ni_avail_all
        nonfin = ~q["_fin"].fillna(False)
        print("COVERAGE:")
        print(f"  nonfinancial rows {int(nonfin.sum())}; GM YoY available {int(gm_avail_nonfin.sum())} "
              f"({gm_avail_nonfin.sum()/max(1,nonfin.sum())*100:.1f}%); GM YoY contractions {int(gm_cont_nonfin.sum())}")
        print(f"  nonfinancial GM sequential available {int(gm_seq_avail_nonfin.sum())} "
              f"({gm_seq_avail_nonfin.sum()/max(1,nonfin.sum())*100:.1f}%); contractions {int(gm_seq_cont_nonfin.sum())}")
        print(f"  all rows NI YoY available {int(ni_avail_all.sum())} "
              f"({ni_avail_all.mean()*100:.1f}%); NI contractions {int(ni_cont_all.sum())}")
        gaps = q["gap10_days"].dropna()
        gaps_ok = ((gaps >= GAP_MIN) & (gaps <= GAP_MAX)).sum()
        print(f"  latest-two quarter spacing: {len(gaps)} rows, {int(gaps_ok)} in 60-120 days")
        print(f"  extreme |gross margin| > 2.0: {int(q['extreme_gm'].fillna(0).sum())} quarter ends; "
              f"negative/zero revenue dropped: {int(q['neg_rev_dropped'].fillna(0).sum())}")

        # Yearly coverage table.
        yr_rows = []
        for y, g in q.groupby(level="year"):
            nf = ~g["_fin"].fillna(False)
            yr_rows.append({
                "Year": int(y), "Rows": int(len(g)),
                "GM_avail": int((g["gm_yoy_avail"].fillna(False) & nf).sum()),
                "GM_cont": int((g["gm_yoy_contract"].fillna(False) & nf).sum()),
                "GM_seq_avail": int((g["gm_seq_avail"].fillna(False) & nf).sum()),
                "NI_avail": int(g["ni_yoy_avail"].fillna(False).sum()),
                "NI_cont": int((g["ni_yoy_contract"].fillna(False) & g["ni_yoy_avail"].fillna(False)).sum()),
            })
        print("YEARLY COVERAGE:")
        print(pd.DataFrame(yr_rows).to_string(index=False))

        gates = _build_gates(d)
        rows = [base_row]
        for name, (mask, avail, desc) in gates.items():
            # Q was merged into d, so use d columns directly for mask alignment.
            res = bp.run_condition(d, frozen, mask)
            rows.append(_row_stats(name, res, mask, avail, d, held, frozen, desc))
        print("\nGATE RESULTS:")
        cols = ["Condition", "Yrs", "InputFill%", "GatePass%", "Blocked", "HeldBlocked",
                "FrozenEligBlocked", "AvgElig", "Hold", "Mean", "MeanAll", "Comp",
                "Hit%", "Worst", "WorstYr", "Down", "1st", "2nd", "t", "p", "SkippedYrs"]
        with pd.option_context("display.max_columns", None, "display.width", 360,
                               "display.max_colwidth", 100):
            print(pd.DataFrame(rows)[cols].to_string(index=False))
        print("GATE DEFINITIONS:")
        for r in rows[1:]:
            print(f"  - {r['Condition']}: {r['Desc']}")


if __name__ == "__main__":
    main()
