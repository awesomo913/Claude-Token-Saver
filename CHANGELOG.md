# Changelog

## 5.0.0 — 2026-09-30

**New**
- `pip install` from GitHub gives a `token-saver` command that runs on Windows,
  macOS and Linux with one dependency (`tiktoken`). The desktop app's packages
  are now optional.
- `token-saver search <project> "<words>" [--source]` searches from the
  terminal. It was previously only available in the Windows app.
- Reproducible benchmark: `python benchmarks/run.py` (pinned public projects,
  per-query results in `benchmarks/results/`).
- Tests run on Windows, macOS and Linux on every push.

**Fixed**
- `bootstrap` and `prep` overwrote Claude Code's own `MEMORY.md` for the
  project, erasing its memory index. Token Saver now manages only a marked
  section of that file.
- `clean` left memory files behind in `~/.claude/projects/`, deleted
  hand-written `session_notes.md`, and crashed partway through if a file was
  open in another program.
- Search ranked a function called `get` above `get_environ_proxies` for the
  query "get environ proxies". Matching the whole name now counts for much
  more. Right-block-first by name went from 19–38% to 64–85% on the benchmark.
- `prep` redid all its work on the run after every change, because it saved
  its file snapshot before rewriting `CLAUDE.md`.
- Dependencies listed in both `requirements.txt` and `pyproject.toml` showed up
  twice in `CLAUDE.md`.
- Falling back to approximate token counts (no `tiktoken`) is now a visible
  warning instead of silent.

**Removed**
- Unrelated browser-automation code (FreeCoder / gemini_coder) that had been
  bundled in this repository.
- Committed output of running the tool on itself, and build files with local
  paths.
- Earlier performance claims that could not be reproduced (moved to
  `docs/history/`).
