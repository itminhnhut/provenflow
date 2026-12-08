---
description: Look back at one session and propose changes to the project's Claude setup (`CLAUDE.md`, `.claude/rules/`, `.claude/settings.json`) that would have prevented its stumbles — blocked hooks, failed commands, repeated slips, compactions. The fork proposes only; the main session then applies pointers and checks and asks only before loosening a guard. Use at the end of a task or when the user asks what went wrong in a session.
argument-hint: "[session-id]"
context: fork
background: false
---

# Retro

A stumble that is only remembered happens again next session. Turn it into a pointer, a check or a cut, or into
nothing when nothing is worth changing.

Steps 1–4 run in a context of their own (`context: fork`): the conversation is not visible here, the digest is the
only record of the session, and the last message is all the caller receives. Step 5 belongs to the main session.
Write in the language set in `.claude/provenflow.json` (`"language": "vi"` → Vietnamese, else English).

## The steps

1. **Record.** Run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/retro/session-digest <id>`. `<id>` is the first argument
   ("$ARGUMENTS"), or `${CLAUDE_SESSION_ID}` when there is none. Read only its output, not the transcript. Exit
   ≠ 0 → write `Lessons: digest failed: <stderr>` and stop; never say "no stumbles" when the digest did not run.
   Also read the lines of `.claude/CHANGELOG.md` (if any) naming this session: a stumble already fixed is not a
   candidate again.
2. **Candidates.** Put each stumble in one group:
   - pointer — a line in `CLAUDE.md` or `.claude/rules/` that sends the next session to the right file or command;
   - check — a hook, a lint rule, a contract test;
   - reviewer rule — a line the `reviewer` agent checks, for a judgement mistake;
   - trim — an always-loaded file grown too long;
   - costly tool use — whole-file reads, repeated runs;
   - no-op sentence — a rule nobody can act on;
   - missing information — the session had to ask or guess;
   - **prune** — a hook or rule that blocked something it should have let through, or a hook that crashed.

   Mechanical mistakes → check. Judgement mistakes → reviewer rule.
3. **Trace.** Drop every candidate that does not point to an `L<n>` in the digest. Then read what each `L<n>`
   says (the digest line, or that one transcript line through `sed -n '<n>p'`, the only exception to step 1) and
   check the cause the proposal assumes. A candidate still marked "verify first" is not reported.
4. **Report** under **Lessons** (**Rút kinh nghiệm** in Vietnamese): at most 5 candidates, most severe first,
   numbered. Each one: the stumble (quoted, with its `L<n>`) → the proposal → the file it would change. None left →
   `Lessons: nothing worth changing`. Change nothing in this step. The report is the whole last message.
5. **Apply** (the main session, which reads this step from this file). A pointer or a check is applied at once,
   without asking: a hook change gets its case in the hook's test, run red, then green; then one line in
   `.claude/CHANGELOG.md` (create it if missing) naming the session. The report says what was applied. Two kinds
   wait for the user's number: a **prune** (it loosens a guard) and anything that reaches source code. A prune of a
   provenflow hook itself is proposed as an issue for the provenflow repo, with the `L<n>` evidence; it is not
   filed without the user's word.
