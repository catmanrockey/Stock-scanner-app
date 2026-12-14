#!/usr/bin/env python3
"""The one signal table, and the one frozen method.

Before this file, the same 23 signals and the same four-signal mix were copied
into method_search, factor_lab, preset_methods, survivorship, robustness and the
backtest tool. A weight changed in one copy and not the others would make two
reports describe two different methods under one name.

Now every script reads this file. A change here changes the whole chain at once,
which is why tools/data_check.py also checks that the frozen mix in every report
matches this one.

    python tools/signals.py     # print the table
"""
from __future__ import annotations

# name: (panel column, a bigger number is a better signal)
SIGNALS: dict[str, tuple[str, bool]] = {
    "book/market": ("bm", True),
    "earnings yield": ("ey", True),
    "gross profit/assets": ("gpa", True),
    "Piotroski": ("fscore", True),
    "accruals": ("accruals", False),
    "Ohlson O": ("ohlson", False),
    "shareholder yield": ("sy", True),
    "ROA": ("roa", True),
    "momentum": ("mom", True),
    "low PEG": ("peg", False),
    "low volatility": ("vol", False),
    "near 52w high": ("prox", True),
    "momentum 12-1": ("mom12_1", True),
    "one-month reversal": ("rev1m", False),
    "MAX lottery": ("max_ret", False),
    "low asset growth": ("asset_growth", False),
    "low net operating assets": ("noa", False),
    "low share issuance": ("shares_chg", False),
    "cash flow/assets": ("cfo_a", True),
    "free cash flow/assets": ("fcf_a", True),
    "ROIC": ("roic", True),
    "gross margin": ("gp_margin", True),
    "Altman Z": ("altman", True),
}

# The method frozen for the forward record on 2026-12-13. Equal weight.
FROZEN_LABEL = "App four-signal mix"
FROZEN_MIX: dict[str, float] = {
    "book/market": 1.0,
    "gross profit/assets": 1.0,
    "accruals": 1.0,
    "Ohlson O": 1.0,
}


def higher(name: str) -> bool:
    """True when a bigger number of this signal is better."""
    return SIGNALS[name][1]


def weights(names) -> dict[str, float]:
    """An equal-weight mix from a list of signal names."""
    return {name: 1.0 for name in names}


if __name__ == "__main__":
    import sys as _sys
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    print(f"{len(SIGNALS)} signals")
    for name, (col, up) in SIGNALS.items():
        print(f"  {name:28s} {col:14s} {'higher' if up else 'lower'} is better")
    print(f"\nfrozen mix: {', '.join(FROZEN_MIX)}")
