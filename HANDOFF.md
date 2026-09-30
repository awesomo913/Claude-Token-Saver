---
public-visible: true
---

# Claude Token Saver — Handoff
**Last updated:** 2026-09-30
**Current owner:** The repo owner (design) + Claude (implementation)
**Status:** active (open-source, maintained)

---

## 1. Goals

- Let Claude (or any LLM-based coding assistant) read the specific function or class it needs instead of a whole file, to save context tokens.
- Make that search work in plain English — typos, synonyms, and vague descriptions, not just exact symbol names.
- Generate a `CLAUDE.md` and memory reference files automatically, so Claude Code has project layout, conventions, and hot functions in context at session start without manual curation.
- Ship the core as a plain, dependency-light command-line tool (`token-saver`) that works the same on Windows, macOS, and Linux.
- Keep the original Windows desktop app (tray icon, floating overlay, global hotkey) working as an optional layer on top of the same backend, for the one platform it targets.

## 2. Outline (architecture at 30k ft)

- CLI entry point: `claude_backend/cli.py` (`token-saver` command via `pyproject.toml`'s `[project.scripts]`).
- Orchestrator: `ClaudeContextManager` (`claude_backend/backend.py`) — `analyze`, `bootstrap`, `prep`, `status`, `clean`.
- Pipeline: scanners (`scanners/`) → analyzers (`analyzers/`) → one `ProjectAnalysis` → generators (`generators/`) write `CLAUDE.md`, memory files, and a snippet library.
- Search is a separate path: `claude_backend/search.py`'s `smart_search`/`SearchIndex`/`score_block`, driven by the CLI's `search` subcommand.
- Delta tracking: `manifest.py` (per-file SHA-256) plus a source-mtime snapshot, so `prep` only touches what changed.
- Windows-only desktop layer (`gui.py`, `overlay.py`, `tray.py`, `hotkey.py`, `single_instance.py`, `http_server.py`) sits on top of the same backend and is not required to use the CLI.
- Data flow: CLI command → `ClaudeContextManager` method → scan/analyze/generate or search → files on disk or printed results → JSON summary or plain-text/score output on stdout.

## 3. Context (why this exists)

Handing an LLM a whole source file to answer a narrow question wastes context tokens and buries the relevant code in irrelevant surrounding code. Claude Token Saver's core idea is to pre-index a codebase into named blocks (functions, classes, methods) and let a search step — tuned for plain-English, typo-tolerant queries rather than exact grep — pick out just the blocks that matter for a given question. The same indexing pass also produces a short project overview (`CLAUDE.md`) and a handful of memory reference files, so Claude Code itself doesn't have to re-derive project structure and conventions every session.

The project started as a broader Windows desktop tool (tray icon, floating overlay button next to Claude Desktop, global hotkey capture) built around this same backend. The 2026-09-30 work on the `showcase-cleanup` branch re-scoped the public, installable surface to the CLI: the desktop app still exists and still works, but it's now explicitly an optional Windows-only extra layered on a cross-platform core, so anyone can `pip install` the tool and get value without needing Windows or the GUI dependencies.

## 4. History (dated, append-only)

### 2026-09-18 — README accuracy pass
- Repo owner's key decisions: the README needed to describe what the tool actually does (not aspirational features), with accurate run commands and no unsupported claims or personal info.
- Claude's role: rewrote the README (`e3764b0`) and then corrected it further (`767dd10`) after review — fixed run commands, removed unsupported claims, removed PII.
- Verified: manual review of README against actual CLI behavior.

### 2026-09-30 — CLI-first packaging, search fix, reproducible benchmark
- Repo owner's key decisions: make the CLI the primary, installable product (`token-saver` command, `tiktoken`-only dependency); stop `MEMORY.md` regeneration from wiping out Claude Code's own memory entries; fix the search ranking bug where a whole-name match like `get_environ_proxies` lost to a partial match like `get`; report benchmark numbers that are honestly reproducible rather than asserted.
- Claude's role: implemented `8f7eb02` (CLI-first packaging + `[gui]` extra split + marker-based `MEMORY.md` merge), `df7afc9` (`token-saver search` command, whole-name ranking fix in `search.py`'s `score_block`, `scripts/benchmark.py`), `ec109ec` (README benchmark table from real `requests`/`flask`/`rich` runs, removed dead scripts), and `aeb765e` (fixed `prep`'s source-snapshot timing bug so repeated `prep` runs correctly skip unchanged work, added `benchmarks/run.py` as a one-command reproduction path).
- Verified: `pytest` (`tests/test_cli.py`, `tests/test_memory_files.py`) covers the bootstrap/clean round trip, the MEMORY.md merge behavior, and the whole-name search ranking fix directly; CI (`.github/workflows/tests.yml`) runs the same suite plus `token-saver --help` on Ubuntu/macOS/Windows across Python 3.10 and 3.12.

## 5. Credit & Authorship

> **The repo owner designed this product.** The repo owner defined the goal (save tokens by handing Claude relevant code instead of whole files), the CLI-first repositioning, the accuracy bar for the README and benchmark claims, and reviewed the resulting commits. Claude (various sessions) implemented the code, tests, and documentation to those specifications. This is the repo owner's product; AI was a tool used to build it.

## 6. Plan (what's next)

From the README's own "Planned next" list:
- [ ] Cache the index between `search` calls — today each `search` call re-scans the whole project from scratch.
- [ ] Better plain-English search and typo tolerance — the docstring-query and typo rows in the benchmark are still the weak spot (right block in the top 3 roughly two times out of three for descriptions; typos miss more often for project-specific names not in the built-in typo dictionary).
- [ ] Pick fewer, smaller snippets when the whole file is already small — right now the benchmark shows the top-3-snippets approach can cost *more* tokens than just reading a small file outright.

## 7. Handoff checklist for the next AI

- [ ] Read Goals (section 1) — what this product is for.
- [ ] Read Context (section 3) — why it's shaped as a CLI-first tool with an optional Windows GUI layer.
- [ ] Read the last 2 entries in History (section 4) — what just happened on `showcase-cleanup`.
- [ ] Read `BREAKDOWN.md` — technical architecture, data flow, key decisions.
- [ ] Read `TUTORIAL.md` — how end users actually run the tool.
- [ ] Read the project's own `CLAUDE.md` and `AGENTS.md` if present — project-specific rules.
- [ ] Check `pytest` passes and `.github/workflows/tests.yml` is green before assuming the current state is healthy.
- [ ] After any change to search, re-run `python benchmarks/run.py` and commit `benchmarks/RESULTS.md`, `benchmarks/results/` and the README table together.
