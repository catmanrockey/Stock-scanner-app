#!/usr/bin/env python3
"""What data do we have, and what did a scan actually read?

The scan uses saved price files, saved SEC filings, a short-interest file and an
insider file. When one is missing, the screen still runs and a number comes back
blank. That is the honest choice, but it hides a gap.

This tool counts what is saved and what a scan could fill, writes
reports/sources.md, and gives the app a table to show on the scan page.

    python tools/source_coverage.py            # write the report
    python tools/source_coverage.py --check    # fail if a core source is empty
"""
from __future__ import annotations

import datetime
import glob
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
REPORT = ROOT / "reports" / "sources.md"

# What a scan shows, and which saved source should fill it.
SCAN_FIELDS = [
    ("Price", "price files"),
    ("P/E", "price files and filings"),
    ("P/B", "price files and filings"),
    ("ROE %", "SEC filings"),
    ("F-Score (0-9)", "SEC filings"),
    ("Altman Z", "SEC filings"),
    ("Ohlson O", "SEC filings"),
    ("GP/Assets %", "SEC filings"),
    ("Accruals %", "SEC filings"),
    ("Short % Float", "data/short_interest.csv.gz"),
    ("Insider Signal", "data/insider_monthly.csv.gz"),
    ("Analyst Target", "analyst feed"),
]


def _newest(pattern: str) -> str:
    files = glob.glob(str(CACHE / pattern))
    if not files:
        return "-"
    stamp = max(Path(f).stat().st_mtime for f in files)
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).strftime("%Y-%m-%d")


def cache_sources() -> pd.DataFrame:
    """One row per saved source: how many files, how many names, how new."""
    rows = []

    def price_rows(prefix: str, label: str) -> dict:
        files = glob.glob(str(CACHE / f"{prefix}_*.csv"))
        names = {Path(f).stem.split("_", 1)[1] for f in files}
        return {"Source": label, "Files": len(files), "Names": len(names),
                "Newest": _newest(f"{prefix}_*.csv"), "Use": "price history"}

    rows.append(price_rows("daily", "Yahoo daily prices"))
    rows.append(price_rows("tiingo2", "Tiingo prices"))
    rows.append(price_rows("nasdaq", "Nasdaq prices"))
    rows.append(price_rows("td", "Twelve Data prices"))

    facts = glob.glob(str(CACHE / "facts_*.json"))
    rows.append({"Source": "SEC company facts", "Files": len(facts), "Names": len(facts),
                 "Newest": _newest("facts_*.json"), "Use": "filings, ratios, tests"})

    for name, label, use in (("short_interest.csv.gz", "FINRA short interest", "short data"),
                             ("insider_monthly.csv.gz", "Insider Form 4 summary", "insider data")):
        path = DATA / name
        if path.exists():
            try:
                d = pd.read_csv(path, usecols=[0])
                count = len(d)
            except Exception as exc:
                # A count of 0 would read as "this source holds nothing".
                print(f"note: {path.name} will not read ({type(exc).__name__}); "
                      "its count is reported as 0", flush=True)
                count = 0
            rows.append({"Source": label, "Files": 1, "Names": count,
                         "Newest": datetime.datetime.fromtimestamp(
                             path.stat().st_mtime, datetime.timezone.utc).strftime("%Y-%m-%d"),
                         "Use": use})
        else:
            rows.append({"Source": label, "Files": 0, "Names": 0, "Newest": "-", "Use": use})

    for name, label, use in (("panel.csv", "Saved panel (S&P 500)", "backtest"),
                             ("panel_mid.csv", "Saved panel (MidCap 400)", "backtest"),
                             ("factors.csv", "Fama-French factors", "index comparison")):
        path = DATA / name
        rows.append({"Source": label, "Files": 1 if path.exists() else 0,
                     "Names": int(len(pd.read_csv(path))) if path.exists() else 0,
                     "Newest": datetime.datetime.fromtimestamp(
                         path.stat().st_mtime, datetime.timezone.utc).strftime("%Y-%m-%d")
                     if path.exists() else "-", "Use": use})
    return pd.DataFrame(rows)


