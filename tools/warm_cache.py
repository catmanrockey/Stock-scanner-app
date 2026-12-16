#!/usr/bin/env python3
"""Keep the SEC companyfacts cache warm, and write a small manifest of it.

The app reads `cache/facts_<CIK10>.json`, one file per company, and git ignores
them: they are large (about 3.3 MB each) and can be fetched again. That means a
fresh clone, a new machine or a restart of the host starts with an empty cache,
and the app has to download the whole set again before it can show filings.

This tool does two jobs:

    python3 tools/warm_cache.py --check    # how warm is the cache? exit 1 if short
    python3 tools/warm_cache.py --fill     # fetch the missing member names
    python3 tools/warm_cache.py            # check, then fill if short

`--check` reads the directory (one stat per file) and prints the count, the
total size and the oldest file. It exits 0 when at least 600 files are present
and 1 when it is short, so a workflow or a deploy script can test it.

`--fill` asks the SEC only for member CIKs that have no usable file, and stops
after `--limit` names (default 60) so one run cannot take forever. It uses the
same throttled, retried `sec_get` as the rest of the tools. Each reply is
written to a unique `*.part` name and renamed into place, so a killed run, or
two runs at once, never leaves a half-written JSON that a later run trusts.

The manifest at `cache/facts_manifest.json` records one line per company (bytes
and modification time) so the set is visible without scanning 2.6 GB of files.
When the full map would pass 1 MB it writes the summary only.

No key is read, printed or written: the SEC asks for a contact address in the
request header, and that sits in `tools/sec_helpers.py`.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

DEFAULT_CACHE = ROOT / "cache"
MANIFEST_NAME = "facts_manifest.json"
MIN_FILES = 600           # below this the cache counts as cold
MIN_BYTES = 1000          # a real companyfacts file is megabytes; this is a floor
MANIFEST_CAP = 1_000_000  # 1 MB: above this the manifest keeps the summary only

# Every list that can name a member CIK. Missing files are skipped.
MEMBERSHIP = (
    "sp500_membership.csv",
    "data/sp400_membership.csv",
    "data/sp600_membership.csv",
    "data/sp600_membership_pit.csv",
)
HOLDING_MAP = ROOT / "data" / "holding_cik_map.csv"


# ------------------------------------------------------------------ paths
def cache_dir(raw: str | None) -> Path:
    """The cache directory, and a refusal to write anywhere outside the repo.

    `--cache` exists so a test can point at a scratch folder. It must still sit
    inside the repository: the tool never writes to a path a caller picked
    outside it, and never deletes anything.
    """
    path = Path(raw).resolve() if raw else DEFAULT_CACHE.resolve()
    if path != ROOT and ROOT not in path.parents:
        raise SystemExit(f"refusing to write outside the repository: {path}")
    return path


def _size(n: float) -> str:
    if n >= 1e9:
        return f"{n / 1e9:.2f} GB"
    if n >= 1e6:
        return f"{n / 1e6:.1f} MB"
    if n >= 1e3:
        return f"{n / 1e3:.0f} KB"
    return f"{n:.0f} B"


def _day(ts: float) -> str:
    return datetime.date.fromtimestamp(ts).isoformat()


# ------------------------------------------------------------------ scan
def scan(cache: Path) -> dict[str, dict]:
    """cik -> {bytes, mtime} for each facts file. One pass, no JSON parsing."""
    out: dict[str, dict] = {}
    for path in cache.glob("facts_*.json"):
        cik = path.stem.split("_", 1)[-1]
        try:
            st = path.stat()
        except OSError:
            continue
        if st.st_size < MIN_BYTES:
            continue  # an empty stub is not a usable facts file
        out[cik] = {"bytes": st.st_size, "mtime": _day(st.st_mtime)}
    return out


def totals(entries: dict[str, dict]) -> dict:
    if not entries:
        return {"files": 0, "bytes": 0, "oldest": "", "newest": ""}
    days = [e["mtime"] for e in entries.values() if e.get("mtime")]
    return {
        "files": len(entries),
        "bytes": sum(e.get("bytes", 0) for e in entries.values()),
        "oldest": min(days) if days else "",
        "newest": max(days) if days else "",
    }


def have(cache: Path, cik: int) -> bool:
    """A file is usable when it exists and is not an empty stub."""
    try:
        return (cache / f"facts_{cik:010d}.json").stat().st_size >= MIN_BYTES
    except OSError:
        return False


def member_ciks() -> list[int]:
    """Every member CIK the saved lists name, plus the repaired holding CIKs."""
    import pandas as pd

    ciks: set[int] = set()
    for name in MEMBERSHIP:
        path = ROOT / name
        if not path.exists():
            continue
        try:
            d = pd.read_csv(path, dtype=str).fillna("")
        except (OSError, ValueError):
            continue
        if "cik" not in d.columns:
            continue
        for c in pd.to_numeric(d["cik"], errors="coerce").dropna():
            ciks.add(int(c))
    if HOLDING_MAP.exists():
        try:
            h = pd.read_csv(HOLDING_MAP, dtype=str).fillna("")
            col = "candidate_cik" if "candidate_cik" in h.columns else "shell_cik"
            for c in pd.to_numeric(h.get(col), errors="coerce").dropna():
                ciks.add(int(c))
        except (OSError, ValueError):
            pass
    return sorted(c for c in ciks if c > 0)


# ------------------------------------------------------------------ manifest
def write_manifest(cache: Path, entries: dict[str, dict]) -> Path:
    """Write the manifest, or its summary when the full map is too big."""
    path = cache / MANIFEST_NAME
    t = totals(entries)
    body: dict = {"checked": datetime.datetime.now(datetime.timezone.utc)
                  .strftime("%Y-%m-%d %H:%M UTC"), "summary": t}
    full = dict(body, files=dict(sorted(entries.items())))
    text = json.dumps(full, separators=(",", ":"), sort_keys=False)
    if len(text) > MANIFEST_CAP:
        text = json.dumps(body, separators=(",", ":"))
    try:
        tmp = cache / f"{MANIFEST_NAME}.{os.getpid()}.part"
        tmp.write_text(text)
        os.replace(tmp, path)
    except OSError as exc:
        print(f"note: manifest not written: {type(exc).__name__}", flush=True)
    return path


# ------------------------------------------------------------------ fill
def fetch(cache: Path, ciks: list[int], limit: int) -> tuple[int, int]:
    """Ask the SEC for the names that have no file. Returns (saved, failed)."""
    from sec_helpers import sec_get  # throttled, retried; no key involved

    todo = [c for c in ciks if not have(cache, c)]
    if limit > 0:
        todo = todo[:limit]
    saved = failed = 0
    for i, cik in enumerate(todo, 1):
        # Another run may have finished this name since the list was made.
        if have(cache, cik):
            continue
        url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
        # cache_name=None: this tool writes the file itself, with a name that no
        # second run can share, so two runs cannot interleave one file.
        r = sec_get(url, cache_name=None, timeout=40)
        if r is not None and r.status_code == 200:
            path = cache / f"facts_{cik:010d}.json"
            part = cache / f".facts_{cik:010d}.json.{os.getpid()}.part"
            try:
                part.write_bytes(r.content)
                os.replace(part, path)
                Path(str(path) + ".date").write_text(
                    datetime.date.today().isoformat())
                saved += 1
            except OSError as exc:
                failed += 1
                print(f"{cik}: could not write ({type(exc).__name__})", flush=True)
                try:
                    part.unlink()
                except OSError:
                    pass
        else:
            failed += 1
            print(f"{cik}: no file ({'no answer' if r is None else r.status_code})",
                  flush=True)
        if i % 25 == 0:
            print(f"{i} of {len(todo)} asked, {saved} saved, {failed} failed",
                  flush=True)
    print(f"done: {saved} saved, {failed} failed, {len(todo)} asked", flush=True)
    return saved, failed


# ------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description="Keep the SEC companyfacts cache warm.")
    ap.add_argument("--check", action="store_true",
                    help="report the cache and exit 1 when it is short")
    ap.add_argument("--fill", action="store_true",
                    help="fetch the member CIKs that have no file")
    ap.add_argument("--limit", type=int, default=60,
                    help="stop after this many downloads in one run (0 = no limit)")
    ap.add_argument("--cache", default="",
                    help="cache directory inside the repo (for a test run)")
    args = ap.parse_args()

    cache = cache_dir(args.cache or None)
    cache.mkdir(parents=True, exist_ok=True)

    entries = scan(cache)
    t = totals(entries)
    print(f"[cache] {t['files']} facts files, {_size(t['bytes'])}, "
          f"oldest {t['oldest'] or 'none'}, newest {t['newest'] or 'none'}",
          flush=True)
    if t["files"] < MIN_FILES:
        print(f"[cache] short: {t['files']} of {MIN_FILES} needed", flush=True)
    if args.check:
        return 0 if t["files"] >= MIN_FILES else 1

    if args.fill or t["files"] < MIN_FILES:
        todo = [c for c in member_ciks() if not have(cache, c)]
        print(f"[fill] {len(todo)} member CIKs have no usable file; "
              f"asking for up to {args.limit or 'all'}", flush=True)
        if todo:
            fetch(cache, todo, args.limit)
        entries = scan(cache)
        t = totals(entries)
        print(f"[cache] {t['files']} facts files, {_size(t['bytes'])}", flush=True)
        write_manifest(cache, entries)
        print(f"[manifest] wrote {cache / MANIFEST_NAME}", flush=True)

    return 0 if t["files"] >= MIN_FILES else 1


if __name__ == "__main__":
    raise SystemExit(main())
