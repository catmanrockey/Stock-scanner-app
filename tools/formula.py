#!/usr/bin/env python3
"""A small, safe screen language for the scan rows.

The user types a sentence like `[P/B] < 1.5 and [Composite Score] > 70` and gets
the rows that match. The app must never run that text as Python.

Why this is a parser and not `DataFrame.query`:
- Our column names hold spaces, slashes and brackets (`P/B`, `GP/Assets %`,
  `F-Score (0-9)`), so `query` needs renaming and the error messages are cryptic.
- `query` accepts a lot of Python. A strict parser cannot execute code at all.
So: tokenise, then build a boolean mask with plain pandas comparisons. No eval,
no exec, no query.

Grammar (small on purpose):

    expr       := and_expr ("or" and_expr)*
    and_expr   := term ("and" term)*
    term       := "not" term | "(" expr ")" | comparison
    comparison := COLUMN OP VALUE | COLUMN ("==" | "!=") "text"
    OP         := "<" | "<=" | ">" | ">=" | "=" | "==" | "!="

A column is either bracketed, `[P/B]`, or written bare when it is unambiguous.
Numbers may end in `%`, which is dropped: every percent column is stored in
percent units, so `[ROIC Spread %] > 10` means ten percent.

Public parts:
    ALLOWED_COLUMNS   {name: (kind, one-line meaning)}
    validate_formula  (ok, message) without running anything
    apply_formula     filter a DataFrame
    explain_formula   one plain sentence back to the user
    example_formulas  four that work on today's rows
"""
from __future__ import annotations

import datetime
import difflib
import json
import os
import re
from typing import NamedTuple

import pandas as pd

# Confirmed against the row dict in android_scanner_app.py (analyze_single_ticker,
# the `return {` block). "kind" is num or text.
ALLOWED_COLUMNS: dict[str, tuple[str, str]] = {
    # ---- what the name is
    "Ticker": ("text", "the symbol"),
    "Company": ("text", "company name"),
    "Sector": ("text", "sector"),
    "Industry": ("text", "industry"),
    "Country": ("text", "home country"),
    "Cap Tier": ("text", "size group, e.g. Large Cap"),
    "Bucket": ("text", "the app's grouping, e.g. Core Quality"),
    "Status": ("text", "the app's label, e.g. IN BUY ZONE"),
    "Action": ("text", "the app's suggested action"),
    "Gates": ("text", "risk gates that fired, or PASS"),
    "Test Record": ("text", "passes over tests, e.g. 12/16"),
    "Insider Signal": ("text", "insider buying or selling summary"),
    "200 Trend": ("text", "price against its 200-day average"),
    # ---- price and value
    "Price": ("num", "last price in dollars"),
    "Fair Value": ("num", "the app's fair value in dollars"),
    "Fair Value Gap %": ("num", "price against fair value, in percent"),
    "Buy Zone Gap %": ("num", "price against the safe buy line, in percent"),
    "Analyst Target": ("num", "average analyst target in dollars"),
    "Safe Buy / Stop": ("num", "the app's safe buy price"),
    "52W High": ("num", "highest price in the last year"),
    "52W Low": ("num", "lowest price in the last year"),
    "200-DMA": ("num", "200-day average price"),
    "52W Pos %": ("num", "where today sits in the 52-week range, 0 to 100"),
    "P/E": ("num", "price over earnings"),
    "P/B": ("num", "price over book value"),
    "EV / EBIT": ("num", "enterprise value over operating profit"),
    "Div Yield %": ("num", "dividend as a percent of price"),
    "Shareholder Yield %": ("num", "dividends plus buybacks, in percent"),
    "5Y Val Percentile": ("num", "valuation against its own five-year range, 0 to 100"),
    # ---- quality and safety
    "Composite Score": ("num", "the app's 0 to 100 score"),
    "Quality Score": ("num", "the quality model's score"),
    "Inst Pts (/20)": ("num", "institution-style points, out of 20"),
    "Strat Pts (/12)": ("num", "strategy points, out of 12"),
    "Moat Pillars (/5)": ("num", "moat checks passed, out of 5"),
    "F-Score (0-9)": ("num", "Piotroski's nine checks"),
    "Altman Z": ("num", "bankruptcy test; above 3 is safe"),
    "Ohlson O": ("num", "bankruptcy test; below -3.2 is safe"),
    "Beneish M-Score": ("num", "earnings-manipulation test; below -2.2 is clean"),
    "ROE %": ("num", "return on equity, in percent"),
    "ROIC Spread %": ("num", "return above the cost of money, in percent"),
    "ROIIC %": ("num", "return on new invested capital, in percent"),
    "GP/Assets %": ("num", "gross profit over assets, in percent"),
    "Accruals %": ("num", "profit not backed by cash, in percent; lower is better"),
    "Cash Conv %": ("num", "free cash flow over net income, in percent"),
    "SEC SBC %": ("num", "stock pay over cash from operations, in percent"),
    "Interest Cov": ("num", "times operating profit covers interest"),
    "Owner EPS": ("num", "owner earnings per share"),
    # ---- growth and risk
    "3Y Revenue Growth %": ("num", "yearly revenue growth over three years"),
    "Asset Gr %": ("num", "yearly growth of total assets"),
    "12-1M Mom %": ("num", "price gain over the past year, skipping the last month"),
    "3Y Vol %": ("num", "how much the price moves, in percent a year"),
    "Beta": ("num", "movement against the market"),
    "Short % Float": ("num", "shares sold short, as a percent of the float"),
    "Days to Cover": ("num", "days of trading needed to close the short"),
    "C-Suite Buys": ("num", "number of executive buys on record"),
    "Evidence Coverage %": ("num", "share of the inputs that were found"),
}

