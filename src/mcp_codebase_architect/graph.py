"""Repository-wide graph construction and Mermaid rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from mcp_codebase_architect.gitignore import GitIgnoreWalker
from mcp_codebase_architect.parser import ImportEdge, ParseResult, parse_python_file


@dataclass
class RepoGraph:
    root: Path
    modules: list[str] = field(default_factory=list)
    edges: list[tuple[str, str, str]] = field(default_factory=list)  # src, dst, label
    parse_errors: list[str] = field(default_factory=list)
    file_count: int = 0


def build_repo_graph(root_path: str | Path) -> RepoGraph:
    root = Path(root_path).resolve()
    walker = GitIgnoreWalker(root)
    py_files = walker.iter_files(suffixes=frozenset({".py"}))
    graph = RepoGraph(root=root, file_count=len(py_files))
    module_set: set[str] = set()

    results: list[ParseResult] = []
    for path in py_files:
        pr = parse_python_file(root, path)
        results.append(pr)
        if pr.error:
            graph.parse_errors.append(f"{path.relative_to(root)}: {pr.error}")
            continue
        module_set.add(pr.module_id)

    for pr in results:
        if pr.error:
            continue
        src = pr.module_id
        for imp in pr.imports:
            targets = _resolve_import_targets(pr, imp, root, module_set)
            for tgt in targets:
                graph.edges.append((src, tgt, imp.kind))
                module_set.add(tgt)

    graph.modules = sorted(module_set)
    # Deduplicate edges
    graph.edges = sorted(set(graph.edges))
    return graph


def _resolve_import_targets(
    pr: ParseResult, imp: ImportEdge, root: Path, module_set: set[str]
) -> list[str]:
    raw = imp.target
    if raw.endswith(".*"):
        base = raw[:-2]
        return [m for m in module_set if m == base or m.startswith(base + ".")]

    candidates: list[str] = []
    if raw in module_set:
        candidates.append(raw)
    # Relative package resolution: try matching suffix
    parts = raw.split(".")
    for i in range(len(parts)):
        suffix = ".".join(parts[i:])
        for m in module_set:
            if m == suffix or m.endswith("." + suffix):
                candidates.append(m)
    # Top-level module name
    top = parts[0]
    for m in module_set:
        if (m == top or m.startswith(top + ".")) and (raw.startswith(m) or m.startswith(raw)):
            candidates.append(m)
    if not candidates and top:
        candidates.append(top)
    return list(dict.fromkeys(candidates))


def mermaid_architecture_diagram(graph: RepoGraph, max_nodes: int = 40) -> str:
    """Produce a Mermaid flowchart; collapse if too many modules."""
    modules = graph.modules
    if len(modules) > max_nodes:
        modules = modules[:max_nodes]

    def nid(mod: str) -> str:
        safe = mod.replace(".", "_").replace("-", "_") or "root"
        return f"M_{safe}"

    lines = ["flowchart TD"]
    for mod in modules:
        label = mod.replace('"', "'")
        lines.append(f'  {nid(mod)}["{label}"]')

    shown = set(modules)
    for src, dst, kind in graph.edges:
        if src in shown and dst in shown:
            lines.append(f"  {nid(src)} -->|{kind}| {nid(dst)}")

    if len(graph.modules) > max_nodes:
        lines.append(f"  NOTE[\"+{len(graph.modules) - max_nodes} more modules omitted\"]")

    return "\n".join(lines)


def architecture_summary(graph: RepoGraph, max_tokens: int = 2000) -> str:
    from mcp_codebase_architect.tokens import estimate_tokens, truncate_to_token_budget

    lines = [
        "# Repository architecture",
        f"- Root: `{graph.root}`",
        f"- Python files scanned: {graph.file_count}",
        f"- Modules in graph: {len(graph.modules)}",
        f"- Import edges: {len(graph.edges)}",
    ]
    if graph.parse_errors:
        lines.append(f"- Parse errors: {len(graph.parse_errors)}")
        for err in graph.parse_errors[:5]:
            lines.append(f"  - {err}")

    lines.append("\n## Modules (sample)")
    for mod in graph.modules[:30]:
        lines.append(f"- `{mod}`")
    if len(graph.modules) > 30:
        lines.append(f"- … and {len(graph.modules) - 30} more")

    lines.append("\n## Dependency edges (sample)")
    for src, dst, kind in graph.edges[:40]:
        lines.append(f"- `{src}` → `{dst}` ({kind})")
    if len(graph.edges) > 40:
        lines.append(f"- … and {len(graph.edges) - 40} more edges")

    body = "\n".join(lines)
    body, _ = truncate_to_token_budget(body, max_tokens)
    body += f"\n\n_Estimated summary tokens: ~{estimate_tokens(body)}_"
    return body


def map_repo_architecture(root_path: str, max_summary_tokens: int = 2000) -> dict[str, str]:
    graph = build_repo_graph(root_path)
    return {
        "mermaid": mermaid_architecture_diagram(graph),
        "summary": architecture_summary(graph, max_tokens=max_summary_tokens),
        "module_count": str(len(graph.modules)),
        "edge_count": str(len(graph.edges)),
    }