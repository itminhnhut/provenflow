#!/usr/bin/env python3
"""Cases for `wiki-check`: a read-only look at `docs/wiki/` for pages that point at code or pages that are gone.
The projects built here differ on purpose (one `src/`, several packages, no wiki at all): no layout is assumed."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "wiki-check")
SETUP = os.path.join(HERE, "knowledge-setup")
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
           GIT_COMMITTER_EMAIL="t@example.com")


def repo(files: dict, setup: bool = True) -> str:
    root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-wiki."))
    subprocess.run(["git", "init", "-q", root], check=True)
    if setup:
        subprocess.run(["python3", "-B", SETUP, root], check=True, capture_output=True)
    write(root, files)
    return root


def write(root: str, files: dict) -> None:
    for path, content in files.items():
        target = os.path.join(root, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as handle:
            handle.write(content)


def commit(root: str, date: str) -> None:
    stamp = f"{date}T12:00:00+00:00"
    subprocess.run(["git", "-C", root, "add", "-A"], check=True)
    # the tester's own git settings must not reach this commit: signing waits for a key, hooks run their programs
    subprocess.run(["git", "-C", root, "-c", "commit.gpgsign=false", "-c", f"core.hooksPath={os.devnull}", "commit",
                    "-q", "-m", "x"], check=True, env=dict(ENV, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp))


def run(root: str, *flags: str) -> tuple[int, str]:
    done = subprocess.run(["python3", "-B", SCRIPT, root, *flags], capture_output=True, text=True, encoding="utf-8")
    return done.returncode, done.stdout + done.stderr


def page(files: str = "[]", updated: str = "2999-01-01", plans: str = "[]", body: str = "") -> str:
    return f"---\nupdated: {updated}\nfiles: {files}\nplans: {plans}\n---\n\n# Login\n\n{body}\n"


LOGIN = "docs/wiki/features/login.md"


def main() -> int:
    results = []

    code, out = run(repo({}, setup=False))
    results.append(("no docs/wiki: exit 0, no problem line", code == 0 and "problem" not in out))

    code, out = run(repo({}))
    results.append(("just set up, no page yet: 0 pages, exit 0", code == 0 and "0 pages, 0 problems" in out))

    clean = repo({"src/a.py": "one\ntwo\nthree\n", "docs/wiki/features/other.md": page(),
                  LOGIN: page("[src/a.py]", body="Starts at `src/a.py:2`, see [other](other.md) and "
                                                 "[docs](https://example.com/x.md) and [top](#login).")})
    code, out = run(clean)
    results.append(("every path and link is there: 0 problems, exit 0", code == 0 and "2 pages, 0 problems" in out))

    code, out = run(repo({LOGIN: page("[src/gone.py]")}))
    results.append(("a file in `files:` is gone: missing, exit 1",
                    code == 1 and "missing" in out and "src/gone.py" in out and LOGIN in out))

    code, out = run(repo({"lib/auth/a.py": "x\n", LOGIN: page("- src/a.py\n".join(["\n", ""]))}))
    results.append(("`files:` written as a list, file moved: says where it is now",
                    code == 1 and "moved" in out and "src/a.py -> lib/auth/a.py" in out))

    code, out = run(repo({"src/a.py": "one\ntwo\n", LOGIN: page(body="See `src/a.py:40`.")}))
    results.append(("a line number past the end of the file: line", code == 1 and "line " in out and "2 lines" in out))

    code, out = run(repo({LOGIN: page(body="See [the flow](flow.md) and [img](../img/a.png).")}))
    results.append(("a link to a page that is not there: link", code == 1 and out.count("link ") == 2))

    code, out = run(repo({"src/a.py": "one\n", LOGIN: page(body="See [a](src/a.py#L1).")}))
    results.append(("a link written from the project root: link, with the path that works from the page",
                    code == 1 and "link " in out and "../../../src/a.py" in out))

    other = "Other repo: `apps/web/x.ts`, type `text/x.md`.\n\n```\nsrc/never.py and `src/never.py`\n```\n"
    code, out = run(repo({"src/a.py": "x\n", LOGIN: page(body=other),
                          "docs/wiki/research/lib.md": page(body="Their code: `src/internal/core.js:9`.")}))
    results.append(("a path of another project, a code block, a research page: not judged", code == 0))

    mono = repo({"packages/core/src/b.py": "x\n", "src/keep.py": "x\n", LOGIN: page(body="In `src/b.py:1`.")})
    results.append(("several packages: a path written from inside one package is found", run(mono)[0] == 0))

    ignored = repo({LOGIN: page("[src/gone.py]"),
                    ".claude/provenflow.json": json.dumps({"wikiIgnore": ["src/gone.py"]})})
    results.append(("`wikiIgnore` in provenflow.json silences a target", run(ignored)[0] == 0))
    ignored = repo({LOGIN: page("[src/gone.py]"),
                    ".claude/provenflow.json": json.dumps({"wikiIgnore": ["docs/wiki/features/log*"]})})
    results.append(("`wikiIgnore` silences a page", run(ignored)[0] == 0))

    local = repo({LOGIN: page(plans="[docs/plans/2026-01-01-login.md]")})
    results.append(("a plan that is not there: missing", run(local)[0] == 1))
    with open(os.path.join(local, ".git", "info", "exclude"), "a", encoding="utf-8") as handle:
        handle.write("docs/plans/\n")
    results.append(("plans kept local on this clone: a missing plan is not judged", run(local)[0] == 0))

    old = repo({"src/a.py": "x\n", LOGIN: page("[src/a.py]", updated="2020-01-01")})
    commit(old, "2020-01-01")
    results.append(("code not changed since the page: no note", "stale" not in run(old)[1]))
    write(old, {"src/a.py": "y\n"})
    commit(old, "2024-05-06")
    code, out = run(old)
    results.append(("code changed after `updated:`: a stale note with both dates, still exit 0",
                    code == 0 and "stale" in out and "2024-05-06" in out and "2020-01-01" in out and "1 note" in out))

    bad = repo({LOGIN: "---\nfiles: [\"src/\x1b[31mred.py\", 'a b.py']\n---\n# \x1b[31mTitle\nXin chào `src/ổn.py`\n"})
    code, out = run(bad)
    results.append(("odd characters in a page: reported without them, no crash",
                    code == 1 and "\x1b" not in out and "Traceback" not in out))

    many = repo({LOGIN: page("[" + ", ".join(f"src/g{n}.py" for n in range(9)) + "]")})
    code, out = run(many, "--max", "3")
    results.append(("--max 3: three lines, the total, and how many more",
                    code == 1 and "9 problems" in out and out.count("missing") == 3 and "6 more" in out))

    code, out = run(clean, "--list")
    results.append(("--list: every page with its title, no README",
                    code == 0 and f"{LOGIN}: Login" in out and "README" not in out))

    plain = tempfile.mkdtemp(prefix="provenflow-wiki-nogit.")
    write(plain, {LOGIN: page("[src/gone.py]")})
    code, out = run(plain)
    results.append(("not a git repository: paths are still checked", code == 1 and "missing" in out))

    failed = [name for name, ok in results if not ok]
    for name, ok in results:
        print(("ok   " if ok else "FAIL ") + name)
    print(f"{len(results) - len(failed)}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
