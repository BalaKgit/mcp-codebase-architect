from pathlib import Path

from mcp_codebase_architect.parser import (
    extract_public_interfaces,
    parse_python_file,
)

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "sample_repo"


def test_parse_finds_greeter_definition():
    path = FIXTURE_ROOT / "app" / "services" / "greeter.py"
    result = parse_python_file(FIXTURE_ROOT, path)
    assert result.error is None
    names = {d.name for d in result.definitions}
    assert "Greeter" in names
    assert "format_greeting" in names


def test_extract_public_interfaces_strips_bodies():
    path = FIXTURE_ROOT / "app" / "services" / "greeter.py"
    raw = path.read_text(encoding="utf-8")
    iface = extract_public_interfaces(path)
    assert "return f" not in iface
    assert "def greet" in iface
    assert "class Greeter" in iface
    assert len(iface) < len(raw)