#!/usr/bin/env python3
"""Measure how much the restated-value look-ahead moves the frozen mix.

The panel reads cached companyfacts, which holds the latest value filed for a
period. A company that restated a year can therefore enter the backtest with a
number nobody could read at the time.

This script measures that gap from filings already on disk. cache/facts_*.json
holds the full companyfacts file for each cached company, and every value in it
carries the date it was filed. For each panel row it builds the four frozen
signals (book/market, gross profit/assets, accruals, Ohlson O) three ways:

  pit      the earliest filing for that fiscal year, filed within 120 days of
           the year end, with every balance-sheet and income-statement fact on
           the same period end
  latest   the same period end, but the newest filing of it (today's value)
  panel    the value in data/panel.csv, built from the frames endpoint

The difference pit - latest is the look-ahead alone: the period pairing is the
same in both. The difference pit - panel adds the fiscal-period mixing that
data_check already reports.

No network, no panel change. Writes reports/lookahead.md.

    python3 tools/lookahead_test.py --limit 20   # quick check
    python3 tools/lookahead_test.py              # every cached name
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_panel as bp          # noqa: E402  (tag maps and formulas, one copy)
import method_search as ms        # noqa: E402  (the same scoring and charges)
from signals import FROZEN_MIX    # noqa: E402

CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
PANEL = ROOT / "data" / "panel.csv"
REPORT = ROOT / "reports" / "lookahead.md"

ANNUAL = ("10-K", "20-F", "40-F")
LAG_DAYS = 120        # a large accelerated filer has 60 days; 120 is generous
SIGNALS_ = ("bm", "gpa", "accruals", "ohlson")
LABEL = {"bm": "book/market", "gpa": "gross profit/assets",
         "accruals": "accruals", "ohlson": "Ohlson O"}


def _rows(node) -> list[dict]:
    out = []
    for items in (node or {}).get("units", {}).values():
        out.extend(items)
    return out


def _cut(end: str) -> str:
    return (pd.Timestamp(end) + pd.Timedelta(days=LAG_DAYS)).strftime("%Y-%m-%d")


def _value(us: dict, tag: str, end: str, cut: str | None, need_start: bool,
           newest: bool = False) -> float:
    """Earliest (or newest) filed value of one tag for one period end, or NaN."""
    best = None
    for x in _rows(us.get(tag)):
        if x.get("end") != end:
            continue
        filed = x.get("filed")
        if not filed or "val" not in x:
            continue
        if cut is not None and filed > cut:
            continue
        if need_start:
            start = x.get("start")
            if not start:
                continue
            try:
                days = (pd.Timestamp(end) - pd.Timestamp(start)).days
            except (TypeError, ValueError):
                continue
            if not 330 <= days <= 400:
                continue
        try:
            v = float(x["val"])
        except (TypeError, ValueError):
            continue
        if not np.isfinite(v):
            continue
        # The first filing is the value a reader saw at the time; the newest one
        # is what the frames endpoint serves today.
        if best is None or (filed > best[0] if newest else filed < best[0]):
            best = (filed, v)
    return best[1] if best else np.nan


def _end(us: dict, fy: int, point_in_time: bool) -> str | None:
    """The fiscal year end of year `fy`, from a 10-K (or 20-F/40-F).

    With point_in_time, the end counts only when the filing that carries it was
    filed within LAG_DAYS of the end: a year whose 10-K came months late is not
    a value a screen could read on time.
    """
    found: dict[str, int] = {}
    for tag in ("Assets", "Liabilities", "StockholdersEquity"):
        for x in _rows(us.get(tag)):
            end, filed = x.get("end"), x.get("filed")
            if not end or not filed or not str(end).startswith(f"{fy}-"):
                continue
            if not str(x.get("form", "")).startswith(ANNUAL):
                continue
            if point_in_time and filed > _cut(end):
                continue
            found[end] = found.get(end, 0) + 1
    if not found:
        return None
    # Most facts reported for that end, then the later date. A transition
    # period can put two year ends in one calendar year.
    return max(found, key=lambda e: (found[e], e))


def _fields(us: dict, end: str | None, cut: str | None, cik: int,
            newest: bool = False) -> dict:
    """{field: {cik: value}} for one period end, in the builder's own shape."""
    out: dict[str, dict[int, float]] = {}
    for field, tags in bp.INSTANT.items():
        out[field] = {cik: np.nan}
        for tag in reversed(tags):
            v = _value(us, tag, end, cut, False, newest)
            if np.isfinite(v):
                out[field][cik] = v
                break
    for field, tags in bp.DURATION.items():
        out[field] = {cik: np.nan}
        for tag in reversed(tags):
            v = _value(us, tag, end, cut, True, newest)
            if np.isfinite(v):
                out[field][cik] = v
                break
    bp.fill_derived(out)
    return out


