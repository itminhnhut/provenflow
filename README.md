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

### What setup asks, and what to choose

Setup runs in your project with no flags to learn: it asks, you answer in plain words. Nothing is overwritten, and
you can run it again later to change an answer.

| It asks | Choose | Why |
|---|---|---|
| Language: English or Tiếng Việt | the language you talk to Claude in | sets guard messages, report headings and your approval word (`approve` or `duyệt`) |
| Which folders are source | accept the list it proposes, or correct it | edits there wait for your approval; tests, docs and config never wait |
| Plans: shared or local | **shared** for a team (plans are committed, teammates and their Claude read them); **local** if you work alone or the repo is not yours to add `docs/` to | local hides `docs/plans/` for your clone only |
| graphify (code map) | **yes** for a large codebase where "who calls this?" matters; **no** for a small one | runs on your machine, no API key; installs through `uv` or `pipx` if missing; it only reads code, never docs |
| Obsidian (note reader) | **yes** only if you want to browse `docs/` as linked notes; **no** is fine, the files are plain Markdown | optional; installs the app if missing |

A first run for most people: your language, accept the folders, **shared**, graphify **no**, Obsidian **no**. Add the
last two later when you want them. Setup tells you what it created; commit those files (`.claude/provenflow.json`,
`docs/`) so teammates get the same setup. Step by step: [docs/getting-started.md](docs/getting-started.md).

## Skills

| Command | Use it for |
|---|---|
| `/provenflow:setup` | once per project |
| `/provenflow:feature <what to build>` | new behaviour |
| `/provenflow:bug <symptom>` | something broken |
| `/provenflow:done-check` | before calling work done |
| `/provenflow:receiving-review` | review findings arrived |
| `/provenflow:retro` | what went wrong in this session, and what setup change would prevent it |

Agents: `tracer`, `reviewer`, `runner`, `researcher`.

## Guards

| Guard | What it does | How to get past |
|---|---|---|
| `approval-guard` | blocks source edits | send `approve` alone in a message (`duyệt` in a Vietnamese project); a `commit` closes it |
| `test-assert-guard` | blocks an edit that removes an assertion from a committed test, or skips a test | list the test under `## Old behaviour changed` in the approved plan |
| `report-guard` | sends back a `commit` request without **Checked** and **Not checked** | add them |
| `git-commit-gate` | blocks `git add`, `git commit` | send a message with a line starting `commit` |
| `git-discard-guard` | blocks git commands that drop uncommitted work | follow the message |
| `shell-options` | turns off zsh `equals` and `nomatch` at session start, so `==` words and unmatched globs run (only when `$SHELL` is zsh) | nothing to do |
| `zsh-eq-guard` | blocks a script read from stdin and a `$?` read after a pipe (only when `$SHELL` is zsh) | follow the message |
| `large-read-guard` | blocks reading a text file over 256 KB whole | `offset` / `limit` |
| `agent-output-guard` | blocks reading an agent's transcript | wait for its result |
| `read-path-hint` | answers a missing path with the real one | use it |
| `git-grep-untracked-hint` | says when untracked files were not searched | add `--untracked` |
| `leak-guard` | masks secrets on screen and warns | do not copy them |

Guards need `python3`. They answer in English; `"language": "vi"` in `.claude/provenflow.json` switches them to
Vietnamese (`/provenflow:setup` asks first). Each language shows its own words: `approve` / `duyệt`, **Checked** /
**Đã kiểm**, **Not checked** / **Chưa kiểm**. Either word is accepted in both.

## Always on

`session-rule` adds one line to every session, with or without a skill: the skills that fit still apply; run what you
changed before saying it works; with no shell, start no agent for that and say what was not run.

`setup-check` runs at session start in a git project. When a file provenflow needs is missing
(`.claude/provenflow.json`, `docs/plans/`, `docs/wiki/features/`, `docs/wiki/research/`), it shows which ones and says
to run `/provenflow:setup`; when the project uses graphify and this machine has none, it gives the install line.
Nothing missing: it says nothing.

`wiki-check` runs at session start too. When a page in `docs/wiki/` names a file, a line or a page that moved or is
gone (a rename in your IDE, a pull), it tells Claude which ones and Claude repairs those pages as it works; you see
one line. `/provenflow:done-check` runs the same check before every report, so you never run it yourself. Clean
wiki: it says nothing. It reads only and uses no model; details and CI use: [docs/knowledge.md](docs/knowledge.md#keeping-the-wiki-true).

`goal-reminder` puts one line beside every prompt: a request is a goal; finish it and check that the outcome really
happens.

`compact-restore` runs after a compaction (the conversation replaced by a summary). It tells Claude again which plan
in `docs/plans/` is in flight, its steps not ticked yet, and whether approval is open, read from the plan file
and your own messages, not from the summary.

## Limits

provenflow's hooks are guardrails against mistakes, not a sandbox: removing the plugin removes them, and a program
that writes files itself (a script, `python -c`) gets past `approval-guard`. The full list and how to report a
bypass are in [SECURITY.md](SECURITY.md).

## Tests

```
python3 scripts/test
```

Runs every `*.test.py` (Python 3.9+, `git`). CI runs it on Linux and macOS. To contribute, see
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
