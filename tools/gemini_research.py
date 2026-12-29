#!/usr/bin/env python3
"""Ask Gemini for research ideas or a critique from a local prompt file.

This is a research helper, not an app feature. It never changes production
behavior. The key is read from GEMINI_API_KEY and sent only in the
x-goog-api-key header; it is never written to the output file or logs.

    python tools/gemini_research.py --check
    python tools/gemini_research.py --prompt-file prompt.md --out out.md
"""
from __future__ import annotations

import datetime
import json
import os
import sys
from pathlib import Path

API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_MODELS = ("gemini-3.1-flash-lite", "gemini-flash-lite-latest",
                  "gemini-3.5-flash-lite", "gemini-flash-latest")


def _reply_text(payload: dict) -> str:
    try:
        parts = payload["candidates"][0]["content"]["parts"]
        return "\n".join(str(p.get("text", "")) for p in parts if p.get("text")).strip()
    except Exception:
        return ""


def ask_gemini(prompt: str, api_key: str = "", models=DEFAULT_MODELS,
               session=None, timeout: int = 120, max_tokens: int = 3000) -> dict:
    """Return {ok, text, model, error}. Every failure is returned, never raised."""
    key = str(api_key or "").strip()
    if not key:
        return {"ok": False, "text": "", "model": "", "error": "GEMINI_API_KEY is not configured."}
    if session is None:
        import requests
        session = requests
    errors = []
    for model in tuple(models or DEFAULT_MODELS):
        body = {
            "contents": [{"parts": [{"text": str(prompt)}],
                          "role": "user"}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": int(max_tokens)},
        }
        try:
            res = session.post(
                f"{API_ROOT}/{model}:generateContent",
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json=body, timeout=timeout,
            )
            if getattr(res, "status_code", 0) == 200:
                text = _reply_text(res.json())
                if text:
                    return {"ok": True, "text": text, "model": model, "error": ""}
                errors.append(f"{model}: empty answer")
            else:
                errors.append(f"{model}: HTTP {getattr(res, 'status_code', '?')}")
        except Exception as exc:
            errors.append(f"{model}: {type(exc).__name__}")
    return {"ok": False, "text": "", "model": "",
            "error": "No model answered (" + "; ".join(errors)[:200] + ")."}


class _Resp:
    def __init__(self, code=200, payload=None):
        self.status_code = code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, code=200, payload=None):
        self.posts = []
        self.code = code
        self.payload = payload or {}

    def post(self, url, headers=None, json=None, timeout=None):
        self.posts.append({"url": url, "headers": headers or {}, "json": json or {}})
        return _Resp(self.code, self.payload)


def self_check() -> bool:
    payload = {"candidates": [{"content": {"parts": [{"text": "idea one"}]}}]}
    sess = _FakeSession(payload=payload)
    out = ask_gemini("hello", api_key="test-key", session=sess)
    assert out["ok"] and out["text"] == "idea one" and out["model"] == DEFAULT_MODELS[0]
    assert sess.posts and "x-goog-api-key" in sess.posts[0]["headers"]
    assert "test-key" not in json.dumps(out)
    bad = ask_gemini("hello", api_key="test-key", session=_FakeSession(code=401))
    assert not bad["ok"] and "HTTP 401" in bad["error"]
    no_key = ask_gemini("hello", api_key="", session=_FakeSession(payload=payload))
    assert not no_key["ok"] and "GEMINI_API_KEY" in no_key["error"]
    print("gemini_research: all offline cases pass")
    return True


def main() -> int:
    args = sys.argv[1:]
    if "--check" in args:
        return 0 if self_check() else 1
    prompt_path = out_path = ""
    for flag in ("--prompt-file", "--out"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                print(f"Missing value for {flag}", file=sys.stderr)
                return 2
            if flag == "--prompt-file":
                prompt_path = args[i + 1]
            else:
                out_path = args[i + 1]
    if not prompt_path:
        print(__doc__)
        return 0
    prompt = Path(prompt_path).read_text(encoding="utf-8")
    result = ask_gemini(prompt, os.environ.get("GEMINI_API_KEY", ""))
    if not result["ok"]:
        print(result["error"], file=sys.stderr)
        return 1
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    header = f"> Gemini model: `{result['model']}` · {stamp}\n> This is AI text, not a score, rating or advice.\n\n"
    if out_path:
        p = Path(out_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(header + result["text"].strip() + "\n", encoding="utf-8")
        print(f"Wrote {p} ({len(result['text'])} chars) using {result['model']}")
    else:
        print(header + result["text"].strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
