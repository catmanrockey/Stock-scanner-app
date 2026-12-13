#!/usr/bin/env python3
"""Build your own screen: your own limits, then your own weighted mix.

This is a UI helper for android_scanner_app.py. It reads one scan frame and
writes nothing to disk.

Honesty rules, the same as the rest of the app:
- A name needs every number the user picked. A missing number is not guessed.
- The score is a rank inside today's scan. It is not a forecast.
- A mix the user builds is not one of the 14 tested methods, and the page says
  so on the screen.

Usage from the app:

    helper = _helper("screen_ui")
    helper.render_screen_builder(df)
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd
import streamlit as st

MAX_SHOWN = 100

# A sensible starting direction for the fields people weight most. The user can
# tick either box; this only sets the first guess.
DEFAULT_HIGHER = {
    "Composite Score": True, "Quality Score": True, "F-Score (0-9)": True,
    "Altman Z": True, "ROE %": True, "ROIC Spread %": True, "ROIIC %": True,
    "GP/Assets %": True, "Cash Conv %": True, "Interest Cov": True,
    "Shareholder Yield %": True, "Div Yield %": True, "Owner EPS": True,
    "12-1M Mom %": True, "52W Pos %": True, "Evidence Coverage %": True,
    "P/E": False, "P/B": False, "EV / EBIT": False, "5Y Val Percentile": False,
    "Ohlson O": False, "Beneish M-Score": False, "3Y Vol %": False,
    "Beta": False, "Short % Float": False, "Days to Cover": False,
    "Asset Gr %": False,
}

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


def _names(n: int) -> str:
    """"1 name" or "3 names", so a caption reads like a sentence."""
    return f"{n} name" if n == 1 else f"{n} names"


def rule_text(rule: dict) -> str:
    """One rule as a short sentence."""
    value = rule["value"]
    shown = f"{value:g}" if isinstance(value, float) else str(value)
    return f"{rule['field']} {rule['op']} {shown}"


def apply_rules(frame: pd.DataFrame, rules: list[dict], kinds: dict[str, str]) -> pd.DataFrame:
    """Keep the rows that pass every rule. A missing number never passes."""
    out = frame
    for rule in rules:
        field, op, value = rule["field"], rule["op"], rule["value"]
        if field not in out.columns:
            return out.iloc[0:0]
        if kinds.get(field) == "num":
            s = pd.to_numeric(out[field], errors="coerce")
            v = float(value)
            mask = {
                "at least": s >= v, "at most": s <= v,
                "equal to": s == v, "not equal to": s != v,
            }[op]
        else:
            s = out[field].astype(str).str.strip().str.lower()
            hit = s == str(value).strip().lower()
            mask = hit if op == "is" else ~hit
        out = out[mask.fillna(False).astype(bool)]
    return out


def weighted_score(frame: pd.DataFrame, picks: list[tuple[str, float, bool]]):
    """(score 0-100, has-every-number mask) for a list of (field, weight, higher).

    The score is the weighted mean of each name's percentile inside the frame.
    Fewer than two usable fields returns (None, None): one field is a sort, not
    a method, and the page says so.
    """
    parts, weights, seen = [], [], set()
    for field, weight, higher in picks:
        if field in seen or field not in frame.columns or not weight or weight <= 0:
            continue
        seen.add(field)
        pct = pd.to_numeric(frame[field], errors="coerce").rank(pct=True) * 100.0
        parts.append((100.0 - pct) if not higher else pct)
        weights.append(float(weight))
    if len(parts) < 2:
        return None, None
    table = pd.concat(parts, axis=1)
    score = table.mul(weights, axis=1).sum(axis=1) / sum(weights)
    return score, table.notna().all(axis=1)


def starter_rows(num_fields: list[str]) -> pd.DataFrame:
    """Three fields to start from, with a first guess at the direction."""
    wanted = [c for c in ("P/B", "F-Score (0-9)", "Composite Score") if c in num_fields]
    for c in num_fields:
        if len(wanted) >= 3:
            break
        if c not in wanted:
            wanted.append(c)
    return pd.DataFrame([{"Field": c, "Weight": 1.0,
                          "Higher is better": DEFAULT_HIGHER.get(c, True)}
                         for c in wanted[:3]])


def render_screen_builder(df: pd.DataFrame) -> None:
    """The tab: set limits on any field, then rank with your own weights."""
    st.markdown("### Build your own screen")
    if df is None or df.empty:
        st.info("Run a scan first. This page reads the rows of today's scan.")
        return
    allowed = formula_module().ALLOWED_COLUMNS
    num_fields, text_fields = field_lists(df, allowed)
    kinds = {c: kind for c, (kind, _) in allowed.items()}
    if not num_fields:
        st.info("The scan rows do not hold the named fields yet.")
        return

    st.caption("Step 1 sets the limits a name must pass. Step 2 gives your own weight to the "
               "numbers you care about. Every number comes from today's scan.")

    # ---------------------------------------------------------------- limits
    st.markdown("#### Step 1: your limits")
    rules: list[dict] = st.session_state.setdefault("screen_rules", [])
    c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1])
    field = c1.selectbox("Field", num_fields + text_fields, key="screen_field")
    is_num = field in num_fields
    op = c2.selectbox("Test", NUM_OPS if is_num else TEXT_OPS, key="screen_op")
    if is_num:
        value = c3.number_input("Value", value=0.0, step=0.1, format="%.2f",
                                key="screen_value")
    else:
        value = c3.text_input("Value", key="screen_value_text")
    if c4.button("Add rule", key="screen_add"):
        v = float(value) if is_num else str(value).strip()
        if not is_num and not v:
            st.warning("Type a word first.")
        elif any(r["field"] == field and r["op"] == op and r["value"] == v for r in rules):
            st.info("That rule is already in the list.")
        else:
            rules.append({"field": field, "op": op, "value": v})
            st.rerun()

    if rules:
        st.dataframe(pd.DataFrame([{"Rule": rule_text(r)} for r in rules]),
                     width="stretch", hide_index=True)
        c_drop, c_clear = st.columns([2, 1])
        pick = c_drop.selectbox("Remove one rule",
                                [f"{i + 1}. {rule_text(r)}" for i, r in enumerate(rules)],
                                key="screen_drop")
        if c_drop.button("Remove", key="screen_remove"):
            rules.pop(int(pick.split(".")[0]) - 1)
            st.rerun()
        if c_clear.button("Clear all rules", key="screen_clear"):
            rules.clear()
            st.rerun()

    passed = apply_rules(df, rules, kinds)
    if passed.empty:
        st.info("No name in today's scan passes these limits. Loosen one and try again.")
        return
    verb = "passes" if len(passed) == 1 else "pass"
    st.caption(f"{len(passed)} of {len(df)} names {verb} your limits. A name with a missing "
               "number fails a limit on that number; nothing is filled in.")

    # ---------------------------------------------------------------- method
    st.markdown("#### Step 2: your own method")
    st.caption("Pick at least two numbers. A name needs all of them. Tick “Higher is better” "
               "when a bigger number is better. A weight of 2 counts twice as much as a "
               "weight of 1.")
    edited = st.data_editor(
        starter_rows(num_fields),
        num_rows="dynamic",
        key="screen_method",
        column_config={
            "Field": st.column_config.SelectboxColumn("Field", options=num_fields,
                                                     required=True, width="medium"),
            "Weight": st.column_config.NumberColumn("Weight", min_value=0.0, max_value=5.0,
                                                   step=0.5, format="%.1f", width="small"),
            "Higher is better": st.column_config.CheckboxColumn("Higher is better"),
        },
    )
    picks: list[tuple[str, float, bool]] = []
    for _, row in (edited if edited is not None else pd.DataFrame()).iterrows():
        name = str(row.get("Field", ""))
        weight = pd.to_numeric(pd.Series([row.get("Weight")]), errors="coerce").iloc[0]
        if name in num_fields and pd.notna(weight):
            picks.append((name, float(weight), bool(row.get("Higher is better", True))))

    score, needs = weighted_score(passed, picks)
    if score is None:
        st.info("Pick at least two numbers with a weight above zero. One number is a sort, "
                "not a method.")
        return

    got = passed.assign(**{"Your Score": score.round(1)})[needs]
    got = got.sort_values("Your Score", ascending=False)
    if got.empty:
        st.info("No name has every number you picked. Remove one field or loosen a limit.")
        return

    verbs = ("passes", "has") if len(got) == 1 else ("pass", "have")
    st.success(f"{_names(len(got))} {verbs[0]} your limits and {verbs[1]} every number you "
               "picked.")
    st.caption("Your score is the weighted mean of each name's rank inside today's scan "
               "(0 = lowest, 100 = highest). This is your mix, not one of the tested "
               "methods, and it is not backtested. A high score is a name to study, not a "
               "promise.")
    cols = [c for c in ("Ticker", "Company", "Your Score", "Composite Score", "Price",
                        "P/E", "P/B", "ROE %", "Shareholder Yield %", "Status", "Sector",
                        "Industry") if c in got.columns]
    st.dataframe(got[cols].head(MAX_SHOWN), width="stretch", hide_index=True,
                 column_config={"Your Score": st.column_config.NumberColumn(format="%.1f"),
                                "Price": st.column_config.NumberColumn(format="$%.2f")})
    if len(got) > MAX_SHOWN:
        st.caption(f"Showing the first {MAX_SHOWN} of {len(got)}. The download has all of them.")
    st.download_button("📥 Download your screen (CSV)",
                       got[cols].to_csv(index=False).encode("utf-8"),
                       "my_screen.csv", "text/csv", key="screen_download")
    st.caption("The 14 mixes that were tested on past years are in reports/factor_lab.md, "
               "with their failed years. Read that before you trust any mix, including this one.")


if __name__ == "__main__":
    # A small self-test: no Streamlit page needed.
    d = pd.DataFrame({
        "Ticker": ["A", "B", "C"],
        "P/B": [1.0, 3.0, None],
        "F-Score (0-9)": [9, 4, 9],
        "Composite Score": [80, 50, 70],
        "Sector": ["Tech", "Energy", "Tech"],
    })
    kinds = {"P/B": "num", "F-Score (0-9)": "num", "Composite Score": "num", "Sector": "text"}
    kept = apply_rules(d, [{"field": "P/B", "op": "at most", "value": 2.0}], kinds)
    assert list(kept["Ticker"]) == ["A"], kept
    tech = apply_rules(d, [{"field": "Sector", "op": "is", "value": "tech"}], kinds)
    assert list(tech["Ticker"]) == ["A", "C"], tech
    score, needs = weighted_score(d, [("P/B", 1.0, False), ("F-Score (0-9)", 1.0, True)])
    assert list(needs) == [True, True, False], needs
    assert score[0] > score[1], score
    assert weighted_score(d, [("P/B", 1.0, False)]) == (None, None)
    print("selftest OK", [round(x, 1) for x in score.tolist()])
