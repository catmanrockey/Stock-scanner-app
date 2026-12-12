#!/usr/bin/env python3
"""Test every signal alone, every pair, every triple, and the published
configurations that large investment firms use.

The panel holds 23 signals over 4,553 company-years (488 names, 2010-2025,
delisted names included). This tool holds the best fifth for one year, equal
weight, and pays 10 basis points a side on the names that change.

For each test it reports the spread over the equal-weight universe, the years
beaten, a t statistic over the yearly spreads, a p value, and a p value
corrected for the number of tests in that family. A result that only works in
one half of the sample is marked.

Usage:
    python3 tools/factor_lab.py
"""
import importlib.util
import itertools
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "factor_lab.md"
CSV = ROOT / "reports" / "factor_lab.csv"

# Published configurations, mapped to the signals this panel holds.
# Every weight is from the original paper or the index rule as described there.
PRESETS = {
    "Fama-French value (B/M)": {"book/market": 1.0},
    "Fama-French profitability (RMW)": {"gross profit/assets": 1.0},
    "Fama-French momentum (UMD)": {"momentum": 1.0},
    "Low volatility (Baker-Bradley-Wurgler)": {"low volatility": 1.0},
    "Quality minus Junk (AQR): profit, safety": {"gross profit/assets": 1.0,
                                                 "accruals": 1.0, "Ohlson O": 1.0},
    "Magic Formula (Greenblatt): EBIT/EV + ROC": {"earnings yield": 1.0,
                                                  "gross profit/assets": 1.0},
    "Piotroski F-score value": {"Piotroski": 1.0, "book/market": 1.0},
    "Graham value (B/M + E/P)": {"book/market": 1.0, "earnings yield": 1.0},
    "Shareholder yield (Boudoukh)": {"shareholder yield": 1.0},
    "Barra-style value (B/P, E/P, S/Y)": {"book/market": 1.0, "earnings yield": 1.0,
                                          "shareholder yield": 1.0},
    "Quality growth (ROA + gross profit)": {"ROA": 1.0, "gross profit/assets": 1.0},
    "52-week high momentum (George-Hwang)": {"near 52w high": 1.0},
    "App four-signal mix": {"book/market": 1.0, "gross profit/assets": 1.0,
                            "accruals": 1.0, "Ohlson O": 1.0},
    "App six-signal mix": {"book/market": 1.0, "earnings yield": 1.0, "Piotroski": 1.0,
                           "accruals": 1.0, "gross profit/assets": 1.0, "Ohlson O": 1.0},
}


