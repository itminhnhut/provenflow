"""
The paths a shell command writes, moves or removes, for the guards that protect files (approval-guard,
test-assert-guard). Only plain file tools are seen; a program that writes files itself (a Python one-liner, a build
tool) is not, and SECURITY.md says so.
"""

from __future__ import annotations

import os

from _shell_words import WRITES, commands, operands

TARGET_DIR = ("-t", "--target-directory")
VALUED = {  # tool: its options that take a value
    "cp": {"-t", "-S", "--suffix"}, "mv": {"-t", "-S", "--suffix"}, "ln": {"-t", "-S"},
    "install": {"-m", "-o", "-g", "-t", "-S", "--mode", "--owner", "--group"}, "rsync": {"-e", "--exclude", "--include"},
    "touch": {"-d", "-t", "-r"}, "truncate": {"-s", "-r", "--size", "--reference"}, "tee": set(), "rm": set(),
    "rmdir": set(), "unlink": set(), "shred": {"-n", "-s"}, "patch": {"-p", "-i", "-o", "-r", "-B", "-F"},
    "sed": {"-e", "-f", "--expression", "--file", "-l"}, "perl": {"-e", "-E", "-M", "-I"}}
LAST_IS_TARGET = {"cp", "ln", "install", "rsync"}
ALL_ARE_TARGETS = {"tee", "rm", "rmdir", "unlink", "shred", "touch", "truncate", "mv", "patch"}


def targets(command) -> list:
    """The paths one command writes."""
    found = [target for operator, target in command.redirects if operator in WRITES or (
        operator == ">&" and not (target.isdigit() or target == "-"))]
    name, args = command.name, command.args
    valued = VALUED.get(name, set())
    named_dir = [args[i + 1] for i, word in enumerate(args[:-1]) if word in TARGET_DIR]
    named_dir += [word.split("=", 1)[1] for word in args if word.startswith("--target-directory=")]
    words = operands(args, valued)
    if name in LAST_IS_TARGET:
        found += named_dir or words[-1:]
    elif name in ALL_ARE_TARGETS:
        found += words + named_dir
    elif name in ("sed", "perl") and any(w.startswith("-") and not w.startswith("--") and "i" in w[1:] or
                                         w.startswith("--in-place") for w in args):
        scripted = any(w in ("-e", "-f", "--expression", "--file", "-E") for w in args)
        found += words if scripted else words[1:]  # without -e the first operand is the script
    elif name == "dd":
        found += [word[3:] for word in args if word.startswith("of=")]
    elif name == "git" and args:
        sub, rest = git_sub(args)
        if sub in ("checkout", "restore", "rm", "mv"):
            found += rest[rest.index("--") + 1:] if "--" in rest else operands(rest)
    return found


def git_sub(args: list) -> tuple:
    """(subcommand, its args) of `git [global options] sub …`."""
    index = 0
    while index < len(args) and args[index].startswith("-"):
        index += 2 if args[index] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
    return (args[index], args[index + 1:]) if index < len(args) else ("", [])


def written(text: str, cwd: str) -> list:
    """Every absolute path `text` may write. A relative target is joined to the folder the `cd`s before it lead to
    and to the starting folder: a `cd` inside a subshell does not carry over, and the reader does not track
    subshells, so both are judged."""
    folder, found = cwd, []
    for command in commands(text):
        if command.name in ("cd", "pushd"):
            destinations = operands(command.args)
            destination = destinations[0] if destinations else "~"
            folder = os.path.normpath(os.path.join(folder, os.path.expanduser(destination)))
            continue
        for target in targets(command):
            target = os.path.expanduser(target)
            found += list(dict.fromkeys(os.path.normpath(os.path.join(base, target)) for base in (folder, cwd)))
    return found
