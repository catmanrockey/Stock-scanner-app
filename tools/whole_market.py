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
from scoring import TEST_NAMES, MIN_SCORED_TESTS, MIN_SCORED_TESTS_FIN  # noqa: E402
from entity_type import classify_frame as classify_entities  # noqa: E402
from quality_status import apply_quality_status, with_risk_columns  # noqa: E402

DATA = ROOT / "data"
REPORTS = ROOT / "reports"
WIDE = DATA / "wide_screen.csv"
PARTS = DATA / "whole_market" / "parts"
STATUS = DATA / "whole_market" / "status.json"
OUT = DATA / "whole_market_scan.csv.gz"
REPORT = REPORTS / "whole_market.md"
TEST_COLUMNS = [f"Test: {name}" for name in TEST_NAMES]
# Only these tests are valid for a partnership (MLP / LP / LLC taxed as a
# partnership). The other 12 assume corporate statements; they are marked not
# applicable and left blank, never 0 and never a pass.
PARTNERSHIP_APPLICABLE = ("Momentum", "Margin Stab", "Low SBC", "ROIC Spread")
# Columns that hold a dict or a list. A CSV cannot keep them, and the audit
# already carries every score they feed. They are dropped, never turned into text.
NON_SCALAR = ("Test Breakdown", "Test Detail Breakdown", "Forecaster Breakdown",
              "Institutional Breakdown", "Quant Edge", "Fair Value Methods",
              "Growth Inputs", "_risk", "Quality Parts", "_fundamentals", "_ret_tail")
# Corporate-only scoring, valuation and advice columns. They are blanked on a
# fund, preferred line, partnership or uncertain line so an export cannot show
# a corporate valuation or action that does not apply to it.
NON_CORP_CLEAR = (
    "Composite Score", "Pre-Evidence Score", "Evidence Coverage %",
    "Evidence Adjustment %", "Test Record", "Forecaster", "Action", "Sell Reason",
    "10-Q Inflection", "8-K Red Flags", "13F Overlap", "Strat Pts (/12)",
    "Inst Pts (/20)", "Moat Pillars (/5)", "Fair Value", "Analyst Target",
    "Safe Buy / Stop", "Fair Value Gap %", "Buy Zone Gap %", "Quality Score",
    "Quality Gate", "Quality Rank %", "Bucket", "Valuation Model", "Gates",
    "5Y Val Percentile", "Quality Parts",
)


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
        has_tb = bool(tb)
        for name in TEST_NAMES:
            col = f"Test: {name}"
            # A saved flat row has no Test Breakdown dict. Read its existing
            # Test: column instead of blanking all 16 points on a re-add.
            v = tb.get(name) if has_tb else r.get(col)
            try:
                row[col] = float(v) if v is not None and v == v else np.nan
            except (TypeError, ValueError):
                row[col] = np.nan
        risk = r.get("_risk")
        if isinstance(risk, dict):
            # Keep the private risk inputs as scalar columns before the CSV save.
            row["_risk"] = risk
        flat.append(row)
    if not flat:
        return pd.DataFrame(columns=TEST_COLUMNS)
    out = pd.DataFrame(flat)
    for c in TEST_COLUMNS:
        if c not in out.columns:
            out[c] = np.nan
        out[c] = pd.to_numeric(out[c], errors="coerce")
    if "_risk" in out.columns:
        out = with_risk_columns(out).drop(columns=["_risk"], errors="ignore")
    return out


