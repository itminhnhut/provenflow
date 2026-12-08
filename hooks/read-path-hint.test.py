#!/usr/bin/env python3
"""Tests for read-path-hint, in a throwaway git project."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "read-path-hint")
REPO = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-readpath."))
# A tracked file, and the same name under a directory that does not exist (the remembered-wrong-path slip).
TRACKED = "src/session/ringing/PendingCall.ts"
WRONG = "src/session/calls/PendingCall.ts"
os.makedirs(os.path.join(REPO, os.path.dirname(TRACKED)))
open(os.path.join(REPO, TRACKED), "w", encoding="utf-8").close()
for args in (["init", "-q"], ["add", TRACKED]):
    subprocess.run(["git", "-C", REPO, *args], check=True, capture_output=True)


def run(raw: str) -> tuple:
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": REPO})
    return proc.stdout.strip(), proc.returncode, proc.stderr.strip()


def read(path: object) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": REPO,
                       "tool_input": {"file_path": path}})


def main() -> int:
    failures = 0
    checks = []
    out, code, err = run(read(os.path.join(REPO, WRONG)))
    checks.append(("a missing path whose basename is tracked denies and names the real path",
                   '"deny"' in out and TRACKED in out and code in (0, 2)))
    out, code, err = run(read(os.path.join(REPO, "nowhere/ZzNoSuchFile.qq")))
    checks.append(("a missing path with no tracked name denies and says so",
                   '"deny"' in out and "ZzNoSuchFile.qq" in out))
    out, code, err = run(read(os.path.join(REPO, TRACKED)))
    checks.append(("an existing path passes silently", code == 0 and not out))
    with tempfile.TemporaryDirectory() as outside:
        out, code, err = run(read(os.path.join(outside, "gone.md")))
        checks.append(("a missing path outside the project passes silently", code == 0 and not out))
    for name, raw in (("broken json", "not json"), ("payload that is not an object", "7"),
                      ("a path that is not a string", read(3)), ("no file_path at all", json.dumps({"tool_input": {}}))):
        out, code, err = run(raw)
        checks.append((f"{name}: never denies", code == 0 and not out))

    for name, ok in checks:
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    print(f"{len(checks) - failures}/{len(checks)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
