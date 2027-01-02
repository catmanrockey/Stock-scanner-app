#!/usr/bin/env python3
"""Run the full two-week refresh of every saved data source and report.

This is the safe orchestrator for the biweekly GitHub Actions job. It runs the
existing refresh scripts instead of copying their logic, with one timeout per
step. One failed source is logged and does not stop the other sources. Optional
steps that need a missing API key are marked SKIP, never FAIL. No API key value
is printed or written to the status file; only the key name and a true/false
"present" flag are recorded.

Usage:
    python tools/biweekly_refresh.py --check
    python tools/biweekly_refresh.py --list
    python tools/biweekly_refresh.py --dry-run --phase data
    python tools/biweekly_refresh.py --run --phase data
    python tools/biweekly_refresh.py --run --phase research --strict
    python tools/biweekly_refresh.py --run --phase all

Extra sources (from a future fetch tool) can be added without editing this
file: put a JSON list in data/biweekly_refresh_steps.json. Each item has:
    {"id": "fmp_refresh", "source": "FMP", "phase": "data",
     "script": "tools/fetch_fmp.py", "args": ["--refresh"],
     "timeout": 900, "requires": ["FMP_API_KEY"], "optional": true}
The workflow already passes the known API keys as environment variables.

Exit code:
    --check passes when the step table and workflow file are valid.
    --run returns 1 when every attempted step in the phase fails, or when
    --strict is set and a required step fails. `optional` failures do not
    count as required. A missing required key is SKIP, not FAIL.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS_PATH = ROOT / "data" / "source_refresh_status.json"
EXTRA_STEPS_PATH = ROOT / "data" / "biweekly_refresh_steps.json"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "biweekly_refresh.yml"
PY = sys.executable

# Names only. Values are never read into status output and never printed.
KNOWN_ENV_KEYS = (
    "SEC_CONTACT_EMAIL",
    "MY_HOLDINGS_JSON",
    "MY_WATCHLIST_JSON",
    "TIINGO_API_KEY",
    "TWELVEDATA_API_KEY",
    "ALPHAVANTAGE_API_KEY",
    "TAVILY_API_KEY",
    "GEMINI_API_KEY",
    "FMP_API_KEY",
    "EODHD_API_TOKEN",
    "WISESHEETS_API_KEY",
    "BUSINESSQUANT_API_KEY",
    "MASSIVE_API_KEY",
    "KAGGLE_KEY",
    "KAGGLE_USERNAME",
    "FINNHUB_API_KEY",
)

DATA_STEPS = [
    {"id": "membership", "source": "Wikipedia S&P 500 member list",
     "phase": "data", "script": "tools/fetch_membership.py", "args": [],
     "timeout": 900},
    {"id": "sp400_membership", "source": "Wikipedia S&P 400 member list and change log",
     "phase": "data", "script": "tools/fetch_midcap.py", "args": ["membership"],
     "timeout": 900, "optional": True},
    {"id": "sp600_membership", "source": "Wikipedia S&P 600 member list",
     "phase": "data", "script": "tools/fetch_sp600.py", "args": [],
     "timeout": 300, "optional": True},
    {"id": "insider", "source": "SEC Form 4 insider trades",
     "phase": "data", "script": "tools/fetch_insider.py", "args": ["2010"],
     "timeout": 1500},
    {"id": "short_interest", "source": "FINRA short interest",
     "phase": "data", "script": "tools/fetch_short_interest.py", "args": ["2017"],
     "timeout": 1500},
    {"id": "factors", "source": "Ken French factor library",
     "phase": "data", "script": "tools/fetch_factors.py", "args": [],
     "timeout": 300},
    {"id": "sec_cache", "source": "SEC company facts cache",
     "phase": "data", "script": "tools/warm_cache.py",
     "args": ["--fill", "--limit", "120"], "timeout": 900},
    {"id": "13f", "source": "SEC 13F portfolios and overlap",
     "phase": "data", "script": "tools/smart_money.py",
     "args": ["--auto", "--force"], "timeout": 1800},
    {"id": "prices", "source": "Yahoo daily price files",
     "phase": "data", "script": "tools/fetch_prices.py", "args": ["refresh"],
     "timeout": 2400},
    {"id": "twelvedata", "source": "Twelve Data recent prices",
     "phase": "data", "script": "tools/fetch_twelvedata.py",
     "args": ["refresh", "150"], "timeout": 1800,
     "requires": ["TWELVEDATA_API_KEY"], "optional": True},
    {"id": "nasdaq", "source": "Nasdaq quote history cross-check",
     "phase": "data", "script": "tools/fetch_nasdaq.py", "args": ["refresh"],
     "timeout": 2700},
    {"id": "wide_prices", "source": "Yahoo batch wide prices",
     "phase": "data", "script": "tools/prices_online.py", "args": ["--build"],
     "timeout": 1200},
    {"id": "wide_facts_extra", "source": "SEC company facts blank fill for wide screen",
     "phase": "data", "script": "tools/facts_fallback.py", "args": ["--limit", "200"],
     "timeout": 1200, "optional": True},
    {"id": "wide_screen", "source": "SEC frames wide screen",
     "phase": "data", "script": "tools/wide_screen.py", "args": ["--build"],
     "timeout": 600},
    # The wide list can gain a ticker. The nightly check compares the saved
    # whole-market status with that list, so re-merge it here in the same run.
    {"id": "whole_market_merge", "source": "Whole-market status for the wide list",
     "phase": "data", "script": "tools/whole_market.py", "args": ["--merge"],
     "timeout": 600},
    {"id": "small_prices", "source": "Saved holdings and watchlist prices",
     "phase": "data", "script": "tools/refresh_small_prices.py", "args": [],
     "timeout": 600},
    {"id": "free_archive", "source": "Public S&P 500 price archive (GitHub)",
     "phase": "data", "func": "free_archive", "timeout": 900,
     "optional": True},
    {"id": "prune", "source": "Old cache cleanup",
     "phase": "data", "script": "tools/refresh_sources.py", "args": ["prune"],
     "timeout": 300},
    {"id": "stamp", "source": "Last update stamp",
     "phase": "data", "script": "tools/refresh_sources.py", "args": ["stamp"],
     "timeout": 120},
]

RESEARCH_STEPS = [
    {"id": "panel_sp500", "source": "S&P 500 panel",
     "phase": "research", "script": "tools/build_panel.py",
     "args": ["--facts", "hf"], "timeout": 1200},
    {"id": "panel_reasons", "source": "S&P 500 panel reasons",
     "phase": "research", "script": "tools/build_panel.py",
     "args": ["--reasons"], "timeout": 600},
    {"id": "panel_mid", "source": "S&P 400 panel",
     "phase": "research", "script": "tools/build_panel_mid.py", "args": [],
     "timeout": 900},
    {"id": "membership_bias", "source": "Membership bias report",
     "phase": "research", "script": "tools/membership_bias.py", "args": [],
     "timeout": 600},
    {"id": "survivorship", "source": "Survivorship report",
     "phase": "research", "script": "tools/survivorship.py", "args": [],
     "timeout": 600},
    {"id": "factor_lab", "source": "Factor lab (large caps)",
     "phase": "research", "script": "tools/factor_lab.py", "args": ["--force"],
     "timeout": 1200},
    {"id": "factor_lab_mid", "source": "Factor lab (mid caps)",
     "phase": "research", "script": "tools/factor_lab.py",
     "args": ["--force", "--panel", "data/panel_mid.csv", "--tag", "mid"],
     "timeout": 1200},
    {"id": "joint_test", "source": "Joint test",
     "phase": "research", "script": "tools/joint_test.py", "args": [],
     "timeout": 600},
    {"id": "robustness", "source": "Robustness report",
     "phase": "research", "script": "tools/robustness.py", "args": [],
     "timeout": 1200},
    {"id": "sector_test", "source": "Sector test",
     "phase": "research", "script": "tools/sector_test.py", "args": [],
     "timeout": 600},
    {"id": "factor_check", "source": "Factor check",
     "phase": "research", "script": "tools/factor_check.py", "args": [],
     "timeout": 600},
    {"id": "sell_rules", "source": "Sell rules report",
     "phase": "research", "script": "tools/sell_rules.py", "args": [],
     "timeout": 600},
    {"id": "preset_methods", "source": "Preset methods report",
     "phase": "research", "script": "tools/preset_methods.py", "args": [],
     "timeout": 600},
    {"id": "pit_check", "source": "Point-in-time check",
     "phase": "research", "script": "tools/pit_check.py", "args": [],
     "timeout": 600},
    {"id": "sensitivity", "source": "Sensitivity report",
     "phase": "research", "script": "tools/sensitivity.py", "args": [],
     "timeout": 900},
    {"id": "cross_universe", "source": "Cross-universe report",
     "phase": "research", "script": "tools/cross_universe.py", "args": [],
     "timeout": 900},
    {"id": "scan_archive", "source": "Saved scan archive",
     "phase": "research", "script": "tools/scan_archive.py", "args": [],
     "timeout": 300},
    {"id": "investor_forward", "source": "Investor method forward record",
     "phase": "research", "script": "tools/investor_forward.py",
     "args": ["--record", "--score"], "timeout": 600},
    {"id": "snapshot_ledger", "source": "Point-in-time snapshot ledger",
     "phase": "research", "script": "tools/snapshot_ledger.py",
     "args": ["--from-latest"], "timeout": 300},
    {"id": "score_alerts", "source": "Alert scorecard",
     "phase": "research", "script": "tools/score_alerts.py", "args": [],
     "timeout": 300},
    {"id": "paper_record", "source": "Paper ledger record",
     "phase": "research", "script": "tools/paper_ledger.py", "args": ["--record"],
     "timeout": 300},
    {"id": "paper_update", "source": "Paper ledger fill",
     "phase": "research", "script": "tools/paper_ledger.py", "args": ["--update"],
     "timeout": 600},
    {"id": "paper_report", "source": "Paper ledger report",
     "phase": "research", "script": "tools/paper_ledger.py", "args": ["--report"],
     "timeout": 300},
    {"id": "record_report", "source": "Frozen record report",
     "phase": "research", "script": "tools/record_report.py", "args": [],
     "timeout": 600},
    {"id": "build_figures", "source": "Headline figures file",
     "phase": "research", "script": "tools/build_figures.py", "args": [],
     "timeout": 600},
    {"id": "source_coverage", "source": "Saved source coverage report",
     "phase": "research", "script": "tools/source_coverage.py", "args": [],
     "timeout": 600},
    {"id": "data_check", "source": "Data and page check",
     "phase": "research", "script": "tools/data_check.py", "args": [],
     "timeout": 1800},
]

CUSTOM_FUNCS = {"free_archive": "free_archive"}
PHASES = ("data", "research")


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _key_present(name: str) -> bool:
    return bool(str(os.environ.get(str(name), "") or "").strip())


def _env_key_flags() -> dict:
    """Names and true/false only. Never include a value or a length."""
    return {name: _key_present(name) for name in KNOWN_ENV_KEYS}


def _script_path(rel: str) -> Path:
    path = (ROOT / str(rel)).resolve()
    try:
        path.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise ValueError(f"script is outside the repo: {rel}") from exc
    return path


def _validate_step(raw, origin: str) -> dict:
    if not isinstance(raw, dict):
        raise ValueError(f"{origin}: each step must be an object")
    step = dict(raw)
    sid = str(step.get("id") or "").strip()
    if not sid:
        raise ValueError(f"{origin}: a step has no id")
    source = str(step.get("source") or sid).strip()
    phase = str(step.get("phase") or "").strip()
    if phase not in PHASES:
        raise ValueError(f"{origin}: step {sid} has phase {phase!r}; use data or research")
    if step.get("func"):
        func = str(step["func"]).strip()
        if func not in CUSTOM_FUNCS:
            raise ValueError(f"{origin}: step {sid} has unknown func {func!r}")
        if "script" in step and step.get("script"):
            raise ValueError(f"{origin}: step {sid} has both func and script")
    else:
        script = str(step.get("script") or "").strip()
        if not script:
            raise ValueError(f"{origin}: step {sid} needs script or func")
        path = _script_path(script)
        if not path.exists():
            raise ValueError(f"{origin}: step {sid} script does not exist: {script}")
        if path.suffix != ".py":
            raise ValueError(f"{origin}: step {sid} script must be a .py file: {script}")
    args = step.get("args") or []
    if not isinstance(args, list) or any(not isinstance(a, (str, int, float)) for a in args):
        raise ValueError(f"{origin}: step {sid} args must be a list of simple values")
    step["args"] = [str(a) for a in args]
    try:
        timeout = int(step.get("timeout", 600))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{origin}: step {sid} timeout must be a number") from exc
    if timeout < 30:
        raise ValueError(f"{origin}: step {sid} timeout must be at least 30 seconds")
    requires = step.get("requires") or []
    if not isinstance(requires, list) or any(not isinstance(x, str) or not x.strip() for x in requires):
        raise ValueError(f"{origin}: step {sid} requires must be a list of key names")
    step["timeout"] = timeout
    step["requires"] = [str(x).strip() for x in requires]
    step["optional"] = bool(step.get("optional", False))
    step["id"] = sid
    step["source"] = source
    return step


def _load_extra_steps() -> list[dict]:
    if not EXTRA_STEPS_PATH.exists():
        return []
    try:
        raw = json.loads(EXTRA_STEPS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"extra steps file will not read: {type(exc).__name__}: {exc}") from exc
    if not isinstance(raw, list):
        raise ValueError("extra steps file must hold a JSON list")
    return [_validate_step(item, str(EXTRA_STEPS_PATH.relative_to(ROOT)))
            for item in raw]


def all_steps() -> list[dict]:
    out = []
    for origin, block in (("built-in", DATA_STEPS), ("built-in", RESEARCH_STEPS)):
        for raw in block:
            out.append(_validate_step(raw, origin))
    out.extend(_load_extra_steps())
    seen = set()
    for step in out:
        if step["id"] in seen:
            raise ValueError(f"duplicate step id: {step['id']}")
        seen.add(step["id"])
    return out


def _command(step: dict) -> list[str]:
    if step.get("func"):
        return []
    return [PY, str(_script_path(step["script"]))] + list(step.get("args") or [])


def _step_plan(step: dict) -> str:
    if step.get("func"):
        text = f"custom:{step['func']}"
    else:
        bits = [step["script"]] + list(step.get("args") or [])
        text = "python " + " ".join(bits)
    req = ""
    if step.get("requires"):
        req = " requires=" + ",".join(step["requires"])
    opt = " optional" if step.get("optional") else ""
    return f"{step['id']} [{step['phase']}] ({step['source']}): {text} timeout={step['timeout']}s{req}{opt}"


def _download(url: str, dest: Path, timeout: int = 120) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "stock-scanner-biweekly-refresh"})
    tmp = dest.with_name(dest.name + ".part")
    with urllib.request.urlopen(req, timeout=timeout) as response:
        with tmp.open("wb") as fh:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                fh.write(chunk)
    os.replace(tmp, dest)


def _run_free_archive(timeout: int) -> tuple[bool, str]:
    """Download the free S&P 500 archive release and run its fill/check tool."""
    started = time.time()
    dest = Path(os.environ.get("SP500DATA_DIR", "/tmp/sp500data"))
    dest.mkdir(parents=True, exist_ok=True)
    api = "https://api.github.com/repos/Johnbrick123/sp500-data/releases/latest"
    try:
        req = urllib.request.Request(api, headers={"User-Agent": "stock-scanner-biweekly-refresh"})
        with urllib.request.urlopen(req, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
        tag = str(payload.get("tag_name") or "").strip()
        if not tag:
            return False, "latest release has no tag"
        base = f"https://github.com/Johnbrick123/sp500-data/releases/download/{tag}"
        for name in ("prices.parquet", "members.parquet",
                     "membership_intervals.parquet", "verification_report.txt"):
            _download(f"{base}/{name}", dest / name, timeout=min(180, timeout))
            print(f"  downloaded {name} ({(dest / name).stat().st_size:,} bytes)", flush=True)
    except Exception as exc:
        return False, f"download failed: {type(exc).__name__}: {exc}"[:240]
    remaining = max(30, int(timeout - (time.time() - started)))
    env = os.environ.copy()
    env["SP500DATA_DIR"] = str(dest)
    try:
        proc = subprocess.run(
            [PY, str(ROOT / "tools" / "sp500data_check.py"), "--fill", "--report"],
            cwd=ROOT, env=env, timeout=remaining)
    except subprocess.TimeoutExpired:
        return False, f"timeout after {timeout}s"
    return (proc.returncode == 0,
            f"archive {tag}, exit {proc.returncode}")


def _execute(step: dict) -> tuple[bool, str]:
    timeout = int(step["timeout"])
    if step.get("func") == "free_archive":
        return _run_free_archive(timeout)
    cmd = _command(step)
    try:
        proc = subprocess.run(cmd, cwd=ROOT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, f"timeout after {timeout}s"
    except OSError as exc:
        return False, f"could not start: {type(exc).__name__}: {exc}"[:240]
    return proc.returncode == 0, f"exit {proc.returncode}"


def _read_status() -> dict:
    try:
        data = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_status(status: dict) -> None:
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(status)
    payload["updated_utc"] = _utc_now()
    payload["tool"] = "tools/biweekly_refresh.py"
    payload["env_keys_present"] = _env_key_flags()
    tmp = STATUS_PATH.with_name(STATUS_PATH.name + ".part")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    os.replace(tmp, STATUS_PATH)


def _select_steps(steps: list[dict], phase: str, only: set[str], skip: set[str]) -> list[dict]:
    wanted_phases = set(PHASES) if phase == "all" else {phase}
    out = []
    for step in steps:
        if step["phase"] not in wanted_phases:
            continue
        if only and step["id"] not in only:
            continue
        if step["id"] in skip:
            continue
        out.append(step)
    return out


def _missing_keys(step: dict) -> list[str]:
    return [k for k in step.get("requires", []) if not _key_present(k)]


def dry_run(steps: list[dict]) -> int:
    print("biweekly_refresh dry run (no command is run, no file is written)", flush=True)
    flags = _env_key_flags()
    present = [name for name, ok in flags.items() if ok]
    missing_known = [name for name, ok in flags.items() if not ok]
    print("keys present (names only): " + (", ".join(present) or "none"), flush=True)
    print("keys not set (names only): " + (", ".join(missing_known) or "none"), flush=True)
    for step in steps:
        miss = _missing_keys(step)
        suffix = " -> SKIP (missing " + ", ".join(miss) + ")" if miss else ""
        print("  " + _step_plan(step) + suffix, flush=True)
    counts = {p: sum(1 for s in steps if s["phase"] == p) for p in PHASES}
    print(f"planned: data={counts['data']} research={counts['research']}", flush=True)
    return 0


def run(steps: list[dict], phase: str, strict: bool, only: set[str], skip: set[str]) -> int:
    selected = _select_steps(steps, phase, only, skip)
    if not selected:
        print("biweekly_refresh: no step selected", flush=True)
        return 0
    flags = _env_key_flags()
    print(f"[{_utc_now()}] biweekly_refresh phase={phase} steps={len(selected)} "
          f"strict={strict} keys_present={sum(1 for v in flags.values() if v)}", flush=True)
    status = _read_status()
    phases = status.get("phases") if isinstance(status.get("phases"), dict) else {}
    history = status.get("history") if isinstance(status.get("history"), list) else []
    phase_record = {
        "phase": phase,
        "started_utc": _utc_now(),
        "finished_utc": "",
        "strict": bool(strict),
        "steps": [],
    }
    results: list[dict] = []
    for step in selected:
        sid = step["id"]
        started = _utc_now()
        t0 = time.time()
        miss = _missing_keys(step)
        if miss:
            result = {
                "id": sid, "source": step["source"], "status": "SKIP",
                "optional": step.get("optional", False), "seconds": 0,
                "detail": "missing key: " + ", ".join(miss),
                "started_utc": started, "finished_utc": _utc_now(),
            }
            print(f"[{started}] SKIP {sid} ({step['source']}): {result['detail']}", flush=True)
        else:
            label = f"{sid} ({step['source']})"
            if step.get("func"):
                print(f"[{started}] RUN  {label}: custom:{step['func']} timeout={step['timeout']}s",
                      flush=True)
            else:
                print(f"[{started}] RUN  {label}: python {' '.join([step['script']] + step['args'])} "
                      f"timeout={step['timeout']}s", flush=True)
            ok, detail = _execute(step)
            result = {
                "id": sid, "source": step["source"], "status": "OK" if ok else "FAIL",
                "optional": step.get("optional", False),
                "seconds": round(time.time() - t0, 1), "detail": detail,
                "started_utc": started, "finished_utc": _utc_now(),
            }
            print(f"[{result['finished_utc']}] {result['status']} {sid} "
                  f"({result['seconds']}s): {detail}", flush=True)
        phase_record["steps"].append(result)
        results.append(result)
        phases[phase] = dict(phase_record)
        status["phases"] = phases
        _write_status(status)

    phase_record["finished_utc"] = _utc_now()
    phases[phase] = dict(phase_record)
    status["phases"] = phases
    history.append({
        "phase": phase,
        "started_utc": phase_record["started_utc"],
        "finished_utc": phase_record["finished_utc"],
        "strict": bool(strict),
        "steps": [
            {"id": r["id"], "status": r["status"], "optional": r["optional"],
             "seconds": r["seconds"], "detail": r["detail"]}
            for r in results
        ],
    })
    status["history"] = history[-20:]
    _write_status(status)

    attempted = [r for r in results if r["status"] != "SKIP"]
    failed = [r for r in results if r["status"] == "FAIL"]
    failed_required = [r for r in failed if not r.get("optional")]
    skipped = [r for r in results if r["status"] == "SKIP"]
    print(f"[{_utc_now()}] done phase={phase}: "
          f"ok={sum(1 for r in results if r['status'] == 'OK')} "
          f"fail={len(failed)} skip={len(skipped)}", flush=True)
    if failed:
        print("failed steps: " + ", ".join(f"{r['id']} ({r['detail']})" for r in failed),
              flush=True)
    if skipped:
        print("skipped steps: " + ", ".join(f"{r['id']} ({r['detail']})" for r in skipped),
              flush=True)
    if attempted and not any(r["status"] == "OK" for r in attempted):
        print("biweekly_refresh: every attempted step failed", flush=True)
        return 1
    if strict and failed_required:
        print("biweekly_refresh: strict mode stops on required failures", flush=True)
        return 1
    return 0


def self_check() -> int:
    steps = all_steps()
    assert steps, "no steps"
    ids = [s["id"] for s in steps]
    assert len(ids) == len(set(ids)), "duplicate step id"
    assert all(s["phase"] in PHASES for s in steps)
    assert all(s["timeout"] >= 30 for s in steps)
    assert any(s["id"] == "data_check" for s in steps)
    assert any(s["id"] == "13f" for s in steps)
    assert any(s["id"] == "prices" for s in steps)
    # A missing key makes a step SKIP, not FAIL.
    test_step = _validate_step({
        "id": "fake_key_step", "phase": "data",
        "script": "tools/refresh_sources.py", "args": ["stamp"],
        "timeout": 120, "requires": ["__BIWEEKLY_TEST_KEY__"],
    }, "self-check")
    assert _missing_keys(test_step) == ["__BIWEEKLY_TEST_KEY__"]
    old = os.environ.pop("__BIWEEKLY_TEST_KEY__", None)
    try:
        assert _missing_keys(test_step) == ["__BIWEEKLY_TEST_KEY__"]
        os.environ["__BIWEEKLY_TEST_KEY__"] = "x"
        assert _missing_keys(test_step) == []
    finally:
        os.environ.pop("__BIWEEKLY_TEST_KEY__", None)
        if old is not None:
            os.environ["__BIWEEKLY_TEST_KEY__"] = old
    # The command builder points at real scripts and passes args in order.
    cmd = _command(_validate_step(DATA_STEPS[-1], "self-check"))
    assert cmd[0] == PY and cmd[-1] == "stamp" and Path(cmd[1]).exists()
    # Status helper writes no secret value.
    flags = _env_key_flags()
    assert set(flags) == set(KNOWN_ENV_KEYS)
    assert all(v is True or v is False for v in flags.values())
    assert EXTRA_STEPS_PATH.name == "biweekly_refresh_steps.json"
    if EXTRA_STEPS_PATH.exists():
        extra = _load_extra_steps()
        assert isinstance(extra, list)
    # The workflow file is checked separately with a YAML parser; here check
    # that the expected file exists and contains the two phases.
    if WORKFLOW_PATH.exists():
        text = WORKFLOW_PATH.read_text(encoding="utf-8")
        assert "--phase data" in text and "--phase research" in text
    print("biweekly_refresh: all offline cases pass")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="offline self-check, no files written")
    ap.add_argument("--list", action="store_true", help="list the planned steps only")
    ap.add_argument("--dry-run", action="store_true", help="show plan and key presence only")
    ap.add_argument("--run", action="store_true", help="run the selected phase")
    ap.add_argument("--phase", choices=("data", "research", "all"), default="all")
    ap.add_argument("--only", default="", help="comma-separated step ids to run")
    ap.add_argument("--skip", default="", help="comma-separated step ids to skip")
    ap.add_argument("--strict", action="store_true",
                    help="return 1 when a non-optional step fails")
    args = ap.parse_args()
    if args.check:
        return self_check()
    try:
        steps = all_steps()
    except ValueError as exc:
        print(f"biweekly_refresh: {exc}", flush=True)
        return 2
    if args.list:
        for step in steps:
            print(_step_plan(step))
        return 0
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    skip = {s.strip() for s in args.skip.split(",") if s.strip()}
    known = {s["id"] for s in steps}
    unknown = sorted((only | skip) - known)
    if unknown:
        print("biweekly_refresh: unknown step id(s): " + ", ".join(unknown), flush=True)
        return 2
    if args.dry_run:
        return dry_run(_select_steps(steps, args.phase, only, skip))
    if args.run:
        return run(steps, args.phase, args.strict, only, skip)
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
