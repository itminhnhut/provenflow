"""
The simple commands a shell command line runs, found in linear time and without ever raising.

A guard that crashes or times out lets the call through, and `shlex` is quadratic on a long word, so the guards
share this reader instead. Each command is its words with quotes removed, its redirections and the text a heredoc
or here-string feeds it. Subshells, brace groups, `if`/`while` bodies, command substitutions, `bash -c '…'`,
`eval` and a heredoc fed to a shell are flattened into the list: a guard sees `(git commit)` as `git commit`.
Wrappers that run their arguments (`command`, `env`, `sudo`, `nohup`, `time`, `nice`, `timeout`, `xargs`, `exec`)
and leading `NAME=value` words are dropped, and the name is a basename (`/usr/bin/git` is `git`).
"""

from __future__ import annotations

import os
import re

PIECE = re.compile(r"""
    (?P<blank>[ \t\r]+|\\\n)
  | (?P<newline>\n)
  | (?P<subst>\$\(|`|[<>]\()
  | (?P<op>&&|\|\||;;&?|;&|\|&|<<<|<<-|<<|&>>|&>|>>|>\||<>|>&|<&|[;&|()<>])
  | (?P<single>'[^']*'?)
  | (?P<ansi>\$'[^'\\]*(?:\\.[^'\\]*)*'?)
  | (?P<double>"[^"\\]*(?:\\.[^"\\]*)*"?)
  | (?P<escape>\\.?)
  | (?P<plain>[^\s'"\\;&|()<>`$]+|\$)
""", re.X | re.S)
REDIRECTS = {"<<<", "<<-", "<<", "&>>", "&>", ">>", ">|", "<>", ">&", "<&", "<", ">"}
WRITES = {">", ">>", ">|", "&>", "&>>", "<>"}
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
RESERVED = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "coproc", "esac"}
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*(?:\[[^\]]*\])?\+?=")
WITH_VALUE = {  # wrapper: its options that take a value
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"}, "sudo": {"-u", "-g", "-h", "-p", "-C", "-U",
    "-r", "-t", "-D"}, "doas": {"-u", "-C"}, "nice": {"-n"}, "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a"}, "stdbuf": set(), "nohup": set(), "time": set(),
    "command": set(), "builtin": set(), "exec": {"-a"}, "caffeinate": {"-t", "-w"}}
MAX_DEPTH = 4


class Command:
    def __init__(self) -> None:
        self.words: list = []
        self.redirects: list = []  # (operator, target)
        self.stdin = ""  # what a heredoc or here-string feeds it

    @property
    def name(self) -> str:
        return os.path.basename(self.words[0]) if self.words else ""

    @property
    def args(self) -> list:
        return self.words[1:]

    def __repr__(self) -> str:
        return f"Command({self.words!r}, {self.redirects!r})"


def _unquote(kind: str, text: str) -> str:
    if kind == "single":
        return text[1:-1] if len(text) > 1 and text.endswith("'") else text[1:]
    if kind == "ansi":
        return text[2:-1] if text.endswith("'") and len(text) > 2 else text[2:]
    if kind == "double":
        inner = text[1:-1] if len(text) > 1 and text.endswith('"') else text[1:]
        return re.sub(r'\\([\\"$`\n])', r"\1", inner)
    if kind == "escape":
        return text[1:]
    return text