def _shares(facts: dict, end: str, cut: str | None, newest: bool = False) -> float:
    node = (facts.get("facts", {}).get("dei", {}) or {}).get("EntityCommonStockSharesOutstanding")
    best = None
    for x in _rows(node):
        e, f = x.get("end"), x.get("filed")
        if not e or not f or "val" not in x:
            continue
        if cut is not None and f > cut:
            continue
        try:
            gap = abs((pd.Timestamp(e) - pd.Timestamp(end)).days)
            v = float(x["val"])
        except (TypeError, ValueError):
            continue
        if gap > 120 or not np.isfinite(v):
            continue
        key = (gap, -pd.Timestamp(f).value if newest else f)
        if best is None or key < best[0]:
            best = (key, v)
    return best[1] if best else np.nan


def _one(facts: dict, cik: int, fy: int, price: float) -> dict[str, dict[str, float]]:
    """The four frozen signals for one company-year, three ways."""
    us = (facts.get("facts", {}) or {}).get("us-gaap", {}) or {}
    out: dict[str, dict[str, float]] = {}
    for mode, pit in (("pit", True), ("latest", False)):
        end = _end(us, fy, pit)
        if end is None:
            return out
        cut = _cut(end) if pit else None
        cur = _fields(us, end, cut, cik, newest=not pit)
        end_p = _end(us, fy - 1, pit)
        prev = _fields(us, end_p, cut, cik, newest=not pit) if end_p else {}
        mcap = _shares(facts, end, cut, newest=not pit) * price
        equity = bp.pick(cur, "equity", cik)
        bm = bp.ratio(equity, mcap)
        if not (np.isfinite(bm) and 0 < bm < 10):
            bm = np.nan
        gpa = bp.guard_signal("gpa", bp.ratio(bp.pick(cur, "gp", cik),
                                             bp.pick(cur, "assets", cik)))
        ni = bp.pick(cur, "ni", cik)
        cfo = bp.pick(cur, "cfo", cik)
        accruals = bp.ratio(ni - cfo, bp.pick(cur, "assets", cik)) if np.isfinite(cfo) else np.nan
        out[mode] = {"bm": float(bm), "gpa": float(gpa), "accruals": float(accruals),
                     "ohlson": float(bp.ohlson(cur, prev, cik)), "_end": end}
    return out


def prep(d: pd.DataFrame) -> pd.DataFrame:
    """The cleaning method_search.load applies, so every set is scored alike."""
    d = d.copy()
    if "bm" in d:
        d.loc[d["bm"] > 20.0, "bm"] = np.nan
    for col, (lo, hi) in ms.CLIP.items():
        if col in d:
            d[col] = d[col].clip(lo, hi)
    return d


