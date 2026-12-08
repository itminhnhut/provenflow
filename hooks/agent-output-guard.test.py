#!/usr/bin/env python3
"""Tests for agent-output-guard."""

from __future__ import annotations

import json
import os
import subprocess

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent-output-guard")
TASKS = "/private/tmp/claude-502/-Users-x/724338af/tasks"

CASES = [  # (name, tool, input key, value, must deny)
    ("the 2026-12-03 slip: tail of an agent file", "Bash", "command", f"tail -40 {TASKS}/a5176526f161aee8f.output", True),
    ("cat piped to tail", "Bash", "command", f"cat {TASKS}/a211b9ecbc98c14b6.output | tail -5", True),
    ("tail -c on an agent file", "Bash", "command", f"tail -c 4000 {TASKS}/a6996b1ac289236c7.output", True),
    ("Read of an agent file", "Read", "file_path", f"{TASKS}/ab9da9e19e973f622.output", True),
    ("a background Bash task file passes", "Bash", "command", f"tail -5 {TASKS}/b5ebyc2ua.output", False),
    ("Read of a background Bash task file passes", "Read", "file_path", f"{TASKS}/bl39tdqfo.output", False),
    ("an ordinary log passes", "Bash", "command", "tail -3 /tmp/gomstate/final4-suite.log", False),
    ("ls of the tasks folder passes", "Bash", "command", f"ls {TASKS}/", False),
    ("a short hex id is not an agent", "Read", "file_path", f"{TASKS}/a5176526.output", False),
]


def run(raw: str) -> tuple:
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True)
    return proc.stdout.strip(), proc.returncode


def main() -> int:
    failures = 0
    for name, tool, key, value, denies in CASES:
        out, code = run(json.dumps({"tool_name": tool, "tool_input": {key: value}}))
        ok = code == 0 and ('"deny"' in out) == denies
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:160]!r} (exit {code})"))
    for name, raw in (("broken json", "not json"), ("no input", json.dumps({"tool_input": {}}))):
        out, code = run(raw)
        ok = code == 0 and not out
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: never denies")
    total = len(CASES) + 2
    if len(CASES) < 9:  # an emptied or truncated case list must not read as green
        print(f"FAIL only {len(CASES)} table cases, expected at least 9")
        failures += 1
    print(f"{total - failures}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
