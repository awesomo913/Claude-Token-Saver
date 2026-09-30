# PROOF — ClaudeTokenSaver Build Log

| Date | Change | Build result |
|---|---|---|
| 2026-05-31 | Fixed HTTP server (port 7321) stale-mutex detection in session_launcher.py; added http_server_boot.py as SessionStart fallback; added "Open Full GUI" button to overlay error state | ✓ Built + deployed to `Desktop/My Apps/ClaudeTokenSaver/` at 21:11 |
| 2026-09-30 | Made the tool installable on any computer with one command and added a search command. Fixed it wiping Claude Code's own memory list, fixed search picking the wrong function, fixed the refresh step redoing all its work, and published test numbers anyone can re-check (`benchmarks/`). | 20 automated tests pass; benchmark re-run from a clean copy matched |
| 2026-09-30 | Rebuilt the Windows app with all of the fixes above. The automatic rebuild had been quietly failing for about three months because it used a copy of Python without the build tool; it now uses the project's own Python. | ✓ Built + deployed to `Desktop/My Apps/ClaudeTokenSaver/` at 03:32 |
