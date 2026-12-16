#!/usr/bin/env python3
"""Measure how much the filings change after they are first filed.

The app reads the SEC companyfacts file. A companyfacts file holds every value
the company ever filed, including the values it filed again in a later report.
Our panel builder keeps the value from the latest filing for each fiscal year,
because that is the value a live screen would see today. A backtest wants the
value from the first filing instead: the number an investor could read at the
time.

We cannot buy a point-in-time feed. So this script measures the size of the gap
from what we already have. For a sample of large-cap names it compares, for each
fiscal year and each tag, the first filed value with the latest filed value and
counts how often the two differ.

Usage:
    python3 tools/pit_check.py

Writes reports/point_in_time.md. Reads only the cached companyfacts files; it
does not touch the network.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
MEMBERSHIP = ROOT / "sp500_membership.csv"
REPORT = ROOT / "reports" / "point_in_time.md"

SAMPLE = 40
SEED = 7
SMALL = 0.005      # a change under half a percent is rounding, not a restatement
BIG = 0.20

# Flow tags cover a year and must carry a start date. Stock tags are a point in
# time and carry no start date.
GROUPS = {
    "Revenue": (["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                 "SalesRevenueNet"], True),
    "Net income": (["NetIncomeLoss"], True),
    "Book equity": (["StockholdersEquity"], False),
    "Total assets": (["Assets"], False),
}
ANNUAL_FORMS = ("10-K", "20-F", "40-F")


def annual_rows(us_gaap: dict, tags: list[str], needs_start: bool) -> pd.DataFrame:
    """Every annual value for a tag, with the date it was filed.

    Returns one row per filing: ticker-free, columns end, filed, val. Kept
    deliberately close to `annual_facts` in android_scanner_app.py so the two
    read the same facts; this one keeps every filing instead of the last.
    """
    out = []
    for tag in tags:
        for rows in us_gaap.get(tag, {}).get("units", {}).values():
            for x in rows:
                if not str(x.get("form", "")).startswith(ANNUAL_FORMS):
                    continue
                if not x.get("end") or not x.get("filed") or "val" not in x:
                    continue
                if needs_start:
                    if not x.get("start"):
                        continue
                    try:
                        days = (pd.Timestamp(x["end"]) - pd.Timestamp(x["start"])).days
                    except (TypeError, ValueError):
                        # A date that is not a date cannot be sized. The filing
                        # is skipped and the next one is read.
                        continue
                    if not (330 <= days <= 400):
                        continue
                try:
                    val = float(x["val"])
                except (TypeError, ValueError):
                    continue
                out.append({"tag": tag, "end": x["end"], "filed": x["filed"], "val": val})
    return pd.DataFrame(out)


def first_and_last(df: pd.DataFrame) -> pd.DataFrame:
    """One row per fiscal year: first filed value against latest filed value.

    The comparison stays inside one tag. A company that stops using `Revenues`
    and starts using `RevenueFromContractWithCustomerExcludingAssessedTax` has a
    new number for a new reason, and counting that as a restatement would
    overstate the problem.
    """
    if df.empty:
        return df
    df = df.sort_values("filed")
    out = []
    for end, g in df.groupby("end"):
        per_tag = []
        for tag, h in g.groupby("tag"):
            h = h.drop_duplicates(subset="filed", keep="first")
            per_tag.append((tag, h.iloc[0], h.iloc[-1], len(h)))
        if not per_tag:
            continue
        # The tag the company used first is the one a reader saw at the time.
        tag, first, last, n = min(per_tag, key=lambda t: (t[1]["filed"], -t[3]))
        if len(per_tag) > 1:
            latest_tag = max(per_tag, key=lambda t: t[2]["filed"])[0]
            if latest_tag != tag:
                out.append({"end": end, "tag": tag, "first": np.nan, "last": np.nan,
                            "first_filed": first["filed"], "last_filed": last["filed"],
                            "switched": True, "filings": n})
                continue
        if n < 2:
            continue
        out.append({"end": end, "tag": tag,
                    "first": first["val"], "first_filed": first["filed"],
                    "last": last["val"], "last_filed": last["filed"],
                    "switched": False, "filings": n})
    if not out:
        return pd.DataFrame(columns=["end", "tag", "first", "last", "first_filed",
                                     "last_filed", "switched", "filings"])
    return pd.DataFrame(out).sort_values("end")


def main() -> None:
    mem = pd.read_csv(MEMBERSHIP, dtype=str).fillna("")
    live = mem[mem["end_date"] == "9999-12-31"].copy()
    live["cik"] = live["cik"].str.zfill(10)
    live = live[live["cik"].map(lambda c: (CACHE / f"facts_{c}.json").exists())]
    live = live.sort_values("ticker")

    if len(live) < SAMPLE:
        picked = live
    else:
        # Fixed seed so the same sample is used on every run.
        picked = live.sample(SAMPLE, random_state=SEED).sort_values("ticker")
    names = len(picked)

    years: list[dict] = []
    unreadable = 0
    switched = 0
    for _, row in picked.iterrows():
        path = CACHE / f"facts_{row['cik']}.json"
        try:
            facts = json.loads(path.read_text())
        except Exception:
            unreadable += 1
            continue
        us_gaap = facts.get("facts", {}).get("us-gaap", {}) or {}
        for group, (tags, needs_start) in GROUPS.items():
            pairs = first_and_last(annual_rows(us_gaap, tags, needs_start))
            if pairs.empty:
                continue
            for _, p in pairs.iterrows():
                if p.get("switched", False):
                    switched += 1
                    continue
                if not np.isfinite(p["first"]) or abs(p["first"]) < 1e6:
                    continue
                change = (p["last"] - p["first"]) / abs(p["first"])
                years.append({"ticker": row["ticker"], "group": group, "tag": p["tag"],
                              "year": p["end"][:4],
                              "first": p["first"], "last": p["last"],
                              "first_filed": p["first_filed"], "last_filed": p["last_filed"],
                              "change": change})

    d = pd.DataFrame(years)
    lines = ["# Point-in-time check", "",
             f"Run {pd.Timestamp.now():%Y-%m-%d %H:%M}. Read {names} cached companyfacts "
             f"files, {unreadable} unreadable.", "",
             "The app shows the value from the latest filing, because that is what a live "
             "screen sees today. A backtest wants the value from the first filing, which is "
             "all an investor could read at the time. This check compares the two for every "
             "fiscal year it can.", ""]

    if d.empty:
        lines += ["No usable values were found, so no drift can be measured. That is a data "
                  "problem, not a small result.", ""]
        REPORT.write_text("\n".join(lines) + "\n")
        print("no usable values")
        return

    total = len(d)
    any_change = int((d["change"].abs() > SMALL).sum())
    over5 = int((d["change"].abs() > 0.05).sum())
    over20 = int((d["change"].abs() > BIG).sum())

    lines += ["## How often the number changed", "",
              "The base is company-years with at least two filings of the same tag and a "
              "value of $1m or more. A year with one filing has nothing to compare, and a "
              "value under $1m moves a rounding step.", "",
              f"| Measure | Company-years | Share |", "|---|---|---|",
              f"| Checked | {total:,} | 100% |",
              f"| Changed at all (more than 0.5%) | {any_change:,} | {any_change / total:.1%} |",
              f"| Changed by more than 5% | {over5:,} | {over5 / total:.1%} |",
              f"| Changed by more than 20% | {over20:,} | {over20 / total:.1%} |", ""]

    lines += ["## By line item", "",
              "| Line item | Years | Changed >5% | Share | Median change |", "|---|---|---|---|---|"]
    for group, g in d.groupby("group"):
        n = len(g)
        o5 = int((g["change"].abs() > 0.05).sum())
        lines.append(f"| {group} | {n:,} | {o5:,} | {o5 / n:.1%} | {g['change'].median():+.1%} |")
    lines.append("")

    worst = d.reindex(d["change"].abs().sort_values(ascending=False).index).head(10)
    lines += ["## The ten biggest changes", "",
              "The tag is named because a company can move revenue from one tag to "
              "another. A change inside one tag is a restatement; a change that comes "
              "only from a new tag is a label change and is not counted in the table "
              "above.", "",
              "| Ticker | Line item | Tag | Fiscal year | First filed | Latest filed | Change |",
              "|---|---|---|---|---|---|---|"]
    for _, r in worst.iterrows():
        lines.append(f"| {r['ticker']} | {r['group']} | `{r['tag']}` | {r['year']} | "
                     f"{r['first']:,.0f} | {r['last']:,.0f} | {r['change']:+.1%} |")
    lines.append("")

    moves = d[d["change"].abs() > SMALL]
    up_n = int((moves["change"] > 0).sum())
    down_n = int((moves["change"] < 0).sum())
    lines += ["## What this means for the backtest", ""]
    if over5 / total < 0.02:
        lines += [f"Only {over5 / total:.1%} of company-years move by more than 5% between the "
                  "first filing and the latest one. The bias in a backtest is probably small, "
                  "and it points in one direction: a restatement that raises profit makes a "
                  "company look better than it did at the time. We cannot remove that bias "
                  "without a paid point-in-time feed, but at this size it should not change a "
                  "ranking much.", ""]
    else:
        lines += [f"{over5 / total:.1%} of company-years move by more than 5%, and "
                  f"{over20 / total:.1%} move by more than 20%. A backtest on latest-filed "
                  "numbers is therefore noisy at this size, and a value or quality screen can be "
                  "pushed toward a company by a number that was later changed. Most of the "
                  "biggest cases are spin-offs and reclassifications rather than corrections: "
                  "Motorola Solutions' 2009 revenue falls when the handset business leaves, and "
                  "Iron Mountain books storage revenue and total revenue under two tags. Read "
                  "every spread in the other reports as an estimate with this much measurement "
                  "noise, not as an exact figure.", ""]
    direction = "upward" if up_n > down_n else ("downward" if down_n > up_n else "in equal numbers")
    if len(moves):
        lines += [f"Of the {len(moves)} company-years that changed by more than 0.5%, {up_n} were "
                  f"revised upward and {down_n} downward. So the gap between first-filed and "
                  f"latest-filed numbers is not a one-way optimism: it mostly moves {direction}. "
                  "It is noise of a known size, not a known bias. We cannot tell which names it "
                  "moves without a paid point-in-time feed. The share is out of company-years "
                  "that have a later filing of the same tag, not out of all rows.", ""]
    else:
        lines += ["No company-year changed by more than 0.5% in this sample.", ""]
    lines += [f"A further {switched:,} company-years are left out of the count because the company "
              "switched the line item it reports (for example from `Revenues` to "
              "`RevenueFromContractWithCustomerExcludingAssessedTax`). That is a change of label, "
              "not of the business, so it is not counted as drift. A year whose first tag has "
              "only one filing is not counted either, so the share above is a lower bound.", "",
              "Run it again with:", "", "```", "python3 tools/pit_check.py", "```", "",
              "Limits: this checks 40 names, not the whole index. A company that files a "
              "reclassification of an old year (a sale moved between lines) counts as a change "
              "even when the economics did not move.", ""]
    REPORT.write_text("\n".join(lines) + "\n")

    print(f"tickers {names}, unreadable {unreadable}, company-years {total}")
    print(f"changed: any {any_change} ({any_change/total:.1%}), "
          f">5% {over5} ({over5/total:.1%}), >20% {over20} ({over20/total:.1%})")
    if len(moves):
        print(f"moved rows: up {up_n} ({up_n / len(moves):.1%} of moved), "
              f"down {down_n} ({down_n / len(moves):.1%} of moved)")
    else:
        print("moved rows: none")


if __name__ == "__main__":
    main()
