---
date: YYYY-MM-DD
status: draft        # draft → approved (after the user's approval word) → done
files: []            # paths this plan changes, so a later grep finds it
---

# <What changes, in one line>

## Request

The user's words, then the scope in one sentence. Defaults assumed where the request was silent.

## Related code

| File | Why it matters |
|---|---|
| `path/file.ext:line` | importer / test / config that names it |

## Research

`docs/wiki/research/<topic>.md` pages used or written, with the installed version.

## Steps

Tick a step (`- [x]`) when its test is green. After a compaction, Claude is told the unticked ones.

- [ ] 1. One behaviour per step.

## Old behaviour changed

Existing tests whose assertions this plan changes or removes. A test not listed here cannot lose an assertion
(`test-assert-guard`). None → write `none`.

| Test file | Asserted | Will assert | Why |
|---|---|---|---|

## Tests

| Behaviour | Test | Seen failing first |
|---|---|---|

## Not checked

What will not be run, and why.
