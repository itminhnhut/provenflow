#!/usr/bin/env python3
"""
Cases for `shell-options`: the SessionStart hook turns off the two zsh options that fail a command no bash user
expects to fail (`equals`, `nomatch`), through `$CLAUDE_ENV_FILE`.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "shell-options")
SETTINGS = os.path.join(HERE, "hooks.json")
# Both slips in one line: an `=` word, a dead glob, a `==` test.
PROBE = "echo ===; echo nomatch*zz; [ a == a ] && echo SAME"


def run(env_file: str | None, shell: str) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_ENV_FILE"}
    env["SHELL"] = shell
    if env_file:
        env["CLAUDE_ENV_FILE"] = env_file
    payload = json.dumps({"hook_event_name": "SessionStart", "source": "startup"})
    return subprocess.run([HOOK], input=payload, capture_output=True, text=True, env=env)


def probe(env_file: str | None) -> subprocess.CompletedProcess:
    """The probe in a clean zsh with both options on, after reading the env file the way the Bash tool does."""
    source = f"source '{env_file}'; " if env_file else ""
    script = "setopt equals nomatch; " + source + f"eval '{PROBE}'"
    return subprocess.run(["zsh", "-f", "-c", script], capture_output=True, text=True, cwd=tempfile.gettempdir())


def wired() -> bool:
    """Registered for every session start: a matcher would skip a startup, resume, clear or compaction."""
    groups = json.load(open(SETTINGS, encoding="utf-8"))["hooks"].get("SessionStart", [])
    return any(not group.get("matcher") and any(h["command"].endswith("/shell-options") or
               h["command"].endswith('/shell-options"') for h in group["hooks"]) for group in groups)


def main() -> int:
    if not shutil.which("zsh"):
        print("skipped: zsh is not installed (the probe runs in a real zsh)")
        return 0
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        env_file = os.path.join(tmp, "env.sh")
        with open(env_file, "w", encoding="utf-8") as handle:
            handle.write("export KEPT=1\n")
        results.append(("control: the probe fails in plain zsh", probe(None).returncode != 0))
        done = run(env_file, "/bin/zsh")
        content = open(env_file, encoding="utf-8").read()
        results.append(("exits 0 and prints nothing", done.returncode == 0 and not done.stdout))
        results.append(("keeps what the file already held", content.startswith("export KEPT=1\n")))
        after = probe(env_file)
        results.append(("the probe passes after the env file",
                        after.returncode == 0 and after.stdout == "===\nnomatch*zz\nSAME\n"))
        bash_file = os.path.join(tmp, "bash.sh")
        done = run(bash_file, "/bin/bash")
        results.append(("a bash user gets no setopt line", done.returncode == 0 and not os.path.exists(bash_file)))
        results.append(("no CLAUDE_ENV_FILE is not an error", run(None, "/bin/zsh").returncode == 0))
    results.append(("hooks.json runs it on every SessionStart", wired()))
    for name, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
