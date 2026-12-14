"""One view of the fundamentals, built from three sources used together.

The project now has three places to find a filed number:

1. cache/hf_slim.parquet      Hugging Face ZipLime facts: every fact with the
                              date it was filed and the quarter in which it
                              became known. Slim extract of a 3.5 GB dataset.
2. cache/facts_<cik>.json     SEC companyfacts, one file per company, already
                              on disk for 516 names.
3. the SEC frames cache       One request per tag and period. Empty on this
                              machine, so this source is only read when files
                              are present; it never fetches.

The priority is 1, then 2, then 3, field by field. A field that source 1 has is
not looked for in source 2. Sources are not switched off: they fill each other's
gaps, and the report says which source supplied each field.

Two rules decide correctness, not convenience:

* **No look-ahead.** A fact is used only if `filed_date <= asof`. When two
  filings give the same fact, the later one is used, because that is what an
  investor could read on `asof`.
* **One period per row.** The balance sheet facts and the income statement
  facts must carry the SAME `period_end`. A company whose year ends in June must
  not pair a June balance sheet with a calendar-year income statement. The
  current panel does exactly that for 31% of its rows, which is the 1.54-point
  gap measured in reports/lookahead.md.

Usage:
    python3 tools/facts_sources.py --selfcheck      # four known companies
    python3 tools/facts_sources.py --coverage 60    # coverage table, N names
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from build_panel import (  # the tag lists and the derived rules, not a copy
    DURATION, INSTANT, SHARES_TAG, fill_derived,
)

CACHE = ROOT / "cache"
HF_SLIM = CACHE / "hf_slim.parquet"
FRAME_DIR = Path(os.environ.get("PANEL_FRAME_DIR", "/tmp/panel_frames"))
REPORT = ROOT / "reports" / "facts_sources.md"

# A duration fact is a full year when its span is close to 365 days. XBRL gives
# 52/53-week years too, so the window cannot be tight.
ANNUAL_DAYS = (330, 400)
# A 52/53-week year can put the balance sheet a few days away from the income
# statement. Five days covers that, and is far too narrow to join another
# quarter: the nearest quarter end is about 90 days away.
TOL_DAYS = 5
# The statements table carries revenue, cost and gross profit, which the tag
# extract often lacks. It is a fourth place to look, field by field.
WIDE_FIELDS = {"rev": "revenue", "cost": "cost_of_revenue", "gp": "gross_profit"}
FIELD_ORDER = list(INSTANT) + list(DURATION) + ["shares"]

_hf_cache: pd.DataFrame | None = None
_hf_tried = False
_cf_cache: dict[int, dict] = {}
_hf_cik: dict[int, dict] = {}
_hf_tag: dict[tuple[int, str], dict] = {}
_FACTS_MEMO: dict[tuple[int, int, int], tuple[dict, dict]] = {}
_CF_KEEP = 1500  # the compact form is about 100 KB per company, not 3.8 MB;
# every name in the panel fits, so a year-by-year rebuild does not re-read files
_CF_TAGS = ({t for tags in INSTANT.values() for t in tags}
            | {t for tags in DURATION.values() for t in tags}
            | {SHARES_TAG[1]})
_NAT = np.iinfo("int64").min
# Per-company slices of the slim extract are small, and re-filtering the 5M-row
# frame costs more than keeping them. 8 slices was a 40-name window, so the
# full rebuild re-filtered the whole file thousands of times.
_HF_KEEP = 6000


# --------------------------------------------------------------- source 1: HF
def hf_frame() -> pd.DataFrame | None:
    """The slim Hugging Face extract, or None when it is not on disk yet."""
    global _hf_cache, _hf_tried
    if _hf_tried:
        return _hf_cache
    _hf_tried = True
    if not HF_SLIM.exists():
        return None
    try:
        d = pd.read_parquet(HF_SLIM)
    except (OSError, ValueError) as exc:
        print(f"hf_slim.parquet will not read: {type(exc).__name__}: {exc}")
        return None
    # The extractor may name the columns in a few ways. Normalise once.
    ren = {}
    for col in d.columns:
        low = col.lower()
        if low in ("cik", "cik10"):
            ren[col] = "cik"
        elif low in ("tag", "concept"):
            ren[col] = "tag"
        elif low in ("period_end", "end"):
            ren[col] = "period_end"
        elif low in ("value", "val"):
            ren[col] = "value"
        elif low in ("filed_date", "filed", "filed_at"):
            ren[col] = "filed_date"
        elif low in ("source_quarter", "knowledge_date", "knowledge_quarter"):
            ren[col] = "knowledge"
    d = d.rename(columns=ren)
    need = {"cik", "tag", "period_end", "value", "filed_date"}
    if not need <= set(d.columns):
        print(f"hf_slim.parquet lacks {sorted(need - set(d.columns))}; source 1 is off")
        _hf_cache = None
        return None
    d["cik"] = pd.to_numeric(d["cik"], errors="coerce")
    d["period_end"] = pd.to_datetime(d["period_end"], errors="coerce")
    d["filed_date"] = pd.to_datetime(d["filed_date"], errors="coerce")
    d["value"] = pd.to_numeric(d["value"], errors="coerce")
    _hf_cache = d.dropna(subset=["cik", "period_end", "value"])
    return _hf_cache


WIDE = CACHE / "hf_wide.parquet"
_wide: pd.DataFrame | None = None


def _wide_frame() -> pd.DataFrame | None:
    """The annual statements table, read once. None when it is not present."""
    global _wide
    if _wide is None:
        try:
            w = pd.read_parquet(WIDE)
            w["cik"] = pd.to_numeric(w["cik"], errors="coerce").astype("Int64")
            w["period_end"] = pd.to_datetime(w["period_end"], errors="coerce")
            if "filed_date" in w.columns:
                w["filed_date"] = pd.to_datetime(w["filed_date"], errors="coerce")
            _wide = w
        except (OSError, ValueError, KeyError) as exc:
            print(f"hf_wide.parquet not read for share counts: {type(exc).__name__}")
            _wide = pd.DataFrame()
    return _wide if len(_wide) else None


def _member_cik(ticker: str, default: int) -> int:
    """The membership CIK for a ticker, or `default` when the file has none.

    Today's SEC ticker file is not a safe source: it maps XOM to the 2026
    holding company, which has no history before 2026.
    """
    try:
        m = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
        row = m[m["ticker"].str.upper() == ticker.upper()].head(1)
        if len(row) and row["cik"].iloc[0].strip():
            return int(float(row["cik"].iloc[0]))
    except (OSError, ValueError, KeyError) as exc:
        print(f"membership CIK not read for {ticker}: {type(exc).__name__}")
    return default


def _wide_statement(cik: int, end: pd.Timestamp | None,
                    asof: pd.Timestamp) -> tuple[dict[str, float], dict[str, pd.Timestamp]]:
    """Revenue, cost and gross profit from the statements table.