def spread(d: pd.DataFrame) -> dict | None:
    rows, skipped = ms.yearly(prep(d), ms.score_frame(prep(d), FROZEN_MIX))
    return ms.stats(rows, skipped) if rows else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="first N names only")
    args = ap.parse_args()

    panel = pd.read_csv(PANEL)
    mem = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    mem = mem[mem["ticker"] != ""]
    mem["cik"] = pd.to_numeric(mem["cik"], errors="coerce")
    cik_of = {}
    for ticker, cik in zip(mem["ticker"].str.upper(), mem["cik"]):
        if ticker not in cik_of and np.isfinite(cik):
            cik_of[ticker] = int(cik)

    names = sorted(panel["ticker"].unique())
    if args.limit:
        names = names[: args.limit]

    got: list[dict] = []
    files = 0
    unreadable = 0
    for i, ticker in enumerate(names, 1):
        cik = cik_of.get(ticker)
        if cik is None:
            continue
        path = CACHE / f"facts_{cik:010d}.json"
        if not path.exists():
            continue
        try:
            facts = json.loads(path.read_text())
        except Exception:
            unreadable += 1
            continue
        files += 1
        s = bp.price_series(ticker)
        rows = panel[panel["ticker"] == ticker]
        for _, r in rows.iterrows():
            year = int(r["year"])
            day = pd.Timestamp(year=year, month=7, day=1)
            price = bp.last_on(s, day) if s is not None else np.nan
            if not np.isfinite(price) or price <= 0:
                continue
            built = _one(facts, cik, year - 1, price)
            if "pit" not in built or "latest" not in built:
                continue
            sig = {k: v for k, v in built["pit"].items() if k in SIGNALS_}
            late = {k: v for k, v in built["latest"].items() if k in SIGNALS_}
            got.append({"ticker": ticker, "year": year, "fwd": float(r["fwd"]),
                        "pit_end": built["pit"].get("_end"),
                        **{f"pit_{k}": v for k, v in sig.items()},
                        **{f"latest_{k}": v for k, v in late.items()},
                        **{f"panel_{k}": float(r[k]) for k in SIGNALS_}})
        del facts
        if i % 50 == 0:
            print(f"{i} names, {len(got)} rows", flush=True)

    d = pd.DataFrame(got)
    lines = ["# Look-ahead test on the frozen mix", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. Read {files} cached filing files "
             f"({unreadable} unreadable). No network.", ""]
    if d.empty:
        lines += ["No row could be rebuilt, so the look-ahead cannot be measured. That is a "
                  "data problem, not a small result.", ""]
        REPORT.write_text("\n".join(lines) + "\n")
        print("no rows")
        return

    def cmp(a: str, b: str) -> pd.DataFrame:
        t = pd.DataFrame({"a": d[a], "b": d[b]}).dropna()
        t = t[np.isfinite(t["a"]) & np.isfinite(t["b"])]
        diff = (t["a"] - t["b"]).abs()
        return pd.DataFrame({"n": [len(t)],
                             "median": [diff.median()],
                             "p90": [diff.quantile(0.9)],
                             "moved": [float((diff > 0.02).mean())]})

    def table(title: str, pairs: list[tuple[str, str]]) -> None:
        lines.extend([f"## {title}", "",
                      "| Signal | Rows | Median gap | 90th percentile | Share moved more than 0.02 |",
                      "|---|---|---|---|---|"])
        for col in SIGNALS_:
            q, w = pairs[0], pairs[1]
            x, y = cmp(f"{q[0]}_{col}", f"{q[1]}_{col}"), cmp(f"{w[0]}_{col}", f"{w[1]}_{col}")
            lines.append(f"| {LABEL[col]} | {int(x['n'][0]):,} | {x['median'][0]:.3f} | "
                         f"{x['p90'][0]:.3f} | {x['moved'][0]:.0%} |")
        lines.append("")

    table("First filing against latest filing (look-ahead only)",
          [("pit", "latest"), ("pit", "latest")])
    table("First filing against the panel (look-ahead plus fiscal pairing)",
          [("pit", "panel"), ("pit", "panel")])

    # The frozen mix on the rows all three sets share: signal set, then spread.
    common = d.dropna(subset=[f"{m}_{c}" for m in ("pit", "latest", "panel") for c in SIGNALS_])
    lines += ["## The frozen mix on the same rows", "",
              f"{len(common):,} rows where all three sets have all four signals, "
              f"{common['ticker'].nunique()} names. Yearly best fifth, equal weight, "
              "10 basis points a side on names that change.", "",
              "| Signal set | Spread after costs | Years beaten | Years used | Turnover |",
              "|---|---|---|---|---|"]
    st = {}
    for mode in ("pit", "latest", "panel"):
        frame = common.rename(columns={f"{mode}_{c}": c for c in SIGNALS_})[
            ["year", "ticker", "fwd", *SIGNALS_]]
        st[mode] = spread(frame)
        if st[mode]:
            s = st[mode]
            lines.append(f"| {mode} | {s['net_spread']:+.2f} pts | {s['beat_net']}/{s['years']} | "
                         f"{s['years']} | {s['turnover']:.0f}% |")
    lines.append("")

    if st["pit"] and st["latest"]:
        move = st["pit"]["net_spread"] - st["latest"]["net_spread"]
        total = st["pit"]["net_spread"] - st["panel"]["net_spread"] if st["panel"] else np.nan
        verdict = (f"Look-ahead moves the frozen spread by {abs(move):.2f} points a year "
                   f"({st['latest']['net_spread']:+.2f} with the newest filings, "
                   f"{st['pit']['net_spread']:+.2f} with the first filing).")
        if abs(move) < 0.3:
            verdict += " Less than the 0.3-point bar, so the bias is small on this sample."
        else:
            verdict += (" More than the 0.3-point bar, so a rebuild on first-filed values "
                        "would change the record.")
        lines += ["## Verdict", "", verdict, "",
                  "Read the three columns against each other, not against the full-panel record "
                  "in reports/record.md. This table holds only names whose four inputs are "
                  "tagged and whose price file reaches the cut-off, so it is a subset, not the "
                  "whole index.", ""]
        if st["panel"]:
            lines += [f"Against the panel as saved, the first-filing rebuild differs by "
                      f"{abs(total):.2f} points. That number carries two changes at once: the "
                      "look-ahead and the period pairing, because the panel pairs a balance "
                      "sheet from one date with an income statement from another for "
                      "non-December filers.", ""]
    else:
        lines += ["## Verdict", "", "One of the two sets has too few years to score, so the "
                  "look-ahead cannot be measured on this sample. The row counts above are "
                  "the evidence.", ""]

    # A December filer's year end is the frame date, so panel and latest must
    # agree. If they do not, the extraction is wrong and every gap above is a
    # measurement error, not a finding.
    dec = d[d["pit_end"].astype(str).str.endswith("-12-31")]
    if len(dec) >= 50:
        lines += ["## Check: December filers only", "",
                  f"{len(dec):,} rows end on 31 December, so the frame date and the filing "
                  "date are the same period. The panel and the latest-filing rebuild should "
                  "agree here.", "",
                  "| Signal | Rows | Median gap | 90th percentile |", "|---|---|---|---|"]
        for col in SIGNALS_:
            t = pd.DataFrame({"a": dec[f"panel_{col}"], "b": dec[f"latest_{col}"]}).dropna()
            diff = (t["a"] - t["b"]).abs()
            lines.append(f"| {LABEL[col]} | {len(t):,} | {diff.median():.3f} | "
                         f"{diff.quantile(0.9):.3f} |")
        gaps_dec = []
        for c in SIGNALS_:
            t = pd.DataFrame({"a": dec[f"panel_{c}"], "b": dec[f"latest_{c}"]}).dropna()
            if len(t):
                diff = (t["a"] - t["b"]).abs()
                gaps_dec.append((c, float(diff.median()), float(diff.quantile(0.9))))
        worst_med = max((g[1] for g in gaps_dec), default=0.0)
        worst90 = max((g[2] for g in gaps_dec), default=0.0)
        if worst_med <= 0.005:
            lines += ["",
                      f"The largest median gap is {worst_med:.3f} and the 90th percentile stays at "
                      f"or below {worst90:.2f}, so the extraction reads close to the same value the "
                      "panel holds wherever the two periods line up. A gap against the panel above "
                      "therefore comes from the non-December filers or from small restatement "
                      "differences, not from a reading error.", ""]
        else:
            lines += ["",
                      f"The largest median gap is {worst_med:.3f} and the 90th percentile reaches "
                      f"{worst90:.2f}. The December-filer check does not agree exactly, so do not "
                      "read the gap as only non-December period mixing.", ""]

    lines += ["## Limits", "",
              f"- This reads {files} cached filing files, not the whole index. Only "
              f"{common['ticker'].nunique()} names produce a complete frozen-mix row, because a "
              "gross profit or a current ratio has to be tagged as well.",
              "- The price and the forward return are held fixed, so the comparison shows the "
              "filing change alone.",
              "- A fiscal year whose 10-K came more than 120 days after the year end is left "
              "out of the first-filing set, because a screen could not have read it.",
              "- Restatements filed inside the 120 days count as the first filing. That window "
              "is wider than the 60 days a large accelerated filer has.", ""]
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"\nrows {len(d)}, names {d['ticker'].nunique()}, common {len(common)}")
    for mode in ("pit", "latest", "panel"):
        if st.get(mode):
            print(f"{mode}: {st[mode]['net_spread']:+.2f} pts, "
                  f"{st[mode]['beat_net']}/{st[mode]['years']}")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
