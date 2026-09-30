# Claude Token Saver — Tutorial
**Last updated:** 2026-09-30 (version 4.5.0)

---

## 1. Quickstart

Install the command-line tool (Windows, macOS, or Linux — it's plain Python, only dependency is `tiktoken`):

```bash
pipx install git+https://github.com/awesomo913/Claude-Token-Saver.git
# or: uv tool install git+https://github.com/awesomo913/Claude-Token-Saver.git
```

Try a search on any project you have locally:

```bash
token-saver search path/to/project "parse header links" --source
```

If it worked, you'll see one line per matching function/class (file, line number, name, kind, estimated token count, score), and — because of `--source` — the actual code of each match printed below it, ready to copy into a chat with Claude.

What now? Read the Feature Walkthrough below for `bootstrap`, `prep`, and `clean`, or jump to Recipes for ways to wire this into your normal workflow.

---

## 2. Feature Walkthrough

### `search` — find code by plain description
**What it does:** Scans a project, then ranks its functions/classes/methods against your query and prints the best matches.
**When to use it:** You know roughly what a piece of code does but not its exact name or file — "get environ proxies", "load config", "parse header links".
**How to do it:**
```bash
token-saver search path/to/project "your query" -n 10 --source
```
- `-n/--limit` — how many results to print (default 5).
- `--source` — also print each match's code in a fenced block.
**Example:**
```
$ token-saver search ./requests "get environ proxies"
src/requests/utils.py:873  get_environ_proxies (function, ~69 tokens, score 115)
tests/test_utils.py:220  TestGetEnvironProxies (class, ~556 tokens, score 77)
```
**Gotchas:** Exits with code 1 and prints "No matches for ..." to stderr if nothing scores high enough — useful for scripting. Misspelled project-specific names (not common English words) may not be corrected; see Troubleshooting.

### `bootstrap` — first-time setup for a project
**What it does:** Full scan of a project, then writes `CLAUDE.md`, memory reference files, and a snippet library so Claude Code loads project context automatically at session start.
**When to use it:** Once, when you start using Token Saver on a project.
**How to do it:**
```bash
token-saver bootstrap path/to/project
```
Flags: `--no-claude-md`, `--no-memory`, `--no-snippets` skip that output; `--dry-run` analyzes and prints a report without writing anything.
**What it writes:**

| Where | What |
|---|---|
| `CLAUDE.md` | Project overview inside `<!-- claude-backend:generated -->` markers. Anything you wrote outside the markers is kept. |
| `.claude/memory/` and `~/.claude/projects/<project>/memory/` | Reference files (architecture, patterns, utilities, conventions, and a hot-functions list when session history exists). In `MEMORY.md`, only Token Saver's own marked section is rewritten — Claude Code's own memory entries are left alone. |
| `.claude/snippets/` | One file per reusable code block, plus an `INDEX.md`. |

**Gotchas:** Running `bootstrap` again is safe — it merges into `CLAUDE.md`/`MEMORY.md` rather than clobbering them (there's a test for this: re-running bootstrap twice keeps hand-written text and the marker block appears exactly once).

### `prep` — refresh only what changed
**What it does:** Re-scans a project and regenerates only the outputs whose source changed since the last `prep`, using saved file hashes.
**When to use it:** Routinely, e.g. from an automated hook — cheap enough to run every session.
**How to do it:**
```bash
token-saver prep path/to/project
token-saver prep path/to/project --force    # ignore the change check, regenerate everything
token-saver prep path/to/project --quiet    # no stdout (for hook use)
```
**Gotchas:** If nothing changed since the last `prep`, it skips regeneration entirely and reports `"updated": 0`.

### `clean` — remove everything Token Saver generated
**What it does:** Deletes the generated `CLAUDE.md` section, the memory files it wrote (in both the project and the `~/.claude/projects/<project>/memory/` copy), the snippet library, and the manifest.
**When to use it:** Uninstalling Token Saver from a project, or resetting.
**How to do it:**
```bash
token-saver clean path/to/project --yes
```
Without `--yes` it asks for confirmation first.
**Gotchas:** It only removes files it generated — hand-written content outside the `CLAUDE.md` markers, and any other file in your memory directory (e.g. `session_notes.md`), is left alone.

### Other commands
`scan` prints an analysis report without writing anything. `status` shows what's currently generated for a project. `doctor` audits a Windows GUI installation's health (hooks, prefs, tray). `savings` shows the token-savings ledger the Windows GUI/overlay records. `tray` starts the Windows system tray icon.

---

## 3. Common Workflows / Recipes

### Recipe: paste a search result into Claude
**Goal:** Hand Claude one relevant function instead of a whole file.
**Steps:**
1. `token-saver search path/to/project "what you're looking for" --source`
2. Copy the printed code block(s) from the terminal.
3. Paste into your Claude conversation along with your question.
**Result:** Claude sees the specific function/class instead of the whole file.

### Recipe: auto-refresh context on every Claude Code session
**Goal:** Keep `CLAUDE.md` and memory files current without remembering to run anything.
**Steps:**
1. Open (or create) `.claude/settings.json` in your project.
2. Add a `SessionStart` hook that calls `token-saver prep`:
```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "token-saver prep \"${CLAUDE_PROJECT_DIR:-.}\" --quiet"
          }
        ]
      }
    ]
  }
}
```
3. Start a new Claude Code session in the project.
**Result:** Each session start, `prep` runs quietly and only regenerates files whose source changed — so most sessions cost nothing extra.

### Recipe: let Claude Code call `search` for you
**Goal:** Have Claude itself reach for `token-saver search` instead of reading whole files.
**Steps:**
1. In your project's `CLAUDE.md` (outside the Token Saver marker block, so it survives regeneration), add an instruction such as:
   > Before reading a whole file to find a function, run `token-saver search <project_path> "<description>" --source` and use the returned block instead.
2. Work normally — Claude Code reads `CLAUDE.md` at session start and can follow the instruction when it decides a search is useful.
**Result:** Fewer whole-file reads, more targeted snippet reads, over the course of a session.

---

## 4. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `tiktoken unavailable (...); token counts are approximate` warning | `tiktoken` failed to load (rare, since it's the one required dependency) | Token counts fall back to a character-based estimate; reinstall with `pip install tiktoken` if this persists. |
| `search` exits with code 1 and prints "No matches for ..." | Nothing scored above the match threshold for that query | Try fewer/different words, or check the project path is correct. |
| `search` takes a few seconds on a large repo | Each `search` call does a fresh scan — there's no cache between calls yet (see Status/Changelog below) | Expected on today's version; scope the query to a smaller `project_path` if it's too slow. |
| `bootstrap`/`prep` skip everything on the very next run | Working as intended — the delta check found no source changes | Use `prep --force` to regenerate regardless. |

---

## 5. FAQ

- **Q: Does my code leave my machine?** A: No. Scanning, searching, and file generation all run locally. The only network activity is `tiktoken` downloading its BPE vocabulary file the first time it's used (a one-time cache download, not your code).
- **Q: What files does `bootstrap` write, and does `clean` remove only those?** A: `bootstrap` writes the generated section of `CLAUDE.md`, the memory files listed in the Feature Walkthrough above (in two locations), the snippet library, and a manifest. `clean` removes exactly those — the generated `CLAUDE.md` marker block (or the whole file if nothing is left outside it), the memory files it generated (not hand-written ones like `session_notes.md`, and not entries Claude Code's own auto-memory added to `MEMORY.md`), the snippets directory, and the manifest.
- **Q: Do I need the Windows GUI?** A: No — it's optional. The tray icon, floating overlay, and global hotkey (`gui.py`, `overlay.py`, `tray.py`, `hotkey.py`) are Windows-only extras installed separately with `pip install -r requirements.txt`. The `token-saver` command works fully without them, on any OS.

---

## 6. Changelog (user-facing)

### 2026-09-30 — v4.5.0
- Added: CLI-first packaging — installing the package now gives you the `token-saver` command directly (`pipx install git+https://github.com/awesomo913/Claude-Token-Saver.git`).
- Added: `token-saver search` command — find and print matching functions/classes from the command line, with `--source` to print the code.
- Fixed: search ranking now rewards matching a symbol's *whole* name, not just one word of it — `get_environ_proxies` now outranks `get` for a query like "get environ proxies".
- Changed: `MEMORY.md` is no longer overwritten. Token Saver now manages only its own marked section, so Claude Code's own memory entries survive regeneration.
- Changed: `clean` now removes the memory-file copies under `~/.claude/projects/<project>/memory/` too, while leaving user files (like `session_notes.md`) in place.
- Fixed: `prep` re-scans after writing its own output, so a `prep` run right after another `prep` correctly reports nothing changed instead of redoing the work every time.
- Added: a reproducible benchmark — see `benchmarks/RESULTS.md` (re-create it with `python benchmarks/run.py`, or run `python scripts/benchmark.py path/to/project` on your own code).