The table is annual by construction, so only the filed date and the period
    end have to be checked. A row filed after `asof` is not used.

    Returns the values and the filing date each one came from, so a caller can
    prove that no value was filed after the cut.
    """
    w = _wide_frame()
    if w is None or end is None:
        return {}, {}
    mine = w[w["cik"] == cik]
    if mine.empty:
        return {}, {}
    mine = mine[[abs((e - end).days) <= TOL_DAYS for e in mine["period_end"]]]
    if mine.empty:
        return {}, {}
    if "filed_date" in mine.columns:
        mine = mine[mine["filed_date"] <= asof]
    if mine.empty:
        return {}, {}
    mine = mine.sort_values(["filed_date", "period_end"], kind="mergesort")
    out: dict[str, float] = {}
    filed: dict[str, pd.Timestamp] = {}
    for field, col in WIDE_FIELDS.items():
        if col not in mine.columns:
            continue
        vals = pd.to_numeric(mine[col], errors="coerce")
        good = vals[np.isfinite(vals)]
        if good.empty:
            continue
        i = good.index[-1]          # the last filing before the cut that has it
        out[field] = float(good.iloc[-1])
        filed[field] = (pd.Timestamp(mine.loc[i, "filed_date"])
                        if "filed_date" in mine.columns else pd.NaT)
    return out, filed


def _wide_shares(cik: int, end: pd.Timestamp | None,
                 asof: pd.Timestamp | None = None) -> tuple[float, str, pd.Timestamp]:
    """Annual shares for this CIK and period end, on the stated basis.

    A share count filed after the cut date is not used, and the last filing
    before the cut wins. Without the cut, 38 of 146 rows took a count from a
    later 10-K: BF-B 2011 used a 2013 filing.
    """
    w = _wide_frame()
    if w is None:
        return float("nan"), "", pd.NaT
    mine = w[w["cik"] == cik]
    if end is not None:
        mine = mine[mine["period_end"] == end]
    if mine.empty:
        return float("nan"), "", pd.NaT
    if asof is not None and "filed_date" in mine.columns:
        mine = mine[mine["filed_date"] <= pd.Timestamp(asof)]
        if mine.empty:
            return float("nan"), "", pd.NaT
        mine = mine.sort_values(["filed_date", "period_end"], kind="mergesort")
    got: dict[str, tuple[float, pd.Timestamp]] = {}
    for col, name in (("shares_outstanding", "hf_wide.outstanding"),
                      ("shares_basic_weighted", "hf_wide.basic_weighted")):
        if col not in mine.columns:
            continue
        vals = pd.to_numeric(mine[col], errors="coerce")
        good = vals[np.isfinite(vals) & (vals > 0)]
        if good.empty:
            continue
        i = good.index[-1]
        when = (pd.Timestamp(mine.loc[i, "filed_date"])
                if "filed_date" in mine.columns else pd.NaT)
        got[name] = (float(good.iloc[-1]), when)
    if not got:
        return float("nan"), "", pd.NaT
    out = got.get("hf_wide.outstanding")
    wt = got.get("hf_wide.basic_weighted")
    # The outstanding tag is sometimes shares ISSUED, which can sit far above the
    # weighted count used for EPS: KO 2013 reads 7.04 bn against 5.40 bn, and a
    # market cap on that count is 30% too high. A gap above 25% means the
    # outstanding tag is not the count to multiply a price by.
    if out and wt and out[0] > 1.25 * wt[0]:
        return wt[0], "hf_wide.basic_weighted(issued shares in outstanding)", wt[1]
    if out:
        return out[0], "hf_wide.outstanding", out[1]
    return wt[0], "hf_wide.basic_weighted", wt[1]


def _days(series) -> np.ndarray:
    """A date column as int64 days since 1970, so comparisons are arithmetic."""
    return pd.to_datetime(series, errors="coerce").values.astype("datetime64[D]").astype("int64")


def _hf_arrays(g: pd.DataFrame) -> dict[str, np.ndarray]:
    """One tag for one company, as sorted arrays instead of a frame.

    A frame costs about 2 ms per filter and the builder filters 392 times per
    company-year, which was most of the 0.9 s call. Arrays cost about 20 us.
    Sorting by (knowledge, filed) once keeps the "last value filed" rule.
    """
    # Sort by the filing date first: `_hf_rows` binary-searches this column, so
    # it must be in order. The knowledge quarter breaks a tie between two values
    # filed on the same day, and never reorders a later filing before an earlier
    # one. (Sorting by knowledge first broke the search: 397 of 400 slices were
    # not in filed order, so a fact filed after the cut could be read.)
    order = [c for c in ("filed_date", "knowledge") if c in g.columns]
    if order:
        g = g.sort_values(order, kind="mergesort")
    cols = set(g.columns)
    return {
        "filed": _days(g["filed_date"]),
        "end": _days(g["period_end"]),
        "val": pd.to_numeric(g["value"], errors="coerce").to_numpy(dtype=float),
        "kind": g["period_kind"].astype(str).to_numpy() if "period_kind" in cols else None,
        "quarters": (pd.to_numeric(g["quarters"], errors="coerce").to_numpy(dtype=float)
                     if "quarters" in cols else None),
        "start": _days(g["start"]) if "start" in cols else None,
    }


def _hf_for_cik(cik: int) -> dict[tuple[int, str], dict] | None:
    """One company's rows, cut once per tag into arrays."""
    d = hf_frame()
    if d is None:
        return None
    if cik in _hf_cik:
        return _hf_cik[cik]
    part = d[d["cik"] == cik]
    if len(_hf_cik) >= _HF_KEEP:
        old = next(iter(_hf_cik))
        _hf_cik.pop(old, None)
        for key in [k for k in _hf_tag if k[0] == old]:
            _hf_tag.pop(key, None)
    made: dict[tuple[int, str], dict] = {}
    for tag, g in part.groupby("tag", sort=False):
        arr = _hf_arrays(g)
        _hf_tag[(cik, tag)] = arr
        made[(cik, tag)] = arr
    _hf_cik[cik] = made
    return made


