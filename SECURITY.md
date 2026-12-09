# Security

## What provenflow is, and is not

provenflow's hooks are **guardrails against mistakes**: an agent about to commit without being asked, discard
uncommitted work, edit source before a plan is approved, print a secret, or weaken a test. They are **not a
sandbox**. A user or an agent set on getting around them can; removing the plugin removes them.

Hooks run on your machine, as you, with your permissions. They read the JSON Claude Code sends them and answer
allow or deny. They make no network calls and send nothing anywhere. The one file they cache is a list of `.env`
file *paths* (never contents) in your temp folder, for 60 seconds.

## Design rules the hooks keep

- **Fail open on a crash**: Claude Code ignores a hook that crashes or times out, so a guard that raised would
  silently stop guarding. Parsers are therefore written to never raise and to run in linear time; the test
  `hooks/hostile-input.test.py` feeds every hook invalid UTF-8, deeply nested JSON and multi-megabyte commands
  (very long words, separators, open quotes) and requires an exit of 0 or 2 in under 5 seconds.
- **Shell understood, not pattern-matched**: the shell guards share one tokenizer (`hooks/_shell_words.py`) that
  handles quotes, `$'..'`, escapes, `;`/`&&`/`|`/`&`, subshells, `$(...)`, backticks, redirects, here-documents and
  here-strings, `bash -c`, `eval`, and wrappers (`env`, `sudo`, `xargs`, `timeout`, `nohup`, ...).
- **No secrets are kept**: `leak-guard` masks values on screen; it never writes them anywhere.

## Known limits

These are not bugs we will fix; they are the edge of what a hook that only sees a command string can know.

- A **program that writes files itself** (a script, `python -c`, `node -e`, a build tool) is not seen by
  `approval-guard`; only the shell's own writes (redirects, `tee`, `sed -i`, `cp`, `mv`, `rm`, ...) are.
  `git-commit-gate` does look inside interpreter one-liners and script files for a `git commit`, but code that
  builds the command at run time (`"comm" + "it"`) is invisible to it.
- Shell variables set in an earlier command are not tracked across separate tool calls.
- `leak-guard` masks known shapes of secrets (API-key prefixes, JWTs, private-key blocks, `KEY=value` pairs,
  `.env` values). A secret in an unknown shape is shown.
- Guards stop at depth 4 of nested `bash -c` / `eval` / sourced scripts.

## Reporting a vulnerability

Please report privately through GitHub: **Security → Report a vulnerability** on
https://github.com/itminhnhut/provenflow/security/advisories/new. Do not open a public issue for a bypass that
is not yet fixed.

What helps: the exact tool call JSON (or command) that gets through, which hook you expected to stop it, and
your Python and OS versions. A bypass of a guardrail is in scope when the command is an ordinary mistake an
agent could plausibly make; a bypass that needs deliberate obfuscation is a known limit (above) unless it is
cheap and common.

You can expect a first reply within a week. Fixes ship as a patch release with a line in
[RELEASE-NOTES.md](RELEASE-NOTES.md), crediting you if you wish.

## Supported versions

The latest release only.
