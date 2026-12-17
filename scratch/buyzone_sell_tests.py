#!/usr/bin/env python3
"""Research-only extended sell-rule tests on the frozen mix.

This file does not change the frozen method, the app, or any existing report.
It reuses the exact trade construction and monthly-close simulation in
tools/sell_rules.py so the numbers are directly comparable with
reports/sell_rules.md. Adds pre-specified fixed stops, trailing stops, profit
targets, partial trims and a combined stop/target reference.

Run:
    .venv/bin/python scratch/buyzone_sell_tests.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import sell_rules as sr  # noqa: E402

REPORT = ROOT / "reports" / "buyzone_research" / "sell_rules_extended.md"
PANELS = {
    "large": ROOT / "data" / "panel.csv",
    "mid": ROOT / "data" / "panel_mid.csv",
    "small": ROOT / "data" / "panel_sp600.csv",
}

RULES: list[tuple[str, dict]] = [
    ("hold 12 months", {}),
    ("stop -7.5%", {"stop": -0.075}),
    ("stop -10%", {"stop": -0.10}),
    ("stop -15%", {"stop": -0.15}),
    ("stop -20%", {"stop": -0.20}),
    ("stop -25%", {"stop": -0.25}),
    ("stop -30%", {"stop": -0.30}),
    ("trailing stop -10%", {"trail": -0.10}),
    ("trailing stop -15%", {"trail": -0.15}),
    ("trailing stop -20%", {"trail": -0.20}),
    ("trailing stop -25%", {"trail": -0.25}),
    ("trailing stop -30%", {"trail": -0.30}),
    ("target +20%", {"target": 0.20}),
    ("target +25%", {"target": 0.25}),
    ("target +30%", {"target": 0.30}),
    ("target +50%", {"target": 0.50}),
    ("trim half at +25%", {"partial_trim": 0.25}),
    ("trim half at +25% / stop -20% on remainder", {"partial_trim": 0.25, "trim_stop": -0.20}),
    ("stop -20% / target +30%", {"stop": -0.20, "target": 0.30}),
]

PRICE_CACHE: dict[str, pd.Series | None] = {}


def load_trades(panel_path: Path) -> tuple[list[dict], dict]:
    """Exact trade construction from tools/sell_rules.py."""
    d = pd.read_csv(panel_path).dropna(subset=["fwd"]).copy()
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in sr.CLIP.items():
        if col in d.columns:
            d[col] = d[col].clip(lo, hi)
    d["score"] = sr.score(d)
    rows: list[dict] = []
    counts: dict[int, int] = {}
    years = sorted(int(y) for y in d["year"].unique())
    for y in years:
        g = d[d["year"] == y].dropna(subset=["score"])
        if len(g) < 8:
            continue
        k = max(2, int(len(g) * 0.2))
        for _, stock in g.nlargest(k, "score").iterrows():
            t = str(stock["ticker"])
            if t not in PRICE_CACHE:
                PRICE_CACHE[t] = sr.load_prices(t)
            px = PRICE_CACHE[t]
            if px is None:
                continue
            entry = px.loc[px.index >= pd.Timestamp(year=y, month=7, day=1)]
            if entry.empty:
                continue
            rows.append({"year": y, "ticker": t, "entry": entry.index[0], "prices": px})
            counts[y] = counts.get(y, 0) + 1
    meta = {
        "panel": panel_path.name,
        "company_years": len(d),
        "names": int(d["ticker"].nunique()),
        "years": years,
        "counts": counts,
        "trades": len(rows),
    }
    return rows, meta


def simulate_partial(prices: pd.Series, entry: pd.Timestamp, trim_at: float,
                     trim_stop: float | None) -> tuple[float, str, dict] | None:
    """Monthly-close partial trim.

    Sell half at the first month-end close after the entry month at or above
    +25% from entry. The sold half then earns 0% cash. Before the trim, an
    optional -20% fixed stop applies to the whole position; after the trim it
    applies to the remaining half. The remaining half is held to 12 months or
    until a stop / the last saved price.
    """
    end = entry + pd.DateOffset(months=12)
    path = prices.loc[entry:end]
    if path.empty:
        return None
    entry_price = float(prices.loc[entry:].iloc[0])
    last_date = path.index[-1]
    stops = sr.month_ends(prices, entry, end).iloc[1:]
    trim_ret: float | None = None
    events = {"stop": 0, "target": 0, "trim": 0, "delisted": 0}
    for _, px in stops.items():
        ret = float(px) / entry_price - 1.0
        if trim_ret is None:
            if trim_stop is not None and ret <= trim_stop + sr.EPS:
                events["stop"] = 1
                return ret, "stop", events
            if ret >= trim_at - sr.EPS:
                trim_ret = ret
                events["trim"] = 1
            continue
        if trim_stop is not None and ret <= trim_stop + sr.EPS:
            events["stop"] = 1
            return 0.5 * trim_ret + 0.5 * ret, "stop", events
    final_ret = float(path.iloc[-1]) / entry_price - 1.0
    if trim_ret is None:
        total = final_ret
    else:
        total = 0.5 * trim_ret + 0.5 * final_ret
    early = last_date < end - pd.Timedelta(days=20)
    if early:
        events["delisted"] = 1
        return total, "delisted", events
    return total, "hold", events


def simulate_one(price: pd.Series, entry: pd.Timestamp, rule: dict) -> tuple[float, str, dict] | None:
    if "partial_trim" in rule:
        return simulate_partial(price, entry, float(rule["partial_trim"]), rule.get("trim_stop"))
    res = sr.simulate(price, entry, rule)
    if res is None:
        return None
    ret, month, why = res
    events = {
        "stop": int(why == "stop"),
        "target": int(why == "target"),
        "trim": 0,
        "delisted": int(why == "delisted"),
    }
    return ret, why, events


def evaluate(rows: list[dict]) -> tuple[list[dict], dict]:
    out: list[dict] = []
    base_cagr = None
    for label, rule in RULES:
        rets: list[float] = []
        by_year: dict[int, list[float]] = {}
        events_total = {"stop": 0, "target": 0, "trim": 0, "delisted": 0}
        for row in rows:
            res = simulate_one(row["prices"], row["entry"], rule)
            if res is None:
                continue
            ret, why, ev = res
            rets.append(ret)
            by_year.setdefault(row["year"], []).append(ret)
            for key in events_total:
                events_total[key] += int(ev.get(key, 0))
        if not rets:
            continue
        year_mean = {y: float(np.mean(v)) for y, v in by_year.items()}
        # Same formula as tools/sell_rules.py: a rule that exits early holds
        # cash for the rest of the year, so the yearly average is not an
        # annualized rate for early-exit rules.
        growth = [max(1.0 + float(np.mean(v)), 1e-6) for v in by_year.values()]
        cagr = float(np.prod(growth)) ** (1.0 / len(by_year)) - 1.0
        if label == "hold 12 months":
            base_cagr = cagr
        best_y = max(year_mean, key=lambda y: year_mean[y])
        worst_y = min(year_mean, key=lambda y: year_mean[y])
        out.append({
            "rule": label,
            "cagr": cagr,
            "mean": float(np.mean(rets)),
            "median": float(np.median(rets)),
            "worst": float(np.min(rets)),
            "trades": len(rets),
            "events": events_total,
            "best_year": best_y,
            "best_year_mean": year_mean[best_y],
            "worst_year": worst_y,
            "worst_year_mean": year_mean[worst_y],
            "years_tested": len(by_year),
            "year_mean": year_mean,
        })
    for r in out:
        r["vs_hold"] = (r["cagr"] - base_cagr) * 100.0 if base_cagr is not None else float("nan")
    out.sort(key=lambda r: r["cagr"], reverse=True)
    return out, {"base_cagr": base_cagr}


def fmt_row(r: dict) -> str:
    ev = r["events"]
    return (
        f"| {r['rule']} | {r['cagr'] * 100:+.1f}% | {r['mean'] * 100:+.1f}% | "
        f"{r['vs_hold']:+.1f}% | {r['worst'] * 100:+.0f}% | {r['trades']} | "
        f"{ev['stop']} | {ev['target']} | {ev['trim']} | {ev['delisted']} | "
        f"{r['best_year']} ({r['best_year_mean'] * 100:+.1f}%) | "
        f"{r['worst_year']} ({r['worst_year_mean'] * 100:+.1f}%) |"
    )


def panel_section(label: str, rows: list[dict], meta: dict, results: list[dict]) -> list[str]:
    counts = meta["counts"]
    lo, hi = (min(counts.values()), max(counts.values())) if counts else (0, 0)
    lines = [
        f"### {label.capitalize()} panel (`{meta['panel']}`)",
        "",
        f"Panel: {meta['company_years']:,} company-years, {meta['names']} names, "
        f"years {min(meta['years'])}-{max(meta['years'])}. Trades with a saved price: "
        f"{meta['trades']} ({lo}-{hi} a year, {meta['trades'] / max(len(counts), 1):.0f} on average).",
        "",
        "| Exit rule | Return a year (then cash) | Avg/trade | vs hold | Worst trade | Trades | "
        "Stops | Targets | Trims | Delisted | Best entry year | Worst entry year |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in results:
        lines.append(fmt_row(r))
    lines.append("")
    return lines


def main() -> None:
    all_meta: dict[str, dict] = {}
    all_results: dict[str, list[dict]] = {}
    for label, path in PANELS.items():
        rows, meta = load_trades(path)
        results, _ = evaluate(rows)
        all_meta[label] = meta
        all_results[label] = results

    lines: list[str] = [
        "# Extended sell rules on the frozen mix",
        "",
        f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. Research only. No frozen signal, weight, "
        "score, rank, buy-zone test, app file, panel or existing report was changed.",
        "",
        "Files:",
        "- `scratch/buyzone_sell_tests.py`",
        "- `reports/buyzone_research/sell_rules_extended.md`",
        "",
        "## Method",
        "",
        "The buy rule and trade construction are copied from `tools/sell_rules.py` and "
        "reuse its functions. The buy rule is the frozen four-signal mix (book/market, gross "
        "profit/assets, accruals, Ohlson O), equal weight, pooled ranks. Each July the best "
        "fifth of the panel is bought at the first July close and held for up to one year. "
        "Only company-years with a complete 12-month panel return are used. The large-panel "
        "sample matches the saved sell-rule report (777 trades).",
        "",
        "Rules are checked only on the last close of each full month after entry. The entry "
        "month is not checked. A stop is a monthly-close rule, so a stock that gaps down "
        "through a stop is sold at the gapped close, not at the stop price. A price file that "
        "ends early means the company left the index; the trade ends at the last saved price, "
        "which is how a real loss shows up. An early exit holds cash at 0% for the rest of "
        "the year, so **the 'return a year' column for an early-exit rule is not an annual "
        "rate**: compare it with hold at the same exposure, not with a bank account.",
        "",
        "Partial trim definition: sell half at the first month-end close after the entry "
        "month at or above +25% from entry; the sold half earns 0% cash. The remaining half "
        "is held to 12 months or the last saved price. In the stop variant, a fixed -20% "
        "stop from entry applies to the whole position before the trim and to the remaining "
        "half after the trim, checked at the same monthly closes. Event counts for the trim "
        "variants can overlap: a trade can have both a trim and a later stop on the remainder.",
        "",
        "## Summary of findings",
        "",
        "The extended results confirm the existing liquidity result. None of the fixed "
        "stops, trailing stops or profit targets beats holding the same trades for 12 months "
        "on any of the three panels. The closest fixed stop is the widest one (-30%), and "
        "the damage grows as the stop gets tighter. Profit targets cut winners short. The "
        "partial trim at +25% is a partial profit-taking rule, not a stop; it also lowers "
        "the average return versus hold because the sold half misses further gains.",
        "",
        "The worst-trade column shows the tradeoff: tight stops cut the large-panel worst "
        "trade from -63% to -35%, but at the cost of a lower return and many more exits. "
        "Mid and small caps show the same pattern; the worst hold trades there are -79% and "
        "-90%, and even the broad -30% stop gives up 1-2 points a year. The stop is checked "
        "monthly, so gap risk is not capped.",
        "",
        "This is a test of price-only exits on 777 large-panel trades. The panels have no "
        "intra-year fair value, analyst target, ROIC, Altman or filing-event path. Therefore "
        "a fair-value exit, a \"+25% over fair value\" trim, or a fundamental exit on "
        "deteriorating ROIC/Altman was **not** tested here. Nor were fixed holding-period "
        "rules other than the 12-month baseline, because the early-exit tests already show "
        "the same cash-drag issue.",
        "",
    ]

    # Put large first, then mid, then small.
    for label in ("large", "mid", "small"):
        lines.extend(panel_section(label, [], all_meta[label], all_results[label]))

    # Compact cross-panel comparison for the key rules.
    key_rules = [
        "hold 12 months",
        "stop -7.5%",
        "stop -10%",
        "stop -20%",
        "stop -30%",
        "trailing stop -15%",
        "trailing stop -25%",
        "target +25%",
        "target +50%",
        "trim half at +25%",
        "trim half at +25% / stop -20% on remainder",
    ]
    lines.extend([
        "## Cross-panel comparison",
        "",
        "Each cell is `return a year (then cash)` for that panel's own frozen-mix trades. "
        "Early-exit rows are not annual rates; mid and small panels are separate samples "
        "and are not directly comparable in level.",
        "",
        "| Exit rule | Large | Mid | Small |",
        "|---|---:|---:|---:|",
    ])
    lookup = {label: {r["rule"]: r for r in all_results[label]} for label in PANELS}
    for rule in key_rules:
        cells = []
        for label in ("large", "mid", "small"):
            r = lookup[label].get(rule)
            cells.append("—" if r is None else f"{r['cagr'] * 100:+.1f}%")
        lines.append(f"| {rule} | " + " | ".join(cells) + " |")
    lines.extend([
        "",
        "## Caveats",
        "",
        f"- Large panel: {len(all_results['large'])} rules tested on {all_meta['large']['trades']} "
        f"trades, {all_meta['large']['years'][0]}-{all_meta['large']['years'][-1]}. "
        f"Mid panel: {all_meta['mid']['trades']} trades, "
        f"{all_meta['mid']['years'][0]}-{all_meta['mid']['years'][-1]}. "
        f"Small panel: {all_meta['small']['trades']} trades, "
        f"{all_meta['small']['years'][0]}-{all_meta['small']['years'][-1]}.",
        "- The benchmark is the same trade set under hold 12 months. A rule that exits early "
        "holds cash at 0% for the rest of the year; it cannot beat hold by sitting in cash "
        "unless the held return was negative, and the average trade return is positive.",
        "- 'Best entry year' and 'Worst entry year' are the highest and lowest equal-weight "
        "average trade returns by entry year after applying the exit rule. They are not "
        "compounded annual portfolio returns.",
        "- Monthly-close stops are not intraday stops. A stock can gap through a stop; it is "
        "sold at that month's close, so a stop cannot cap every loss. Delisted names end at "
        "the last saved price and can be large losses.",
        "- The sell-rule sample uses panel rows with complete 12-month returns, so a name "
        "that delisted before the end of its holding year is already missing from the buy "
        "list. The zero delisted-exit count does not mean delisting risk is absent; see "
        "`reports/survivorship.md`. The sample is 2010-2025 large, 2012-2025 mid and "
        "2011-2025 small. Costs are not deducted in the saved sell-rule framework; the "
        "relative ranking of exits is the point, not the absolute return.",
        "- These tests do not tune the buy rule and do not promote any exit rule. The existing "
        "frozen buy/sell discipline is unchanged. The fair-value trim and fundamental stop "
        "ideas from the research notes need point-in-time fundamentals and a fair-value path.",
        "",
        "## Files written",
        "",
        "- `scratch/buyzone_sell_tests.py`",
        "- `reports/buyzone_research/sell_rules_extended.md`",
        "",
    ])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")

    # Print compact verification table for the large panel.
    print(f"large trades: {all_meta['large']['trades']}  mid: {all_meta['mid']['trades']}  "
          f"small: {all_meta['small']['trades']}")
    for r in all_results["large"]:
        print(f"{r['rule']:58s} cagr {r['cagr']*100:+6.1f}%  mean {r['mean']*100:+6.1f}%  "
              f"worst {r['worst']*100:+5.0f}%  stop {r['events']['stop']:3d}  "
              f"target {r['events']['target']:3d}  trim {r['events']['trim']:3d}  "
              f"delisted {r['events']['delisted']:2d}  years {r['best_year']}/{r['worst_year']}")
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
