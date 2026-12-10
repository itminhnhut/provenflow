# Release notes

After an update, run `/reload-plugins`. How to update: [docs/install.md](docs/install.md#update).

## Unreleased

- New: `wiki-check` keeps `docs/wiki/` true without a command to remember. A script with no model in it
  (`scripts/wiki-check`) finds pages that name a file, a line or a page that moved or is gone, and notes pages older
  than the code they list. It runs at session start (hook `wiki-check`: Claude is told which pages to repair, you see
  one line, nothing when clean) and in `/provenflow:done-check`. `"wikiIgnore"` in `.claude/provenflow.json`
  silences a false alarm; the exit code makes it usable in CI. See docs/knowledge.md "Keeping the wiki true".
- `/provenflow:feature` and `/provenflow:bug`: a wiki page is a starting point; where it and the code disagree, the
  code is right and the page is corrected in the same change.

## 0.3.0 (2026-12-09)

Security hardening and a test runner, for public use.

- **One shell parser for every shell guard** (`hooks/_shell_words.py`, `_shell_writes.py`): quotes, `$'..'`,
  escapes, subshells, `$(..)`, backticks, redirects, here-documents and here-strings, `bash -c`, `eval`, `source`,
  and wrappers (`env`, `sudo`, `xargs`, `timeout`, `nohup`, ...). It never raises and is linear in time, so a hostile
  command can no longer make a guard crash or hang (a crash made Claude Code skip the guard).
- `git-commit-gate`: also gates `merge`, `cherry-pick`, `revert`, `am`, git aliases, `git -C/-c ...` forms, script
  files, and `git commit` inside `python -c` / `node -e` / `bash <<<` and similar.
- `git-discard-guard`: also catches forced `rm`, `read-tree --reset/-u`, forced `worktree remove`,
  `checkout-index -f` and `checkout -p`, behind wrappers and `cd`.
- `approval-guard`: judges every shell write target (also `cp`, `mv`, `install`, `dd of=`, `perl -i`, `truncate`,
  `patch`, ...) and directories that contain source; paths are compared case-insensitively on macOS and Windows.
- `test-assert-guard`: also watches `NotebookEdit` and shell writes to tests; comments no longer hide an assertion.
- `leak-guard`: masks API-key shapes (GitHub, OpenAI-style, AWS, Slack, Google, GitLab, JWT, `Bearer`) and private
  key blocks; shows `~` instead of your home folder; a regex that could take minutes on a large paste is now linear.
- Every hook reads stdin as UTF-8 whatever the locale, and survives invalid input
  (`hooks/hostile-input.test.py`).
- `knowledge-setup` refuses to write into a parent repository or through a symlink.
- New: `python3 scripts/test` runs all tests; GitHub Actions run them on Linux and macOS, Python 3.9-3.13;
  `SECURITY.md`, `CONTRIBUTING.md`.

## 0.2.1 (2026-12-09)

- One approval word per language: an English project is only ever asked for `approve`, a Vietnamese project for
  `duyệt` (guard messages, the session-start rule, the post-compaction reminder, `docs/plans/README.md` written by
  setup). Either word still approves.
- `/provenflow:setup` asks the language first (English / Tiếng Việt) and runs the rest in it. Choosing graphify
  or Obsidian now installs it when missing, instead of only printing the install line.
- `report-guard` no longer blocks a report whose headings carry the colon inside the bold (`**Checked:**`,
  `**Đã kiểm:**`).
- `/provenflow:done-check` writes one heading set, the project's language's.

## 0.2.0 (2026-12-08)

- `test-assert-guard`: an edit that removes an assertion from a committed test, or adds a skip, is blocked unless
  approval is open and the plan lists that test under `## Old behaviour changed`. Editing an existing test from
  the shell (`sed -i`, `>`, `tee`) is blocked: use Edit.
- `compact-restore`: after a compaction, Claude is told again the open plan, its unticked steps and whether
  approval is open.
- `goal-reminder`: every prompt carries "a request is a goal; check the outcome".
- `/provenflow:retro`: reads the session's blocked hooks, failed commands and compactions, and proposes setup
  changes.
- Language: guards answer in English by default; `"language": "vi"` in `.claude/provenflow.json` switches to
  Vietnamese. `approve` approves like `duyệt`; `report-guard` takes **Checked**/**Not checked** or
  **Đã kiểm**/**Chưa kiểm**. The mask on screen is `[hidden]` (`[đã che]` in Vietnamese).
- Plan template: steps are `- [ ]` boxes, ticked when their test is green; new section
  `## Old behaviour changed`.

Changed: guard messages were Vietnamese in 0.1.0 and are English now unless you set `"language": "vi"`.

## 0.1.0 (2026-12-08)

First release.

- Skills: `/provenflow:setup`, `/provenflow:feature`, `/provenflow:bug`, `/provenflow:done-check`,
  `/provenflow:receiving-review`. Agents: `tracer`, `reviewer`, `runner`, `researcher`.
- Guards: approval before source edits, `commit` before `git add`/`git commit`, no lost uncommitted work, zsh slips,
  huge reads, agent transcripts, secrets on screen.
- Shared knowledge: `/provenflow:setup` lays out `docs/plans/` and `docs/wiki/` in the project repo, with optional
  graphify and Obsidian ([docs/knowledge.md](docs/knowledge.md)).
- `setup-check`: at session start, lists the files a project still needs and points to `/provenflow:setup`.
