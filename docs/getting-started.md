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
provenflow: this project is missing .claude/provenflow.json, docs/plans/, docs/wiki/features/, docs/wiki/research/.
Type /provenflow:setup to create them (it only creates what is missing and never overwrites).
```

Messages from provenflow are in English. Setup can switch them to Vietnamese.

## 3. Set up the project (once per project)

```
/provenflow:setup
```

It asks the language first, then runs in it:

```
Language for provenflow / Ngôn ngữ: English or Tiếng Việt?
```

Then it reads the project, shows which folders it takes as source, and asks once:

| It asks | What it means |
|---|---|
| Plans shared or local? | Shared: plans are committed and teammates see them. Local: only on your clone. |
| graphify? | Optional code map that helps find who calls what. Runs on your machine. Yes installs it when missing (`uv`, or `pipx`) and builds the map. |
| Obsidian? | Optional app to read `docs/`. Yes installs it when missing (`brew`, `winget` or `flatpak`; else the download link). |

It ends by telling you the protected folders, your test command and your approval word: `approve`, or `duyệt` if
you chose Tiếng Việt. Edits to source wait for that word; tests, docs and config never wait.

It creates only what is missing, so running it again is safe. Commit what it created (`.claude/provenflow.json`,
`docs/`, `.gitignore` lines) so teammates get the same setup. Details: [knowledge.md](knowledge.md).

## 4. Build something

```
/provenflow:feature add a logout button to the header
```

1. Claude reads the related code, earlier plans and wiki pages, and researches any library involved.
2. It writes a plan to `docs/plans/` and stops.
3. You read the plan. Send **`approve`** alone in a message to approve it. Until then, source edits are blocked.
4. For each step it writes a failing test, changes the code, runs the test until it passes, and ticks the step in
   the plan. An existing test may lose an assertion only when the plan lists it under `## Old behaviour changed`.
5. It checks its work (`/provenflow:done-check`) and reports **Checked** (what it ran, with results) and
   **Not checked** (what it could not run, and why).
6. Send **`commit`** on its own line to let it commit.

## 5. Fix a bug

```
/provenflow:bug clicking Save twice creates two orders
```

Claude writes a test that fails because of the bug, finds the line that causes it, and asks for `approve` before the
fix. Same approval and commit as above.

## The words you type

| Word | Effect |
|---|---|
| `approve` | alone in a message: approves the plan shown; source edits are allowed until the next `commit`. A Vietnamese project asks for `duyệt` instead; either works |
| `commit` | at the start of a line: lets Claude run `git add` and `git commit` while it is your latest message |

Only your own messages count: Claude cannot approve or commit for you.

## When a guard stops Claude

A guard answers with what it blocked and what to do. Common ones:

| You see | Do |
|---|---|
| a source edit blocked | read the plan, then send `approve` |
| a test edit blocked | the change removes an assertion: ask why; if the old behaviour should change, the plan lists that test |
| `git commit` blocked | send `commit` when you agree with the report |
| a command that drops work blocked | let Claude save the work first, as the message says |

All guards: [README](../README.md#guards).

## Long sessions

When the conversation gets long, Claude Code replaces it with a summary (a compaction). provenflow then tells Claude
again which plan is in flight and its unticked steps, so work goes on from the plan, not from memory. At the end of
a bumpy session, `/provenflow:retro` lists what went wrong and proposes a fix for each.

## Teammates

Each teammate installs the plugin once (step 1). After you commit the setup files, opening the project shows nothing
missing, and the plans and wiki in `docs/` are shared through git like code.
