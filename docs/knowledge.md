# A knowledge base the whole team shares

Every Claude session starts empty. What one teammate's Claude learned (why a file is the way it is, what a library
really does at the installed version) is lost unless it is written down where the next session looks. provenflow
writes it as Markdown in the project's own repo, so git shares and reviews it like code.

```
docs/
  plans/            one file per change, written before the code, approved with the approval word
  wiki/features/    one page per feature: how it works now
  wiki/research/    one page per library, tool or spec: quotes from primary sources, with the version
```

`/provenflow:setup` creates these folders. The skills then:

- read the plans and wiki pages that name a file before changing it (`/feature`, `/bug` step 2);
- reuse a research page for the installed version instead of researching again, and update it (`/feature` step 4);
- write the feature page when the work is done (`/done-check`).

Nothing else is needed: no server, no account. Obsidian and graphify below are optional.

## Who sees what

| Choice | Effect |
|---|---|
| Plans shared (default) | `docs/plans/` is committed; teammates see plans in pull requests |
| Plans local (`--plans local`) | `docs/plans/` goes to `.git/info/exclude` on your clone only; the wiki is still shared |

Plans and wiki pages hold file names and design notes. In a public repo they are public.

## Obsidian (optional viewer)

`/provenflow:setup` installs it when you choose it and it is missing (macOS `brew install --cask obsidian`, Windows
`winget install -e --id Obsidian.Obsidian`, Linux `flatpak install flathub md.obsidian.Obsidian`). Open the `docs/`
folder as a vault (Obsidian → **Open folder as vault**). You get links, backlinks, search and the
graph view over plans and wiki pages. Obsidian is "free for all purposes, including personal, commercial, and
non-profit use" (obsidian.md/license).

- `--obsidian` adds `docs/.obsidian/workspace*.json` to `.gitignore`: those hold each person's open tabs. The rest of
  `.obsidian/` (core plugin choices, appearance) may be committed so everyone gets the same setup.
- Sharing goes through git, like the code. **Obsidian Sync** shared vaults are not needed and cost per person: "All
  collaborators must have an active Sync subscription", and "Obsidian does not yet support collaborative live editing
  on the same file" (Obsidian help, "Collaborate on a shared vault").
- The community plugin **Obsidian Git** can pull and push from inside Obsidian on desktop, for teammates who do not
  use git. Not on phones: its README says "Mobile users: The plugin is **highly unstable**."

## graphify (optional code map)

[graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0) builds a graph of the code: who calls what, who
imports what. The skills use it for starting points; `git grep` still decides the final list.

```
uv tool install 'graphifyy[mcp]'      # or pipx; Python 3.11.5+; [mcp] is needed by `graphify affected`
graphify update .                     # build or refresh the graph, code only
graphify hook install                 # optional: rebuild after each commit (also adds a .gitattributes line)
```

- **Nothing leaves your machine** for code: "Code is parsed on your machine with no API key" (graphify docs,
  quickstart). Docs, papers and images would go through an LLM provider, so `--graphify` writes a `.graphifyignore`
  that keeps `docs/` and `*.md` out of the graph.
- **Each person builds their own graph** (default): `--graphify` adds `graphify-out/` to `.gitignore`. The graph comes
  from the code everyone already has, and a refresh takes seconds.
- **Committing the graph** is possible when the team wants new clones to start with it: graphify's cookbook
  "Share a code graph with your team" commits only `graphify-out/graph.json` with a union merge driver, and uses a
  pre-commit hook instead of `hook install` (which "leaves the rebuilt graph as an uncommitted change"). "Review the
  graph before the first commit. It holds names and paths taken from your source."

What the skills ask of it, and why:

| Command | Used for | Not used for |
|---|---|---|
| `graphify affected "<path or name>" --depth 1` | who imports or calls this | the final importer list: it misses mocks and dynamic imports, `git grep` confirms |
| `graphify explain "<exact name>"` | one symbol and its neighbours | |
| `graphify query "<question>"` | — | broad questions: start nodes are picked by keyword, answers drift to helpers |

These limits were measured on a TypeScript repo of about 1 900 files (graphify 0.9.118): `affected` found 94 % of the
importers `git grep` found; every miss was a mock or a dynamic import.

Exporting the graph into the Obsidian vault is left out on purpose: on that repo the full graph became 13 235 notes
(57 MB) and opening the vault froze the machine.

## Several projects, one team

Each project keeps its own `docs/wiki/`. Research about a shared library can be copied between projects; a page
records its version, so an old copy is easy to spot.

Sources (read 2026-12-08): obsidian.md/license; Obsidian help "Collaborate on a shared vault"; Vinzent03/obsidian-git
README (2.44.0); docs.graphify.com quickstart and cookbook "shared-team-graph"; graphify 0.9.118 package metadata. Install ids (read 2026-12-09): obsidian.md/help/install (flatpak
`md.obsidian.Obsidian`), winstall.app (winget `Obsidian.Obsidian`), `brew info --cask obsidian`.
