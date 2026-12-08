"""
Expand the variables a Bash command assigns itself, so a guard judges the paths the shell will use.
"""

from __future__ import annotations

import os
import re

NAME = r"[A-Za-z_]\w*"
TOKEN = re.compile(
    rf"(?P<assign>(?:^|(?<=[;&|\n]))\s*(?:export\s+)?(?P<name>{NAME})="
    r"(?P<value>'[^']*'|\"(?:[^\"\\]|\\.)*\"|[^\s;&|()`'\"\\]*))"
    r"|(?P<single>'[^']*')"
    r"|(?P<double>\"(?:[^\"\\]|\\.)*\")"
    rf"|(?<!\\)\$\{{(?P<braced>{NAME})\}}|(?<!\\)\$(?P<bare>{NAME})")
REFERENCE = re.compile(rf"(?<!\\)\$\{{({NAME})\}}|(?<!\\)\$({NAME})")
AFTER_VALUE = re.compile(r"([ \t]*)(.?)", re.S)
FROM_ENVIRONMENT = ("HOME", "TMPDIR", "USER")
UNKNOWN = object()
PREFIX = object()  # a prefix assignment: the shell's own value of the name does not change


def _lookup(known: dict, name: str):
    if name in known:
        return known[name]
    return os.environ.get(name, UNKNOWN) if name in FROM_ENVIRONMENT else UNKNOWN


def _substitute(text: str, known: dict) -> str:
    def one(match: re.Match) -> str:
        value = _lookup(known, match.group(1) or match.group(2))
        return match.group(0) if value is UNKNOWN else value
    return REFERENCE.sub(one, text)


def _value(match: re.Match, command: str, known: dict):
    """The value an assignment leaves in the shell, UNKNOWN when computed at run time, PREFIX when it leaves none."""
    space, following = AFTER_VALUE.match(command, match.end()).groups()
    if following and following not in ";&|\n)":
        return PREFIX if space else UNKNOWN  # `B=x cmd …`, or a value glued to `$(`, a backtick or a quote
    raw = match.group("value")
    if raw.startswith("'"):
        return raw[1:-1]
    text = raw[1:-1] if raw.startswith('"') else raw
    if "$(" in text or "`" in text:
        return UNKNOWN
    text = _substitute(text, known)
    return UNKNOWN if "$" in text else text


def expand(command: str) -> str:
    """`command` with every reference to a variable of known value replaced by that value."""
    known: dict = {}
    out, last = [], 0
    for match in TOKEN.finditer(command):
        out.append(command[last:match.start()])
        last = match.end()
        text = match.group(0)
        if match.group("assign"):
            value = _value(match, command, known)
            if value is not PREFIX:
                known[match.group("name")] = value
            out.append(text)
        elif match.group("single"):
            out.append(text)
        elif match.group("double"):
            out.append(_substitute(text, known))
        else:
            value = _lookup(known, match.group("braced") or match.group("bare"))
            out.append(text if value is UNKNOWN else value)
    out.append(command[last:])
    return "".join(out)
