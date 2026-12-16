#!/usr/bin/env python3
"""Put each number in its place: a percentile inside the name's own industry.

A bare "ROE 18%" says little. "ROE 18%, better than 82% of Semiconductors" says
something a user can act on. This module turns the columns of a scan into
percentiles inside the name's industry, and falls back to the wider sector when
an industry group is too thin to rank.

Two rules keep the numbers honest:
  1. A group with fewer than `min_names` usable values returns nothing. It never
     guesses 50.
  2. A value that cannot be compared (missing, or a negative price-to-earnings
     ratio from a loss) is dropped, not filled.

Usage:
    python3 tools/industry_rank.py      # self-test, then writes the report

Writes reports/industry_rank.md.
"""
from __future__ import annotations

import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "industry_rank.md"

# (column, higher is better, plain label). The label is what the app shows, so a
# user does not have to know that "Ohlson O" is a distress score.
FIELDS: list[tuple[str, bool, str]] = [
    ("Composite Score", True, "composite score"),
    ("P/E", False, "price against earnings"),
    ("P/B", False, "price against book value"),
    ("FCF/EV %", True, "free cash flow against price"),
    ("Shareholder Yield %", True, "cash paid to owners"),
    ("GP/Assets %", True, "gross profit against assets"),
    ("ROE %", True, "return on equity"),
    ("ROIC Spread %", True, "return above the cost of money"),
    ("Altman Z", True, "Altman safety score"),
    ("Ohlson O", False, "Ohlson distress score"),
    ("F-Score (0-9)", True, "Piotroski score"),
    ("12-1M Mom %", True, "12-1 month momentum"),
    ("3Y Vol %", False, "3-year volatility"),
    ("52W Pos %", True, "position in the 52-week range"),
    ("Asset Gr %", False, "asset growth"),
    ("Cash Conv %", True, "cash conversion"),
    ("Div Yield %", True, "dividend yield"),
    ("Interest Cov", True, "interest coverage"),
    ("Beneish M-Score", False, "Beneish manipulation score"),
    ("Beta", False, "beta"),
]

# Values at or below these are not comparable, so they are dropped before
# ranking. A negative P/E means a loss, not a bargain.
MIN_VALUE: dict[str, float] = {"P/E": 0.01, "P/B": 0.01, "Div Yield %": 0.01}


def _percentile(values: pd.Series, higher_is_better: bool) -> pd.Series:
    """0-100 percentile inside one group. Ties share the average rank."""
    n = len(values)
    if n < 2:
        return pd.Series(np.nan, index=values.index)
    ranks = values.rank(method="average")
    pct = (ranks - 1.0) / (n - 1.0) * 100.0
    return pct if higher_is_better else 100.0 - pct


def _usable(frame: pd.DataFrame, col: str) -> pd.Series:
    """The column as numbers, with values that cannot be compared removed."""
    v = pd.to_numeric(frame[col], errors="coerce")
    floor = MIN_VALUE.get(col)
    if floor is not None:
        v = v.where(v > floor)
    return v


def industry_percentiles(df: pd.DataFrame, min_names: int = 8,
                         group_col: str | None = None) -> pd.DataFrame:
    """Rows of Ticker, Field, Label, Value, Percentile, Group, N.

    The group is the name's industry. When that group holds fewer than
    `min_names` usable values for a field, the name is ranked inside its sector
    instead, and the Group text says "(sector)". When neither group is big
    enough, the name gets no row for that field.
    """
    empty = pd.DataFrame(columns=["Ticker", "Field", "Label", "Value",
                                  "Percentile", "Group", "N"])
    if df is None or df.empty or "Ticker" not in df.columns:
        return empty
    if group_col is None:
        group_col = ("Industry" if "Industry" in df.columns
                     else "Sector" if "Sector" in df.columns else None)
    if group_col is None:
        return empty
    sector_col = "Sector" if "Sector" in df.columns else group_col
    industry = df[group_col].fillna("").astype(str).str.strip()
    sector = df[sector_col].fillna("").astype(str).str.strip()

    out: list[dict] = []
    for col, higher, label in FIELDS:
        if col not in df.columns:
            continue
        values = _usable(df, col)
        ranked = pd.Series(np.nan, index=df.index, dtype=float)
        group_name = pd.Series("", index=df.index, dtype=object)
        group_size = pd.Series(0, index=df.index, dtype=int)

        for keys, level in ((industry, "industry"), (sector, "sector")):
            if level == "sector" and (ranked.notna().all() or len(ranked) == 0):
                break
            for key, idx in keys.groupby(keys).groups.items():
                key_txt = str(key).strip()
                if not key_txt:
                    continue                      # no blank "industry" group
                part = values.loc[idx].dropna()
                if len(part) < min_names:
                    continue
                for i, pct in _percentile(part, higher).items():
                    if np.isfinite(ranked.loc[i]):
                        continue                      # already ranked finer
                    ranked.loc[i] = pct
                    group_name.loc[i] = key_txt if level == "industry" else f"{key_txt} (sector)"
                    group_size.loc[i] = len(part)

        for i in df.index:
            if not np.isfinite(ranked.loc[i]):
                continue
            out.append({"Ticker": df.at[i, "Ticker"], "Field": col, "Label": label,
                        "Value": float(values.loc[i]),
                        "Percentile": round(float(ranked.loc[i]), 0),
                        "Group": str(group_name.loc[i]), "N": int(group_size.loc[i])})
    if not out:
        return empty
    return pd.DataFrame(out)


