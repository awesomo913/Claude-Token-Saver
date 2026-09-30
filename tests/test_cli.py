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


def test_search_prefers_full_name_over_single_word_match() -> None:
    from claude_backend.search import smart_search
    from claude_backend.types import CodeBlock

    def block(name: str) -> CodeBlock:
        return CodeBlock(name=name, kind="function", source=f"def {name}(): ...",
                         start_line=1, end_line=5, file_path="pkg/utils.py")

    blocks = [block("get"), block("get_environ_proxies"), block("environ")]

    results = smart_search(blocks, "get environ proxies", max_results=3)

    assert results[0][1].name == "get_environ_proxies"


def test_search_matches_any_naming_style() -> None:
    from claude_backend.search import smart_search
    from claude_backend.types import CodeBlock

    names = ["load_config", "loadConfig", "LoadConfig", "save_file"]
    blocks = [CodeBlock(name=n, kind="function", source=f"def {n}(): ...",
                        start_line=1, end_line=5, file_path=f"pkg/{n}.py") for n in names]

    found = {b.name for _, b in smart_search(blocks, "load config", max_results=3)}

    assert found == {"load_config", "loadConfig", "LoadConfig"}


def test_search_command_finds_block(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["search", str(project), "multiply", "--source"])

    out = capsys.readouterr().out
    assert code == 0
    assert "multiply" in out
    assert "```" in out


def test_search_command_no_match_exits_1(project: Path) -> None:
    assert main(["search", str(project), "zzzqqqxx"]) == 1


def test_bootstrap_keeps_user_text_in_claude_md(project: Path) -> None:
    (project / "CLAUDE.md").write_text("# My rules\nAlways use tabs.\n", encoding="utf-8")

    assert main(["bootstrap", str(project)]) == 0
    assert main(["bootstrap", str(project)]) == 0

    text = (project / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Always use tabs." in text
    assert text.count("claude-backend:generated:start") == 1


def test_prep_skips_when_nothing_changed(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["prep", str(project)]) == 0
    capsys.readouterr()

    assert main(["prep", str(project)]) == 0

    assert '"updated": 0' in capsys.readouterr().out


def test_javascript_functions_are_indexed(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    js_names = [line.split("function ")[1].split("(")[0]
                for line in (project / "sample.js").read_text(encoding="utf-8").splitlines()
                if line.lstrip().startswith("function ")]
    assert js_names, "fixture should contain a JS function"

    assert main(["search", str(project), js_names[0]]) == 0

    assert "sample.js" in capsys.readouterr().out


def test_typescript_functions_are_indexed(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (project / "util.ts").write_text(
        "export function formatPrice(cents: number): string {\n"
        "  return `$${(cents / 100).toFixed(2)}`;\n}\n", encoding="utf-8")

    assert main(["search", str(project), "format price"]) == 0

    assert "util.ts" in capsys.readouterr().out


def test_scan_dry_run_writes_nothing(project: Path) -> None:
    before = sorted(p.name for p in project.rglob("*"))

    assert main(["bootstrap", "--dry-run", str(project)]) == 0

    assert sorted(p.name for p in project.rglob("*")) == before
