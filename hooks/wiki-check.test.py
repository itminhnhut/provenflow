#!/usr/bin/env python3
"""
Cases for the `wiki-check` hook: at session start, say when pages in `docs/wiki/` point at files that moved or are
gone, so Claude repairs them without the user running anything. Silent when the wiki is clean or absent.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HOOK = os.path.join(HERE, "wiki-check")
LOGIN = "docs/wiki/features/login.md"


def repo(pages: dict, language: str | None = None) -> str:
    root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-wiki-hook."))
    subprocess.run(["git", "init", "-q", root], check=True)
    if language:
        pages = dict(pages, **{".claude/provenflow.json": json.dumps({"language": language})})
    for path, content in pages.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
            handle.write(content)
    return root


def run(root: str, source: str = "startup", raw: str | None = None) -> tuple[int, str]:
    if not os.access(HOOK, os.X_OK):
        return 127, ""
    text = raw if raw is not None else json.dumps({"hook_event_name": "SessionStart", "source": source, "cwd": root})
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    done = subprocess.run([HOOK], input=text, capture_output=True, text=True, encoding="utf-8", cwd=root, env=env)
    return done.returncode, done.stdout


def parsed(out: str) -> dict:
    try:
        return json.loads(out)
    except ValueError:
        return {}


def wired() -> bool:
    groups = json.load(open(os.path.join(HERE, "hooks.json"), encoding="utf-8"))["hooks"].get("SessionStart", [])
    return any(not group.get("matcher") and any(h["command"].endswith("/wiki-check") for h in group["hooks"])
               for group in groups)


def page(files: str, body: str = "") -> str:
    return f"---\nupdated: 2999-01-01\nfiles: {files}\n---\n\n# Login\n\nSECRET-BODY-TEXT {body}\n"


def main() -> int:
    results = []

    code, out = run(repo({"src/a.py": "x\n", LOGIN: page("[src/a.py]")}))
    results.append(("clean wiki: prints nothing", code == 0 and out.strip() == ""))

    code, out = run(repo({"src/a.py": "x\n"}))
    results.append(("no wiki: prints nothing", code == 0 and out.strip() == ""))

    broken = repo({"lib/a.py": "x\n", LOGIN: page("[src/a.py, src/gone.py]")})
    code, out = run(broken)
    shown = parsed(out).get("systemMessage", "")
    context = parsed(out).get("hookSpecificOutput", {}).get("additionalContext", "")
    results.append(("broken wiki: the user sees one line with the count", code == 0 and "2" in shown
                    and "docs/wiki" in shown and "\n" not in shown.strip()))
    results.append(("broken wiki: Claude gets each page and target, and where a moved file is now",
                    LOGIN in context and "src/gone.py" in context and "lib/a.py" in context))
    results.append(("broken wiki: Claude is told to repair the pages and report it", "fix" in context.lower()))
    results.append(("no text of the page itself is repeated", "SECRET-BODY-TEXT" not in out))

    many = repo({LOGIN: page("[" + ", ".join(f"src/g{n}.py" for n in range(30)) + "]")})
    context = parsed(run(many)[1]).get("hookSpecificOutput", {}).get("additionalContext", "")
    results.append(("many problems: a short list and the total", "30" in context and context.count("missing") <= 8))

    results.append(("after a compaction: prints nothing", run(broken, source="compact")[1].strip() == ""))

    shown = parsed(run(repo({LOGIN: page("[src/gone.py]")}, language="vi"))[1]).get("systemMessage", "")
    results.append(("Vietnamese project: the user's line is in Vietnamese", "trang" in shown))

    code, out = run(broken, raw="not json")
    results.append(("bad input: exit 0", code == 0))

    plain = tempfile.mkdtemp(prefix="provenflow-wiki-hook-nogit.")
    code, out = run(plain)
    results.append(("not a project: prints nothing", code == 0 and out.strip() == ""))

    results.append(("wired for every session start (no matcher)", wired()))

    failed = [name for name, ok in results if not ok]
    for name, ok in results:
        print(("ok   " if ok else "FAIL ") + name)
    print(f"{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
