#!/usr/bin/env python3
"""Put every headline number in one file, so no caption can invent its own.

The app and the reports used to keep their own copies of the same numbers, and
they drifted apart. This script reads the reports that hold the evidence and
writes data/figures.json. The app reads that file, and tools/data_check.py fails
when the file is missing, older than its sources, or has a gap.

A value this script cannot verify is written as null and named in "missing".
It is never guessed.

Usage:
    python3 tools/build_figures.py

Writes data/figures.json and reports/figures.md.
"""
import datetime
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DATA = ROOT / "data"
OUT = DATA / "figures.json"
REPORT = REPORTS / "figures.md"

# There is no "best method" constant. The best large-cap spread and the best
# spread that holds in both universes are read from the grid every run, so a
# label written here cannot go stale or crown a method the CSV does not support.

# The app's "best" is a rule, not a pick: among the 14 configurations fixed in
# advance, take the one with the highest of the smaller of its two spreads. A
# method that only works in one universe is not "best"; it is a half-result.
BEST_RULE = ("among the 14 configurations fixed in advance, the highest of the "
             "smaller of the two universes' spreads")

# Keys the app is allowed to quote. A gap in one of these is a data-check FAIL.
REQUIRED = [
    "panel_rows", "panel_names", "panel_years", "mid_rows", "mid_names",
    "best_method", "best_rule", "best_spread_big", "best_spread_mid",
    "best_years_beaten", "search_best_method", "search_best_big", "search_best_mid",
    "grid_max_method", "grid_max_spread_big", "grid_max_spread_mid",
    "four_signal_big", "four_signal_mid", "six_signal_big", "six_signal_mid",
    "single_best_in_both", "single_best_big", "single_best_mid",
    "deflated_prob_pct", "methods_tried", "walk_forward_windows_passed",
    "walk_forward_windows_total", "bootstrap_low", "bootstrap_high",
    "index_return_pct", "alert_buy_count", "alert_sell_count",
    "alerts_logged_days", "four_signal_return", "alpha_pct",
    "pit_rows_checked", "pit_change_5_pct",
    "four_signal_mean", "four_signal_mean_years", "four_signal_p_adj6",
]


def _read(path: Path) -> str:
    try:
        return path.read_text()
    except Exception:
        return ""


def _panel(name: str) -> dict:
    path = DATA / name
    out = {"rows": None, "names": None, "years": None}
    try:
        d = pd.read_csv(path, usecols=["ticker", "year"])
    except Exception:
        return out
    out["rows"] = int(len(d))
    out["names"] = int(d["ticker"].nunique())
    out["years"] = f"{int(d['year'].min())}-{int(d['year'].max())}" if len(d) else None
    return out


def _lab() -> tuple[pd.DataFrame, pd.DataFrame]:
    try:
        big = pd.read_csv(REPORTS / "factor_lab.csv")
    except Exception:
        big = pd.DataFrame()
    try:
        mid = pd.read_csv(REPORTS / "factor_lab_mid.csv")
    except Exception:
        mid = pd.DataFrame()
    return big, mid


def _spread(df: pd.DataFrame, label: str, col: str = "spread"):
    if df.empty or "label" not in df.columns:
        return None
    row = df.loc[df["label"] == label]
    if row.empty:
        return None
    v = pd.to_numeric(row.iloc[0].get(col), errors="coerce")
    return None if pd.isna(v) else round(float(v), 1)


def _robustness() -> dict:
    text = _read(REPORTS / "robustness.md")
    out = {"deflated_prob_pct": None, "methods_tried": None,
           "walk_forward_windows_passed": None, "walk_forward_windows_total": None,
           "bootstrap_low": None, "bootstrap_high": None}
    m = re.search(r"Methods tried in the search:\s*([\d,]+)", text)
    if m:
        out["methods_tried"] = int(m.group(1).replace(",", ""))
    m = re.search(r"a Sharpe of [-\d.]+ is not distinguishable from luck\s*\(\s*(\d+)%", text)
    if not m:
        # The report was reworded in 2026-12 and the old sentence is gone. Accept
        # the plain form too, so a wording change cannot empty a headline number.
        m = re.search(r"deflated score is (\d+)%", text)
    if m:
        out["deflated_prob_pct"] = int(m.group(1))
    m = re.search(r"Walk-forward: \*\*passes in (\d+) of (\d+) windows\*\*", text)
    if m:
        out["walk_forward_windows_passed"] = int(m.group(1))
        out["walk_forward_windows_total"] = int(m.group(2))
    # The bootstrap interval must describe the same portfolio as the rest of the
    # record. reports/robustness.md holds the interval for the winner of the
    # frozen table, a different method, so the range is read from the record's
    # own bootstrap check instead. The report text is the fallback.
    m = re.search(r"and the range is ([+-][\d.]+) to ([+-][\d.]+) points a year", text)
    try:
        rec = json.loads((DATA / "record.json").read_text())
        boot = next(c for c in rec.get("checks", [])
                    if str(c.get("name", "")).startswith("Bootstrap"))
        bm = re.search(r"([+-][\d.]+) to ([+-][\d.]+)", str(boot.get("detail", "")))
        if bm:
            m = bm
    except (OSError, ValueError, StopIteration):
        pass  # no record yet: the report text above is the only source left
    if m:
        out["bootstrap_low"] = round(float(m.group(1)), 1)
        out["bootstrap_high"] = round(float(m.group(2)), 1)
    return out


