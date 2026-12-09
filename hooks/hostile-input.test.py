#!/usr/bin/env python3
"""
Every hook under hostile input: it must finish fast, exit 0 (or 2 for a deny), and a guard must still deny.
A guard that crashes or times out lets the call through, so a crash on odd input is a way past it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOOKS = sorted(name for name in os.listdir(HERE) if os.path.isfile(os.path.join(HERE, name))
               and os.access(os.path.join(HERE, name), os.X_OK) and "." not in name)
LIMIT = 15.0  # seconds. A 5 MB command takes ~1.5 s here and ~5.5 s on a shared CI runner; Claude Code kills a hook at 60 s, and the quadratic bug this guards against took 160 s
failures = 0


def run(hook: str, raw: bytes, root: str, env: dict | None = None) -> tuple:
    started = time.monotonic()
    try:
        done = subprocess.run([sys.executable, "-B", os.path.join(HERE, hook)], input=raw, capture_output=True,
                              env={**os.environ, "CLAUDE_PROJECT_DIR": root, **(env or {})}, cwd=root, timeout=40)
    except subprocess.TimeoutExpired:
        return -1, "", "timed out", time.monotonic() - started
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace"), \
        time.monotonic() - started


def check(name: str, ok: bool, detail: str = "") -> None:
    global failures
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | {detail[:200]}"))


def payload(command: str, root: str, transcript: str) -> bytes:
    return json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": root,
                       "transcript_path": transcript, "hook_event_name": "PreToolUse"},
                      ensure_ascii=False).encode("utf-8")


with tempfile.TemporaryDirectory() as folder:
    root = os.path.realpath(folder)
    subprocess.run(["git", "init", "-q", root], check=True)
    transcript = os.path.join(root, "t.jsonl")
    with open(transcript, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"type": "user", "message": {"content": "sửa lỗi Á"}}, ensure_ascii=False) + "\n")
    os.makedirs(os.path.join(root, ".claude"))
    with open(os.path.join(root, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
        json.dump({"language": "vi"}, handle)

    nested = ("[" * 100_000 + "]" * 100_000).encode()
    for hook in HOOKS:
        for name, raw in (("deeply nested JSON", nested), ("invalid UTF-8", b'{"tool_input": "\xff\xfe"}'),
                          ("5 MB command", payload("echo " + "a" * 5_000_000, root, transcript)),
                          ("5 MB of separators", payload(";" * 5_000_000, root, transcript)),
                          ("5 MB of open quotes", payload("'\"" * 2_500_000, root, transcript))):
            code, out, err, took = run(hook, raw, root)
            check(f"{hook}: {name}", code in (0, 2) and took < LIMIT and "Traceback" not in err,
                  f"exit {code}, {took:.1f}s, {err[-200:]}")

    # On a non-UTF-8 locale (Windows: cp1252) stdin used to decode wrong and every guard let the call through.
    legacy = {"PYTHONIOENCODING": "cp1252", "LANG": "C", "LC_ALL": "C", "PYTHONUTF8": "0"}
    for hook, command in (("approval-guard", "echo 'Á' > src/a.py"),
                          ("git-commit-gate", "git commit -m 'sửa Á'"),
                          ("git-discard-guard", "git reset --hard  # Á")):
        code, out, err, took = run(hook, payload(command, root, transcript), root, legacy)
        check(f"{hook}: denies on a cp1252 locale", '"deny"' in out and "Traceback" not in err,
              f"exit {code}, out {out[:120]!r}, err {err[-200:]!r}")

    # The guards stay fast on the inputs that broke them.
    for hook, command in (("approval-guard", "echo " + "a" * 1_000_000 + " > src/a.py"),
                          ("git-commit-gate", "echo " + "a" * 1_000_000 + "; git commit -m x"),
                          ("git-discard-guard", "echo " + "a" * 1_000_000 + "; git reset --hard")):
        code, out, err, took = run(hook, payload(command, root, transcript), root)
        check(f"{hook}: a 1 MB word, then the write: denied in under {LIMIT:.0f} s",
              '"deny"' in out and took < LIMIT, f"{took:.1f}s, out {out[:80]!r}")

total = len(HOOKS) * 5 + 6
if len(HOOKS) < 15:  # a moved hooks folder must not read as green
    print(f"FAIL only {len(HOOKS)} hooks found")
    failures += 1
print(f"{total - failures}/{total} passed")
sys.exit(1 if failures else 0)
