#!/usr/bin/env python3
"""Where every saved byte goes, and how a file lands on disk without a tear.

Two jobs, because they are one subject:

1. **`save_csv`, `save_bytes`, `save_text`, `save_parquet`** write a file through
   a `.part` copy and rename it onto the real name. A process killed mid-write
   then leaves the old file in place, or leaves a `.part` that nothing reads. A
   half-written CSV that every later run trusts is the fault these helpers stop;
   each fetch tool used to call `to_csv` straight onto the live name.

2. **`main`** reads `cache/` and `data/` and prints one table: every source, how
   many files it left, how many bytes, the oldest and newest file, and the day a
   saved file is treated as stale. It writes `reports/data_inventory.md` with the
   same table and one line per source that says what the file holds and which
   tool writes it. The point is to be able to compile our own source without
   guessing what a stray file is.

It runs offline. It downloads nothing and prints no key.

Usage:
    python3 tools/source_inventory.py            # table on screen, and the report
    python3 tools/source_inventory.py --json     # the table as JSON, no report
    python3 tools/source_inventory.py --stale    # only the groups that are late
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
DATA = ROOT / "data"
REPORT = ROOT / "reports" / "data_inventory.md"


# ------------------------------------------------------------------ saving
def save_bytes(data: bytes, path: Path) -> None:
    """Write bytes through `.part`, then rename. The old file survives a kill."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def save_text(text: str, path: Path) -> None:
    save_bytes(text.encode("utf-8"), path)