def one_name(df: pd.DataFrame, ticker: str, min_names: int = 8) -> pd.DataFrame:
    """The percentile rows for one name, strongest first."""
    rows = industry_percentiles(df, min_names=min_names)
    if rows.empty:
        return rows
    mine = rows[rows["Ticker"].astype(str).str.upper() == str(ticker).upper()]
    return mine.sort_values("Percentile", ascending=False).reset_index(drop=True)


def _where(pct: float) -> str:
    """A plain word for a percentile."""
    if pct >= 80:
        return "the top fifth"
    if pct >= 60:
        return "the upper part"
    if pct > 40:
        return "the middle"
    if pct > 20:
        return "the lower part"
    return "the bottom fifth"


def _standing(pct: float) -> str:
    """Phrase a percentile so it never claims more than the data shows."""
    if pct >= 99.5:
        return "the highest"
    if pct <= 0.5:
        return "the lowest"
    return f"better than {min(99, round(pct))}%"


def sentence(df: pd.DataFrame, ticker: str, min_names: int = 8) -> str:
    """One plain line about a name. Empty text when no group is big enough."""
    rows = one_name(df, ticker, min_names=min_names)
    if rows.empty:
        return ""
    best, worst = rows.iloc[0], rows.iloc[-1]
    text = (f"Its best rank is {best['Label']}: {_standing(best['Percentile'])} "
            f"of {best['Group']} ({best['N']} names).")
    if len(rows) > 1 and worst["Percentile"] <= 45:
        text += (f" Its weakest is {worst['Label']}: {_standing(worst['Percentile'])} "
                 f"({_where(worst['Percentile'])}).")
    return text


def _demo_frame() -> pd.DataFrame:
    """Four industries of ten names each, with one thin industry of five."""
    rng = np.random.default_rng(7)
    rows = []
    for ind, base_pe in (("Semiconductors", 25), ("Utilities", 16),
                         ("Banks", 11), ("Software", 32), ("Tiny Industry", 20)):
        for k in range(5 if ind == "Tiny Industry" else 10):
            pe = max(1.0, base_pe + rng.normal(0, 4))
            rows.append({"Ticker": f"{ind[:4].upper()}{k}", "Industry": ind,
                         "Sector": "Tech" if ind in ("Semiconductors", "Software") else "Other",
                         "Composite Score": 50 + rng.normal(0, 10),
                         "P/E": pe, "P/B": max(0.2, 3 + rng.normal(0, 1)),
                         "ROE %": 12 + rng.normal(0, 5),
                         "FCF/EV %": 3 + rng.normal(0, 2),
                         "Altman Z": 3 + rng.normal(0, 1),
                         "3Y Vol %": 30 + rng.normal(0, 6)})
    return pd.DataFrame(rows)


