"""What differs between projects, and how to read what the user typed.

A project names its source files in `.claude/provenflow.json`: {"source": ["src/*", "packages/*/src/*"]}. The patterns are
fnmatch globs on the path relative to the project root (`*` also matches `/`). Without the file the defaults apply.
Test files are never source: they may be written before approval.
"""

from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from fnmatch import fnmatchcase

DEFAULT_SOURCE = ["src/*", "*/src/*", "lib/*", "*/lib/*", "app/*", "*/app/*"]
CASE_BLIND = sys.platform in ("darwin", "win32")
TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec)/|\.(test|spec)\.|_test\.|(^|/)test_")
APPROVE = (unicodedata.normalize("NFC", "duyệt"), "approve")
SAID_COMMIT = re.compile(r"^\s*`?commit\b", re.I | re.M)


def settings(root: str) -> dict:
    try:
        with open(os.path.join(root, ".claude", "provenflow.json"), encoding="utf-8") as handle:
            loaded = json.load(handle)
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def source_patterns(root: str) -> list:
    patterns = settings(root).get("source")
    return patterns if isinstance(patterns, list) and patterns else DEFAULT_SOURCE


def say(root: str, english: str, vietnamese: str) -> str:
    """The message in the project's language: `"language": "vi"` in `.claude/provenflow.json`, English otherwise."""
    return vietnamese if settings(root).get("language") == "vi" else english


def approval_word(root: str) -> str:
    """The word the user is asked to send: `approve`, or `duyệt` in a Vietnamese project. Both approve anywhere."""
    return say(root, APPROVE[1], APPROVE[0])


def project_root(payload: dict) -> str:
    return os.environ.get("CLAUDE_PROJECT_DIR") or str(payload.get("cwd") or "") or os.getcwd()


def read_payload() -> dict:
    """The hook's JSON input. Read as UTF-8 whatever the locale (a cp1252 console decoded `Á` wrong, the guard
    crashed and the call went through), with stdout and stderr set to UTF-8 too. Input that is not a JSON object
    (or nests too deep to parse) is an empty payload."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        loaded = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    except (ValueError, RecursionError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _matches(relative: str, pattern: str) -> bool:
    if CASE_BLIND:  # macOS and Windows disks ignore case by default: `SRC/a.py` is `src/a.py`
        return fnmatchcase(relative.lower(), pattern.lower())
    return fnmatchcase(relative, pattern)


def is_source(path: str, root: str) -> bool:
    relative = os.path.relpath(os.path.realpath(os.path.join(root, path)), os.path.realpath(root))
    if relative == ".." or relative.startswith(".." + os.sep) or TEST_PATH.search(relative.lower() if CASE_BLIND
                                                                                   else relative):
        return False
    return any(_matches(relative.replace(os.sep, "/"), pattern) for pattern in source_patterns(root))


def holds_source(path: str, root: str) -> bool:
    """True when writing, moving or removing `path` may change a source file: it is one, it is a folder holding one
    (`rm -rf src`, `cp x src/`), or it holds the project itself (`rm -rf ..`)."""
    if is_source(path, root):
        return True
    full, base = os.path.realpath(os.path.join(root, path)), os.path.realpath(root)
    if base == full or base.startswith(full.rstrip(os.sep) + os.sep):
        return True
    if not os.path.isdir(full) and not path.endswith(("/", os.sep)):
        return False
    if is_source(os.path.join(full, "x"), root):
        return True
    seen = 0
    for folder, dirs, files in os.walk(full):
        dirs[:] = [name for name in dirs if name not in ("node_modules", ".git")]
        for name in files:
            seen += 1
            if is_source(os.path.join(folder, name), root):
                return True
            if seen > 20_000:
                return True  # too big to tell: judged as holding source
    return False


def user_messages(transcript: str) -> list:
    """Every message the user typed, oldest first. Tool results and `<…>` command output are not messages."""
    said = []
    with open(transcript, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("isMeta") or entry.get("isCompactSummary"):
                continue
            content = None
            if entry.get("type") == "user" and isinstance(entry.get("message"), dict):
                content = entry["message"].get("content")
            attachment = entry.get("attachment")
            if isinstance(attachment, dict) and attachment.get("type") == "queued_command":
                content = attachment.get("prompt")
            if isinstance(content, list):
                parts = [part for part in content if isinstance(part, dict)]
                if any(part.get("type") == "tool_result" for part in parts):
                    continue
                content = "\n".join(str(part.get("text", "")) for part in parts if part.get("type") == "text")
            if isinstance(content, str) and content.strip() and not content.lstrip().startswith("<"):
                said.append(unicodedata.normalize("NFC", content))
    return said


def approved(messages: list) -> bool:
    """True when `duyệt` or `approve`, alone in a message, came after the last `commit` message (a commit closes
    the task)."""
    open_approval = False
    for text in messages:
        if text.strip().strip(".!`").lower() in APPROVE:
            open_approval = True
        elif SAID_COMMIT.search(text):
            open_approval = False
    return open_approval
