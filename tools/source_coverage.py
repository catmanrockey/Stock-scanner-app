#!/usr/bin/env python3
"""What data do we have, and what did a scan actually read?

The scan uses saved price files, saved SEC filings, a short-interest file and an
insider file. When one is missing, the screen still runs and a number comes back
blank. That is the honest choice, but it hides a gap.

This tool counts what is saved and what a scan could fill, writes
reports/sources.md, and gives the app a table to show on the scan page.

The `Newest` date is the newest date found inside the saved data, not the file
change time (a fresh checkout changes every file time). When a file has no date
field, the page says so instead of pretending a file time is a data date.

    python tools/source_coverage.py            # write the report
    python tools/source_coverage.py --check    # fail if a core source is empty
"""
from __future__ import annotations

import datetime
import glob
import gzip
import json
import re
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

_DATE_RE = re.compile(rb"(\d{4}-\d{2}-\d{2})")


def _utc_stamp(ts: float) -> str:
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def _last_date_in_file(path: str) -> str:
    """Newest date in the last few KB of a price file (files are date sorted)."""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 8192))
            chunk = fh.read()
        for line in reversed([x for x in chunk.splitlines() if x.strip()]):
            m = _DATE_RE.search(line)
            if m:
                return m.group(1).decode()
    except OSError:
        pass
    return ""


def _price_date(files: list[str]) -> str:
    dates = [_last_date_in_file(f) for f in files]
    dates = [d for d in dates if d]
    return max(dates) if dates else "-"


def _max_date(path: Path, column: str, gz: bool = False) -> str:
    """Newest date value in one column, or '-' when the file is missing."""
    if not path.exists():
        return "-"
    try:
        kwargs = {"usecols": [column], "dtype": str, "keep_default_na": False}
        if gz:
            kwargs["compression"] = "gzip"
        d = pd.read_csv(path, **kwargs)
        s = d[column].astype(str).str.strip()
        s = s[s.ne("") & s.str.lower().ne("nan")]
        return s.max()[:10] if len(s) else "-"
    except Exception:
        return "-"


def _row_count(path: Path, column: str | None = None) -> int:
    if not path.exists():
        return 0
    try:
        if column:
            d = pd.read_csv(path, usecols=[column])
        else:
            d = pd.read_csv(path)
        return int(len(d))
    except Exception:
        return 0


def _named(path: Path, label: str, column: str, use: str,
           gz: bool = False, date_note: str = "") -> dict:
    if not path.exists():
        return {"Source": label, "Files": 0, "Names": 0, "Newest": "-", "Use": use}
    newest = _max_date(path, column, gz=gz)
    if newest == "-" and date_note:
        newest = date_note
    return {"Source": label, "Files": 1, "Names": _row_count(path, column), "Newest": newest,
            "Use": use}


def _json_13f() -> dict:
    path = DATA / "smart_money.json"
    if not path.exists():
        return {"Source": "13F big-investor summary", "Files": 0, "Names": 0,
                "Newest": "-", "Use": "fund holdings and overlap"}
    try:
        j = json.loads(path.read_text())
        inv = j.get("investors", {}) if isinstance(j, dict) else {}
        periods = [str(v.get("period") or "") for v in inv.values() if isinstance(v, dict)]
        newest = max([p for p in periods if p], default="-")[:10]
        saved = str(j.get("generated_utc") or "")[:10]
        if newest != "-" and saved:
            newest += f" (saved {saved})"
        return {"Source": "13F big-investor summary", "Files": 1, "Names": len(inv),
                "Newest": newest, "Use": "fund holdings and overlap"}
    except Exception:
        return {"Source": "13F big-investor summary", "Files": 1, "Names": 0,
                "Newest": "-", "Use": "fund holdings and overlap"}


def _whole_market() -> dict:
    path = DATA / "whole_market_scan.csv.gz"
    if not path.exists():
        return {"Source": "Whole-market scan", "Files": 0, "Names": 0, "Newest": "-",
                "Use": "whole-market tests and ranks"}
    rows = 0
    try:
        rows = len(pd.read_csv(path, usecols=["Ticker"], compression="gzip"))
    except Exception:
        rows = 0
    newest = "-"
    sp = DATA / "whole_market" / "status.json"
    if sp.exists():
        try:
            newest = str(json.loads(sp.read_text()).get("built_utc") or "")[:10] or "-"
        except Exception:
            newest = "-"
    return {"Source": "Whole-market scan", "Files": 1, "Names": rows, "Newest": newest,
            "Use": "whole-market tests and ranks"}


