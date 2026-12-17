#!/usr/bin/env python3
"""Append-only snapshot ledger of what each saved scan saw.

The scan archive keeps every full scan. This ledger keeps the small, stable
history of the key fields for each name, with the time the app saw them. It is
the seed of a point-in-time record: later checks can ask what the screen showed
on a date without reading a whole scan file.

Nothing here changes a score, rank, bucket or buy zone.

    python tools/snapshot_ledger.py --all-scans
    python tools/snapshot_ledger.py --from-latest
    python tools/snapshot_ledger.py --check
"""
from __future__ import annotations

import argparse
import datetime
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SCANS = ROOT / "cache" / "scans"
LEDGER = DATA / "snapshot_ledger.csv.gz"
COLUMNS = [
    "known_at", "scan_file", "ticker", "cik", "composite_score", "status",
    "price", "safe_buy", "action", "forecaster", "evidence_coverage",
    "test_record", "latest_filing_date", "latest_filing_form",
]
MAP = {
    "ticker": "Ticker",
    "cik": "CIK",
    "composite_score": "Composite Score",
    "status": "Status",
    "price": "Price",
    "safe_buy": "Safe Buy / Stop",
    "action": "Action",
    "forecaster": "Forecaster",
    "evidence_coverage": "Evidence Coverage %",
    "test_record": "Test Record",
    "latest_filing_date": "Latest Filing Date",
    "latest_filing_form": "Latest Filing Form",
}


def _read_ledger(path: Path | None = None) -> pd.DataFrame:
    path = Path(path) if path else LEDGER
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    try:
        d = pd.read_csv(path, dtype=str, keep_default_na=False)
    except Exception:
        return pd.DataFrame(columns=COLUMNS)
    for col in COLUMNS:
        if col not in d.columns:
            d[col] = ""
    return d[COLUMNS]


def _write_ledger(frame: pd.DataFrame, path: Path | None = None) -> None:
    path = Path(path) if path else LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    frame.reindex(columns=COLUMNS).to_csv(tmp, index=False, compression="gzip")
    tmp.replace(path)


def append_scan(scan_path: Path, known_at: str | None = None,
                ledger_path: Path | None = None) -> int:
    """Add one scan's rows to the ledger. A scan already added is skipped."""
    scan_path = Path(scan_path)
    if not scan_path.exists():
        return 0
    try:
        d = pd.read_csv(scan_path, dtype={"Ticker": str}, keep_default_na=False, na_values=[""])
    except Exception:
        return 0
    if d.empty or "Ticker" not in d.columns:
        return 0
    ledger = _read_ledger(ledger_path)
    scan_file = scan_path.name
    have = set(zip(ledger["scan_file"].astype(str), ledger["ticker"].astype(str).str.upper()))
    when = known_at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    new_rows = []
    for _, row in d.iterrows():
        ticker = str(row.get("Ticker", "") or "").strip().upper()
        if not ticker or ticker.lower() == "nan":
            continue
        if (scan_file, ticker) in have:
            continue
        rec = {"known_at": when, "scan_file": scan_file, "ticker": ticker}
        for out_col, src in MAP.items():
            if out_col == "ticker":
                continue
            val = row.get(src, "")
            if pd.isna(val):
                val = ""
            if out_col == "cik" and str(val).strip():
                try:
                    val = str(int(float(val))).zfill(10)
                except (TypeError, ValueError):
                    pass
            rec[out_col] = str(val).strip()
        new_rows.append(rec)
        have.add((scan_file, ticker))
    if not new_rows:
        return 0
    out = pd.concat([ledger, pd.DataFrame(new_rows)], ignore_index=True)
    _write_ledger(out, ledger_path)
    return len(new_rows)


def _known_at(row) -> str | None:
    """The index timestamp as text, or None when it is missing."""
    value = row.get("saved_utc", "")
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def append_all_scans(scans_dir: Path | None = None, ledger_path: Path | None = None) -> dict:
    folder = Path(scans_dir) if scans_dir else SCANS
    index_path = folder / "index.csv"
    if not index_path.exists():
        return {"scans": 0, "rows": 0}
    try:
        idx = pd.read_csv(index_path)
    except Exception:
        return {"scans": 0, "rows": 0}
    if idx.empty or "file" not in idx.columns:
        return {"scans": 0, "rows": 0}
    if "saved_utc" in idx.columns:
        idx = idx.sort_values("saved_utc")
    scans, rows = 0, 0
    for _, r in idx.iterrows():
        path = folder / str(r["file"])
        if not path.exists():
            continue
        known = _known_at(r)
        added = append_scan(path, known_at=known, ledger_path=ledger_path)
        scans += 1
        rows += added
    return {"scans": scans, "rows": rows}


