---
description: Check finished work before reporting it — re-read the diff, run the project's checks, compare failing tests, then report with evidence. Use before saying a task is done or asking the user for `commit`.
---

# Done check

The user must not be the one who finds what a careful second look would have found.

1. **Request.** Re-read the original request. The report's first line says whether it is reached, with the number or
   run that shows it, or why not.
2. **Diff.** `git status` and `git diff`. Every changed branch is right, no removed name is still used, no assertion,
   expected value or timeout got looser, no test got skipped. Leave other people's changes alone.
3. **Checks.** Run the project's tests, type check and lint, as its README or package scripts name them (long
   output → the `runner` agent). Compare failing test names with the ones from before the change: a new name is a new
   failure.
4. **Review once** when source changed: the `reviewer` agent, then the `receiving-review` skill on its findings.
5. **Knowledge** (when `docs/wiki/` exists): a finished feature writes or updates `docs/wiki/features/<name>.md`
   (template: `${CLAUDE_PLUGIN_ROOT}/templates/wiki-feature.md`), saying how it works now; the plan's `status`
   becomes `done`. A bug whose cause teaches a rule adds that rule, with its test, to the feature page. Then run
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wiki-check" .` and repair what it lists before the report: `moved` →
   write the new path; `missing`, `line`, `link` → read the code and rewrite or remove that part; `stale` → read
   the page against the code, correct it, set `updated:`. A false alarm goes into `wikiIgnore` in
   `.claude/provenflow.json`, with a word to the user.
6. **Report**, in the user's language. Headings and the last line follow `.claude/provenflow.json`: English by
   default, Vietnamese (**Đã kiểm**, **Chưa kiểm**, "gõ `commit` để commit") when it has `"language": "vi"`; use
   one set only:
   - the result, first line;
   - **Checked**: each command and its real result;
   - **Not checked**: what was not run and why, or `none` with the reason;
   - then, only if the user may want it: type `commit` to commit.
7. **Retro**, optional: when the session stumbled (a blocked hook, a failed command, a compaction), the `retro`
   skill proposes setup changes that would have prevented it.

A check that was not run is listed under **Not checked**. It is never implied to have passed.
