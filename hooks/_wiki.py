"""Read-only checks of `docs/wiki/`: pages that point at code or pages that are no longer there.

No model, no network, nothing written. Only what a page states is judged, so no project layout is assumed:
- `files:` and `plans:` in a page's front matter (templates/wiki-feature.md);
- `path/file.ext` and `path/file.ext:line` in backticks, in `docs/wiki/features/` pages only (research pages quote
  other projects' paths), and only when the path's first folder exists here;
- Markdown links to a local file.
A code block is never read. Text of a page is never printed: only paths, made of safe characters.
"""

from __future__ import annotations

import os
import re
import subprocess
from fnmatch import fnmatchcase
from urllib.parse import unquote

from _project import settings

WIKI = "docs/wiki"
PROBLEMS = ("missing", "moved", "line", "link")
NAME = r"[\w.@+\-\[\]()]+"
PATH = re.compile(rf"({NAME}(?:/{NAME})+\.\w{{1,8}})(?::(\d{{1,7}})(?:[-,]\d{{1,7}})*)?")
TICKED = re.compile(r"`([^`\n]{3,300})`")
LINK = re.compile(r"\]\(([^)\s]{1,300})\)")
SCHEME = re.compile(r"[a-zA-Z][a-zA-Z0-9+.\-]*:")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
UNSAFE = re.compile(r"[^\w./@+\-\[\]():# ]")
MAX_PAGE = 1_000_000


def safe(text: str) -> str:
    return UNSAFE.sub("?", text)[:160]


def git(root: str, *args: str) -> str | None:
    try:
        done = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def pages(root: str) -> list:
    found = []
    for folder, dirs, names in os.walk(os.path.join(root, WIKI)):
        dirs[:] = sorted(name for name in dirs if not name.startswith("."))
        found += [os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/") for name in sorted(names)
                  if name.endswith(".md") and name != "README.md"]
    return found


def read(root: str, page: str) -> str:
    try:
        with open(os.path.join(root, page), encoding="utf-8", errors="replace") as handle:
            return handle.read(MAX_PAGE)
    except OSError:
        return ""


def front_matter(lines: list) -> tuple[dict, int]:
    """`updated`, `files` and `plans` of the page, and the index of its first body line."""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    meta, key = {}, None
    for index, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return meta, index + 1
        item = line.strip()
        if item.startswith("- ") and key:
            meta[key].append(item[2:])
        elif ":" in line and not line.startswith((" ", "\t")):
            key, _, value = line.partition(":")
            key, value = key.strip(), value.split(" #")[0].strip()
            meta[key] = [part for part in value.strip("[]").split(",")] if value else []
    return {}, 0  # never closed: not front matter


def references(text: str, in_features: bool) -> tuple[dict, list]:
    """The page's front matter and every `(kind, target, line number or None)` it points at."""
    lines = text.splitlines()
    meta, start = front_matter(lines)
    refs = [("stated", value.strip().strip("'\""), None) for key in ("files", "plans") for value in meta.get(key, [])
            if value.strip().strip("'\"")]
    fenced = None
    for line in lines[start:]:
        mark = line.lstrip()[:3]
        if mark in ("```", "~~~") and fenced in (None, mark):
            fenced = None if fenced else mark
            continue
        if fenced:
            continue
        if in_features:
            for token in TICKED.findall(line):
                match = PATH.fullmatch(token)
                if match:
                    refs.append(("cited", match.group(1), int(match.group(2)) if match.group(2) else None))
        for target in LINK.findall(TICKED.sub(" ", line)):
            target = unquote(target.split("#")[0].split("?")[0])
            if target and not SCHEME.match(target):
                refs.append(("link", target, None))
    return meta, refs


