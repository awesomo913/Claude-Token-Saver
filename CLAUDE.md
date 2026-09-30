<!-- claude-backend:generated:start -->
# claude interaction tool

## Overview

- **Files**: 77 (.py (59), .md (11), .json (4), .js (2), .toml (1))
- **Entry points**: `build_exe.py`, `launch_token_saver.py`, `launch_tray.py`, `patch_upstream.py`, `claude_backend/cli.py`
- **Dependencies**: tiktoken, customtkinter, pyautogui, pyperclip, pystray, Pillow, psutil, keyboard
- **Key files**: `README.md`, `CLAUDE.md`, `pyproject.toml`, `requirements.txt`, `.gitignore`

## Structure

```
claude_backend/  (40 files)
  analyzers/  (4 files)
  generators/  (4 files)
  scanners/  (4 files)
docs/  (8 files)
  analytics/  (2 files)
  history/  (3 files)
extensions/  (2 files)
  claude_token_saver/  (2 files)
scripts/  (13 files)
tests/  (5 files)
  literag_sample/  (3 files)
```

## Conventions

- Type hints are used extensively -- maintain them
- Uses print() for output (consider migrating to logging)

## Modules

- `build_exe.py` -- Build script for Claude Token Saver (standalone Windows exe) [entry]
- `claude_backend/analyzers/code_extractor.py` -- Code block extraction using AST for Python and state-machine for JS/TS
- `claude_backend/analyzers/pattern_detector.py` -- Detect coding conventions and patterns by sampling Python files
- `claude_backend/analyzers/structure_mapper.py` -- Map project structure: modules, imports, public API, entry points [entry]
- `claude_backend/auto_inject.py` -- Auto-inject setup: install Claude Code SessionStart hooks
- `claude_backend/backend.py` -- ClaudeContextManager: orchestrates scanning, analysis, and generation
- `claude_backend/cli.py` -- CLI interface for Claude token saver [entry]
- `claude_backend/config.py` -- Configuration loading with layered defaults
- `claude_backend/constants.py` -- Shared constants used by /improve (http_server) and Smart-mode Builder (gui)
- `claude_backend/diagnostics_logger.py` -- Frozen-exe-safe diagnostic logger
- `claude_backend/generators/claude_md.py` -- Generate a CLAUDE.md file from project analysis
- `claude_backend/generators/memory_files.py` -- Generate Claude Code memory files for persistent cross-session context
- `claude_backend/generators/snippet_library.py` -- Extract and organize reusable code snippets into a library
- `claude_backend/gui.py` -- Claude Token Saver — standalone GUI for managing project context [entry]
- `claude_backend/hotkey.py` -- Global hotkey daemon for Phase 3
- `claude_backend/http_server.py` -- Localhost HTTP backend — three thin clients funnel into one server
- `claude_backend/http_server_boot.py` -- Standalone HTTP server boot — belt-and-suspenders fallback for SessionStart [entry]
- `claude_backend/manifest.py` -- Delta-aware manifest for tracking generated files with SHA-256 hashing
- `claude_backend/ollama_manager.py` -- Ollama model manager — list, pull, delete, select models via HTTP API
- `claude_backend/overlay.py` -- Floating overlay button for Claude Desktop (Phase 2) [entry]
- `claude_backend/prefs.py` -- User preferences for Token Saver GUI — small JSON store
- `claude_backend/prompt_builder.py` -- Smart prompt builder — integrates Prompt Architect logic for better prompts
- `claude_backend/scanners/github.py` -- Optional GitHub scanner for pulling code from public repos
- `claude_backend/scanners/local.py` -- Local filesystem scanner for additional source directories
- `claude_backend/scanners/project.py` -- Project scanner: discovers and catalogs all files in a target project [entry]
- `claude_backend/search.py` -- Fuzzy semantic search engine for code snippets
- `claude_backend/session_detector.py` -- Enumerate bootstrap-able projects and rank them for the overlay picker [entry]
- `claude_backend/session_launcher.py` -- Session launcher — invoked by Claude Code SessionStart hook [entry]
- `claude_backend/single_instance.py` -- Single-instance enforcement for Token Saver tray + launcher
- `claude_backend/storage.py` -- Project storage with pathlib, proper logging, and manifest tracking
- `claude_backend/tokenizer.py` -- Accurate token counting with BPE tokenizer + fast fallback
- `claude_backend/tracker.py` -- Token savings tracker and session context memory
- `claude_backend/tray.py` -- System tray icon for Claude Token Saver — passive reminder + quick actions [entry]
- `claude_backend/types.py` -- Shared data types for claude_backend
- `claude_backend/welcome.py` -- First-run welcome dialog — explains what Token Saver does, permissions, workflow
- `launch_token_saver.py` -- Entry point for PyInstaller — bootstraps claude_backend as a package [entry]
- `launch_tray.py` -- Entry point for tray-only mode — runs the system tray icon [entry]
- `patch_upstream.py` -- Auto-patcher: applies known fixes to upstream code before building [entry]
- `scripts/analyze_real_savings.py` -- Analyze REAL token savings from actual usage history
- `scripts/benchmark.py` -- Reproducible token-savings benchmark for any project [entry]

## Snippets

See `.claude/snippets/INDEX.md` for reusable code blocks.

<!-- claude-backend:generated:end -->
