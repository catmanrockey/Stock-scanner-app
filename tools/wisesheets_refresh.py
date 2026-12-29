#!/usr/bin/env python3
"""Refresh recent as-reported Wisesheets facts for the two-week data job.

The free Wisesheets plan gives 5,000 requests a month and 5 years of history.
This tool reads WISESHEETS_API_KEY from the environment only and never prints,
logs or saves the key. It uses the shared request/cache helper in
tools/wisesheets_pit.py, fetches one ticker at a time, keeps all filing
versions (including superseded and amended rows) for point-in-time research,
and saves a compact gzipped CSV.

Default universe: current S&P 500 members from sp500_membership.csv.
Default limit: 500 tickers. That is 1 request per ticker per run, so the
1st-and-15th runs use about 1,000 of the 5,000 monthly requests. The quota
check caps a run before it can spend the monthly allowance.

Usage:
    python tools/wisesheets_refresh.py --check
    python tools/wisesheets_refresh.py --dry-run --limit 5
    python tools/wisesheets_refresh.py --refresh --limit 25
    python tools/wisesheets_refresh.py --refresh --tickers AAPL,MSFT,TKO
    python tools/wisesheets_refresh.py --refresh --output scratch/test.csv.gz

This is research data only. It does not change any score, rank, bucket, buy
zone, alert or frozen decision.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT = ROOT / "data" / "wisesheets_recent_facts.csv.gz"
MEMBERSHIP = ROOT / "sp500_membership.csv"
CACHE_DIR = ROOT / "cache" / "wisesheets"

DEFAULT_METRICS = (
    "revenue",
    "net_income",
    "eps_diluted",
    "eps_basic",
    "gross_profit",
    "operating_income",
    "capital_expenditures",
    "net_cash_from_operating_activities",
    "total_assets",
    "total_liabilities",
    "total_equity",
    "total_stockholders_equity",
    "shares_outstanding",
    "long_term_debt",
    "debt_current",
    "long_term_debt_current",
    "cash_and_cash_equivalents",
    "total_current_assets",
    "total_current_liabilities",
    "interest_expense",
)

COLUMNS = (
    "ticker", "metric", "period_end", "fiscal_year", "fiscal_period", "value",
    "unit", "filing_date", "available_date", "accession", "is_superseded",
    "is_amendment", "source_tag", "fetched_utc",
)

DEFAULT_LIMIT = 500
DEFAULT_SLEEP = 0.35
MIN_MONTHLY_BUFFER = 10


def _now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _period_for(today: datetime.date | None = None) -> str:
    """Four calendar years ending in the current year, inside the 5-year free window."""
    day = today or datetime.date.today()
    return f"{day.year - 3}..{day.year}"


def _membership_tickers(path: Path = MEMBERSHIP, today: datetime.date | None = None) -> list[str]:
    """Current S&P 500 tickers from the saved membership file."""
    day = (today or datetime.date.today()).isoformat()
    out: list[str] = []
    if not path.exists():
        return out
    try:
        with path.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                ticker = str(row.get("ticker") or "").strip().upper()
                if not ticker:
                    continue
                end = str(row.get("end_date") or "").strip()
                current = end.startswith("9999") or (end and end >= day)
                if current and ticker not in out:
                    out.append(ticker)
    except OSError:
        return []
    return sorted(out)


def _clean_tickers(values) -> list[str]:
    out: list[str] = []
    for raw in values or []:
        for part in str(raw).split(","):
            tick = part.strip().upper()
            if tick and tick not in out:
                out.append(tick)
    return out


def _parse_value(raw) -> float | None:
    try:
        txt = str(raw).replace(",", "").strip()
        if txt == "" or txt.lower() in ("nan", "none", "null", "n/a"):
            return None
        return float(txt)
    except (TypeError, ValueError):
        return None


def _compact_rows(payload: dict, ticker: str, fetched_utc: str) -> list[dict]:
    """Turn one /financials/ payload into compact point-in-time rows."""
    data = payload.get("data") if isinstance(payload, dict) else None
    rows: list[dict] = []
    if not isinstance(data, list):
        return rows
    for item in data:
        if not isinstance(item, dict):
            continue
        src = item.get("source") if isinstance(item.get("source"), dict) else {}
        filing_date = str(src.get("filingDate") or "")[:10]
        available = ""
        if filing_date:
            try:
                import wisesheets_pit as wp
                available = wp.available_trading_day(filing_date, 1)
            except Exception:
                available = ""
        rows.append({
            "ticker": str(item.get("ticker") or ticker).strip().upper(),
            "metric": str(item.get("metric") or "").strip(),
            "period_end": str(item.get("periodEnd") or "")[:10],
            "fiscal_year": "" if item.get("fiscalYear") is None else str(item.get("fiscalYear")),
            "fiscal_period": "" if item.get("fiscalPeriod") is None else str(item.get("fiscalPeriod")),
            "value": "" if item.get("value") is None else str(item.get("value")),
            "unit": str(item.get("unit") or ""),
            "filing_date": filing_date,
            "available_date": available,
            "accession": str(src.get("accession") or ""),
            "is_superseded": "true" if bool(src.get("isSuperseded")) else "false",
            "is_amendment": "true" if bool(src.get("isAmendment")) else "false",
            "source_tag": str(src.get("tag") or ""),
            "fetched_utc": fetched_utc,
        })
    return [r for r in rows if r["ticker"] and r["metric"] and r["period_end"]]


def _read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            return [{c: (row.get(c) or "") for c in COLUMNS} for row in reader]
    except (OSError, EOFError, csv.Error):
        return []


def _dedupe(rows: list[dict]) -> list[dict]:
    """Keep one row for the same ticker/metric/period/filing/accession value."""
    seen: dict[tuple, dict] = {}
    for row in rows:
        key = (
            row.get("ticker", ""), row.get("metric", ""), row.get("period_end", ""),
            row.get("filing_date", ""), row.get("accession", ""),
            row.get("is_superseded", ""), row.get("is_amendment", ""),
            row.get("value", ""),
        )
        seen[key] = row
    return sorted(seen.values(), key=lambda r: (
        r.get("ticker", ""), r.get("metric", ""), r.get("period_end", ""),
        r.get("filing_date", ""), r.get("accession", "")))


def _write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(tmp, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(COLUMNS), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in COLUMNS})
    tmp.replace(path)


def _quota_remaining() -> tuple[bool, int | None, str]:
    """Read Wisesheets quota without using a billable request."""
    try:
        import wisesheets_pit as wp
    except Exception as exc:
        return False, None, f"helper import failed: {type(exc).__name__}"
    try:
        # The /me/ endpoint does not use a billable request. Read it fresh so a
        # cached quota value cannot let a run overspend the monthly allowance.
        out = wp.quota_status(ttl=0)
    except Exception as exc:
        return False, None, f"quota check failed: {type(exc).__name__}"
    if not out.get("ok"):
        return False, None, str(out.get("error") or "quota check failed")[:180]
    month = out.get("month") if isinstance(out.get("month"), dict) else {}
    try:
        remain = int(month.get("remaining"))
    except (TypeError, ValueError):
        remain = None
    return True, remain, ""


def _fetch_one(ticker: str, metrics: tuple[str, ...], period: str,
               frequency: str, cache_dir: Path, sleep_s: float,
               allow_cache: bool = True) -> tuple[dict | None, str, bool]:
    """Fetch one ticker from the shared helper, with one 429 retry.

    Returns (payload, error, fatal). fatal is True for auth/plan errors that
    would fail every remaining ticker too.
    """
    try:
        import wisesheets_pit as wp
    except Exception as exc:
        return None, f"helper import failed: {type(exc).__name__}", True
    for attempt in range(2):
        try:
            out = wp.fetch_financials(
                ticker, list(metrics), period, as_reported=True,
                frequency=frequency, cache_dir=cache_dir,
                ttl=(12 * 3600 if allow_cache else 0),
            )
        except Exception as exc:
            return None, f"request failed: {type(exc).__name__}", False
        if out.get("ok"):
            if not out.get("cached") and sleep_s > 0:
                time.sleep(sleep_s)
            return out.get("payload") or {}, "", False
        err = str(out.get("error") or "request failed")
        status = out.get("status")
        if attempt == 0 and (status == 429 or " 429" in err or "rate" in err.lower()):
            time.sleep(61)
            continue
        fatal = status in (401, 402, 403) or any(tok in err for tok in (" 401", " 402", " 403", "API key", "plan"))
        return None, err[:220], fatal
    return None, "request failed after retry", False


def refresh(tickers: list[str], metrics: tuple[str, ...], period: str,
            frequency: str, output: Path, limit: int,
            sleep_s: float = DEFAULT_SLEEP) -> dict:
    """Refresh tickers, merge with the saved compact file, and write it."""
    import wisesheets_pit as wp  # noqa: F401  (checks helper is importable)
    if not str(os.environ.get("WISESHEETS_API_KEY", "")).strip():
        return {"ok": False, "skipped": True,
                "message": "WISESHEETS_API_KEY is not set; step skipped."}
    selected = list(tickers)[:max(0, int(limit))]
    if not selected:
        return {"ok": False, "skipped": True,
                "message": "No tickers selected; nothing to fetch."}
    q_ok, remain, q_err = _quota_remaining()
    if q_ok and remain is not None:
        budget = max(0, remain - MIN_MONTHLY_BUFFER)
        if budget <= 0:
            return {"ok": False, "skipped": True,
                    "message": f"Wisesheets monthly quota is too low ({remain} left)."}
        if len(selected) > budget:
            selected = selected[:budget]
    elif not q_ok:
        # Without a quota reading, stay small and let the caller see the note.
        selected = selected[:min(len(selected), 25)]
    existing = _read_rows(output)
    old_by_ticker = {t: [r for r in existing if r.get("ticker") == t] for t in selected}
    kept = [r for r in existing if r.get("ticker") not in set(selected)]
    new_rows: list[dict] = []
    refreshed: list[str] = []
    failed: dict[str, str] = {}
    empty: list[str] = []
    aborted = ""
    fetched_utc = _now_utc()
    for i, ticker in enumerate(selected, 1):
        payload, err, fatal = _fetch_one(ticker, metrics, period, frequency,
                                         CACHE_DIR, sleep_s)
        if payload is None:
            failed[ticker] = err
            kept.extend(old_by_ticker.get(ticker, []))
            if i % 25 == 0:
                print(f"  {i}/{len(selected)} {ticker} failed: {err}", flush=True)
            if fatal:
                aborted = f"Stopped at {ticker}: {err}"
                for rest in selected[i:]:
                    failed.setdefault(rest, "not attempted after auth/plan error")
                    kept.extend(old_by_ticker.get(rest, []))
                break
            continue
        rows = _compact_rows(payload, ticker, fetched_utc)
        if not rows:
            empty.append(ticker)
            kept.extend(old_by_ticker.get(ticker, []))
            continue
        new_rows.extend(rows)
        refreshed.append(ticker)
        if i % 25 == 0 or i == len(selected):
            print(f"  {i}/{len(selected)} fetched; rows so far {len(new_rows)}", flush=True)
    combined = _dedupe(kept + new_rows)
    if refreshed or existing:
        _write_rows(output, combined)
    return {
        "ok": bool(refreshed), "skipped": False, "aborted": aborted,
        "selected": len(selected), "refreshed": len(refreshed),
        "failed": len(failed), "empty": len(empty),
        "failed_examples": list(failed.items())[:5],
        "rows_total": len(combined), "rows_new": len(new_rows),
        "tickers_total": len({r.get("ticker") for r in combined}),
        "output": str(output.relative_to(ROOT) if output.is_relative_to(ROOT) else output),
        "period": period, "frequency": frequency, "metrics": len(metrics),
        "quota_remaining_before": remain,
        "quota_note": q_err,
    }


def _sample_payload() -> dict:
    return {"data": [
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2024-09-30",
         "fiscalYear": 2024, "fiscalPeriod": "FY", "value": "391035000000",
         "unit": "USD",
         "source": {"filingDate": "2024-11-01", "accession": "0000320193-24-000123",
                    "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
                    "isSuperseded": False, "isAmendment": False}},
        {"ticker": "AAPL", "metric": "revenue", "periodEnd": "2024-09-30",
         "fiscalYear": 2024, "fiscalPeriod": "FY", "value": "391035000000",
         "unit": "USD",
         "source": {"filingDate": "2024-11-01", "accession": "0000320193-24-000123",
                    "tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
                    "isSuperseded": False, "isAmendment": False}},
        {"ticker": "AAPL", "metric": "net_income", "periodEnd": "2024-09-30",
         "fiscalYear": 2024, "fiscalPeriod": "FY", "value": "93736000000",
         "unit": "USD",
         "source": {"filingDate": "2025-02-26", "accession": "A",
                    "tag": "NetIncomeLoss", "isSuperseded": True, "isAmendment": False}},
    ]}


def self_check() -> None:
    rows = _compact_rows(_sample_payload(), "AAPL", "2026-12-29T00:00:00Z")
    assert len(rows) == 3, rows
    assert rows[0]["filing_date"] == "2024-11-01"
    assert rows[0]["available_date"] == "2024-11-04"
    assert rows[0]["is_superseded"] == "false"
    deduped = _dedupe(rows)
    assert len(deduped) == 2, deduped
    assert _clean_tickers(["aapl, MSFT", "AAPL", ""]) == ["AAPL", "MSFT"]
    assert _period_for(datetime.date(2026, 12, 29)) == "2023..2026"
    assert _parse_value("1,234.5") == 1234.5 and _parse_value("") is None
    members = _membership_tickers()
    assert isinstance(members, list)
    # Merge must replace only refreshed tickers and keep old rows for others.
    old = [{"ticker": "OLD", "metric": "revenue", "period_end": "2023-12-31",
            "value": "1"}, {"ticker": "AAPL", "metric": "revenue",
                            "period_end": "2023-09-30", "value": "2"}]
    kept = [r for r in old if r["ticker"] not in {"AAPL"}]
    merged = _dedupe(kept + deduped)
    assert {r["ticker"] for r in merged} == {"OLD", "AAPL"}
    assert len(merged) == 3
    print("wisesheets_refresh check: PASS")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="offline self-check")
    parser.add_argument("--dry-run", action="store_true", help="show plan, no network")
    parser.add_argument("--refresh", action="store_true", help="fetch and save facts")
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT,
                        help=f"max tickers per run (default {DEFAULT_LIMIT})")
    parser.add_argument("--tickers", default="",
                        help="comma-separated tickers instead of S&P 500 membership")
    parser.add_argument("--metrics", default=",".join(DEFAULT_METRICS),
                        help="comma-separated Wisesheets metric names")
    parser.add_argument("--period", default=_period_for(),
                        help="Wisesheets period selector (default: last 4 calendar years)")
    parser.add_argument("--frequency", choices=("annual", "quarterly"), default="annual")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT),
                        help="compact CSV or CSV.GZ output path")
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP,
                        help="seconds between uncached requests (default 0.35)")
    args = parser.parse_args(argv)
    if args.check:
        self_check()
        return 0
    tickers = _clean_tickers([args.tickers]) if args.tickers else _membership_tickers()
    metrics = tuple(m.strip() for m in str(args.metrics).split(",") if m.strip())
    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    selected = tickers[:max(0, args.limit)]
    if args.dry_run:
        q_ok, remain, q_err = _quota_remaining() if os.environ.get("WISESHEETS_API_KEY") else (False, None, "key not set")
        print(json.dumps({
            "tickers_available": len(tickers), "selected": len(selected),
            "first_examples": selected[:5], "metrics": len(metrics),
            "period": args.period, "frequency": args.frequency,
            "output": str(output), "key_present": bool(os.environ.get("WISESHEETS_API_KEY")),
            "quota_ok": q_ok, "quota_remaining": remain,
            "quota_note": q_err,
        }, indent=2))
        return 0
    if not args.refresh:
        parser.print_help()
        return 0
    result = refresh(selected, metrics, args.period, args.frequency, output,
                     args.limit, sleep_s=args.sleep)
    print(json.dumps(result, indent=2))
    if result.get("skipped"):
        return 0
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
