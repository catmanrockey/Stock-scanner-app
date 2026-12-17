#!/usr/bin/env python3
"""Research-only survival / solvency / dilution / forensic gates on the saved panels.

This script does not change any frozen signal, weight, score, rank, buy-zone
test, report, panel or app file. It reads only the saved 2010-2025 panels and
compares pre-specified hard gates against the frozen four-signal mix baseline.

Run:
    .venv/bin/python scratch/buyzone_survival_panel.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "scratch"))

import custom_backtest as cb  # noqa: E402
import method_search as ms  # noqa: E402
import buyzone_panel as bp  # noqa: E402

PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}

FIELDS = (
    "altman",
    "accruals",
    "fcf_a",
    "ey",
    "roa",
    "shares_chg",
    "roic",
)


def _num(d: pd.DataFrame, col: str) -> pd.Series:
    return pd.to_numeric(d[col], errors="coerce")


def build_gates(d: pd.DataFrame) -> dict[str, tuple[pd.Series | None, str]]:
    """Return condition name -> (eligible mask or None for baseline, description).

    Primary gates require the gate field(s) to be present; missing risk evidence
    fails closed. Fixed threshold sensitivities and missing-allowed sensitivities
    are labelled explicitly.
    """
    altman = _num(d, "altman")
    accruals = _num(d, "accruals")
    fcf = _num(d, "fcf_a")
    ey = _num(d, "ey")
    roa = _num(d, "roa")
    shares = _num(d, "shares_chg")
    roic = _num(d, "roic")

    # Known failures (NaN comparisons are False).
    alt_fail = altman < 1.8
    acc_fail = accruals > 0.10
    burn_ey_fail = (fcf < 0) & (ey < 0)
    burn_roa_fail = (fcf < 0) & (roa < 0)
    share_fail = shares > 0.03
    roic_fail = roic <= 0

    # Primary fail-closed masks: all required fields must be present and not fail.
    alt_ok = altman.notna() & ~alt_fail
    acc_ok = accruals.notna() & ~acc_fail
    burn_ey_ok = fcf.notna() & ey.notna() & ~burn_ey_fail
    burn_roa_ok = fcf.notna() & roa.notna() & ~burn_roa_fail
    share_ok = shares.notna() & ~share_fail
    roic_ok = roic.notna() & ~roic_fail

    combined_strict = (
        alt_ok & acc_ok & burn_ey_ok & share_ok & roic_ok
    )

    # Missing-allowed sensitivities: a missing field does not block.
    alt_allow = ~alt_fail
    acc_allow = ~acc_fail
    burn_ey_allow = ~burn_ey_fail
    share_allow = ~share_fail
    roic_allow = ~roic_fail
    combined_allow = (
        alt_allow & acc_allow & burn_ey_allow & share_allow & roic_allow
    )

    # Fixed threshold sensitivities (all fail closed, same convention as primary).
    alt30_ok = altman.notna() & (altman >= 3.0)
    acc06_ok = accruals.notna() & (accruals <= 0.06)
    acc15_ok = accruals.notna() & (accruals <= 0.15)
    share02_ok = shares.notna() & (shares <= 0.02)

    return {
        "Frozen mix baseline": (None, "bm + gpa + accruals + ohlson, equal weight, top fifth"),
        "Altman Z < 1.8 block": (alt_ok, "primary, fail closed: require Altman Z >= 1.8"),
        "Sloan accruals > 0.10 block": (acc_ok, "primary, fail closed: require accruals <= 0.10"),
        "Cash burn + negative earnings": (burn_ey_ok, "primary, fail closed: block fcf_a < 0 and ey < 0"),
        "Cash burn + negative ROA (sensitivity)": (burn_roa_ok, "fixed sensitivity: block fcf_a < 0 and roa < 0"),
        "Dilution shares_chg > 3% block": (share_ok, "primary, fail closed: require shares_chg <= 0.03"),
        "Dilution shares_chg > 2% (sensitivity)": (share02_ok, "fixed sensitivity: require shares_chg <= 0.02"),
        "ROIC <= 0 block": (roic_ok, "primary, fail closed: require ROIC > 0"),
        "Combined survival gate (strict)": (
            combined_strict,
            "exclude if Altman<1.8 OR accruals>0.10 OR (fcf<0 & ey<0) OR shares_chg>0.03 OR ROIC<=0; missing fails closed",
        ),
        "Combined survival gate (missing allowed)": (
            combined_allow,
            "same combined exclusions, but missing gate fields pass (sensitivity)",
        ),
        "Altman Z < 3.0 block (sensitivity)": (alt30_ok, "fixed sensitivity: require Altman Z >= 3.0"),
        "Sloan accruals > 0.06 block (sensitivity)": (acc06_ok, "fixed sensitivity: require accruals <= 0.06"),
        "Sloan accruals > 0.15 block (sensitivity)": (acc15_ok, "fixed sensitivity: require accruals <= 0.15"),
        "Altman Z < 1.8 block (missing allowed)": (alt_allow, "missing-allowed methodology sensitivity"),
        "Sloan accruals > 0.10 block (missing allowed)": (acc_allow, "missing-allowed methodology sensitivity"),
        "Cash burn + negative earnings (missing allowed)": (burn_ey_allow, "missing-allowed methodology sensitivity"),
        "Dilution shares_chg > 3% (missing allowed)": (share_allow, "missing-allowed methodology sensitivity"),
        "ROIC <= 0 block (missing allowed)": (roic_allow, "missing-allowed methodology sensitivity"),
    }


def main() -> None:
    all_out: dict = {}
    for universe, path in PANELS.items():
        d = ms.load(path)
        score = cb.score(d, cb.FROZEN, rank_by_year=True)
        gates = build_gates(d)
        missing = {
            col: {
                "n": int(_num(d, col).notna().sum()),
                "missing_pct": round(float(_num(d, col).isna().mean() * 100.0), 1),
            }
            for col in FIELDS
        }
        out_conditions = {}
        for name, (mask, desc) in gates.items():
            res = bp.run_condition(d, score, mask)
            s = res["summary"]
            gate_pass_all = res["gate_pass_pct"]
            if mask is None:
                gate_pass_scored = 100.0
                eligible_scored_n = int(score.notna().sum())
            else:
                m = mask.fillna(False).astype(bool)
                gate_pass_scored = round(float((m & score.notna()).sum() / score.notna().sum() * 100.0), 1) if score.notna().any() else 0.0
                eligible_scored_n = int((m & score.notna()).sum())
            out_conditions[name] = {
                "desc": desc,
                "fill_pct": res["fill_pct"],
                "gate_pass_pct": gate_pass_all,
                "gate_pass_pct_of_scored": gate_pass_scored,
                "eligible_scored_n": eligible_scored_n,
                "summary": s,
                "rows": res["rows"],
            }
        meta = {
            "rows": len(d),
            "names": int(d["ticker"].nunique()),
            "years": f"{int(d['year'].min())}-{int(d['year'].max())}",
            "missing": missing,
            "conditions": out_conditions,
        }
        # The small panel starts in 2011. Most gates reduce the 2011 eligible pool
        # below the top-quintile 8-name floor, so they are tested on 14 years while
        # the full baseline has 15. Store the same 14-year baseline for comparison.
        if universe == "small":
            common = d[d["year"] >= 2012].copy()
            common_score = score[d["year"] >= 2012]
            common_res = bp.run_condition(common, common_score)
            meta["common_2012_2025_baseline"] = common_res["summary"]
        all_out[universe] = meta

    now = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
    print(f"Survival gate panel test, {now}")
    if "common_2012_2025_baseline" in all_out["small"]:
        print("small common 2012-2025 baseline:", all_out["small"]["common_2012_2025_baseline"])
    for universe, meta in all_out.items():
        print(f"\n=== {universe}: {meta['rows']} rows, {meta['names']} names, {meta['years']} ===")
        print("missing %:", {k: v["missing_pct"] for k, v in meta["missing"].items()})
        print(
            f"{'condition':48s} {'yrs':>3s} {'fill':>5s} {'gateAll':>7s} {'gateSc':>7s} "
            f"{'avgN':>6s} {'hold':>5s} {'mean':>6s} {'comp':>6s} {'hit':>5s} "
            f"{'worst':>6s} {'down':>5s} {'1st':>6s} {'2nd':>6s} {'p':>6s}"
        )
        for name, r in meta["conditions"].items():
            s = r["summary"]
            if not s or s.get("years", 0) == 0:
                print(f"{name:48s} no testable years; eligible {s.get('eligible_min', 0)}-{s.get('eligible_max', 0)}; skipped {s.get('skipped', 0)}")
                continue
            print(
                f"{name:48s} {s['years']:3d} {r['fill_pct']:5.1f} {r['gate_pass_pct']:7.1f} "
                f"{r['gate_pass_pct_of_scored']:7.1f} {s['avg_eligible_n']:6.1f} {s['avg_holdings']:5.1f} "
                f"{s['mean_spread']:6.2f} {s['compounded_spread']:6.2f} {s['hit_rate']:5.1f} "
                f"{s['worst_year_net']:6.1f} {s['down_capture']:5.2f} {s['first_half']:6.2f} "
                f"{s['second_half']:6.2f} {s['p']:6.3f}"
            )

    out_path = ROOT / "scratch" / "buyzone_survival_results.json"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(all_out, fh, indent=2, default=str)
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
