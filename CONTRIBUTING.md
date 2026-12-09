# Contributing

Thanks for helping. The project is small on purpose: Python standard library only, no build step, one file per job.

## Run the tests

```
python3 scripts/test            # every *.test.py under hooks/, scripts/ and skills/
python3 scripts/test leak       # only files whose name contains "leak"
```

It needs Python 3.9 or newer, `git` and `zsh` (one test runs a real zsh; it is skipped when zsh is missing). CI runs it on Linux and macOS, Python 3.9 to 3.13.

## Changing a hook

1. **Write the test first and watch it fail.** Add a case to the hook's `*.test.py` that shows the mistake being
   let through (or the good command wrongly blocked). Run it and see it red.
2. Fix the cause in the hook. No special cases that hide the symptom.
3. Run `python3 scripts/test`; everything must be green, including `hooks/hostile-input.test.py`.
4. Add a line to [RELEASE-NOTES.md](RELEASE-NOTES.md) under the next version.

Rules a hook must keep (the tests enforce most of them):

- Never raise and never loop on bad input: read stdin with `read_payload()` from `hooks/_project.py`, and keep
  parsers linear (no nested quantifiers in regexes).
- A guard denies with exit code 2 or `hookSpecificOutput.permissionDecision`, and says what to do instead.
- Shell commands are parsed with `hooks/_shell_words.py`, not with regexes over the raw string.
- No network, no third-party packages, nothing written outside the project except the temp cache in `_secrets.py`.
- Messages go through `say()` in `hooks/_project.py`, so English and Vietnamese both work.

## Pull requests

- One topic per pull request; say what the user sees go wrong and how the test shows it.
- Keep files small (the largest is about 200 lines); split by responsibility.
- Behaviour that is deliberately not covered goes in the "Known limits" list of [SECURITY.md](SECURITY.md).

## Security issues

Do not open a public issue for a way around a guard; see [SECURITY.md](SECURITY.md).
