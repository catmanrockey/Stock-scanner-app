#!/usr/bin/env python3
"""Write reports/missing_prices.md from the files on disk.

The old list was typed by hand. It counted a renamed company as missing even when
its price history sits under the new symbol. This script asks the panel builder
which members have no row and why, then prints one line per name.

    python tools/missing_prices.py

A name is listed only when it has no panel row. The reason comes from
build_panel.classify_missing, so the report and the panel cannot disagree.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_panel as bp  # noqa: E402
from ticker_map import replacement  # noqa: E402

MEMBERS = ROOT / "sp500_membership.csv"
PANEL = ROOT / "data" / "panel.csv"
OUT = ROOT / "reports" / "missing_prices.md"

# A panel row holds a 12-month window that starts on 1 July of its year, and the
# first year is 2010. A name that left before that day cannot have a row.
FIRST_WINDOW = pd.Timestamp("2010-07-01")


def main(argv: list[str] | None = None) -> int:
    # argparse, so `--help` prints the usage instead of rebuilding the report.
    ap = argparse.ArgumentParser(
        description="List the S&P 500 members that have no panel row, and why.",
        epilog="Writes reports/missing_prices.md.")
    ap.parse_args(argv)
    reasons, covered = bp.classify_missing(MEMBERS, PANEL)
    have = set(pd.read_csv(PANEL, usecols=["ticker"], dtype=str)["ticker"].str.upper())
    m = pd.read_csv(MEMBERS, dtype=str).fillna("")
    m["start"] = pd.to_datetime(m["start_date"], errors="coerce")
    m["end"] = pd.to_datetime(m["end_date"], errors="coerce")
    listed = m["end"].dt.year >= 9000
    m.loc[listed, "end"] = pd.Timestamp.today().normalize()

    spans: dict[str, tuple[pd.Timestamp, pd.Timestamp, bool]] = {}
    for _, r in m.iterrows():
        t = str(r["ticker"]).upper()
        a, b = r["start"], r["end"]
        if not t or t in have or pd.isna(a) or pd.isna(b):
            continue
        lo, hi, live = spans.get(t, (a, b, False))
        spans[t] = (min(lo, a), max(hi, b), live or bool(r["end"].year >= 9000))

    why_of = {t: why for why, names in reasons.items() for t in names}
    rows = []
    for t, why in why_of.items():
        span = spans.get(t)
        if span is None:
            continue
        lo, hi, live = span
        rows.append((t, lo, hi, live, why, hi >= FIRST_WINDOW))
    rows.sort(key=lambda r: (not r[5], r[4], r[0]))

    count = Counter(r[4] for r in rows)
    no_price = count.get("no price file", 0)
    usable = sum(1 for r in rows if r[5])
    lines = [
        "# S&P 500 members with no panel row",
        "",
        f"Measured {pd.Timestamp.today():%Y-%m-%d} from `sp500_membership.csv`, "
        f"`cache/` and `data/panel.csv`. **{len(rows)}** members have no row; "
        f"**{no_price}** of them have no price file at all.",
        "",
        f"{usable} could hold a row." + (f" {len(rows) - usable} left before "
                                          f"{FIRST_WINDOW:%B %Y}, so no row is possible "
                                          "for them." if usable != len(rows) else ""),
        "",
        "A renamed company is not listed when its price history is under the new",
        "symbol; `data/ticker_changes.csv` records each change.",
        "",
        "| Reason | Names |",
        "|---|---|",
    ]
    lines += [f"| {why} | {n} |" for why, n in count.most_common()]
    lines += [
        "",
        "| Ticker | In the index | Reason | Renamed to | Can hold a row |",
        "|---|---|---|---|---|",
    ]
    for t, lo, hi, live, why, can in rows:
        end = "still listed" if live else f"{hi:%Y-%m-%d}"
        lines.append(f"| {t} | {lo:%Y-%m-%d} to {end} | {why} | "
                     f"{replacement(t) or ''} | {'yes' if can else 'no'} |")
    lines += ["", "Regenerate with `python tools/missing_prices.py`."]
    OUT.write_text("\n".join(lines) + "\n")
    print(f"{len(rows)} members without a row ({covered} covered by the panel); "
          f"{no_price} have no price file; {usable} could hold a row; report {OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
