from pathlib import Path

from mcp_codebase_architect.blast_radius import find_symbol_blast_radius
from mcp_codebase_architect.graph import build_repo_graph, map_repo_architecture

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "sample_repo"


def test_map_repo_architecture_returns_mermaid_and_summary():
    out = map_repo_architecture(str(FIXTURE_ROOT))
    assert "mermaid" in out
    assert "flowchart TD" in out["mermaid"]
    assert "app.main" in out["summary"] or "app" in out["summary"]
    assert int(out["module_count"]) >= 3


def test_build_repo_graph_has_edges():
    graph = build_repo_graph(FIXTURE_ROOT)
    assert graph.file_count >= 4
    assert len(graph.modules) >= 3
    assert any("app" in e[0] for e in graph.edges)


def test_build_repo_graph_records_syntax_errors(tmp_path):
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "bad.py").write_text("def (\n", encoding="utf-8")
    graph = build_repo_graph(tmp_path)
    assert len(graph.parse_errors) == 1
    assert graph.parse_errors[0].startswith("bad.py:")


def test_blast_radius_finds_user_references():
    text = find_symbol_blast_radius("User", str(FIXTURE_ROOT))
    assert "Blast radius" in text
    assert "greeter.py" in text or "main.py" in text
    assert "Definitions" in text


def test_blast_radius_finds_format_greeting_callers():
    text = find_symbol_blast_radius("format_greeting", str(FIXTURE_ROOT))
    assert "greeter.py" in text