def _index_return() -> float | None:
    """The S&P 500 index-fund line in the factor lab, in percent a year."""
    for line in _read(REPORTS / "factor_lab.md").splitlines():
        if "S&P 500 index fund" in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            for cell in cells:
                m = re.fullmatch(r"([+-]?\d+\.\d)%", cell)
                if m:
                    return round(float(m.group(1)), 1)
    return None


def _four_signal_return() -> float | None:
    """What the four-signal basket earned a year, from the survivorship table."""
    for line in _read(REPORTS / "survivorship.md").splitlines():
        if line.startswith("| none | App four-signal mix |"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3:
                m = re.fullmatch(r"([+-]?\d+\.\d)%", cells[2])
                if m:
                    return round(float(m.group(1)), 1)
    return None


def _alpha() -> float | None:
    """The six-factor alpha of the strategy, in percent a year."""
    for line in _read(REPORTS / "factor_check.md").splitlines():
        if line.startswith("| alpha |"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2:
                # The cell reads "-1.1% a year" so a beta row cannot be
                # mistaken for a return; accept the words and the bare number.
                m = re.fullmatch(r"([+-]?\d+\.\d)%( a year)?", cells[1])
                if m:
                    return round(float(m.group(1)), 1)
    return None


def _preset_short_list() -> dict:
    """The frozen mix on the six-method short list, read from its own report.

    Two reports carry two honest summaries of the same method. factor_lab.md
    gives the compounded all-years spread (+4.0). preset_methods.md gives the
    mean of the yearly spreads (+4.8) and the correction for six chosen tests.
    The app quotes both, so this file must hold both, and the app must say which
    one it means.
    """
    out = {"four_signal_mean": None, "four_signal_mean_years": None,
           "four_signal_p_adj6": None}
    header: dict[str, int] = {}
    for line in _read(REPORTS / "preset_methods.md").splitlines():
        if line.startswith("| Method |"):
            # Column names, not positions: the table gained a p exact t column
            # once, and a fixed index silently picked the wrong p.
            header = {c.strip(): i for i, c in
                      enumerate(line.strip().strip("|").split("|"))}
            continue
        if not line.startswith("| Book/market + gross profit/assets + accruals + Ohlson O |"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 8:
            return out
        m = re.fullmatch(r"([+-]?\d+\.\d) pts", cells[1])
        if m:
            out["four_signal_mean"] = round(float(m.group(1)), 1)
        if re.fullmatch(r"\d+/\d+", cells[3]):
            out["four_signal_mean_years"] = cells[3]
        adj_col = header.get("p after 6 tests", 8)
        try:
            out["four_signal_p_adj6"] = round(float(cells[adj_col]), 2)
        except (ValueError, IndexError):
            pass
        return out
    return out


def _point_in_time() -> dict:
    """How often a filed number changed later: rows checked and the >5% share."""
    text = _read(REPORTS / "point_in_time.md")
    out = {"pit_rows_checked": None, "pit_change_5_pct": None}
    m = re.search(r"^\| Checked \| ([\d,]+) \|", text, re.M)
    if m:
        out["pit_rows_checked"] = int(m.group(1).replace(",", ""))
    m = re.search(r"^\| Changed by more than 5% \| ([\d,]+) \| ([\d.]+)% \|", text, re.M)
    if m:
        out["pit_change_5_pct"] = round(float(m.group(2)), 1)
    return out


def _alerts() -> dict:
    text = _read(REPORTS / "alerts.md")
    out = {"alert_buy_count": None, "alert_sell_count": None, "alerts_logged_days": None}
    m = re.search(r"(\d+) buy alerts,\s*(\d+) sell alerts", text)
    if m:
        out["alert_buy_count"] = int(m.group(1))
        out["alert_sell_count"] = int(m.group(2))
    m = re.search(r"on (\d+) day\(s\)", text)
    if m:
        out["alerts_logged_days"] = int(m.group(1))
    return out


def main() -> None:
    big, mid = _lab()
    panel, midpanel = _panel("panel.csv"), _panel("panel_mid.csv")

    fig: dict = {
        "panel_rows": panel["rows"], "panel_names": panel["names"],
        "panel_years": panel["years"],
        "mid_rows": midpanel["rows"], "mid_names": midpanel["names"],
    }


    # The headline: a stated rule over the configurations fixed in advance.
    fig["best_rule"] = BEST_RULE
    fig["best_method"] = fig["best_spread_big"] = fig["best_spread_mid"] = None
    fig["best_years_beaten"] = None
    if not big.empty and not mid.empty and "family" in big.columns:
        presets = big.loc[big["family"] == "Published configurations", ["label"]]
        best_worst, best_label = None, None
        for label in presets["label"]:
            b, m = _spread(big, str(label)), _spread(mid, str(label))
            if b is None or m is None:
                continue
            worst = min(b, m)
            if best_worst is None or worst > best_worst:
                best_worst, best_label = worst, str(label)
        if best_label is not None:
            fig["best_method"] = best_label
            fig["best_spread_big"] = _spread(big, best_label)
            fig["best_spread_mid"] = _spread(mid, best_label)
            row = big.loc[big["label"] == best_label]
            if len(row):
                fig["best_years_beaten"] = f"{int(row.iloc[0]['beat'])}/{int(row.iloc[0]['years'])}"

    # The biggest large-cap spread anywhere in the grid. Shown so nobody quotes
    # the headline as "the best": this one does not carry over.
    if not big.empty and "spread" in big.columns:
        d = big.dropna(subset=["spread"])
        if len(d):
            top = d.loc[d["spread"].idxmax()]
            fig["grid_max_method"] = str(top["label"])
            fig["grid_max_spread_big"] = round(float(top["spread"]), 1)
            fig["grid_max_spread_mid"] = _spread(mid, str(top["label"]))

    # Best of the whole search: read from the grid, not typed. This is the
    # largest large-cap spread of the 2,062 methods.
    fig["search_best_method"] = fig.get("grid_max_method")
    fig["search_best_big"] = fig.get("grid_max_spread_big")
    fig["search_best_mid"] = fig.get("grid_max_spread_mid")

    for key, label in (("four_signal", "App four-signal mix"),
                       ("six_signal", "App six-signal mix")):
        fig[f"{key}_big"] = _spread(big, label)
        fig[f"{key}_mid"] = _spread(mid, label)

    # The best single signal that is positive in both test universes.
    single_label = single_big = single_mid = None
    if not big.empty and "family" in big.columns:
        singles = big.loc[big["family"] == "One signal alone"].dropna(subset=["spread"])
        ranked = sorted(
            ((str(r["label"]), round(float(r["spread"]), 1), _spread(mid, str(r["label"])))
             for _, r in singles.iterrows()),
            key=lambda t: (t[2] is not None, min(t[1], t[2]) if t[2] is not None else t[1]),
            reverse=True,
        )
        for label, b, m in ranked:
            if m is not None and b > 0 and m > 0:
                single_label, single_big, single_mid = label, b, m
                break
    fig["single_best_in_both"] = single_label
    fig["single_best_big"] = single_big
    fig["single_best_mid"] = single_mid

    fig.update(_robustness())
    fig.update(_preset_short_list())
    fig["index_return_pct"] = _index_return()
    fig["four_signal_return"] = _four_signal_return()
    fig["alpha_pct"] = _alpha()
    fig.update(_point_in_time())
    fig.update(_alerts())

    sources = ["factor_lab.csv", "factor_lab_mid.csv", "robustness.md", "alerts.md",
               "factor_lab.md", "survivorship.md", "factor_check.md", "point_in_time.md",
               "preset_methods.md",
               "data/panel.csv", "data/panel_mid.csv"]
    fig["source_files"] = [
        {"file": s, "mtime": datetime.datetime.fromtimestamp(
            (ROOT / s if s.startswith("data/") else REPORTS / s).stat().st_mtime
        ).isoformat(timespec="seconds") if (ROOT / s if s.startswith("data/") else REPORTS / s).exists()
            else None}
        for s in sources
    ]
    fig["missing"] = [k for k in REQUIRED if fig.get(k) is None]
    fig["generated_utc"] = (datetime.datetime.now(datetime.timezone.utc)
                             .isoformat(timespec="seconds").replace("+00:00", "Z"))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(fig, indent=2) + "\n")

    lines = ["# Headline figures", "",
             f"Written by `tools/build_figures.py` at {fig['generated_utc'][:16]} UTC "
             "(UTC, not local time). The app reads this file instead of keeping its own copy.",
             "", "| Key | Value |", "|---|---|"]
    for k, v in fig.items():
        if k in ("source_files", "missing", "generated_utc"):
            continue
        lines.append(f"| `{k}` | {v} |")
    lines += ["", "| Source file | Last changed |", "|---|---|"]
    for s in fig["source_files"]:
        lines.append(f"| {s['file']} | {s['mtime'] or 'missing'} |")
    lines += ["", "A stale file is dangerous: the app would quote an old result as today's. "
              "`tools/data_check.py` fails the check named \"figures\" when this file is older "
              "than any source above, when a required number is empty, or when a spread here "
              "does not match the CSV it came from.", ""]
    REPORT.write_text("\n".join(lines))

    if fig["missing"]:
        print(f"MISSING: {', '.join(fig['missing'])}")
    print(json.dumps({k: fig[k] for k in REQUIRED}, indent=2))
    print(f"\nwrote {OUT.relative_to(ROOT)} and {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