def append_latest(scans_dir: Path | None = None, ledger_path: Path | None = None) -> int:
    folder = Path(scans_dir) if scans_dir else SCANS
    index_path = folder / "index.csv"
    if not index_path.exists():
        return 0
    try:
        idx = pd.read_csv(index_path)
    except Exception:
        return 0
    if idx.empty or "file" not in idx.columns:
        return 0
    if "saved_utc" in idx.columns:
        idx = idx.sort_values("saved_utc")
    r = idx.iloc[-1]
    path = folder / str(r["file"])
    known = _known_at(r)
    return append_scan(path, known_at=known, ledger_path=ledger_path)


def self_check() -> bool:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        scan = base / "scan.csv.gz"
        pd.DataFrame([
            {"Ticker": "AAA", "CIK": "0000000001", "Composite Score": 55.5,
             "Status": "Wait", "Price": 10.0, "Safe Buy / Stop": 9.0,
             "Action": "Hold", "Forecaster": "Mixed", "Evidence Coverage %": 80.0,
             "Test Record": "5P/2M/1F+8NA", "Latest Filing Date": "2026-11-01",
             "Latest Filing Form": "10-Q"},
            {"Ticker": "BBB", "CIK": "0000000002", "Composite Score": 40.0,
             "Status": "Tactical", "Price": 5.0, "Safe Buy / Stop": "",
             "Action": "Hold", "Forecaster": "Mixed", "Evidence Coverage %": 50.0,
             "Test Record": "2P/1M/2F+11NA", "Latest Filing Date": "",
             "Latest Filing Form": ""},
        ]).to_csv(scan, index=False, compression="gzip")
        ledger = base / "ledger.csv.gz"
        assert append_scan(scan, known_at="2026-12-16T00:00:00Z", ledger_path=ledger) == 2
        assert append_scan(scan, known_at="2026-12-16T00:00:00Z", ledger_path=ledger) == 0
        got = _read_ledger(ledger)
        assert len(got) == 2 and list(got.columns) == COLUMNS
        assert got.loc[got["ticker"] == "AAA", "composite_score"].iloc[0] == "55.5"
        assert got.loc[got["ticker"] == "BBB", "safe_buy"].iloc[0] == ""
        assert got["known_at"].iloc[0] == "2026-12-16T00:00:00Z"
        # An index row with no timestamp must not stamp the text "nan".
        folder = base / "scans"
        folder.mkdir()
        pd.DataFrame([{"Ticker": "AAA", "Composite Score": 55.5, "Status": "Wait"}
                      ]).to_csv(folder / "scan.csv.gz", index=False, compression="gzip")
        pd.DataFrame([{"saved_utc": "", "slot": "slot1", "file": "scan.csv.gz"}
                      ]).to_csv(folder / "index.csv", index=False)
        ledger2 = base / "ledger2.csv.gz"
        assert append_all_scans(scans_dir=folder, ledger_path=ledger2)["rows"] == 1
        got2 = _read_ledger(ledger2)
        assert got2["known_at"].iloc[0] != "nan"
        assert got2["known_at"].iloc[0].endswith("Z")
    print("snapshot_ledger: all offline cases pass")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all-scans", action="store_true", help="add every saved scan")
    ap.add_argument("--from-latest", action="store_true", help="add the newest saved scan")
    ap.add_argument("--check", action="store_true", help="run offline self-tests")
    args = ap.parse_args()
    if args.check:
        return 0 if self_check() else 1
    if args.all_scans:
        got = append_all_scans()
        print(f"snapshot ledger: {got['scans']} scans read, {got['rows']} rows added")
        return 0
    if args.from_latest:
        added = append_latest()
        print(f"snapshot ledger: {added} rows added from the newest scan")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
