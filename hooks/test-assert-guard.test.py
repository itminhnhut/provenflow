#!/usr/bin/env python3
"""
Cases for `test-assert-guard`: an assertion a committed test holds is not dropped or changed, and no test is turned
off, unless the user approved a plan that names the test file under `## Old behaviour changed`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "test-assert-guard")
root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-assert."))
results = []
TS = "import { add } from '../src/add'\n\ntest('adds', () => {\n  expect(add(1, 2)).toBe(3)\n})\n"
PY = "from add import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"


def git(*args: str) -> None:
    subprocess.run(["git", "-C", root, *args], check=True, capture_output=True)


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
    with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
        handle.write(text)


def run(tool: str, tool_input: dict, *said: str) -> tuple[bool, str]:
    transcript = os.path.join(root, "t.jsonl")
    with open(transcript, "w", encoding="utf-8") as handle:
        for text in said or ("fix the adder",):
            handle.write(json.dumps({"type": "user", "message": {"content": text}}) + "\n")
    payload = {"tool_name": tool, "tool_input": tool_input, "cwd": root, "transcript_path": transcript}
    if not os.access(HOOK, os.X_OK):
        return False, ""
    done = subprocess.run([HOOK], input=json.dumps(payload), capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root})
    reason = ""
    if done.stdout.strip():
        reason = json.loads(done.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
    return done.returncode == 2 and bool(reason), reason


def edit(path: str, old: str, new: str, *said: str) -> tuple[bool, str]:
    return run("Edit", {"file_path": os.path.join(root, path), "old_string": old, "new_string": new}, *said)


def check(name: str, got: object, want: object) -> None:
    results.append(got == want)
    print("ok  " if got == want else "FAIL", name)


subprocess.run(["git", "init", "-q", root], check=True)
write("tests/add.test.ts", TS)
write("tests/test_add.py", PY)
git("add", "-A")
git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "tests")

check("dropping an assertion is blocked", edit("tests/add.test.ts", "  expect(add(1, 2)).toBe(3)\n", "")[0], True)
check("changing the expected value is blocked",
      edit("tests/add.test.ts", "toBe(3)", "toBe(4)")[0], True)
check("adding an assertion passes",
      edit("tests/add.test.ts", "toBe(3)\n", "toBe(3)\n  expect(add(2, 2)).toBe(4)\n")[0], False)
check("turning a test off is blocked", edit("tests/add.test.ts", "test('adds'", "test.skip('adds'")[0], True)
check("a python assert counts", edit("tests/test_add.py", "== 3", "== 4")[0], True)
check("a new test file passes", run("Write", {"file_path": os.path.join(root, "tests/new.test.ts"),
                                              "content": "test('x', () => {})\n"})[0], False)
check("a source file passes", edit("src/add.ts", "a", "b")[0], False)

blocked, reason = edit("tests/add.test.ts", "toBe(3)", "toBe(4)")
check("the reason quotes the line and says how to get past", "toBe(3)" in reason and "Old behaviour changed"
      in reason, True)

write("docs/plans/2026-12-08-new-adder.md",
      "---\nstatus: approved\n---\n\n## Old behaviour changed\n\n| Test | Was | Now | Why |\n|---|---|---|---|\n"
      "| `tests/add.test.ts` | 3 | 4 | user asked |\n")
check("named in the plan and approved: passes",
      edit("tests/add.test.ts", "toBe(3)", "toBe(4)", "make add round up", "duyệt")[0], False)
check("`approve` approves too", edit("tests/add.test.ts", "toBe(3)", "toBe(4)", "x", "approve")[0], False)
check("named in the plan, not approved: blocked", edit("tests/add.test.ts", "toBe(3)", "toBe(4)")[0], True)
check("approved, but the plan names another file: blocked",
      edit("tests/test_add.py", "== 3", "== 4", "x", "duyệt")[0], True)
write("docs/plans/2026-12-08-new-adder.md", open(os.path.join(root, "docs/plans/2026-12-08-new-adder.md"))
      .read().replace("status: approved", "status: done"))
check("a done plan no longer allows it", edit("tests/add.test.ts", "toBe(3)", "toBe(4)", "x", "duyệt")[0], True)

check("sed -i on a test file is blocked",
      run("Bash", {"command": "sed -i '' 's/3/4/' tests/add.test.ts"})[0], True)
check("a redirect into a test file is blocked", run("Bash", {"command": "echo x > tests/add.test.ts"})[0], True)
check("reading a test file passes", run("Bash", {"command": "cat tests/add.test.ts | head"})[0], False)
# Audit 2026-12-09: each of these silenced an assertion.
check("commenting an assertion out with /* */ is blocked",
      edit("tests/add.test.ts", "  expect(add(1, 2)).toBe(3)\n", "  /*\n  expect(add(1, 2)).toBe(3)\n  */\n")[0], True)
check("commenting an assertion out with // is blocked",
      edit("tests/add.test.ts", "  expect(", "  // expect(")[0], True)
check("commenting a python assert out is blocked", edit("tests/test_add.py", "    assert", "    # assert")[0], True)
for name, command in (("cp over a test file", "cp /tmp/empty.ts tests/add.test.ts"),
                      ("mv over a test file", "mv /tmp/empty.ts tests/add.test.ts"),
                      ("rm of a test file", "rm tests/add.test.ts"),
                      ("git checkout of an old test file", "git checkout HEAD~3 -- tests/add.test.ts"),
                      ("a cd then a redirect", "cd tests && echo x > add.test.ts"),
                      ("a subshell redirect", "(echo x > tests/add.test.ts)")):
    check(name + " is blocked", run("Bash", {"command": command})[0], True)
NOTEBOOK = {"cells": [{"id": "c1", "cell_type": "code", "source": ["assert add(1, 2) == 3\n"], "metadata": {},
                       "outputs": [], "execution_count": None}], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}
write("tests/add_test.ipynb", json.dumps(NOTEBOOK))
git("add", "-A")
git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "notebook")
check("NotebookEdit dropping an assertion is blocked",
      run("NotebookEdit", {"notebook_path": os.path.join(root, "tests/add_test.ipynb"), "cell_id": "c1",
                           "new_source": "pass\n", "edit_mode": "replace"})[0], True)
check("NotebookEdit adding a cell passes",
      run("NotebookEdit", {"notebook_path": os.path.join(root, "tests/add_test.ipynb"), "cell_id": "c1",
                           "new_source": "assert add(2, 2) == 4\n", "edit_mode": "insert"})[0], False)

check("English by default", "test" in reason and "Đổi" not in reason, True)
os.makedirs(os.path.join(root, ".claude"), exist_ok=True)
with open(os.path.join(root, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
    json.dump({"language": "vi"}, handle)
check("Vietnamese when the project says so", "Đổi" in edit("tests/add.test.ts", "toBe(3)", "toBe(4)")[1], True)

groups = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"]["PreToolUse"]
wired = {tool for group in groups for tool in group.get("matcher", "").split("|")
         if any(h["command"].endswith("/test-assert-guard") for h in group["hooks"])}
check("wired for Edit, Write, NotebookEdit and Bash", {"Edit", "Write", "NotebookEdit", "Bash"} <= wired, True)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
