#!/usr/bin/env python3
"""Tests for git-grep-untracked-hint."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "git-grep-untracked-hint")

# (name, command, whether the repo holds an untracked file, the event, whether a hint is expected)
CASES = [
    ("plain git grep with an untracked file hints", "git grep -n Foo -- packages/embed", True, "PostToolUse", True),
    ("git -C <dir> grep that found nothing hints", "git -C /x grep -l Foo -- tests", True, "PostToolUseFailure", True),
    ("git grep --untracked stays silent", "git grep --untracked -l Foo -- tests", True, "PostToolUse", False),
    ("git grep --cached stays silent", "git grep --cached Foo", True, "PostToolUse", False),
    ("no untracked file stays silent", "git grep -n Foo", False, "PostToolUse", False),
    ("a command with no git grep stays silent", "grep -rn Foo src", True, "PostToolUse", False),
    ("git log --grep is not git grep", "git log --grep Foo", True, "PostToolUse", False),
]


def run(raw: str, root: str) -> tuple:
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root})
    return proc.stdout.strip(), proc.returncode, proc.stderr.strip()


def repo(has_untracked: bool) -> str:
    root = tempfile.mkdtemp()
    subprocess.run(["git", "init", "-q", root], check=True)
    if has_untracked:
        with open(os.path.join(root, "new.test.ts"), "w", encoding="utf-8") as handle:
            handle.write("Foo\n")
    return root


def main() -> int:
    failures = 0
    repos = {True: repo(True), False: repo(False)}
    for name, command, has_untracked, event, wants_hint in CASES:
        payload = {"session_id": "s", "hook_event_name": event, "tool_name": "Bash", "tool_input": {"command": command}}
        out, code, err = run(json.dumps(payload), repos[has_untracked])
        output = json.loads(out)["hookSpecificOutput"] if out else {}
        context = output.get("additionalContext", "")
        ok = code == 0 and (("--untracked" in context and "1 file" in context
                             and output.get("hookEventName") == event) if wants_hint else not out)
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:200]!r} | stderr: {err}"))
    for name, raw in (("broken json", "not json"), ("payload that is not an object", "7"),
                      ("a Read payload", json.dumps({"tool_name": "Read", "tool_input": {"file_path": "/a"}}))):
        out, code, err = run(raw, repos[True])
        ok = code == 0 and not out
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: stays silent" + ("" if ok else f" | got: {out[:120]!r}"))

    total = len(CASES) + 3
    if len(CASES) < 7:  # an emptied or truncated case list must not read as green
        print(f"FAIL only {len(CASES)} table cases, expected at least 7")
        failures += 1
    print(f"{total - failures}/{total} passed" if failures else f"{total}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
