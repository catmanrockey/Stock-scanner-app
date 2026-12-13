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
FIELD_ORDER = list(INSTANT) + list(DURATION) + ["shares"]

_hf_cache: pd.DataFrame | None = None
_hf_tried = False
_cf_cache: dict[int, dict] = {}
_hf_cik: dict[int, pd.DataFrame] = {}
_hf_tag: dict[tuple[int, str], pd.DataFrame] = {}
_CF_KEEP = 8  # companyfacts files are 3.8 MB each in memory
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


def _wide_shares(cik: int, end: pd.Timestamp | None) -> tuple[float, str]:
    """Annual shares for this CIK and period end, on the stated basis."""
    w = _wide_frame()
    if w is None:
        return float("nan"), ""
    mine = w[w["cik"] == cik]
    if end is not None:
        mine = mine[mine["period_end"] == end]
    if mine.empty:
        return float("nan"), ""
    for col, name in (("shares_outstanding", "hf_wide.outstanding"),
                      ("shares_basic_weighted", "hf_wide.basic_weighted")):
        if col not in mine.columns:
            continue
        vals = pd.to_numeric(mine[col], errors="coerce").dropna()
        vals = vals[vals > 0]
        if len(vals):
            return float(vals.iloc[-1]), name
    return float("nan"), ""


def _hf_for_cik(cik: int) -> pd.DataFrame | None:
    """One company's rows, sliced once and split by tag.

    Filtering the whole file per tag cost about a second a company-year, which
    made a full rebuild a one-hour job. Each tag is cut once per company.
    """
    d = hf_frame()
    if d is None:
        return None
    if cik in _hf_cik:
        return _hf_cik[cik]
    part = d[d["cik"] == cik]
    if len(_hf_cik) >= _HF_KEEP:
        old = next(iter(_hf_cik))
        _hf_cik.pop(old)
        for key in [k for k in _hf_tag if k[0] == old]:
            _hf_tag.pop(key, None)
    _hf_cik[cik] = part
    for tag, g in part.groupby("tag", sort=False):
        _hf_tag[(cik, tag)] = g
    return part


def _hf_rows(cik: int, tag: str, asof: pd.Timestamp) -> list[dict]:
    """One row per period end: the last value filed on or before `asof`."""
    part = _hf_tag.get((cik, tag))
    if part is None:
        if _hf_for_cik(cik) is None:
            return []
        part = _hf_tag.get((cik, tag))
        if part is None:
            return []
    part = part[part["filed_date"] <= asof]
    if part.empty:
        return []
    order = ["knowledge", "filed_date"] if "knowledge" in part.columns else ["filed_date"]
    part = part.sort_values(order).drop_duplicates(subset=["period_end"], keep="last")
    out = []
    for row in part.itertuples(index=False):
        rec = {"end": row.period_end, "val": float(row.value),
               "filed": row.filed_date, "source": "hf"}
        # The period length is what says whether a duration fact is a year.
        for col in ("quarters", "period_kind", "start"):
            if hasattr(row, col):
                rec[col] = getattr(row, col)
        out.append(rec)
    return out


# ------------------------------------------------- source 2: companyfacts JSON
def _cf(cik: int) -> dict | None:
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
    if len(_cf_cache) >= _CF_KEEP:
        _cf_cache.pop(next(iter(_cf_cache)))
    _cf_cache[cik] = data
    return data


def _cf_unit(data: dict, taxonomy: str, tag: str) -> str | None:
    """The unit a company reports a tag in: USD for money, shares for counts."""
    node = data.get("facts", {}).get(taxonomy, {}).get(tag)
    if not node:
        return None
    units = node.get("units", {})
    for want in ("USD", "USD/shares", "shares"):
        if want in units:
            return want
    return next(iter(units), None)


def _cf_rows(cik: int, tag: str, taxonomy: str, asof: pd.Timestamp) -> list[dict]:
    data = _cf(cik)
    if data is None:
        return []
    unit = _cf_unit(data, taxonomy, tag)
    if unit is None:
        return []
    rows = data["facts"][taxonomy][tag]["units"][unit]
    keep = [r for r in rows if str(r.get("filed", "")) <= asof.date().isoformat()]
    if not keep:
        return []
    keep.sort(key=lambda r: (str(r.get("filed", "")), str(r.get("accn", ""))))
    out = []
    for r in keep:
        val = r.get("val")
        end = r.get("end")
        if val is None or end is None:
            continue
        out.append({"end": pd.Timestamp(end),
                    "start": pd.Timestamp(r["start"]) if r.get("start") else pd.NaT,
                    "val": float(val), "filed": pd.to_datetime(r.get("filed")),
                    "source": "companyfacts"})
    return out