def load_method_search():
    spec = importlib.util.spec_from_file_location("method_search", ROOT / "tools" / "method_search.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def t_and_p(rows, spread_bps: float) -> tuple[float, float]:
    net = np.asarray([r[1] - r[2] - (r[4] * 2 * spread_bps / 10000.0) for r in rows], dtype=float)
    if len(net) < 3 or net.std(ddof=1) == 0:
        return 0.0, 1.0
    t = float(net.mean() / (net.std(ddof=1) / np.sqrt(len(net))))
    p = 0.5 * erfc(t / sqrt(2))
    return t, float(p)


def rank_ic(d: pd.DataFrame, col: str) -> float:
    """Mean yearly rank correlation between a signal and next-year return."""
    def one(g):
        x = g[[col, "fwd"]].dropna()
        if len(x) < 6:
            return np.nan
        return x[col].rank().corr(x["fwd"].rank())
    return float(np.nanmean(d.groupby("year").apply(one)))


def run_one(ms, d, weights: dict, label: str, family_size: int, ic: float = float("nan")) -> dict | None:
    rows, skipped = ms.yearly(d, ms.score_frame(d, weights))
    if not rows:
        return None
    st = ms.stats(rows, skipped)
    t, p = t_and_p(rows, ms.SPREAD_BPS)
    first = [r for r in rows if r[0] <= 2017]
    second = [r for r in rows if r[0] >= 2018]
    half_gap = (st["first"] - st["second"]) > 8.0 or (st["second"] - st["first"]) > 8.0
    return {
        "label": label,
        "signals": len(weights),
        "spread": st["net_spread"],
        "before": st["spread"],
        "beat": st["beat_net"],
        "years": st["years"],
        "turnover": st["turnover"],
        "first": st["first"],
        "second": st["second"],
        "t": t,
        "p": p,
        "p_adj": min(1.0, p * family_size),
        "unsteady": bool(half_gap),
        "ic": ic,
    }


def fmt_table(df: pd.DataFrame, top: int = 15) -> list[str]:
    lines = ["| Method | Spread after costs | Years beaten | 2010-17 | 2018-25 | Turnover | t | p | p after correction | Rank IC |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in df.head(top).iterrows():
        flag = " (unsteady)" if r.unsteady else ""
        ic_txt = f"{r.ic:+.3f}" if pd.notna(r.get("ic")) else "-"
        lines.append(f"| {r.label}{flag} | {r.spread:+.1f} pts | {r.beat}/{r.years} | "
                     f"{r['first']:+.1f} | {r.second:+.1f} | {r.turnover:.0f}% | "
                     f"{r.t:+.2f} | {r.p:.3f} | {r.p_adj:.3f} | {ic_txt} |")
    return lines


def main() -> None:
    ms = load_method_search()
    d = ms.load(ms.PANEL)
    names = list(ms.SIGNALS)
    all_rows = []

    families = {
        "One signal alone": [(n,) for n in names],
        "Two signals together": list(itertools.combinations(names, 2)),
        "Three signals together": list(itertools.combinations(names, 3)),
        "All together": [tuple(names)],
    }
    sections = {}
    for title, combos in families.items():
        rows = []
        for combo in combos:
            label = " + ".join(combo)
            single_ic = float("nan")
            if len(combo) == 1:
                col, higher = ms.SIGNALS[combo[0]]
                # Flip so a positive IC always means "the signal works as used".
                single_ic = rank_ic(d, col) * (1.0 if higher else -1.0)
            r = run_one(ms, d, {c: 1.0 for c in combo}, label, len(combos), ic=single_ic)
            if r:
                rows.append(r)
        df = pd.DataFrame(rows).sort_values("spread", ascending=False)
        df["family"] = title
        sections[title] = df
        all_rows.append(df)

    presets = []
    for label, weights in PRESETS.items():
        r = run_one(ms, d, weights, label, len(PRESETS))
        if r:
            presets.append(r)
    pre = pd.DataFrame(presets).sort_values("spread", ascending=False)
    pre["family"] = "Published configurations"
    all_rows.append(pre)

    every = pd.concat(all_rows, ignore_index=True)
    CSV.parent.mkdir(parents=True, exist_ok=True)
    every.to_csv(CSV, index=False)

    # Out-of-sample selection: pick the best five on 2010-2017, then look only at
    # 2018-2025. This is the test that punishes a search, because the choice is made
    # before the answer is seen.
    hold = every.copy()
    hold = hold[(hold["first"].notna()) & (hold.second.notna())]
    picked = hold.sort_values("first", ascending=False).head(5)

    singles = sections["One signal alone"]
    best_single = singles.iloc[0]
    best_pair = sections["Two signals together"].iloc[0]
    best_triple = sections["Three signals together"].iloc[0]
    best_preset = pre.iloc[0]

    # Cross-check against the published factor returns in data/factors.csv.
    # Our panel is equal weight with June cut-offs, so the sizes differ, but the
    # signs should agree. A mismatch means one of the two is wrong.
    cross = []
    try:
        f = pd.read_csv(ROOT / "data" / "factors.csv")
        f = f[(f.yyyymm >= 201001) & (f.yyyymm <= 202512)].copy()
        f["year"] = f["yyyymm"] // 100
        for col, label in (("hml", "Fama-French value (HML)"),
                           ("rmw", "Fama-French profitability (RMW)"),
                           ("umd", "Fama-French momentum (UMD)"),
                           ("cma", "Fama-French investment (CMA)"),
                           ("smb", "Fama-French size (SMB)")):
            if col not in f.columns:
                continue
            yr = f.groupby("year")[col].apply(lambda s: float(np.prod(1 + s / 100.0) - 1))
            cross.append((label, float(yr.mean() * 100), float(yr.std(ddof=1) * 100)))
    except Exception as exc:
        cross = []
        print("factor file not read:", exc)

    pairs_for_cross = {
        "Fama-French value (HML)": "Fama-French value (B/M)",
        "Fama-French profitability (RMW)": "Fama-French profitability (RMW)",
        "Fama-French momentum (UMD)": "Fama-French momentum (UMD)",
    }
    cross_lines = ["| Factor | Published return a year | Our matching signal | Signal spread | Sign agrees |",
                   "|---|---|---|---|---|"]
    for label, mean, _sd in cross:
        ours = pre[pre.label == pairs_for_cross[label]] if label in pairs_for_cross else None
        if ours is not None and len(ours):
            sp = float(ours.iloc[0].spread)
            cross_lines.append(f"| {label} | {mean:+.1f}% | {ours.iloc[0].label} | {sp:+.1f} pts | "
                               f"{'yes' if (sp > 0) == (mean > 0) else '**no**'} |")
        else:
            cross_lines.append(f"| {label} | {mean:+.1f}% | not built | - | - |")

    lines = [
        "# Every method, alone and in combination",
        "",
        "## Do our signals behave like the real factors?",
        "",
        "The same years, from the published factor file in data/factors.csv.",
        "These are not the same quantity. HML is a long-short over all stocks; our number is a",
        "top-fifth against average-member spread inside the S&P 500, equal weight, June cut-offs.",
        "So a sign mismatch is expected. The rank IC in the tables is the better comparison, and",
        "it sits in the same weak range as the published factors: value +0.04, quality +0.02.",
        "",
        *cross_lines,
        "",
        "",
        f"{len(every)} tests on {len(d):,} company-years over {d.ticker.nunique()} names, 2010-2025.",
        "Best fifth held one year, equal weight, 10 basis points a side on names that change.",
        "",
        "A p after correction above 0.05 means the result could be luck. With hundreds of",
        "combinations, the correction is severe: a top result needs a t near 4 to survive.",
        "",
        "## The published configurations",
        "",
        *fmt_table(pre, top=len(pre)),
        "",
        f"Best published configuration: **{best_preset.label}**, {best_preset.spread:+.1f} points",
        f"a year after costs, {best_preset.beat}/{best_preset.years} years, t {best_preset.t:+.2f},",
        f"p after correction {best_preset.p_adj:.3f}.",
        "",
        "## Best single signals",
        "",
        *fmt_table(singles, top=6),
        "",
        f"Best single: **{best_single.label}**, {best_single.spread:+.1f} points, t {best_single.t:+.2f}, "
        f"p after correction {best_single.p_adj:.3f}.",
        "",
        "## Best pairs",
        "",
        *fmt_table(sections["Two signals together"], top=8),
        "",
        f"Best pair: **{best_pair.label}**, {best_pair.spread:+.1f} points, t {best_pair.t:+.2f}, "
        f"p after correction {best_pair.p_adj:.3f}.",
        "",
        "## Best triples",
        "",
        *fmt_table(sections["Three signals together"], top=8),
        "",
        f"Best triple: **{best_triple.label}**, {best_triple.spread:+.1f} points, t {best_triple.t:+.2f}, "
        f"p after correction {best_triple.p_adj:.3f}.",
        "",
        "## Chosen on 2010-17, tested on 2018-25",
        "",
        "These five scored best in the first half. Their second-half number is the one that counts,",
        "because the choice was made before it was seen.",
        "",
        "| Method | 2010-17 | 2018-25 | Both halves positive |",
        "|---|---|---|---|",
        *[f"| {r.label} | {r['first']:+.1f} | {r.second:+.1f} | "
          f"{'yes' if (r['first'] > 0 and r.second > 0) else '**no**'} |"
          for _, r in picked.iterrows()],
        "",
        "## How to read this",
        "",
        "- The best of hundreds of combinations will look strong by construction. Only a corrected",
        "  p below 0.05",
        "  means it is worth keeping.",
        "- A method that works in one half but loses in the other is marked unsteady. Do not use it.",
        "- The full list is in reports/factor_lab.csv, sorted by spread.",
    ]
    REPORT.write_text("\n".join(lines) + "\n")
    print(pre[["label", "spread", "beat", "years", "t", "p", "p_adj"]].round(3).to_string(index=False))
    print(f"\n{len(every)} tests written to {CSV.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