# Only these numbers exist; anything else must be a comparison.
_OPS = ("<=", ">=", "==", "!=", "<", ">", "=")
_KEYWORDS = ("and", "or", "not")
_FORBIDDEN = ("__", "import", "exec", "eval", "open(", "os.", "sys.", "subprocess",
              "lambda", "def ", "class ", "query(", "@")
_NUM_RE = re.compile(r"[-+]?\d+(?:\.\d+)?%?")
_MAX_LEN = 300

# Longest first, so "ROIC Spread %" wins over "ROIC" and "F-Score (0-9)" over
# "F-Score". Names are compared in lower case.
_BY_LENGTH = sorted(ALLOWED_COLUMNS, key=len, reverse=True)


class Problem(ValueError):
    """A formula the user should fix, with a message written for the user."""


class _Tok(NamedTuple):
    kind: str          # col, op, num, text, and, or, not, lp, rp
    value: str
    at: int


def _boundary(text: str, start: int, end: int) -> bool:
    """True when the match at [start, end) is a whole word."""
    before = text[start - 1] if start > 0 else " "
    after = text[end] if end < len(text) else " "
    ok = lambda c: not (c.isalnum() or c == "_")
    return ok(before) and ok(after)


def _tokenise(text: str) -> list[_Tok]:
    out: list[_Tok] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "(":
            out.append(_Tok("lp", "(", i))
            i += 1
            continue
        if ch == ")":
            out.append(_Tok("rp", ")", i))
            i += 1
            continue
        if ch == "[":
            end = text.find("]", i)
            if end < 0:
                raise Problem(f"Missing closing bracket after position {i + 1}.")
            raw = text[i + 1:end].strip()
            name = _match_name(raw)
            if name is None:
                raise Problem(_unknown(raw))
            out.append(_Tok("col", name, i))
            i = end + 1
            continue
        if ch in "'\"":
            end = text.find(ch, i + 1)
            if end < 0:
                raise Problem(f"Missing closing quote after position {i + 1}.")
            out.append(_Tok("text", text[i + 1:end], i))
            i = end + 1
            continue
        # a column written without brackets
        hit = None
        for name in _BY_LENGTH:
            end = i + len(name)
            if end <= n and text[i:end].lower() == name.lower() and _boundary(text, i, end):
                hit = name
                break
        if hit:
            out.append(_Tok("col", hit, i))
            i += len(hit)
            continue
        low = text[i:].lower()
        word = None
        for key in _KEYWORDS:
            if low.startswith(key) and _boundary(text, i, i + len(key)):
                word = key
                break
        if word:
            out.append(_Tok({"and": "and", "or": "or", "not": "not"}[word], word, i))
            i += len(word)
            continue
        op = next((o for o in _OPS if text.startswith(o, i)), None)
        if op:
            out.append(_Tok("op", op, i))
            i += len(op)
            continue
        m = _NUM_RE.match(text, i)
        if m:
            out.append(_Tok("num", m.group(0), i))
            i = m.end()
            continue
        raise Problem(f"I do not understand “{text[i:i + 12].strip()}” at position {i + 1}. "
                      "Use a column name, a number, and and / or / not.")
    return out


