#!/usr/bin/env python3
"""
Cases for `zsh-eq-guard`: a script read from stdin and a pipeline `$?` are refused. `=` words and unmatched globs
pass: the `shell-options` hook turns those two zsh options off, so refusing them only costs a turn.
"""

from __future__ import annotations

import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "zsh-eq-guard")

# The shell runs these. (name, command)
SHELL_OPTION_CASES = [
    ("a single-bracket == test", '[ "$a" == "$b" ] && echo same'),
    ("a bare === word", "echo ==="),
    ("an unquoted == argument", "grep == file.txt"),
    ("a section separator between commands", "ls; echo ==== ; pwd"),
    ("an unquoted glob with no match", "ls typecheck* *tests*.log 2>/dev/null"),
    ("a bracket glob with no match", "ls nomatch[0-9].log"),
]

# A script read from stdin (`python3 -`, `node -`): Write it to a file instead. With no stdin it hangs
# until the tool timeout (`cd /tmp && python3 - 2>/dev/null; …` hung 120 s). (name, command, deny)
STDIN_CASES = [
    ("the stumble: python3 - with no stdin denies", "cd /tmp && python3 - 2>/dev/null; true", True),
    ("python3 - with a heredoc denies", "python3 - <<'EOF'\nprint(1)\nEOF", True),
    ("python3 with a flag then - denies", "python3 -I - < /tmp/x.py", True),
    ("node - denies", "node - <<'JS'\nconsole.log(1)\nJS", True),
    ("a script path passes", "python3 /tmp/check.py", False),
    ("python3 -c passes", "python3 -c 'print(1)'", False),
    ("python3 -m with args passes", "python3 -m pytest -q", False),
    ("a quoted 'python3 -' passes", "grep -n 'python3 -' notes.md", False),
    ("a lone - for another command passes", "git diff | cat -", False),
    ("a heredoc body mentioning python3 - passes", "cat <<'EOF'\nnever python3 -\nEOF", False),
]


def run(payload: object) -> tuple:
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    # The hook only judges zsh sessions ($SHELL), so the cases pin it: a bash CI runner must not decide the result.
    env = {**os.environ, "SHELL": "/bin/zsh"}
    proc = subprocess.run([HOOK], input=raw, capture_output=True, text=True, env=env)
    return proc.stdout.strip(), proc.returncode, proc.stderr.strip()


# `cmd | tail -3; echo "exit=$?"` reports tail's status, not cmd's.
# (name, command, script body or None, deny)
PIPE_CASES = [
    ("the stumble: tail then $? denies", 'yarn x typecheck 2>&1 | tail -3; echo "exit=$?"', None, True),
    ("head then $? denies", "yarn x test | head -5\necho $?", None, True),
    ("grep then a $? test denies", "yarn x lint 2>&1 | grep error && [ $? -eq 0 ]", None, True),
    ("a redirect to a log then $? passes", "yarn x > /tmp/a.log 2>&1; echo $?", None, False),
    ("pipefail set first passes", 'setopt pipefail; yarn x 2>&1 | tail -3; echo "exit=$?"', None, False),
    ("set -o pipefail passes", 'set -o pipefail\nyarn x 2>&1 | tail -3; echo $?', None, False),
    ("$pipestatus passes", 'yarn x 2>&1 | tail -3; echo "exit=$pipestatus[1] $?"', None, False),
    ("PIPESTATUS passes", 'yarn x 2>&1 | tail -3; echo "${PIPESTATUS[0]} $?"', None, False),
    ("a pipe to tail with no $? passes", "yarn x 2>&1 | tail -3", None, False),
    ("$? after an unrelated command passes", "yarn x | tail -3; ls; echo $?", None, False),
    ("a pipe to wc then $? passes", "yarn x | wc -l; echo $?", None, False),
    ("a script body with tail then $? denies", "bash {script}", "yarn x 2>&1 | tail -3\necho \"exit=$?\"\n", True),
    ("a script body without the slip passes", "bash {script}", "yarn x > /tmp/a.log 2>&1\necho $?\n", False),
]


def pipe_cases() -> int:
    failures = 0
    for name, command, body, denies in PIPE_CASES:
        script = f"/tmp/_zeg_test_{os.getpid()}.sh"
        if body is not None:
            open(script, "w", encoding="utf-8").write(body)
        try:
            out, code, err = run({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                  "tool_input": {"command": command.format(script=script) if body else command}})
        finally:
            if os.path.exists(script):
                os.remove(script)
        ok = code == 0 and ('"deny"' in out) == denies and (not denies or "pipestatus" in out)
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} pipe: {name}" + ("" if ok else f" | got: {out[:200]!r} | stderr: {err}"))
    return failures


def main() -> int:
    failures = 0
    for name, command in SHELL_OPTION_CASES:
        out, code, err = run({"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": HERE,
                              "tool_input": {"command": command}})
        ok = code == 0 and not out
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} passes: {name}" + ("" if ok else f" | got: {out[:200]!r} | stderr: {err}"))

    for name, command, denies in STDIN_CASES:
        out, code, err = run({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                              "tool_input": {"command": command}})
        denied = '"deny"' in out
        ok = code == 0 and denied == denies and (not denies or "/tmp" in out)
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" | got: {out[:200]!r} | stderr: {err}"))

    for name, raw in (("broken json", "not json"), ("payload that is not an object", "7"),
                      ("no command at all", json.dumps({"tool_input": {}}))):
        out, code, err = run(raw)
        ok = code == 0 and not out
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {name}: never denies" + ("" if ok else f" | got: {out[:120]!r}"))

    failures += pipe_cases()
    total = len(PIPE_CASES) + len(SHELL_OPTION_CASES) + len(STDIN_CASES) + 3
    if len(STDIN_CASES) < 10:  # an emptied or truncated case list must not read as green
        print(f"FAIL only {len(STDIN_CASES)} stdin cases, expected at least 10")
        failures += 1
    print(f"{total - failures}/{total} passed" if failures else f"{total}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
