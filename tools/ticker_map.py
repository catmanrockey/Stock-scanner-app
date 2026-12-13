#!/usr/bin/env python3
"""Map an S&P 500 ticker that changed its symbol to the symbol used today.

Some companies left the index only because they changed their ticker. The price
files are saved under the new symbol, so the old symbol looks like a company
with no price. This module reads data/ticker_changes.csv, which holds only
changes confirmed by a company filing, an exchange notice or a company release.

Use it like this:

    from tools.ticker_map import replacement, resolve

    replacement("COG")   # "CTRA"  (or None when the name really delisted)
    resolve("COG")       # "CTRA"
    resolve("LEH")       # "LEH"   (no change, so the ticker comes back unchanged)

Rules that keep the history honest:

- A ticker is mapped only when the successor's saved price series starts before
  the old spell ends. A rename that points at a series with no overlapping years
  would add nothing and is left out of the file.
- Two well-known renames are deliberately absent: ACE to CB and TYC to JCI. The
  successor symbols were already listed companies before the change, so their
  older prices belong to a different company. Using them would mix two firms.
- The date in the file is the first day the new symbol traded. A caller that
  wants the same company's return across the change must use the old symbol up
  to that date and the new one after it, or use the new series for the whole
  spell only when the series is a continuation of the same listing.
"""
from functools import lru_cache
from pathlib import Path

import pandas as pd

CSV = Path(__file__).resolve().parent.parent / "data" / "ticker_changes.csv"


@lru_cache(maxsize=1)
def _table() -> dict[str, tuple[str, str]]:
    """{old_ticker: (new_ticker, effective_date)} from the CSV."""
    try:
        d = pd.read_csv(CSV, dtype=str).fillna("")
    except FileNotFoundError:
        return {}  # no renames saved, so every ticker stays as it is
    except Exception as exc:
        # Without this table a renamed ticker looks like a company that left the
        # index, which would quietly change the panel. Say so.
        print(f"note: data/ticker_changes.csv will not read ({type(exc).__name__}); "
              "a renamed ticker is left as it is", flush=True)
        return {}
    out: dict[str, tuple[str, str]] = {}
    for _, r in d.iterrows():
        old = str(r.get("old_ticker", "")).strip().upper()
        new = str(r.get("new_ticker", "")).strip().upper()
        if old and new and old != new:
            out[old] = (new, str(r.get("effective_date", "")).strip())
    return out


def replacement(ticker: str) -> str | None:
    """The symbol used today for a ticker that changed, or None."""
    return _table().get(str(ticker).strip().upper(), (None, ""))[0]


def change_date(ticker: str) -> str | None:
    """The first day the new symbol traded, or None."""
    day = _table().get(str(ticker).strip().upper(), ("", None))[1]
    return day or None


def resolve(ticker: str) -> str:
    """The symbol used today, or the ticker unchanged when there is no change."""
    old = str(ticker).strip().upper()
    return replacement(old) or old


def mapped() -> dict[str, str]:
    """{old: new} for every confirmed change, for reports and tests."""
    return {old: new for old, (new, _) in _table().items()}
