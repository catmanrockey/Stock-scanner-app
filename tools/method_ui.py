#!/usr/bin/env python3
"""One page for your own method: score today's scan, then test it on the past.

The old app had two pages. One ranked today's scan with your own weights; the
other ran a method on the saved panel. They are now one page, so a method is
checked once for today and once on the record, side by side.

The page shows which signals have a matching number in today's scan. A signal
with no match is backtest only, and the page says so instead of guessing.

The app loads this through the usual helper path:

    helper = _helper("method_ui")
    helper.render_method_lab(df)
"""
from __future__ import annotations

import html as _html
import importlib.util
import re
from pathlib import Path

import pandas as pd
import streamlit as st

MAX_SHOWN = 100


def _html_table(frame: pd.DataFrame, cards: bool = False) -> None:
    """Text table that wraps on a phone. cards=True stacks each row as a card."""
    if frame is None or frame.empty:
        return
    show = frame.copy()
    for c in show.columns:
        if pd.api.types.is_float_dtype(show[c]):
            show[c] = show[c].round(2)
    cols = [str(c) for c in show.columns]
    cls = "sg-table sg-cards" if cards else "sg-table"
    parts = [f"<table class='{cls}'><thead><tr>"]
    parts += [f"<th>{_html.escape(c)}</th>" for c in cols]
    parts.append("</tr></thead><tbody>")
    for _, row in show.iterrows():
        parts.append("<tr>")
        for c in cols:
            val = row.get(c)
            try:
                if val is None or bool(pd.isna(val)):
                    val = "—"
            except (TypeError, ValueError):
                pass
            cell = _html.escape(str(val)).replace("\n", "<br>")
            parts.append(f"<td data-label='{_html.escape(c, quote=True)}'>{cell}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def pooled_rank_numbers() -> dict | None:
    """The four walk-forward spreads a pooled rank has to be compared with.

    Two pooled numbers and two year-by-year numbers, read from
    reports/robustness.md so this page and the leader page cannot quote an old
    copy after the report is rerun. Returns None when the file or the line is
    not there, and the caller keeps its plain wording.
    """
    path = Path(__file__).resolve().parent.parent / "reports" / "robustness.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    line = next((ln for ln in text.splitlines()
                 if ln.startswith("- Walk-forward:")), "")
    if not line or "Ranking each year" not in line:
        return None
    pooled = re.findall(r"(-?\d+\.\d) points", line.split("Ranking each year")[0])
    by_year = re.findall(r"(-?\d+\.\d) points", line.split("Ranking each year")[-1])
    if len(pooled) < 2 or len(by_year) < 2:
        return None
    return {"pooled_first": float(pooled[0]), "pooled_second": float(pooled[1]),
            "year_first": float(by_year[0]), "year_second": float(by_year[1])}


def pooled_rank_note() -> str:
    """One sentence on the pooling, with the numbers read from the report."""
    got = pooled_rank_numbers()
    if not got:
        return ("The ranking puts every company-year together: a name from the first year is "
                "ranked against a name from the last year. A year-by-year rank is the live "
                "test; reports/robustness.md holds both numbers.")
    return (f"The ranking puts every company-year together: a name from the first year is "
            f"ranked against a name from the last year. Ranked year by year instead, the two "
            f"walk-forward windows read {got['year_first']:+.1f} and {got['year_second']:+.1f} "
            f"points against {got['pooled_first']:+.1f} and {got['pooled_second']:+.1f} pooled "
            f"(reports/robustness.md).")


def _module(name: str):
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"ml_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cb():
    return _module("custom_backtest")


def _tried_count() -> int:
    """How many methods the project has tried, counted the way the reports count.

    method_search.trial_count() counts from the code: the 2,062 grid, the 63
    subset mixes and the 1,200 random weight mixes, 3,325 in all. The saved
    search file holds only the grid rows, so reading it alone understates the
    search. Falls back to that file when the module cannot be read.
    """
    try:
        return int(_module("method_search").trial_count()["total"])
    except Exception:
        # Counted from the saved grid file instead; it is the best number left.
        return int(_cb().methods_tried())


