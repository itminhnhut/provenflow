# Install docs, setup files and a shared knowledge base (graphify, Obsidian)

## Request

The owner (2026-12-08): publish provenflow at `github.com/itminhnhut/provenflow`; write the install and setup docs;
people want graphify and Obsidian, ideally as one knowledge base shared by everyone who works on a project; ship the
setup files that make it right. Work in parts.

## Decisions

| Question | Decision | Why (source) |
|---|---|---|
| Where the shared knowledge lives | Markdown in the project's git repo: `docs/plans/`, `docs/wiki/features/`, `docs/wiki/research/` | git already syncs and reviews it for every developer, free; any editor reads it |
| Obsidian | Optional viewer: open `docs/` as a vault. Ignore `docs/.obsidian/workspace*.json` | free for commercial use (obsidian.md/license: "free for all purposes, including personal, commercial"); `workspace.json` holds one person's open tabs (seen in a real vault) |
| Obsidian Sync shared vault | Not used; mentioned for people without git | "All collaborators must have an active Sync subscription" ($4/user/month annual); "does not yet support collaborative live editing" |
| Obsidian Git plugin | Mentioned for desktop only | its README: "Mobile users: The plugin is **highly unstable**" |
| graphify | Optional; code graph only, built on each machine (`graphify-out/` ignored) | "Code is parsed on your machine with no API key" (docs.graphify.com quickstart); a rebuild is seconds |
| Committing `graph.json` for a team | Documented as an option, not the default | graphify cookbook "shared-team-graph": needs the union merge driver and a pre-commit hook instead of `hook install`'s post-commit; "It holds names and paths taken from your source" |
| graphify docs/images pass | Not used; `.graphifyignore` keeps docs out | docs, papers and images go through an LLM provider with an API key |
| graphify → Obsidian export | Not shipped | measured on a 1 900-file repo: the full graph was 13 235 notes, 57 MB and froze Obsidian |
| How skills use graphify | `affected "<path>" --depth 1` and `explain "<exact name>"` as starting points; `git grep` decides importers; no `query` for broad questions | measured: `affected` found 93.7 % of importers, missed `vi.mock`/`import()`; `query` picked start nodes by keyword |
| Plans private to one person | `--plans local` adds `docs/plans/` to `.git/info/exclude` | a per-person choice, so not `.gitignore` |
| Setup | `scripts/knowledge-setup`, a Python script the `setup` skill runs; never overwrites a file | deterministic, testable; `${CLAUDE_PLUGIN_ROOT}` resolves in skill bodies (plugins-reference "Where each variable resolves") |
| Install | `/plugin marketplace add itminhnhut/provenflow` then `/plugin install provenflow@provenflow`; one-step form on v2.1.275+ | code.claude.com discover-plugins |

## Steps

1. `scripts/knowledge-setup` + `scripts/knowledge-setup.test.py` (failing first).
2. `templates/`: `plan.md`, `wiki-feature.md`, `wiki-research.md`, `graphifyignore`.
3. Skills: `setup` runs the script; `feature`/`bug` step 2 use graphify when present and read earlier plans and wiki
   pages; `feature` step 4 reuses or writes a research page; `done-check` writes the feature page; `researcher` and
   `tracer` agents read the wiki first.
4. Docs: `README.md` (install line, short), `docs/install.md`, `docs/knowledge.md`.
5. Checks: all `*.test.py`, `claude plugin validate`, the script on a scratch git repo.

## Tests

| Behaviour | Test |
|---|---|
| creates the wiki folders with an index, once | `knowledge-setup.test.py` |
| never overwrites an existing file | same |
| `--plans local` writes `.git/info/exclude`, not `.gitignore` | same |
| `--graphify` writes `.graphifyignore` and ignores `graphify-out/` | same |
| `--obsidian` ignores `docs/.obsidian/workspace*.json` | same |
| a second run changes nothing | same |
| `--dry-run` writes nothing | same |
| outside a git repo → exit 2 with a message | same |

## Not checked

- A real Claude Code session running `/provenflow:setup` end to end (needs an interactive session).
- Obsidian on mobile, Obsidian Sync.
