#!/usr/bin/env python3
"""Cases for `goal-reminder`: every prompt carries the rule that a request is a goal, not a list of steps."""

from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "goal-reminder")
results = []


def run(payload: str) -> tuple[int, str]:
    if not os.access(HOOK, os.X_OK):
        return 127, ""
    done = subprocess.run([HOOK], input=payload, capture_output=True, text=True)
    return done.returncode, done.stdout


def check(name: str, got: object, want: object) -> None:
    results.append(got == want)
    print("ok  " if got == want else "FAIL", name)


code, out = run(json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "add login"}))
context = json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""
check("a prompt gets the reminder", code == 0 and "goal" in context, True)
check("it asks to check the outcome, not the edit", "check that the outcome" in context, True)
check("it asks before changing a deliberate limit", "say what blocks and ask" in context, True)
check("another event gets nothing", run(json.dumps({"hook_event_name": "Stop"})), (0, ""))
check("bad input never blocks the prompt", run("not json")[0], 0)
groups = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"].get("UserPromptSubmit", [])
check("wired on every prompt", any(any(h["command"].endswith("/goal-reminder") for h in g["hooks"])
                                   for g in groups), True)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
