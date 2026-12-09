#!/usr/bin/env python3
"""Cases for `knowledge-setup`: it lays out the shared knowledge folders and ignore lines, and never overwrites."""

from __future__ import annotations

import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "knowledge-setup")


def repo() -> str:
    root = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-knowledge."))
    subprocess.run(["git", "init", "-q", root], check=True)
    return root


def run(root: str, *flags: str) -> tuple[int, str]:
    done = subprocess.run(["python3", "-B", SCRIPT, root, *flags], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def text(root: str, path: str) -> str:
    try:
        with open(os.path.join(root, path), encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def tree(root: str) -> dict:
    """Every file under root but `.git/objects`, with its content: a snapshot to compare runs."""
    files = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if os.path.join(folder, d) != os.path.join(root, ".git", "objects")]
        for name in names:
            path = os.path.join(folder, name)
            files[os.path.relpath(path, root)] = open(path, "rb").read()
    return files


def main() -> int:
    results = []

    root = repo()
    code, _ = run(root)
    indexes = ("docs/plans/README.md", "docs/wiki/features/README.md", "docs/wiki/research/README.md")
    results.append(("creates the plan and wiki folders, each with an index", code == 0 and all(text(root, p) for p in indexes)))
    results.append(("shares plans by default: nothing excluded", "docs/plans" not in text(root, ".git/info/exclude")))
    before = tree(root)
    code, out = run(root)
    results.append(("a second run changes nothing", code == 0 and tree(root) == before))
    results.append(("a second run says what was already there", "exists" in out))

    root = repo()
    os.makedirs(os.path.join(root, "docs", "wiki", "research"))
    with open(os.path.join(root, "docs", "wiki", "research", "README.md"), "w", encoding="utf-8") as handle:
        handle.write("mine\n")
    run(root)
    results.append(("never overwrites an existing file", text(root, "docs/wiki/research/README.md") == "mine\n"))

    root = repo()
    run(root, "--plans", "local")
    results.append(("--plans local excludes docs/plans/ for this clone only",
                    "docs/plans/" in text(root, ".git/info/exclude").splitlines() and "docs/plans" not in text(root, ".gitignore")))

    root = repo()
    with open(os.path.join(root, ".gitignore"), "w", encoding="utf-8") as handle:
        handle.write("node_modules/")
    run(root, "--graphify")
    ignore = text(root, ".gitignore").splitlines()
    results.append(("--graphify ignores graphify-out/ and keeps the old lines", "node_modules/" in ignore and "graphify-out/" in ignore))
    results.append(("--graphify writes a .graphifyignore that keeps docs out", "docs/" in text(root, ".graphifyignore").splitlines()))

    root = repo()
    run(root, "--obsidian")
    results.append(("--obsidian ignores each person's workspace files", "docs/.obsidian/workspace*.json" in text(root, ".gitignore").splitlines()))
    run(root, "--obsidian", "--graphify")
    lines = text(root, ".gitignore").splitlines()
    results.append(("an ignore line is never added twice", lines.count("docs/.obsidian/workspace*.json") == 1))

    root = repo()
    before = tree(root)
    code, out = run(root, "--dry-run", "--graphify", "--obsidian", "--plans", "local")
    results.append(("--dry-run writes nothing and says what it would do", code == 0 and tree(root) == before and "would" in out))

    for language, word, other in (("en", "approve", "duyệt"), ("vi", "duyệt", "approve")):
        root = repo()
        os.makedirs(os.path.join(root, ".claude"))
        with open(os.path.join(root, ".claude", "provenflow.json"), "w", encoding="utf-8") as handle:
            handle.write('{"language": "%s"}' % language)
        run(root)
        plans = text(root, "docs/plans/README.md")
        results.append((f"plans index ({language}) names only the approval word `{word}`",
                        f"`{word}`" in plans and f"`{other}`" not in plans))

    outside = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-nogit."))
    code, out = run(outside)
    results.append(("outside a git repo: exit 2, nothing written", code == 2 and "git" in out and tree(outside) == {}))

    # Audit 2026-12-09: a project folder inside a bigger repo (a dotfiles $HOME) got the files at that repo's top.
    parent = repo()
    child = os.path.join(parent, "work", "app")
    os.makedirs(child)
    before = tree(parent)
    code, out = run(child)
    results.append(("a folder inside another repo: exit 2, nothing written there",
                    code == 2 and tree(parent) == before and parent in out))

    # A .gitignore that is a symlink would have the line appended to the file it points at.
    root = repo()
    elsewhere = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-elsewhere."))
    os.symlink(os.path.join(elsewhere, "target"), os.path.join(root, ".gitignore"))
    code, out = run(root, "--graphify")
    results.append(("a symlinked .gitignore is not written through", not os.path.exists(os.path.join(elsewhere, "target"))
                    and "symlink" in out))
    root = repo()
    elsewhere = os.path.realpath(tempfile.mkdtemp(prefix="provenflow-elsewhere."))
    os.symlink(elsewhere, os.path.join(root, "docs"))
    code, out = run(root)
    results.append(("a docs folder that links outside the repo is not written through",
                    os.listdir(elsewhere) == [] and "symlink" in out))

    for name, ok in results:
        print(f"{'ok  ' if ok else 'FAIL'} {name}")
    passed = sum(ok for _, ok in results)
    print(f"{passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