def _hf_rows(cik: int, tag: str, asof: pd.Timestamp) -> list[dict]:
    """One row per period end: the last value filed on or before `asof`.

    Walk the filed-sorted arrays backwards and take the first row seen for each
    period end. That is the same rule as "sort, drop duplicates, keep last",
    without building a frame or a DatetimeIndex on every call.
    """
    arr = _hf_tag.get((cik, tag))
    if arr is None:
        made = _hf_for_cik(cik)
        if made is None:
            return []
        arr = made.get((cik, tag))
        if arr is None:
            return []
    cut = int(np.searchsorted(arr["filed"], np.datetime64(pd.Timestamp(asof), "D").astype(int),
                              side="right"))
    if cut <= 0:
        return []
    seen: dict[int, int] = {}
    ends, vals, filed = arr["end"], arr["val"], arr["filed"]
    for i in range(cut - 1, -1, -1):
        end = int(ends[i])
        if end in seen:
            continue
        if not np.isfinite(vals[i]):
            continue
        seen[end] = i
    if not seen:
        return []
    out = []
    for i in sorted(seen.values()):
        rec = {"end": pd.Timestamp(int(ends[i]), unit="D"),
               "val": float(vals[i]),
               "filed": pd.Timestamp(int(filed[i]), unit="D"),
               "source": "hf"}
        # The period length is what says whether a duration fact is a year.
        if arr["kind"] is not None:
            rec["period_kind"] = str(arr["kind"][i])
        if arr["quarters"] is not None:
            rec["quarters"] = float(arr["quarters"][i])
        if arr["start"] is not None:
            rec["start"] = pd.Timestamp(int(arr["start"][i]), unit="D")
        out.append(rec)
    return out


