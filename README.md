# Claude Token Saver

[![tests](https://github.com/awesomo913/Claude-Token-Saver/actions/workflows/tests.yml/badge.svg)](https://github.com/awesomo913/Claude-Token-Saver/actions/workflows/tests.yml)

Hand Claude the function you need, not the whole file.

Token Saver indexes a codebase into its functions and classes. You search it in
plain words (`"get environ proxies"`, `"parse header links"`) and get back just
the matching blocks, ready to paste into Claude. It also writes a short
`CLAUDE.md` and memory files that Claude Code loads at session start, so it
knows the project layout without reading every file.

The command-line tool is plain Python for Windows, macOS and Linux (tests run
on all three). It reads Python and JavaScript/TypeScript projects.

## Install

```bash
pip install git+https://github.com/awesomo913/Claude-Token-Saver.git
```

This installs the `token-saver` command. Its only dependency is `tiktoken`
(for accurate token counts).

## Use

```bash
# Find code. --source prints the blocks, ready to paste into Claude.
token-saver search path/to/project "parse header links" --source

# Write CLAUDE.md + memory files + a snippet library for Claude Code.
token-saver bootstrap path/to/project

# Later: regenerate only if source files changed (fast; good for a hook).
token-saver prep path/to/project

# Remove everything Token Saver generated.
token-saver clean path/to/project --yes
```

Example:

```
$ token-saver search ./requests "get environ proxies"
src/requests/utils.py:873  get_environ_proxies (function, ~69 tokens, score 115)
tests/test_utils.py:220  TestGetEnvironProxies (class, ~556 tokens, score 77)
...
```

### What `bootstrap` writes

| Where | What |
|---|---|
| `CLAUDE.md` | Project overview inside `<!-- claude-backend:generated -->` markers. Anything you wrote outside the markers is kept. |
| `.claude/memory/` and `~/.claude/projects/<project>/memory/` | Reference files (architecture, patterns, utilities, conventions). In `MEMORY.md`, Token Saver only manages its own marked section, so Claude Code's own memory entries are left alone. |
| `.claude/snippets/` | One file per reusable block, plus an index. |

`clean` removes only these files. You may want to add `.claude/snippets/` to
your `.gitignore`.

## Benchmark

Run it yourself on any project:

```bash
python scripts/benchmark.py path/to/project --mode name
python scripts/benchmark.py path/to/project --mode docstring
```

For 100 random functions/classes per project (seed 0), it searches and checks
whether the right block comes back, then compares the tokens in the top 3
results with the tokens in the whole file.

- **name** mode searches by the symbol name with spaces (`"get environ proxies"`).
  This is the easy case.
- **docstring** mode searches by the first line of the docstring, a plain
  description of what the code does. This is closer to how people ask.

Results (v4.5.0, 100 queries each; projects at
[requests `611c616`](https://github.com/psf/requests), [flask `d73fa1c`](https://github.com/pallets/flask),
[rich `9d8f9a3`](https://github.com/Textualize/rich)):

| Project | Mode | Right block 1st | Right block in top 3 | Tokens saved (median / mean) |
|---|---|---|---|---|
| requests | name | 85% | 97% | 95% / 70% |
| requests | name + 1 typo | 45% | 64% | 96% / 69% |
| requests | docstring | 46% | 70% | 80% / −12% |
| flask | name | 64% | 81% | 89% / 57% |
| flask | name + 1 typo | 25% | 46% | 89% / 34% |
| flask | docstring | 35% | 63% | 73% / −15% |
| rich | name | 71% | 86% | 87% / 34% |
| rich | name + 1 typo | 20% | 47% | 89% / 42% |
| rich | docstring | 36% | 66% | 50% / −28% |

Before the whole-name ranking fix in this version, name-mode "right block 1st"
was 38% / 25% / 19% on the same three projects.

How to read this honestly:

- Token counts use `tiktoken`'s `cl100k_base`. Claude's own tokenizer differs,
  so treat them as estimates.
- The reduction compares the top 3 results with the whole file. For small
  files, 3 snippets can cost *more* than the file, which is why the mean is
  much lower than the median, and negative in docstring mode. The typical
  (median) query still saves 50–95%.
- Searching by description is still the weak spot: the right block is in the
  top 3 only about two times in three.
- Typos hurt a lot. The built-in typo fixer only knows common programming
  words, so a misspelled project-specific name often misses.

## Windows desktop app (optional)

The original GUI (tray icon, floating overlay, global hotkey, snippet queue) is
still here and Windows-only:

```bash
pip install -r requirements.txt
python launch_token_saver.py      # full window
python launch_tray.py             # tray only
python build_exe.py               # standalone exe via PyInstaller
```

## Develop

```bash
pip install -e ".[dev]"
pytest
```

## Status

Actively maintained. Issues and pull requests welcome.

Planned next:
- Cache the index between `search` calls (today each search re-scans the project).
- Better plain-English search and typo tolerance (the docstring and typo rows above).
- Pick fewer, smaller snippets when the whole file is already small.

## License

[MIT](LICENSE)
