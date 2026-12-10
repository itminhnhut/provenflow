---
description: Fix a bug the careful way — reproduce it with a failing test, trace it to the cause line, get the user's approval, fix the cause, prove the test passes. Use when something is broken, wrong or regressed.
argument-hint: "[symptom]"
---

# Bug: $ARGUMENTS

Reply in the user's language, in plain words. A cause is a line of code, not a theory.

1. **Symptom.** Say it as the user sees it: do X, Y goes wrong. Note when it last worked, if known.
2. **Related code.** Read what the symptom reaches, including tests and callers. Earlier plans and wiki pages that
   name those files come first (`grep -rl <FileName> docs/plans docs/wiki`). A page is a starting point: where it
   and the code disagree, the code is right and the page is corrected with the fix. With `graphify-out/graph.json`
   present, `graphify affected "<name or path>" --depth 1` finds callers; `git grep` confirms them.
3. **Failing test.** Write a test that fails because of this bug. Run it and keep the output. Change one thing at a
   time while reproducing.
4. **Root cause.** Send the `tracer` agent, then check the lines it cites. Trace from the failing test to one
   `file:line`. State why that line causes the failure, and one
   check that would prove you wrong. Not found → say so; do not guess.
5. **Approval.** Report in a few lines: the bug, the failing test, the cause `file:line`, the fix. End with: type
   the approval word the session start names (`approve`; `duyệt` in a Vietnamese project), only that word. Stop. Source does not change before that word. A fix that changes
   what an existing test asserts first writes a plan in `docs/plans/` that lists that test under
   `## Old behaviour changed` (template: `${CLAUDE_PLUGIN_ROOT}/templates/plan.md`).
6. **Fix the cause** at that line. Never a guard, retry, flag or test change that hides the symptom. A fix larger
   than approved → propose it and wait.
7. **Finish** with the `done-check` skill.

The bug comes back after a fix → the earlier cause was wrong or incomplete. Return to step 4 with that evidence.
