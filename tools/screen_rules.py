#!/usr/bin/env python3
"""Limits for a personal screen: any field, one simple test per row.

Used by tools/method_ui.py. Pure pandas, no Streamlit, so the rules can be
tested without a page.

A missing number never passes a limit. That is the same rule as the rest of the
app: a gap is shown as a gap, never as a zero.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

NUM_OPS = ("at least", "at most", "equal to", "not equal to")
TEXT_OPS = ("is", "is not")


def formula_module():
    """The safe rule parser, loaded from the file next to this one."""
    path = Path(__file__).resolve().parent / "formula.py"
    spec = importlib.util.spec_from_file_location("screen_formula", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def field_lists(df: pd.DataFrame, allowed: dict) -> tuple[list[str], list[str]]:
    """(numeric fields, text fields) that this scan really holds."""
    num = [c for c, (kind, _) in allowed.items() if kind == "num" and c in df.columns]
    text = [c for c, (kind, _) in allowed.items() if kind == "text" and c in df.columns]
    return num, text


def rule_text(rule: dict) -> str:
    """One rule as a short sentence."""
    value = rule["value"]
    shown = f"{value:g}" if isinstance(value, float) else str(value)
    return f"{rule['field']} {rule['op']} {shown}"


def apply_rules(frame: pd.DataFrame, rules: list[dict], kinds: dict[str, str]) -> pd.DataFrame:
    """Keep the rows that pass every rule. A missing number never passes.

    "not equal to" needs care: an empty cell is not equal to 2, so a plain
    s != v let the empty cell through. The page says a missing number fails,
    so every test now also requires the cell to hold a number.
    """
    out = frame
    for rule in rules:
        field, op, value = rule["field"], rule["op"], rule["value"]
        if field not in out.columns:
            return out.iloc[0:0]
        if kinds.get(field) == "num":
            s = pd.to_numeric(out[field], errors="coerce")
            v = float(value)
            ops = {
                "at least": s >= v, "at most": s <= v,
                "equal to": s == v, "not equal to": s != v,
            }
            if op not in ops:
                return out.iloc[0:0]
            mask = ops[op] & s.notna()
        else:
            raw = out[field]
            s = raw.astype(str).str.strip().str.lower()
            # A blank cell, or the word pandas prints for an empty cell, is not
            # a value. "Sector is not Tech" must not keep a name with no sector.
            present = raw.notna() & ~s.isin(("", "nan", "none", "nat"))
            if op not in ("is", "is not"):
                return out.iloc[0:0]  # a stored number test on a text field
            hit = s == str(value).strip().lower()
            mask = (hit if op == "is" else ~hit) & present
        out = out[mask.fillna(False).astype(bool)]
    return out


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    d = pd.DataFrame({
        "Ticker": ["A", "B", "C"],
        "P/B": [1.0, 3.0, None],
        "Sector": ["Tech", "Energy", None],
    })
    kinds = {"P/B": "num", "Sector": "text"}
    tickers = lambda rule: list(apply_rules(d, [rule], kinds)["Ticker"])
    assert tickers({"field": "P/B", "op": "at most", "value": 2.0}) == ["A"]
    assert tickers({"field": "Sector", "op": "is", "value": "tech"}) == ["A"]
    # A gap never passes, not even a test that says "not equal to".
    assert tickers({"field": "P/B", "op": "not equal to", "value": 2.0}) == ["A", "B"]
    assert tickers({"field": "Sector", "op": "is not", "value": "Tech"}) == ["B"]
    assert tickers({"field": "P/B", "op": "equal to", "value": 1.0}) == ["A"]
    assert tickers({"field": "Sector", "op": "is", "value": ""}) == []
    assert rule_text({"field": "P/B", "op": "at most", "value": 1.5}) == "P/B at most 1.5"
    print("selftest OK")