def _outside_quotes(text: str) -> str:
    """The text with quoted values blanked out, for the safety scan."""
    out = []
    quote = None
    for ch in text:
        if quote is not None:
            if ch == quote:
                quote = None
            out.append(" ")
        elif ch in "'\"":
            quote = ch
            out.append(" ")
        else:
            out.append(ch)
    return "".join(out)


def _match_name(raw: str) -> str | None:
    for name in ALLOWED_COLUMNS:
        if name.lower() == raw.lower():
            return name
    return None


def _unknown(raw: str) -> str:
    close = difflib.get_close_matches(raw.lower(), [c.lower() for c in ALLOWED_COLUMNS],
                                      n=1, cutoff=0.5)
    if close:
        real = next(c for c in ALLOWED_COLUMNS if c.lower() == close[0])
        return f"I do not know the field “{raw}”. Did you mean “{real}”?"
    return f"I do not know the field “{raw}”. Pick a field from the list."


class _Parser:
    """Recursive descent over the tokens. Builds a tree, never code."""

    def __init__(self, toks: list[_Tok], columns: set[str] | None):
        self.toks = toks
        self.i = 0
        self.columns = columns

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self):
        tok = self.peek()
        if tok is None:
            raise Problem("The formula stops too early. Add a number or a field.")
        self.i += 1
        return tok

    def parse(self):
        if not self.toks:
            raise Problem("Type a rule first.")
        node = self.expr()
        if self.peek() is not None:
            tok = self.peek()
            raise Problem(f"Unexpected “{tok.value}” at position {tok.at + 1}. "
                          "Join comparisons with and / or.")
        return node

    def expr(self):
        node = self.and_expr()
        while True:
            tok = self.peek()
            if tok is None or tok.kind != "or":
                return node
            self.take()
            node = ("or", node, self.and_expr())

    def and_expr(self):
        node = self.term()
        while True:
            tok = self.peek()
            if tok is None or tok.kind != "and":
                return node
            self.take()
            node = ("and", node, self.term())

    def term(self):
        tok = self.peek()
        if tok is None:
            raise Problem("The formula stops too early. Add a condition.")
        if tok.kind == "not":
            self.take()
            return ("not", self.term())
        if tok.kind == "lp":
            self.take()
            node = self.expr()
            if self.peek() is None or self.peek().kind != "rp":
                raise Problem("A bracket is not closed.")
            self.take()
            return node
        return self.comparison()

    def comparison(self):
        col = self.take()
        if col.kind != "col":
            raise Problem(f"Expected a field where I found “{col.value}”. "
                          "Start a comparison with a field, like [P/B] < 1.5.")
        if self.columns is not None and col.value not in self.columns:
            raise Problem(f"“{col.value}” is not in this scan's rows. "
                          "Pick a field the table shows.")
        op = self.take()
        if op.kind != "op":
            raise Problem(f"Expected a comparison after “{col.value}” "
                          f"(one of < <= > >= = !=), not “{op.value}”.")
        val = self.take()
        kind, _ = ALLOWED_COLUMNS[col.value]
        if kind == "text":
            if op.value not in ("==", "!=", "="):
                raise Problem(f"“{col.value}” holds text, so compare it with = or != "
                              "and a quoted word, like [Sector] = 'Technology'.")
            if val.kind != "text":
                raise Problem(f"Put the word in quotes, like [Sector] = 'Technology'.")
            return ("cmp", col.value, "==" if op.value == "=" else op.value, val.value.lower(), "text")
        if val.kind != "num":
            raise Problem(f"“{col.value}” needs a number, like [P/B] < 1.5.")
        number = val.value.rstrip("%")
        return ("cmp", col.value, "==" if op.value == "=" else op.value, float(number), "num")


