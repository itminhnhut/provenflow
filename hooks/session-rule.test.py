#!/usr/bin/env python3
"""
Cases for `session-rule`: the SessionStart hook prints the one rule that must hold when no skill was invoked
(run what you changed before saying it works).
"""

from __future__ import annotations

import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "session-rule")
SETTINGS = os.path.join(HERE, "hooks.json")


def run(source: str) -> tuple[int, str]:
    if not os.access(HOOK, os.X_OK):
        return 127, ""
    payload = json.dumps({"hook_event_name": "SessionStart", "source": source})
    done = subprocess.run([HOOK], input=payload, capture_output=True, text=True)
    return done.returncode, done.stdout


def wired() -> bool:
    """Registered for every session start: a matcher would drop the rule after a clear or a compaction."""
    groups = json.load(open(SETTINGS, encoding="utf-8"))["hooks"].get("SessionStart", [])
    return any(not group.get("matcher") and any(h["command"].endswith('/session-rule') for h in group["hooks"])
               for group in groups)


def main() -> int:
    results = []
    for source in ("startup", "compact"):
        code, out = run(source)
        results.append((f"{source}: says to run the change before claiming it works",
                        code == 0 and "run it" in out and "before you say it works" in out))
        results.append((f"{source}: says to name what was not run", "say what was not run" in out))
        results.append((f"{source}: no shell does not mean asking an agent", "start no agent" in out))
        results.append((f"{source}: leaves the skills in charge", "skills that fit the task still apply" in out))
        results.append((f"{source}: stays one short line", 0 < len(out) <= 300 and out.count("\n") == 1))
    results.append(("hooks.json runs it on every SessionStart", wired()))
    for name, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
