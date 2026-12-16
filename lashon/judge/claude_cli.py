# SPDX-License-Identifier: MIT
"""One question to a Claude model through the `claude` program, on the subscription the person is signed in to.

The request carries our system text and our message, no tools, no settings, no project notes. The program itself adds the
folder's name and the account's address; so the call is made from an empty folder with a neutral name. Keys in the
environment are taken away first: a key would move the cost from the subscription to a paid account without a word.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile

OPTIONS = ("--safe-mode", "--tools", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--output-format", "json")


class Stopped(RuntimeError):
    """The service refused or failed (a limit, a network fault). The run stops and can go on later."""


class OtherModel(RuntimeError):
    """The answer came from a model other than the one asked for."""


def environment(env=None) -> dict:
    env = dict(os.environ if env is None else env)
    return {k: v for k, v in env.items() if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_", "AWS_", "GOOGLE_", "VERTEX")) and k not in ("CLAUDECODE", "CLAUDE_EFFORT", "CLAUDE_PID")}


def read(raw: str, model: str) -> dict:
    """The program's report -> {"text", "in", "out"}."""
    try:
        d = json.loads(raw)
    except ValueError:
        raise Stopped("no report from the program") from None
    if d.get("is_error") or d.get("subtype") != "success":
        raise Stopped(str(d.get("result") or d.get("subtype"))[:200])
    used = {m for m, u in (d.get("modelUsage") or {}).items() if u.get("outputTokens")}
    if used != {model}:
        raise OtherModel(f"asked {model}, answered by {sorted(used)}")
    u = d.get("usage") or {}
    return {"text": d["result"], "in": sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")), "out": u.get("output_tokens") or 0}


def ask(system: str, message: str, *, model: str, effort: str, program: str = "claude", timeout: int = 300) -> dict:
    with tempfile.TemporaryDirectory(prefix="q-") as folder:
        try:
            done = subprocess.run([program, "-p", "--model", model, "--effort", effort, *OPTIONS, "--system-prompt", system], input=message, text=True,
                                  capture_output=True, cwd=folder, env=environment(), timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Stopped("no answer in time") from None
    return read(done.stdout, model)


def version(program: str = "claude") -> str:
    return subprocess.run([program, "--version"], text=True, capture_output=True, check=True).stdout.strip()