def apply_entity_mask(frame: pd.DataFrame) -> pd.DataFrame:
    """Mark each test applicable or not, and blank the tests that do not apply.

    A corporation keeps all 16 tests. A partnership is scored only on the four
    tests that are valid for a pass-through entity. A fund, preferred line,
    secondary line or uncertain line keeps none. The columns `Applicable Tests`
    and `Test Applicable: <name>` are saved, so a blank cell can be told apart
    from "does not apply".
    """
    if frame is None or frame.empty or "Entity Type" not in frame.columns:
        return frame
    out = frame.copy()
    kind = out["Entity Type"].fillna("").astype(str)
    corp = kind.eq("Corporation")
    part = kind.eq("Partnership")
    sector = (out["Sector"].fillna("").astype(str) if "Sector" in out.columns
              else pd.Series("", index=out.index))
    # Financial corporations do not get a Beneish M-score: the score assumes
    # an industrial income statement and is not valid for a bank, insurer or
    # broker. Their applicable test count is 15, not 16.
    fin_corp = corp & sector.eq("Financial Services")
    app = pd.DataFrame(False, index=out.index, columns=list(TEST_NAMES))
    app.loc[corp, :] = True
    app.loc[fin_corp, "Beneish"] = False
    for name in PARTNERSHIP_APPLICABLE:
        app.loc[part, name] = True
    for name in TEST_NAMES:
        col = f"Test: {name}"
        if col in out.columns:
            vals = pd.to_numeric(out[col], errors="coerce")
            out[col] = vals.where(app[name], np.nan)
        out[f"Test Applicable: {name}"] = app[name].astype(bool)
    out["Applicable Tests"] = app.sum(axis=1).astype(int)
    if "Composite Score" in out.columns:
        score = pd.to_numeric(out["Composite Score"], errors="coerce")
        out["Composite Score"] = score.where(corp, np.nan)
    if "Status" in out.columns:
        status = out["Status"].astype(str)
        out["Status"] = status.where(corp | part,
                                     kind.map(lambda k: f"Not a corporation ({k})"))
        out.loc[part, "Status"] = "Partnership (reference only)"
    for col in NON_CORP_CLEAR:
        if col in out.columns:
            out.loc[~corp, col] = np.nan
    # A row with no scored test has no measured composite score. A saved 0.0
    # would read as a real zero instead of an absence of evidence.
    if "Composite Score" in out.columns:
        test_cols = [c for c in TEST_COLUMNS if c in out.columns]
        scored = (out[test_cols].apply(pd.to_numeric, errors="coerce").notna().sum(axis=1)
                  if test_cols else pd.Series(0, index=out.index))
        out.loc[corp & scored.eq(0), "Composite Score"] = np.nan
    return out


def apply_coverage_floor(frame: pd.DataFrame) -> pd.DataFrame:
    """Enforce the scored-test floor on corporation rows, not only at display.

    At least 9 scored tests are needed, or 8 for a financial corporation
    (Beneish does not apply there). A row below the floor is marked Low Data and
    loses its buy-zone line, so a thin row can never sit in the buy-zone total
    or a leader table.
    """
    if frame is None or frame.empty or "Entity Type" not in frame.columns:
        return frame
    out = frame.copy()
    kind = out["Entity Type"].fillna("").astype(str)
    corp = kind.eq("Corporation")
    sector = (out["Sector"].fillna("").astype(str) if "Sector" in out.columns
              else pd.Series("", index=out.index))
    fin_corp = corp & sector.eq("Financial Services")
    test_cols = [c for c in TEST_COLUMNS if c in out.columns]
    scored = (out[test_cols].apply(pd.to_numeric, errors="coerce").notna().sum(axis=1)
              if test_cols else pd.Series(0, index=out.index))
    floor = np.where(fin_corp, MIN_SCORED_TESTS_FIN, MIN_SCORED_TESTS)
    denom = np.where(fin_corp, 15, 16)
    low = corp & (scored < floor)
    if low.any():
        out.loc[low, "Status"] = [
            f"Low Data ({int(s)}/{int(d)} tests)"
            for s, d in zip(scored[low], denom[low])
        ]
        # Thin evidence must not keep a score, valuation or action that reads
        # like a recommendation. Clear the same corporate-only fields that a
        # non-corporation row loses, leaving Status as Low Data.
        for col in NON_CORP_CLEAR:
            if col in out.columns and col != "Status":
                out.loc[low, col] = np.nan
    return out


def round_saved(frame: pd.DataFrame) -> pd.DataFrame:
    """Round saved numbers to 4 places, but keep the audit's Price precision.

    A sub-cent price can round to zero at 4 places (for example $0.00005), so
    Price keeps the precision from the audit. Other floats lose noise as before.
    """
    for c in frame.columns:
        if pd.api.types.is_float_dtype(frame[c]):
            if c == "Price":
                frame[c] = pd.to_numeric(frame[c], errors="coerce")
            else:
                frame[c] = frame[c].round(4)
    return frame


