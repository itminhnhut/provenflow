---
date: 2026-12-10
status: done
files: [hooks/_wiki.py, hooks/wiki-check, scripts/wiki-check, hooks/hooks.json, skills/done-check/SKILL.md, skills/feature/SKILL.md, skills/bug/SKILL.md]
---

# Keep `docs/wiki/` true with a script that runs by itself

## Request

"Learn from the LLM-wiki articles so that people who download the plugin can use it"; "users rarely run commands,
they focus on a feature or a fix: make it automatic"; "do not take my own project as the standard, this is for
everyone". Scope: a read-only check of `docs/wiki/`, run without the user asking. Defaults assumed: findings are
repaired by Claude, never block a commit; no stored index file (two people adding a page would conflict on merge).

## Related code

| File | Why it matters |
|---|---|
| `templates/wiki-feature.md:2-4` | the page states `updated:`, `files:`, `plans:`: the check reads these, not a guessed layout |
| `templates/wiki-feature.md:15` | pages cite `file:line`: a line past the end of a file is checkable |
| `hooks/setup-check` | the pattern of a silent-when-fine SessionStart hook |
| `hooks/_project.py:24,38` | `settings()` for `wikiIgnore`, `say()` for the two languages |
| `docs/knowledge.md` "Who sees what" | plans may be local to a clone: a missing plan is then not an error |
| `hooks/hostile-input.test.py` | every executable hook must survive hostile input |

## Research

Two articles on the "LLM wiki" pattern (read 2026-12-10): the model that writes the wiki should not be the one that
checks it; move checking to a script with no model. Prior art: `AgriciDaniel/claude-obsidian`
`claude_obsidian/lint_engine.py` (deterministic, read-only, allowlist, skips code spans; checks links between pages,
run on command). What differs here: pages are checked against the code, and the check runs by itself.

## Steps

- [x] 1. `hooks/_wiki.py`: missing, moved, line, link, stale; `wikiIgnore`; only safe characters printed.
- [x] 2. `scripts/wiki-check`: one line per finding, exit 1 on a wrong page, `--max`, `--list`.
- [x] 3. `hooks/wiki-check` at SessionStart: silent when clean, a short list for Claude, one line for the user.
- [x] 4. `done-check` step 5 runs it; `feature` and `bug` step 2: the code is right when a page disagrees.
- [x] 5. README, docs/knowledge.md, RELEASE-NOTES.

## Old behaviour changed

none

## Tests

| Behaviour | Test | Seen failing first |
|---|---|---|
| each finding kind, layouts (one `src/`, several packages, no wiki, no git), ignore list, local plans | `scripts/wiki-check.test.py` | yes, 1/19 before the script existed; the root-written link case 19/20 before its hint |
| hook: silent when clean, list and one line when not, no page text repeated, compaction, Vietnamese | `hooks/wiki-check.test.py` | yes, 0/12 |

## Not checked

Windows (CI runs Linux and macOS). Whether a page's prose is still right. A project with a very long history: the
`stale` note uses one `git log` with a 20 s limit and is skipped when that runs out.