# ------------------------------------------------- source 2: companyfacts JSON
def _cf(cik: int) -> dict[tuple[str, str], dict] | None:
    """Only the tags this project reads, parsed once into arrays.

    The saved files are 3.8 MB each. Keeping the whole parsed dict meant a small
    cache and constant re-reads; this form is about 100 KB, so hundreds fit.
    """
    if cik in _cf_cache:
        return _cf_cache[cik]
    path = CACHE / f"facts_{cik:010d}.json"
    if not path.exists():
        return None
    try:
        with path.open() as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"{path.name} will not read: {type(exc).__name__}")
        return None
    out: dict[tuple[str, str], dict] = {}
    facts = data.get("facts") or {}
    for tax in ("us-gaap", "dei"):
        node_tax = facts.get(tax) or {}
        for tag in _CF_TAGS & set(node_tax):
            units = (node_tax.get(tag) or {}).get("units") or {}
            # The same unit order as before: USD, then per-share, then shares.
            unit = next((u for u in ("USD", "USD/shares", "shares") if u in units),
                        next(iter(units), None))
            if unit is None:
                continue
            rows = [r for r in (units.get(unit) or [])
                    if r.get("val") is not None and r.get("end")]
            if not rows:
                continue
            rows.sort(key=lambda r: (str(r.get("filed", "")), str(r.get("accn", ""))))
            out[(tax, tag)] = {
                "filed": _days([r.get("filed") for r in rows]),
                "end": _days([r["end"] for r in rows]),
                "start": _days([r.get("start") or pd.NaT for r in rows]),
                "val": np.array([float(r["val"]) for r in rows], dtype=float),
            }
    if len(_cf_cache) >= _CF_KEEP:
        _cf_cache.pop(next(iter(_cf_cache)))
    _cf_cache[cik] = out
    return out


def _cf_rows(cik: int, tag: str, taxonomy: str, asof: pd.Timestamp) -> list[dict]:
    data = _cf(cik)
    if not data:
        return []
    node = data.get((taxonomy, tag))
    if not node:
        return []
    cut = int(np.searchsorted(node["filed"],
                              np.datetime64(pd.Timestamp(asof), "D").astype(int),
                              side="right"))
    out = []
    for i in range(cut):
        start = node["start"][i]
        out.append({"end": pd.Timestamp(int(node["end"][i]), unit="D"),
                    "start": pd.NaT if start == _NAT else pd.Timestamp(int(start), unit="D"),
                    "val": float(node["val"][i]),
                    "filed": pd.Timestamp(int(node["filed"][i]), unit="D"),
                    "source": "companyfacts"})
    return out


# ---------------------------------------------------------- source 3: frames
_frames_state: bool | None = None


def _frames_on() -> bool:
    """Is the frames cache present and non-empty? Asked once, not per tag."""
    global _frames_state
    if _frames_state is None:
        try:
            _frames_state = bool(FRAME_DIR.exists() and any(FRAME_DIR.iterdir()))
        except OSError:
            _frames_state = False
    return _frames_state


def _frame_rows(cik: int, tag: str, taxonomy: str, asof: pd.Timestamp,
                fy: int) -> list[dict]:
    """Frames hold the value of record today, so they are used last.

    The file name carries the period, so the period is known even though the
    payload is not. An empty FRAME_DIR means this source is simply off.
    """
    if not _frames_on():
        return []
    out = []
    for period in (f"CY{fy}Q4I", f"CY{fy}"):
        path = FRAME_DIR / f"{taxonomy}_{tag}_{period}.json.gz"
        if not path.exists():
            continue
        try:
            with gzip.open(path, "rt") as fh:
                got = json.load(fh)
        except (OSError, ValueError):
            continue
        if str(cik) in got or int(cik) in got:
            val = got.get(str(cik), got.get(int(cik)))
            out.append({"end": pd.Timestamp(year=fy, month=12, day=31),
                        "val": float(val), "filed": asof, "source": "frames",
                        "period": period})
    return out


# --------------------------------------------- source 4: SEC data sets (DERA)
DERA_ANNUAL = CACHE / "dera_annual.csv"
_dera: pd.DataFrame | None = None


def _dera_frame() -> pd.DataFrame | None:
    """The annual table from tools/dera_build.py, read once, or None.

    This source is the last resort, not a fourth equal: `num.txt` loses the XBRL
    context, so a value can come from a segment instead of the consolidated
    total. The reader matched the company's own facts file on 45 of 57 values
    (79%), so every value from here is marked unverified.
    """
    global _dera
    if _dera is None:
        try:
            d = pd.read_csv(DERA_ANNUAL, dtype={"period_end": str, "filed": str})
            # The SEC writes a date as 20120930. Read as text and give the format,
            # or pandas reads the number as seconds and every date becomes 1970.
            for col in ("period_end", "filed"):
                d[col] = pd.to_datetime(d[col], format="mixed", errors="coerce")
            _dera = d.dropna(subset=["period_end", "filed"])
        except (OSError, ValueError, KeyError) as exc:
            print(f"dera_annual.csv not read: {type(exc).__name__}")
            _dera = pd.DataFrame()
    return _dera if len(_dera) else None