class Project:
    def __init__(self, root: str) -> None:
        self.root = root
        self.ignore = [item for item in settings(root).get("wikiIgnore") or [] if isinstance(item, str)]
        self._names = None

    def ignored(self, *values: str) -> bool:
        return any(fnmatchcase(value, pattern) for value in values for pattern in self.ignore)

    def same_name(self, path: str) -> list:
        """Files of the project with the same file name as `path` (tracked or untracked, not git-ignored)."""
        if self._names is None:
            self._names = {}
            for name in (git(self.root, "ls-files", "-co", "--exclude-standard", "-z") or "").split("\0"):
                self._names.setdefault(os.path.basename(name), []).append(name)
        return self._names.get(os.path.basename(path), [])

    def judge(self, page: str, kind: str, target: str, line: int | None) -> tuple | None:
        """One finding `(kind, page, target, hint)` for a reference that does not hold, else None."""
        shown = safe(target)
        if self.ignored(page, target):
            return None
        if kind == "link":
            base = self.root if target.startswith("/") else os.path.dirname(os.path.join(self.root, page))
            full = os.path.normpath(os.path.join(base, target.lstrip("/")))
            inside = full.startswith(os.path.normpath(self.root) + os.sep)
            if not inside or os.path.exists(full):
                return None
            hint = ""
            rooted = os.path.join(self.root, target)
            if os.path.exists(rooted):  # written from the project root; a link is read from the page's folder
                hint = "from this page: " + safe(os.path.relpath(rooted, base).replace(os.sep, "/"))
            return ("link", page, shown, hint)
        full = os.path.join(self.root, target)
        if not os.path.exists(full):
            inside = [name for name in self.same_name(target) if name.endswith("/" + target)]
            if inside:
                full = os.path.join(self.root, inside[0])  # written from inside a package
            elif kind == "cited" and not os.path.exists(os.path.join(self.root, target.split("/")[0])):
                return None  # the first folder is not in this project: a path of another one
            elif target.startswith("docs/plans/") and git(self.root, "check-ignore", "-q", target) is not None:
                return None  # plans are kept local on this clone
            else:
                elsewhere = self.same_name(target)
                return ("moved", page, shown, safe(elsewhere[0])) if len(elsewhere) == 1 else \
                    ("missing", page, shown, "")
        if line and os.path.isfile(full) and os.path.getsize(full) < 5_000_000:
            with open(full, "rb") as handle:
                count = handle.read().count(b"\n") + 1
            if line > count:
                return ("line", page, f"{shown}:{line}", f"file has {count - 1} lines")
        return None

    def changed_after(self, since: str) -> dict:
        """The latest commit date of every file changed since `since`, from one `git log`."""
        latest, date = {}, ""
        for row in (git(self.root, "log", f"--since={since}T00:00:00", "--format=%x00%cs", "--name-only") or "") \
                .splitlines():
            if row.startswith("\0"):
                date = row[1:]
            elif row:
                latest.setdefault(row, date)
        return latest


def check(root: str, stale: bool = True) -> tuple[int, list]:
    """How many pages were read, and the findings: PROBLEMS first, then `stale` notes."""
    project, found, dated = Project(root), [], []
    names = pages(root)
    for page in names:
        meta, refs = references(read(root, page), page.startswith(WIKI + "/features/"))
        for kind, target, line in refs:
            finding = project.judge(page, kind, target, line)
            if finding and finding not in found:
                found.append(finding)
        updated = DATE.match(" ".join(meta.get("updated", [])).strip().strip("'\""))
        if stale and updated and not project.ignored(page):
            files = [value.strip().strip("'\"") for value in meta.get("files", [])]
            dated.append((page, updated.group(0), files))
    if dated:
        latest = project.changed_after(min(row[1] for row in dated))
        for page, updated, files in dated:
            late = [(date, name) for name, date in latest.items() if date > updated
                    and any(name == path or name.startswith(path.rstrip("/") + "/") for path in files if path)]
            if late:
                date, name = max(late)
                found.append(("stale", page, safe(name), f"changed {date}, page updated {updated}"))
    return len(names), found


def render(count: int, found: list, limit: int) -> list:
    problems = sum(1 for row in found if row[0] in PROBLEMS)
    notes = len(found) - problems
    lines = [f"wiki-check: {count} pages, {problems} problems" + (f", {notes} note{'s' if notes > 1 else ''}"
                                                                  if notes else "")]
    for kind, page, target, hint in found[:limit]:
        joiner = " -> " if kind == "moved" else " (" if hint else ""
        lines.append(f"  {kind:<8} {page}: {target}{joiner}{hint}{')' if joiner == ' (' else ''}")
    if len(found) > limit:
        lines.append(f"  ... {len(found) - limit} more")
    return lines


def titles(root: str) -> list:
    """`page: its first heading`, for looking a page up by topic."""
    rows = []
    for page in pages(root):
        heading = next((line[2:] for line in read(root, page).splitlines() if line.startswith("# ")), "")
        rows.append(f"{page}: {safe(heading.strip())}")
    return rows
