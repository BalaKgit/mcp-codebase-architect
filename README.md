# mcp-codebase-architect

Production-oriented [Model Context Protocol](https://modelcontextprotocol.io/) server that helps AI coding agents **map repositories**, **estimate refactor blast radius**, and **load public APIs** without reading full source files.

Built with the official Python `mcp` SDK, stdlib `ast`, and `pathspec` for `.gitignore`-aware scans.

## Architecture

```mermaid
flowchart LR
  Agent[AI Agent / IDE] -->|stdio MCP| Server[mcp-codebase-architect]
  Server --> Walk[Gitignore-aware walk]
  Walk --> AST[Python AST index]
  AST --> T1[map_repo_architecture]
  AST --> T2[find_symbol_blast_radius]
  AST --> T3[extract_public_interfaces]
  T1 --> Mermaid[Mermaid diagram + summary]
  T2 --> Blast[Callers / imports / files]
  T3 --> API[Signatures + docstrings]
```

![architect-mcp CLI workflow](assets/demo.gif)

| `architect-mcp inspect` (fixture repo) | `architect-mcp blast User` |
| --- | --- |
| ![CLI inspect output](assets/cli-inspect.svg) | ![Blast radius output](assets/blast-radius.svg) |

## Why

Agents burn context on repetitive file reads. This server returns **structured, token-budgeted** views: dependency graphs, reference traces, and signature-only interfaces.

## Tools

| Tool | Purpose |
|------|---------|
| `map_repo_architecture(root_path)` | Module graph, Mermaid diagram, token-capped summary |
| `find_symbol_blast_radius(symbol_name, root_path)` | Definitions, importers, references, affected files |
| `extract_public_interfaces(file_path)` | Classes, methods, functions — no bodies (unreadable or invalid files return `# read error:` / `# parse error:` lines instead of raising) |

Python is fully supported via `ast`; other languages can be added later (e.g. tree-sitter).

## Token benchmark (sample fixture)

Rough estimate using `len(text) / 4` (same heuristic as the server summary budget).

| Artifact | Chars | ~Tokens |
|----------|------:|--------:|
| Raw `greeter.py` (full file) | 303 | **75** |
| `extract_public_interfaces` output | 214 | **53** |
| Whole fixture repo (5 Python files, raw) | 676 | **169** |
| All public interfaces in fixture | 406 | **101** |

Savings compound on large modules (thousands of lines → tens of lines of API surface).

## Quickstart

**Requirements:** Python 3.11+, [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/you/mcp-codebase-architect.git
cd mcp-codebase-architect
uv sync --all-extras --dev
```

### CLI (humans)

```bash
# Architecture map + Mermaid (screenshot-friendly)
uv run architect-mcp inspect ./tests/fixtures/sample_repo

uv run architect-mcp blast User ./tests/fixtures/sample_repo
uv run architect-mcp interfaces ./tests/fixtures/sample_repo/app/services/greeter.py

# MCP server on stdio
uv run architect-mcp serve
```

### One-shot with uvx (from PyPI after publish)

```bash
uvx --from mcp-codebase-architect architect-mcp inspect /path/to/repo
uvx --from mcp-codebase-architect codebase-architect
```

## MCP client configuration

### Cursor (`mcp.json`)

```json
{
  "mcpServers": {
    "codebase-architect": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/mcp-codebase-architect",
        "codebase-architect"
      ]
    }
  }
}
```

Windows example:

```json
{
  "mcpServers": {
    "codebase-architect": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "C:\\Code\\mcp-codebase-architect",
        "codebase-architect"
      ]
    }
  }
}
```

### Claude Code

```bash
claude mcp add codebase-architect -- \
  uv run --directory /absolute/path/to/mcp-codebase-architect codebase-architect
```

## Development

```bash
uv run ruff check src tests
uv run pytest -q
```

CI runs Ruff + pytest on Python 3.11–3.13 (see `.github/workflows/ci.yml`).

## Project layout

```
src/mcp_codebase_architect/
  server.py      # MCP entry (codebase-architect)
  cli.py         # architect-mcp CLI
  graph.py       # Architecture map
  blast_radius.py
  parser.py      # AST + interface extraction
  gitignore.py
tests/fixtures/sample_repo/   # miniature app for tests
```

## License

MIT — see [LICENSE](LICENSE).