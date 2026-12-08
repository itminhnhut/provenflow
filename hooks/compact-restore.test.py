#!/usr/bin/env python3
"""
Cases for `compact-restore`: after a compaction, the session is told again which plan is in flight, its steps not
done yet, and whether approval is open, read from the plan file and the user's messages, not from the summary.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "compact-restore")
root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-restore."))
results = []


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
    with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
        handle.write(text)


def run(source: str, *said: str) -> str:
    transcript = os.path.join(root, "t.jsonl")
    with open(transcript, "w", encoding="utf-8") as handle:
        for text in said:
            handle.write(json.dumps({"type": "user", "message": {"content": text}}) + "\n")
    payload = {"hook_event_name": "SessionStart", "source": source, "cwd": root, "transcript_path": transcript}
    if not os.access(HOOK, os.X_OK):
        return ""
    done = subprocess.run([HOOK], input=json.dumps(payload), capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root})
    if done.returncode != 0 or not done.stdout.strip():
        return ""
    return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"]


def check(name: str, got: object, want: object) -> None:
    results.append(got == want)
    print("ok  " if got == want else "FAIL", name)


check("no plans: says nothing", run("compact", "add login"), "")
write("docs/plans/README.md", "# Plans\n")
write("docs/plans/2026-12-01-old.md", "---\nstatus: done\n---\n\n## Steps\n\n- [ ] 1. never mind\n")
write("docs/plans/2026-12-08-login.md",
      "---\nstatus: approved\n---\n\n# Login\n\n## Steps\n\n- [x] 1. form\n- [ ] 2. session cookie\n"
      "- [ ] 3. logout\n\n## Tests\n\n- [ ] not a step\n")

said = run("compact", "add login", "duyệt")
check("names the open plan", "docs/plans/2026-12-08-login.md" in said, True)
check("skips done plans and the index", "old.md" not in said and "README" not in said, True)
check("lists the steps not done", "2. session cookie" in said and "3. logout" in said, True)
check("leaves out done steps and other sections", "1. form" not in said and "not a step" not in said, True)
check("says approval is open", "approval is open" in said.lower(), True)
check("says to read the plan first", "Read" in said, True)
check("approval closed by a commit", "approval is not open" in run("compact", "duyệt", "commit").lower(), True)
check("startup says nothing", run("startup", "duyệt"), "")
check("clear says nothing (a new task)", run("clear", "duyệt"), "")

groups = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"]["SessionStart"]
check("wired at session start", any(any(h["command"].endswith("/compact-restore") for h in g["hooks"])
                                    for g in groups), True)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