def _tried_label() -> str:
    """The trial count as text: exact when counted from code, "at least" otherwise.

    The fallback reads the saved grid only, which is 1,263 short of the whole
    search. Printed as "at least 2,062", it cannot understate the count.
    """
    try:
        return f"{int(_module('method_search').trial_count()['total']):,}"
    except Exception:
        return f"at least {int(_cb().methods_tried()):,}"


def _rules():
    return _module("screen_rules")


@st.cache_data(ttl=3600, show_spinner=False)
def _panel_bounds(universe: str) -> tuple[int, int, int, int]:
    d = _cb().load_panel(universe)
    return int(d["year"].min()), int(d["year"].max()), int(len(d)), int(d["ticker"].nunique())


def _starter(names: list[str], cb) -> pd.DataFrame:
    rows = []
    for name, weight, higher in cb.FROZEN:
        if name in names:
            rows.append({"Field": name, "Weight": weight, "Higher is better": higher})
    return pd.DataFrame(rows)


MAX_WEIGHT = 5.0


def _picks(edited: pd.DataFrame, names: list[str]) -> list[tuple[str, float, bool]]:
    """The signals to use, with the weights the editor allows.

    Two rows for one signal are added together, because a weight of 2 already
    means "count twice". A weight above the editor's 5 is capped, so a pasted
    number cannot overrule the limit the page shows.
    """
    out: dict[str, list] = {}
    if edited is None:
        return []
    for _, row in edited.iterrows():
        name = str(row.get("Field", ""))
        weight = pd.to_numeric(pd.Series([row.get("Weight")]), errors="coerce").iloc[0]
        if name in names and pd.notna(weight) and float(weight) > 0:
            higher = bool(row.get("Higher is better", True))
            w = min(float(weight), MAX_WEIGHT)
            if name in out:
                out[name][0] = min(MAX_WEIGHT, out[name][0] + w)
            else:
                out[name] = [w, higher]
    return [(name, weight, higher) for name, (weight, higher) in out.items()]


def _duplicate_rows(edited: pd.DataFrame, names: list[str]) -> list[str]:
    """Signals that fill more than one counted row, so the page can say so.

    A row with no weight does not count, so two rows of the same signal where
    one is empty is not reported and does not change the method.
    """
    if edited is None or "Field" not in getattr(edited, "columns", []):
        return []
    seen = []
    for _, row in edited.iterrows():
        name = str(row.get("Field", ""))
        weight = pd.to_numeric(pd.Series([row.get("Weight")]), errors="coerce").iloc[0]
        if name in names and pd.notna(weight) and float(weight) > 0:
            seen.append(name)
    return sorted({n for n in seen if seen.count(n) > 1})


