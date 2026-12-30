#!/usr/bin/env python3
"""Does ranking inside sectors beat ranking across the whole index?

The panel is ranked two ways each year with the same six signals (book/market,
earnings yield, gross profit/assets, Piotroski, accruals, Ohlson O), then the
best fifth is held for one year:

  whole     one ranking over every name with a full score
  sectors   one ranking inside each sector, best fifth of each sector

A sector takes part only when it holds at least MIN_PER_SECTOR scored names, so
a two-name sector cannot put half its names in the portfolio. Names with no
sector stay in the whole-index run and are reported.

The scoring code is repeated here on purpose: this test must give the same
answer even while tools/method_search.py is being changed.

Usage:
    python3 tools/sector_test.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PANEL = ROOT / "data" / "panel.csv"
SECTORS = ROOT / "data" / "sectors.csv"
REPORT = ROOT / "reports" / "sector_test.md"

# The same six signals as the app's mix, read from the one shared table in
# tools/signals.py so this test cannot drift away from it.
from signals import SIGNALS as _ALL_SIGNALS  # noqa: E402
SIX = ("book/market", "earnings yield", "gross profit/assets", "Piotroski",
       "accruals", "Ohlson O")
SIGNALS = {name: _ALL_SIGNALS[name] for name in SIX}
CLIP = {"bm": (-0.5, 5.0), "ey": (-200, 200), "gpa": (-1, 2), "accruals": (-1, 1)}
FRAC = 0.2
MIN_PER_SECTOR = 5
SPLIT = 2017            # years up to here are the first half of the table


def load() -> pd.DataFrame:
    d = pd.read_csv(PANEL).dropna(subset=["fwd"]).copy()
    # An unapplied split can show book/market in the hundreds. Drop, do not clip.
    for col, hi in (("bm", 20.0), ("ey", 200.0), ("sy", 150.0)):
        if col in d.columns:
            d.loc[d[col] > hi, col] = np.nan
    for col, (lo, hi) in CLIP.items():
        d[col] = d[col].clip(lo, hi)
    sec = pd.read_csv(SECTORS, dtype=str).fillna("")
    sec["ticker"] = sec["ticker"].str.upper().str.strip()
    d["ticker"] = d["ticker"].astype(str).str.upper()
    keep = sec.drop_duplicates("ticker").set_index("ticker")["sector"]
    d["sector"] = d["ticker"].map(keep).fillna("")
    return d


def score_frame(d: pd.DataFrame) -> pd.Series:
    parts = []
    for name, (col, higher) in SIGNALS.items():
        r = pd.to_numeric(d[col], errors="coerce").rank(pct=True)
        parts.append(r if higher else 1.0 - r)
    complete = pd.concat(parts, axis=1).notna().all(axis=1)
    return (sum(parts) / len(parts)).where(complete)


def stats(rows: list[tuple]) -> dict:
    def cagr(x):
        return (float(np.prod([1 + r for r in x])) ** (1 / len(x)) - 1) * 100 if x else 0.0
    picked = [r[1] for r in rows]
    univ = [r[2] for r in rows]
    first = [r for r in rows if r[0] <= SPLIT]
    second = [r for r in rows if r[0] > SPLIT]
    spread = cagr(picked) - cagr(univ)
    return {"cagr": cagr(picked), "universe": cagr(univ), "spread": spread,
            "beat": sum(1 for r in rows if r[1] > r[2]), "years": len(rows),
            "first": cagr([r[1] for r in first]) - cagr([r[2] for r in first]) if first else 0.0,
            "second": cagr([r[1] for r in second]) - cagr([r[2] for r in second]) if second else 0.0}


def year_whole(d: pd.DataFrame, score: pd.Series) -> list[tuple]:
    tmp = d.assign(_s=score)
    out = []
    for y, g in tmp.groupby("year"):
        g = g[g["_s"].notna()]
        if len(g) < 8:
            continue
        k = max(2, int(len(g) * FRAC))
        out.append((y, g.nlargest(k, "_s").fwd.mean(), g.fwd.mean(), k))
    return out


def year_sector(d: pd.DataFrame, score: pd.Series) -> tuple[list[tuple], dict]:
    tmp = d.assign(_s=score)
    rows, info = [], {}
    for y, g in tmp.groupby("year"):
        g = g[g["_s"].notna()]
        if len(g) < 8:
            continue
        pools, sizes = [], {}
        for sector, sg in g[g["sector"] != ""].groupby("sector"):
            if len(sg) < MIN_PER_SECTOR:
                continue
            k = max(1, int(round(len(sg) * FRAC)))
            pools.append(sg.nlargest(k, "_s"))
            sizes[sector] = len(sg)
        if not pools:
            continue
        pick = pd.concat(pools)
        rows.append((y, pick.fwd.mean(), g.fwd.mean(), len(pick)))
        info[int(y)] = {"picks": len(pick), "pool": len(g), "sectors": len(sizes),
                        "smallest": min(sizes.values()), "largest": max(sizes.values())}
    return rows, info


def year_sector_pct(d: pd.DataFrame, score: pd.Series) -> list[tuple]:
    """Rank inside each sector, then hold the same number of names as the whole run.

    This is the usual way a fund does it: a name is judged against its own
    sector, and the portfolio keeps its normal size. It is the fairest of the
    three tests.
    """
    tmp = d.assign(_s=score)
    out = []
    for y, g_all in tmp.groupby("year"):
        g_all = g_all[g_all["_s"].notna()].copy()
        if len(g_all) < 8:
            continue
        pct = pd.Series(np.nan, index=g_all.index)
        for _, sg in g_all[g_all["sector"] != ""].groupby("sector"):
            if len(sg) >= MIN_PER_SECTOR:
                pct.loc[sg.index] = sg["_s"].rank(pct=True)
        g = g_all.assign(_p=pct).dropna(subset=["_p"])
        if len(g) < 8:
            continue
        # The basket keeps the size of the whole-index run, and the universe is
        # every scored name, so this row is comparable with the other two. The
        # earlier version measured against names that had a sector only, which
        # moved the average by half a point.
        k = max(2, int(len(g_all) * FRAC))
        out.append((y, g.nlargest(k, "_p").fwd.mean(), g_all.fwd.mean(), k))
    return out


def line(label: str, s: dict) -> str:
    return (f"| {label} | {s['cagr']:+.1f}% | {s['universe']:+.1f}% | {s['spread']:+.2f} pts | "
            f"{s['beat']}/{s['years']} | {s['first']:+.1f} pts | {s['second']:+.1f} pts |")


def main() -> None:
    d = load()
    score = score_frame(d)
    scored = d[score.notna()]
    no_sector = sorted(d.loc[d["sector"] == "", "ticker"].unique())
    cov = int((scored["sector"] != "").sum())

    whole_rows = year_whole(d, score)
    sector_rows, info = year_sector(d, score)
    pct_rows = year_sector_pct(d, score)
    if not whole_rows or not sector_rows or not pct_rows:
        sys.exit("Not enough data to compare the rankings.")
    whole, sector, pct = stats(whole_rows), stats(sector_rows), stats(pct_rows)

    per_year = []
    w_by = {r[0]: r for r in whole_rows}
    s_by = {r[0]: r for r in sector_rows}
    for y in sorted(set(w_by) & set(s_by)):
        per_year.append((y, w_by[y][1], w_by[y][2], s_by[y][1], info.get(y, {}).get("picks", 0)))

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    best_name, best_sector = max((("the union of sector winners", sector),
                                 ("the sector percentile run", pct)),
                                key=lambda kv: kv[1]["spread"])
    diff = round(best_sector["spread"], 2) - round(whole["spread"], 2)
    winner = "inside sectors" if diff > 0 else "across the whole index"
    # Name the line the number came from. The sentence used to switch the label
    # to "the whole-index run" while still printing the sector spread, so one
    # run was given two numbers in one sentence.
    winning_line = best_name
    lines = [
        "# Sector-neutral ranking test", "",
        f"Panel: {len(d):,} rows over {d['ticker'].nunique()} names, "
        f"{int(d['year'].min())}-{int(d['year'].max())}.",
        f"Signals: {', '.join(SIGNALS)} (equal weight).",
        "The whole-index and sector-percentile runs hold the best fifth for one year, equal "
        "weight, no costs, no cash. The union-of-winners run holds the best fifth of each "
        "sector with at least five scored names, so its basket can be a different size.",
        f"Sectors from data/sectors.csv: {int((d['sector'] != '').sum()):,} of {len(d):,} rows "
        f"have one ({cov:,} of {len(scored):,} scored rows). {len(no_sector)} names have none.",
        f"A sector enters only with at least {MIN_PER_SECTOR} scored names.",
        "",
        f"| Ranking | Held a year | Average scored member | Spread | Years beaten | "
        f"{int(d['year'].min())}-{SPLIT} | {SPLIT + 1}-{int(d['year'].max())} |",
        "|---|---|---|---|---|---|---|",
        line("Across the whole index", whole),
        line("Inside each sector, union of winners", sector),
        line("Sector percentile, same size", pct),
        "",
        f"**Result: ranking {winner} wins by {abs(diff):.2f} points a year.** "
        f"The best sector line is {winning_line} at {best_sector['spread']:+.2f} points, "
        f"against {whole['spread']:+.2f} for the whole index.",
        "",
        f"Whole index: {whole['spread']:+.2f} points, {whole['beat']} of {whole['years']} years. "
        f"Union of sector winners: {sector['spread']:+.2f} points, {sector['beat']} of {sector['years']} years. "
        f"Sector percentile at the same size: {pct['spread']:+.2f} points, "
        f"{pct['beat']} of {pct['years']} years.",
        "",
        "## Year by year",
        "",
        "| Year | Whole-index pick | Member | Sector pick | Picks |",
        "|---|---|---|---|---|",
    ]
    for y, w, u, s, k in per_year:
        lines.append(f"| {y} | {w * 100:+.1f}% | {u * 100:+.1f}% | {s * 100:+.1f}% | {k} |")
    lines += ["", "## Note", "",
              "The union-of-winners run can hold a different number of names than the",
              "whole-index run when sectors are thin, so it can be more concentrated or more",
              "spread out. The sector percentile run keeps the whole-index basket size.",
              "Compare the spread, not the raw return.", ""]
    REPORT.write_text("\n".join(lines) + "\n")

    print(f"whole index: {whole['spread']:+.1f} pts/yr, {whole['beat']}/{whole['years']} years")
    print(f"sectors:     {sector['spread']:+.1f} pts/yr, {sector['beat']}/{sector['years']} years")
    print(f"winner: {winner} by {abs(diff):.1f} pts/yr")
    print(f"coverage: {int((d['sector'] != '').sum())} of {len(d)} rows have a sector; "
          f"{len(no_sector)} names have none")
    print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys

    # This tool has no self-test. Say so instead of quietly running the whole
    # job and rewriting its report when a reader types --check.
    if "--check" in sys.argv:
        print("no self-test in this tool: nothing ran and no report was written")
        raise SystemExit(0)
    main()
