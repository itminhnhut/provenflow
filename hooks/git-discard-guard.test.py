#!/usr/bin/env python3
"""Tests for git-discard-guard."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "git-discard-guard")

CASES = [  # (name, command, must deny) — run in a main tree (`.git` is a folder) unless the name says linked
    ("the 2026-12-01 slip: checkout --quiet -- . after a cd",
     "cd packages/app/tests/calls && git checkout --quiet -- . 2>/dev/null; echo done", True),
    ("checkout -- file", "git checkout -- a.ts", True),
    ("checkout -C dir -- .", "git -C /some/tree checkout -- .", True),
    ("checkout a file that exists, no --", "git checkout HEAD a.ts", True),
    ("checkout -f", "git checkout -f main", True),
    ("checkout -p", "git checkout -p", True),
    ("restore a file", "git restore a.ts", True),
    ("restore --worktree --staged", "git restore --staged --worktree a.ts", True),
    ("reset --hard", "git reset --hard HEAD~1", True),
    ("reset --merge", "git -c core.x=y reset --merge", True),
    ("clean -fd", "git status && git clean -fd", True),
    ("stash", "git stash", True),
    ("stash push -m", "git stash push -m wip", True),
    ("stash pop", "git stash pop", True),
    ("switch --discard-changes", "git switch --discard-changes main", True),
    ("linked tree: checkout -- . is still too wide", "LINKED git checkout -- .", True),
    ("linked tree: checkout -- the copied files passes", "LINKED git checkout -- a.ts", False),
    ("linked tree: restore one file passes", "LINKED git restore a.ts", False),
    # Audit 2026-12-09: each of these threw work away.
    ("a subshell", "(git reset --hard)", True),
    ("`command git`", "command git checkout -- .", True),
    ("a brace group", "{ git clean -fdx; }", True),
    ("bash -c", "bash -c \"git stash\"", True),
    ("a quoted git name", "\"git\" reset --hard", True),
    ("an absolute git path", "/usr/bin/git reset --hard", True),
    ("git rm -f", "git rm -rf a.ts", True),
    ("read-tree -u --reset", "git read-tree -u --reset HEAD", True),
    ("worktree remove --force", "git worktree remove --force ../other", True),
    ("checkout-index -f", "git checkout-index -f -a", True),
    ("git rm --cached keeps the file", "git rm --cached a.ts", False),
    ("worktree remove without --force passes (git refuses on changes)", "git worktree remove ../other", False),
    ("checkout a branch passes", "git checkout -b feat/x", False),
    ("checkout an existing branch passes", "git checkout main", False),
    ("restore --staged only unstages", "git restore --staged a.ts", False),
    ("reset --soft passes", "git reset --soft HEAD~1", False),
    ("reset a path (unstage) passes", "git reset -- a.ts", False),
    ("clean -n is a dry run", "git clean -n", False),
    ("stash list passes", "git stash list", False),
    ("stash show passes", "git stash show -p", False),
    ("git diff to a patch passes", "git diff -- a.ts > /tmp/x.patch", False),
    ("quoted text passes", "echo \"never run git checkout -- . here\"", False),
    ("a heredoc body passes", "cat > /tmp/x.md <<'EOF'\ngit reset --hard\nEOF", False),
    ("grep for the words passes", "git grep -n 'git restore' -- .claude", False),
    # the linked tree named through a variable the command assigns.
    ("linked tree through a quoted variable: checkout -- one file passes",
     "B={LINKED}; git -C \"$B\" checkout -- a.ts", False),
    ("linked tree through a bare variable: checkout -- one file passes", "B={LINKED}; git -C $B checkout -- a.ts", False),
    ("linked tree through ${}: restore one file passes", "B={LINKED}; git -C \"${B}/\" restore a.ts", False),
    ("a variable naming the main tree still denies", "B={MAIN}; git -C \"$B\" checkout -- a.ts", True),
    ("a variable reassigned to the main tree before use denies",
     "B={LINKED}; B={MAIN}; git -C \"$B\" checkout -- a.ts", True),
    ("an unassigned variable still denies", "git -C \"$B\" checkout -- a.ts", True),
    ("a variable from a substitution still denies", "B=$(pwd); git -C \"$B\" checkout -- a.ts", True),
    ("a single-quoted $ is not expanded", "B={LINKED}; git -C '$B' checkout -- a.ts", True),
    # Review 2026-12-03: a prefix assignment does not reach the `$B` of its own command, a value glued to `$(` is
    # unknown, a backslash keeps `$B` literal, and an environment prefix does not hide the git command.
    ("a prefix assignment naming the linked tree, run from the main tree, denies",
     "B={LINKED} git -C \"$B\" checkout -- a.ts", True),
    ("a reassignment from a substitution forgets the old value", "B={LINKED}; B=$(pwd); git -C \"$B\" checkout -- a.ts", True),
    ("an escaped \\$B is not expanded", "B={LINKED}; git -C \\$B checkout -- a.ts", True),
    ("an environment prefix before git still denies", "GIT_X=1 git checkout -- .", True),
]


def run(raw: str, cwd: str) -> tuple:
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True, cwd=cwd)
    return proc.stdout.strip(), proc.returncode


def tree(root: str, linked: bool) -> str:
    """A tree with a file `a.ts`; `.git` is a folder (main tree) or a file (linked worktree)."""
    path = os.path.join(root, "linked" if linked else "main")
    os.makedirs(path)
    if linked:
        open(os.path.join(path, ".git"), "w").write("gitdir: /x/.git/worktrees/linked\n")
    else:
        os.makedirs(os.path.join(path, ".git"))
    open(os.path.join(path, "a.ts"), "w").write("x\n")
    return path


DELETED_CASES = [  # (name, command, must deny) — run in a real linked worktree where tracked `gone.env` was deleted
    ("linked tree: checkout -- a deleted tracked file passes", "git checkout -- gone.env", False),
    ("linked tree: checkout -- a deleted tracked file beside a kept one passes", "git checkout -- gone.env a.ts", False),
    ("linked tree: checkout -- a path git never tracked denies", "git checkout -- never.env", True),
    ("linked tree: checkout -- a deleted tracked folder denies", "git checkout -- dir", True),
    ("linked tree: restore a deleted tracked file without -- passes", "git restore gone.env", False),
]


def deleted_cases(root: str) -> int:
    """A tracked file deleted in a linked worktree is still one file to restore."""
    repo, linked = os.path.join(root, "repo"), os.path.join(root, "wt")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    os.makedirs(os.path.join(repo, "dir"))
    for path in ("a.ts", "gone.env", "dir/b.ts"):
        open(os.path.join(repo, path), "w").write("x\n")
    for step in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"], ["worktree", "add", "-q", linked]):
        subprocess.run(git + step, cwd=repo, check=True, capture_output=True)
    os.remove(os.path.join(linked, "gone.env"))
    os.remove(os.path.join(linked, "dir", "b.ts"))
    os.rmdir(os.path.join(linked, "dir"))
    failures = 0
    for name, command, denies in DELETED_CASES:
        out, code = run(json.dumps({"tool_name": "Bash", "cwd": linked, "tool_input": {"command": command}}), linked)
        ok = code == 0 and ('"deny"' in out) == denies
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:160]!r} (exit {code})"))
    return failures


SCRIPT_CASES = [  # (name, script body, how it is run, must deny)
    ("a /tmp script that checks a sha out over a src file denies",
     "set -e\ngit checkout abc1234 -- packages/app/src/x.ts\n", "bash {script}", True),
    ("the same script run with source denies", "git checkout abc1234 -- packages/app/src/x.ts\n", "source {script}", True),
    ("the same script run with zsh and a flag denies", "git reset --hard HEAD~1\n", "zsh -e {script}", True),
    ("a script that only reads passes", "git status --short\ngit diff -- a.ts > /tmp/x.patch\n", "bash {script}", False),
    ("a script that is not on disk passes", None, "bash {script}", False),
    ("a script over 64 KB is not read", "git reset --hard\n" + "# pad\n" * 12000, "bash {script}", False),
]


def script_cases(cwd: str) -> int:
    failures = 0
    for name, body, how, denies in SCRIPT_CASES:
        script = os.path.join("/tmp", f"_gdg_test_{os.getpid()}.sh")
        if body is not None:
            open(script, "w", encoding="utf-8").write(body)
        try:
            out, code = run(json.dumps({"tool_name": "Bash", "cwd": cwd,
                                        "tool_input": {"command": how.format(script=script)}}), cwd)
        finally:
            if os.path.exists(script):
                os.remove(script)
        ok = code == 0 and ('"deny"' in out) == denies
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} script: {name}" + ("" if ok else f" | got: {out[:160]!r} (exit {code})"))
    return failures


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory() as root:
        main_tree, linked_tree = tree(root, False), tree(root, True)
        for name, command, denies in CASES:
            linked = command.startswith("LINKED ")
            command = command.removeprefix("LINKED ").replace("{LINKED}", linked_tree).replace("{MAIN}", main_tree)
            cwd = linked_tree if linked else main_tree
            out, code = run(json.dumps({"tool_name": "Bash", "cwd": cwd, "tool_input": {"command": command}}), cwd)
            ok = code == 0 and ('"deny"' in out) == denies and (not denies or "git diff" in out)
            failures += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:160]!r} (exit {code})"))
        for name, raw in (("broken json", "not json"), ("no command", json.dumps({"tool_input": {}}))):
            out, code = run(raw, main_tree)
            ok = code == 0 and not out
            failures += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {name}: never denies")
        failures += deleted_cases(root)
        failures += script_cases(main_tree)
    total = len(CASES) + 2 + len(DELETED_CASES) + len(SCRIPT_CASES)
    if len(CASES) < 30:  # an emptied or truncated case list must not read as green
        print(f"FAIL only {len(CASES)} table cases, expected at least 30")
        failures += 1
    print(f"{total - failures}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
