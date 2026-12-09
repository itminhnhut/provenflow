#!/usr/bin/env python3
"""Tests for git-commit-gate."""

import json
import os
import subprocess
import sys
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "git-commit-gate")


def typed(text):
    return {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}


def queued(text):
    return {"type": "attachment", "attachment": {"type": "queued_command", "prompt": [{"type": "text", "text": text}]}}


def tool_result():
    return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "x", "content": "ok"}]}}


def slash_output(text):
    return {"type": "user", "message": {"content": f"<local-command-stdout>{text}</local-command-stdout>"}}


COMMIT = "git commit -m 'fix(sdk): x'"
CASES = [
    # (name, command, transcript entries, expected)
    ("not a commit passes", "git status --short", [typed("hello")], "pass"),
    ("commit after the user typed `commit`", COMMIT, [typed("commit")], "pass"),
    ("`commit` with a second line", COMMIT, [typed("commit\nnhớ bỏ ảnh")], "pass"),
    ("`commit` in backticks", COMMIT, [typed("`commit`")], "pass"),
    ("tool results after the word do not reset it", COMMIT, [typed("commit"), tool_result(), tool_result()], "pass"),
    ("mid-turn `commit` counts", COMMIT, [typed("tiếp"), queued("commit")], "pass"),
    ("no word: refused", COMMIT, [typed("minh cần kết quả tốt")], "deny"),
    ("`cấm commit` is not a go-ahead", COMMIT, [typed("cấm commit")], "deny"),
    ("an older `commit` does not carry over", COMMIT, [typed("commit"), typed("review kỹ vào")], "deny"),
    ("slash-command output is not the user's word", COMMIT, [typed("tiếp"), slash_output("commit")], "deny"),
    ("`git -C dir commit` is caught", "git -C /repo commit -m x", [typed("ok")], "deny"),
    ("commit inside a compound command", "git add a.ts && git commit -m x", [typed("ok")], "deny"),
    ("quoted `git commit` is text", "echo \"git commit\"", [typed("ok")], "pass"),
    ("`git log --grep commit` is not a commit", "git log --grep commit", [typed("ok")], "pass"),
    ("no transcript: refused", COMMIT, None, "deny"),
    ("`git add` without the word is refused", "git add a.ts", [typed("ok")], "deny"),
    ("`git add` after `commit` runs", "git add a.ts", [typed("commit")], "pass"),
    ("a shell script holding `git commit`", "bash commit.sh", [typed("ok")], "deny"),
    ("a Python script holding [\"git\", \"add\"", "python3 stage.py", [typed("ok")], "deny"),
    ("a script without git commit/add runs", "bash plain.sh", [typed("ok")], "pass"),
    ("a script holding `git commit` after `commit`", "bash commit.sh", [typed("commit")], "pass"),
    # Audit 2026-12-09: each of these ran a commit without the word.
    ("a quoted git name", "\"git\" commit -m x", [typed("ok")], "deny"),
    ("a subshell", "(git commit -m x)", [typed("ok")], "deny"),
    ("a brace group", "{ git commit -m x; }", [typed("ok")], "deny"),
    ("inside if/then", "if true; then git commit -m x; fi", [typed("ok")], "deny"),
    ("`command git`", "command git commit -m x", [typed("ok")], "deny"),
    ("`env git`", "env GIT_X=1 git commit -m x", [typed("ok")], "deny"),
    ("an absolute git path", "/usr/bin/git commit -m x", [typed("ok")], "deny"),
    ("`bash -c` with the commit in a string", "bash -c \"git commit -m x\"", [typed("ok")], "deny"),
    ("`eval`", "eval 'git commit -m x'", [typed("ok")], "deny"),
    ("a command substitution", "echo \"$(git commit -m x)\"", [typed("ok")], "deny"),
    ("a heredoc fed to bash", "bash <<'MY-EOF'\ngit commit -m x\nMY-EOF", [typed("ok")], "deny"),
    ("a here-string fed to bash", "bash <<< 'git commit -m x'", [typed("ok")], "deny"),
    ("`git stage`", "git stage -A", [typed("ok")], "deny"),
    ("`git merge` makes a commit", "git merge feat/x", [typed("ok")], "deny"),
    ("`git cherry-pick`", "git cherry-pick abc123", [typed("ok")], "deny"),
    ("`git revert`", "git revert HEAD", [typed("ok")], "deny"),
    ("`git am`", "git am < x.patch", [typed("ok")], "deny"),
    ("`python3 -c` running git commit", "python3 -c \"import subprocess; subprocess.run(['git', 'commit'])\"",
     [typed("ok")], "deny"),
    ("an alias for commit", "git ci -m x", [typed("ok")], "deny"),
    ("a heredoc body that only mentions commit is text", "cat > /tmp/n.md <<'EOF'\ngit commit -m x\nEOF",
     [typed("ok")], "pass"),
    ("`git merge --abort` makes no commit", "git merge --abort", [typed("ok")], "pass"),
]
SCRIPTS = {
    "commit.sh": "#!/bin/bash\ncd /repo\ngit -C /repo commit -m x\n",
    "stage.py": "import subprocess\nsubprocess.run([\"git\", \"add\", \"a.ts\"])\n",
    "plain.sh": "#!/bin/bash\ngit status --short\ngit log --oneline -3\n",
}


def run(command, entries):
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["git", "init", "-q", folder], check=True)
        subprocess.run(["git", "-C", folder, "config", "alias.ci", "commit"], check=True)
        for name, text in SCRIPTS.items():
            with open(os.path.join(folder, name), "w", encoding="utf-8") as out:
                out.write(text)
        path = None
        if entries is not None:
            path = os.path.join(folder, "t.jsonl")
            with open(path, "w", encoding="utf-8") as out:
                out.writelines(json.dumps(entry, ensure_ascii=False) + "\n" for entry in entries)
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "transcript_path": path, "cwd": folder}
        result = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True)
    return "deny" if '"deny"' in result.stdout else "pass"


failures = 0
for name, command, entries, expected in CASES:
    got = run(command, entries)
    failures += got != expected
    print(f"{'ok  ' if got == expected else 'FAIL'} {name}: expected {expected}, got {got}")
total = len(CASES)
print(f"\n{total - failures}/{total} passed")
sys.exit(1 if failures else 0)