def _text_present(series: pd.Series) -> pd.Series:
    """True where a text cell holds a real word, not blank or a NaN marker."""
    raw = pd.Series(series)
    text = raw.astype(str).str.strip().str.lower()
    return raw.notna() & ~text.isin(("", "nan", "none", "nat"))


def _all_valid(node, df: pd.DataFrame) -> pd.Series:
    """Rows where every field inside this subtree has a real value."""
    kind = node[0]
    if kind in ("and", "or"):
        return _all_valid(node[1], df) & _all_valid(node[2], df)
    if kind == "not":
        return _all_valid(node[1], df)
    _, col, _op, _value, storage = node
    if storage == "text":
        return _text_present(df[col])
    return pd.to_numeric(df[col], errors="coerce").notna()


def _mask(node, df: pd.DataFrame) -> pd.Series:
    kind = node[0]
    if kind == "and":
        return _mask(node[1], df) & _mask(node[2], df)
    if kind == "or":
        return _mask(node[1], df) | _mask(node[2], df)
    if kind == "not":
        # A missing number never passes a limit, even when the limit is
        # wrapped in "not". Leave cells with missing inputs out of the result.
        return (~_mask(node[1], df)) & _all_valid(node[1], df)
    _, col, op, value, storage = node
    series = df[col]
    if storage == "text":
        text = series.astype(str).str.strip().str.lower()
        present = _text_present(series)
        hit = present & (text == value)
        return hit if op == "==" else (~hit) & present
    num = pd.to_numeric(series, errors="coerce")
    valid = num.notna()
    hit = {"<": num < value, "<=": num <= value, ">": num > value,
           ">=": num >= value, "==": num == value, "!=": num != value}[op]
    return (hit & valid).fillna(False).astype(bool)


def validate_formula(text: str, columns=None) -> tuple[bool, str]:
    """Check a formula without running it. Returns (ok, message for the user)."""
    if not isinstance(text, str) or not text.strip():
        return False, "Type a rule first."
    if len(text) > _MAX_LEN:
        return False, f"That is {len(text)} characters. Keep it under {_MAX_LEN}."
    # Do not reject a quoted text value such as 'Eval Corp' or 'a@b'. Only
    # code outside the quotes can be an injection attempt.
    low = _outside_quotes(text).lower()
    for bad in _FORBIDDEN:
        if bad in low:
            return False, f"I cannot accept “{bad.strip()}”. Use fields, numbers and and / or / not."
    try:
        # The parser checks each field against the columns it is given, so a
        # field that is not in this scan is reported with its own message.
        _Parser(_tokenise(text), set(columns) if columns is not None else None).parse()
    except Problem as exc:
        return False, str(exc)
    return True, ""


def apply_formula(df: pd.DataFrame, text: str) -> pd.DataFrame:
    """Return the rows that match. Raises Problem with a message for the user."""
    ok, msg = validate_formula(text, columns=set(df.columns))
    if not ok:
        raise Problem(msg)
    tree = _Parser(_tokenise(text), set(df.columns)).parse()
    return df[_mask(tree, df)].copy()


_WORDS = {"<": "under", "<=": "at or under", ">": "above",
          ">=": "at or above", "==": "equal to", "!=": "not equal to"}


def explain_formula(text: str) -> str:
    """One plain sentence: what the user asked for, in words."""
    try:
        tree = _Parser(_tokenise(text), None).parse()
    except Problem:
        return "This rule is not valid yet."
    return "You asked for names with " + _say(tree) + "."


def _say(node) -> str:
    kind = node[0]
    if kind in ("and", "or"):
        return f"{_say(node[1])} {kind} {_say(node[2])}"
    if kind == "not":
        return f"not ({_say(node[1])})"
    _, col, op, value, storage = node
    shown = f"“{value}”" if storage == "text" else f"{value:g}"
    return f"{col} {_WORDS[op]} {shown}"