def _self_test() -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []
    d = _demo_frame()
    rows = industry_percentiles(d)

    # 1. A low P/E must score high, a high P/E low, inside the same industry.
    semi = d[d["Industry"] == "Semiconductors"].copy()
    cheap, dear = semi.nsmallest(1, "P/E").iloc[0], semi.nlargest(1, "P/E").iloc[0]
    pct = {(r.Ticker, r.Field): r.Percentile for r in rows.itertuples()}
    ok = pct.get((cheap["Ticker"], "P/E"), 0) > pct.get((dear["Ticker"], "P/E"), 100)
    out.append(("low P/E scored above high P/E",
                ok, f"{pct.get((cheap['Ticker'], 'P/E'))} > {pct.get((dear['Ticker'], 'P/E'))}"))

    # 2. A thin industry returns nothing for that field.
    tiny = set(d[d["Industry"] == "Tiny Industry"]["Ticker"])
    tiny_rows = industry_percentiles(d[d["Industry"] == "Tiny Industry"],
                                     group_col="Industry")
    ok2 = tiny_rows.empty
    out.append(("5-name industry returns no rows", ok2,
                f"{len(tiny_rows)} rows (min_names=8, no sector fallback available)"))

    # 3. A missing value is skipped, not filled.
    d3 = d.copy()
    gone = d3.index[d3["Industry"] == "Utilities"][0]
    d3.loc[gone, "ROE %"] = np.nan
    r3 = industry_percentiles(d3)
    mine = r3[(r3["Ticker"] == d3.at[gone, "Ticker"]) & (r3["Field"] == "ROE %")]
    ok3 = mine.empty
    out.append(("missing value is skipped", ok3, f"{len(mine)} rows for that number"))

    # 4. A negative P/E must not rank as cheap.
    d4 = d.copy()
    buyer = d4.index[d4["Industry"] == "Software"][0]
    d4.loc[buyer, "P/E"] = -8.0
    r4 = industry_percentiles(d4)
    kept = r4[(r4["Ticker"] == d4.at[buyer, "Ticker"]) & (r4["Field"] == "P/E")]
    out.append(("a loss-making P/E is dropped", kept.empty, f"{len(kept)} rows"))

    # 5. Percentiles stay inside 0-100 and the group size is reported.
    ok5 = bool(((rows["Percentile"] >= 0) & (rows["Percentile"] <= 100)).all()
               and (rows["N"] >= 8).all())
    out.append(("percentiles inside 0-100, N >= 8", ok5,
                f"range {rows.Percentile.min():.0f}-{rows.Percentile.max():.0f}"))

    # 6. The sentence names a real group and a real number.
    text = sentence(d, str(cheap["Ticker"]))
    ok6 = bool(text) and "Semiconductors" in text
    out.append(("sentence names the industry", ok6, text[:110]))

    # 7. A blank industry must fall back to the sector with a sector label, not
    # be grouped as its own unnamed industry.
    d5 = d.copy()
    blank = d5.index[d5["Industry"] == "Utilities"][0]
    d5.loc[blank, "Industry"] = ""
    r5 = industry_percentiles(d5)
    mine5 = r5[(r5["Ticker"] == d5.at[blank, "Ticker"]) & (r5["Field"] == "ROE %")]
    ok7 = (not mine5.empty and str(mine5.iloc[0]["Group"]).endswith("(sector)")
           and str(mine5.iloc[0]["Group"]) != "")
    out.append(("blank industry falls back to a named sector", ok7,
                f"{mine5.iloc[0]['Group'] if not mine5.empty else 'no row'}"))

    # 8. If both industry and sector are blank, no percentile is made.
    d6 = pd.DataFrame({"Ticker": [f"T{i}" for i in range(10)],
                       "Industry": [""] * 10, "Sector": [""] * 10,
                       "ROE %": list(range(10))})
    ok8 = industry_percentiles(d6).empty
    out.append(("blank groups are never ranked", ok8,
                f"{len(industry_percentiles(d6))} rows"))
    return out


def main() -> None:
    checks = _self_test()
    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    failed = [c for c in checks if not c[1]]

    d = _demo_frame()
    rows = industry_percentiles(d)
    demo_ticker = d[d["Industry"] == "Semiconductors"].nsmallest(1, "P/E").iloc[0]["Ticker"]
    example = one_name(d, str(demo_ticker))

    lines = [
        "# Industry percentiles",
        "",
        f"Run {datetime.date.today().isoformat()}. `tools/industry_rank.py` puts each number "
        "in its place inside the name's own industry, so the app can say "
        "*better than 82% of Semiconductors* instead of a bare 18%.",
        "",
        "## How it works",
        "",
        "1. Group the scan by industry. If the industry holds fewer than 8 usable "
        "values for a number, rank the name inside its sector instead and say "
        "\"(sector)\" in the label.",
        "2. Percentile is 0-100 inside the group. For a number where lower is better "
        "(P/E, P/B, volatility, beta, asset growth, Ohlson O, Beneish M-score) the "
        "scale is reversed, so a low value scores high.",
        "3. Ties share the average rank. A missing value, or a negative P/E from a "
        "loss, is dropped. It is never filled with a middle value.",
        "4. A group that is too thin returns nothing at all. The app then shows the "
        "bare number.",
        "",
        "## Worked example",
        "",
        f"Name {demo_ticker} on the self-test frame:",
        "",
        "| Number | What it means | Value | Percentile | Group | Names |",
        "|---|---|---|---|---|---|",
    ]
    for r in example.itertuples():
        lines.append(f"| {r.Field} | {r.Label} | {r.Value:,.2f} | {r.Percentile:.0f} | "
                     f"{r.Group} | {r.N} |")
    lines += [
        "",
        f"> {sentence(d, str(demo_ticker))}",
        "",
        "## Limits",
        "",
        "- The industry label comes from the app's company data (Yahoo and SEC "
        "names). Some names have no industry, so they fall back to the sector.",
        "- `data/sectors.csv` holds the 11 GICS sectors, not industries. It is used "
        "for the sector fallback, not for the industry name.",
        "- A group of 8 is a low bar. A percentile from 8 names moves easily; the "
        "app shows N so the user can see how thin the group is.",
        "- This is a relative score. A cheap name in an expensive industry can still "
        "be expensive in absolute terms.",
        "",
        "## Self-test",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for name, ok, detail in checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    lines += ["", f"{len(checks) - len(failed)} of {len(checks)} checks pass.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    print(f"\nwrote {REPORT.relative_to(ROOT)}")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        checks = _self_test()
        for name, ok, detail in checks:
            print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
        failed = [c for c in checks if not c[1]]
        print(f"industry_rank: {len(checks) - len(failed)} of {len(checks)} checks pass")
        raise SystemExit(1 if failed else 0)
    main()
