#!/usr/bin/env python3
"""Research-only panel check for buy-zone refinement.

This script does not change any frozen signal, weight, score, rank, buy-zone
test, report or panel. It reads the saved panels and compares a small,
pre-specified set of conditions with yearly cross-sectional ranks.

Run:
    .venv/bin/python scratch/buyzone_panel.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import custom_backtest as cb  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}
FRAC = 0.20
COST_BPS = 10.0
MIN_HOLDINGS = 8
HALF = 2017

QUALITY = [
    ("gross profit/assets", 1.0, True),
    ("accruals", 1.0, False),
    ("Ohlson O", 1.0, False),
    ("Piotroski", 1.0, True),
    ("ROIC", 1.0, True),
]
VALUE = [
    ("book/market", 1.0, True),
    ("earnings yield", 1.0, True),
    ("free cash flow/assets", 1.0, True),
    ("shareholder yield", 1.0, True),
]
MOMENTUM_RISK = [
    ("momentum 12-1", 1.0, True),
    ("near 52w high", 1.0, True),
    ("low volatility", 1.0, False),
    ("MAX lottery", 1.0, False),
]


def _growth(values: list[float]) -> float:
    if not values:
        return float("nan")
    return float(np.prod([1.0 + v for v in values]) ** (1.0 / len(values)) - 1.0)


def _composite(parts: list[pd.Series]) -> pd.Series:
    table = pd.concat(parts, axis=1)
    return table.mean(axis=1).where(table.notna().all(axis=1))


def _year_median_gate(score: pd.Series, years: pd.Series) -> pd.Series:
    med = score.groupby(years).transform("median")
    return score.notna() & med.notna() & score.ge(med)


def _year_quantile_gate(score: pd.Series, years: pd.Series, q: float) -> pd.Series:
    cut = score.groupby(years).transform(lambda s: s.quantile(q))
    return score.notna() & cut.notna() & score.ge(cut)


def run_condition(d: pd.DataFrame, score: pd.Series, mask: pd.Series | None = None,
                  frac: float = FRAC, cost_bps: float = COST_BPS,
                  min_holdings: int = MIN_HOLDINGS) -> dict:
    """Top-quintile basket with yearly ranks, all-member benchmark, costs."""
    tmp = d.copy()
    tmp["_s"] = pd.to_numeric(score, errors="coerce")
    tmp["_mask"] = True if mask is None else mask.fillna(False).astype(bool)
    rows = []
    skipped = 0
    skipped_years = []
    eligible_counts = []
    prev: set[str] = set()
    floor = max(2, int(min_holdings))
    for year in sorted(tmp["year"].unique()):
        year_all = tmp[(tmp["year"] == year) & tmp["fwd"].notna()]
        if year_all.empty:
            skipped += 1
            skipped_years.append({"year": int(year), "eligible": 0, "reason": "no forward returns"})
            eligible_counts.append(0)
            continue
        all_member = float(year_all["fwd"].mean())
        all_member_med = float(year_all["fwd"].median())
        g = year_all[year_all["_s"].notna() & year_all["_mask"]]
        eligible_counts.append(int(len(g)))
        if len(g) < floor:
            skipped += 1
            skipped_years.append({"year": int(year), "eligible": int(len(g)), "reason": "eligible < 8"})
            continue
        k = max(2, int(len(g) * frac))
        if k < floor:
            skipped += 1
            skipped_years.append({"year": int(year), "eligible": int(len(g)), "top_n": int(k), "reason": "top quintile < 8"})
            continue
        # Same benchmark as tools/custom_backtest.py: the average eligible name
        # in that year, i.e. the names that have the score and pass the gate.
        member = float(g["fwd"].mean())
        member_med = float(g["fwd"].median())
        pick = g.nlargest(k, "_s")
        held = set(pick["ticker"].astype(str))
        turnover = 1.0 if not prev else 1.0 - len(held & prev) / max(len(held), 1)
        prev = held
        basket = float(pick["fwd"].mean())
        basket_med = float(pick["fwd"].median())
        cost = turnover * 2.0 * cost_bps / 10000.0
        net = basket - cost
        rows.append({
            "year": int(year),
            "basket_pct": basket * 100.0,
            "basket_median_pct": basket_med * 100.0,
            "cost_pts": cost * 100.0,
            "net_pct": net * 100.0,
            "member_pct": member * 100.0,
            "member_median_pct": member_med * 100.0,
            "all_member_pct": all_member * 100.0,
            "all_member_median_pct": all_member_med * 100.0,
            "spread_pts": (net - member) * 100.0,
            "spread_all_pts": (net - all_member) * 100.0,
            "median_spread_pts": (basket_med - cost - member_med) * 100.0,
            "median_spread_all_pts": (basket_med - cost - all_member_med) * 100.0,
            "holdings": int(len(pick)),
            "eligible_n": int(len(g)),
            "turnover_pct": turnover * 100.0,
            "beaten": bool(net > member),
            "beaten_all": bool(net > all_member),
            "member_negative": bool(member < 0),
            "all_member_negative": bool(all_member < 0),
        })
    if not rows:
        return {"rows": [], "summary": {
            "years": 0, "skipped": skipped,
            "eligible_min": int(min(eligible_counts)) if eligible_counts else 0,
            "eligible_max": int(max(eligible_counts)) if eligible_counts else 0,
            "skipped_years": skipped_years,
        }, "fill_pct": round(float(pd.to_numeric(score, errors="coerce").notna().mean() * 100.0), 1),
            "gate_pass_pct": 100.0 if mask is None else round(float(mask.fillna(False).astype(bool).mean() * 100.0), 1)}
    base = cb.summarise(rows, skipped) or {}
    spreads = np.array([r["spread_pts"] for r in rows], dtype=float)
    spreads_all = np.array([r["spread_all_pts"] for r in rows], dtype=float)
    net = np.array([r["net_pct"] for r in rows], dtype=float)
    member = np.array([r["member_pct"] for r in rows], dtype=float)
    all_member = np.array([r["all_member_pct"] for r in rows], dtype=float)
    down = member < 0
    down_all = all_member < 0
    down_capture = (float(net[down].mean() / member[down].mean())
                    if down.any() and member[down].mean() != 0 else float("nan"))
    down_capture_all = (float(net[down_all].mean() / all_member[down_all].mean())
                        if down_all.any() and all_member[down_all].mean() != 0 else float("nan"))
    first = [r for r in rows if r["year"] <= HALF]
    second = [r for r in rows if r["year"] > HALF]
    first_spread = ((_growth([r["net_pct"] / 100.0 for r in first])
                     - _growth([r["member_pct"] / 100.0 for r in first])) * 100.0
                    if first else float("nan"))
    second_spread = ((_growth([r["net_pct"] / 100.0 for r in second])
                      - _growth([r["member_pct"] / 100.0 for r in second])) * 100.0
                     if second else float("nan"))
    summary = {
        **base,
        "years": len(rows),
        "skipped": skipped,
        "mean_spread": round(float(spreads.mean()), 2),
        "median_spread": round(float(np.median(spreads)), 2),
        "mean_spread_all": round(float(spreads_all.mean()), 2),
        "median_spread_all": round(float(np.median(spreads_all)), 2),
        "compounded_spread": round(float(base.get("compounded_spread", float("nan"))), 2),
        "beat": int(sum(r["beaten"] for r in rows)),
        "hit_rate": round(100.0 * sum(r["beaten"] for r in rows) / len(rows), 1),
        "beat_all": int(sum(r["beaten_all"] for r in rows)),
        "hit_rate_all": round(100.0 * sum(r["beaten_all"] for r in rows) / len(rows), 1),
        "turnover": round(float(np.mean([r["turnover_pct"] for r in rows])), 1),
        "avg_holdings": round(float(np.mean([r["holdings"] for r in rows])), 1),
        "avg_eligible_n": round(float(np.mean([r["eligible_n"] for r in rows])), 1),
        "eligible_min": int(min(eligible_counts)) if eligible_counts else 0,
        "eligible_max": int(max(eligible_counts)) if eligible_counts else 0,
        "skipped_years": skipped_years,
        "worst_year": int(rows[int(np.argmin(net))]["year"]),
        "worst_year_net": round(float(net.min()), 2),
        "worst_year_spread": round(float(spreads.min()), 2),
        "worst_year_spread_all": round(float(spreads_all.min()), 2),
        "negative_years": int((net < 0).sum()),
        "down_years": int(down.sum()),
        "down_years_all": int(down_all.sum()),
        "down_capture": round(down_capture, 2) if np.isfinite(down_capture) else float("nan"),
        "down_capture_all": round(down_capture_all, 2) if np.isfinite(down_capture_all) else float("nan"),
        "down_spread": round(float(spreads[down].mean()), 2) if down.any() else float("nan"),
        "down_spread_all": round(float(spreads_all[down_all].mean()), 2) if down_all.any() else float("nan"),
        "first_half": round(float(first_spread), 2) if np.isfinite(first_spread) else float("nan"),
        "second_half": round(float(second_spread), 2) if np.isfinite(second_spread) else float("nan"),
        "basket_median_spread": round(float(np.mean([r["median_spread_pts"] for r in rows])), 2),
        "basket_median_spread_all": round(float(np.mean([r["median_spread_all_pts"] for r in rows])), 2),
        "t": base.get("t", float("nan")),
        "p": base.get("p", float("nan")),
        "p_t": base.get("p_t", float("nan")),
    }
    return {
        "rows": rows,
        "summary": summary,
        "fill_pct": round(float(pd.to_numeric(score, errors="coerce").notna().mean() * 100.0), 1),
        "gate_pass_pct": 100.0 if mask is None else round(float(mask.fillna(False).astype(bool).mean() * 100.0), 1),
    }


def build_conditions(d: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series | None, str]]:
    frozen = cb.score(d, cb.FROZEN, rank_by_year=True)
    q = cb.score(d, QUALITY, rank_by_year=True)
    v = cb.score(d, VALUE, rank_by_year=True)
    m = cb.score(d, MOMENTUM_RISK, rank_by_year=True)
    qv = _composite([q, v])
    qvm = _composite([q, v, m])
    q_gate = _year_median_gate(q, d["year"])
    v_gate = _year_median_gate(v, d["year"])
    m_gate = _year_median_gate(m, d["year"])
    m_not_bottom = _year_quantile_gate(m, d["year"], 0.20)
    return {
        "Frozen mix baseline": (frozen, None, "bm + gpa + accruals + ohlson, equal weight"),
        "Quality composite": (q, None, "gpa + accruals + ohlson + fscore + roic, equal weight"),
        "Value composite": (v, None, "bm + ey + fcf_a + sy, equal weight"),
        "Momentum/risk composite": (m, None, "mom12_1 + prox + low vol + low max_ret, equal weight"),
        "Quality + value": (qv, None, "quality and value composites, equal weight"),
        "Quality + value + momentum/risk": (qvm, None, "three composites, equal weight"),
        "Frozen + quality above median": (frozen, q_gate, "frozen score top quintile among quality >= yearly median"),
        "Frozen + value above median": (frozen, v_gate, "frozen score top quintile among value >= yearly median"),
        "Frozen + momentum/risk above median": (frozen, m_gate, "frozen score top quintile among momentum/risk >= yearly median"),
        "Frozen + quality + momentum/risk above median": (frozen, q_gate & m_gate, "both gates"),
        "Frozen + all three above median": (frozen, q_gate & v_gate & m_gate, "all three gates"),
        "Frozen + exclude bottom 20% momentum/risk": (frozen, m_not_bottom, "drop bottom fifth of momentum/risk"),
    }


def main() -> None:
    all_out = {}
    ms = cb.method_search()
    for universe, path in PANELS.items():
        # Use the same cleaning as the saved research: drop extreme value
        # outliers and clip the stated bands. This keeps the baseline comparable
        # with reports/decisions.md.
        d = ms.load(path)
        conditions = build_conditions(d)
        out = {}
        for name, (score, mask, desc) in conditions.items():
            res = run_condition(d, score, mask)
            out[name] = {"desc": desc, **res}
        all_out[universe] = {
            "rows": len(d),
            "names": int(d["ticker"].nunique()),
            "years": f"{int(d['year'].min())}-{int(d['year'].max())}",
            "conditions": out,
        }
    # Print a compact table for the report.
    for universe, meta in all_out.items():
        print(f"\n=== {universe}: {meta['rows']} rows, {meta['names']} names, {meta['years']} ===")
        print(f"{'condition':46s} {'yrs':>3s} {'fill':>5s} {'gate':>5s} {'avgN':>5s} {'hold':>4s} "
              f"{'mean':>6s} {'meanAll':>7s} {'comp':>6s} {'hit':>5s} {'hitAll':>6s} {'worst':>6s} {'down':>5s} {'1st':>6s} {'2nd':>6s} {'p':>5s}")
        for name, res in meta["conditions"].items():
            s = res["summary"]
            if not s or s.get("years", 0) == 0:
                print(f"{name:46s} no testable years; eligible {s.get('eligible_min', 0)}-{s.get('eligible_max', 0)}; skipped {s.get('skipped', 0)}")
                continue
            print(f"{name:46s} {s['years']:3d} {res['fill_pct']:5.1f} {res['gate_pass_pct']:5.1f} "
                  f"{s['avg_eligible_n']:5.1f} {s['avg_holdings']:4.1f} {s['mean_spread']:6.2f} "
                  f"{s['mean_spread_all']:7.2f} {s['compounded_spread']:6.2f} {s['hit_rate']:5.1f} "
                  f"{s['hit_rate_all']:6.1f} {s['worst_year_net']:6.1f} {s['down_capture']:5.2f} "
                  f"{s['first_half']:6.2f} {s['second_half']:6.2f} {s['p']:5.3f}")
    # Save machine-readable results for the report.
    out_path = ROOT / "scratch" / "buyzone_panel_results.json"
    import json
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(all_out, fh, indent=2, default=str)
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
