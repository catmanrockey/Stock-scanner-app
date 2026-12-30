#!/usr/bin/env python3
"""Test every signal alone, every pair, every triple, and the published
configurations that large investment firms use.

The panel holds 23 signals over several thousand company-years (2010-2025,
delisted names included). The exact count is printed in the report header. This tool holds the best fifth for one year, equal
weight, and pays 10 basis points a side on the names that change.

For each test it reports the spread over the equal-weight universe, the years
beaten, a t statistic over the yearly spreads, a p value, and a p value
corrected for the number of tests in that family. A result that only works in
one half of the sample is marked.

Usage:
    python3 tools/factor_lab.py
"""
import argparse
import importlib.util
import itertools
import sys
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from signals import FROZEN_MIX

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "factor_lab.md"

DECISIONS = ROOT / "reports" / "decisions.md"
FORCED = False


def freeze_guard(force: bool) -> bool:
    """True when a new search must stop.

    The search is frozen because none of the methods tried survived the
    correction for that many tries. The count belongs to method_search.trial_count()
    and changes when the search changes, so it is not typed here. Removing
    reports/decisions.md lifts the freeze.
    """
    if force or not DECISIONS.exists():
        return False
    print("STOP: the search is frozen. reports/decisions.md holds the frozen method and "
          "the conditions that lift the freeze.\n"
          "Run with --force only to re-check an existing result, not to hunt for a new one.")
    return True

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
    # The name used to say "growth", but there is no growth signal in it.
    "Quality (ROA + gross profit)": {"ROA": 1.0, "gross profit/assets": 1.0},
    "52-week high momentum (George-Hwang)": {"near 52w high": 1.0},
    # The frozen method, from the one shared table.
    "App four-signal mix": dict(FROZEN_MIX),
    "App six-signal mix": {"book/market": 1.0, "earnings yield": 1.0, "Piotroski": 1.0,
                           "accruals": 1.0, "gross profit/assets": 1.0, "Ohlson O": 1.0},
}

