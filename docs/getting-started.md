# Getting started

From install to your first change, in the order you meet things. About ten minutes.

## 1. Install (once per machine)

In a Claude Code session:

```
/plugin install provenflow --marketplace itminhnhut/provenflow
```

Needs `git` and `python3`. Other ways and team installs: [install.md](install.md).

## 2. Open your project

Start Claude Code in a git project. If the project is not set up yet, you see:

```
provenflow: project này còn thiếu .claude/provenflow.json, docs/plans/, docs/wiki/features/, docs/wiki/research/.
Gõ /provenflow:setup để tạo (chỉ tạo cái còn thiếu, không ghi đè).
```

It reads: "this project is still missing …; type /provenflow:setup to create them (it creates only what is missing and
overwrites nothing)." Messages from provenflow are in Vietnamese; this guide translates the ones you need.

## 3. Set up the project (once per project)

```
/provenflow:setup
```

Claude reads the project and asks a few questions:

| It asks | What it means |
|---|---|
| Which folders are source? | Edits there wait for your approval. Tests, docs and config never wait. |
| Plans shared or local? | Shared: plans are committed and teammates see them. Local: only on your clone. |
| graphify? | Optional code map that helps find who calls what. Runs on your machine. |
| Obsidian? | Optional viewer for `docs/`. |

It creates only what is missing, so running it again is safe. Commit what it created (`.claude/provenflow.json`,
`docs/`, `.gitignore` lines) so teammates get the same setup. Details: [knowledge.md](knowledge.md).

## 4. Build something

```
/provenflow:feature add a logout button to the header
```

1. Claude reads the related code, earlier plans and wiki pages, and researches any library involved.
2. It writes a plan to `docs/plans/` and stops.
3. You read the plan. Send **`duyệt`** (Vietnamese for "approve") alone in a message to approve it. Until then, source edits are blocked.
4. It writes a failing test, changes the code, and runs the test until it passes.
5. It checks its work (`/provenflow:done-check`) and reports **Đã kiểm** ("checked": what it ran, with
   results) and **Chưa kiểm** ("not checked": what it could not run, and why).
6. Send **`commit`** on its own line to let it commit.

## 5. Fix a bug

```
/provenflow:bug clicking Save twice creates two orders
```

Claude writes a test that fails because of the bug, finds the line that causes it, and asks for `duyệt` before the
fix. Same approval and commit as above.

## The words you type

| Word | Effect |
|---|---|
| `duyệt` | alone in a message: approves the plan shown; source edits are allowed until the next `commit` |
| `commit` | at the start of a line: lets Claude run `git add` and `git commit` while it is your latest message |

Only your own messages count: Claude cannot approve or commit for you.

## When a guard stops Claude

A guard answers with what it blocked and what to do (in Vietnamese). Common ones:

| You see | Do |
|---|---|
| a source edit blocked | read the plan, then send `duyệt` |
| `git commit` blocked | send `commit` when you agree with the report |
| a command that drops work blocked | let Claude save the work first, as the message says |

All guards: [README](../README.md#guards).

## Teammates

Each teammate installs the plugin once (step 1). After you commit the setup files, opening the project shows nothing
missing, and the plans and wiki in `docs/` are shared through git like code.
