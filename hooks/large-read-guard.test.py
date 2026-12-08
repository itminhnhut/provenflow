#!/usr/bin/env python3
"""Tests for large-read-guard."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "large-read-guard")
LIMIT = 256 * 1024

# (name, file name, size in bytes or None for no file, extra Read input, must deny)
CASES = [
    ("a whole read of a large log denies", "run.log", LIMIT + 1, {}, True),
    ("allow_large does not lift it", "transcript.jsonl", 2 * LIMIT, {"allow_large": True}, True),
    ("a read from an offset passes", "run.log", 2 * LIMIT, {"offset": 4000}, False),
    ("a read with a limit passes", "run.log", 2 * LIMIT, {"limit": 200}, False),
    ("a file of exactly 256 KB passes", "run.log", LIMIT, {}, False),
    ("a small file passes", "note.md", 2_000, {}, False),
    ("a large image passes", "shot.png", 2 * LIMIT, {}, False),
    ("a large PDF passes", "spec.pdf", 2 * LIMIT, {"pages": "1-3"}, False),
    ("a missing file passes", "gone.md", None, {}, False),
]


def run(raw: str) -> tuple:
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True)
    return proc.stdout.strip(), proc.returncode, proc.stderr.strip()


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory() as root:
        for name, file_name, size, extra, denies in CASES:
            path = os.path.join(root, file_name)
            if size is not None:
                with open(path, "wb") as handle:
                    handle.write(b"x" * size)
            out, code, err = run(json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Read",
                                             "tool_input": {"file_path": path, **extra}}))
            denied = '"deny"' in out
            ok = denied == denies and code == (2 if denies else 0) and (not denies or "offset" in err)
            failures += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:200]!r} exit {code}"))
    for name, raw in (("broken json", "not json"), ("payload that is not an object", "7"),
                      ("a path that is not a string", json.dumps({"tool_name": "Read", "tool_input": {"file_path": 3}}))):
        out, code, err = run(raw)
        ok = code == 0 and not out
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: never denies" + ("" if ok else f" | got: {out[:120]!r}"))

    total = len(CASES) + 3
    if len(CASES) < 9:  # an emptied or truncated case list must not read as green
        print(f"FAIL only {len(CASES)} table cases, expected at least 9")
        failures += 1
    print(f"{total - failures}/{total} passed" if failures else f"{total}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
