#!/usr/bin/env python3
"""
Cases for the language option: every message a user may see (a deny or block reason, a `systemMessage`, the mask in
a shown message) is English by default and Vietnamese with `"language": "vi"` in `.claude/provenflow.json`. Text
only the model reads (`additionalContext`) is English in both. `report-guard` takes either pair of headings.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VIETNAMESE = re.compile(r"[À-ɏḀ-ỿ]")
results = []


def project(language: str | None) -> str:
    root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-lang."))
    subprocess.run(["git", "init", "-q", root], check=True)
    os.makedirs(os.path.join(root, ".claude"))
    with open(os.path.join(root, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
        json.dump({"language": language} if language else {}, handle)
    with open(os.path.join(root, "big.log"), "w", encoding="utf-8") as handle:
        handle.write("x" * 300_000)
    with open(os.path.join(root, "loose.txt"), "w", encoding="utf-8") as handle:
        handle.write("untracked\n")
    os.makedirs(os.path.join(root, "tests"))
    with open(os.path.join(root, "tests", "add.test.js"), "w", encoding="utf-8") as handle:
        handle.write("expect(add(1, 2)).toBe(3)\n")
    subprocess.run(["git", "-C", root, "add", "tests"], check=True)
    subprocess.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "commit", "-qm", "test"], check=True)
    os.makedirs(os.path.join(root, "docs", "plans"))
    with open(os.path.join(root, "docs", "plans", "2026-01-01-login.md"), "w", encoding="utf-8") as handle:
        handle.write("---\nstatus: draft\n---\n\n# Login\n\n## Steps\n\n- [ ] 1. form\n")
    with open(os.path.join(root, "t.jsonl"), "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"type": "user", "message": {"content": "add login"}}) + "\n")
    return root


def shown(hook: str, root: str, payload: dict) -> str:
    """The text the hook prints for a person or the model to read, or "" when it prints nothing."""
    payload = {"cwd": root, "transcript_path": os.path.join(root, "t.jsonl"), **payload}
    done = subprocess.run([os.path.join(HERE, hook)], input=json.dumps(payload), capture_output=True, text=True,
                          env={**os.environ, "CLAUDE_PROJECT_DIR": root, "SHELL": "/bin/zsh"}, cwd=root)
    if not done.stdout.strip():
        return ""
    out = json.loads(done.stdout.splitlines()[0])
    specific = out.get("hookSpecificOutput") or {}
    return str(out.get("reason") or out.get("systemMessage") or specific.get("permissionDecisionReason")
               or specific.get("displayContent") or specific.get("additionalContext") or "")


def is_vietnamese(text: str) -> bool:
    return bool(VIETNAMESE.search(text))


def check(name: str, got: object, want: object) -> None:
    results.append(got == want)
    print("ok  " if got == want else "FAIL", name, "" if got == want else f"(got {got!r})")


def bash(command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}


def read(path: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": path}}


def stop(message: str) -> dict:
    return {"hook_event_name": "Stop", "last_assistant_message": message}


SHOWN_TO_USER = [
    ("approval-guard", lambda r: {"hook_event_name": "PreToolUse", "tool_name": "Edit",
                                  "tool_input": {"file_path": os.path.join(r, "src", "a.ts")}}),
    ("git-commit-gate", lambda r: bash("git commit -m x")),
    ("git-discard-guard", lambda r: bash("git reset --hard")),
    ("zsh-eq-guard", lambda r: bash("python3 - <<'EOF'\nprint(1)\nEOF")),
    ("large-read-guard", lambda r: read(os.path.join(r, "big.log"))),
    ("agent-output-guard", lambda r: read("/tmp/x/tasks/a0123456789abcdef.output")),
    ("read-path-hint", lambda r: read(os.path.join(r, "missing.ts"))),
    ("report-guard", lambda r: stop("Done.\nType `commit` to commit.")),
    ("leak-guard", lambda r: stop("The adapter is at wss://edge.internal.test/ws")),
    ("leak-guard", lambda r: {"hook_event_name": "MessageDisplay", "delta": "at wss://edge.internal.test/ws"}),
    ("setup-check", lambda r: {"hook_event_name": "SessionStart", "source": "startup"}),
    ("test-assert-guard", lambda r: bash("sed -i '' s/3/4/ tests/add.test.js")),
    ("test-assert-guard", lambda r: {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {
        "file_path": os.path.join(r, "tests", "add.test.js"), "old_string": "expect(add(1, 2)).toBe(3)\n",
        "new_string": ""}}),
]
MODEL_ONLY = [
    ("git-grep-untracked-hint", lambda r: {**bash("git grep login"), "hook_event_name": "PostToolUse"}),
    ("leak-guard", lambda r: {"hook_event_name": "PostToolBatch",
                              "tool_calls": [{"tool_response": "wss://edge.internal.test/ws"}]}),
]

english, vietnamese = project(None), project("vi")
for hook, payload in SHOWN_TO_USER:
    said_en, said_vi = shown(hook, english, payload(english)), shown(hook, vietnamese, payload(vietnamese))
    check(f"{hook} {payload(english)['hook_event_name']}: English by default",
          bool(said_en) and not is_vietnamese(said_en), True)
    check(f"{hook} {payload(english)['hook_event_name']}: Vietnamese with language vi", is_vietnamese(said_vi), True)
for hook, payload in MODEL_ONLY:
    said = shown(hook, vietnamese, payload(vietnamese))
    check(f"{hook}: model-only text stays English", bool(said) and not is_vietnamese(said), True)



def printed(hook: str, root: str) -> str:
    """Plain stdout of a SessionStart hook (it becomes context)."""
    return subprocess.run([os.path.join(HERE, hook)], input=json.dumps({"hook_event_name": "SessionStart"}),
                          capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": root}).stdout


COMPACT = {"hook_event_name": "SessionStart", "source": "compact"}
chosen_english = project("en")
for root, word, other in ((english, "approve", "duyệt"), (vietnamese, "duyệt", "approve")):
    language = "vi" if root == vietnamese else "en"
    for name, said in (("approval-guard reason", shown(*SHOWN_TO_USER[0][:1], root, SHOWN_TO_USER[0][1](root))),
                       ("compact-restore context", shown("compact-restore", root, COMPACT)),
                       ("session-rule context", printed("session-rule", vietnamese if language == "vi" else
                                                        chosen_english))):
        check(f"{name} ({language}) names only the approval word `{word}`",
              f"`{word}`" in said and f"`{other}`" not in said, True)
said = printed("session-rule", english)
check("session-rule names no approval word before a language is chosen (setup may pick Vietnamese)",
      "`approve`" not in said and "`duyệt`" not in said and "skills that fit the task" in said, True)
check("report-guard takes **Checked** / **Not checked**",
      shown("report-guard", english, stop("**Checked**\n- x\n**Not checked**\n- y\nType `commit` to commit.")), "")
check("report-guard still takes **Đã kiểm** / **Chưa kiểm**",
      shown("report-guard", english, stop("**Đã kiểm**\n- x\n**Chưa kiểm**\n- y\nGõ `commit` để commit.")), "")
check("report-guard takes a colon inside the bold: **Checked:** / **Not checked:**",
      shown("report-guard", english, stop("**Checked:**\n- x\n**Not checked:**\n- y\nType `commit` to commit.")), "")
check("report-guard takes **Đã kiểm:** / **Chưa kiểm:**",
      shown("report-guard", vietnamese, stop("**Đã kiểm:**\n- x\n**Chưa kiểm:**\n- y\nGõ `commit` để commit.")), "")
check("report-guard names the English headings", "**Checked**" in shown("report-guard", english,
                                                                         stop("Done.\nType `commit` to commit.")), True)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
