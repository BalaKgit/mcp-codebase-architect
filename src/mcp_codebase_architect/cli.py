"""Human-friendly CLI for inspecting repositories from the terminal."""

from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax

from mcp_codebase_architect.blast_radius import find_symbol_blast_radius
from mcp_codebase_architect.graph import map_repo_architecture
from mcp_codebase_architect.parser import extract_public_interfaces
from mcp_codebase_architect.server import main as serve_main

app = typer.Typer(
    name="architect-mcp",
    help="Token-efficient repository architecture inspector and MCP server.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def inspect(
    path: Path = typer.Argument(..., exists=True, file_okay=False, readable=True),
    max_tokens: int = typer.Option(2000, help="Summary token budget"),
) -> None:
    """Scan a repo and print architecture summary + Mermaid diagram."""
    result = map_repo_architecture(str(path), max_summary_tokens=max_tokens)
    title = f"[bold]Architecture map[/bold]: {path.resolve()}"
    console.print(Panel.fit(title, border_style="cyan"))
    console.print(Markdown(result["summary"]))
    console.print("\n[bold]Mermaid diagram[/bold]\n")
    console.print(Syntax(result["mermaid"], "text", theme="monokai", line_numbers=False))


@app.command()
def blast(
    symbol: str = typer.Argument(..., help="Function or class name"),
    path: Path = typer.Argument(..., exists=True, file_okay=False),
) -> None:
    """Show blast radius for a symbol."""
    text = find_symbol_blast_radius(symbol, str(path))
    console.print(Panel.fit(f"[bold]Blast radius[/bold]: {symbol}", border_style="yellow"))
    console.print(Markdown(text))


@app.command("interfaces")
def interfaces_cmd(
    file: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True),
) -> None:
    """Extract public interfaces from a single Python file."""
    text = extract_public_interfaces(file)
    console.print(Panel.fit(f"[bold]Public interfaces[/bold]: {file}", border_style="green"))
    console.print(Syntax(text, "python", theme="monokai", line_numbers=True))


@app.command()
def serve() -> None:
    """Run the MCP server on stdio (for Cursor / Claude Code)."""
    serve_main()


if __name__ == "__main__":
    app()