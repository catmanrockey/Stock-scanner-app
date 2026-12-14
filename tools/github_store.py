#!/usr/bin/env python3
"""Keep the scan history in the GitHub repo, so a reboot cannot lose it.

Streamlit Cloud clears the app's disk when the app restarts. This module copies
each saved scan into the repository through the GitHub contents API, and reads
the files back on the next start.

It needs one secret, a fine-grained token with "Contents: read and write" on
this one repository:

    GITHUB_TOKEN   (required to turn the copy on)
    GITHUB_REPO    owner/name, default catmanrockey/Stock-scanner-app
    GITHUB_BRANCH  branch to write, default main

Without a token nothing here runs, and the app keeps the history on its own
disk as before. No token is ever written to a file or a log.

    python tools/github_store.py --check     # say whether a token is present

The copy costs one read and one commit per run. A scan file whose name is
already in the repo is not written again, so a second save in the same second
cannot make a second commit for the same numbers.
"""
from __future__ import annotations

import base64
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import requests

API = "https://api.github.com"
TIMEOUT = 30
MAX_RESTORE_FILES = 200     # a cold start should not download a year of scans


class GitHubError(RuntimeError):
    """The API said no, and the message carries its own sentence."""


@dataclass(frozen=True)
class Settings:
    """Where the history goes. on is False when the token or the repo is missing."""

    token: str = ""
    repo: str = ""
    branch: str = "main"

    @property
    def on(self) -> bool:
        return bool(self.token.strip()) and "/" in self.repo


def settings_from_env() -> Settings:
    """Read the three names from the environment, which is how a test can set them."""
    return Settings(token=os.environ.get("GITHUB_TOKEN", ""),
                    repo=os.environ.get("GITHUB_REPO", "catmanrockey/Stock-scanner-app"),
                    branch=os.environ.get("GITHUB_BRANCH", "main") or "main")


