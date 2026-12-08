# provenflow

A way of working for Claude Code: plan, get approval, test, then report with evidence. Guards enforce the parts that
matter.

## Install

In a Claude Code session (v2.1.275 or later):

```
/plugin install provenflow --marketplace itminhnhut/provenflow
```

Older versions, two steps: `/plugin marketplace add itminhnhut/provenflow`, then `/plugin install provenflow@provenflow`.
Needs `git` and `python3`. **New here: [docs/getting-started.md](docs/getting-started.md)**, step by step from install
to your first change. Details, updates and removal: [docs/install.md](docs/install.md). What changed in each
version: [RELEASE-NOTES.md](RELEASE-NOTES.md).

Then run `/provenflow:setup` once in each project. It writes `.claude/provenflow.json`, which names your source
folders, and lays out the team's shared knowledge: plans and wiki pages in `docs/`, kept in git, with optional
[graphify](https://github.com/Graphify-Labs/graphify) and [Obsidian](https://obsidian.md). How that works:
[docs/knowledge.md](docs/knowledge.md).

## Skills

| Command | Use it for |
|---|---|
| `/provenflow:setup` | once per project |
| `/provenflow:feature <what to build>` | new behaviour |
| `/provenflow:bug <symptom>` | something broken |
| `/provenflow:done-check` | before calling work done |
| `/provenflow:receiving-review` | review findings arrived |

Agents: `tracer`, `reviewer`, `runner`, `researcher`.

## Guards

| Guard | What it does | How to get past |
|---|---|---|
| `approval-guard` | blocks source edits | send `duyệt`, alone in a message; a `commit` closes it |
| `report-guard` | sends back a `commit` request without **Đã kiểm** and **Chưa kiểm** | add them |
| `git-commit-gate` | blocks `git add`, `git commit` | send a message with a line starting `commit` |
| `git-discard-guard` | blocks git commands that drop uncommitted work | follow the message |
| `shell-options` | turns off zsh `equals` and `nomatch` at session start, so `==` words and unmatched globs run (only when `$SHELL` is zsh) | nothing to do |
| `zsh-eq-guard` | blocks a script read from stdin and a `$?` read after a pipe (only when `$SHELL` is zsh) | follow the message |
| `large-read-guard` | blocks reading a text file over 256 KB whole | `offset` / `limit` |
| `agent-output-guard` | blocks reading an agent's transcript | wait for its result |
| `read-path-hint` | answers a missing path with the real one | use it |
| `git-grep-untracked-hint` | says when untracked files were not searched | add `--untracked` |
| `leak-guard` | masks secrets on screen and warns | do not copy them |

Guards answer in Vietnamese. They need `python3`. The words: `duyệt` = "approve"; **Đã kiểm** = "checked";
**Chưa kiểm** = "not checked".

## Always on

`session-rule` adds one line to every session, with or without a skill: the skills that fit still apply; run what you
changed before saying it works; with no shell, start no agent for that and say what was not run.

`setup-check` runs at session start in a git project. When a file provenflow needs is missing
(`.claude/provenflow.json`, `docs/plans/`, `docs/wiki/features/`, `docs/wiki/research/`), it shows which ones and says
to run `/provenflow:setup`; when the project uses graphify and this machine has none, it gives the install line.
Nothing missing: it says nothing.

## Limits

- `approval-guard` sees Edit, Write and plain shell writes (redirect, `tee`, `sed -i`, `rm`, `mv`, `cp`). A program
  that writes files itself gets through.
- Guards are for mistakes, not for a determined user: removing the plugin removes them.

## Tests

```
for f in hooks/*.test.py scripts/*.test.py; do python3 -B "$f"; done
```

## License

[MIT](LICENSE)
