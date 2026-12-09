#!/usr/bin/env python3
"""
What must never reach the chat. Also a filter: `<command> | _secrets.py` masks every match.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _project import say  # noqa: E402

SECRET_NAME = re.compile(r"^\s*(?:export\s+)?([A-Z0-9_]*(?:URL|TOKEN|KEY|SECRET|PASSWORD))\s*=\s*(.*)$")
ENV_FILE = re.compile(r"^\.env(\..+)?$")
SKIP_DIRS = {"node_modules", ".git", "dist", "graphify-out"}
MIN_SECRET = 6
MAX_FOLDERS = 5_000
CACHE_SECONDS = 60

UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
HEXTET = r"[0-9a-fA-F]{1,4}"
# ((English label, Vietnamese label), pattern). Labels are what a warning names: a warning never repeats the value it warns about.
PATTERNS = (
    (("WebSocket address", "địa chỉ WebSocket"), re.compile(r"\bwss?://[^\s'\"`)>\]]+")),
    # Log (`userId=abc`) and JSON (`"userId":"abc"`) shapes only: `userId: string` in code and `userId=…` in a rule
    # are not a user id.
    (("userId", "userId"), re.compile(r"\buser_?[iI]d(?:\s*=\s*|\"\s*:\s*\")[\w-]{3,}")),
    (("token/secret", "token/secret"), re.compile(
        r"\b\w*(?:[tT]oken|TOKEN|[sS]ecret\w*|SECRET\w*|[cC]redential|CREDENTIAL|[pP]assw(?:or)?d|PASSW(?:OR)?D|"
        r"[aA]pi_?[kK]ey|API_?KEY)(?:=|\"\s*:\s*\")[^\s'\"`,;&)]{6,}")),
    # Key shapes issued by common services, and private key blocks (to the end of the text when the END line has
    # not streamed yet).
    (("API key", "API key"), re.compile(
        r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|"
        r"xox[abposr]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{35}|glpat-[A-Za-z0-9_-]{20,}|"
        r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})|\bBearer [A-Za-z0-9._~+/=-]{20,}")),
    (("private key", "private key"), re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[^-]|-(?!----END))*(?:-----END [A-Z ]*PRIVATE KEY-----)?")),
    (("connection id", "connection id"), re.compile(r"\[Connection\]\[[^\]]+\]")),
    (("0x address", "địa chỉ 0x"), re.compile(r"\b0x[0-9a-fA-F]{8,}\b")),
    # `[ \t]*`, not `\s*`: under re.M `\s*` ran across every following blank line from each line start (a 300 KB
    # output of blank lines took 69 s).
    (("ICE/SDP line", "dòng ICE/SDP"), re.compile(
        r"^[ \t]*a=(?:ice-ufrag|ice-pwd|candidate|fingerprint):.*$|^[ \t]*[co]=IN .*$", re.M)),
    (("uuid", "uuid"), re.compile(rf"\b{UUID}\b")),
    (("IPv4 address", "địa chỉ IPv4"), re.compile(rf"(?<![\w.]){OCTET}(?:\.{OCTET}){{3}}(?![\w.])")),
    # Full 8-group form, or a `::` form; a time (`10:30:45`) has no `::`, and `std::vector` has non-hex after it.
    (("IPv6 address", "địa chỉ IPv6"), re.compile(rf"(?<![\w:])(?:(?:{HEXTET}:){{7}}{HEXTET}|(?:{HEXTET}:){{1,6}}:(?:{HEXTET}(?::{HEXTET}){{0,5}})?)(?![\w:])")),
)
MASK = ("[hidden]", "[đã che]")
ENV_LABEL = (".env value (backend host, token)", "giá trị trong .env (host backend, token)")


def _walk_env_files(root: str, depth: int = 3) -> list:
    found, seen = [], 0
    base = root.rstrip(os.sep).count(os.sep)
    for folder, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS and not name.startswith(".")]
        seen += 1
        if folder.count(os.sep) - base >= depth or seen > MAX_FOLDERS:
            dirs[:] = []
        found.extend(os.path.join(folder, name) for name in files if ENV_FILE.match(name))
    return found


def _env_files(root: str) -> list:
    """The `.env` files under `root`. leak-guard runs on every streamed piece of a message, so the list (paths only,
    never values) is kept for a minute in the user's temp folder."""
    key = hashlib.sha256(os.path.realpath(root).encode("utf-8", "replace")).hexdigest()[:16]
    cache = os.path.join(tempfile.gettempdir(), f"provenflow-env-{key}.json")
    try:
        with open(cache, encoding="utf-8") as handle:
            kept = json.load(handle)
        if time.time() - kept["at"] < CACHE_SECONDS and kept["root"] == root:
            return [path for path in kept["files"] if isinstance(path, str)]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    found = _walk_env_files(root)
    try:
        with open(cache, "w", encoding="utf-8") as handle:
            json.dump({"at": time.time(), "root": root, "files": found}, handle)
    except OSError:
        pass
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
    text = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    sys.stdout.buffer.write(redact(text, root).encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
