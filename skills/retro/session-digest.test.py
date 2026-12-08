#!/usr/bin/env python3
"""Cases for `session-digest`. Run: python3 skills/retro/session-digest.test.py (exit 1 on a mismatch).

Runs the script through its shebang, with CLAUDE_CONFIG_DIR pointing at a temp folder of fixture transcripts.
The `retro` skill reads only what this script prints, so a signal it drops is a stumble the retro never sees, and a
secret it lets through lands in the chat."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session-digest")
SESSION = "11111111-2222-4333-8444-555555555555"
OTHER_ID = "99999999-8888-4777-8666-555555555555"


def assistant(tool_id="t1"):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": tool_id, "name": "Bash", "input": {"command": "ls"}}]}}


def result(text, is_error=None, tool_id="t1"):
    item = {"type": "tool_result", "tool_use_id": tool_id, "content": text}
    if is_error is not None:
        item["is_error"] = is_error
    return {"type": "user", "message": {"content": [item]}}


def prompt(text, **extra):
    return {"type": "user", "message": {"content": text}, **extra}


def block(text, event="Stop"):
    return {"type": "attachment", "attachment": {"type": "hook_blocking_error", "hookName": event,
            "hookEvent": event, "blockingError": {"blockingError": text}}}


def base():
    return [assistant(), result("ok", False), {"type": "attachment", "attachment": {"type": "hook_success"}}]


def run(entries, args=(SESSION,), raw_tail="", second_project=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "repo")
        os.makedirs(root)
        for project in ["-a"] + (["-b"] if second_project else []):
            folder = os.path.join(tmp, "projects", project)
            os.makedirs(folder)
            body = "".join(json.dumps(entry) + "\n" for entry in entries) + raw_tail
            open(os.path.join(folder, SESSION + ".jsonl"), "w", encoding="utf-8").write(body)
        env = {**os.environ, "CLAUDE_CONFIG_DIR": tmp, "CLAUDE_PROJECT_DIR": root}
        if not os.access(SCRIPT, os.X_OK):
            return subprocess.CompletedProcess([SCRIPT], 127, "", "missing")
        return subprocess.run([SCRIPT, *args], capture_output=True, text=True, env=env)


def lines_with(proc, word):
    return [line for line in proc.stdout.splitlines() if word in line]


# (name, run(), check(proc) -> bool)
CASES = [
    ("a tool error is listed with its transcript line",
     lambda: run(base() + [assistant("t2"), result("Exit code 1\nno such file", True, "t2")]),
     lambda p: p.returncode == 0 and any("tool-error" in l and "L5" in l and "no such file" in l
                                          for l in p.stdout.splitlines())),
    ("a hook block is listed with its message",
     lambda: run(base() + [block("report-guard: missing Checked")]),
     lambda p: any("hook-block Stop" in l and "missing Checked" in l and "L4" in l for l in p.stdout.splitlines())),
    ("a PreToolUse deny (an error tool result 'PreToolUse:<Tool> hook error:') is a hook block",
     lambda: run(base() + [assistant("t2"), result("PreToolUse:Write hook error: Source files may not change yet",
                                                    True, "t2")]),
     lambda p: any("hook-block PreToolUse:Write" in l and "Source files may not change yet" in l
                   and "hook error" not in l for l in p.stdout.splitlines()) and "tool-error" not in p.stdout),
    ("a non-blocking hook error is listed as a crash",
     lambda: run(base() + [{"type": "attachment", "attachment": {"type": "hook_non_blocking_error",
                 "hookName": "PostToolUse", "stderr": "Traceback: KeyError 'x'"}}]),
     lambda p: any("hook-crash" in l and "KeyError" in l for l in p.stdout.splitlines())),
    ("a compaction is listed",
     lambda: run(base() + [{"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted"}]),
     lambda p: any("compact" in l and "L4" in l for l in p.stdout.splitlines())),
    ("a real user prompt is listed",
     lambda: run(base() + [prompt("can you do all of it"), prompt([{"type": "text", "text": "duyệt"}])]),
     lambda p: len(lines_with(p, "user")) == 2 and "can you do all of it" in p.stdout and "duyệt" in p.stdout),
    ("meta and compact-summary entries are not prompts",
     lambda: run(base() + [prompt("Stop hook feedback: x", isMeta=True), prompt("summary", isCompactSummary=True)]),
     lambda p: p.returncode == 0 and "Stop hook feedback" not in p.stdout and "summary" not in p.stdout),
    ("task notifications and local command output are not prompts",
     lambda: run(base() + [prompt("<task-notification> <task-id>b1</task-id> done"),
                           prompt("<local-command-stdout>Set model</local-command-stdout>"),
                           prompt("<command-name>/model</command-name>")]),
     lambda p: p.returncode == 0 and "task-notification" not in p.stdout and "Set model" not in p.stdout
     and len(lines_with(p, "user")) == 1),
    ("ordinary results and assistant text are not listed",
     lambda: run(base() + [{"type": "assistant", "message": {"content": [{"type": "text", "text": "chatter"}]}}]),
     lambda p: p.returncode == 0 and p.stdout.strip() == ""),
    ("the same error twice is printed once with both lines",
     lambda: run(base() + [block("approval-guard: not approved"), block("approval-guard: not approved")]),
     lambda p: len(lines_with(p, "approval-guard")) == 1 and "L4" in p.stdout and "L5" in p.stdout
     and "2x" in p.stdout),
    ("a uuid and a wss address come out masked",
     lambda: run(base() + [result(f"failed {OTHER_ID} at wss://signal.example.com/ws?x=1", True)]),
     lambda p: "tool-error" in p.stdout and OTHER_ID not in p.stdout and "signal.example.com" not in p.stdout),
    ("a long message is cut to 160 characters",
     lambda: run(base() + [block("x" * 400)]),
     lambda p: any(l.endswith("x" * 160) and "x" * 161 not in l for l in p.stdout.splitlines())),
    ("a tool_use whose result shape changed exits 2",
     lambda: run([assistant(), {"type": "user", "message": {"content": [
         {"type": "tool_output", "tool_use_id": "t1", "content": "x"}]}}]),
     lambda p: p.returncode == 2 and "is_error" in p.stderr),
    ("tool results without any is_error key exit 2",
     lambda: run([assistant(), result("ok"), result("also ok")]),
     lambda p: p.returncode == 2 and "is_error" in p.stderr),
    ("attachments without a type exit 2",
     lambda: run([assistant(), result("ok", False), {"type": "attachment", "attachment": {"kind": "x"}}]),
     lambda p: p.returncode == 2 and "attachment" in p.stderr),
    ("a transcript with no assistant entry exits 2",
     lambda: run([prompt("hello")]),
     lambda p: p.returncode == 2 and "assistant" in p.stderr),
    ("a broken json line is counted on stderr",
     lambda: run(base(), raw_tail="{not json\n"),
     lambda p: p.returncode == 0 and "bad-lines 1 (L4)" in p.stderr),
    ("a session id that is not a uuid exits 1",
     lambda: run(base(), args=("../../etc/passwd",)),
     lambda p: p.returncode == 1 and p.stdout == ""),
    ("a session that cannot be found exits 1",
     lambda: run(base(), args=(OTHER_ID,)),
     lambda p: p.returncode == 1 and "not found" in p.stderr),
    ("the same session id in two projects exits 1",
     lambda: run(base(), second_project=True),
     lambda p: p.returncode == 1 and "2 transcripts" in p.stderr),
    ("no argument exits 1",
     lambda: run(base(), args=()),
     lambda p: p.returncode == 1),
]


def main() -> int:
    failures = 0
    for name, act, check in CASES:
        proc = act()
        passed = check(proc)
        failures += 0 if passed else 1
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        if not passed:
            print(f"     exit={proc.returncode} stdout={proc.stdout[:300]!r} stderr={proc.stderr[:300]!r}")
    print(f"{len(CASES) - failures}/{len(CASES)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
