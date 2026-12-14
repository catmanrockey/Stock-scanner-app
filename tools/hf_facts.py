"""Read the ZipLime/company-fundamentals download and keep only what we need.

The dataset is 71 parquet files of SEC facts as filed (1.5 GB) plus a wide
table of 48 named concepts (0.13 GB). It is a new source, not a replacement:
tools/build_panel.py still uses the SEC frames API, and the cached companyfacts
files stay. This module writes two small local files that the other sources can
be merged with:

    cache/hf_slim.parquet   raw facts for the tags in INSTANT and DURATION, for
                            the CIKs in the membership files, one row per filing
                            version of a value. `version` 1 is the first filed.
    cache/hf_wide.parquet   one annual statement per company-year, 48 concepts,
                            with filed_date and accepted_at, so a point-in-time
                            read is a filter.

Both keep `filed_date` and `accepted_at`. The dataset states what was filed and
when, so the panel can be built from what was knowable on a date, not from
today's restated number.

Usage:
    python3 tools/hf_facts.py slim --src /tmp/hf      # raw tags, ~1-2 min
    python3 tools/hf_facts.py wide --src /tmp/hf      # annual statements
    python3 tools/hf_facts.py check                   # read both files back
"""
import argparse
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.dataset as ds
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from build_panel import DURATION, INSTANT, SHARES_TAG  # noqa: E402  same tag lists
from source_inventory import save_parquet  # noqa: E402  writes through .part

OUT_SLIM = ROOT / "cache" / "hf_slim.parquet"
OUT_WIDE = ROOT / "cache" / "hf_wide.parquet"
MEMBERSHIP = [ROOT / "sp500_membership.csv", ROOT / "data" / "sp400_membership.csv",
              ROOT / "data" / "sp600_membership.csv"]


def member_ciks() -> set[str]:
    """Every CIK in the three membership files, as the strings the feed uses."""
    out: set[str] = set()
    for path in MEMBERSHIP:
        if not path.exists():
            continue
        d = pd.read_csv(path, dtype=str).fillna("")
        v = pd.to_numeric(d.get("cik"), errors="coerce").dropna().astype("int64")
        # The feed writes CIKs zero-padded to ten characters (0000320193), the
        # membership files write the plain number; compare on the padded form.
        out |= {str(int(x)).zfill(10) for x in v}
    return out


def wanted_tags() -> list[str]:
    tags = {t for group in (INSTANT, DURATION) for ts in group.values() for t in ts}
    tags.add(SHARES_TAG[1])
    return sorted(tags)


def slim(src: Path, out: Path) -> None:
    facts = src / "data" / "facts"
    files = sorted(facts.glob("knowledge_quarter=*/part-*.parquet"))
    if not files:
        raise SystemExit(f"no facts files under {facts}")
    ciks, tags = member_ciks(), wanted_tags()
    print(f"facts files: {len(files)}; CIKs wanted: {len(ciks):,}; tags wanted: {len(tags)}",
          flush=True)
    frames, failed, rows_read = [], [], 0
    t0 = time.time()
    for i, path in enumerate(files, 1):
        quarter = path.parent.name.split("=", 1)[1]
        try:
            f = pq.ParquetFile(path)
            table = f.read(columns=["cik", "tag", "value", "unit", "period_end", "period_kind",
                                    "quarters", "form", "filed_date", "accepted_at"])
            d = table.to_pandas()
        except Exception as exc:  # keep the failure visible
            failed.append(f"{path.name}: {type(exc).__name__}: {exc}")
            continue
        rows_read += len(d)
        d = d[d["tag"].isin(tags) & d["cik"].isin(ciks)]
        # Keep dollar and share units only: a per-share or ratio unit under the
        # same tag would mix scales in one column.
        d = d[d["unit"].isin(["USD", "shares", "USD/shares"])]
        if len(d):
            d["knowledge_quarter"] = quarter
            frames.append(d)
        if i % 10 == 0:
            print(f"{i}/{len(files)} rows read {rows_read:,} kept "
                  f"{sum(len(x) for x in frames):,} {time.time() - t0:.0f}s", flush=True)
    if not frames:
        raise SystemExit("nothing kept: check the tag and CIK filters against the file schema")
    allrows = pd.concat(frames, ignore_index=True)
    # One row per filed version. `version` 1 is the first time the company filed
    # that value for that period; a later restatement is version 2, and so on.
    key = ["cik", "tag", "period_end", "period_kind"]
    allrows = allrows.sort_values(key + ["filed_date", "accepted_at"])
    allrows["version"] = allrows.groupby(key, dropna=False).cumcount() + 1
    allrows["versions"] = allrows.groupby(key, dropna=False)["version"].transform("max")
    out.parent.mkdir(parents=True, exist_ok=True)
    # The extract is a full rebuild, so a partial source folder would replace a
    # good file with a smaller one and every later read would quietly lose
    # names. Refuse to shrink; delete the file by hand to force it.
    if out.exists():
        old_rows = pq.ParquetFile(out).metadata.num_rows
        if len(allrows) < old_rows:
            raise SystemExit(f"refusing to save: {len(allrows):,} rows against "
                             f"{old_rows:,} already saved. Remove {out.name} to rebuild it.")
    save_parquet(allrows, out, index=False)
    size = out.stat().st_size / 1e6
    print(f"rows read {rows_read:,}; kept {len(allrows):,}; CIKs covered "
          f"{allrows['cik'].nunique():,} of {len(ciks):,}; {size:.1f} MB; "
          f"{time.time() - t0:.0f}s", flush=True)
    print(f"restated values: {int((allrows['versions'] > 1).sum()):,} of {len(allrows):,}",
          flush=True)
    for line in failed:
        print("FAILED", line, flush=True)


