"""
The body of a `/tmp` script a Bash command runs, so a guard judges what the script does.
"""

from __future__ import annotations

import os
import re

MAX_BYTES = 64 * 1024
SCRIPT_RUN = re.compile(
    r"(?:^|[\s;&|(])(?:(?:ba|z|da|k)?sh\s+(?:-\w+\s+)*|source\s+|\.\s+)['\"]?"
    r"((?:/private)?/tmp/[^\s;&|<>'\"]+)")


def script_bodies(command: str) -> list:
    """The text of every readable `/tmp` script the command runs, in order."""
    bodies = []
    for path in SCRIPT_RUN.findall(command):
        try:
            if os.path.getsize(path) <= MAX_BYTES:
                bodies.append(open(path, encoding="utf-8", errors="replace").read())
        except OSError:
            continue
    return bodies


def with_scripts(command: str) -> str:
    """`command`, then each script body on its own lines: judged like one typed command."""
    return "\n".join([command, *script_bodies(command)])
