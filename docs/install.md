# Install, update, remove

Needs Claude Code, `git` and `python3`. Guards answer in English, or in Vietnamese with `"language": "vi"` in
`.claude/provenflow.json`.

## For yourself

In a Claude Code session (v2.1.275 or later):

```
/plugin install provenflow --marketplace itminhnhut/provenflow
```

From your shell (v2.1.292 or later):

```
claude plugin install provenflow --marketplace itminhnhut/provenflow
```

Older versions:

```
/plugin marketplace add itminhnhut/provenflow
/plugin install provenflow@provenflow
```

Pick **user scope** to have it in every project on this machine.

## For a team

Pick **project scope**: the entry goes into the repo's `.claude/settings.json`; commit it. That turns the plugin on
for everyone but does not download it: each teammate runs this once per clone:

```
claude plugin install provenflow --marketplace itminhnhut/provenflow --scope project
```

Then each teammate runs `/provenflow:setup` once. It only creates what is missing, so it is safe to run again.

## Try a local copy

```
git clone https://github.com/itminhnhut/provenflow
claude --plugin-dir ./provenflow
```

## Update

Auto-update is off for this marketplace by default. Turn it on in `/plugin` → **Marketplaces** → provenflow, or
update by hand: `/plugin` → **Installed** → provenflow → **Update now**, or `claude plugin update provenflow@provenflow`.
After `Plugin updated`, run `/reload-plugins`. What changed: [RELEASE-NOTES.md](../RELEASE-NOTES.md).

## Remove

`/plugin uninstall provenflow`, or `claude plugin uninstall provenflow@provenflow`. Your plans and wiki in `docs/`
stay; they are your files.

## Check it works

Open a session in a git project that is not set up yet: a message lists the missing files and says to run
`/provenflow:setup`. After setup, the message is gone. `/provenflow:setup` should be listed when you type
`/provenflow`. Edit a file under `src/` without sending `approve` first: `approval-guard` blocks it.

Sources (read 2026-12-08): code.claude.com/docs/en/discover-plugins ("Add a marketplace and install in one command",
"Choose an install scope", auto-update).