def wide(src: Path, out: Path) -> None:
    root = src / "data" / "fundamentals_wide"
    files = sorted(root.glob("period_year=*/part-*.parquet"))
    if not files:
        raise SystemExit(f"no wide files under {root}")
    ciks = member_ciks()
    cols = ["cik", "accession_number", "period_end", "quarters", "period_kind", "form",
            "fiscal_year", "fiscal_period", "filed_date", "accepted_at", "currency",
            "shares_outstanding_quality"]
    dataset = ds.dataset(str(root), format="parquet", partitioning="hive")
    names = set(dataset.schema.names)
    concepts = [c for c in dataset.schema.names if c not in cols]
    table = dataset.to_table(columns=[c for c in cols + concepts if c in names],
                             filter=(ds.field("cik").isin(sorted(ciks)))
                             & (ds.field("period_kind") == "year"))
    d = table.to_pandas()
    d = d[(d["fiscal_year"] >= 2008) & (d["fiscal_year"] <= 2026)]
    # A 10-K carries three years of income and two balance sheets, so the same
    # period end appears more than once, filed on different days. `version` 1
    # is the first filing of that statement; a later restatement is version 2.
    # Read as of a date with (filed_date <= cut) and version 1..n in that order.
    key = ["cik", "period_end"]
    d = d.sort_values(key + ["filed_date", "accepted_at"])
    d["version"] = d.groupby(key, dropna=False).cumcount() + 1
    d["versions"] = d.groupby(key, dropna=False)["version"].transform("max")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        old_rows = pq.ParquetFile(out).metadata.num_rows
        if len(d) < old_rows:
            raise SystemExit(f"refusing to save: {len(d):,} rows against {old_rows:,} "
                             f"already saved. Remove {out.name} to rebuild it.")
    save_parquet(d, out, index=False)
    print(f"annual statements kept: {len(d):,}; CIKs {d['cik'].nunique():,} of {len(ciks):,}; "
          f"{out.stat().st_size / 1e6:.1f} MB; years {int(d['fiscal_year'].min())}-"
          f"{int(d['fiscal_year'].max())}", flush=True)
    for c in ("total_assets", "revenue", "net_income", "total_equity", "shares_outstanding",
              "gross_profit", "operating_cash_flow", "total_liabilities"):
        if c in d:
            print(f"  {c}: {d[c].notna().mean() * 100:.1f}% present", flush=True)


def check() -> None:
    ok = True
    for path in (OUT_SLIM, OUT_WIDE):
        if not path.exists():
            print(f"MISSING {path.relative_to(ROOT)}")
            ok = False
            continue
        d = pd.read_parquet(path)
        print(f"{path.relative_to(ROOT)}: {len(d):,} rows, {len(d.columns)} cols, "
              f"CIKs {d['cik'].nunique():,}")
        if "filed_date" not in d or "period_end" not in d:
            print("  no filed_date or period_end: point-in-time read not possible")
            ok = False
    raise SystemExit(0 if ok else 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("slim")
    s.add_argument("--src", default="/tmp/hf")
    w = sub.add_parser("wide")
    w.add_argument("--src", default="/tmp/hf")
    sub.add_parser("check")
    args = ap.parse_args()
    if args.cmd == "slim":
        slim(Path(args.src), OUT_SLIM)
    elif args.cmd == "wide":
        wide(Path(args.src), OUT_WIDE)
    else:
        check()


if __name__ == "__main__":
    main()
