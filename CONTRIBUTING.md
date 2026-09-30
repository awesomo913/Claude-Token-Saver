# Contributing

Thanks for helping. Bug reports, benchmark results from your own projects and
pull requests are all welcome.

## Setup

```bash
git clone https://github.com/awesomo913/Claude-Token-Saver.git
cd Claude-Token-Saver
pip install -e ".[dev]"
pytest
```

## Changing search

Search quality is measured, not guessed. If you touch `claude_backend/search.py`:

1. Run `python benchmarks/run.py` before and after your change.
2. Put both tables in the pull request.
3. Commit the updated `benchmarks/RESULTS.md` and `benchmarks/results/`, and
   update the table in the README to match.

A change that helps one mode and hurts another is still worth discussing;
just show the numbers.

## Good first issues

- Cache the search index between `token-saver search` calls.
- Better typo tolerance for project-specific names (see the "name + 1 typo" rows).
- Return fewer snippets when the file is already small (see the "Tokens saved"
  mean vs median in the benchmark).

## Guidelines

- The command-line tool must keep working without the Windows-only GUI
  packages. Keep GUI imports out of `backend`, `search`, `scanners`,
  `analyzers`, `generators` and `cli`.
- Add a test for every bug fix.
- Never overwrite files a user or Claude Code wrote. Generated content goes
  between markers.