def _dera_year(cik: int, fiscal_year: int, asof: pd.Timestamp
               ) -> tuple[dict, dict, pd.Timestamp | None]:
    """One company-year from the SEC data sets, or nothing. Never fetches."""
    d = _dera_frame()
    if d is None:
        return {}, {}, None
    mine = d[d["cik"] == int(cik)]
    if mine.empty:
        return {}, {}, None
    mine = mine[mine["filed"] <= pd.Timestamp(asof)]
    if mine.empty:
        return {}, {}, None
    keep = mine[[e.year == fiscal_year or (e.year == fiscal_year + 1 and e.month <= 3)
                 for e in mine["period_end"]]]
    if keep.empty:
        return {}, {}, None
    keep = keep.sort_values(["period_end", "filed"])
    end = pd.Timestamp(keep["period_end"].iloc[-1])
    row = keep[keep["period_end"] == end].iloc[-1]
    vals: dict[str, float] = {}
    filed: dict[str, pd.Timestamp] = {}
    for field in FIELD_ORDER:
        if field not in row.index:
            continue
        v = pd.to_numeric(row[field], errors="coerce")
        if np.isfinite(v):
            vals[field] = float(v)
            filed[field] = pd.Timestamp(row["filed"])
    return vals, filed, end


# ------------------------------------------------------------------ assembly
def _annual(rows: list[dict]) -> list[dict]:
    """Keep the full-year rows.

    Three ways to know a duration fact is a year: the period label says so, the
    quarter count is 4, or the span is 330 to 400 days. Any one is enough, so a
    source that carries only one of them still works.
    """
    out = []
    for r in rows:
        kind = str(r.get("period_kind", "")).lower()
        if kind in ("year", "annual"):
            out.append(r)
            continue
        q = r.get("quarters")
        try:
            q = float(q)
        except (TypeError, ValueError):
            q = float("nan")
        if np.isfinite(q):
            if int(q) == 4:
                out.append(r)
            continue
        start = r.get("start", pd.NaT)
        if pd.notna(start):
            days = (r["end"] - start).days
            if ANNUAL_DAYS[0] <= days <= ANNUAL_DAYS[1]:
                out.append(r)
        elif "period" in r and not str(r["period"]).endswith("I"):
            out.append(r)          # a frame named CY2019 is a year
    return out


def _fiscal_end(candidates: list[dict], fy: int) -> pd.Timestamp | None:
    """The period end that most annual facts share for this fiscal year."""
    ends = [r["end"] for r in candidates
            if r["end"].year == fy or (r["end"].year == fy + 1 and r["end"].month <= 3)]
    if not ends:
        return None
    return pd.Series(ends).mode().iloc[0]


