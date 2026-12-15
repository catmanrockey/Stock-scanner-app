#!/usr/bin/env python3
"""The whole-market deep scan: the 16-test audit over every name in the wide list.

`data/wide_screen.csv` holds every ticker the free data covers. This tool runs
the same deep audit as the index scan over that whole list in slices, keeps each
slice as a saved part, and merges the parts into one saved scan the app reads.

The audit reads one company's own SEC filing and its quote at a time, so the
full list takes hours. GitHub Actions runs the slices in parallel; each slice
saves its part every few names, so a failed or timed-out slice keeps what it
finished. Nothing is filled in: a name that gave no audit is counted as missing
and is never given a score.

Files:
    data/whole_market/parts/part_<n>.csv.gz   the audited names of slice n
    data/whole_market/parts/meta_<n>.json     slice counts, failures and time
    data/whole_market/status.json             slices seen, counts, time built
    data/whole_market_scan.csv.gz             merged scan, one row a ticker
    reports/whole_market.md                   what was covered, in plain words

Usage:
    python3 tools/whole_market.py --merge
    python3 tools/whole_market.py --status
    python3 tools/whole_market.py --check
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from scoring import TEST_NAMES  # noqa: E402

DATA = ROOT / "data"
REPORTS = ROOT / "reports"
WIDE = DATA / "wide_screen.csv"
PARTS = DATA / "whole_market" / "parts"
STATUS = DATA / "whole_market" / "status.json"
OUT = DATA / "whole_market_scan.csv.gz"
REPORT = REPORTS / "whole_market.md"
TEST_COLUMNS = [f"Test: {name}" for name in TEST_NAMES]
# Columns that hold a dict or a list. A CSV cannot keep them, and the audit
# already carries every score they feed. They are dropped, never turned into text.
NON_SCALAR = ("Test Breakdown", "Test Detail Breakdown", "Forecaster Breakdown",
              "Institutional Breakdown", "Quant Edge", "Fair Value Methods",
              "Growth Inputs", "_risk", "Quality Parts", "_fundamentals", "_ret_tail")


def universe(path: Path | None = None) -> pd.DataFrame:
    """Every ticker in the wide list, one row each, with its name and SEC CIK."""
    src = Path(path) if path else WIDE
    # keep_default_na=False: "NA" is a real Nasdaq ticker (Nano Labs), and the
    # default reader would turn it into a missing value and drop the row.
    d = pd.read_csv(src, dtype=str, keep_default_na=False)
    keep = [c for c in ("ticker", "name", "cik") if c in d.columns]
    d = d[keep].copy() if keep else pd.DataFrame(columns=["ticker", "name", "cik"])
    for c in ("ticker", "name", "cik"):
        if c not in d.columns:
            d[c] = ""
    d["ticker"] = (d["ticker"].fillna("").astype(str).str.strip().str.upper()
                   .str.replace(".", "-", regex=False))
    d["name"] = d["name"].fillna("").astype(str).str.strip()
    d["cik"] = (d["cik"].fillna("").astype(str).str.strip()
                .str.replace(r"\.0$", "", regex=True))
    d.loc[d["cik"].str.lower().eq("nan"), "cik"] = ""
    d = d[d["ticker"].ne("") & d["ticker"].str.lower().ne("nan")]
    d = d.drop_duplicates("ticker").sort_values("ticker").reset_index(drop=True)
    return d[["ticker", "name", "cik"]]


def slice_of(tickers: list[str], slice_no: int, slices: int) -> list[str]:
    """One slice of the list: every slices-th name, so each slice has a mix."""
    if slices < 1:
        raise ValueError("slices must be at least 1")
    if not 0 <= slice_no < slices:
        raise ValueError("slice_no must be below slices")
    return [t for i, t in enumerate(tickers) if i % slices == slice_no]


def flatten(rows) -> pd.DataFrame:
    """Audit rows with the 16 test points as plain numeric columns.

    The audit holds the test points in one dict. A CSV cannot store a dict, so
    each test becomes its own column `Test: <name>` with 0, 1 or 2 (blank when
    the test had no evidence). A dict or list column is dropped, never guessed.
    """
    records = rows.to_dict("records") if isinstance(rows, pd.DataFrame) else list(rows or [])
    flat = []
    for r in records:
        if not isinstance(r, dict):
            continue
        row = {}
        for k, v in r.items():
            if k in NON_SCALAR or isinstance(v, (dict, list, tuple, set)):
                continue
            row[k] = v
        tb = r.get("Test Breakdown") if isinstance(r.get("Test Breakdown"), dict) else {}
        for name in TEST_NAMES:
            v = tb.get(name)
            try:
                row[f"Test: {name}"] = float(v) if v is not None and v == v else np.nan
            except (TypeError, ValueError):
                row[f"Test: {name}"] = np.nan
        flat.append(row)
    if not flat:
        return pd.DataFrame(columns=TEST_COLUMNS)
    out = pd.DataFrame(flat)
    for c in TEST_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
        out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def save_part(rows, slice_no: int, total: int, done: int,
              failed: list[str] | None = None, finished: bool = False,
              parts_dir: Path | None = None) -> Path:
    """Save one slice's audited rows and its counts. Safe to call many times."""
    folder = Path(parts_dir) if parts_dir else PARTS
    folder.mkdir(parents=True, exist_ok=True)
    frame = flatten(rows)
    for c in frame.columns:
        if pd.api.types.is_float_dtype(frame[c]):
            frame[c] = frame[c].round(4)
    path = folder / f"part_{int(slice_no):02d}.csv.gz"
    tmp = folder / (path.name + ".part")
    frame.to_csv(tmp, index=False, compression="gzip")
    tmp.replace(path)
    meta = {
        "slice": int(slice_no),
        "total": int(total),
        "done": int(done),
        "audited": int(len(frame)),
        "failed": sorted(str(t) for t in (failed or [])),
        "finished": bool(finished),
        "saved_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    mpath = folder / f"meta_{int(slice_no):02d}.json"
    mtmp = folder / (mpath.name + ".part")
    mtmp.write_text(json.dumps(meta, indent=2) + "\n")
    mtmp.replace(mpath)
    return path


def read_parts(parts_dir: Path | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """(all saved part rows, all slice counts). A bad part is skipped, not fatal."""
    folder = Path(parts_dir) if parts_dir else PARTS
    frames, metas = [], []
    if not folder.exists():
        return pd.DataFrame(), []
    for p in sorted(folder.glob("part_*.csv.gz")):
        try:
            # keep_default_na=False with na_values=[""]: an empty cell is still
            # missing, but the real ticker "NA" (Nano Labs) stays a ticker.
            frames.append(pd.read_csv(p, keep_default_na=False, na_values=[""]))
        except (OSError, ValueError):
            continue
    for p in sorted(folder.glob("meta_*.json")):
        try:
            metas.append(json.loads(p.read_text()))
        except (OSError, ValueError):
            continue
    if not frames:
        return pd.DataFrame(), metas
    return pd.concat(frames, ignore_index=True, sort=False), metas


def missing_names(wide_path: Path | None = None,
                  parts_dir: Path | None = None) -> list[str]:
    """Tickers in the wide list that have no saved audit row yet, sorted."""
    uni = universe(wide_path)
    frame, _ = read_parts(parts_dir)
    have: set[str] = set()
    if not frame.empty and "Ticker" in frame.columns:
        have = set(frame["Ticker"].fillna("").astype(str).str.strip().str.upper())
    if not have and OUT.exists():
        try:
            back = pd.read_csv(OUT, usecols=["Ticker"], dtype=str)
            have = set(back["Ticker"].fillna("").astype(str).str.strip().str.upper())
        except (OSError, ValueError):
            pass
    return [t for t in uni["ticker"].tolist() if t and t not in have]


def add_rows(rows, failed: list[str] | None = None, parts_dir: Path | None = None,
             wide_path: Path | None = None) -> dict:
    """Add audited rows for missing names to the slice part that owns each name.

    A name's slice is its place in the sorted wide list modulo the slice count,
    the same rule the scan uses. So a later full scan replaces these rows in
    place instead of leaving a second, older copy behind.
    """
    folder = Path(parts_dir) if parts_dir else PARTS
    frame = flatten(rows)
    if frame.empty or "Ticker" not in frame.columns:
        return {"added": 0, "slices": []}
    frame = frame.copy()
    frame["Ticker"] = frame["Ticker"].fillna("").astype(str).str.strip().str.upper()
    frame = frame[frame["Ticker"].ne("") & frame["Ticker"].str.lower().ne("nan")]
    frame = frame.drop_duplicates("Ticker", keep="last")
    if frame.empty:
        return {"added": 0, "slices": []}
    for c in frame.columns:
        if pd.api.types.is_float_dtype(frame[c]):
            frame[c] = frame[c].round(4)
    names = universe(wide_path)["ticker"].tolist()
    metas = list(folder.glob("meta_*.json")) if folder.exists() else []
    slices = max(1, len(metas) or 12)
    pos = {t: i for i, t in enumerate(names)}
    by_slice: dict[int, list[str]] = {}
    for t in frame["Ticker"]:
        if t in pos:
            by_slice.setdefault(pos[t] % slices, []).append(t)
    added, touched = 0, []
    folder.mkdir(parents=True, exist_ok=True)
    for sl, tickers in sorted(by_slice.items()):
        new = frame[frame["Ticker"].isin(tickers)]
        if new.empty:
            continue
        path = folder / f"part_{sl:02d}.csv.gz"
        old = pd.DataFrame()
        if path.exists():
            try:
                old = pd.read_csv(path, keep_default_na=False, na_values=[""])
            except (OSError, ValueError):
                old = pd.DataFrame()
        if not old.empty and "Ticker" in old.columns:
            old_t = old["Ticker"].fillna("").astype(str).str.strip().str.upper()
            old = old[~old_t.isin(tickers)]
        merged = pd.concat([old, new], ignore_index=True, sort=False) if not old.empty else new
        tmp = path.with_name(path.name + ".part")
        merged.to_csv(tmp, index=False, compression="gzip")
        tmp.replace(path)
        mpath = folder / f"meta_{sl:02d}.json"
        try:
            meta = json.loads(mpath.read_text()) if mpath.exists() else {}
        except (OSError, ValueError):
            meta = {}
        meta.setdefault("slice", sl)
        meta.setdefault("total", len(slice_of(names, sl, slices)))
        meta.setdefault("done", meta["total"])
        meta.setdefault("finished", True)
        meta["audited"] = int(len(merged))
        meta["failed"] = sorted(t for t in meta.get("failed", []) if t not in tickers)
        meta["saved_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mtmp = mpath.with_name(mpath.name + ".part")
        mtmp.write_text(json.dumps(meta, indent=2) + "\n")
        mtmp.replace(mpath)
        added += len(new)
        touched.append(sl)
    return {"added": int(added), "slices": sorted(touched)}


def merge(parts_dir: Path | None = None, out_path: Path | None = None,
          status_path: Path | None = None, report_path: Path | None = None,
          wide_path: Path | None = None) -> dict:
    """Join the slice parts into one saved scan, rank it and write the status.

    When no part holds a row, the old saved scan and status stay as they are.
    """
    parts_dir = Path(parts_dir) if parts_dir else PARTS
    out_path = Path(out_path) if out_path else OUT
    status_path = Path(status_path) if status_path else STATUS
    report_path = Path(report_path) if report_path else REPORT
    wide_path = Path(wide_path) if wide_path else WIDE
    frame, metas = read_parts(parts_dir)
    got = {"written": False, "audited": 0, "universe": 0, "missing": 0, "slices": len(metas)}
    if frame.empty or "Ticker" not in frame.columns:
        return got
    frame = frame.copy()
    frame["Ticker"] = frame["Ticker"].fillna("").astype(str).str.strip().str.upper()
    frame = frame[frame["Ticker"].ne("") & frame["Ticker"].str.lower().ne("nan")]
    frame = frame.drop_duplicates("Ticker", keep="last")
    if "Composite Score" in frame.columns:
        frame["Composite Score"] = pd.to_numeric(frame["Composite Score"], errors="coerce")
        frame = frame.sort_values("Composite Score", ascending=False, na_position="last")
    for c in frame.columns:
        if pd.api.types.is_float_dtype(frame[c]):
            frame[c] = frame[c].round(4)
    frame = frame.reset_index(drop=True)
    frame.insert(0, "Rank", range(1, len(frame) + 1))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".part")
    frame.to_csv(tmp, index=False, compression="gzip")
    tmp.replace(out_path)

    try:
        uni = universe(wide_path) if wide_path.exists() else pd.DataFrame({"ticker": []})
    except (OSError, ValueError):
        uni = pd.DataFrame({"ticker": []})
    all_t = set(uni["ticker"]) if "ticker" in uni.columns else set()
    missing = sorted(all_t - set(frame["Ticker"]))
    status_text = frame.get("Status", pd.Series(dtype=str)).astype(str)
    score = pd.to_numeric(frame.get("Composite Score"), errors="coerce")
    status = {
        "built_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "universe": int(len(all_t)),
        "audited": int(len(frame)),
        "missing": int(len(missing)),
        "missing_sample": missing[:30],
        "buy_zone": int(status_text.str.startswith("IN BUY ZONE").sum()),
        "median_score": round(float(score.median()), 1) if score.notna().any() else None,
        # The full failed list stays in each meta file; the status keeps the count.
        "slices": [
            {"slice": int(m.get("slice", 0)), "total": int(m.get("total", 0)),
             "done": int(m.get("done", 0)), "audited": int(m.get("audited", 0)),
             "finished": bool(m.get("finished")),
             "failed_count": len(m.get("failed", [])),
             "saved_utc": m.get("saved_utc", "")}
            for m in sorted(metas, key=lambda x: int(x.get("slice", 0)))
        ],
    }
    status_path.parent.mkdir(parents=True, exist_ok=True)
    stmp = status_path.with_name(status_path.name + ".part")
    stmp.write_text(json.dumps(status, indent=2) + "\n")
    stmp.replace(status_path)
    write_report(frame, metas, status, report_path)
    got.update({"written": True, "audited": int(len(frame)), "universe": int(len(all_t)),
                "missing": int(len(missing)), "buy_zone": int(status["buy_zone"])})
    return got


def write_report(frame: pd.DataFrame, metas: list[dict], status: dict,
                 path: Path | None = None) -> Path:
    """A short page a person can read: coverage, slices and the rules."""
    path = Path(path) if path else REPORT
    lines = [
        "# The whole-market deep scan",
        "",
        f"Built {status['built_utc']} by `tools/whole_market.py --merge`.",
        "",
        f"`data/whole_market_scan.csv.gz` holds **{status['audited']:,} names** from the wide "
        f"list of **{status['universe']:,}** tickers. **{status['missing']:,}** names have no "
        "saved audit. A name that failed or gave no audit is counted as missing and is never "
        "given a score.",
        "",
        "This is the same 16-test audit as the index scan, run over every ticker in "
        "`data/wide_screen.csv`, one slice at a time, by the GitHub job **Whole Market Deep "
        "Scan**. Each slice saves what it finishes, so a failed or timed-out slice keeps the "
        "names it already audited. When a slice saved nothing in this run, its row below is the "
        "last part saved for that slice, and the Saved column tells its date. A name with no "
        "audit either failed to give a quote or a filing, or is a partnership the scan skips.",
        "",
        "The app shows the test and method leaders from this file in the **Whole Market Deep "
        "Scan** section. It is a ranking of today's free-data list. The tested evidence comes "
        "from the S&P 500 and mid-cap lists (see `reports/record.md`); a high rank here is not "
        "a proven edge.",
        "",
        "## Slices",
        "",
        "| Slice | Audited | Of | Failed | Finished | Saved |",
        "| ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for m in sorted(metas, key=lambda x: int(x.get("slice", 0))):
        lines.append(
            f"| {int(m.get('slice', 0)) + 1} | {int(m.get('audited', 0)):,} | "
            f"{int(m.get('total', 0)):,} | {len(m.get('failed', [])):,} | "
            f"{'yes' if m.get('finished') else 'no'} | {m.get('saved_utc', '')} |"
        )
    lines += [
        "",
        "## Coverage",
        "",
        "| Item | Count |",
        "| --- | ---: |",
        f"| Names in the wide list | {status['universe']:,} |",
        f"| Names audited | {status['audited']:,} |",
        f"| Missing (no audit saved) | {status['missing']:,} |",
        f"| In buy zone | {status.get('buy_zone', 0):,} |",
    ]
    med = status.get("median_score")
    lines.append(f"| Median composite score | {med if med is not None else 'N/A'} |")
    if status.get("missing_sample"):
        tail = " ..." if status["missing"] > len(status["missing_sample"]) else ""
        lines += ["", "First missing names: " + ", ".join(status["missing_sample"]) + tail]
    lines += [
        "",
        "The test points are saved as 16 columns named `Test: <test name>` (0, 1 or 2; blank "
        "when the test had no evidence). A blank cell is a gap in the free data, not a zero.",
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    return path


def _check() -> int:
    """Hand-worked cases: slicing, flatten, merge, status and an empty merge."""
    errs: list[str] = []
    names = [f"T{i}" for i in range(7)]
    parts = [slice_of(names, k, 3) for k in range(3)]
    if sorted(sum(parts, [])) != sorted(names) or sum(len(p) for p in parts) != 7:
        errs.append("slices do not cover the list once")
    if parts[0] != ["T0", "T3", "T6"]:
        errs.append("slice 0 is not every third name")
    try:
        slice_of(names, 3, 3)
        errs.append("a slice number outside the count was accepted")
    except ValueError:
        pass
    tb = {n: (1 if n == TEST_NAMES[0] else None) for n in TEST_NAMES}
    flat = flatten([{"Ticker": "AAA", "Price": 10.0, "Test Breakdown": tb,
                     "Fair Value Methods": [{"x": 1}]}])
    col = f"Test: {TEST_NAMES[0]}"
    if col not in flat.columns or float(flat[col].iloc[0]) != 1.0:
        errs.append("test points were not flattened")
    if "Test Breakdown" in flat.columns or "Fair Value Methods" in flat.columns:
        errs.append("a dict or list column was kept")
    if float(flat[f"Test: {TEST_NAMES[1]}"].iloc[0]) == float(flat[f"Test: {TEST_NAMES[1]}"].iloc[0]):
        errs.append("a blank test point became a number")
    with tempfile.TemporaryDirectory() as tmp:
        tmpd = Path(tmp)
        pd_dir = tmpd / "parts"
        wide = tmpd / "wide.csv"
        pd.DataFrame({"ticker": ["AAA", "BBB", "CCC"], "name": ["A", "B", "C"],
                      "cik": ["1", "2", "3"]}).to_csv(wide, index=False)
        save_part([{"Ticker": "AAA", "Price": 1.0, "Composite Score": 50.0,
                    "Status": "WATCH", "Test Breakdown": tb},
                   {"Ticker": "BBB", "Price": 2.0, "Composite Score": 70.0,
                    "Status": "IN BUY ZONE", "Test Breakdown": tb}],
                  slice_no=0, total=2, done=2, failed=[], finished=True, parts_dir=pd_dir)
        save_part([{"Ticker": "BBB", "Price": 2.5, "Composite Score": 75.0,
                    "Status": "IN BUY ZONE", "Test Breakdown": tb}],
                  slice_no=1, total=2, done=1, failed=["CCC"], finished=True, parts_dir=pd_dir)
        out = tmpd / "scan.csv.gz"
        st = tmpd / "status.json"
        rep = tmpd / "report.md"
        got = merge(pd_dir, out, st, rep, wide)
        back = pd.read_csv(out)
        if not got["written"] or len(back) != 2 or set(back["Ticker"]) != {"AAA", "BBB"}:
            errs.append("merge did not keep one row a ticker")
        elif float(back.loc[back["Ticker"] == "BBB", "Price"].iloc[0]) != 2.5 or \
                int(back.loc[back["Ticker"] == "BBB", "Rank"].iloc[0]) != 1:
            errs.append("merge did not keep the last row or rank by score")
        js = json.loads(st.read_text())
        if js["audited"] != 2 or js["missing"] != 1 or js["missing_sample"] != ["CCC"]:
            errs.append("status counts are wrong")
        if not rep.exists() or "whole-market deep scan" not in rep.read_text().lower():
            errs.append("report was not written")
        empty = tmpd / "empty"
        empty.mkdir()
        got2 = merge(empty, out, st, rep, wide)
        if got2["written"] or len(pd.read_csv(out)) != 2:
            errs.append("an empty merge overwrote the saved scan")
        if missing_names(wide, pd_dir) != ["CCC"]:
            errs.append("missing names were not read from the parts")
        got3 = add_rows([{"Ticker": "CCC", "Price": 3.0, "Composite Score": 60.0,
                         "Status": "WATCH", "Test Breakdown": tb}],
                        parts_dir=pd_dir, wide_path=wide)
        if got3["added"] != 1 or missing_names(wide, pd_dir):
            errs.append("add_rows did not fill the missing name")
        else:
            merge(pd_dir, out, st, rep, wide)
            if len(pd.read_csv(out)) != 3 or json.loads(st.read_text())["missing"] != 0:
                errs.append("a filled missing name was not in the merged scan")
        wide_na = tmpd / "wide_na.csv"
        pd.DataFrame({"ticker": ["AAA", "NA"], "name": ["A", "Nano Labs"],
                      "cik": ["1", "2"]}).to_csv(wide_na, index=False)
        na_dir = tmpd / "na_parts"
        save_part([{"Ticker": "NA", "Price": 5.0, "Composite Score": 40.0,
                    "Status": "WATCH", "Test Breakdown": tb}],
                  slice_no=0, total=1, done=1, finished=True, parts_dir=na_dir)
        merge(na_dir, tmpd / "na.csv.gz", tmpd / "na.json", tmpd / "na.md", wide_na)
        na_back = pd.read_csv(tmpd / "na.csv.gz", keep_default_na=False)
        if "NA" not in set(na_back["Ticker"].astype(str)):
            errs.append("the NA ticker was dropped in the merge")
    if errs:
        print("whole_market --check: FAIL: " + "; ".join(errs))
        return 1
    print("whole_market --check: PASS (slices, flatten, dedupe merge, status, empty merge keeps old)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--merge", action="store_true", help="merge the saved slice parts")
    ap.add_argument("--status", action="store_true", help="print the saved status")
    ap.add_argument("--missing", action="store_true", help="list the names with no audit yet")
    ap.add_argument("--check", action="store_true", help="run the self-test")
    args = ap.parse_args()
    if args.check:
        return _check()
    if args.merge:
        got = merge()
        if not got["written"]:
            print("no slice part to merge; the saved scan was left as it was")
            return 1
        print(f"merged {got['audited']:,} names of {got['universe']:,} "
              f"({got['missing']:,} missing, {got['buy_zone']:,} in buy zone)")
        return 0
    if args.status:
        if not STATUS.exists():
            print("no whole-market status file yet")
            return 1
        print(STATUS.read_text())
        return 0
    if args.missing:
        miss = missing_names()
        print(f"{len(miss)} missing names")
        if miss:
            print(", ".join(miss))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
