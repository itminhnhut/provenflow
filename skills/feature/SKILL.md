---
description: Plan and build a new feature or a change of behaviour — read the related code, write a short plan, get the user's approval, build it test first. Use when the user asks for something new or different (not a bug fix).
argument-hint: "[what to build]"
---

# Feature: $ARGUMENTS

Reply in the user's language, in plain words. A request is a goal: done means the result was observed.
Source files do not change before the user sends the approval word the session start names (`approve`; `duyệt` in a Vietnamese project). Tests and the plan may be written before that.

1. **Request.** Restate it and its scope in one sentence. Fill gaps from the code and docs first. Ask only what they
   cannot answer, once, in one batch.
2. **Related code.** Read every file the change reaches: importers, tests, configs, docs that name it. First read
   what the team already knows: the plans and wiki pages that name those files (`grep -rl <FileName> docs/plans
   docs/wiki`), and `docs/wiki/features/` for the feature (`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/wiki-check" .
   --list` prints every page with its title). A page is a starting point: where it and the code disagree, the code
   is right and the page is corrected in this change. With `graphify-out/graph.json` present, `graphify affected
   "<path>" --depth 1` and `graphify explain "<exact name>"` give starting points; `git grep` decides the importer
   list (the graph misses mocks and dynamic imports). No `graphify query` for broad questions.
3. **Pattern.** Find how the repo already does this kind of thing and follow it. Cite `file:line`.
4. **Research.** For a library or tool, read its own documentation for the installed version. A
   `docs/wiki/research/<topic>.md` page for that version is reused, not redone; new findings update it (template:
   `${CLAUDE_PLUGIN_ROOT}/templates/wiki-research.md`). Note URL and version.
5. **Plan.** Write `docs/plans/YYYY-MM-DD-<name>.md` (template: `${CLAUDE_PLUGIN_ROOT}/templates/plan.md`): the
   request and scope, the defaults you assumed, the files to change, the steps as `- [ ]` boxes, the test for each
   behaviour, the existing tests whose assertions change (`## Old behaviour changed`, or `none`), and what will not
   be checked. Library questions go to the `researcher` agent. A plan that touches more than a few
   files gets one pass by the `reviewer` agent.
6. **Approval.** Show the plan in a few lines, name its path, end with: type
   the approval word the session start names (`approve`; `duyệt` in a Vietnamese project), only that word. Stop. Only that word approves: not "ok", not silence. A plan that changes later needs it again.
7. **Build.** For each behaviour: write the test, run it and see it fail for the expected reason, change the code,
   see it pass, then tick the step in the plan. Fix the cause; never add a guard, retry or test tweak that only
   hides a symptom. An old test that disagrees with the change is evidence against the change, not a test to edit.
8. **Finish** with the `done-check` skill. Commit only when the user's message starts a line with `commit`.