def example_formulas() -> list[str]:
    """Four rules that work on today's rows."""
    return [
        "[P/B] < 1.5 and [Composite Score] > 70",
        "[Shareholder Yield %] > 4 and [F-Score (0-9)] >= 7",
        "[Altman Z] > 3 and [ROIC Spread %] > 0 and [P/E] < 25",
        "[Ohlson O] < -3 and [Sector] = 'Technology'",
    ]


RULE_API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
RULE_MODELS = ("gemini-3.1-flash-lite", "gemini-flash-lite-latest",
               "gemini-3.5-flash-lite", "gemini-flash-latest")


def build_rule_prompt(description: str, columns=None) -> str:
    """Prompt that asks for one rule in the strict screen language, nothing else."""
    wanted = list(columns) if columns is not None else list(ALLOWED_COLUMNS)
    fields = []
    for name in wanted:
        info = ALLOWED_COLUMNS.get(str(name))
        if info:
            fields.append(f"- [{name}] ({info[0]}): {info[1]}")
    return (
        "Translate the user's plain-English stock screen into our strict screen language.\n"
        "Use ONLY the fields listed below, with their exact names in square brackets.\n"
        "Grammar: comparisons joined by AND / OR / NOT and parentheses.\n"
        "Examples: [P/B] < 1.5 and [Composite Score] > 70; "
        "[Sector] = 'Technology'; [F-Score (0-9)] >= 7.\n"
        "Numbers may end in %, text values go in single quotes.\n"
        "Return ONLY one valid rule, one line, at most 300 characters.\n"
        "Do not write code, Python, dates, functions, explanations or fields not listed.\n"
        "If the request needs a field that is not listed or cannot be written as a rule, "
        "return exactly: CANNOT_TRANSLATE\n"
        f"User description: {str(description or '').strip()}\n"
        "Fields available:\n" + ("\n".join(fields) if fields else "- none")
    )


def clean_model_rule(text: str) -> str:
    """Take one rule out of a model reply, removing fences, backticks and labels."""
    raw = str(text or "").strip()
    raw = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw).strip()
    for line in [ln.strip() for ln in raw.splitlines() if ln.strip()]:
        line = re.sub(r"^(?:rule|screen|answer|formula)\s*:\s*", "", line, flags=re.I)
        line = line.strip().strip("`").strip()
        if line:
            return line[:500]
    return ""


def suggest_rule(description: str, columns=None, api_key: str = "",
                 models=RULE_MODELS, session=None, timeout: int = 30) -> dict:
    """Ask Gemini for a rule, then validate it with the strict parser.

    Nothing runs here. The caller shows the parsed rule first and applies it only
    when the user asks. Returns {ok, rule, explanation, error, model}.
    """
    desc = str(description or "").strip()
    if not desc:
        return {"ok": False, "rule": "", "explanation": "",
                "error": "Describe the screen you want first.", "model": ""}
    allowed = list(columns) if columns is not None else list(ALLOWED_COLUMNS)
    key = str(api_key or "").strip()
    if not key:
        return {"ok": False, "rule": "", "explanation": "",
                "error": "GEMINI_API_KEY is not configured.", "model": ""}
    if session is None:
        import requests
        session = requests
    prompt = build_rule_prompt(desc, allowed)
    errors = []
    for model in tuple(models or RULE_MODELS):
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 120},
        }
        try:
            res = session.post(
                f"{RULE_API_ROOT}/{model}:generateContent",
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json=body, timeout=timeout,
            )
            code = getattr(res, "status_code", 0)
            if code != 200:
                errors.append(f"{model}: HTTP {code}")
                continue
            payload = res.json()
            try:
                parts = payload["candidates"][0]["content"]["parts"]
                reply = "\n".join(str(p.get("text", "")) for p in parts if p.get("text")).strip()
            except Exception:
                reply = ""
            rule = clean_model_rule(reply)
            if not rule or rule.upper().startswith("CANNOT_TRANSLATE"):
                errors.append(f"{model}: could not translate")
                continue
            ok, msg = validate_formula(rule, columns=set(allowed))
            if not ok:
                return {"ok": False, "rule": rule, "explanation": "",
                        "error": f"The model's rule is not valid: {msg}", "model": model}
            return {"ok": True, "rule": rule, "explanation": explain_formula(rule),
                    "error": "", "model": model}
        except Exception as exc:
            errors.append(f"{model}: {type(exc).__name__}")
    return {"ok": False, "rule": "", "explanation": "",
            "error": "No model gave a rule (" + "; ".join(errors)[:180] + ").", "model": ""}


