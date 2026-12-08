# Release notes

After an update, run `/reload-plugins`. How to update: [docs/install.md](docs/install.md#update).

## 0.1.0 (2026-12-08)

First release.

- Skills: `/provenflow:setup`, `/provenflow:feature`, `/provenflow:bug`, `/provenflow:done-check`,
  `/provenflow:receiving-review`. Agents: `tracer`, `reviewer`, `runner`, `researcher`.
- Guards: approval before source edits, `commit` before `git add`/`git commit`, no lost uncommitted work, zsh slips,
  huge reads, agent transcripts, secrets on screen.
- Shared knowledge: `/provenflow:setup` lays out `docs/plans/` and `docs/wiki/` in the project repo, with optional
  graphify and Obsidian ([docs/knowledge.md](docs/knowledge.md)).
- `setup-check`: at session start, lists the files a project still needs and points to `/provenflow:setup`.
