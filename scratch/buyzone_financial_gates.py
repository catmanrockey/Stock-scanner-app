#!/usr/bin/env python3
"""Research-only tests of bank/insurer survival proxies on the saved panels.

This script does not change any frozen signal, weight, score, rank, buy-zone
test, report, panel or app file. It reads the saved 2010-2025 panels, sector
maps, membership lists and saved SEC facts, then tests fixed gates:

Primary (fit before the run):
1. bank-run proxy: block a financial name when roa > 0 AND cfo_a < 0;
2. cfo_a < 0 alone;
3. roa > 0 AND fcf_a < 0;
4. equity/assets < 7% (strict, missing fails closed);
5. equity/assets < 5% (strict sensitivity).

Each gate is applied globally, but it only blocks names classified as
financial. Non-financial names are unaffected. A second set of runs uses
financial names only, with yearly top-fifth baskets, and reports whether the
8-name floor makes the test possible.

Run:
    .venv/bin/python scratch/buyzone_financial_gates.py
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


def _read_members(universe: str) -> pd.DataFrame:
    frames = []
    for path in MEMBER_FILES[universe]:
        d = pd.read_csv(path)
        d = d.rename(columns={"start_date": "start", "end_date": "end"})
        d = d.dropna(subset=["ticker"]).copy()
        d["ticker"] = d["ticker"].astype(str).str.upper()
        d["start"] = pd.to_datetime(d.get("start"), errors="coerce")
        d["end"] = pd.to_datetime(
            d.get("end").astype(str).replace("9999-12-31", "2100-01-01"),
            errors="coerce",
        )
        d["cik"] = pd.to_numeric(d.get("cik"), errors="coerce")
        frames.append(d[["ticker", "start", "end", "cik"]])
    return pd.concat(frames, ignore_index=True).drop_duplicates()


def _load_classification(panel_tickers: set[str], scan: pd.DataFrame,
                         sectors: pd.DataFrame, sp6cur: pd.DataFrame,
                         sp6pit: pd.DataFrame) -> dict:
    """Union of saved sector/industry maps; current maps applied backwards."""
    t = {str(x).upper() for x in panel_tickers}
    scan_fin = set(
        scan.loc[
            scan["Ticker"].astype(str).str.upper().isin(t)
            & scan["Sector"].astype(str).eq("Financial Services"),
            "Ticker",
        ].astype(str).str.upper()
    )
    sec_fin = set(
        sectors.loc[
            sectors["ticker"].astype(str).str.upper().isin(t)
            & sectors["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    sp6cur_fin = set(
        sp6cur.loc[
            sp6cur["ticker"].astype(str).str.upper().isin(t)
            & sp6cur["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    sp6pit_fin = set(
        sp6pit.loc[
            sp6pit["ticker"].astype(str).str.upper().isin(t)
            & sp6pit["sector"].astype(str).eq("Financials"),
            "ticker",
        ].astype(str).str.upper()
    )
    fin = scan_fin | sec_fin | sp6cur_fin | sp6pit_fin

    ind_map: dict[str, str] = {}
    for frame, tcol, icol in (
        (sp6pit, "ticker", "industry"),
        (sp6cur, "ticker", "industry"),
        (scan, "Ticker", "Industry"),
    ):
        if icol not in frame.columns:
            continue
        for ticker, ind in zip(frame[tcol].astype(str).str.upper(), frame[icol]):
            if ticker in fin and isinstance(ind, str) and ind.strip():
                ind_map[ticker] = ind.strip()
    banks = {x for x in fin if "bank" in ind_map.get(x, "").lower()}
    insurers = {
        x for x in fin
        if ("insurance" in ind_map.get(x, "").lower()
            or "reinsur" in ind_map.get(x, "").lower())
        and "broker" not in ind_map.get(x, "").lower()
    }
    return {
        "fin": fin,
        "banks": banks,
        "insurers": insurers,
        "other": fin - banks - insurers,
        "industry": ind_map,
        "sources": {
            "scan": scan_fin,
            "sectors": sec_fin,
            "sp600_current": sp6cur_fin,
            "sp600_pit": sp6pit_fin,
        },
    }


def _load_hf_eq() -> dict[str, pd.DataFrame] | None:
    """Saved HF facts, filtered to the balance-sheet and annual anchor tags."""
    path = ROOT / "cache" / "hf_slim.parquet"
    if not path.exists():
        return None
    try:
        hf = pd.read_parquet(
            path,
            columns=[
                "cik", "tag", "value", "unit", "period_end",
                "period_kind", "quarters", "form", "filed_date",
            ],
        )
    except Exception:
        return None
    hf["cik"] = hf["cik"].astype(str).str.zfill(10)
    hf["period_end"] = pd.to_datetime(hf["period_end"], errors="coerce")
    hf["filed_date"] = pd.to_datetime(hf["filed_date"], errors="coerce")
    rel_tags = set(
        bpm.INSTANT["assets"]
        + bpm.INSTANT["equity"]
        + bpm.DURATION["rev"]
        + bpm.DURATION["ni"]
    )
    hf = hf[
        hf["tag"].isin(rel_tags)
        & hf["unit"].eq("USD")
        & hf["period_end"].notna()
        & hf["filed_date"].notna()
    ].copy()
    hf = hf.sort_values(["cik", "filed_date"])
    return {str(c): g for c, g in hf.groupby("cik")}


def _fast_eq_a(by_cik: dict[str, pd.DataFrame] | None, cik: int,
               fiscal_year: int, asof: pd.Timestamp) -> float:
    """Point-in-time equity/assets, matching tools/facts_sources.py.

    No fact filed after asof is used. The annual period end is the mode of the
    annual revenue/net-income facts for the fiscal year; the balance-sheet tags
    must sit within five days of that end. Equity tag order matches build_panel.
    """
    if by_cik is None:
        return float("nan")
    g = by_cik.get(str(cik).zfill(10))
    if g is None or g.empty:
        return float("nan")
    g = g[g["filed_date"] <= asof]
    if g.empty:
        return float("nan")
    dur = g[g["tag"].isin(bpm.DURATION["rev"] + bpm.DURATION["ni"])].copy()
    if dur.empty:
        return float("nan")
    annual = (
        dur["period_kind"].astype(str).str.lower().isin(["year", "annual"])
        | (pd.to_numeric(dur["quarters"], errors="coerce") == 4)
    )
    dur = dur[annual].drop_duplicates(["tag", "period_end"], keep="last")
    if dur.empty:
        return float("nan")
    cand = dur[
        (dur["period_end"].dt.year == fiscal_year)
        | ((dur["period_end"].dt.year == fiscal_year + 1)
           & (dur["period_end"].dt.month <= 3))
    ]
    if cand.empty:
        return float("nan")
    end = cand["period_end"].mode().iloc[0]
    inst = g[g["tag"].isin(bpm.INSTANT["assets"] + bpm.INSTANT["equity"])].copy()
    inst = inst[(inst["period_end"] - end).abs() <= pd.Timedelta(days=5)]
    if inst.empty:
        return float("nan")
    inst = inst.drop_duplicates(["tag", "period_end"], keep="last")
    assets = float("nan")
    for tag in bpm.INSTANT["assets"]:
        q = inst[inst["tag"] == tag]
        if not q.empty:
            assets = float(q.sort_values("filed_date").iloc[-1]["value"])
            break
    equity = float("nan")
    for tag in bpm.INSTANT["equity"]:
        q = inst[inst["tag"] == tag]
        if not q.empty:
            equity = float(q.sort_values("filed_date").iloc[-1]["value"])
            break
    if not (np.isfinite(assets) and assets > 0 and np.isfinite(equity)):
        return float("nan")
    return float(equity / assets)


def _map_ciks(d: pd.DataFrame, members: pd.DataFrame) -> tuple[pd.Series, dict]:
    """Active membership CIK at the panel date; unique-ticker fallback."""
    ciks: list[float] = []
    active = 0
    fallback = 0
    unmapped = 0
    for r in d.itertuples():
        dt = pd.Timestamp(r.date)
        ticker = str(r.ticker).upper()
        g = members[
            (members["ticker"] == ticker)
            & (members["start"] <= dt)
            & (members["end"] >= dt)
            & members["cik"].notna()
        ]
        if not g.empty:
            active += 1
            ciks.append(float(g.iloc[0]["cik"]))
            continue
        g2 = members[(members["ticker"] == ticker) & members["cik"].notna()]
        uniq = g2["cik"].dropna().unique()
        if len(uniq) == 1:
            fallback += 1
            ciks.append(float(uniq[0]))
        else:
            unmapped += 1
            ciks.append(float("nan"))
    return pd.Series(ciks, index=d.index), {
        "active": active, "fallback": fallback, "unmapped": unmapped,
    }


def _compute_eq_assets(raw: pd.DataFrame, fin: set[str], members: pd.DataFrame,
                       by_cik: dict[str, pd.DataFrame] | None) -> tuple[pd.DataFrame, dict]:
    """Equity/assets for financial panel rows, with saved-facts fallback."""
    inf = raw[raw["ticker"].astype(str).str.upper().isin(fin)].copy()
    inf["ticker"] = inf["ticker"].astype(str).str.upper()
    inf = inf.drop_duplicates(["ticker", "year"])
    ciks, map_info = _map_ciks(inf, members)
    values: list[float] = []
    n_hf = 0
    n_cf = 0
    n_missing = 0
    for r, cik in zip(inf.itertuples(), ciks):
        val = float("nan")
        if np.isfinite(cik):
            val = _fast_eq_a(by_cik, int(cik), int(r.year) - 1, pd.Timestamp(r.date))
            if np.isfinite(val):
                n_hf += 1
        if not np.isfinite(val) and np.isfinite(cik):
            # Only missing HF rows pay the slower companyfacts fallback.
            try:
                import facts_sources as fs
                fld, _src = fs.annual_facts(int(cik), int(r.year) - 1,
                                            pd.Timestamp(r.date))
                assets = fld.get("assets")
                equity = fld.get("equity")
                if (
                    isinstance(assets, (int, float, np.floating))
                    and isinstance(equity, (int, float, np.floating))
                    and np.isfinite(assets) and assets > 0
                    and np.isfinite(equity)
                ):
                    val = float(equity / assets)
                    n_cf += 1
            except Exception:
                pass
        if not np.isfinite(val):
            n_missing += 1
        values.append(val)
    out = pd.DataFrame({
        "ticker": inf["ticker"].to_numpy(),
        "year": inf["year"].astype(int).to_numpy(),
        "eq_a": values,
    })
    return out, {
        **map_info,
        "rows": int(len(inf)),
        "from_hf": n_hf,
        "from_companyfacts": n_cf,
        "missing": n_missing,
        "ciks": ciks,
    }


def _validate_eq(raw: pd.DataFrame, fin: set[str], members: pd.DataFrame,
                 eq: pd.DataFrame, by_cik: dict[str, pd.DataFrame] | None) -> tuple[int, int]:
    """Compare a deterministic sample with tools/facts_sources.annual_facts."""
    try:
        import facts_sources as fs
    except Exception:
        return 0, 0
    check = raw[raw["ticker"].astype(str).str.upper().isin(fin)].copy()
    check["ticker"] = check["ticker"].astype(str).str.upper()
    check = check.drop_duplicates(["ticker", "year"])
    ciks, _ = _map_ciks(check, members)
    check["cik"] = ciks.to_numpy()
    merged = check[["ticker", "year", "date", "cik"]].merge(
        eq, on=["ticker", "year"], how="inner"
    )
    merged = merged[merged["eq_a"].notna() & merged["cik"].notna()]
    sample = merged.sort_values(["ticker", "year"]).head(30)
    tested = 0
    mismatched = 0
    for r in sample.itertuples():
        fld, _src = fs.annual_facts(int(r.cik), int(r.year) - 1, pd.Timestamp(r.date))
        a = fld.get("assets")
        e = fld.get("equity")
        if not (
            isinstance(a, (int, float, np.floating))
            and isinstance(e, (int, float, np.floating))
            and np.isfinite(a) and a > 0 and np.isfinite(e)
        ):
            continue
        tested += 1
        if abs(float(e / a) - float(r.eq_a)) > 1e-12:
            mismatched += 1
    return tested, mismatched


def _gate_masks(d: pd.DataFrame, fin: set[str], eq: pd.DataFrame) -> dict[str, pd.Series]:
    """Fixed pass masks; non-financial names always pass; financial missing blocks."""
    is_fin = d["ticker"].astype(str).str.upper().isin(fin)
    eq_map = eq.set_index(["ticker", "year"])["eq_a"]
    d_eq = pd.MultiIndex.from_arrays([
        d["ticker"].astype(str).str.upper(), d["year"].astype(int)
    ])
    eq_a = pd.Series(eq_map.reindex(d_eq).to_numpy(), index=d.index)
    d = d.assign(_is_fin=is_fin, _eq_a=eq_a)
    fin_ok = d["_is_fin"]
    roa = pd.to_numeric(d["roa"], errors="coerce")
    cfo = pd.to_numeric(d["cfo_a"], errors="coerce")
    fcf = pd.to_numeric(d["fcf_a"], errors="coerce")
    eqv = pd.to_numeric(d["_eq_a"], errors="coerce")
    bankrun_block = (roa > 0) & (cfo < 0)
    bankrun = (~fin_ok) | (
        roa.notna() & cfo.notna() & ~bankrun_block
    )
    cfo_neg = (~fin_ok) | (cfo.notna() & (cfo >= 0))
    fcf_burn = (~fin_ok) | (
        roa.notna() & fcf.notna() & ~((roa > 0) & (fcf < 0))
    )
    eq7 = (~fin_ok) | (eqv.notna() & (eqv >= 0.07))
    eq5 = (~fin_ok) | (eqv.notna() & (eqv >= 0.05))
    return {
        "bankrun": bankrun.fillna(False),
        "cfo_neg": cfo_neg.fillna(False),
        "fcf_burn": fcf_burn.fillna(False),
        "eq_a_7": eq7.fillna(False),
        "eq_a_5": eq5.fillna(False),
    }, d


def _row_stats(res: dict, d: pd.DataFrame, mask: pd.Series | None,
               is_fin: pd.Series, path: str) -> dict:
    s = res.get("summary") or {}
    if not res.get("rows") or s.get("years", 0) == 0:
        return {
            "condition": path,
            "years": 0,
            "fill_pct": res.get("fill_pct", float("nan")),
            "gate_pass_pct": res.get("gate_pass_pct", float("nan")),
            "fin_pass_pct": float("nan"),
            "fin_blocked": 0,
            "eligible_min": s.get("eligible_min", 0),
            "eligible_max": s.get("eligible_max", 0),
            "untestable": True,
        }
    fin_rows = d[is_fin]
    fin_pass = float(mask[is_fin].mean() * 100.0) if mask is not None and is_fin.any() else 100.0
    fin_blocked = int((is_fin & ~mask).sum()) if mask is not None else 0
    return {
        "condition": path,
        "years": s.get("years", 0),
        "fill_pct": res.get("fill_pct", float("nan")),
        "gate_pass_pct": res.get("gate_pass_pct", float("nan")),
        "fin_pass_pct": fin_pass,
        "fin_blocked": fin_blocked,
        "avg_eligible": s.get("avg_eligible_n", float("nan")),
        "avg_holdings": s.get("avg_holdings", float("nan")),
        "mean": s.get("mean_spread", float("nan")),
        "mean_all": s.get("mean_spread_all", float("nan")),
        "comp": s.get("compounded_spread", float("nan")),
        "hit": s.get("hit_rate", float("nan")),
        "worst": s.get("worst_year_net", float("nan")),
        "worst_year": s.get("worst_year", ""),
        "down": s.get("down_capture", float("nan")),
        "first": s.get("first_half", float("nan")),
        "second": s.get("second_half", float("nan")),
        "p": s.get("p", float("nan")),
        "untestable": False,
    }


def _fmt_row(r: dict) -> str:
    if r.get("untestable"):
        return (
            f"| {r['condition']} | 0 | {r.get('eligible_min', 0)}-{r.get('eligible_max', 0)} | "
            f"{r.get('gate_pass_pct', float('nan')):.1f} | {r.get('fin_pass_pct', float('nan')):.1f} | "
            "untestable |"
        )
    return (
        f"| {r['condition']} | {r['years']} | {r['avg_eligible']:.1f} | {r['avg_holdings']:.1f} | "
        f"{r['mean']:+.2f} | {r['mean_all']:+.2f} | {r['comp']:+.2f} | {r['hit']:.1f} | "
        f"{r['worst']:+.2f} ({r['worst_year']}) | {r['down']:.2f} | "
        f"{r['first']:+.2f}/{r['second']:+.2f} | {r['p']:.3f} | "
        f"{r['gate_pass_pct']:.1f} | {r['fin_pass_pct']:.1f} | {r['fin_blocked']} |"
    )


def _yearly_rows(d: pd.DataFrame, score: pd.Series, mask: pd.Series,
                 res: dict, is_fin: pd.Series) -> list[dict]:
    """Year-by-year eligible/blocked counts for a global gate."""
    by_year = {int(r["year"]): r for r in res.get("rows", [])}
    rows = []
    tmp = d.assign(_score=score, _fin=is_fin)
    for y in sorted(tmp["year"].astype(int).unique()):
        w = tmp[(tmp["year"].astype(int) == y) & tmp["fwd"].notna()]
        base_elig = w[w["_score"].notna()]
        gate_elig = w[w["_score"].notna() & mask.loc[w.index].fillna(False)]
        fin_all = w[w["_fin"]]
        fin_blocked = fin_all[~mask.loc[fin_all.index].fillna(False)]
        fin_base_elig = base_elig[base_elig["_fin"]]
        fin_gate_elig = gate_elig[gate_elig["_fin"]]

        def picks(frame: pd.DataFrame) -> pd.DataFrame:
            if len(frame) < 8:
                return frame.iloc[0:0]
            k = max(2, int(len(frame) * 0.20))
            if k < 8:
                return frame.iloc[0:0]
            return frame.nlargest(k, "_score")

        pb = picks(base_elig)
        pg = picks(gate_elig)
        rr = by_year.get(y, {})
        rows.append({
            "year": y,
            "base_elig": len(base_elig),
            "gate_elig": len(gate_elig),
            "fin_all": len(fin_all),
            "fin_base_elig": len(fin_base_elig),
            "fin_gate_elig": len(fin_gate_elig),
            "fin_blocked": len(fin_blocked),
            "base_hold": len(pb),
            "base_fin_hold": int(pb["_fin"].sum()) if len(pb) else 0,
            "gate_hold": len(pg),
            "gate_fin_hold": int(pg["_fin"].sum()) if len(pg) else 0,
            "net": rr.get("net_pct", float("nan")),
            "spread": rr.get("spread_pts", float("nan")),
        })
    return rows


def _baseline_holdings(d: pd.DataFrame, score: pd.Series) -> set[tuple[str, int]]:
    """(ticker, year) pairs in the baseline top-fifth basket."""
    held: set[tuple[str, int]] = set()
    tmp = d.assign(_score=score)
    for y in sorted(tmp["year"].astype(int).unique()):
        w = tmp[(tmp["year"].astype(int) == y) & tmp["fwd"].notna()]
        w = w[w["_score"].notna()]
        if len(w) < 8:
            continue
        k = max(2, int(len(w) * 0.20))
        if k < 8:
            continue
        pick = w.nlargest(k, "_score")
        for r in pick.itertuples():
            held.add((str(r.ticker), int(r.year)))
    return held


def _block_breakdown(d: pd.DataFrame, mask: pd.Series, frozen: pd.Series,
                     fin_info: dict, name: str, base_held: set[tuple[str, int]]) -> dict:
    is_fin = d["_is_fin"]
    roa = pd.to_numeric(d["roa"], errors="coerce")
    cfo = pd.to_numeric(d["cfo_a"], errors="coerce")
    fcf = pd.to_numeric(d["fcf_a"], errors="coerce")
    eqv = pd.to_numeric(d["_eq_a"], errors="coerce")
    if name == "bankrun":
        actual = is_fin & (roa > 0) & (cfo < 0)
        missing = is_fin & (roa.isna() | cfo.isna())
    elif name == "cfo_neg":
        actual = is_fin & (cfo < 0)
        missing = is_fin & cfo.isna()
    elif name == "fcf_burn":
        actual = is_fin & (roa > 0) & (fcf < 0)
        missing = is_fin & (roa.isna() | fcf.isna())
    elif name == "eq_a_7":
        actual = is_fin & (eqv < 0.07)
        missing = is_fin & eqv.isna()
    elif name == "eq_a_5":
        actual = is_fin & (eqv < 0.05)
        missing = is_fin & eqv.isna()
    else:
        actual = pd.Series(False, index=d.index)
        missing = pd.Series(False, index=d.index)
    blocked = is_fin & ~mask.fillna(False)
    held = d.apply(lambda r: (str(r["ticker"]), int(r["year"])) in base_held, axis=1)
    return {
        "gate": name,
        "actual": int(actual.sum()),
        "missing": int(missing.sum()),
        "blocked": int(blocked.sum()),
        "frozen_eligible_blocked": int((blocked & frozen.notna()).sum()),
        "baseline_holdings_blocked": int((blocked & held).sum()),
        "banks": int((blocked & d["ticker"].astype(str).str.upper().isin(fin_info["banks"])).sum()),
        "insurers": int((blocked & d["ticker"].astype(str).str.upper().isin(fin_info["insurers"])).sum()),
        "other": int((blocked & d["ticker"].astype(str).str.upper().isin(fin_info["other"])).sum()),
    }


def _eqw_summary(rows: list[tuple], name: str) -> dict:
    if not rows:
        return {"gate": name, "years": 0, "avg_pass": float("nan"),
                "avg_blocked": 0.0, "base": float("nan"),
                "pass": float("nan"), "spread": float("nan"),
                "hit": float("nan"), "worst": float("nan"),
                "blocked_ret": float("nan")}
    spreads = np.array([r[4] - r[3] for r in rows], dtype=float)
    blocked_vals = [r[5] for r in rows if np.isfinite(r[5])]
    return {
        "gate": name,
        "years": len(rows),
        "avg_pass": float(np.mean([r[1] for r in rows])),
        "avg_blocked": float(np.mean([r[2] for r in rows])),
        "base": float(np.mean([r[3] for r in rows])),
        "pass": float(np.mean([r[4] for r in rows])),
        "spread": float(spreads.mean()),
        "hit": float(100.0 * (spreads > 0).mean()),
        "worst": float(spreads.min()),
        "blocked_ret": float(np.mean(blocked_vals)) if blocked_vals else float("nan"),
    }


def _fin_equal_weight(d: pd.DataFrame, masks: dict[str, pd.Series]) -> list[dict]:
    """Equal-weight all-financial annual diagnostic (not the frozen top fifth)."""
    sub = d[d["_is_fin"] & d["fwd"].notna()].copy()
    if sub.empty:
        return [_eqw_summary([], "baseline")]
    base_rows = []
    for y in sorted(sub["year"].astype(int).unique()):
        w = sub[sub["year"].astype(int) == y]
        if len(w) < 8:
            continue
        ret = float(w["fwd"].mean() * 100.0)
        base_rows.append((int(y), len(w), 0, ret, ret, float("nan")))
    out = [_eqw_summary(base_rows, "baseline")]
    for name, mask in masks.items():
        rows = []
        for y in sorted(sub["year"].astype(int).unique()):
            w = sub[sub["year"].astype(int) == y]
            if len(w) < 8:
                continue
            passed = w[mask.loc[w.index].fillna(False)]
            blocked = w[~mask.loc[w.index].fillna(False)]
            if len(passed) < 8:
                continue
            base_ret = float(w["fwd"].mean() * 100.0)
            pass_ret = float(passed["fwd"].mean() * 100.0)
            blk_ret = float(blocked["fwd"].mean() * 100.0) if len(blocked) else float("nan")
            rows.append((int(y), len(passed), len(blocked), base_ret, pass_ret, blk_ret))
        out.append(_eqw_summary(rows, name))
    return out


def main() -> None:
    scan = pd.read_csv(
        ROOT / "data" / "whole_market_scan.csv.gz",
        usecols=["Ticker", "Company", "Sector", "Industry", "Status", "Altman Z",
                 "Interest Cov", "Debt / Equity", "Current Ratio", "Risk: Debt Danger",
                 "FCF/EV %"],
        low_memory=False,
    )
    sectors = pd.read_csv(ROOT / "data" / "sectors.csv")
    sp6cur = pd.read_csv(ROOT / "data" / "sp600_membership.csv")
    sp6pit = pd.read_csv(ROOT / "data" / "sp600_membership_pit.csv")
    by_cik = _load_hf_eq()
    if by_cik is None:
        print("WARNING: cache/hf_slim.parquet not found; equity/assets unavailable")

    print("=== PERIOD AND FROZEN BASELINE ===")
    for u, path in PANELS.items():
        d = ms.load(path)
        print(f"{u}: rows {len(d)}, tickers {d['ticker'].nunique()}, "
              f"years {int(d['year'].min())}-{int(d['year'].max())}")
    print("Frozen mix: " + ", ".join(f"{n} {w}" for n, w, _ in cb.FROZEN))

    all_results: dict[str, dict] = {}
    for universe, path in PANELS.items():
        raw = pd.read_csv(path)
        fin_info = _load_classification(
            set(raw["ticker"].astype(str)), scan, sectors, sp6cur, sp6pit
        )
        fin = fin_info["fin"]
        d = ms.load(path)
        eq, eq_info = _compute_eq_assets(raw, fin, _read_members(universe), by_cik)
        tested_val, mism_val = _validate_eq(
            raw, fin, _read_members(universe), eq, by_cik
        )
        frozen = cb.score(d, cb.FROZEN, rank_by_year=True)
        masks, d2 = _gate_masks(d, fin, eq)
        is_fin = d2["_is_fin"]

        base = bp.run_condition(d, frozen, None)
        base_row = _row_stats(base, d2, None, is_fin, "Frozen mix baseline")
        gate_rows = [base_row]
        for name, mask in masks.items():
            res = bp.run_condition(d, frozen, mask)
            gate_rows.append(_row_stats(res, d2, mask, is_fin, name))
        all_results[universe] = {
            "fin_info": fin_info,
            "eq_info": eq_info,
            "validation": (tested_val, mism_val),
            "base": base,
            "gate_rows": gate_rows,
            "masks": masks,
            "d": d2,
            "frozen": frozen,
            "is_fin": is_fin,
        }

        print(f"\n=== {universe.upper()} FINANCIAL COVERAGE ===")
        print(
            f"panel rows {len(d)}, tickers {d['ticker'].nunique()}, "
            f"financial tickers {len(fin)} "
            f"(banks {len(fin_info['banks'])}, insurers {len(fin_info['insurers'])}, "
            f"other financial {len(fin_info['other'])})"
        )
        print("source counts:", {k: len(v) for k, v in fin_info["sources"].items()})
        print(
            "financial rows after load:", int(is_fin.sum()),
            "with industry label:", int(sum(1 for x in fin if x in fin_info["industry"])),
        )
        if universe == "large":
            print("financial tickers:", ", ".join(sorted(fin)))
            print("banks:", ", ".join(sorted(fin_info["banks"])))
            print("insurers:", ", ".join(sorted(fin_info["insurers"])))
        print(
            "equity/assets rows:", eq_info["rows"],
            "CIK map active/fallback/unmapped:",
            eq_info["active"], eq_info["fallback"], eq_info["unmapped"],
            "from HF/companyfacts/missing:",
            eq_info["from_hf"], eq_info["from_companyfacts"], eq_info["missing"],
            "validated sample/mismatches:", tested_val, mism_val,
        )

        print(f"\n=== {universe.upper()} GLOBAL GATES (financial names only affected) ===")
        print("| condition | yrs | avgElig | avgHold | mean | meanAll | comp | hit% | "
              "worst (year) | down | 1st/2nd | p | gate pass% | fin pass% | fin blocked |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in gate_rows:
            print(_fmt_row(r))
        base_held = _baseline_holdings(d2, frozen)
        print(f"\n=== {universe.upper()} BLOCK BREAKDOWN ===")
        print("| gate | actualSignal | missingData | frozenEligibleBlocked | "
              "baselineHoldingsBlocked | banks | insurers | other |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|")
        for name, mask in masks.items():
            b = _block_breakdown(d2, mask, frozen, fin_info, name, base_held)
            print(f"| {name} | {b['actual']} | {b['missing']} | {b['frozen_eligible_blocked']} | "
                  f"{b['baseline_holdings_blocked']} | {b['banks']} | {b['insurers']} | {b['other']} |")
        print(f"\n=== {universe.upper()} FINANCIAL EQUAL-WEIGHT DIAGNOSTIC ===")
        print("| gate | years | avgPassN | avgBlockedN | baseRet | passRet | "
              "meanSpread | hit% | worstSpread | blockedRet |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in _fin_equal_weight(d2, masks):
            print(f"| {r['gate']} | {r['years']} | {r['avg_pass']:.1f} | {r['avg_blocked']:.1f} | "
                  f"{r['base']:+.2f} | {r['pass']:+.2f} | {r['spread']:+.2f} | "
                  f"{r['hit']:.1f} | {r['worst']:+.2f} | {r['blocked_ret']:+.2f} |")

        # Yearly counts for the primary bank-run proxy gate.
        res_bank = bp.run_condition(d2, frozen, masks["bankrun"])
        yearly = _yearly_rows(d2, frozen, masks["bankrun"], res_bank, is_fin)
        print(f"\n=== {universe.upper()} YEARLY COUNTS: BANK-RUN PROXY ===")
        print("| year | baseElig | gateElig | finAll | finBlocked | baseFinHold | "
              "gateHold | gateFinHold | net | spread |")
        print("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for r in yearly:
            print(
                f"| {r['year']} | {r['base_elig']} | {r['gate_elig']} | {r['fin_all']} | "
                f"{r['fin_blocked']} | {r['base_fin_hold']} | {r['gate_hold']} | "
                f"{r['gate_fin_hold']} | {r['net']:+.2f} | {r['spread']:+.2f} |"
            )

        # Yearly block counts for equity/assets < 7% (financial rows only).
        print(f"\n=== {universe.upper()} YEARLY BLOCKS: EQUITY/ASSETS < 7% OR MISSING ===")
        eq_by_year = []
        for y in sorted(d2["year"].astype(int).unique()):
            w = d2[(d2["year"].astype(int) == y) & d2["_is_fin"]]
            passed = masks["eq_a_7"].loc[w.index].fillna(False)
            eq_by_year.append((y, len(w), int((~passed).sum()),
                               int(passed.sum())))
        print("| year | finRows | blocked | passed |")
        print("|---:|---:|---:|---:|")
        for y, n, b, p in eq_by_year:
            print(f"| {y} | {n} | {b} | {p} |")

        # Financial-only baskets: rank the frozen mix inside financial names.
        d_fin = d2[d2["_is_fin"]].copy()
        frozen_fin = cb.score(d_fin, cb.FROZEN, rank_by_year=True)
        print(f"\n=== {universe.upper()} FINANCIAL-ONLY BASKETS ===")
        if d_fin.empty:
            print("no financial rows")
        else:
            print(
                f"financial rows {len(d_fin)}, tickers {d_fin['ticker'].nunique()}, "
                f"years {int(d_fin['year'].min())}-{int(d_fin['year'].max())}"
            )
            base_fin = bp.run_condition(d_fin, frozen_fin, None)
            s = base_fin.get("summary") or {}
            print(
                "baseline: testable years", s.get("years", 0),
                "eligible min/max", s.get("eligible_min", 0), s.get("eligible_max", 0),
                "skipped", s.get("skipped", 0),
                "mean spread", s.get("mean_spread", float("nan")),
            )
            if s.get("skipped_years"):
                print("skipped years:", s["skipped_years"])
            for name, mask in masks.items():
                res = bp.run_condition(d_fin, frozen_fin, mask.loc[d_fin.index])
                s = res.get("summary") or {}
                print(
                    f"{name}: testable years {s.get('years', 0)}, "
                    f"eligible min/max {s.get('eligible_min', 0)}-{s.get('eligible_max', 0)}, "
                    f"avg holdings {s.get('avg_holdings', float('nan'))}, "
                    f"mean spread {s.get('mean_spread', float('nan'))}, "
                    f"p {s.get('p', float('nan'))}"
                )

    # Current snapshot: financial names in the 24 IN BUY ZONE rows.
    print("\n=== CURRENT 24 IN BUY ZONE: FINANCIAL NAMES ===")
    buy = scan[scan["Status"].astype(str).eq("IN BUY ZONE")].copy()
    fin_buy = buy[
        buy["Sector"].astype(str).str.contains("Fin", case=False, na=False)
        | buy["Industry"].astype(str).str.contains(
            "Bank|Insurance|Reinsurance|Financial|Capital Markets|Asset Management|Credit",
            case=False, na=False,
        )
    ]
    cols = [c for c in ["Ticker", "Company", "Sector", "Industry", "Altman Z",
                        "Interest Cov", "Debt / Equity", "Current Ratio",
                        "Risk: Debt Danger", "FCF/EV %"] if c in fin_buy.columns]
    print(f"IN BUY ZONE rows: {len(buy)}; financial rows: {len(fin_buy)}")
    print(fin_buy[cols].to_string(index=False))


if __name__ == "__main__":
    main()