def save_csv(frame, path: Path, **kwargs) -> None:
    """Write a frame the same way. `compression=` must be passed for a .gz name:
    a `.part` suffix hides the extension from pandas, so gzip is not inferred."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    frame.to_csv(tmp, **kwargs)
    os.replace(tmp, path)


def save_parquet(frame, path: Path, **kwargs) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    frame.to_parquet(tmp, **kwargs)
    os.replace(tmp, path)


# --------------------------------------------------------------- inventory
# (group, file name pattern, what the file holds, which tool writes it,
#  days a saved file is still treated as fresh; None means "never expires")
SOURCES: list[tuple[str, str, str, str, int | None]] = [
    ("yahoo prices", r"^daily_.+\.csv$",
     "Daily split- and dividend-adjusted close for one ticker, from Yahoo.",
     "tools/fetch_prices.py, fetch_delisted.py, fetch_index_prices.py, "
     "fetch_midcap.py, fetch_sp500data.py", None),
    ("tiingo prices", r"^tiingo2_.+\.csv$",
     "Daily adjusted close for a delisted ticker, from Tiingo.",
     "tools/tiingo_worker.py, tools/prefetch_tiingo.py", None),
    ("nasdaq prices", r"^nasdaq_.+\.csv$",
     "Daily split-adjusted close with no dividend adjustment, from Nasdaq.",
     "tools/fetch_nasdaq.py", None),
    ("twelve data prices", r"^td_.+\.csv$",
     "Recent daily close, from Twelve Data. A check on the other sources.",
     "tools/fetch_twelvedata.py", None),
    ("wiki prices", r"^wiki_.+\.csv$",
     "Daily close from the frozen WIKI archive, 1962 to 2018-03-27.",
     "tools/import_wiki.py", None),
    ("wayback prices", r"^wayback_.+\.csv$",
     "Close recovered from archived Yahoo CSV snapshots. A test, not a build input.",
     "tools/fetch_wayback_prices.py", None),
    ("split factors", r"^split_factors\.parquet$",
     "Cumulative split factor per CIK and date span, so an as-filed share count "
     "meets a split-adjusted price.",
     "tools/fetch_splits.py", None),
    ("companyfacts", r"^facts_\d+\.json(\.date)?$",
     "Every XBRL fact the SEC holds for one company: one JSON per CIK, plus a "
     ".date sidecar that records when it was fetched. The count is files, so it "
     "is about twice the number of companies.",
     "tools/fetch_companyfacts.py (through sec_get)", 7),
    ("hugging face facts", r"^hf_(slim|wide)\.parquet$",
     "Raw facts and annual statements with filed dates, from the ZipLime dataset.",
     "tools/hf_facts.py", None),
    ("sec data sets", r"^dera(/.*|_annual\.csv)$",
     "SEC quarterly XBRL data sets, and the annual table read from them.",
     "tools/dera_build.py", None),
    ("sec submissions", r"^(CIK\d+-submissions-\d+|sub(_sic)?_\d+)\.json(\.date)?$",
     "The SEC submissions history for one filer: every form, its date and accession."
     " `sub_sic_<cik>` is the same file with the SIC code list in it.",
     "tools/filing_events.py, fix_shell_ciks.py, match_sp600_ciks.py (through sec_get)", 7),
    ("sec cik list", r"^(cik-lookup-data\.txt|company_tickers.*\.json(\.date)?)$",
     "Every CIK with its name, and the ticker-to-CIK map.",
     "tools/fix_shell_ciks.py, tools/fetch_membership.py", 1),
    ("sec full text search", r"^companysearch_.*\.xml(\.date)?$",
     "Saved EDGAR full-text search pages, used to find an old company name.",
     "tools/fix_shell_ciks.py, tools/fix_holding_ciks.py", None),
    ("cik candidates", r"^(sp600_cik_candidates|shell_cik_candidates|shell_cik_map|"
     r"cik_fill.*|missing_ciks|cik_history)\.csv$",
     "Candidate CIK matches with the evidence for each one, the shell-to-operating "
     "map, and the names with no membership CIK at all.",
     "tools/match_sp600_ciks.py, fix_shell_ciks.py, fix_cik_history.py, missing_prices.py",
     None),
    ("holding map", r"^holding_cik_map\.csv$",
     "A registration shell's CIK and the operating CIK that filed the annual "
     "reports, with the evidence for each pairing.",
     "tools/fix_shell_ciks.py, tools/fix_holding_ciks.py", None),
    ("news links", r"^news_.*\.json$",
     "Headline links for one symbol. Rebuilt in a day.",
     "tools/news_links.py", 1),
    ("scan logs", r"^(scans/.*|scans?|scan_archive|scan_diff)(_.*)?\.(csv|json)?(\.gz)?$",
     "One saved scan, plus `scans/index.csv`, for the day-to-day change report.",
     "tools/scan_archive.py, tools/scan_diff.py", None),
    ("sell log", r"^sell_log\.csv$",
     "The sell rule output: date, ticker, price and the action it named.",
     "tools/sell_rules.py", None),
    ("wayback test", r"^wayback_test\.json$",
     "The snapshot log of a Wayback price test: which copies were read and how "
     "many days each one held.",
     "tools/fetch_wayback_prices.py", None),
    ("fetch state", r"^(nasdaq_bad|tiingo_bad|missing_prices)\.(txt|csv)$|"
     r"^(TIINGO_PROGRESS|tiingo_requests(_\d+-\d+-\d+)?|tiingo_calls(_\d+-\d+)?)"
     r"\.(txt|json|log)$|^tiingo_status\.\w+$",
     "What is blocked, what was used this hour and this day, and which names still "
     "have no price. Not data: logs of the fetchers.",
     "tools/fetch_nasdaq.py, tools/tiingo_worker.py, tools/missing_prices.py", None),
    ("data: membership", r"^(sp500_membership.*|sp400_membership|sp600_membership.*|"
     r"membership_changes|ticker_changes)\.csv$",
     "Who was in an index, from the day they joined to the day they left.",
     "tools/fetch_membership.py, fetch_midcap.py, fetch_sp600.py, "
     "fetch_membership_changes.py", 1),
    ("data: panel", r"^(panel|panel_mid|panel_sp600)\.csv$",
     "One row per company-year, after every signal is computed. The build output.",
     "tools/build_panel.py, build_panel_mid.py, build_panel.py --members", None),
    ("data: factors", r"^(factors|sectors)\.csv$",
     "Fama/French monthly factors, and the sector of each ticker.",
     "tools/fetch_factors.py, tools/fetch_membership.py", None),
    ("data: insider", r"^insider_monthly\.csv\.gz$",
     "Open-market insider buys and sells per ticker and month.",
     "tools/fetch_insider.py", None),
    ("data: short interest", r"^short_interest\.csv\.gz$",
     "Shares sold short, days to cover and the change, per settlement date.",
     "tools/fetch_short_interest.py", None),
    ("data: state", r"^(insider_done|last_update|cik_build_done)\.txt$",
     "Which quarter a download reached, and the date of the last refresh.",
     "tools/fetch_insider.py, tools/refresh_sources.py", None),
    ("data: index names", r"^index_names\.csv$",
     "The index name of each ticker, so a screen can group by index.",
     "tools/fetch_membership_changes.py", None),
    ("data: frames panel", r"^panel_frames\.csv$",
     "The older panel, built from the SEC frames endpoint, kept so the two can be "
     "compared.",
     "an older run of tools/build_panel.py", None),
    ("data: record", r"^(record|figures|figures_sources)\.json$",
     "The frozen record and the headline numbers, with the file each came from.",
     "tools/record_report.py, tools/build_figures.py", None),
    ("orphan date stamp", r"^sub(_sic)?_\d+\.date$",
     "A freshness stamp whose JSON is gone. sec_get refetches when the file is "
     "missing, so these can be deleted.",
     "tools/filing_events.py, fix_shell_ciks.py, match_sp600_ciks.py", None),
    ("temporary write", r".*\.part$",
     "A file a killed process never finished. Not data: safe to delete.",
     "(any tool, on a kill)", None),
]


def classify(name: str) -> tuple[str, str, str, int | None]:
    for group, pattern, holds, writer, days in SOURCES:
        if re.search(pattern, name):
            return group, holds, writer, days
    return "unclassified", "", "", None


def scan(folder: Path, sizes: bool = True) -> dict[str, dict]:
    """One entry per group: count, bytes, oldest and newest file name."""
    out: dict[str, dict] = {}
    if not folder.exists():
        return out
    for name in os.listdir(folder):
        path = folder / name
        try:
            if path.is_dir():
                # A nested cache (cache/dera) is one group, walked one level.
                for sub in path.rglob("*"):
                    if sub.is_file():
                        # Classify on the path inside the cache, not on the bare
                        # file name: cache/dera/2011q1.zip must match the pattern
                        # `dera/...`, and a bare `2011q1.zip` matches nothing.
                        _add(out, f"{name}/{sub.name}", sub, sizes, f"{name}/{sub.name}")
                continue
            _add(out, name, path, sizes, name)
        except OSError:
            continue
    return out


def _add(out: dict, name: str, path: Path, sizes: bool, shown: str) -> None:
    group, holds, writer, days = classify(name)
    slot = out.setdefault(group, {"count": 0, "bytes": 0, "newest": ("", 0.0),
                                  "oldest": ("", 9e18), "holds": holds,
                                  "writer": writer, "days": days})
    slot["count"] += 1
    try:
        st = path.stat()
    except OSError:
        return
    if sizes:
        slot["bytes"] += st.st_size
    if st.st_mtime > slot["newest"][1]:
        slot["newest"] = (shown, st.st_mtime)
    if st.st_mtime < slot["oldest"][1]:
        slot["oldest"] = (shown, st.st_mtime)


def human(n: int) -> str:
    for unit, cut in (("GB", 1e9), ("MB", 1e6), ("KB", 1e3)):
        if n >= cut:
            return f"{n / cut:.1f} {unit}"
    return f"{n} B"


def day(stamp: float) -> str:
    return dt.datetime.fromtimestamp(stamp).date().isoformat()


def table(rows: dict[str, dict]) -> list[str]:
    order = sorted(rows.items(), key=lambda kv: -kv[1]["count"])
    lines = ["| Source | Files | Size | Oldest file | Newest file | Stale after |",
             "|---|---|---|---|---|---|"]
    for group, v in order:
        stale = "never" if v["days"] is None else f"{v['days']} day(s)"
        lines.append(f"| {group} | {v['count']:,} | {human(v['bytes'])} | "
                     f"{day(v['oldest'][1])} | {day(v['newest'][1])} | {stale} |")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="print JSON, write no report")
    ap.add_argument("--stale", action="store_true",
                    help="only the named sources whose newest file is older than its rule")
    args = ap.parse_args()

    cache = scan(CACHE)
    data = scan(DATA)
    today = dt.date.today()
    for rows in (cache, data):
        for v in rows.values():
            if v["days"] is None or not v["count"]:
                v["late"] = False
                continue
            age = (today - dt.date.fromtimestamp(v["newest"][1])).days
            v["late"] = age > v["days"]
            v["age"] = age

    if args.json:
        print(json.dumps({"cache": {k: {kk: vv for kk, vv in v.items() if kk != "newest"}
                                    for k, v in cache.items()},
                          "data": {k: {kk: vv for kk, vv in v.items() if kk != "newest"}
                                   for k, v in data.items()}}, indent=2, default=str))
        return 0

    total_files = sum(v["count"] for v in cache.values())
    total_bytes = sum(v["bytes"] for v in cache.values())
    late = [f"{k} ({v['age']} days)" for rows in (cache, data) for k, v in rows.items()
            if v.get("late")]
    print(f"cache/: {total_files:,} files, {human(total_bytes)}")
    print(f"data/:  {sum(v['count'] for v in data.values()):,} files, "
          f"{human(sum(v['bytes'] for v in data.values()))}")
    print(f"named sources: {len(SOURCES)}; unclassified files: "
          f"{cache.get('unclassified', {}).get('count', 0) + data.get('unclassified', {}).get('count', 0)}")
    print(f"late: {', '.join(late) if late else 'none'}")
    if args.stale:
        return 0

    lines = ["# What we hold, and who wrote it", "",
             f"Written {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC by "
             "`tools/source_inventory.py`. Offline: it reads the folders and downloads "
             "nothing.", "",
             f"`cache/` holds {total_files:,} files, {human(total_bytes)}. `data/` holds "
             f"{sum(v['count'] for v in data.values()):,} files, "
             f"{human(sum(v['bytes'] for v in data.values()))}.", "",
             "A group is named by a file pattern, so a new file lands in a known place. "
             "\"Stale after\" is the age at which the tool that reads it asks for a fresh "
             "copy; `never` means the file is a finished history that cannot change.", ""]
    lines += table(cache)
    lines += ["", "## `data/`: the files a build reads", ""]
    lines += table(data)
    lines += ["", "## What each source holds", ""]
    for group, v in sorted(cache.items(), key=lambda kv: -kv[1]["count"]):
        if group == "unclassified":
            continue
        lines.append(f"- **{group}** (`{dict((g, p) for g, p, _, _, _ in SOURCES)[group]}`): "
                     f"{v['holds']} Written by {v['writer']}.")
    for group, v in sorted(data.items(), key=lambda kv: -kv[1]["count"]):
        if group == "unclassified" or group in cache:
            continue
        lines.append(f"- **{group}** (`data/`): {v['holds']} Written by {v['writer']}.")
    stray = cache.get("unclassified", {}).get("count", 0)
    if stray:
        names = sorted(n for n in os.listdir(CACHE) if classify(n)[0] == "unclassified")
        lines += ["", f"## {stray} files with no pattern yet", "",
                  "These are real files that no rule names, so a reader cannot tell what "
                  "they are from the name alone. The first 30:", "",
                  "```", *names[:30], "```"]
    lines += ["", "## Empty on purpose", "",
              "`cache/*.part` is a write that a kill cut short. A tool overwrites it on the "
              "next run, and it must never be committed.", ""]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