def _limits(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[dict], dict]:
    """(rows that pass, same rows, rules, field kinds)."""
    rules_mod = _rules()
    allowed = rules_mod.formula_module().ALLOWED_COLUMNS
    num_fields, text_fields = rules_mod.field_lists(df, allowed)
    kinds = {c: kind for c, (kind, _) in allowed.items()}
    state: list[dict] = st.session_state.setdefault("method_rules", [])
    gone = [r["field"] for r in state if r["field"] not in df.columns]
    if gone:
        st.warning("These limits name a field this scan does not have, so no name can pass "
                   "them: " + ", ".join(sorted(set(gone))) + ". Remove them or clear all.")
    if num_fields or text_fields:
        c1, c2, c3, c4 = st.columns([2, 1.2, 1.2, 1])
        field = c1.selectbox("Field", num_fields + text_fields, key="method_field")
        is_num = field in num_fields
        # One key per kind. A stored "at least" is not a valid choice for a text
        # field, and a shared key would hand that value to the text list.
        op = c2.selectbox("Test", rules_mod.NUM_OPS if is_num else rules_mod.TEXT_OPS,
                          key=f"method_op_{'num' if is_num else 'text'}")
        if is_num:
            value = c3.number_input("Value", value=0.0, step=0.1, format="%.2f",
                                    key="method_value")
        else:
            value = c3.text_input("Value", key="method_value_text")
        if c4.button("Add rule", key="method_add"):
            v = float(value) if is_num else str(value).strip()
            if not is_num and not v:
                st.warning("Type a word first.")
            elif any(r["field"] == field and r["op"] == op and r["value"] == v for r in state):
                st.info("That rule is already in the list.")
            else:
                state.append({"field": field, "op": op, "value": v})
                st.rerun()
    if state:
        st.dataframe(pd.DataFrame([{"Limit": rules_mod.rule_text(r)} for r in state]),
                     width="stretch", hide_index=True)
        c_drop, c_clear = st.columns([2, 1])
        pick = c_drop.selectbox("Remove one rule",
                                [f"{i + 1}. {rules_mod.rule_text(r)}" for i, r in enumerate(state)],
                                key="method_drop")
        if c_drop.button("Remove", key="method_remove"):
            state.pop(int(pick.split(".")[0]) - 1)
            st.rerun()
        if c_clear.button("Clear all rules", key="method_clear"):
            state.clear()
            st.rerun()
    passed = rules_mod.apply_rules(df, state, kinds)
    return passed, passed, state, kinds


