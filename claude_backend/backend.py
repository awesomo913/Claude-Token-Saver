"""ClaudeContextManager: orchestrates scanning, analysis, and generation."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import ScanConfig, load_config
from .manifest import Manifest
from .types import GenerationResult, ProjectAnalysis

from .scanners.project import (
    find_dependencies,
    find_entry_points,
    find_key_files,
    get_language_stats,
    scan_project,
)
from .analyzers.code_extractor import extract_blocks
from .analyzers.pattern_detector import detect_conventions
from .analyzers.structure_mapper import map_modules

from .generators.claude_md import generate_claude_md, write_claude_md
from .generators.memory_files import write_memory_files
from .generators.snippet_library import write_snippet_library

logger = logging.getLogger(__name__)


class ClaudeContextManager:
    """Main orchestrator for the Claude token saver."""

    def __init__(self, config: Optional[ScanConfig] = None) -> None:
        self.config = config or ScanConfig()

    def analyze(self, project_path: Path) -> ProjectAnalysis:
        """Scan and analyze a project without generating anything."""
        project_path = project_path.resolve()
        name = project_path.name

        logger.info("Scanning %s ...", project_path)
        entries = scan_project(project_path, self.config)

        logger.info("Analyzing %d files ...", len(entries))
        lang_stats = get_language_stats(entries)
        entry_points = find_entry_points(entries)
        key_files = find_key_files(project_path)
        dependencies = find_dependencies(project_path)
        modules = map_modules(entries, name)
        conventions = detect_conventions(entries)

        # Extract code blocks from all supported files
        all_blocks = []
        for entry in entries:
            blocks = extract_blocks(entry.content, entry.ext, entry.path)
            all_blocks.extend(blocks)

        # Check for existing CLAUDE.md
        claude_md = project_path / "CLAUDE.md"
        existing_content = None
        if claude_md.is_file():
            existing_content = claude_md.read_text(encoding="utf-8", errors="replace")

        return ProjectAnalysis(
            root=project_path,
            name=name,
            files=entries,
            modules=modules,
            conventions=conventions,
            language_stats=lang_stats,
            entry_points=entry_points,
            dependencies=dependencies,
            key_files=key_files,
            existing_claude_md=existing_content,
            blocks=all_blocks,
        )

    def bootstrap(self, project_path: Path) -> GenerationResult:
        """Full scan + generate all context files."""
        analysis = self.analyze(project_path)
        result = GenerationResult()

        logger.info(
            "Analysis: %d files, %d modules, %d code blocks",
            len(analysis.files), len(analysis.modules), len(analysis.blocks),
        )

        # Generate CLAUDE.md
        if self.config.generate_claude_md:
            try:
                wrote = write_claude_md(analysis, self.config.claude_md_max_lines)
                path = str(analysis.root / "CLAUDE.md")
                if wrote:
                    result.files_written.append(path)
                else:
                    result.files_skipped.append(path)
            except Exception as e:
                logger.error("Failed to generate CLAUDE.md: %s", e)
                result.errors.append(f"CLAUDE.md: {e}")

        # Generate memory files
        if self.config.generate_memory:
            try:
                written = write_memory_files(analysis)
                result.files_written.extend(written)
            except Exception as e:
                logger.error("Failed to generate memory files: %s", e)
                result.errors.append(f"memory: {e}")

        # Generate snippet library
        if self.config.generate_snippets:
            try:
                written = write_snippet_library(analysis, self.config.max_snippet_lines)
                result.files_written.extend(written)
            except Exception as e:
                logger.error("Failed to generate snippets: %s", e)
                result.errors.append(f"snippets: {e}")

        # Save manifest
        manifest_path = project_path / ".claude" / "manifest.jsonl"
        manifest = Manifest(manifest_path)
        for f in result.files_written:
            manifest.record(f, content="", generator="bootstrap")
        manifest.save()

        logger.info("Bootstrap complete: %s", result.summary)
        return result

    def prep(self, project_path: Path, force: bool = False) -> GenerationResult:
        """Delta update: only regenerate outputs whose source files changed.

        Uses manifest SHA-256 hashes to skip unchanged generators.

        Args:
            project_path: project to prep
            force: bypass the source-snapshot delta check and regenerate
                everything. Useful after upgrading Token Saver (new
                generators may produce files that didn't exist before).
        """
        manifest_path = project_path / ".claude" / "manifest.jsonl"
        manifest = Manifest(manifest_path)

        # Hash current source files to detect changes
        from .scanners.project import scan_project_fast_mtimes
        current_mtimes = scan_project_fast_mtimes(project_path, self.config)

        # Compare against last prep's source snapshot (skipped on force).
        last_snapshot_path = project_path / ".claude" / "source_snapshot.json"
        source_changed = True
        if not force and last_snapshot_path.is_file():
            import json
            try:
                old = json.loads(last_snapshot_path.read_text(encoding="utf-8"))
                source_changed = (old != current_mtimes)
            except (json.JSONDecodeError, OSError):
                pass

        result = GenerationResult()

        if not source_changed:
            logger.info("Prep: no source files changed, skipping regeneration")
            result.files_skipped.append("(all outputs unchanged)")
            return result

        # Source changed — do full analysis and regenerate
        analysis = self.analyze(project_path)

        if self.config.generate_claude_md:
            try:
                content = generate_claude_md(analysis, self.config.claude_md_max_lines)
                path_str = str(analysis.root / "CLAUDE.md")
                if manifest.needs_update(path_str, content):
                    write_claude_md(analysis, self.config.claude_md_max_lines)
                    manifest.record(path_str, content=content, generator="prep")
                    result.files_updated.append(path_str)
                else:
                    result.files_skipped.append(path_str)
            except Exception as e:
                result.errors.append(f"CLAUDE.md: {e}")

        if self.config.generate_memory:
            try:
                from .generators.memory_files import (
                    generate_memory_files, get_memory_dirs, write_memory_file,
                )
                files = generate_memory_files(analysis)
                claude_dir, project_dir = get_memory_dirs(analysis.root)
                for target_dir in [claude_dir, project_dir]:
                    target_dir.mkdir(parents=True, exist_ok=True)
                    for filename, content in files.items():
                        path_str = str(target_dir / filename)
                        if (manifest.needs_update(path_str, content)
                                and write_memory_file(target_dir, filename, content)):
                            manifest.record(path_str, content=content, generator="prep")
                            result.files_updated.append(path_str)
                        else:
                            result.files_skipped.append(path_str)
            except Exception as e:
                result.errors.append(f"memory: {e}")

        if self.config.generate_snippets:
            try:
                from .generators.snippet_library import generate_snippet_library
                snippets = generate_snippet_library(analysis, self.config.max_snippet_lines)
                base = analysis.root / ".claude" / "snippets"
                for rel_path, content in snippets.items():
                    full = base / rel_path
                    path_str = str(full)
                    if manifest.needs_update(path_str, content):
                        full.parent.mkdir(parents=True, exist_ok=True)
                        full.write_text(content, encoding="utf-8")
                        manifest.record(path_str, content=content, generator="prep")
                        result.files_updated.append(path_str)
                    else:
                        result.files_skipped.append(path_str)
            except Exception as e:
                result.errors.append(f"snippets: {e}")

        manifest.save()

        # Save source snapshot for next delta check. Re-scan AFTER writing:
        # prep itself just rewrote CLAUDE.md, and a pre-write snapshot made the
        # very next prep see that as a source change and redo everything.
        import json
        last_snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        last_snapshot_path.write_text(
            json.dumps(scan_project_fast_mtimes(project_path, self.config), ensure_ascii=False),
            encoding="utf-8",
        )

        logger.info("Prep complete: %s", result.summary)
        return result

    def status(self, project_path: Path) -> dict:
        """Report what's generated and its freshness."""
        project_path = project_path.resolve()
        info: dict = {"project": project_path.name, "path": str(project_path)}

        claude_md = project_path / "CLAUDE.md"
        info["claude_md"] = claude_md.is_file()

        memory_dir = project_path / ".claude" / "memory"
        if memory_dir.is_dir():
            info["memory_files"] = [f.name for f in memory_dir.iterdir() if f.is_file()]
        else:
            info["memory_files"] = []

        snippets_dir = project_path / ".claude" / "snippets"
        if snippets_dir.is_dir():
            count = sum(1 for f in snippets_dir.rglob("*") if f.is_file())
            info["snippet_count"] = count
        else:
            info["snippet_count"] = 0

        manifest_path = project_path / ".claude" / "manifest.jsonl"
        info["has_manifest"] = manifest_path.is_file()

        return info

    def clean(self, project_path: Path) -> list[str]:
        """Remove generated artifacts."""
        project_path = project_path.resolve()
        removed: list[str] = []

        # Remove generated section from CLAUDE.md
        claude_md = project_path / "CLAUDE.md"
        if claude_md.is_file():
            from .generators.claude_md import MARKER_START, MARKER_END
            content = claude_md.read_text(encoding="utf-8", errors="replace")
            start = content.find(MARKER_START)
            end = content.find(MARKER_END)
            if start != -1 and end != -1:
                end += len(MARKER_END)
                new_content = (content[:start] + content[end:]).strip()
                if new_content:
                    claude_md.write_text(new_content + "\n", encoding="utf-8")
                else:
                    claude_md.unlink()
                removed.append(str(claude_md))

        # Memory files live in two places (the project and Claude Code's own
        # memory dir); remove only the ones Token Saver generated.
        from .generators.memory_files import remove_memory_files
        removed.extend(remove_memory_files(project_path))

        snippets = project_path / ".claude" / "snippets"
        if snippets.is_dir():
            import shutil
            shutil.rmtree(snippets)
            removed.append(str(snippets))

        manifest = project_path / ".claude" / "manifest.jsonl"
        if manifest.is_file():
            manifest.unlink()
            removed.append(str(manifest))

        logger.info("Cleaned %d items", len(removed))
        return removed