def _wide_screen() -> dict:
    path = DATA / "wide_screen.csv"
    if not path.exists():
        return {"Source": "Wide screen", "Files": 0, "Names": 0, "Newest": "-",
                "Use": "universe and annual facts"}
    return _named(path, "Wide screen", "as_of", "universe and annual facts")


def _saved_scans() -> dict:
    files = sorted((CACHE / "scans").glob("*.csv.gz"))
    if not files:
        return {"Source": "Saved scans", "Files": 0, "Names": 0, "Newest": "-",
                "Use": "scan history and alerts"}
    newest = ""
    idx = CACHE / "scans" / "index.csv"
    if idx.exists():
        try:
            d = pd.read_csv(idx)
            for col in ("saved_utc", "saved", "date", "when"):
                if col in d.columns and len(d):
                    newest = str(d[col].astype(str).max())[:10]
                    break
        except Exception:
            newest = ""
    if not newest:
        newest = _utc_stamp(max(p.stat().st_mtime for p in files))
    return {"Source": "Saved scans", "Files": len(files), "Names": len(files), "Newest": newest,
            "Use": "scan history and alerts"}


def cache_sources() -> pd.DataFrame:
    """One row per saved source: how many files, how many names, how new."""
    rows = []

    def price_rows(prefix: str, label: str) -> dict:
        files = glob.glob(str(CACHE / f"{prefix}_*.csv"))
        names = {Path(f).stem.split("_", 1)[1] for f in files}
        return {"Source": label, "Files": len(files), "Names": len(names),
                "Newest": _price_date(files), "Use": "price history"}

    rows.append(price_rows("daily", "Yahoo daily prices"))
    rows.append(price_rows("tiingo2", "Tiingo prices"))
    rows.append(price_rows("nasdaq", "Nasdaq prices"))
    rows.append(price_rows("td", "Twelve Data prices"))

    # facts_manifest.json shares the prefix but is a list of files, not a filing.
    facts = [f for f in glob.glob(str(CACHE / "facts_*.json"))
             if Path(f).stem.split("_", 1)[1].isdigit()]
    if facts:
        newest = _utc_stamp(max(Path(f).stat().st_mtime for f in facts)) + " (save date)"
    else:
        newest = "-"
    rows.append({"Source": "SEC company facts cache (not in git)", "Files": len(facts),
                 "Names": len(facts), "Newest": newest, "Use": "filings, ratios, tests"})

    rows.append(_named(DATA / "short_interest.csv.gz", "FINRA short interest", "settlement",
                       "short data", gz=True))
    rows.append(_named(DATA / "insider_monthly.csv.gz", "Insider Form 4 summary", "month",
                       "insider data", gz=True))
    # Factors use yyyymm. Keep it readable as YYYY-MM.
    fpath = DATA / "factors.csv"
    if fpath.exists():
        try:
            fd = pd.read_csv(fpath, usecols=["yyyymm"], dtype=str)
            ym = fd["yyyymm"].astype(str).str.strip()
            ym = ym[ym.str.len() >= 6]
            newest = (ym.max()[:4] + "-" + ym.max()[4:6]) if len(ym) else "-"
            rows.append({"Source": "Fama-French factors", "Files": 1, "Names": len(fd),
                         "Newest": newest, "Use": "index comparison"})
        except Exception:
            rows.append({"Source": "Fama-French factors", "Files": 1, "Names": 0,
                         "Newest": "-", "Use": "index comparison"})
    else:
        rows.append({"Source": "Fama-French factors", "Files": 0, "Names": 0,
                     "Newest": "-", "Use": "index comparison"})

    for name, label, use in (("panel.csv", "Saved panel (S&P 500)", "backtest"),
                             ("panel_mid.csv", "Saved panel (MidCap 400)", "backtest"),
                             ("panel_sp600.csv", "Saved panel (SmallCap 600)", "backtest")):
        rows.append(_named(DATA / name, label, "date", use))

    rows.append(_wide_screen())
    rows.append(_named(DATA / "wide_prices_summary.csv", "Wide price summary", "as_of",
                       "prices for the wide list"))
    mem_path = ROOT / "sp500_membership.csv"
    rows.append({"Source": "S&P 500 membership", "Files": 1 if mem_path.exists() else 0,
                 "Names": _row_count(mem_path, "ticker") if mem_path.exists() else 0,
                 "Newest": "current list" if mem_path.exists() else "-",
                 "Use": "universe and CIK map"})
    rows.append(_json_13f())
    rows.append(_named(DATA / "smart_money_overlap.csv.gz", "13F fund overlap", "period",
                       "big-fund stock overlap", gz=True))
    rows.append(_named(DATA / "investor_13f_history.csv.gz", "13F history (30 managers)",
                       "period", "multi-quarter 13F research", gz=True))
    rows.append(_named(DATA / "investor_forward.csv", "Investor forward record", "Date",
                       "forward method record"))
    rows.append(_named(DATA / "snapshot_ledger.csv.gz", "Snapshot ledger", "known_at",
                       "point-in-time scan record", gz=True))
    rows.append(_named(DATA / "news_archive.csv.gz", "News headline archive", "published",
                       "dated headlines (context only)", gz=True))
    rows.append(_named(DATA / "wisesheets_recent_facts.csv.gz", "Wisesheets as-reported facts",
                       "period_end", "recent as-reported facts", gz=True))
    rows.append(_whole_market())
    rows.append(_saved_scans())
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
        series = d[col]
        if pd.api.types.is_numeric_dtype(series):
            filled = int(pd.to_numeric(series, errors="coerce").notna().sum())
        else:
            text = series.astype(str).str.strip()
            filled = int((~text.isin(["", "nan", "None", "N/A", "NO FILINGS"])).sum())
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
             "`Newest` is the newest date inside the saved data, not the file change time. When "
             "a file has no date field, the table says `save date` or `current list`.", "",
             "## Saved sources", "",
             "| Source | Files | Rows or names | Newest data date | Used for |",
             "|---|---|---:|---|---|"]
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
              "rate for the signals a user picks, so a thin signal is not hidden.", "",
              "## What this page does not cover", "",
              "- SEC company facts cache is not saved in git. A fresh GitHub runner starts "
              "with no cache and warms the limit set in the biweekly workflow.",
              "- On-demand caches (single-stock news, Tavily, Gemini briefs, segments) are not "
              "bulk data. They are looked up only when you open that stock.",
              "- Macro data (FRED) is fetched live when the page opens; it is not a saved table.",
              "- The safe-buy research check still has no proven edge. Scores and ranks are "
              "rankings of today's saved list, not a promise of profit.", ""]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    return REPORT


def check() -> tuple[bool, str]:
    """A core source must not be empty. Optional ones are reported, not failed."""
    sources = cache_sources().set_index("Source")
    problems = []
    for label, floor in (("Yahoo daily prices", 200),
                         ("Saved panel (S&P 500)", 1000)):
        got = int(sources.loc[label, "Names"]) if label in sources.index else 0
        if got < floor:
            problems.append(f"{label}: {got}, expected at least {floor}")
    # The SEC filing cache is not saved in git. A fresh checkout has none, so a
    # zero count there is a missing live fetch, not a failed data source.
    if "SEC company facts cache (not in git)" in sources.index:
        got = int(sources.loc["SEC company facts cache (not in git)", "Names"])
        if 0 < got < 50:
            problems.append(f"SEC company facts: {got}, expected at least 50")
    if problems:
        return False, "; ".join(problems)
    fill = panel_fill()
    thin = fill.loc[fill["Filled %"] < 30, "Signal"].tolist() if not fill.empty else []
    detail = (f"{int(sources.loc['Yahoo daily prices', 'Names'])} Yahoo names, "
              f"{int(sources.loc['SEC company facts cache (not in git)', 'Names'])} SEC files, "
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
    main()
