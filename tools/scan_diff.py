#!/usr/bin/env python3
"""Say what changed between the two most recent scans, and nothing else.

cache/scan_log.csv holds one row per name, day and scoring version. A person
who runs the screen every day cannot hold 500 rows in their head, so this
script compares the last two days and lists only the moves that matter:

- score moved 5 points or more
- status changed (for example "IN BUY ZONE" -> "Wait")
- bucket changed (Core Quality <-> Tactical / Cyclical)
- fair value gap moved 10 points or more
- price moved 5% or more
- a name is new, or a name is gone

Two kinds of mistake are easy here, so both are handled out loud:
1. Two runs on the same day, with different scoring versions, are one scan.
   The newest version wins, and the report says a version change happened.
2. A short test run after a full run is not the market dropping names. If the
   newer scan covers far fewer names, the report says so instead of calling
   hundreds of names "dropped".

Usage:
    python3 tools/scan_diff.py
    python3 tools/scan_diff.py --selftest     # no files touched

Writes reports/scan_changes.md.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from quality_status import apply_quality_status, enrich_from_archive

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "cache" / "scan_log.csv"
REPORT = ROOT / "reports" / "scan_changes.md"

SCORE_MOVE = 5.0      # points of composite score
GAP_MOVE = 10.0       # percentage points of fair value gap
PRICE_MOVE = 5.0      # percent of price
COVERAGE_WARN = 0.8   # newer scan under 80% of the older name count
MAX_ROWS = 150        # the report table stops here; the count still tells the truth


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Text columns as stripped text, number columns as numbers."""
    d = df.copy()
    for col in ("Date", "Ticker", "Status", "Bucket", "Version"):
        if col in d.columns:
            d[col] = d[col].astype(str).str.strip()
    for col in ("Rank", "Composite Score", "Price", "Fair Value", "Fair Value Gap %"):
        if col in d.columns:
            d[col] = pd.to_numeric(d[col], errors="coerce")
    return d


def _version_key(v):
    """Compare the version's numbers as numbers, so 2026.10 sorts after 2026.5."""
    nums = [int(x) for x in re.findall(r"\d+", str(v))]
    return tuple((nums + [0, 0, 0])[:3])


def collapse(df: pd.DataFrame) -> pd.DataFrame:
    """One row per name and day: the newest scoring version wins.

    The weekday job can score the same name twice in one day (a re-run, or a
    version bump). Counting both would show a change that never happened.
    """
    d = _clean(df)
    if d.empty or "Ticker" not in d.columns or "Date" not in d.columns:
        return d
    if "Version" in d.columns:
        d["_vk"] = d["Version"].map(_version_key)
        return (d.sort_values(["Date", "Ticker", "_vk"])
                .drop_duplicates(["Date", "Ticker"], keep="last")
                .drop(columns="_vk").reset_index(drop=True))
    return (d.sort_values(["Date", "Ticker"])
            .drop_duplicates(["Date", "Ticker"], keep="last")
            .reset_index(drop=True))