def annual_facts(cik: int, fiscal_year: int, asof: pd.Timestamp) -> tuple[dict, dict]:
    """Every field build_panel needs for one company and one fiscal year.

    Returns ({field: value}, {field: source}). Values are strings? No: floats,
    NaN when no source had the field. The second dict also carries three keys
    that start with '_': the period end used, whether the row mixed periods, and
    the source of the pair.
    """
    asof = pd.Timestamp(asof)
    key = (int(cik), int(fiscal_year), int(np.datetime64(asof, "D").astype(int)))
    hit = _FACTS_MEMO.get(key)
    if hit is not None:
        # The builder asks for the same pair twice, once as the current year and
        # once as the previous year. A dict copy keeps a caller from editing the
        # memo by accident.
        return dict(hit[0]), dict(hit[1])
    fields: dict[str, float] = {}
    src: dict[str, str] = {}
    # The filing date and the period end behind each value. They are not written
    # to the panel; they let an audit prove that no value was filed after the
    # cut, and that every instant shares one period end.
    filed_of: dict[str, pd.Timestamp] = {}
    end_of: dict[str, pd.Timestamp] = {}

    def tag_rows(tag: str, taxonomy: str, is_duration: bool = False,
                 want_end: pd.Timestamp | None = None) -> list[dict]:
        """First source with a usable fact for this tag, at the year end if it has one.

        A source can have the tag and still not have the year for it: the HF
        extract dropped some year-end balance sheets, and a company may file
        only quarters. So a source that has the wanted period end is preferred,
        and the first source with any rows is the fallback.
        """
        fallback: list[dict] = []
        for rows in (_hf_rows(cik, tag, asof), _cf_rows(cik, tag, taxonomy, asof),
                     _frame_rows(cik, tag, taxonomy, asof, fiscal_year)):
            if not rows:
                continue
            if is_duration:
                rows = _annual(rows)
            if not rows:
                continue
            if want_end is not None and any(
                    abs((r["end"] - want_end).days) <= TOL_DAYS for r in rows):
                return rows
            if not fallback:
                fallback = rows
        return fallback

    # Pick the fiscal period end from the revenue and profit tags first: they
    # are the facts a company always files, so they anchor the year.
    anchors: list[dict] = []
    for tag in DURATION["rev"] + DURATION["ni"]:
        # Every source, not the first that answers. The extract can hold a tag
        # for a company and still be missing the year end: VZ 2019 has 48 revenue
        # rows and none at 31 December, so the year had no anchor at all.
        for source_rows in (_hf_rows(cik, tag, asof), _cf_rows(cik, tag, "us-gaap", asof),
                            _frame_rows(cik, tag, "us-gaap", asof, fiscal_year)):
            anchors += _annual(source_rows)
    end = _fiscal_end(anchors, fiscal_year)
    # No anchor means no year to attach a balance sheet to. Two causes: a misuse
    # (a cut before the year end) or a company the three sources above do not
    # cover, which is the companyfacts 404 of a registration shell. The SEC data
    # sets are tried before giving up, and every value they supply is marked
    # unverified, because their reader is right on 79% of values only.
    if end is None:
        dvals, dfiled, dend = _dera_year(cik, fiscal_year, asof)
        if dvals and dend is not None:
            box = {f: {cik: v} for f, v in dvals.items()}
            fill_derived(box)
            newest = max((d for d in dfiled.values() if pd.notna(d)), default=pd.NaT)
            for f, d in box.items():
                if f not in dvals and np.isfinite(d.get(cik, np.nan)):
                    dvals[f] = float(d[cik])
                    if pd.notna(newest):
                        dfiled[f] = newest
            src = {f: "dera(unverified)" for f in dvals}
            src["_period_end"] = dend.date().isoformat()
            src["_mixed"] = ""
            src["_fields"] = ",".join(sorted(f for f in dvals if f in FIELD_ORDER))
            src["_filed"] = ";".join(f"{f}={d.date().isoformat()}"
                                      for f, d in sorted(dfiled.items()) if pd.notna(d))
            src["_ends"] = ";".join(f"{f}={dend.date().isoformat()}" for f in dvals)
            _FACTS_MEMO[key] = (dvals, dict(src))
            return dict(dvals), dict(src)
        src = {"_period_end": "", "_mixed": "", "_fields": "", "_unanchored": "1",
               "_filed": "", "_ends": ""}
        _FACTS_MEMO[key] = ({}, src)
        return {}, dict(src)

    shares_tax, shares_tag, _shares_unit = SHARES_TAG

    for field in FIELD_ORDER:
        if field == "shares":
            taxonomy, tags = shares_tax, [shares_tag]
            is_duration = False
        else:
            tags = INSTANT[field] if field in INSTANT else DURATION[field]
            taxonomy, is_duration = "us-gaap", field in DURATION
        chosen = np.nan
        chosen_src = ""
        chosen_mixed = False      # did the value kept so far come from another period?
        stale_shares = False      # the share count is not this fiscal year's
        # Earlier tag in the list wins, as in build_panel.merged().
        for tag in reversed(tags):
            rows = tag_rows(tag, taxonomy, is_duration=is_duration, want_end=end)
            if not rows:
                continue
            if field == "shares":
                # A cover share count is dated at the cover date, about two
                # months after the fiscal year end, so it never matches `end`.
                # Without this bound the latest cover count before the cut
                # answered for every fiscal year: HD 2015 and 2014 both read
                # 1,244,007,307 shares filed 2016-05-24, so year-over-year
                # share change was exactly 0 in 2,994 panel rows, and the
                # low-issuance signal sat at zero for 44% of the sample.
                window = [r for r in rows if -45 <= (r["end"] - end).days <= 300]
                if window:
                    # The count to use is the one filed with this year's 10-K:
                    # the first cover date after the year end. A later cover
                    # (a 10-Q six months on) is already a different count.
                    # rows[-1] is the row the loop keeps, so put the best last.
                    window.sort(key=lambda r: (0 if r["end"] >= end else 1,
                                               abs((r["end"] - end).days)), reverse=True)
                    rows = window
                else:
                    # No cover count for this fiscal year. Keep the nearest one
                    # before the cut, because a market cap still needs a count,
                    # and label the row mixed: the count is not this year's, so
                    # its year-over-year change is not an issue of new shares.
                    stale_shares = True
            if end is not None:
                exact = [r for r in rows if r["end"] == end]
                near = [r for r in rows if abs((r["end"] - end).days) <= TOL_DAYS]
                mixed = False
                if exact:
                    same = exact
                elif near:
                    same = near          # the same year, a 52/53-week label
                elif is_duration:
                    continue            # never pair a year with a shorter period
                else:
                    # Keep the row, but say that its period is not the year end.
                    # Shares are dated at the cover date by rule, so they are
                    # never a mixed period: they do not enter the ratio.
                    #
                    # The row must still belong to this year. Without a bound,
                    # a 2010 row took the newest balance sheet for a field the
                    # year never filed: AAL 2016 carried a current-debt figure
                    # from 2013-09-30, and 52 rows got asset growth of exactly
                    # 0 because the "previous" year resolved to the same one.
                    # A share count is cover-dated, so it may sit up to about
                    # ten months after the year end; a balance sheet may not.
                    upper = 300 if field == "shares" else 30
                    near_year = [r for r in rows if -400 <= (r["end"] - end).days <= upper]
                    if not near_year:
                        continue
                    same = near_year[-1:]
                    mixed = field != "shares" or stale_shares
            else:
                same = rows[-1:]
                mixed = False
            # A value that matches the year end beats a tag that outranks it but
            # only has another period. Before this rule, a ranked tag with a
            # quarter-end value replaced a good year-end one, which is where the
            # stray-field count came from.
            if np.isfinite(chosen) and not chosen_mixed and mixed:
                continue
            last = max(same, key=lambda r: (str(r.get("filed")), r["val"] == r["val"]))
            if np.isfinite(last["val"]):
                chosen = float(last["val"])
                chosen_src = last["source"] + (":mixed" if mixed else "")
                chosen_mixed = mixed
                filed_of[field] = last["filed"]
                end_of[field] = last["end"]
        fields[field] = chosen
        src[field] = chosen_src

    # The statements table is the fourth place to look, and it is where most of
    # the missing gross profit sits. It is filled field by field, so a table row
    # never replaces a tag value.
    wide, wide_filed = _wide_statement(cik, end, asof)
    for f, col in WIDE_FIELDS.items():
        if not np.isfinite(fields.get(f, np.nan)) and np.isfinite(wide.get(f, np.nan)):
            fields[f] = float(wide[f])
            src[f] = f"hf_wide.{col}"
            filed_of[f] = wide_filed.get(f, pd.NaT)
            end_of[f] = end

    # The same two derived fills the builder makes: liabilities from assets and
    # equity, gross profit from revenue and cost, revenue from gross profit and
    # cost, EBIT from pre-tax and interest.
    box = {f: {cik: v} for f, v in fields.items() if np.isfinite(v)}
    fill_derived(box)
    known = [v for v in filed_of.values() if pd.notna(v)]
    for f, d in box.items():
        if f in fields and not np.isfinite(fields[f]) and np.isfinite(d.get(cik, np.nan)):
            fields[f] = float(d[cik])
            src[f] = "derived"
            # A derived value is no newer than its newest input, so the newest
            # input date is a safe upper bound for the audit.
            if known:
                filed_of[f] = max(known)
            end_of[f] = end

    # Share counts: the dei cover tag is rare in the slim extract, so 40% of
    # rows lost a name for that reason alone. The wide table carries an annual
    # share count for most companies. Prefer shares outstanding; a weighted
    # basic count is the cross-check, because shares *issued* can sit at one
    # number for a decade (KO showed 7.04 bn against 4.32 bn).
    if not np.isfinite(fields.get("shares", np.nan)):
        got, how, when = _wide_shares(cik, end, asof)
        if np.isfinite(got) and got > 0:
            fields["shares"] = float(got)
            src["shares"] = how
            filed_of["shares"] = when
            end_of["shares"] = end

    src["_period_end"] = end.date().isoformat() if end is not None else ""
    src["_filed"] = ";".join(f"{f}={(d.date().isoformat())}" for f, d in sorted(filed_of.items())
                              if pd.notna(d))
    src["_ends"] = ";".join(f"{f}={(d.date().isoformat())}" for f, d in sorted(end_of.items())
                             if pd.notna(d))
    src["_mixed"] = ",".join(sorted(f for f, s in src.items() if s.endswith(":mixed")))
    src["_fields"] = ",".join(sorted(f for f in FIELD_ORDER if np.isfinite(fields.get(f, np.nan))))
    _FACTS_MEMO[key] = (fields, src)
    return dict(fields), dict(src)


