# Claude Token Saver — Breakdown
**Created:** 2026-09-30
**Location:** repo root (GitHub: `awesomo913/Claude-Token-Saver`, branch `showcase-cleanup`)
**Language/Stack:** Python >=3.10, stdlib CLI (`claude_backend/cli.py`) + optional CustomTkinter/pystray Windows desktop app

---

## 1. What It Does

Claude Token Saver indexes a Python/JavaScript/TypeScript codebase into its functions and classes (`CodeBlock`s), then lets you search that index in plain English and get back just the matching blocks — instead of handing Claude a whole file. It also generates a `CLAUDE.md` and a set of memory reference files that Claude Code loads automatically at session start, so a project's layout, conventions, and hot functions are already in context. The core is a pure-stdlib CLI (`token-saver`) that runs on Windows, macOS, and Linux; a separate, optional Windows-only desktop app (tray icon, floating overlay, global hotkey) sits on top of the same backend.

## 2. How To Run It

- **Install (CLI only, cross-platform):** `pipx install git+https://github.com/awesomo913/Claude-Token-Saver.git` (or `uv tool install ...`, or plain `pip install ...`) — pulls in only `tiktoken`.
- **Install (dev):** `pip install -e ".[dev]"` then `pytest`.
- **Install (Windows GUI extras):** `pip install -r requirements.txt` (adds `customtkinter`, `pyautogui`, `pyperclip`, `pystray`, `Pillow`, `psutil`, `keyboard`).
- **Run:**
  ```bash
  token-saver search path/to/project "parse header links" --source
  token-saver bootstrap path/to/project
  token-saver prep path/to/project
  token-saver clean path/to/project --yes
  python launch_token_saver.py      # Windows GUI, full window
  python launch_tray.py             # Windows GUI, tray only
  ```
- **Requirements:** Python 3.10+. `token-saver --help` and `token-saver search --help` document every subcommand and flag; run them from the repo root (or after install) for the exact current CLI surface.
- **CI:** `.github/workflows/tests.yml` runs `pytest` and `token-saver --help` on Ubuntu, macOS, and Windows, Python 3.10 and 3.12, installing only `.[dev]` — this is what proves the CLI works without the GUI dependencies.

## 3. Architecture & File Structure

```
claude_backend/
  cli.py                    # argparse entry point; token-saver = claude_backend.cli:main
  backend.py                # ClaudeContextManager: analyze / bootstrap / prep / status / clean
  config.py                 # ScanConfig dataclass + layered JSON config loading
  types.py                  # FileEntry, CodeBlock, ModuleInfo, ConventionReport, ProjectAnalysis, GenerationResult
  manifest.py                # Manifest: per-file SHA-256 tracking for delta updates
  search.py                  # score_block, SearchIndex, smart_search — the search engine
  tokenizer.py                # count_tokens (tiktoken cl100k_base, falls back to a char heuristic)
  scanners/
    project.py               # scan_project, scan_project_fast_mtimes, find_entry_points, find_dependencies, find_key_files
    local.py, github.py      # optional additional source directories / public GitHub repos
  analyzers/
    code_extractor.py        # extract_blocks: AST for Python, state machine for JS/TS -> CodeBlock list
    pattern_detector.py      # detect_conventions: samples files -> ConventionReport
    structure_mapper.py      # map_modules: per-file ModuleInfo (docstring, public names, imports, entry points)
  generators/
    claude_md.py             # generate_claude_md / write_claude_md (marker-block merge)
    memory_files.py          # generate_memory_files / write_memory_files (marker-block merge for MEMORY.md)
    snippet_library.py       # generate_snippet_library / write_snippet_library
  gui.py, overlay.py, tray.py, hotkey.py, single_instance.py, http_server.py   # Windows-only desktop layer (see below)
scripts/benchmark.py         # single-project benchmark: hit@1/hit@3, token reduction
benchmarks/run.py            # runs benchmark.py against pinned requests/flask/rich checkouts, writes benchmarks/RESULTS.md
tests/test_cli.py            # end-to-end CLI tests on tests/literag_sample/
tests/test_memory_files.py   # marker-merge / clean tests for MEMORY.md
```

**Data flow (bootstrap/prep):** `scan_project` (scanners/project.py) walks the target directory into a list of `FileEntry` → `code_extractor.extract_blocks` turns each file's content into `CodeBlock`s, `pattern_detector.detect_conventions` samples the files for a `ConventionReport`, `structure_mapper.map_modules` builds `ModuleInfo` per file → all of it is assembled into one `ProjectAnalysis` by `ClaudeContextManager.analyze()`. `bootstrap()`/`prep()` then hand that `ProjectAnalysis` to the three generators (`claude_md.py`, `memory_files.py`, `snippet_library.py`), which write files to disk; `manifest.py`'s `Manifest` records a SHA-256 of each generated file so the next `prep` can tell, file by file, whether regenerating it would change anything.

