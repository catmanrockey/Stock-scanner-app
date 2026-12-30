#!/usr/bin/env python3
"""Keep every scan, whole, so a later backtest can see what the screen saw.

The scan log (cache/scan_log.csv) keeps the first row per name and day. That is
enough to score alerts, but it is not enough to check a method later: the first
run of a day is only one slice of about 1,500 names, and it does not hold every
number the screen showed.

This tool writes one compressed file per run under cache/scans, plus a one-line
index. Nothing is overwritten: a second run in the same second gets a suffix.

    python tools/scan_archive.py           # show what is saved
    python tools/scan_archive.py --check   # fail if the archive is unreadable

The app calls save_scan() after a scheduled scan and after a manual save.
"""
from __future__ import annotations

import datetime
import sys
from pathlib import Path

import pandas as pd

from quality_status import apply_quality_status, with_risk_columns

ROOT = Path(__file__).resolve().parent.parent
SCANS = ROOT / "cache" / "scans"
INDEX = SCANS / "index.csv"
REPORT = ROOT / "reports" / "scans.md"
INDEX_COLUMNS = ["saved_utc", "slot", "names", "buy_zone", "median_score", "file", "bytes"]


def _scalar_columns(df: pd.DataFrame) -> list[str]:
    """Columns a CSV can hold. A list column (Fair Value Methods) is left out."""
    keep = []
    for col in df.columns:
        sample = df[col].dropna()
        if sample.empty:
            keep.append(col)
            continue
        if isinstance(sample.iloc[0], (list, tuple, dict, set)):
            continue
        keep.append(col)
    return keep


def save_scan(df: pd.DataFrame, slot: str = "manual",
              when: datetime.datetime | None = None,
              folder: Path | None = None) -> Path:
    """Write one scan in full. Returns the new file. Raises on an empty frame."""
    if df is None or len(df) == 0:
        raise ValueError("nothing to save: the scan frame is empty")
    # Save and count only statuses that pass the current buy guard. Keep the
    # risk inputs as scalar columns so a later rebuild uses the same rule.
    df = with_risk_columns(apply_quality_status(df))
    when = when or datetime.datetime.now(datetime.timezone.utc)
    folder = folder or SCANS
    folder.mkdir(parents=True, exist_ok=True)

    out = df[_scalar_columns(df)].copy()
    # Re-saving a frame that came from the archive already has these columns.
    for col in ("saved_utc", "slot"):
        if col in out.columns:
            out = out.drop(columns=[col])
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            # Four decimals is far more than a backtest needs and keeps the
            # file small. The live screen still shows its own precision.
            out[col] = out[col].round(4)
    stamp = when.strftime("%Y-%m-%d_%H%M%S")
    out.insert(0, "slot", slot)
    out.insert(0, "saved_utc", when.strftime("%Y-%m-%dT%H:%M:%SZ"))

    path = folder / f"{stamp}_{slot}.csv.gz"
    n = 2
    while path.exists():
        path = folder / f"{stamp}_{slot}_{n}.csv.gz"
        n += 1
    out.to_csv(path, index=False, compression="gzip")

    status = df.get("Status", pd.Series(dtype=str)).astype(str)
    score = pd.to_numeric(df.get("Composite Score", pd.Series(dtype=float)), errors="coerce")
    row = {
        "saved_utc": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "slot": slot,
        "names": int(len(out)),
        "buy_zone": int(status.str.strip().str.upper().eq("IN BUY ZONE").sum()),
        "median_score": round(float(score.median()), 1) if score.notna().any() else "",
        "file": path.name,
        "bytes": int(path.stat().st_size),
    }
    # A broken index must stop the save. Appending to it would write a new file
    # that no reader can trust, and the history would be lost for good.
    index = (folder or SCANS) / "index.csv"
    old = read_index(folder)
    new = pd.concat([old, pd.DataFrame([row])], ignore_index=True)
    index.parent.mkdir(parents=True, exist_ok=True)
    new.to_csv(index, index=False)
    return path


class BadIndex(RuntimeError):
    """The index file exists but is not a scan index. Never overwrite it."""


