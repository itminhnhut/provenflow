---
description: Set provenflow up in this project — find where its source lives and how it is tested, write `.claude/provenflow.json`, and lay out the shared knowledge folders (plans, wiki; optional graphify and Obsidian). Use once after installing the plugin, when a new teammate joins, or when the approval guard blocks the wrong files.
---

# Setup

1. **Language first.** `.claude/provenflow.json` already sets `"language"` → use it. Otherwise ask this, alone,
   before anything else: "Language for provenflow / Ngôn ngữ: **English** or **Tiếng Việt**?" (English if no
   answer). From then on every question and reply of this setup is in that language, in plain words, and the
   approval word is `approve` (English) or `duyệt` (Tiếng Việt); never name the other one.
2. List the tracked folders (`git ls-files`) and read the README and package scripts.
3. Decide which folders hold source (the code that must wait for approval). Tests, docs and config are not source.
4. Write `.claude/provenflow.json` with the language of step 1 (skip if it exists and is right), with globs
   relative to the project root:

   ```json
   { "source": ["server/*", "web/src/*"], "language": "en" }
   ```

   Without this file the guard treats any `src/`, `lib/` or `app/` folder as source, and speaks English.
   `"language": "vi"` switches guard messages, report headings and the approval word (`duyệt`) to Vietnamese.
5. **Knowledge.** Plans go to `docs/plans/`, lasting pages to `docs/wiki/features/` and `docs/wiki/research/`, so
   every teammate's Claude reads what the others learned. Ask once, in one message:
   - plans shared with the team through git (default), or kept on this machine only;
   - graphify (a local code map): say whether this machine has it (`command -v graphify`); yes installs it if missing;
   - Obsidian (an app to read `docs/`): say whether this machine has it (step 7); yes installs it if missing.

   Show the plan of changes first, then run it:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/knowledge-setup" . --dry-run [--plans local] [--graphify] [--obsidian]
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/knowledge-setup" . [--plans local] [--graphify] [--obsidian]
   ```

   It never overwrites a file. Templates for plans and wiki pages: `${CLAUDE_PLUGIN_ROOT}/templates/`.
6. **graphify**, if chosen (the yes of step 5 covers installing it; still say the exact command and package before
   running it):
   - missing → install it: `uv tool install 'graphifyy[mcp]'` (`graphifyy`, two y's, is graphify's real PyPI name;
     `[mcp]` is needed by `graphify affected`); no `uv` →
     `pipx install 'graphifyy[mcp]'`; neither → give the uv install page (https://docs.astral.sh/uv/) and stop this
     step. Then `command -v graphify` again; still missing → name the folder to add to PATH (`uv tool dir --bin`).
   - then run `graphify update .` (code only, no API key) and offer `graphify hook install` (rebuilds after each
     commit; it also adds a `.gitattributes` line). Never run graphify on docs or images: that sends them to an LLM
     provider.
7. **Obsidian**, if chosen (the yes of step 5 covers installing it). Installed: macOS `/Applications/Obsidian.app`,
   Windows `winget list --id Obsidian.Obsidian`, Linux `flatpak info md.obsidian.Obsidian` or `command -v obsidian`.
   Missing → install: macOS `brew install --cask obsidian`, Windows `winget install -e --id Obsidian.Obsidian`,
   Linux `flatpak install -y flathub md.obsidian.Obsidian`; that tool missing → give https://obsidian.md/download.
   Then tell the user to open the `docs/` folder as a vault (Obsidian → Open folder as vault).
8. Tell the user: the approval word (`approve` or `duyệt`, by step 1), which folders are protected, what was
   created, and the commands that run tests, type check and lint. Offer to note those commands in the project's
   `CLAUDE.md`; write them only if the user agrees.
