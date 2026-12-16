"""MCP server exposing architecture tools."""

from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer

from mcp_codebase_architect.blast_radius import find_symbol_blast_radius as _blast_radius
from mcp_codebase_architect.graph import map_repo_architecture as _map_architecture
from mcp_codebase_architect.parser import extract_public_interfaces as _extract_interfaces

mcp = MCPServer(
    name="mcp-codebase-architect",
    instructions=(
        "Use these tools to understand large repositories without reading every file. "
        "Start with map_repo_architecture for a dependency graph, "
        "find_symbol_blast_radius before refactors, and "
        "extract_public_interfaces for token-efficient API context."
    ),
)


@mcp.tool()
def map_repo_architecture(root_path: str) -> str:
    """Scan a directory (respecting .gitignore), build a module graph, return Mermaid + summary."""
    result = _map_architecture(root_path)
    return (
        f"{result['summary']}\n\n"
        f"## Mermaid architecture diagram\n\n"
        f"```mermaid\n{result['mermaid']}\n```\n"
    )


@mcp.tool()
def find_symbol_blast_radius(symbol_name: str, root_path: str) -> str:
    """Trace callers, imports, and references for a function or class name."""
    return _blast_radius(symbol_name, root_path)


@mcp.tool()
def extract_public_interfaces(file_path: str) -> str:
    """Return typed signatures, docstrings, and class hierarchies without function bodies."""
    return _extract_interfaces(Path(file_path))


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()