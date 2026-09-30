"""Memory files must coexist with Claude Code's own auto-memory index."""

from __future__ import annotations

from pathlib import Path

import pytest

from claude_backend.generators.memory_files import (
    INDEX_END,
    INDEX_START,
    get_memory_dirs,
    merge_index,
    remove_memory_files,
    strip_index,
    write_memory_file,
)

BLOCK = "- [Reference Architecture](reference_architecture.md) -- Module map\n"
USER_INDEX = "- [My note](my_note.md) -- written by Claude Code auto-memory\n"


@pytest.fixture
def fake_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    return home


def test_merge_keeps_existing_entries() -> None:
    merged = merge_index(USER_INDEX, BLOCK)

    assert USER_INDEX.strip() in merged
    assert INDEX_START in merged and BLOCK.strip() in merged


def test_merge_replaces_only_our_block() -> None:
    first = merge_index(USER_INDEX, BLOCK)
    second = merge_index(first, "- [Reference Patterns](reference_patterns.md) -- new\n")

    assert second.count(INDEX_START) == 1
    assert "reference_architecture.md" not in second
    assert USER_INDEX.strip() in second


def test_merge_takes_over_legacy_unmarked_index() -> None:
    merged = merge_index(BLOCK, BLOCK)

    assert merged.count("reference_architecture.md") == 1


def test_duplicate_blocks_collapse_to_one() -> None:
    doubled = merge_index(USER_INDEX, BLOCK) + merge_index("", BLOCK)

    merged = merge_index(doubled, BLOCK)

    assert merged.count(INDEX_START) == 1 and merged.count(INDEX_END) == 1
    assert strip_index(doubled) == USER_INDEX.strip()


def test_strip_returns_none_for_foreign_index() -> None:
    assert strip_index(USER_INDEX) is None


def test_write_does_not_clobber_user_index(tmp_path: Path) -> None:
    (tmp_path / "MEMORY.md").write_text(USER_INDEX, encoding="utf-8")

    write_memory_file(tmp_path, "MEMORY.md", BLOCK)

    text = (tmp_path / "MEMORY.md").read_text(encoding="utf-8")
    assert USER_INDEX.strip() in text and INDEX_END in text


def test_write_skips_preserved_file(tmp_path: Path) -> None:
    (tmp_path / "session_notes.md").write_text("hand written", encoding="utf-8")

    assert write_memory_file(tmp_path, "session_notes.md", "generated") is False
    assert (tmp_path / "session_notes.md").read_text(encoding="utf-8") == "hand written"


def test_remove_leaves_user_memory_intact(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    claude_dir, _ = get_memory_dirs(project)
    claude_dir.mkdir(parents=True)
    (claude_dir / "my_note.md").write_text("mine", encoding="utf-8")
    (claude_dir / "reference_architecture.md").write_text("generated", encoding="utf-8")
    (claude_dir / "MEMORY.md").write_text(merge_index(USER_INDEX, BLOCK), encoding="utf-8")

    remove_memory_files(project)

    assert (claude_dir / "my_note.md").is_file()
    assert not (claude_dir / "reference_architecture.md").exists()
    index = (claude_dir / "MEMORY.md").read_text(encoding="utf-8")
    assert USER_INDEX.strip() in index and INDEX_START not in index


def test_remove_cleans_up_when_only_ours(tmp_path: Path, fake_home: Path) -> None:
    project = tmp_path / "proj"
    project.mkdir()
    claude_dir, project_dir = get_memory_dirs(project)
    for d in (claude_dir, project_dir):
        d.mkdir(parents=True)
        write_memory_file(d, "reference_patterns.md", "generated")
        write_memory_file(d, "MEMORY.md", BLOCK)
    (claude_dir.parent / "origin.txt").write_text(str(project), encoding="utf-8")

    remove_memory_files(project)

    assert not claude_dir.parent.exists()
    assert not project_dir.exists()