**Data flow (search):** the CLI's `search` command calls `ClaudeContextManager.analyze()` again (a fresh scan every call — see Key Decisions), then `claude_backend.search.smart_search(blocks, query)`. `smart_search` builds (and process-lifetime-caches) a `SearchIndex`: an inverted index from name/docstring/path/kind words to block indices. Each query is expanded (typo correction against a fixed dictionary plus `SequenceMatcher` fuzzy matching, then synonym expansion via the `CONCEPTS` map) before `SearchIndex.search()` selects candidate blocks from the inverted index and scores each with `score_block()` — which rewards whole-symbol-name matches, docstring/path hits, and well-documented code, and penalizes very large blocks and deeply-nested/session-artifact paths. Results are deduplicated and the top N `(score, CodeBlock)` pairs are returned.

**Two-layer delta logic (prep):** `ClaudeContextManager.prep()` first compares a fresh `scan_project_fast_mtimes()` snapshot against `.claude/source_snapshot.json` from the last `prep` — if nothing changed, it skips analysis entirely. If something changed, it re-analyzes and re-generates, but each generator still checks `Manifest.needs_update()` (content-hash comparison) before actually writing a given file, so e.g. touching one source file doesn't force-rewrite every memory file. The source snapshot is re-taken *after* writing, specifically so that `prep`'s own output (like the freshly written `CLAUDE.md`) isn't mistaken for a source change on the very next run (fixed in commit `aeb765e`).

**CLI vs. Windows GUI layers:** `pyproject.toml` declares only `tiktoken` as a required dependency; the GUI stack is an optional `[gui]` extra. Six modules are Windows-only / GUI-only and are not exercised by the CI matrix: `gui.py` (CustomTkinter window), `overlay.py` (an always-on-top Win32 window that captures the focused window's clipboard and POSTs it to the local HTTP server), `tray.py` (pystray system tray icon), `hotkey.py` (global hotkey via the `keyboard` library's low-level Windows hook), `single_instance.py` (Windows named mutex, with a PID-lockfile fallback for non-Windows), and `http_server.py` (a localhost-only server the overlay/hotkey/browser-extension clients all talk to). Everything else in `claude_backend/` is plain cross-platform Python.

## 4. Key Decisions & Why

- **Marker blocks in `CLAUDE.md` and `MEMORY.md`.** `claude_md.py` wraps its output in `<!-- claude-backend:generated:start/end -->`; `memory_files.py` wraps its index block in `<!-- claude-token-saver:start/end -->` (`merge_index`). Both locate the markers on rewrite and only replace the interior, so hand-written content — including Claude Code's own auto-memory entries in `MEMORY.md` — survives regeneration. Commit `8f7eb02` ("stop clobbering MEMORY.md") made this the default for `MEMORY.md` specifically; `tests/test_memory_files.py` covers it directly (`test_write_does_not_clobber_user_index`, `test_merge_replaces_only_our_block`, `test_merge_takes_over_legacy_unmarked_index` for pre-marker files).
- **The CLI has only one required dependency (`tiktoken`).** The Windows desktop stack (`customtkinter`, `pyautogui`, `pyperclip`, `pystray`, `Pillow`, `psutil`, `keyboard`) is an optional `[gui]` extra rather than a hard dependency, so `pip install git+...` alone gives a working, cross-platform CLI. The CI job installs only `.[dev]` and still runs `token-saver --help` to prove this.
- **`scripts/benchmark.py` has `--mode name` and `--mode docstring` because they measure different things.** `name` mode (query = the symbol's name with spaces, e.g. "get environ proxies") is the easy case — an upper bound on how good the search engine can look. `docstring` mode (query = the first line of the block's docstring) is closer to how someone unfamiliar with the code would actually phrase a search, and is reported as the harder, weaker number — the README says plainly that description search is still the weak spot. `--typos` (used by `benchmarks/run.py`'s `name_typo` mode) swaps two adjacent letters in the query's longest word to test typo tolerance separately from either mode.

## 5. Development Log

### 2026-09-30 — CLI-first packaging and search overhaul (showcase-cleanup branch)
All commits below landed today, on top of the 2026-09-18 README-accuracy pass (`e3764b0`, `767dd10`):
- `8f7eb02` refactor: repo re-scoped to be token-saver only; CLI-first packaging (`token-saver` entry point, `tiktoken`-only core dependency); stopped `MEMORY.md` from being clobbered on regeneration.
- `df7afc9` feat: added the `token-saver search` command; fixed search ranking to reward whole-symbol-name matches over single-word matches; added an "honest" benchmark script (`scripts/benchmark.py`).
- `ec109ec` docs: rebuilt the README's benchmark table from real runs against `requests`/`flask`/`rich`; removed dead scripts.
- `aeb765e` fix: `prep` now re-scans its source snapshot *after* writing, so back-to-back `prep` runs correctly report "nothing changed" instead of redoing work every time; added a one-command reproducible benchmark (`benchmarks/run.py`).
- Known state: `benchmarks/RESULTS.md` and `benchmarks/results/*.json` are committed and were produced by `python benchmarks/run.py` (needs git + network for the first fetch of the three pinned test repos). Re-run it after any search change and commit the new output together with the README table.
