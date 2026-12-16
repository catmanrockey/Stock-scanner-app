#!/usr/bin/env python3
"""Run the app's sell check on your holdings, from a file or the secret.

The app keeps holdings in the browser session or in MY_HOLDINGS_JSON and writes
no shared file. This script reads MY_HOLDINGS_JSON when it is set, or a JSON file
path given on the command line, or holdings.json beside the app if it exists.

Usage:
    python3 tools/check_holdings.py
    python3 tools/check_holdings.py my_holdings_backup.json
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOLDINGS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "holdings.json"


def load_app():
    spec = importlib.util.spec_from_file_location("scanner", ROOT / "android_scanner_app.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["scanner"] = mod
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    raw = os.environ.get("MY_HOLDINGS_JSON", "").strip()
    where = "MY_HOLDINGS_JSON"
    if not raw:
        where = str(HOLDINGS)
        if not HOLDINGS.exists():
            sys.exit("No holdings found. Set MY_HOLDINGS_JSON or pass the backup JSON path.")
        raw = HOLDINGS.read_text()
    try:
        rows = json.loads(raw)
    except ValueError as exc:
        sys.exit(f"{where} is not valid JSON: {exc}")
    if not isinstance(rows, list) or not rows:
        sys.exit(f"{where} is empty.")

    app = load_app()
    cik_map = app.load_sec_cik_map(fresh=True)
    macro = app.fetch_macro_regime()
    table, sells = app.evaluate_user_holdings_list(rows, cik_map, macro)
    if table.empty:
        sys.exit("No holding could be checked. Each row needs a ticker and shares.")

    cols = ["Ticker", "Shares", "Avg Cost", "Price", "Value ($)", "Cost ($)", "Gain ($)",
            "P&L %", "Weight %", "Action", "Reason"]
    print(table[cols].to_string(index=False))
    print(f"\nCash cushion suggested by the market regime: {table['_cash_pct'].iloc[0]}%")
    if sells:
        print("\nSell alerts:")
        for s in sells:
            print(f"  {s['Ticker']} at ${s['Price']:.2f}: {s['Action']} - {s['Reason']}")
    else:
        print("\nNo sell alert: every holding passed the rules.")


if __name__ == "__main__":
    main()