# ---------------------------------------------------------- source 3: frames
def _frame_rows(cik: int, tag: str, taxonomy: str, asof: pd.Timestamp,
                fy: int) -> list[dict]:
    """Frames hold the value of record today, so they are used last.

    The file name carries the period, so the period is known even though the
    payload is not. An empty FRAME_DIR means this source is simply off.
    """
    if not FRAME_DIR.exists():
        return []
    unit = "shares" if taxonomy == "dei" else "USD"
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
    fields: dict[str, float] = {}
    src: dict[str, str] = {}

    def tag_rows(tag: str, taxonomy: str, is_duration: bool = False) -> list[dict]:
        """First source with a usable fact for this tag.

        A source can have the tag and still not have a year for it: the HF
        extract may be half written, and a company may file only quarters. In
        that case the next source is asked, so one thin source cannot blank a
        field that another source holds.
        """
        for rows in (_hf_rows(cik, tag, asof), _cf_rows(cik, tag, taxonomy, asof),
                     _frame_rows(cik, tag, taxonomy, asof, fiscal_year)):
            if not rows:
                continue
            if is_duration:
                rows = _annual(rows)
            if rows:
                return rows
        return []

    # Pick the fiscal period end from the revenue and profit tags first: they
    # are the facts a company always files, so they anchor the year.
    anchors: list[dict] = []
    for tag in DURATION["rev"] + DURATION["ni"]:
        anchors += tag_rows(tag, "us-gaap", is_duration=True)
    end = _fiscal_end(anchors, fiscal_year)

    instant_tags = {t for tags in INSTANT.values() for t in tags}
    duration_tags = {t for tags in DURATION.values() for t in tags}
    shares_tax, shares_tag, shares_unit = SHARES_TAG

    for field in FIELD_ORDER:
        if field == "shares":
            taxonomy, tags = shares_tax, [shares_tag]
            is_duration = False
        else:
            tags = INSTANT[field] if field in INSTANT else DURATION[field]
            taxonomy, is_duration = "us-gaap", field in DURATION
        chosen = np.nan
        chosen_src = ""
        # Earlier tag in the list wins, as in build_panel.merged().
        for tag in reversed(tags):
            rows = tag_rows(tag, taxonomy, is_duration=is_duration)
            if not rows:
                continue
            if end is not None:
                same = [r for r in rows if r["end"] == end]
                mixed = False
                if not same and not is_duration:
                    # Keep the row, but say that its period is not the year end.
                    # Shares are dated at the cover date by rule, so they are
                    # never a mixed period: they do not enter the ratio.
                    same, mixed = rows[-1:], field != "shares"
                if not same:
                    continue
            else:
                same = rows[-1:]
                mixed = False
            last = max(same, key=lambda r: (str(r.get("filed")), r["val"] == r["val"]))
            if np.isfinite(last["val"]):
                chosen = float(last["val"])
                chosen_src = last["source"] + (":mixed" if mixed else "")
        fields[field] = chosen
        src[field] = chosen_src

    # The same two derived fills the builder makes: liabilities from assets and
    # equity, gross profit from revenue and cost, EBIT from pre-tax and interest.
    box = {f: {cik: v} for f, v in fields.items() if np.isfinite(v)}
    fill_derived(box)
    for f, d in box.items():
        if f in fields and not np.isfinite(fields[f]) and np.isfinite(d.get(cik, np.nan)):
            fields[f] = float(d[cik])
            src[f] = "derived"

    # Share counts: the dei cover tag is rare in the slim extract, so 40% of
    # rows lost a name for that reason alone. The wide table carries an annual
    # share count for most companies. Prefer shares outstanding; a weighted
    # basic count is the cross-check, because shares *issued* can sit at one
    # number for a decade (KO showed 7.04 bn against 4.32 bn).
    if not np.isfinite(fields.get("shares", np.nan)):
        got, how = _wide_shares(cik, end)
        if np.isfinite(got) and got > 0:
            fields["shares"] = float(got)
            src["shares"] = how

    src["_period_end"] = end.date().isoformat() if end is not None else ""
    src["_mixed"] = ",".join(sorted(f for f, s in src.items() if s.endswith(":mixed")))
    src["_fields"] = ",".join(sorted(f for f in FIELD_ORDER if np.isfinite(fields.get(f, np.nan))))
    return fields, src


# ------------------------------------------------------------------ selfcheck
def _preamble() -> list[str]:
    """The rules and the two traps, written once for both modes."""
    return [
        "# One view of the fundamentals", "",
        "`annual_facts(cik, fiscal_year, asof)` returns the fields build_panel needs,",
        "plus the source of each field. Sources, in order: Hugging Face ZipLime facts,",
        "SEC companyfacts, SEC frames. A field is taken from the first source that has",
        "it, so the three are used together and nothing is switched off.", "",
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
            by_year.setdefault(fy, {"rows": 0, "hf": 0, "companyfacts": 0, "frames": 0})
            by_year[fy]["rows"] += 1
            for key in ("hf", "companyfacts", "frames"):
                if who.startswith(key):
                    by_year[fy][key] += 1
    lines = _preamble() + [
             f"Names tested: {len(pick)} of the panel, years 2010-2025.",
             "A row counts when assets, net income and shares are all present.", "",
             "| Year | Rows | From HF | From companyfacts | From frames |",
             "|---|---|---|---|---|"]
    for fy in sorted(by_year):
        v = by_year[fy]
        lines.append(f"| {fy} | {v['rows']} | {v['hf']} | {v['companyfacts']} | {v['frames']} |")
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
