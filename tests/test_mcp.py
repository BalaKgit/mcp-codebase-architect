"""MCP tool execution via registered handlers."""

from pathlib import Path

from mcp_codebase_architect.server import (
    extract_public_interfaces,
    find_symbol_blast_radius,
    map_repo_architecture,
)

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "sample_repo"


def test_map_repo_architecture_tool():
    text = map_repo_architecture(str(FIXTURE_ROOT))
    assert "mermaid" in text.lower()
    assert "flowchart" in text


def test_find_symbol_blast_radius_tool():
    text = find_symbol_blast_radius("Greeter", str(FIXTURE_ROOT))
    assert "Greeter" in text


def test_extract_public_interfaces_tool():
    src = FIXTURE_ROOT / "app" / "models" / "user.py"
    text = extract_public_interfaces(str(src))
    assert "class User" in text
    assert "@dataclass" not in text or "..." in text