def last_two_days(path: Path | str = LOG) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(older, newer) scans, each one row per name.

    With fewer than two days in the log, the older frame is empty. The caller
    must say that a second day is needed; it must not compare a day to itself.
    """
    try:
        raw = pd.read_csv(path, dtype={"Date": str},
                          keep_default_na=False, na_values=[""])
    except FileNotFoundError:
        return pd.DataFrame(), pd.DataFrame()  # no scan log yet, so there is no day to compare
    except Exception as exc:
        # An empty pair here reads as "a second day is needed", which is wrong:
        # the log exists and will not read. Say which file and why.
        print(f"note: {Path(path).name} will not read as a scan log "
              f"({type(exc).__name__})", flush=True)
        return pd.DataFrame(), pd.DataFrame()
    d = collapse(raw)
    if d.empty or "Date" not in d.columns:
        return pd.DataFrame(), pd.DataFrame()
    # Compare guarded statuses with the same archived risk evidence as the app,
    # not raw labels that fail the current buy guard.
    d = apply_quality_status(enrich_from_archive(d))
    days = sorted(d["Date"].dropna().unique())
    if not days:
        return pd.DataFrame(), pd.DataFrame()
    newer = d[d["Date"] == days[-1]].reset_index(drop=True)
    if len(days) < 2:
        return pd.DataFrame(), newer
    # A short test run is not a full scan. When the day just before the newest
    # full scan holds fewer than 80% of its names, use the newest earlier full
    # day instead; otherwise every name in the full scan reads as a "New entry".
    older_day = days[-2]
    for candidate in reversed(days[:-1]):
        if len(d[d["Date"] == candidate]) >= COVERAGE_WARN * len(newer):
            older_day = candidate
            break
    older = d[d["Date"] == older_day].reset_index(drop=True)
    return older, newer


def _fmt(col: str, value) -> str:
    v = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if not np.isfinite(v):
        return "—"
    if col == "Price":
        return f"${v:,.2f}"
    if col == "Fair Value Gap %":
        return f"{v:+.1f}%"
    if col == "Composite Score":
        return f"{v:.1f}"
    return f"{v:,.2f}"


def compute_scan_diff(old_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    """The meaningful changes between two scans. Pure: no files, no network.

    Columns: Ticker, Change, From, To, Delta. Sorted by kind of change, then by
    the size of the move. An empty frame means nothing changed.
    """
    cols = ["Ticker", "Change", "From", "To", "Delta"]
    if old_df is None or new_df is None:
        return pd.DataFrame(columns=cols)
    old, new = _clean(old_df), _clean(new_df)
    if old.empty and new.empty:
        return pd.DataFrame(columns=cols)
    for frame in (old, new):
        # An empty answer and a broken input look the same on screen: one says
        # "nothing changed", the other is a bug. Never let the second pretend to
        # be the first.
        if "Ticker" not in frame.columns:
            raise ValueError("a scan frame has no Ticker column, so nothing can be compared")

    old = old.drop_duplicates("Ticker", keep="last").set_index("Ticker")
    new = new.drop_duplicates("Ticker", keep="last").set_index("Ticker")
    shared = old.index.intersection(new.index)

    rows: list[dict] = []
    rank = {"Status": 0, "Bucket": 1, "Score": 2, "Fair value gap": 3,
            "Price": 4, "New entry": 5, "Dropped": 6}

    def got(ticker, change, frm, to, numeric):
        rows.append({"Ticker": ticker, "Change": change, "From": frm, "To": to,
                     "_size": abs(numeric) if np.isfinite(numeric) else 0.0,
                     "_kind": rank.get(change, 9)})

    for t in shared:
        o, n = old.loc[t], new.loc[t]

        if "Status" in old.columns and "Status" in new.columns:
            if str(o.get("Status")) != str(n.get("Status")):
                got(t, "Status", str(o.get("Status")), str(n.get("Status")), np.nan)

        if "Bucket" in old.columns and "Bucket" in new.columns:
            if str(o.get("Bucket")) != str(n.get("Bucket")):
                got(t, "Bucket", str(o.get("Bucket")), str(n.get("Bucket")), np.nan)

        if "Composite Score" in old.columns and "Composite Score" in new.columns:
            a, b = pd.to_numeric(o.get("Composite Score"), errors="coerce"), \
                pd.to_numeric(n.get("Composite Score"), errors="coerce")
            if np.isfinite(a) and np.isfinite(b) and abs(b - a) >= SCORE_MOVE:
                got(t, "Score", _fmt("Composite Score", a), _fmt("Composite Score", b), b - a)

        if "Fair Value Gap %" in old.columns and "Fair Value Gap %" in new.columns:
            a, b = pd.to_numeric(o.get("Fair Value Gap %"), errors="coerce"), \
                pd.to_numeric(n.get("Fair Value Gap %"), errors="coerce")
            if np.isfinite(a) and np.isfinite(b) and abs(b - a) >= GAP_MOVE:
                got(t, "Fair value gap", _fmt("Fair Value Gap %", a),
                    _fmt("Fair Value Gap %", b), b - a)

        if "Price" in old.columns and "Price" in new.columns:
            a, b = pd.to_numeric(o.get("Price"), errors="coerce"), \
                pd.to_numeric(n.get("Price"), errors="coerce")
            if np.isfinite(a) and np.isfinite(b) and a > 0:
                move = (b / a - 1) * 100
                if abs(move) >= PRICE_MOVE:
                    got(t, "Price", _fmt("Price", a), _fmt("Price", b), move)

    for t in new.index.difference(old.index):
        got(t, "New entry", "—", str(new.loc[t].get("Status", "")), np.nan)
    for t in old.index.difference(new.index):
        got(t, "Dropped", str(old.loc[t].get("Status", "")), "—", np.nan)

    if not rows:
        return pd.DataFrame(columns=cols)

    out = pd.DataFrame(rows)
    out["Delta"] = [
        ("→" if r["Change"] in ("Status", "Bucket") else
         "＋" if r["Change"] == "New entry" else
         "−" if r["Change"] == "Dropped" else
         f"{r['_size']:+.1f} pts" if r["Change"] in ("Score", "Fair value gap") else
         f"{r['_size']:+.1f}%")
        for _, r in out.iterrows()
    ]
    out = out.sort_values(["_kind", "_size"], ascending=[True, False])
    return out[cols].reset_index(drop=True)


def _warnings(older: pd.DataFrame, newer: pd.DataFrame) -> list[str]:
    """Facts that change how the table should be read. Never a guess."""
    notes: list[str] = []
    if older.empty or newer.empty:
        return ["Only one scan day is in the log, so there is nothing to compare yet."]
    n_old, n_new = len(older), len(newer)
    if n_new < COVERAGE_WARN * n_old:
        notes.append(f"The newer scan covers {n_new:,} names against {n_old:,} before, so "
                     f"some names below are 'dropped' only because that run was smaller.")
    elif n_old < COVERAGE_WARN * n_new:
        notes.append(f"The older scan covers only {n_old:,} names against {n_new:,} now, so "
                     f"most names below are 'new' only because that run was smaller.")
    if "Ticker" in older.columns and "Ticker" in newer.columns:
        shared = len(set(older["Ticker"].astype(str)) & set(newer["Ticker"].astype(str)))
        smaller = min(n_old, n_new)
        if smaller and shared / smaller < COVERAGE_WARN:
            notes.append(f"The two scans share only {shared:,} of {smaller:,} names, so many "
                         "entries and exits come from a different scan list, not from a company "
                         "change.")
    v_old = sorted(older.get("Version", pd.Series(dtype=str)).dropna().unique(),
                   key=_version_key)
    v_new = sorted(newer.get("Version", pd.Series(dtype=str)).dropna().unique(),
                   key=_version_key)
    if v_old and v_new and set(v_old) != set(v_new):
        notes.append(f"The scoring version changed ({', '.join(map(str, v_old))} to "
                     f"{', '.join(map(str, v_new))}), so part of a score move is the new "
                     f"version, not the company.")
    return notes


def main() -> None:
    older, newer = last_two_days()
    today = pd.Timestamp.today().date().isoformat()
    lines = ["# What changed since the last scan", ""]

    if older.empty:
        day = newer["Date"].iloc[0] if len(newer) else "no day"
        lines += [f"Run {today}. The log holds one scan day ({day}).", "",
                  "A second day of scans is needed before a comparison means anything. "
                  "This file will fill in on its own after the next scan day.", ""]
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text("\n".join(lines))
        print(f"[WAIT] scan_changes: one scan day only ({day}); no comparison written.")
        return

    diff = compute_scan_diff(older, newer)
    d_old, d_new = older["Date"].iloc[0], newer["Date"].iloc[0]
    notes = _warnings(older, newer)
    counts = diff["Change"].value_counts().to_dict() if not diff.empty else {}

    lines += [f"Run {today}. {d_old} ({len(older):,} names) against {d_new} "
              f"({len(newer):,} names).", ""]
    if notes:
        lines += ["## Read this first", ""] + [f"- {n}" for n in notes] + [""]

    if diff.empty:
        lines += ["Nothing crossed a threshold: no score, status, bucket, fair value gap "
                  "or price move that matters.", ""]
    else:
        shown = diff if len(diff) <= MAX_ROWS else diff.head(MAX_ROWS)
        lines += [f"## {len(diff)} changes", "",
                  "| " + " | ".join(diff.columns) + " |",
                  "|" + "---|" * len(diff.columns)]
        lines += [f"| {r['Ticker']} | {r['Change']} | {r['From']} | {r['To']} | {r['Delta']} |"
                  for _, r in shown.iterrows()]
        if len(shown) < len(diff):
            lines += ["", f"The table shows the first {len(shown)} rows. {len(diff) - len(shown)} "
                          "more are in this file's count above and in the app."]
        lines += ["", "Count by kind: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) + ".", ""]

    lines += ["## What counts as a change", "",
              f"- Score moves of {SCORE_MOVE:.0f} points or more.",
              f"- Fair value gap moves of {GAP_MOVE:.0f} points or more.",
              f"- Price moves of {PRICE_MOVE:.0f}% or more.",
              "- A status or bucket change, a new name, or a name that left the scan.",
              "- Two scans on the same day count once, and the newest scoring version wins."]

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")

    if diff.empty:
        print(f"[OK] scan_changes: {len(older):,} names on {d_old} and {len(newer):,} on "
              f"{d_new}; nothing crossed a threshold.")
    else:
        print(f"[OK] scan_changes: {len(diff)} changes between {d_old} and {d_new} "
              f"({', '.join(f'{k} {v}' for k, v in sorted(counts.items()))}).")
    for note in notes:
        print(f"     note: {note}")
    print(f"     wrote {REPORT.relative_to(ROOT)}")


def _selftest() -> None:
    """A tiny pair of scans with known answers. No files, no network."""
    base = {
        "Ticker": ["AAA", "BBB", "CCC", "DDD", "EEE"],
        "Composite Score": [80.0, 70.0, 60.0, 50.0, 40.0],
        "Status": ["IN BUY ZONE", "IN BUY ZONE", "Wait", "Wait", "Cheap, but not Core Quality"],
        "Bucket": ["Core Quality"] * 4 + ["Tactical / Cyclical"],
        "Price": [100.0, 50.0, 25.0, 10.0, 5.0],
        "Fair Value Gap %": [20.0, 10.0, 0.0, -10.0, -20.0],
    }
    old = pd.DataFrame(base)
    new = old.copy()
    new.loc[0, "Composite Score"] = 86.0           # +6: must appear
    new.loc[1, "Composite Score"] = 74.0           # +4: must not
    new.loc[2, "Status"] = "IN BUY ZONE"           # status change
    new = new.drop(index=4)                         # EEE leaves the scan
    new = pd.concat([new, pd.DataFrame({
        "Ticker": ["FFF"], "Composite Score": [65.0], "Status": ["Wait"],
        "Bucket": ["Core Quality"], "Price": [12.0], "Fair Value Gap %": [5.0]})],
        ignore_index=True)                          # FFF joins the scan

    diff = compute_scan_diff(old, new)
    got = set(zip(diff["Ticker"], diff["Change"]))
    checks = [
        ("6-point score move appears", ("AAA", "Score") in got),
        ("4-point score move stays out", ("BBB", "Score") not in got),
        ("status change appears", ("CCC", "Status") in got),
        ("new name appears as New entry", ("FFF", "New entry") in got),
        ("dropped name appears as Dropped", ("EEE", "Dropped") in got),
        ("columns are exact", list(diff.columns) == ["Ticker", "Change", "From", "To", "Delta"]),
        ("no invented row for a name in both scans", len(diff[diff.Change == "Dropped"]) == 1),
    ]
    # Same-day duplicate with two versions: only the newer version may count.
    dup = pd.concat([
        pd.DataFrame({**{k: [v[0]] for k, v in base.items()}, "Date": ["2026-01-01"],
                      "Version": ["15T-1"]}),
        pd.DataFrame({**{k: [v[0]] for k, v in base.items()}, "Date": ["2026-01-01"],
                      "Version": ["16T-2"]}),
    ], ignore_index=True)
    dup.loc[1, "Composite Score"] = 99.0
    collapsed = collapse(dup)
    checks.append(("newest version wins for a duplicate day", len(collapsed) == 1
                   and float(collapsed.iloc[0]["Composite Score"]) == 99.0))
    checks.append(("empty diff returns empty frame with columns",
                   list(compute_scan_diff(old, old).columns) == ["Ticker", "Change", "From", "To", "Delta"]
                   and compute_scan_diff(old, old).empty))
    checks.append(("older smaller scan warns about new entries",
                   any("older scan covers only" in n for n in _warnings(old.iloc[:3], old))))

    fails = 0
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
        fails += 0 if ok else 1
    print(f"\n{len(checks) - fails}/{len(checks)} passed")
    if fails:
        raise SystemExit(1)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        _selftest()
    else:
        main()
