#!/usr/bin/env python3
"""Run the app's sell check on the holdings saved in holdings.json.

The app writes that file when you paste your holdings and press Save. This
script reads the same file and prints one row per holding with the action and
the reason, so the check can also run from a terminal or from me.

Usage:
    python3 tools/check_holdings.py
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOLDINGS = ROOT / "holdings.json"


def load_app():
    spec = importlib.util.spec_from_file_location("scanner", ROOT / "android_scanner_app.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["scanner"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    if not HOLDINGS.exists():
        sys.exit("No holdings.json yet. Paste your holdings in the app and press Save.")
    try:
        rows = json.loads(HOLDINGS.read_text())
    except ValueError as exc:
        sys.exit(f"holdings.json is not valid JSON: {exc}")
    if not isinstance(rows, list) or not rows:
        sys.exit("holdings.json is empty.")

    app = load_app()
    cik_map = app.load_sec_cik_map()
    macro = app.fetch_macro_regime()
    table, sells = app.evaluate_user_holdings_list(rows, cik_map, macro)
    if table.empty:
        sys.exit("No holding could be checked. Each row needs a ticker and shares.")

    cols = ["Ticker", "Shares", "Avg Cost", "Price", "Value ($)", "P&L %", "Action", "Reason"]
    print(table[cols].to_string(index=False))
    print(f"\nCash cushion suggested by the market regime: {table['_cash_pct'].iloc[0]}%")
    if sells:
        print("\nSell alerts:")
        for s in sells:
            print(f"  {s['Ticker']} at ${s['Price']:.2f}: {s['Action']} - {s['Reason']}")
    else:
        print("\nNo sell alert: every holding passed the rules.")


if __name__ == "__main__":
    import sys as _sys
    # --help used to run the job and exit 1 with "No holdings.json yet".
    if any(a in ("-h", "--help") for a in _sys.argv[1:]):
        print(__doc__ or "this tool takes no options")
        raise SystemExit(0)
    main()