def render_method_lab(df: pd.DataFrame) -> None:
    cb = _cb()
    st.markdown("### My method: today and the past")
    st.caption("One method, two views. It ranks the names in today's scan, then runs the same "
               "signals on the saved panel so you can see how it did in past years. Nothing is "
               "filled in: a name needs every number the method asks for.")

    if df is None or df.empty:
        st.info("Run a scan to use the today view. The past view still works.")
        today = pd.DataFrame()
        had_scan = False
    else:
        today = df
        had_scan = True

    # ------------------------------------------------------------------ limit
    with st.expander("Step 1: limits for today's list (optional)", expanded=False):
        n_all = len(today)
        passed, _, rules, kinds = _limits(today) if not today.empty else (pd.DataFrame(), None, [], {})
        if not today.empty:
            verb = "passes" if len(passed) == 1 else "pass"
            st.caption(f"{len(passed)} of {n_all} names {verb} your limits. A name with a "
                       "missing number fails a limit on that number. Limits shape today's "
                       "list only; the past view keeps every name, so the years stay comparable.")
            # The limit list must shape the ranked list below; before this the
            # caption promised limits but the rank still used every scan name.
            if rules:
                today = passed

    # ----------------------------------------------------------------- method
    st.markdown("#### Step 2: your method")
    names = cb.signal_names()
    edited = st.data_editor(
        _starter(names, cb), num_rows="dynamic", key="method_picks", hide_index=True,
        column_config={
            "Field": st.column_config.SelectboxColumn("Field", options=names, required=True,
                                                      width=100),
            "Weight": st.column_config.NumberColumn("Weight", min_value=0.0, max_value=5.0,
                                                    step=0.5, format="%.1f", width=70),
            "Higher is better": st.column_config.CheckboxColumn("Higher is better", width=120),
        })
    picks = _picks(edited, names)
    dupes = _duplicate_rows(edited, names)
    if dupes:
        st.caption("Listed twice, so the weights were added: " + ", ".join(dupes) + ".")
    if not picks:
        st.info("Pick at least one signal with a weight above zero.")
        return
    mapped = [n for n, _, _ in picks if n in cb.SCAN_MAP]
    backtest_only = [n for n, _, _ in picks if n not in cb.SCAN_MAP]
    only_verb = "is" if len(backtest_only) == 1 else "are"
    st.caption(f"{len(picks)} signals: {len(mapped)} have the same number in today's scan, "
               f"{len(backtest_only)} {only_verb} backtest only. A weight of 2 counts twice as "
               "much as 1.")
    usual = getattr(cb, "SHARED_SIGNALS", {})
    flipped = [n for n, _, higher in picks if n in usual and bool(higher) != bool(usual[n][1])]
    if flipped:
        st.caption("You turned the usual direction around for: " + ", ".join(flipped) +
                   ". Check that this is what you mean.")

    # ------------------------------------------------------------------ today
    st.markdown("#### Today")
    if today.empty:
        if had_scan:
            st.info("No name in today's scan passes your limits, so there is no today list. "
                    "Loosen or remove the limits above; the past view below still runs.")
        else:
            st.info("No scan yet, so there is nothing to rank today. The past view below still runs.")
    elif not mapped:
        st.warning("None of your signals has a matching number in today's scan, so there is no "
                   "today list. The past view still runs on the saved panel.")
    else:
        score, used, missing = cb.score_today(today, picks)
        rows = today.assign(**{"Your Score": score.round(1)})
        rows = rows[rows["Your Score"].notna()].sort_values("Your Score", ascending=False)
        if missing:
            st.caption("Not in today's scan, so left out of today's list: " + ", ".join(missing))
        if rows.empty:
            st.info("No name in today's scan has every number your method needs.")
        else:
            verb = "name has" if len(rows) == 1 else "names have"
            st.success(f"{len(rows)} {verb} every number your method can read today.")
            cols = [c for c in ("Ticker", "Company", "Your Score", "Composite Score", "Price",
                                "P/E", "P/B", "F-Score (0-9)", "Status", "Sector") if c in rows.columns]
            st.dataframe(rows[cols].head(MAX_SHOWN), width="stretch", hide_index=True,
                         column_config={"Your Score": st.column_config.NumberColumn(format="%.1f"),
                                        "Price": st.column_config.NumberColumn(format="$%.2f")})
            st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                        unsafe_allow_html=True)
            if len(rows) > MAX_SHOWN:
                st.caption(f"The table shows the top {MAX_SHOWN} of {len(rows)}. The CSV holds "
                           "all of them.")
            st.download_button("📥 Download today's list (CSV)",
                               rows[cols].to_csv(index=False).encode("utf-8"),
                               "my_method_today.csv", "text/csv", key="method_today_csv")
            st.caption("Your score is the weighted mean of each name's rank inside today's scan "
                       "(0 = lowest, 100 = highest). It is a short list to study, not a buy "
                       "signal.")

    # ------------------------------------------------------------------- past
    st.markdown("#### The past")
    c1, c2, c3, c4, c5 = st.columns([1.2, 1, 1, 1, 1])
    universe = c1.selectbox("Universe", ["large", "mid"], key="method_universe",
                            format_func=lambda u: "S&P 500 (large)" if u == "large" else "S&P 400 (mid)")
    first, last, _, _ = _panel_bounds(universe)
    start = c2.selectbox("First year", list(range(first, last + 1)), index=0, key="method_start")
    end = c3.selectbox("Last year", list(range(first, last + 1)), index=last - first, key="method_end")
    frac = c4.slider("Basket size", 5, 50, 20, step=5, key="method_frac",
                     help="The share of names held each year. 20% is the top fifth.")
    cost = c5.number_input("Cost, basis points a side", 0.0, 100.0, 10.0, step=5.0,
                           key="method_cost")
    if start > end:
        st.warning("The first year is after the last year. Swap them.")
        return

    got = cb.run(picks, universe=universe, frac=frac / 100.0, cost_bps=float(cost),
                 start=int(start), end=int(end))
    summary, data = got["summary"], got["data"]
    if not summary:
        st.info("No year had enough names to test. Widen the years or the basket.")
        return

    tried = _tried_count() + 1
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Points a year", f"{summary['mean_spread']:+.1f}",
              f"{summary['beat']}/{summary['years']} years")
    k2.metric("All years together", f"{summary['compounded_spread']:+.1f} pts",
              "compounded, after cost")
    k3.metric("t and p, one side", f"t {summary['t']:+.2f}",
              f"p {summary['p']:.3f} (exact t {summary.get('p_t', float('nan')):.3f})")
    k4.metric("Turnover", f"{summary['turnover']:.0f}%",
              f"{summary['trades']} names replaced")
    st.caption(f"{data['rows']} saved rows over {data['names']} names, {data['from']}-{data['to']}. "
               f"Cost is {cost:.0f} basis points a side.")
    # A pooled rank compares a 2010 name with a 2025 name, which no live screen
    # can do. Say so, and give the number the year-by-year rank gives instead.
    st.caption(pooled_rank_note())
    if tried > 1:
        st.caption(f"This is one more test on top of {_tried_label()} already tried, so the p is "
                   "not corrected for your search.")
    else:
        st.caption("The saved count of methods already tried could not be read, so the p shown "
                   "is not corrected for how many tests have been run.")
    if summary["years"] < 3:
        st.caption("Fewer than three years, so t and p cannot say much. Widen the years.")

    years = got["years"]
    if not years.empty:
        show = years.rename(columns={"year": "Year", "basket_pct": "Basket % (before cost)",
                                     "cost_pts": "Cost pts", "net_pct": "Basket % (after cost)",
                                     "member_pct": "Member %", "spread_pts": "Spread pts",
                                     "holdings": "Names held", "turnover_pct": "Turnover %",
                                     "beaten": "Beat member"})
        show["Beat member"] = show["Beat member"].map({True: "yes", False: "no"})
        st.dataframe(show, width="stretch", hide_index=True,
                     column_config={
                         "Basket % (before cost)": st.column_config.NumberColumn(format="%.2f"),
                         "Cost pts": st.column_config.NumberColumn(format="%.2f"),
                         "Basket % (after cost)": st.column_config.NumberColumn(format="%.2f"),
                         "Member %": st.column_config.NumberColumn(format="%.2f"),
                         "Spread pts": st.column_config.NumberColumn(format="%+.2f")})
        st.markdown("<div class='sg-hint'>Swipe the table sideways to see more columns.</div>",
                    unsafe_allow_html=True)
        st.caption("Each row adds up: basket after cost minus member equals the spread. Single "
                   "years do not add up to the all-years figure, which compounds them.")
        st.download_button("📥 Download these years (CSV)",
                           show.to_csv(index=False).encode("utf-8"),
                           "my_method_years.csv", "text/csv", key="method_years_csv")

    base = cb.frozen_baseline(universe, frac / 100.0, float(cost), int(start), int(end))
    if base["summary"]:
        b = base["summary"]
        st.markdown("##### The frozen four-signal mix, same settings")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Points a year", f"{b['mean_spread']:+.1f}", f"{b['beat']}/{b['years']} years")
        m2.metric("All years together", f"{b['compounded_spread']:+.1f} pts", "compounded")
        m3.metric("t and p, one side", f"t {b['t']:+.2f}",
                  f"p {b['p']:.3f} (exact t {b.get('p_t', float('nan')):.3f})")
        m4.metric("Your gap", f"{summary['mean_spread'] - b['mean_spread']:+.1f} pts",
                  "against the frozen mix")
        st.caption("A gap that moves when you move one setting is not an edge.")

    fill = data.get("fill", {})
    if fill:
        st.markdown("##### What the saved data could fill")
        st.dataframe(pd.DataFrame([{"Signal": k, "Rows with the number": f"{v:.0f}%"}
                                   for k, v in fill.items()]),
                     width="stretch", hide_index=True)
        st.caption("The share is out of every saved row in the years you picked, not out of the "
                   "names that could be scored.")
        thin = [k for k, v in fill.items() if v < 50]
        if thin:
            st.warning("Missing on more than half the rows, so few names can be scored: "
                       + ", ".join(thin) + ".")

    with st.expander("What each signal means"):
        _html_table(pd.DataFrame([{"Signal": k, "In one line": cb.SIGNAL_HELP.get(k, "")}
                                  for k in names]))

    st.caption("The saved 2,062-method grid and its correction are in reports/factor_lab.md, and "
               "3,325 tries in all (the grid, 63 subset mixes and 1,200 random mixes). The frozen "
               "method and its record are in reports/record.md. A mix that looks good here is one "
               "more trial, not proof.")