def save_part(rows, slice_no: int, total: int, done: int,
              failed: list[str] | None = None, finished: bool = False,
              parts_dir: Path | None = None) -> Path:
    """Save one slice's audited rows and its counts. Safe to call many times."""
    folder = Path(parts_dir) if parts_dir else PARTS
    folder.mkdir(parents=True, exist_ok=True)
    frame = flatten(rows)
    path = folder / f"part_{int(slice_no):02d}.csv.gz"
    # While a slice is still running, keep the rows a previous run saved for
    # tickers not reached yet. An interrupted rerun must not erase progress.
    # A finished run replaces the part with its own rows so failed names are
    # not kept as stale audits.
    if not finished and path.exists() and "Ticker" in frame.columns:
        try:
            old = pd.read_csv(path, keep_default_na=False, na_values=[""])
        except (OSError, ValueError):
            old = pd.DataFrame()
        if not old.empty and "Ticker" in old.columns:
            frame = pd.concat([old, frame], ignore_index=True, sort=False)
            frame["Ticker"] = frame["Ticker"].fillna("").astype(str).str.strip().str.upper()
            frame = frame[frame["Ticker"].ne("") & frame["Ticker"].str.lower().ne("nan")]
            frame = frame.drop_duplicates("Ticker", keep="last")
    frame = round_saved(frame)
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
    frame = round_saved(frame)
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
        before_n = int(len(old)) if not old.empty else 0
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
        delta = int(len(merged)) - before_n
        if delta:
            meta["total"] = max(0, int(meta["total"]) + delta)
            meta["done"] = max(0, int(meta["done"]) + delta)
        meta["audited"] = int(len(merged))
        meta["failed"] = sorted(t for t in meta.get("failed", []) if t not in tickers)
        meta["saved_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mtmp = mpath.with_name(mpath.name + ".part")
        mtmp.write_text(json.dumps(meta, indent=2) + "\n")
        mtmp.replace(mpath)
        # The wide list can grow or reorder, so a ticker can move to another
        # slice. Remove any older copy from the other parts: merge keeps the
        # last part's row, and a stale copy would override the fresh audit.
        for other in sorted(folder.glob("part_*.csv.gz")):
            if other == path:
                continue
            try:
                od = pd.read_csv(other, keep_default_na=False, na_values=[""])
            except (OSError, ValueError):
                continue
            if od.empty or "Ticker" not in od.columns:
                continue
            ot = od["Ticker"].fillna("").astype(str).str.strip().str.upper()
            if not ot.isin(tickers).any():
                continue
            keep = ~ot.isin(tickers)
            removed = int((~keep).sum())
            od = od[keep]
            otmp = other.with_name(other.name + ".part")
            od.to_csv(otmp, index=False, compression="gzip")
            otmp.replace(other)
            om = folder / other.name.replace("part_", "meta_").replace(".csv.gz", ".json")
            try:
                omj = json.loads(om.read_text()) if om.exists() else {}
            except (OSError, ValueError):
                omj = {}
            if omj:
                omj["audited"] = int(len(od))
                omj["failed"] = sorted(t for t in omj.get("failed", []) if t not in tickers)
                if removed:
                    omj["total"] = max(0, int(omj.get("total", 0)) - removed)
                    omj["done"] = max(0, int(omj.get("done", 0)) - removed)
                omj["saved_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                omtmp = om.with_name(om.name + ".part")
                omtmp.write_text(json.dumps(omj, indent=2) + "\n")
                omtmp.replace(om)
        added += len(new)
        touched.append(sl)
    return {"added": int(added), "slices": sorted(touched)}


def fill_13f_overlap(frame: pd.DataFrame, overlap_path: Path | None = None) -> pd.DataFrame:
    """Fill the `13F Overlap` label from the saved 30-manager 13F overlap file.

    A saved slice can carry a blank cell or an old "Not checked" label from a
    run where the SEC list failed. The overlap file is now saved in the repo, so
    the merge can fill the label without a network call. Existing real labels
    are kept. Non-corporation rows stay blank, and the coverage floor blanks a
    Low Data corporation after this step, the same as before.
    """
    if frame is None or frame.empty or "Ticker" not in frame.columns:
        return frame
    path = Path(overlap_path) if overlap_path else DATA / "smart_money_overlap.csv.gz"
    if not path.exists():
        return frame
    try:
        cols = [c for c in ("ticker", "fund_id", "put_call", "period", "quarter")
                if c in pd.read_csv(path, nrows=0).columns]
        if "ticker" not in cols or "fund_id" not in cols:
            return frame
        ov = pd.read_csv(path, usecols=cols, dtype=str, keep_default_na=False)
    except (OSError, ValueError):
        return frame
    try:
        from smart_money import BY_ID as funds  # noqa: WPS433 (tools path is set)
    except Exception:
        funds = {}
    labels: dict[str, list[str]] = {}
    for r in ov.to_dict("records"):
        tick = str(r.get("ticker") or "").strip().upper().replace(".", "-")
        fid = str(r.get("fund_id") or "").strip()
        if not tick or not fid:
            continue
        inv = funds.get(fid, {}) or {}
        label = str(inv.get("firm") or inv.get("name") or fid)
        pc = str(r.get("put_call") or "").strip().upper()
        q = str(r.get("quarter") or r.get("period") or "").strip()
        if pc:
            label += " " + pc.title()
        if q:
            label += f" ({q})"
        bucket = labels.setdefault(tick, [])
        if label and label not in bucket:
            bucket.append(label)
    n_tracked = len(funds) if funds else 30

    def _label(tick: str) -> str:
        got = labels.get(tick) or []
        if not got:
            return f"None ({n_tracked} tracked funds)"
        if len(got) <= 2:
            return ", ".join(got)
        return ", ".join(got[:2]) + f" +{len(got) - 2} more"

    out = frame.copy()
    if "13F Overlap" not in out.columns:
        out["13F Overlap"] = np.nan
    keys = (out["Ticker"].fillna("").astype(str).str.strip().str.upper()
            .str.replace(".", "-", regex=False))
    kind = (out["Entity Type"].fillna("").astype(str) if "Entity Type" in out.columns
            else pd.Series("Corporation", index=out.index))
    corp = kind.eq("Corporation")
    fresh = keys.map(_label).where(corp, np.nan)
    current = out["13F Overlap"].astype("object")
    text = current.fillna("").astype(str).str.strip()
    blank = current.isna() | text.isin(["", "nan", "None"]).astype(bool) | text.str.startswith("Not checked")
    out["13F Overlap"] = current
    out.loc[blank, "13F Overlap"] = fresh[blank].astype("object")
    return out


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
    # Flag each line so the app can keep partnerships, funds and secondary
    # lines out of the corporate tables. A classifier error must not stop the
    # merge; the saved scan stays as it was without the flag columns.
    try:
        frame = classify_entities(frame)
        frame = apply_entity_mask(frame)
        # The saved 13F overlap file is local and small. Fill the fund label
        # here so a merged scan never keeps an old "Not checked" cell.
        frame = fill_13f_overlap(frame)
        # An old part may hold a zero price from a rounding bug. Zero is missing
        # data, not a real value, so blank it before the guard and saved scan.
        if "Price" in frame.columns:
            px = pd.to_numeric(frame["Price"], errors="coerce")
            bad_px = (frame["Entity Type"].fillna("").astype(str).eq("Corporation")
                      & px.notna() & (px <= 0))
            if bad_px.any():
                frame.loc[bad_px, "Price"] = np.nan
        # Saved slice parts can predate a buy-zone guard change. Recompute the
        # status and action here so the saved scan cannot show a stale buy.
        # Run before the coverage floor so Low Data rows are blanked last.
        frame = apply_quality_status(frame)
        frame = apply_coverage_floor(frame)
    except Exception as exc:
        # Fail closed: writing rows without the entity mask could let a fund or
        # partnership appear as a corporation with an action. Keep the old scan
        # and let the job fail visibly instead.
        raise RuntimeError(f"entity classification failed: {type(exc).__name__}: {exc}") from exc
    if "Composite Score" in frame.columns:
        frame["Composite Score"] = pd.to_numeric(frame["Composite Score"], errors="coerce")
        frame = frame.sort_values("Composite Score", ascending=False, na_position="last")
    frame = round_saved(frame)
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
    audited_t = set(frame["Ticker"])
    missing = sorted(all_t - audited_t)
    failed_union: set[str] = set()
    for m in metas:
        failed_union.update(str(t).strip().upper()
                            for t in m.get("failed", []) if str(t).strip())
    failed_t = (failed_union & all_t) - audited_t
    # Names in the wide list that are in no saved audit and no failed list:
    # they were added after the slices ran and have not been tried yet.
    unattempted = sorted(all_t - audited_t - failed_t)
    status_text = frame.get("Status", pd.Series(dtype=str)).astype(str)
    score = (pd.to_numeric(frame["Composite Score"], errors="coerce")
             if "Composite Score" in frame.columns
             else pd.Series(np.nan, index=frame.index))
    test_present = [c for c in TEST_COLUMNS if c in frame.columns]
    points = (frame[test_present].apply(pd.to_numeric, errors="coerce")
              if test_present else pd.DataFrame(index=frame.index))
    scored = points.notna().sum(axis=1) if len(points.columns) else pd.Series(0, index=frame.index)
    passed_n = points.ge(1).sum(axis=1) if len(points.columns) else pd.Series(0, index=frame.index)
    kind = (frame["Entity Type"].fillna("").astype(str) if "Entity Type" in frame.columns
            else pd.Series("Corporation", index=frame.index))
    sector = (frame["Sector"].fillna("").astype(str) if "Sector" in frame.columns
              else pd.Series("", index=frame.index))
    corp = kind.eq("Corporation")
    fin_corp = corp & sector.eq("Financial Services")
    floor = np.where(fin_corp, MIN_SCORED_TESTS_FIN, MIN_SCORED_TESTS)
    enough = corp & (scored >= floor) & ~status_text.str.startswith("Low Data")
    buy_mask = status_text.str.strip().str.upper().eq("IN BUY ZONE")
    buy_zone = int((buy_mask & enough).sum())
    buy_zone_part = int((buy_mask & kind.isin(["Partnership", "Royalty Trust"])).sum())
    status = {
        "built_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "universe": int(len(all_t)),
        "audited": int(len(frame)),
        "missing": int(len(missing)),
        "missing_sample": missing[:30],
        "failed": int(len(failed_t)),
        "unattempted": int(len(unattempted)),
        "unattempted_sample": unattempted[:20],
        "eligible_corporations": int(enough.sum()),
        "multi_test_winners": int((enough & passed_n.ge(2)).sum()),
        "buy_zone": buy_zone,
        "buy_zone_partnerships": buy_zone_part,
        "median_score": round(float(score[enough].median()), 1) if score[enough].notna().any() else None,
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
    if "Entity Type" in frame.columns:
        counts = frame["Entity Type"].fillna("").astype(str).value_counts().to_dict()
        status["entity_counts"] = {str(k): int(v) for k, v in counts.items()}
        flag = frame.get("Is Partnership", pd.Series(False, index=frame.index))
        status["partnerships"] = int(flag.fillna(False).astype(bool).sum())
    status_path.parent.mkdir(parents=True, exist_ok=True)
    stmp = status_path.with_name(status_path.name + ".part")
    stmp.write_text(json.dumps(status, indent=2) + "\n")
    stmp.replace(status_path)
    write_report(frame, metas, status, report_path)
    got.update({"written": True, "audited": int(len(frame)), "universe": int(len(all_t)),
                "missing": int(len(missing)), "buy_zone": int(status["buy_zone"]),
                "eligible_corporations": int(status.get("eligible_corporations", 0))})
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
        "audit has not been tried yet or gave no quote or filing.",
        "",
        "Partnerships, funds and secondary lines are flagged in the saved scan. The app keeps "
        "them out of the corporate test tables and shows partnerships on their own board. The "
        "16 tests were built for corporations; a partnership score is for reference only.",
        "",
        "The `13F Overlap` column comes from `data/smart_money_overlap.csv.gz` and the saved "
        "30-manager summary. It lists the tracked funds that reported a stock or option "
        "position. It is display context only and does not change a score, rank or status.",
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
    if status.get("unattempted"):
        lines += [
            "",
            f"Of the {status['missing']:,} missing names, **{status.get('failed', 0):,}** failed the "
            f"audit (no quote or filing) and **{status['unattempted']:,}** were added to the wide "
            "list after the slices ran and have not been tried yet.",
        ]
    lines += [
        "",
        "## Coverage",
        "",
        "| Item | Count |",
        "| --- | ---: |",
        f"| Names in the wide list | {status['universe']:,} |",
        f"| Names audited | {status['audited']:,} |",
        f"| Missing (no audit saved) | {status['missing']:,} |",
        f"| Failed audit (no quote or filing) | {status.get('failed', 0):,} |",
        f"| Not yet tried (added after slices ran) | {status.get('unattempted', 0):,} |",
        f"| Corporations with enough data | {status.get('eligible_corporations', 0):,} |",
        f"| Passed 2+ score tests (corporations) | {status.get('multi_test_winners', 0):,} |",
        f"| In buy zone (corporations) | {status.get('buy_zone', 0):,} |",
    ]
    med = status.get("median_score")
    lines.append(f"| Median composite score (corporations with enough data) | "
                 f"{med if med is not None else 'N/A'} |")
    if status.get("buy_zone_partnerships"):
        lines.append(f"| In buy zone (partnerships, reference only) | {status['buy_zone_partnerships']:,} |")
    if status.get("missing_sample"):
        tail = " ..." if status["missing"] > len(status["missing_sample"]) else ""
        lines += ["", "First missing names: " + ", ".join(status["missing_sample"]) + tail]
    counts = status.get("entity_counts") or {}
    if counts:
        lines += ["", "## Entity types", "", "| Type | Names |", "| --- | ---: |"]
        for kind in ("Corporation", "Partnership", "Royalty Trust", "Fund",
                     "Preferred/Secondary", "Uncertain"):
            if kind in counts:
                lines.append(f"| {kind} | {counts[kind]:,} |")
    lines += [
        "",
        "A corporation enters the corporate tables only with enough scored tests: at "
        "least 9, or 8 for a financial corporation (Beneish does not apply to "
        "financials, so they keep 15 applicable tests). A row below the floor is "
        "marked Low Data and has no buy-zone line.",
        "",
        "A partnership keeps only the tests that are valid for it: Momentum, Margin Stab, "
        "Low SBC and ROIC Spread. The other 12 are marked not applicable and blank. A fund, "
        "preferred line or uncertain line keeps no test. The app shows partnerships on their "
        "own board and gives them no buy zone. Corporate score, valuation and advice "
        "columns are blank on non-corporation rows.",
        "",
        "The test points are saved as 16 columns named `Test: <test name>` (0, 1 or 2; blank "
        "when the test had no evidence). `Test Applicable: <name>` marks the tests that apply "
        "to the entity, and `Applicable Tests` holds the count. A blank cell is a gap in the "
        "free data or a test that does not apply, not a zero.",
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
    again = flatten(flat)
    if float(again[col].iloc[0]) != 1.0:
        errs.append("flattening an already flat row lost its test point")
    thin = apply_coverage_floor(flatten([{"Ticker": "LOW", "Entity Type": "Corporation",
                                        "Status": "IN BUY ZONE", "Composite Score": 60.0,
                                        "Action": "BUY", "Safe Buy / Stop": "BUY",
                                        "Test Breakdown": tb}]))
    if (not str(thin["Status"].iloc[0]).startswith("Low Data")
            or thin["Action"].notna().any() or thin["Composite Score"].notna().any()):
        errs.append("a low-data corporation kept a score or action")
    full_tb = {n: 1 for n in TEST_NAMES}
    with tempfile.TemporaryDirectory() as tmp:
        tmpd = Path(tmp)
        pd_dir = tmpd / "parts"
        wide = tmpd / "wide.csv"
        pd.DataFrame({"ticker": ["AAA", "BBB", "CCC"], "name": ["A", "B", "C"],
                      "cik": ["1", "2", "3"]}).to_csv(wide, index=False)
        save_part([{"Ticker": "AAA", "Price": 1.0, "Composite Score": 50.0,
                    "Status": "WATCH", "Test Breakdown": full_tb},
                   {"Ticker": "BBB", "Price": 2.0, "Composite Score": 70.0,
                    "Status": "IN BUY ZONE", "Test Breakdown": full_tb}],
                  slice_no=0, total=2, done=2, failed=[], finished=True, parts_dir=pd_dir)
        save_part([{"Ticker": "BBB", "Price": 2.5, "Composite Score": 75.0,
                    "Status": "IN BUY ZONE", "Test Breakdown": full_tb}],
                  slice_no=1, total=2, done=1, failed=["CCC"], finished=True, parts_dir=pd_dir)
        # An unfinished slice rerun must keep the rows the earlier run saved;
        # a finished slice must replace them with its own fresh rows.
        prog = tmpd / "progress"
        save_part([{"Ticker": "AAA", "Price": 1.0, "Composite Score": 50.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=0, total=2, done=1, failed=[], finished=False, parts_dir=prog)
        save_part([{"Ticker": "BBB", "Price": 2.0, "Composite Score": 60.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=0, total=2, done=1, failed=[], finished=False, parts_dir=prog)
        kept = pd.read_csv(prog / "part_00.csv.gz", keep_default_na=False)
        if set(kept["Ticker"].astype(str)) != {"AAA", "BBB"}:
            errs.append("an unfinished save erased rows from an earlier run")
        save_part([{"Ticker": "BBB", "Price": 2.2, "Composite Score": 62.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=0, total=2, done=2, failed=[], finished=True, parts_dir=prog)
        final = pd.read_csv(prog / "part_00.csv.gz", keep_default_na=False)
        if list(final["Ticker"].astype(str)) != ["BBB"]:
            errs.append("a finished save kept stale rows from an earlier run")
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
        stale_dir = tmpd / "stale_parts"
        save_part([{"Ticker": "OLD", "Price": 20.0, "Composite Score": 80.0,
                    "Status": "Near (needs a 2% dip)", "Action": "Hold / Accumulate",
                    "Quality Score": 55.0, "Quality Gate": "PASS",
                    "Safe Buy / Stop": 25.0, "Entity Type": "Corporation",
                    "Test Breakdown": full_tb}],
                  slice_no=0, total=1, done=1, failed=[], finished=True, parts_dir=stale_dir)
        stale_out = tmpd / "stale.csv.gz"
        merge(stale_dir, stale_out, tmpd / "stale.json", tmpd / "stale.md",
              tmpd / "one.csv")
        old = pd.read_csv(stale_out)
        if old["Action"].iloc[0] != "Hold (Watch Valuation)":
            errs.append("merge kept a stale accumulate action outside a buy zone")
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
                         "Status": "WATCH", "Test Breakdown": full_tb}],
                        parts_dir=pd_dir, wide_path=wide)
        if got3["added"] != 1 or missing_names(wide, pd_dir):
            errs.append("add_rows did not fill the missing name")
        else:
            merge(pd_dir, out, st, rep, wide)
            if len(pd.read_csv(out)) != 3 or json.loads(st.read_text())["missing"] != 0:
                errs.append("a filled missing name was not in the merged scan")
        wide_extra = tmpd / "wide_extra.csv"
        pd.DataFrame({"ticker": ["AAA", "BBB", "CCC", "ZZZ"],
                      "name": ["A", "B", "C", "Z"],
                      "cik": ["1", "2", "3", "4"]}).to_csv(wide_extra, index=False)
        merge(pd_dir, out, st, rep, wide_extra)
        jx = json.loads(st.read_text())
        if jx.get("unattempted") != 1 or jx.get("unattempted_sample") != ["ZZZ"]:
            errs.append("unattempted names were not counted apart from failed names")
        mv_dir = tmpd / "mv_parts"
        mv_wide = tmpd / "mv_wide.csv"
        pd.DataFrame({"ticker": ["AAA", "BBB", "CCC"], "name": ["A", "B", "C"],
                      "cik": ["1", "2", "3"]}).to_csv(mv_wide, index=False)
        save_part([{"Ticker": "BBB", "Price": 2.0, "Composite Score": 60.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=0, total=1, done=1, failed=[], finished=True, parts_dir=mv_dir)
        save_part([{"Ticker": "AAA", "Price": 1.0, "Composite Score": 50.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=1, total=1, done=1, failed=[], finished=True, parts_dir=mv_dir)
        add_rows([{"Ticker": "BBB", "Price": 2.5, "Composite Score": 65.0,
                   "Status": "WATCH", "Test Breakdown": full_tb},
                  {"Ticker": "CCC", "Price": 3.0, "Composite Score": 55.0,
                   "Status": "WATCH", "Test Breakdown": full_tb}],
                 parts_dir=mv_dir, wide_path=mv_wide)
        mv0 = json.loads((mv_dir / "meta_00.json").read_text())
        mv1 = json.loads((mv_dir / "meta_01.json").read_text())
        p0 = pd.read_csv(mv_dir / "part_00.csv.gz", keep_default_na=False)
        p1 = pd.read_csv(mv_dir / "part_01.csv.gz", keep_default_na=False)
        if (mv0["audited"] != 1 or "BBB" in set(p0["Ticker"])
                or "CCC" not in set(p0["Ticker"])
                or mv0["total"] != 1 or mv0["done"] != 1
                or mv1["audited"] != 2 or mv1["total"] != 2 or mv1["done"] != 2
                or "BBB" not in set(p1["Ticker"])):
            errs.append("add_rows move did not keep meta totals and part rows in step")
        wide_na = tmpd / "wide_na.csv"
        pd.DataFrame({"ticker": ["AAA", "NA"], "name": ["A", "Nano Labs"],
                      "cik": ["1", "2"]}).to_csv(wide_na, index=False)
        na_dir = tmpd / "na_parts"
        save_part([{"Ticker": "NA", "Price": 5.0, "Composite Score": 40.0,
                    "Status": "WATCH", "Test Breakdown": full_tb}],
                  slice_no=0, total=1, done=1, finished=True, parts_dir=na_dir)
        merge(na_dir, tmpd / "na.csv.gz", tmpd / "na.json", tmpd / "na.md", wide_na)
        na_back = pd.read_csv(tmpd / "na.csv.gz", keep_default_na=False)
        if "NA" not in set(na_back["Ticker"].astype(str)):
            errs.append("the NA ticker was dropped in the merge")
        micro_dir = tmpd / "micro_parts"
        micro_wide = tmpd / "micro.csv"
        pd.DataFrame({"ticker": ["MICRO", "ZERO"], "name": ["M", "Z"],
                      "cik": ["1", "2"]}).to_csv(micro_wide, index=False)
        save_part([{"Ticker": "MICRO", "Price": 0.00005,
                    "Entity Type": "Corporation", "Test Breakdown": full_tb},
                   {"Ticker": "ZERO", "Price": 0.0,
                    "Entity Type": "Corporation", "Test Breakdown": full_tb}],
                  slice_no=0, total=2, done=2, finished=True, parts_dir=micro_dir)
        merge(micro_dir, tmpd / "micro.csv.gz", tmpd / "micro.json",
              tmpd / "micro.md", micro_wide)
        micro = pd.read_csv(tmpd / "micro.csv.gz")
        mval = float(micro.loc[micro["Ticker"] == "MICRO", "Price"].iloc[0])
        zval = micro.loc[micro["Ticker"] == "ZERO", "Price"].iloc[0]
        if not (mval > 0 and abs(mval - 0.00005) < 1e-9):
            errs.append("merge collapsed a sub-cent price")
        if pd.notna(zval) and float(zval) <= 0:
            errs.append("merge kept a zero corporation price")
        # 13F overlap fill: a real label for a matched ticker, a checked
        # "None" for a corporation with no tracked fund, and blank for a fund.
        ov_path = tmpd / "overlap.csv.gz"
        pd.DataFrame({"ticker": ["AAA", "AAA"], "fund_id": ["berkshire", "berkshire"],
                      "put_call": ["", "CALL"], "period": ["2026-09-30"] * 2,
                      "quarter": ["Q3 2026"] * 2}).to_csv(ov_path, index=False, compression="gzip")
        tiny = pd.DataFrame({"Ticker": ["AAA", "BBB", "FUND"],
                             "Entity Type": ["Corporation", "Corporation", "Fund"],
                             "13F Overlap": ["Not checked (SEC 13F list unavailable)", "", ""]})
        filled = fill_13f_overlap(tiny, ov_path)
        if "Berkshire Hathaway Inc." not in str(filled.loc[0, "13F Overlap"]):
            errs.append("13F overlap fill did not label a matched corporation")
        if not str(filled.loc[1, "13F Overlap"]).startswith("None ("):
            errs.append("13F overlap fill did not mark a checked corporation with no fund")
        if pd.notna(filled.loc[2, "13F Overlap"]) and str(filled.loc[2, "13F Overlap"]).strip():
            errs.append("13F overlap fill labelled a non-corporation")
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
              f"({got['missing']:,} missing, {got['eligible_corporations']:,} corporations "
              f"with enough data, {got['buy_zone']:,} in buy zone)")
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