def _split(text: str, depth: int) -> list:
    """The commands in `text` before normalising, in order (a substitution's commands come right after)."""
    commands, extra = [Command()], []
    word: list = []
    pending = None  # a redirect operator waiting for its target word
    heredocs: list = []  # (command, delimiter, strip tabs) waiting for the next newline
    line_start = 0  # index in `commands` of the first command on the current line
    pos, size = 0, len(text)

    def end_word() -> None:
        nonlocal pending
        if not word:
            return
        value = "".join(word)
        word.clear()
        if pending in ("<<", "<<-"):
            heredocs.append((commands[-1], value, pending == "<<-"))
        elif pending == "<<<":
            commands[-1].stdin += value + "\n"
        elif pending:
            commands[-1].redirects.append((pending, value))
        else:
            commands[-1].words.append(value)
        pending = None

    while pos < size:
        match = PIECE.match(text, pos)
        if match is None:  # cannot happen with this pattern; skip one character to stay total
            pos += 1
            continue
        kind, piece, pos = match.lastgroup, match.group(0), match.end()
        if kind == "plain" and not word and piece.startswith("#"):
            newline = text.find("\n", pos)
            pos = size if newline < 0 else newline
        elif kind in ("single", "ansi", "double", "escape", "plain"):
            if kind == "double" and ("$(" in piece or "`" in piece):
                start = min(i for i in (piece.find("$("), piece.find("`")) if i >= 0)
                extra.extend(_split(piece[start + (2 if piece[start] == "$" else 1):].rstrip('"'), depth + 1))
            word.append(_unquote(kind, piece))
        elif kind == "blank":
            end_word()
        elif kind == "op" and piece in REDIRECTS:
            if word and "".join(word).isdigit():
                word.clear()  # `2>` (no blank between): the digits are a file descriptor, not a word
            end_word()
            pending = piece
        else:  # newline, separator, substitution start
            end_word()
            pending = None
            if commands[-1].words or commands[-1].redirects or commands[-1].stdin:
                commands.append(Command())
            if kind == "newline":
                for owner, delimiter, strip_tabs in heredocs:
                    end = re.compile(r"^" + (r"\t*" if strip_tabs else "") + re.escape(delimiter) + r"$", re.M)
                    found = end.search(text, pos)
                    body = text[pos:found.start()] if found else text[pos:]
                    pos = found.end() if found else size
                    owner.stdin += body
                    line = [c for c in commands[line_start:] if c.words]
                    if any(_runs_stdin(c) for c in line) and depth < MAX_DEPTH:
                        extra.extend(_split(body, depth + 1))
                heredocs.clear()
                line_start = len(commands) - 1
    end_word()
    return [command for command in commands + extra if command.words or command.redirects]


def _runs_stdin(command: Command) -> bool:
    words = _strip(list(command.words))
    return bool(words) and (os.path.basename(words[0]) in SHELLS | {"source", ".", "eval"})


def _strip(words: list) -> list:
    """`words` without leading reserved words, assignments and wrappers."""
    while words:
        first = words[0]
        base = os.path.basename(first)
        if first in RESERVED or ASSIGNMENT.match(first):
            words = words[1:]
        elif base in WITH_VALUE:
            if base == "command" and any(w in ("-v", "-V") for w in words[1:2]):
                return []  # `command -v git` looks a name up, it runs nothing
            words, valued = words[1:], WITH_VALUE[base]
            while words and (words[0].startswith("-") or (base == "env" and ASSIGNMENT.match(words[0]))):
                option = words.pop(0)
                if option == "--":
                    break
                if option in valued and words:
                    words.pop(0)
            if base == "timeout" and words:
                words = words[1:]  # the duration
        else:
            break
    return words


def commands(text: str, depth: int = 0) -> list:
    """Every simple command `text` runs, normalised, including those inside `bash -c` strings and `eval`."""
    found = []
    for command in _split(text, depth):
        command.words = _strip(command.words)
        if not command.words and not command.redirects:
            continue
        found.append(command)
        if depth >= MAX_DEPTH:
            continue
        if command.name == "eval":
            found.extend(commands(" ".join(command.args), depth + 1))
        elif command.name in SHELLS:
            script = inline_script(command)
            if script is not None:
                found.extend(commands(script, depth + 1))
            elif command.stdin and not operands(command.args):  # `bash <<< '…'`: the shell runs its stdin
                found.extend(commands(command.stdin, depth + 1))
    return found


def inline_script(command: Command):
    """The string after `-c` in `bash -c '…'` (also `-lc`, `-ec`), or None."""
    for index, word in enumerate(command.args):
        if not word.startswith("-") or word.startswith("--"):
            return None
        if "c" in word[1:] and index + 1 < len(command.args):
            return command.args[index + 1]
    return None


def operands(args: list, valued: set = frozenset()) -> list:
    """The non-option words of `args`; an option in `valued` takes the next word; after `--` all are operands."""
    found, index = [], 0
    while index < len(args):
        word = args[index]
        if word == "--":
            return found + args[index + 1:]
        if word.startswith("-") and word != "-":
            index += 2 if word in valued else 1
            continue
        found.append(word)
        index += 1
    return found