def read_index(folder: Path | None = None) -> pd.DataFrame:
    path = (folder or SCANS) / "index.csv"
    if not path.exists():
        return pd.DataFrame(columns=INDEX_COLUMNS)
    try:
        got = pd.read_csv(path)
    except Exception as exc:
        raise BadIndex(f"{path.name} will not read: {type(exc).__name__}") from exc
    missing = [c for c in INDEX_COLUMNS if c not in got.columns]
    if missing:
        raise BadIndex(f"{path.name} has no {', '.join(missing)} column")
    return got


def write_report(folder: Path | None = None) -> Path:
    """A short page a person can read: what is saved, newest first."""
    try:
        index = read_index(folder)
    except BadIndex as exc:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text("# Saved scans\n\nThe index will not read: " + str(exc) +
                          "\n\nNo scan can be listed until it is fixed. The saved files "
                          "themselves are not touched by this page.\n")
        return REPORT
    lines = ["# Saved scans", "",
             "Every scan is kept in full under `cache/scans`, one compressed file per run.",
             "The scan log keeps the first row per name and day; this keeps every run, with "
             "every number the screen showed. Nothing here is edited or filled in.", ""]
    if index.empty:
        lines.append("No scan is saved yet. A scheduled scan or the save button writes one.")
    else:
        total = int(pd.to_numeric(index["bytes"], errors="coerce").fillna(0).sum())
        noun = "scan" if len(index) == 1 else "scans"
        size = f"{total / 1_048_576:.1f} MB" if total >= 1_048_576 else f"{total / 1024:.0f} KB"
        lines += [f"{len(index)} {noun} saved, {size} in total. "
                  f"Newest: {index['saved_utc'].iloc[-1]}.", "",
                  "| Saved (UTC) | Run | Names | In buy zone (current guard) | Median score | File |",
                  "|---|---|---|---|---|---|"]
        for _, r in index.tail(40).iloc[::-1].iterrows():
            n_buy = r["buy_zone"]
            try:
                saved = pd.read_csv((folder or SCANS) / str(r["file"]),
                                    keep_default_na=False, na_values=[""])
                guarded = apply_quality_status(saved)
                n_buy = int(guarded["Status"].astype(str).str.strip().str.upper()
                            .eq("IN BUY ZONE").sum())
            except Exception:
                pass
            lines.append(f"| {r['saved_utc']} | {r['slot']} | {r['names']} | "
                         f"{n_buy} | {r['median_score']} | `{r['file']}` |")
        lines += ["", "Older rows are in `cache/scans/index.csv`. A scan is never overwritten.",
                  "", "These files are for reference and for backtests. They are not a promise "
                  "that a method works: read `reports/record.md` first."]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    return REPORT


def check(folder: Path | None = None) -> tuple[bool, str]:
    """Every index row must point at a readable file with the same row count."""
    try:
        index = read_index(folder)
    except BadIndex as exc:
        return False, str(exc)
    if index.empty:
        return True, "no scans saved yet, so there is nothing to check"
    folder = folder or SCANS
    bad = []
    for _, r in index.iterrows():
        path = folder / str(r["file"])
        if not path.exists():
            bad.append(f"{r['file']} is gone")
            continue
        try:
            rows = len(pd.read_csv(path))
        except Exception as exc:
            bad.append(f"{r['file']} will not read: {type(exc).__name__}")
            continue
        if rows != int(r["names"]):
            bad.append(f"{r['file']} holds {rows} rows, index says {int(r['names'])}")
    if bad:
        return False, "; ".join(bad[:4])
    noun = "scan" if len(index) == 1 else "scans"
    return True, f"{len(index)} {noun}, all readable, row counts match"


def main() -> None:
    if "--check" in sys.argv:
        ok, message = check()
        print(("PASS " if ok else "FAIL ") + message)
        raise SystemExit(0 if ok else 1)
    index = read_index()
    if index.empty:
        print("No scans saved yet. Run a scan, or use the save button in the app.")
        return
    total = int(pd.to_numeric(index["bytes"], errors="coerce").fillna(0).sum())
    noun = "scan" if len(index) == 1 else "scans"
    size = f"{total / 1_048_576:.1f} MB" if total >= 1_048_576 else f"{total / 1024:.0f} KB"
    print(f"{len(index)} {noun}, {size}")
    print(index.tail(5).to_string(index=False))
    print(f"report: {write_report().relative_to(ROOT)}")


if __name__ == "__main__":
    main()
