"""End-to-end CLI run on the bundled sample project (no GUI dependencies)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from claude_backend.cli import main
from claude_backend.generators.memory_files import get_memory_dirs

SAMPLE = Path(__file__).parent / "literag_sample"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    dest = tmp_path / "sample"
    shutil.copytree(SAMPLE, dest)
    return dest


def test_bootstrap_then_clean_round_trip(project: Path) -> None:
    claude_dir, project_dir = get_memory_dirs(project)

    assert main(["bootstrap", str(project)]) == 0
    assert (project / "CLAUDE.md").is_file()
    assert (project_dir / "MEMORY.md").is_file()
    assert (claude_dir / "MEMORY.md").is_file()

    assert main(["clean", "--yes", str(project)]) == 0
    assert not (project / "CLAUDE.md").exists()
    assert not claude_dir.parent.exists()
    assert sorted(p.name for p in project.iterdir() if p.is_file()) == [
        "notes.md", "sample.js", "sample.py",
    ]


def test_bootstrap_preserves_existing_claude_code_memory(project: Path) -> None:
    claude_dir, _ = get_memory_dirs(project)
    claude_dir.mkdir(parents=True)
    (claude_dir / "MEMORY.md").write_text("- [Mine](mine.md) -- keep me\n", encoding="utf-8")

    assert main(["bootstrap", str(project)]) == 0

    assert "keep me" in (claude_dir / "MEMORY.md").read_text(encoding="utf-8")


def test_scan_dry_run_writes_nothing(project: Path) -> None:
    before = sorted(p.name for p in project.rglob("*"))

    assert main(["bootstrap", "--dry-run", str(project)]) == 0

    assert sorted(p.name for p in project.rglob("*")) == before