SCREEN_KEYS = ("name", "rule", "scan_date", "scan_version", "saved_utc", "sort")
MAX_SCREENS = 20


def screen_record(name: str, rule: str, scan_date: str = "", scan_version: str = "",
                  saved_utc: str | None = None) -> dict:
    """One saved screen: the rule, its name, the data date and the app version."""
    when = saved_utc or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "name": str(name or "").strip()[:60] or "My screen",
        "rule": str(rule or "").strip(),
        "scan_date": str(scan_date or "").strip(),
        "scan_version": str(scan_version or "").strip(),
        "saved_utc": str(when).strip(),
        "sort": "Composite Score, high to low",
    }


def add_screen(screens: list | None, record: dict, max_screens: int = MAX_SCREENS) -> list[dict]:
    """Put a screen first. A screen with the same name is replaced, not doubled."""
    rows = [dict(r) for r in (screens or []) if isinstance(r, dict)]
    key = str(record.get("name", "")).strip().lower()
    rows = [r for r in rows if str(r.get("name", "")).strip().lower() != key]
    rows.insert(0, dict(record))
    return rows[:max(1, int(max_screens))]


def remove_screen(screens: list | None, name: str) -> list[dict]:
    key = str(name or "").strip().lower()
    return [dict(r) for r in (screens or [])
            if isinstance(r, dict) and str(r.get("name", "")).strip().lower() != key]


def dump_screens(screens: list | None) -> str:
    rows = [{k: str(r.get(k, "") or "") for k in SCREEN_KEYS}
            for r in (screens or []) if isinstance(r, dict)]
    return json.dumps({"version": 1, "screens": rows}, indent=2) + "\n"


def parse_screens(raw) -> tuple[list[dict], str]:
    """Read a backup made by dump_screens. Bad rows are skipped with a note."""
    if not isinstance(raw, str) or not raw.strip():
        return [], "Paste a saved-screens backup first."
    try:
        data = json.loads(raw)
    except Exception:
        return [], "That text is not a saved-screens backup (JSON could not be read)."
    items = data.get("screens") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return [], "That backup holds no screen list."
    rows: list[dict] = []
    skipped = 0
    for item in items:
        if not isinstance(item, dict):
            skipped += 1
            continue
        rule = str(item.get("rule", "") or "").strip()
        if not rule:
            skipped += 1
            continue
        rows.append({k: str(item.get(k, "") or "").strip()[:500] for k in SCREEN_KEYS})
        rows[-1]["rule"] = rule[:500]
        rows[-1]["name"] = rows[-1]["name"][:60] or "My screen"
    rows = rows[:MAX_SCREENS]
    note = f"Skipped {skipped} row(s) with no rule." if skipped else ""
    return rows, note


