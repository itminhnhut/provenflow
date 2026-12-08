#!/usr/bin/env python3
"""
What must never reach the chat. Also a filter: `<command> | _secrets.py` masks every match.
"""

from __future__ import annotations

import os
import re
import sys
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _project import say  # noqa: E402

SECRET_NAME = re.compile(r"^\s*(?:export\s+)?([A-Z0-9_]*(?:URL|TOKEN|KEY|SECRET|PASSWORD))\s*=\s*(.*)$")
ENV_FILE = re.compile(r"^\.env(\..+)?$")
SKIP_DIRS = {"node_modules", ".git", "dist", "graphify-out"}
MIN_SECRET = 6

UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
HEXTET = r"[0-9a-fA-F]{1,4}"
# ((English label, Vietnamese label), pattern). Labels are what a warning names: a warning never repeats the value it warns about.
PATTERNS = (
    (("WebSocket address", "địa chỉ WebSocket"), re.compile(r"\bwss?://[^\s'\"`)>\]]+")),
    # Log (`userId=abc`) and JSON (`"userId":"abc"`) shapes only: `userId: string` in code and `userId=…` in a rule
    # are not a user id.
    (("userId", "userId"), re.compile(r"\buser_?[iI]d(?:\s*=\s*|\"\s*:\s*\")[\w-]{3,}")),
    (("token/secret", "token/secret"), re.compile(r"\b\w*(?:[tT]oken|[sS]ecret\w*|[cC]redential)(?:=|\"\s*:\s*\")[^\s'\"`,;&)]{6,}")),
    (("connection id", "connection id"), re.compile(r"\[Connection\]\[[^\]]+\]")),
    (("0x address", "địa chỉ 0x"), re.compile(r"\b0x[0-9a-fA-F]{8,}\b")),
    (("ICE/SDP line", "dòng ICE/SDP"), re.compile(r"^\s*a=(?:ice-ufrag|ice-pwd|candidate|fingerprint):.*$|^\s*[co]=IN .*$", re.M)),
    (("uuid", "uuid"), re.compile(rf"\b{UUID}\b")),
    (("IPv4 address", "địa chỉ IPv4"), re.compile(rf"(?<![\w.]){OCTET}(?:\.{OCTET}){{3}}(?![\w.])")),
    # Full 8-group form, or a `::` form; a time (`10:30:45`) has no `::`, and `std::vector` has non-hex after it.
    (("IPv6 address", "địa chỉ IPv6"), re.compile(rf"(?<![\w:])(?:(?:{HEXTET}:){{7}}{HEXTET}|(?:{HEXTET}:){{1,6}}:(?:{HEXTET}(?::{HEXTET}){{0,5}})?)(?![\w:])")),
)
MASK = ("[hidden]", "[đã che]")
ENV_LABEL = (".env value (backend host, token)", "giá trị trong .env (host backend, token)")


def _env_files(root: str, depth: int = 3) -> list:
    found = []
    base = root.rstrip(os.sep).count(os.sep)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS and not name.startswith(".")]
        if folder.count(os.sep) - base >= depth:
            dirs[:] = []
        found.extend(os.path.join(folder, name) for name in files if ENV_FILE.match(name))
    return found


def env_secrets(root: str) -> list:
    """Every secret value in the repo's `.env` files, plus the host of each URL among them. Longest first, so a
    full URL is replaced before the host inside it."""
    values = set()
    for path in _env_files(root):
        try:
            lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        for line in lines:
            match = SECRET_NAME.match(line)
            if not match:
                continue
            value = match.group(2).strip().strip("'\"")
            if len(value) < MIN_SECRET:
                continue
            values.add(value)
            host = urlsplit(value).hostname if "://" in value else None
            if host and "." in host and host not in ("localhost", "127.0.0.1"):
                values.add(host)
    return sorted(values, key=len, reverse=True)


def find(text: str, root: str, allowed: tuple = ()) -> list:
    """(English, Vietnamese) labels of the secrets present in `text`, in a stable order, each once. `allowed` values are not secret here
    (the session's own id appears in every scratchpad path)."""
    labels = []
    if any(value in text for value in env_secrets(root)):
        labels.append(ENV_LABEL)
    for label, pattern in PATTERNS:
        if any(match.group(0) not in allowed for match in pattern.finditer(text)):
            labels.append(label)
    return labels


def redact(text: str, root: str, allowed: tuple = ()) -> str:
    mask = say(root, *MASK)
    for value in env_secrets(root):
        text = text.replace(value, mask)
    for _, pattern in PATTERNS:
        text = pattern.sub(lambda match: match.group(0) if match.group(0) in allowed else mask, text)
    return text


def main() -> int:
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    sys.stdout.write(redact(sys.stdin.read(), root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