# ------------------------------------------------------------------ selfcheck
def _preamble() -> list[str]:
    """The rules and the two traps, written once for both modes."""
    return [
        "# One view of the fundamentals",
        f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Generated by "
        "tools/facts_sources.py; do not edit by hand.", "",
        "`annual_facts(cik, fiscal_year, asof)` returns the fields build_panel needs,",
        "plus the source of each field. Sources, in order: Hugging Face ZipLime facts,",
        "SEC companyfacts, SEC frames. A field is taken from the first source that has",
        "it, so the three are used together and nothing is switched off.", "",
        "A company-year that no source covers at all is then read from the SEC",
        "quarterly data sets (`cache/dera_annual.csv`, built by `tools/dera_build.py`).",
        "Those values carry the marker `dera(unverified)`: that reader is right on 79%",
        "of values only, because the data sets lose the XBRL context.", "",
        "Two rules: a fact is used only when it was filed on or before `asof`, and the",
        "balance sheet and the income statement must share one period end.", "",
        "## Traps found while testing", "",
        "- **A ticker is not a company.** SEC's current ticker file maps XOM to CIK",
        "  2115436, ExxonMobil Holdings Corp, a 2026 reorganisation. Exxon's history is",
        "  under CIK 34088. A CIK taken from today's ticker file can have no history at",
        "  all, so a membership row must keep the CIK of its own era.",
        "- **Shares are not a balance sheet item.** The share count is dated at the",
        "  filing's cover date, not the fiscal year end, so it is never called a mixed",
        "  period.", "",
        "## What the pairing rule changes", "",
        "Each test company is read at its own year end: Apple at 30 September, Microsoft",
        "at 30 June, Coca-Cola at 31 December. The current panel pairs a December",
        "balance sheet with the nearest calendar-year income statement, which is the",
        "1.54-point gap measured in reports/lookahead.md. This layer cannot produce that",
        "mix: a fact whose period end differs from the year end is either dropped or",
        "labelled `:mixed`, so the count of mixed fields is visible instead of assumed.",
        "",
        f"hf_slim.parquet: {'found' if HF_SLIM.exists() else 'NOT on disk yet'}",
        f"frames cache: {'found' if FRAME_DIR.exists() and any(FRAME_DIR.iterdir()) else 'empty'}",
        "",
    ]