def _self_check() -> bool:
    df = pd.DataFrame({
        "Ticker": ["A", "B", "C"],
        "P/B": [1.0, None, 3.0],
        "Sector": ["Tech", None, "Energy"],
        "Composite Score": [50.0, 90.0, 60.0],
    })
    def picks(rule):
        return list(apply_formula(df, rule)["Ticker"])
    assert picks("[P/B] != 2") == ["A", "C"]
    assert picks("[Sector] != 'Tech'") == ["C"]
    assert picks("not [P/B] > 2") == ["A"]
    assert picks("not [Sector] = 'Tech'") == ["C"]
    # and must bind tighter than or: A is Tech, so it passes without the
    # second test; a left-to-right parser would incorrectly drop A.
    assert picks("[Sector] = 'Tech' or [P/B] < 2 and [Composite Score] > 85") == ["A"]
    # Quoted text is data, not code, and must not be blocked by the safety scan.
    assert validate_formula("[Sector] = 'Eval @ Team'")[0]
    assert not validate_formula("__import__('os')")[0]
    assert validate_formula("('x' or 'y')")[0] is False
    # Saved screens: same name replaces, remove works, backup round-trips,
    # and bad backups return a message instead of raising.
    rec = screen_record("Value", "[P/B] < 1.5", scan_date="2026-12-28",
                        scan_version="16T-2026.5", saved_utc="2026-12-28T20:00:00Z")
    assert rec["name"] == "Value" and rec["scan_date"] == "2026-12-28"
    assert rec["sort"].startswith("Composite Score")
    one = add_screen([], rec)
    two = add_screen(one, screen_record("Quality", "[F-Score (0-9)] >= 7"))
    assert [r["name"] for r in two] == ["Quality", "Value"]
    again = add_screen(two, screen_record("value", "[P/B] < 2"))
    assert len(again) == 2 and again[0]["rule"] == "[P/B] < 2"
    assert [r["name"] for r in remove_screen(again, "QUALITY")] == ["value"]
    rows, msg = parse_screens(dump_screens(two))
    assert msg == "" and rows == [{k: r[k] for k in SCREEN_KEYS} for r in two]
    rows, msg = parse_screens('{"screens": [{"name": "No rule"}, {"name": "Ok", "rule": "[P/B] < 2"}]}')
    assert len(rows) == 1 and "Skipped 1" in msg
    assert parse_screens("not json")[0] == []
    assert parse_screens("")[0] == []
    many = [screen_record(f"S{i}", "[P/B] < 2") for i in range(30)]
    assert len(add_screen([], many[0]) + []) == 1
    for m in many[1:]:
        one = add_screen(one, m)
    assert len(one) == MAX_SCREENS
    # Plain-English builder: accepts a fenced reply, strips labels, validates the
    # parsed rule against the scan columns, and refuses code or unknown fields.
    class _Resp:
        def __init__(self, text, code=200):
            self.status_code = code
            self._text = text
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": self._text}]}}]}

    class _Sess:
        def __init__(self, text):
            self.text = text
            self.posts = []
        def post(self, url, **kw):
            self.posts.append(url)
            return _Resp(self.text)

    cols = {"P/B", "Composite Score", "F-Score (0-9)", "Sector"}
    sess = _Sess("```text\nRule: [P/B] < 1.5 and [Composite Score] > 70\n```")
    got = suggest_rule("cheap good companies", cols, "test-key", session=sess)
    assert got["ok"] and got["rule"] == "[P/B] < 1.5 and [Composite Score] > 70", got
    assert "under 1.5" in got["explanation"] and sess.posts
    assert "test-key" not in build_rule_prompt("cheap", cols)
    bad = suggest_rule("use roe", cols, "test-key",
                       session=_Sess("[P/B] < 1 and [ROE %] > 10"))
    assert not bad["ok"] and "not valid" in bad["error"]
    code_rule = suggest_rule("anything", cols, "test-key",
                             session=_Sess("__import__('os').system('x')"))
    assert not code_rule["ok"]
    none = suggest_rule("anything", cols, "test-key", session=_Sess("CANNOT_TRANSLATE"))
    assert not none["ok"]
    nokey = suggest_rule("cheap", cols, "", session=sess)
    assert not nokey["ok"] and "GEMINI_API_KEY" in nokey["error"]
    empty_desc = suggest_rule("", cols, "k", session=sess)
    assert not empty_desc["ok"]
    assert clean_model_rule("`[P/B] < 2`") == "[P/B] < 2"
    print("formula: all hand-worked cases pass")
    return True


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        _self_check()
    elif "--suggest" in sys.argv:
        i = sys.argv.index("--suggest")
        text = sys.argv[i + 1] if len(sys.argv) > i + 1 else ""
        out = suggest_rule(text, None, os.environ.get("GEMINI_API_KEY", ""))
        if out["ok"]:
            print("RULE:", out["rule"])
            print(out["explanation"])
        else:
            print("No rule:", out["error"])
            raise SystemExit(1)
    else:
        for rule in example_formulas():
            ok, msg = validate_formula(rule)
            print(("OK  " if ok else "BAD ") + rule + ("" if ok else "  -> " + msg))
            if ok:
                print("     " + explain_formula(rule))
