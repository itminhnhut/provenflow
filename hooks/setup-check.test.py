#!/usr/bin/env python3
"""
Cases for `setup-check`: at session start, tell the user which files provenflow needs are missing in this project,
and that `/provenflow:setup` creates them. Silent when nothing is missing or the folder is not a git repository.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "setup-check")
SETUP = os.path.join(os.path.dirname(HERE), "scripts", "knowledge-setup")
SETTINGS = os.path.join(HERE, "hooks.json")
NEEDED = (".claude/provenflow.json", "docs/plans/", "docs/wiki/features/", "docs/wiki/research/")


def repo() -> str:
    folder = tempfile.mkdtemp(prefix="provenflow-setup-check.")
    subprocess.run(["git", "init", "-q", folder], check=True)
    return folder


def run(cwd: str, path: str | None = None, payload: str | None = None) -> tuple[int, str]:
    if not os.access(HOOK, os.X_OK):
        return 127, ""
    env = dict(os.environ, PATH=path) if path else None
    text = payload if payload is not None else json.dumps({"hook_event_name": "SessionStart", "source": "startup",
                                                           "cwd": cwd})
    done = subprocess.run([HOOK], input=text, capture_output=True, text=True, cwd=cwd, env=env)
    return done.returncode, done.stdout


def parsed(out: str) -> dict:
    try:
        return json.loads(out)
    except ValueError:
        return {}


def configured(folder: str) -> None:
    os.makedirs(os.path.join(folder, ".claude"))
    with open(os.path.join(folder, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
        handle.write('{"source": ["src/*"]}\n')
    subprocess.run(["python3", "-B", SETUP, folder], check=True, capture_output=True)


def wired() -> bool:
    groups = json.load(open(SETTINGS, encoding="utf-8"))["hooks"].get("SessionStart", [])
    return any(not group.get("matcher") and any(h["command"].endswith("/setup-check") for h in group["hooks"])
               for group in groups)


def main() -> int:
    results = []
    fresh = repo()
    code, out = run(fresh)
    shown = parsed(out).get("systemMessage", "")
    context = parsed(out).get("hookSpecificOutput", {}).get("additionalContext", "")
    results.append(("fresh repo: the user sees every missing file", code == 0 and all(n in shown for n in NEEDED)))
    results.append(("fresh repo: the user is told to run /provenflow:setup", "/provenflow:setup" in shown))
    results.append(("fresh repo: Claude is told too, and not to create them by hand",
                    "/provenflow:setup" in context and "by hand" in context))

    partial = repo()
    os.makedirs(os.path.join(partial, ".claude"))
    open(os.path.join(partial, ".claude", "provenflow.json"), "w").write("{}\n")
    shown = parsed(run(partial)[1]).get("systemMessage", "")
    results.append(("partial: names only what is missing",
                    "docs/plans/" in shown and ".claude/provenflow.json" not in shown))

    done = repo()
    configured(done)
    code, out = run(done)
    results.append(("set up: prints nothing", code == 0 and out.strip() == ""))

    with open(os.path.join(done, ".graphifyignore"), "w", encoding="utf-8") as handle:
        handle.write("docs/\n")
    shown = parsed(run(done, path="/usr/bin:/bin")[1]).get("systemMessage", "")
    results.append(("graphify chosen but not installed: gives the install line", "uv tool install" in shown))

    plain = tempfile.mkdtemp(prefix="provenflow-setup-check-nogit.")
    code, out = run(plain)
    results.append(("not a git repository: prints nothing", code == 0 and out.strip() == ""))

    code, out = run(fresh, payload="not json")
    results.append(("bad input: falls back to the working folder", code == 0 and "/provenflow:setup" in out))

    results.append(("wired for every session start (no matcher)", wired()))

    failed = [name for name, ok in results if not ok]
    for name, ok in results:
        print(("ok   " if ok else "FAIL ") + name)
    print(f"{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