def coverage(names: int) -> int:
    """How many panel rows could be rebuilt from each source, by year."""
    panel = pd.read_csv(ROOT / "data" / "panel.csv")
    members = pd.read_csv(ROOT / "sp500_membership.csv", dtype=str).fillna("")
    members["cik"] = pd.to_numeric(members["cik"], errors="coerce")
    pick = (members.dropna(subset=["cik"]).drop_duplicates("ticker")
            .head(names)[["ticker", "cik"]])
    want = set(panel["ticker"])
    pick = pick[pick["ticker"].isin(want)]
    rows, by_year = [], {}
    for ticker, cik in zip(pick["ticker"], pick["cik"]):
        for fy in range(2010, 2026):
            fields, src = annual_facts(int(cik), fy, pd.Timestamp(year=fy + 1, month=7, day=1))
            ok = all(np.isfinite(fields.get(f, np.nan)) for f in ("assets", "ni", "shares"))
            if not ok:
                continue
            who = src.get("assets") or "?"
            rows.append((ticker, fy, who))
            by_year.setdefault(fy, {"rows": 0, "hf": 0, "companyfacts": 0,
                                    "frames": 0, "dera": 0})
            by_year[fy]["rows"] += 1
            for key in ("hf", "companyfacts", "frames", "dera"):
                if who.startswith(key):
                    by_year[fy][key] += 1
    lines = _preamble() + [
             f"Names tested: {len(pick)} of the panel, years 2010-2025.",
             "A row counts when assets, net income and shares are all present.", "",
             "| Year | Rows | From HF | From companyfacts | From frames | From dera |",
             "|---|---|---|---|---|---|"]
    for fy in sorted(by_year):
        v = by_year[fy]
        lines.append(f"| {fy} | {v['rows']} | {v['hf']} | {v['companyfacts']} | {v['frames']} | "
                     f"{v['dera']} |")
    total = len(rows)
    lines += ["", f"Total rows: {total} for {len(pick)} names.", ""]
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"wrote {REPORT.relative_to(ROOT)}: {total} rebuildable rows for {len(pick)} names")
    return 0


def selfcheck() -> int:
    # Read the CIK from the membership file, not from today's ticker list: that
    # list pointed XOM at the 2026 holding company, which has no history.
    cases = [(21344, "KO", 2023), (_member_cik("XOM", 34088), "XOM", 2023),
             (320193, "AAPL", 2023),
             (789019, "MSFT (June year end)", 2023)]
    lines = _preamble() + [
             "| Company | Year | Source of assets | Source of revenue | Period end | Fields filled |",
             "|---|---|---|---|---|---|"]
    for cik, name, fy in cases:
        fields, src = annual_facts(cik, fy, pd.Timestamp(year=fy + 1, month=7, day=1))
        filled = sum(1 for f in FIELD_ORDER if np.isfinite(fields.get(f, np.nan)))
        lines.append(f"| {name} | {fy} | {src.get('assets') or '-'} | {src.get('rev') or '-'} | "
                     f"{src.get('_period_end') or '-'} | {filled} of {len(FIELD_ORDER)} |")
        print(f"{name} {fy}: assets {fields.get('assets')}, rev {fields.get('rev')}, "
              f"end {src.get('_period_end')}, filled {filled}/{len(FIELD_ORDER)}, "
              f"mixed {src.get('_mixed') or 'none'}")
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text("\n".join(lines) + "\n")
    print(f"\nwrote {REPORT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument("--coverage", type=int, default=0, metavar="N")
    args = ap.parse_args()
    if args.coverage:
        raise SystemExit(coverage(args.coverage))
    raise SystemExit(selfcheck())
