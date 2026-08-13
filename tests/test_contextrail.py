from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_contextrail_structure_exists() -> None:
    """Validate ContextRail memory files and directories exist."""
    required_files = [
        ROOT / ".contextrail-version",
        ROOT / "AGENTS.md",
        ROOT / "GEMINI.md",
        ROOT / "project-memory" / "BOARD.md",
        ROOT / "project-memory" / "NOTES.md",
        ROOT / "project-memory" / "HISTORY.md",
        ROOT / "project-memory" / "SYSTEM.md",
        ROOT / "handoffs" / "HANDOFF.md",
    ]
    for file_path in required_files:
        assert file_path.is_file(), f"ContextRail file missing: {file_path}"

    required_dirs = [
        ROOT / "project-memory",
        ROOT / "handoffs" / "incoming",
        ROOT / "handoffs" / "processed",
    ]
    for dir_path in required_dirs:
        assert dir_path.is_dir(), f"ContextRail directory missing: {dir_path}"


def test_project_memory_content_integrity() -> None:
    """Validate project memory files contain expected headings and non-empty content."""
    board_text = (ROOT / "project-memory" / "BOARD.md").read_text(encoding="utf-8")
    assert "## P0" in board_text or "# BOARD" in board_text

    system_text = (ROOT / "project-memory" / "SYSTEM.md").read_text(encoding="utf-8")
    assert "## Architecture" in system_text

    agents_text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "project-memory/BOARD.md" in agents_text
    assert "project-memory/NOTES.md" in agents_text
