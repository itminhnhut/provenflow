---
description: Set provenflow up in this project — find where its source lives and how it is tested, write `.claude/provenflow.json`, and lay out the shared knowledge folders (plans, wiki; optional graphify and Obsidian). Use once after installing the plugin, when a new teammate joins, or when the approval guard blocks the wrong files.
---

# Setup

Reply in the user's language, in plain words.

1. List the tracked folders (`git ls-files`) and read the README and package scripts.
2. Decide which folders hold source (the code that must wait for `approve`). Tests, docs and config are not source.
3. Ask which language the guards and reports should use: English (default) or Vietnamese. Then write
   `.claude/provenflow.json` (skip if it exists and is right), with globs relative to the project root:

   ```json
   { "source": ["server/*", "web/src/*"], "language": "en" }
   ```

   Without this file the guard treats any `src/`, `lib/` or `app/` folder as source, and speaks English.
   `"language": "vi"` switches guard messages and report headings to Vietnamese. The approval word works in both:
   `approve` or `duyệt`.
4. **Knowledge.** Plans go to `docs/plans/`, lasting pages to `docs/wiki/features/` and `docs/wiki/research/`, so
   every teammate's Claude reads what the others learned. Ask once, in one message:
   - plans shared with the team through git (default), or kept on this machine only;
   - graphify (a local code map; `command -v graphify` says whether it is installed);
   - Obsidian (a viewer for `docs/`).

   Show the plan of changes first, then run it:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/knowledge-setup" . --dry-run [--plans local] [--graphify] [--obsidian]
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/knowledge-setup" . [--plans local] [--graphify] [--obsidian]
   ```

   It never overwrites a file. Templates for plans and wiki pages: `${CLAUDE_PLUGIN_ROOT}/templates/`.
5. **graphify**, if chosen. Not installed → give the install line and stop this step:
   `uv tool install 'graphifyy[mcp]'` (`[mcp]` is needed by `graphify affected`). Installed → with the user's yes,
   run `graphify update .` (code only, no API key) and offer `graphify hook install` (rebuilds after each commit;
   it also adds a `.gitattributes` line). Never run graphify on docs or images: that sends them to an LLM provider.
6. **Obsidian**, if chosen: tell the user to open the `docs/` folder as a vault (Obsidian → Open folder as vault).
7. Tell the user: which folders are protected, what was created, and the commands that run tests, type check and
   lint. Offer to note those commands in the project's `CLAUDE.md`; write them only if the user agrees.
