from pathlib import Path

from mcp_codebase_architect.parser import (
    extract_public_interfaces,
    extract_public_interfaces_from_source,
    module_id_for_path,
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


def test_module_id_for_path_package_init():
    init_py = FIXTURE_ROOT / "app" / "__init__.py"
    assert module_id_for_path(FIXTURE_ROOT, init_py) == "app"


def test_module_id_for_path_regular_module():
    main_py = FIXTURE_ROOT / "app" / "main.py"
    assert module_id_for_path(FIXTURE_ROOT, main_py) == "app.main"


def test_parse_python_file_syntax_error(tmp_path):
    bad = tmp_path / "bad.py"
    bad.write_text("def (\n", encoding="utf-8")
    result = parse_python_file(tmp_path, bad)
    assert result.error is not None
    assert result.definitions == []


def test_extract_public_interfaces_from_source_syntax_error():
    text = extract_public_interfaces_from_source("def (\n", "bad.py")
    assert text.startswith("# parse error:")


def test_extract_public_interfaces_missing_file(tmp_path):
    missing = tmp_path / "missing.py"
    text = extract_public_interfaces(missing)
    assert text.startswith("# read error:")