# Labels that borrow a published name but cannot hold its exact inputs. Each line
# is printed under the table, so the reader is never told a paper's number.
PRESET_NOTES = {
    "Fama-French profitability (RMW)": "gross profit / assets (Novy-Marx's gross profitability), "
                                         "not the Fama-French operating-profitability spread.",
    "Quality minus Junk (AQR): profit, safety": "gross profit/assets for profit, accruals for "
                                                 "quality and Ohlson O for safety; AQR also uses growth "
                                                 "and leverage.",
    "Magic Formula (Greenblatt): EBIT/EV + ROC": "earnings yield stands in for EBIT/EV, and gross "
                                                  "profit/assets for return on capital; neither is "
                                                  "the exact formula.",
    "Low volatility (Baker-Bradley-Wurgler)": "one year of daily returns; the paper ranks on five "
                                               "years of monthly returns.",
    "52-week high momentum (George-Hwang)": "price over the 52-week high at the cut-off, which is "
                                             "the paper's ratio.",
    "Barra-style value (B/P, E/P, S/Y)": "three equal-weighted value signals; a Barra model fits "
                                          "its own exposures.",
    "Quality (ROA + gross profit)": "profitability only: the row used to be called 'quality "
                                     "growth', but no growth signal is in it.",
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
    # Mean over the years that could be scored; a year with few rows is skipped
    # instead of turning the whole mean into NaN with a warning.
    vals = [v for v in d.groupby("year").apply(one).tolist() if v == v]
    return float(np.mean(vals)) if vals else float("nan")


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


def _check() -> int:
    """Hand-worked cases for the two statistics this file owns. No panel needed."""
    fails: list[str] = []

    def same(label: str, got, want, tol: float = 1e-9) -> None:
        ok = (got == want) if isinstance(want, bool) else (
            abs(float(got) - float(want)) <= tol if want == want else got != got)
        print(f"  {label:34s} got {got!r:>10} want {want!r:5} {'ok' if ok else 'WRONG'}")
        if not ok:
            fails.append(label)

    # Rank IC is Spearman: a signal equal to next year's return scores +1, and
    # the same signal negated scores -1. One year with 8 rows each.
    fwd = np.array([-0.2, -0.1, 0.0, 0.05, 0.1, 0.2, 0.3, 0.4])
    base = pd.DataFrame({"year": 2015, "fwd": fwd,
                         "up": fwd, "down": -fwd})
    same("IC of a perfect signal", round(rank_ic(base, "up"), 9), 1.0)
    same("IC of the same signal negated", round(rank_ic(base, "down"), 9), -1.0)
    same("IC needs six rows", rank_ic(base.head(5), "up") != rank_ic(base.head(5), "up"), True)
    # Two years, one perfect and one reversed, average to zero.
    two = pd.concat([base, base.assign(year=2016, up=-fwd, down=fwd)], ignore_index=True)
    same("IC averages the years", round(rank_ic(two, "up"), 9), 0.0)

    # t and p on five yearly spreads of 1,2,3,4,5 points over a flat universe:
    # mean 0.03, sample sd 0.01581..., t = 4.2426, one-sided normal p = 1.1e-5.
    rows = [(2010 + i, 0.03 + s / 100.0, 0.03, 10, 0.0) for i, s in enumerate((1, 2, 3, 4, 5))]
    t, p = t_and_p(rows, spread_bps=0.0)
    same("t of 1..5 point spreads", round(t, 4), 4.2426, 1e-4)
    same("p of that t is tiny", p < 1e-4, True)
    # Cost must enter: 10 bp a side on a full turnover costs 0.20 points a
    # year. The three gross spreads 0.01, 0.02, 0.03 have mean 0.02 and sample
    # standard deviation 0.01, so net of that charge their t falls from 3.4641
    # to 3.1177.
    cost_rows = [(2010 + i, 0.03 + 0.01 * (i + 1), 0.03, 10, 1.0) for i in range(3)]
    t_gross, _ = t_and_p(cost_rows, spread_bps=0.0)
    t_net, _ = t_and_p(cost_rows, spread_bps=10.0)
    same("t without cost", round(t_gross, 4), 3.4641, 1e-4)
    same("t after 20 bp round trip", round(t_net, 4), 3.1177, 1e-4)

    print("\nfactor_lab_check:", "PASS" if not fails else f"FAIL ({len(fails)})")
    return 0 if not fails else 1


def fmt_table(df: pd.DataFrame, top: int = 15, family_n: int | None = None,
              first_label: str = "2010-17", second_label: str = "2018-25") -> list[str]:
    # Name the family size beside the correction: the frozen mix is about 0.55
    # after 14 tests here and about 0.20 after the six-test short list, and a
    # reader who sees only "p after correction" cannot tell why they differ.
    adj = "p after correction" + (f" ({family_n} tests)" if family_n else "")
    # The two half columns are before costs while the first column is after
    # them: the halves exist to show whether a result holds in both periods, and
    # the after-cost number for the full run is beside them. The header says so,
    # because a reader took the halves as after-cost numbers.
    lines = [f"| Method | Spread after costs | Years beaten | {first_label} (gross) | {second_label} (gross) | "
             f"Turnover | t | "
             f"p (one side, normal) | {adj} | Rank IC |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in df.head(top).iterrows():
        flag = " (unsteady)" if r.unsteady else ""
        ic_txt = f"{r.ic:+.3f}" if pd.notna(r.get("ic")) else "-"
        lines.append(f"| {r.label}{flag} | {r.spread:+.1f} pts | {r.beat}/{r.years} | "
                     f"{r['first']:+.1f} | {r.second:+.1f} | {r.turnover:.0f}% | "
                     f"{r.t:+.2f} | {r.p:.3f} | {r.p_adj:.3f} | {ic_txt} |")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default="", help="use another panel file")
    ap.add_argument("--tag", default="", help="suffix for the report and csv")
    ap.add_argument("--force", action="store_true", help="run even though the search is frozen")
    ap.add_argument("--check", action="store_true", help="run the hand-worked cases and stop")
    args = ap.parse_args()
    if args.check:
        sys.exit(_check())
    global FORCED
    FORCED = bool(args.force)
    if freeze_guard(args.force):
        sys.exit(2)
    ms = load_method_search()
    panel = Path(args.panel) if args.panel else ms.PANEL
    d = ms.load(panel)
    report = REPORT.with_name(f"factor_lab_{args.tag}.md") if args.tag else REPORT
    csv_out = CSV.with_name(f"factor_lab_{args.tag}.csv") if args.tag else CSV
    low_name = panel.name.lower()
    panel_label = ("S&P 600" if "600" in low_name
                   else "S&P MidCap 400" if "mid" in low_name or "400" in low_name
                   else "S&P 500")
    y_lo, y_hi = int(d["year"].min()), int(d["year"].max())
    half1, half2 = f"{y_lo}-17", f"2018-{y_hi}"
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
    csv_out.parent.mkdir(parents=True, exist_ok=True)
    every.to_csv(csv_out, index=False)

    # Against the index fund. The spread above is against the average member, and the
    # average member is equal weight. The index fund is cap weight, so the two are not
    # the same question. This section answers the question a buyer asks: what would I
    # have earned, after costs, against the S&P 500 itself?
    index_lines = ["| Method | Top fifth, after costs | Average member | S&P 500 index | vs index |",
                   "|---|---|---|---|---|"]
    try:
        if args.tag:
            raise ValueError("the index comparison is only built for the S&P 500 panel")
        ff = pd.read_csv(ROOT / "data" / "factors.csv")
        ff = ff[(ff.yyyymm >= 201001) & (ff.yyyymm <= 202512)].copy()
        ff["year"] = ff["yyyymm"] // 100
        mkt = ff.groupby("year").apply(lambda g: float(np.prod(1 + (g.mkt_rf + g.rf) / 100) - 1))
        complete = ff.groupby("year").size()
        mkt = mkt[complete.reindex(mkt.index).fillna(0) == 12]
        mkt_geo = float(np.prod(1 + mkt.values) ** (1 / len(mkt)) - 1)
        member = d.groupby("year")["fwd"].mean().reindex(mkt.index)
        member_geo = float(np.prod(1 + member.values) ** (1 / len(member)) - 1)
        index_lines.append(f"| S&P 500 index fund | - | - | {mkt_geo * 100:.1f}% | - |")
        index_lines.append(f"| Average member, equal weight | - | {member_geo * 100:.1f}% | - | - |")
        label_to_weights = dict(PRESETS)
        # Two candidates that only exist in the lab: one holds in both halves, one
        # is the best of all tests that uses the new signals.
        label_to_weights["Piotroski + shareholder yield + low PEG"] = {
            "Piotroski": 1.0, "shareholder yield": 1.0, "low PEG": 1.0}
        label_to_weights["Earnings yield + low NOA + FCF/assets"] = {
            "earnings yield": 1.0, "low net operating assets": 1.0,
            "free cash flow/assets": 1.0}
        for label in ["App four-signal mix", "Piotroski + shareholder yield + low PEG",
                      "Earnings yield + low NOA + FCF/assets"]:
            w = label_to_weights.get(label)
            if not w:
                continue
            rows_l, _ = ms.yearly(d, ms.score_frame(d, w))
            net = pd.Series({r[0]: r[1] - r[4] * 2 * ms.SPREAD_BPS / 10000.0 for r in rows_l})
            avg = pd.Series({r[0]: r[2] for r in rows_l})
            common = net.index.intersection(mkt.index)
            if len(common) < 1:
                continue
            yrs = len(common)
            g_net = float(np.prod(1 + net.reindex(common).values) ** (1 / yrs) - 1)
            g_avg = float(np.prod(1 + avg.reindex(common).values) ** (1 / yrs) - 1)
            g_idx = float(np.prod(1 + mkt.reindex(common).values) ** (1 / yrs) - 1)
            index_lines.append(f"| {label} | {g_net * 100:.1f}% | {g_avg * 100:.1f}% | {g_idx * 100:.1f}% | "
                               f"{(g_net - g_idx) * 100:+.1f} pts |")
        # Count the delisted names and the missing price files; never type them.
        try:
            _mem = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
            _gone = {t.replace(".", "-").upper()
                     for t in _mem.loc[_mem["end_date"] != "9999-12-31", "ticker"]}
            # Only real daily price files count. Any csv in cache/ would also match
            # a one-month Nasdaq file, and then a name with no usable series would
            # be described as priced.
            _files = set()
            for _pre in ("daily_", "tiingo2_", "td_", "wiki_"):
                for _p in (ROOT / "cache").glob(_pre + "*.csv"):
                    _files.add(_p.stem[len(_pre):].replace(".", "-").upper())
            _missing = _gone - _files
            _surv = (f"{len(_missing)} of the {len(_gone)} delisted members in our list have no "
                     "daily price file")
        except Exception:
            _surv = "some delisted members have no price file"
        index_lines += ["",
                        "The gap over the index is measured in this sample. It is not the same as",
                        "the factor-adjusted alpha: reports/factor_check.md holds the current alpha",
                        "after market, size, value, profitability, investment and momentum are",
                        "controlled. Part of the gap is also survivorship:",
                        f"{_surv}, so their bad years are missing. Read the gap as an upper bound,",
                        "not a promise."]
    except Exception as exc:
        index_lines = [f"index comparison not built: {exc}"]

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
    # Quote the rank IC from this run, not a typed number that ages badly.
    _ic_sorted = singles.sort_values("ic", ascending=False)
    _ic_best = {"label": str(_ic_sorted.iloc[0].label), "ic": float(_ic_sorted.iloc[0].ic)}
    _bm = singles[singles.label == "book/market"]
    _ic_value = float(_bm.iloc[0].ic) if len(_bm) else float("nan")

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
        # No banner: --force is how this saved report is rebuilt, and the freeze
        # itself is recorded in reports/decisions.md. A banner on every rebuild
        # would read as if the rule had been lifted.
        "## Do our signals behave like the real factors?",
        "",
        "The same years, from the published factor file in data/factors.csv.",
        "These are not the same quantity. HML is a long-short over all stocks; our number is a",
        "top-fifth against average-member spread inside the "
        f"{panel_label}, equal weight, "
        "June cut-offs.",
        "So a sign mismatch is expected. The rank IC in the tables is the better comparison; the",
        f"largest single-signal rank IC here is {_ic_best['ic']:+.2f} ({_ic_best['label']}), and "
        f"book/market is {_ic_value:+.2f}.",
        "",
        *cross_lines,
        "",
        "",
        f"{len(every)} tests on {len(d):,} company-years over {d.ticker.nunique()} names, "
        f"{int(d.year.min())}-{int(d.year.max())} of {panel.name}.",
        "Best fifth held one year, equal weight, 10 basis points a side on names that change.",
        "",
        "A p after correction above 0.05 means the result could be luck. With hundreds of",
        "combinations, the correction is severe: a top result needs a t near 4 to survive.",
        "",
        "## The published configurations",
        "",
        *fmt_table(pre, top=len(pre), family_n=len(PRESETS),
                   first_label=half1, second_label=half2),
        "",
        "### What each published name is built from",
        "",
        "A few names come from a paper whose exact inputs this panel does not hold. The row",
        "still tests the idea, but it must not read as the paper's own number:",
        "",
        *[f"- {label}: {note}" for label, note in PRESET_NOTES.items()],
        "",
        f"Best published configuration: **{best_preset.label}**, {best_preset.spread:+.1f} points",
        f"a year after costs, {best_preset.beat}/{best_preset.years} years, t {best_preset.t:+.2f},",
        f"p after correction {best_preset.p_adj:.3f}.",
        "",
        "## Best single signals",
        "",
        *fmt_table(singles, top=6, family_n=len(families["One signal alone"]),
                   first_label=half1, second_label=half2),
        "",
        f"Best single: **{best_single.label}**, {best_single.spread:+.1f} points, t {best_single.t:+.2f}, "
        f"p after correction {best_single.p_adj:.3f}.",
        "",
        "## Best pairs",
        "",
        *fmt_table(sections["Two signals together"], top=8,
                   family_n=len(families["Two signals together"]),
                   first_label=half1, second_label=half2),
        "",
        f"Best pair: **{best_pair.label}**, {best_pair.spread:+.1f} points, t {best_pair.t:+.2f}, "
        f"p after correction {best_pair.p_adj:.3f}.",
        "",
        "## Best triples",
        "",
        *fmt_table(sections["Three signals together"], top=8,
                   family_n=len(families["Three signals together"]),
                   first_label=half1, second_label=half2),
        "",
        f"Best triple: **{best_triple.label}**, {best_triple.spread:+.1f} points, t {best_triple.t:+.2f}, "
        f"p after correction {best_triple.p_adj:.3f}.",
        "",
        "## Against the index fund itself",
        "",
        "Every other number here is against the average member, equal weight. A buyer asks a",
        f"different question: what would I have earned against the {panel_label} index fund?",
        "",
        *index_lines,
        "",
        f"## Chosen on {half1}, tested on {half2}",
        "",
        "These five scored best in the first half. Their second-half number is the one that counts,",
        "because the choice was made before it was seen.",
        "",
        f"| Method | {half1} (gross) | {half2} (gross) | Both halves positive |",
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
        f"- The full list is in reports/{csv_out.name}, grouped by family and sorted by spread",
        "  inside each family.",
    ]
    report.write_text("\n".join(lines) + "\n")
    print(pre[["label", "spread", "beat", "years", "t", "p", "p_adj"]].round(3).to_string(index=False))
    print(f"\n{len(every)} tests written to {csv_out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
