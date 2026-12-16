#!/usr/bin/env python3
"""Account routing, winner hold period and wash-sale checks from the notes.

Rules implemented as the notes state them:
  * IRA / Roth: high-turnover swing and pair engines.
  * Taxable: low-turnover Quality-Value engine.
  * Winners: 366-day hold target for long-term gains.
  * Loss sale: 31-day re-entry block on the same ticker. Blocked when the buy
    date is 0 to 30 calendar days after the sale; allowed from day 31.

This is a rule checker, not tax advice. The app holdings panel reads optional
account, strategy, buy date and sale history, and shows rule checks; it stores
one buy date per holding, not tax lots, and it places no orders.

    python tools/tax_rules.py --check
"""
from __future__ import annotations

import datetime
import sys

WINNER_HOLD_DAYS = 366
WASH_REENTRY_DAYS = 31


def _date(value) -> datetime.date | None:
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def route_account(strategy: str, account_type: str) -> dict:
    """Check whether a strategy belongs in the given account type."""
    s = str(strategy or "").strip().lower().replace("quality-value", "quality_value")
    a = str(account_type or "").strip().lower()
    if s in ("swing", "tactical", "pair", "pairs"):
        bulge = "high-turnover"
        want = "tax_advantaged"
    elif s in ("quality_value", "quality", "value", "core"):
        bulge = "low-turnover"
        want = "taxable"
    else:
        return {"ok": False, "error": "Unknown strategy. Use swing, pair, or quality_value."}
    if a in ("ira", "roth", "roth-ira", "tax_advantaged", "tax-advantaged"):
        bucket = "tax_advantaged"
    elif a in ("taxable", "brokerage"):
        bucket = "taxable"
    else:
        return {"ok": False, "error": "Unknown account type. Use IRA, Roth, or taxable."}
    match = bucket == want
    return {
        "ok": True, "strategy": s, "account_type": a, "turnover": bulge,
        "recommended_account": "IRA / Roth" if want == "tax_advantaged" else "Taxable",
        "match": bool(match),
        "message": ("Fits the note rule: high-turnover in a tax-advantaged account."
                    if match and want == "tax_advantaged" else
                    "Fits the note rule: low-turnover in a taxable account."
                    if match else
                    "Does not fit the note rule: move this engine to the other account type."),
        "error": "",
    }


def holding_period_days(buy_date, sell_date) -> int:
    b, s = _date(buy_date), _date(sell_date)
    if b is None or s is None or s < b:
        return -1
    return int((s - b).days)


def winner_hold_ok(buy_date, sell_date) -> dict:
    days = holding_period_days(buy_date, sell_date)
    if days < 0:
        return {"ok": False, "error": "Dates are missing or sell is before buy."}
    return {"ok": True, "days": days, "long_term_rule_days": WINNER_HOLD_DAYS,
            "meets_366_day_rule": bool(days >= WINNER_HOLD_DAYS)}


def wash_sale_blocked(sales, ticker: str, buy_date) -> dict:
    """Block a buy within the 31-day window after a loss sale of the same ticker."""
    b = _date(buy_date)
    if b is None:
        return {"ok": False, "error": "Buy date is missing or invalid."}
    t = str(ticker or "").strip().upper().replace(".", "-")
    blocked = False
    nearest = None
    for s in sales or []:
        if not isinstance(s, dict):
            continue
        if str(s.get("ticker", "")).strip().upper().replace(".", "-") != t:
            continue
        loss = s.get("loss")
        if isinstance(loss, str):
            loss = loss.strip().lower() in ("1", "true", "yes", "y")
        if loss is None:
            pnl = s.get("pnl")
            try:
                loss = float(pnl) < 0
            except (TypeError, ValueError):
                loss = False
        if not loss:
            continue
        sd = _date(s.get("sale_date"))
        if sd is None or b < sd:
            continue
        gap = int((b - sd).days)
        if gap < WASH_REENTRY_DAYS:
            blocked = True
            if nearest is None or gap < nearest:
                nearest = gap
    return {"ok": True, "ticker": t, "blocked": bool(blocked),
            "days_since_loss_sale": nearest, "block_days": WASH_REENTRY_DAYS,
            "allowed_from_day": WASH_REENTRY_DAYS, "error": ""}


def self_check() -> bool:
    assert route_account("swing", "IRA")["match"]
    assert route_account("pair", "Roth")["match"]
    assert route_account("quality_value", "taxable")["match"]
    assert not route_account("swing", "taxable")["match"]
    assert not route_account("quality_value", "roth")["match"]
    assert not route_account("swing", "401k")["ok"]

    assert holding_period_days("2025-01-01", "2026-01-02") == 366
    assert winner_hold_ok("2025-01-01", "2026-01-02")["meets_366_day_rule"]
    assert not winner_hold_ok("2025-01-01", "2026-01-01")["meets_366_day_rule"]
    assert holding_period_days("2026-01-02", "2026-01-01") == -1
    assert not winner_hold_ok("bad", "2026-01-02")["ok"]

    sales = [{"ticker": "AAPL", "sale_date": "2026-01-01", "loss": True}]
    assert wash_sale_blocked(sales, "AAPL", "2026-01-15")["blocked"]
    assert wash_sale_blocked(sales, "AAPL", "2026-01-31")["blocked"]
    assert not wash_sale_blocked(sales, "AAPL", "2026-02-01")["blocked"]
    assert not wash_sale_blocked(sales, "MSFT", "2026-01-15")["blocked"]
    gain = [{"ticker": "AAPL", "sale_date": "2026-01-01", "loss": False}]
    assert not wash_sale_blocked(gain, "AAPL", "2026-01-15")["blocked"]
    before = [{"ticker": "AAPL", "sale_date": "2026-01-20", "loss": True}]
    assert not wash_sale_blocked(before, "AAPL", "2026-01-15")["blocked"]
    pnl_sale = [{"ticker": "AAPL", "sale_date": "2026-01-01", "pnl": -25.0}]
    assert wash_sale_blocked(pnl_sale, "AAPL", "2026-01-10")["blocked"]
    assert wash_sale_blocked([{"ticker": "AAPL", "sale_date": "2026-01-01", "pnl": "-25"}],
                             "AAPL", "2026-01-10")["blocked"]
    assert not wash_sale_blocked([{"ticker": "AAPL", "sale_date": "2026-01-01", "loss": "false"}],
                                 "AAPL", "2026-01-10")["blocked"]
    assert wash_sale_blocked([{"ticker": "AAPL", "sale_date": "2026-01-01", "loss": "true"}],
                             "AAPL", "2026-01-10")["blocked"]
    assert not wash_sale_blocked(sales, "AAPL", "bad")["ok"]
    print("tax_rules: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        print(__doc__)