def panel_fill(path: Path | None = None) -> pd.DataFrame:
    """How much of each saved signal the panel holds."""
    path = path or DATA / "panel.csv"
    try:
        d = pd.read_csv(path)
    except FileNotFoundError:
        return pd.DataFrame()  # no panel has been built yet, so there is no fill to show
    except Exception as exc:
        print(f"note: {path.name} will not read ({type(exc).__name__}); "
              "the fill table is empty", flush=True)
        return pd.DataFrame()
    skip = {"date", "year", "ticker", "fwd"}
    rows = []
    for col in d.columns:
        if col in skip:
            continue
        # Text columns (facts_source, shares_basis) are not numbers: converting
        # them to numeric turned every filled cell into NaN and the table said
        # "0 of 6,776" for two columns that are complete.
        if pd.api.types.is_numeric_dtype(d[col]):
            filled = int(pd.to_numeric(d[col], errors="coerce").notna().sum())
        else:
            filled = int(d[col].notna().sum())
        rows.append({"Signal": col, "Rows": len(d), "Filled": filled,
                     "Filled %": round(filled / len(d) * 100, 1) if len(d) else 0.0})
    return pd.DataFrame(rows).sort_values("Filled %", ascending=False)


def scan_fill(df: pd.DataFrame) -> pd.DataFrame:
    """How much of today's scan could read each field. Never guessed."""
    rows = []
    for field, source in SCAN_FIELDS:
        if field not in df.columns:
            rows.append({"Field": field, "Filled": 0, "Of": len(df), "Filled %": 0.0,
                         "Source": source})
            continue
        series = df[field]
        if pd.api.types.is_numeric_dtype(series):
            filled = int(pd.to_numeric(series, errors="coerce").notna().sum())
        else:
            text = series.astype(str).str.strip()
            filled = int((~text.isin(["", "nan", "None", "N/A", "NO FILINGS"])).sum())
        rows.append({"Field": field, "Filled": filled, "Of": len(df),
                     "Filled %": round(filled / len(df) * 100, 1) if len(df) else 0.0,
                     "Source": source})
    return pd.DataFrame(rows)


def write_report() -> Path:
    sources = cache_sources()
    fill = panel_fill()
    lines = ["# What data we have", "",
             f"Written {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M} UTC by "
             "`tools/source_coverage.py`.", "",
             "The scan reads only saved files. A field with no saved data stays blank; nothing "
             "is filled in. This page shows what is saved, so a gap is visible before it reaches "
             "a screen.", "",
             "## Saved sources", "",
             "| Source | Files | Rows or names | Newest | Used for |",
             "|---|---|---|---|---|"]
    for _, r in sources.iterrows():
        lines.append(f"| {r['Source']} | {r['Files']} | {r['Names']:,} | {r['Newest']} | "
                     f"{r['Use']} |")
    lines += ["", "## How much of the saved panel is filled", ""]
    if fill.empty:
        lines.append("The panel is missing, so this table is empty.")
    else:
        lines += ["| Signal | Filled | Filled % |", "|---|---|---|"]
        for _, r in fill.iterrows():
            lines.append(f"| {r['Signal']} | {r['Filled']:,} of {r['Rows']:,} | {r['Filled %']} |")
    lines += ["", "A signal under 50% leaves few names scored. The backtest page shows the fill "
              "rate for the signals a user picks, so a thin signal is not hidden.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    return REPORT


def check() -> tuple[bool, str]:
    """A core source must not be empty. Optional ones are reported, not failed."""
    sources = cache_sources().set_index("Source")
    problems = []
    for label, floor in (("Yahoo daily prices", 200), ("SEC company facts", 50),
                         ("Saved panel (S&P 500)", 1000)):
        got = int(sources.loc[label, "Names"]) if label in sources.index else 0
        if got < floor:
            problems.append(f"{label}: {got}, expected at least {floor}")
    if problems:
        return False, "; ".join(problems)
    fill = panel_fill()
    # facts_source and shares_basis are bookkeeping columns, not signals: a row
    # that does not carry them cannot be scored, so a low fill rate there says
    # nothing about the data. Leaving them in made every run report a thin
    # "signal" that does not exist.
    if not fill.empty:
        fill = fill[~fill["Signal"].isin(("facts_source", "shares_basis"))]
    thin = fill.loc[fill["Filled %"] < 30, "Signal"].tolist() if not fill.empty else []
    detail = (f"{int(sources.loc['Yahoo daily prices', 'Names'])} Yahoo names, "
              f"{int(sources.loc['SEC company facts', 'Names'])} SEC files, "
              f"{int(sources.loc['Saved panel (S&P 500)', 'Names'])} panel rows")
    if thin:
        detail += f"; thin signals: {', '.join(thin[:4])}"
    return True, detail


def main() -> None:
    if "--check" in sys.argv:
        ok, message = check()
        print(("PASS " if ok else "FAIL ") + message)
        raise SystemExit(0 if ok else 1)
    write_report()
    print(cache_sources().to_string(index=False))
    print(f"\nreport: {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