def _headers(cfg: Settings) -> dict:
    return {"Authorization": f"Bearer {cfg.token}", "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "Stock-Genie-history"}


def _url(cfg: Settings, path: str) -> str:
    return f"{API}/repos/{cfg.repo}/contents/{path.strip('/')}"


def _json(r: requests.Response, what: str):
    """The reply body, or None when the file is not there. Anything else raises."""
    if r.status_code in (200, 201):
        return r.json()
    if r.status_code == 404:
        return None
    raise GitHubError(f"{what}: HTTP {r.status_code} {r.text[:160]}")


def get_file(cfg: Settings, path: str) -> bytes | None:
    """One file from the repo, or None when it is not there."""
    if not cfg.on:
        return None
    r = requests.get(_url(cfg, path), headers=_headers(cfg),
                     params={"ref": cfg.branch}, timeout=TIMEOUT)
    data = _json(r, f"read {path}")
    if not data:
        return None
    content = data.get("content") or ""
    if content:
        return base64.b64decode(content)
    # Files over about 1 MB come back without their body.
    raw = data.get("download_url")
    if not raw:
        return None
    r2 = requests.get(raw, headers={"User-Agent": "Stock-Genie-history"}, timeout=TIMEOUT)
    return r2.content if r2.status_code == 200 else None


def get_sha(cfg: Settings, path: str) -> str | None:
    """The blob sha of a file, which an update must send back. None when new."""
    if not cfg.on:
        return None
    r = requests.get(_url(cfg, path), headers=_headers(cfg),
                     params={"ref": cfg.branch}, timeout=TIMEOUT)
    data = _json(r, f"sha {path}")
    return str(data.get("sha")) if data else None


def put_file(cfg: Settings, path: str, data: bytes, message: str,
             skip_if_exists: bool = False) -> bool:
    """Write one file. Returns True when a commit was made.

    skip_if_exists is for a file whose name carries its own timestamp: the name
    is there only if the same numbers are already saved.
    """
    if not cfg.on:
        return False
    for attempt in range(2):
        sha = get_sha(cfg, path)
        if sha and skip_if_exists:
            return False
        body = {"message": message, "branch": cfg.branch,
                "content": base64.b64encode(data).decode("ascii")}
        if sha:
            body["sha"] = sha
        r = requests.put(_url(cfg, path), headers=_headers(cfg), json=body, timeout=TIMEOUT)
        if r.status_code in (200, 201):
            return True
        # Another run wrote the same file between the read and the write. One
        # retry reads the new sha; a second failure is a real error.
        if r.status_code in (409, 422) and attempt == 0:
            continue
        raise GitHubError(f"write {path}: HTTP {r.status_code} {r.text[:160]}")
    return False


def list_folder(cfg: Settings, folder: str) -> list[dict]:
    """Files in one repo folder: name, path, size. An empty list when it is new."""
    if not cfg.on:
        return []
    r = requests.get(_url(cfg, folder), headers=_headers(cfg),
                     params={"ref": cfg.branch}, timeout=TIMEOUT)
    data = _json(r, f"list {folder}")
    if not isinstance(data, list):
        return []
    return [{"name": d.get("name", ""), "path": d.get("path", ""), "size": int(d.get("size") or 0)}
            for d in data if d.get("type") == "file"]


def push_scan_history(cfg: Settings, log_path: Path, scans_dir: Path,
                      scan_files: list[Path]) -> list[str]:
    """Copy the log, the index and the given scan files into the repo.

    Returns the repo paths written, in order. A missing local file is skipped,
    not invented.
    """
    written: list[str] = []
    if not cfg.on:
        return written
    stamp = log_path.parent.parent.name or "app"
    pairs: list[tuple[Path, str, bool]] = [
        (log_path, "history/scan_log.csv", False),
        (scans_dir / "index.csv", "history/scans/index.csv", False),
    ]
    pairs += [(f, f"history/scans/{f.name}", True) for f in scan_files]
    for local, repo_path, once in pairs:
        try:
            if not local.exists() or not local.is_file():
                continue
            data = local.read_bytes()
        except OSError:
            continue
        if put_file(cfg, repo_path, data, f"Scan history: {local.name} ({stamp})",
                    skip_if_exists=once):
            written.append(repo_path)
    return written


def restore_scan_history(cfg: Settings, log_path: Path, scans_dir: Path,
                         limit: int = MAX_RESTORE_FILES) -> dict:
    """Copy the saved history back onto the app's disk, where it is missing.

    Only a missing file is written, so a live disk is never overwritten.

    Returns {"log": bool, "scans": int, "left": int}: the log came back, how many
    full scans came back, and how many older files were left in the repo.
    """
    out = {"log": False, "scans": 0, "left": 0}
    if not cfg.on:
        return out
    try:
        if not log_path.exists():
            data = get_file(cfg, "history/scan_log.csv")
            if data:
                log_path.parent.mkdir(parents=True, exist_ok=True)
                log_path.write_bytes(data)
                out["log"] = True
        if not (scans_dir / "index.csv").exists():
            index = get_file(cfg, "history/scans/index.csv")
            files = [f for f in list_folder(cfg, "history/scans")
                     if f["name"].endswith(".csv.gz")]
            files.sort(key=lambda f: f["name"])
            out["left"] = max(0, len(files) - limit)
            for entry in files[-limit:]:
                target = scans_dir / entry["name"]
                if target.exists():
                    continue
                data = get_file(cfg, entry["path"])
                if not data:
                    continue
                scans_dir.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                out["scans"] += 1
            if index and not (scans_dir / "index.csv").exists():
                scans_dir.mkdir(parents=True, exist_ok=True)
                (scans_dir / "index.csv").write_bytes(index)
    except GitHubError:
        raise
    return out


def main() -> int:
    cfg = settings_from_env()
    if not cfg.on:
        print("history copy: off (no GITHUB_TOKEN, or GITHUB_REPO is not owner/name)")
        return 0
    print(f"history copy: on, repo {cfg.repo} branch {cfg.branch}")
    try:
        files = list_folder(cfg, "history/scans")
    except GitHubError as exc:
        print(f"history copy: the API said no: {exc}")
        return 1
    print(f"full scans in the repo: {len([f for f in files if f['name'].endswith('.csv.gz')])}")
    print(f"scan log in the repo: {'yes' if get_file(cfg, 'history/scan_log.csv') else 'no'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
