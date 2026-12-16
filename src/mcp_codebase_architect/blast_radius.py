"""Symbol blast-radius: callers, importers, and downstream references."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from mcp_codebase_architect.gitignore import GitIgnoreWalker
from mcp_codebase_architect.parser import ParseResult, SymbolDef, parse_python_file


@dataclass
class BlastRadiusReport:
    symbol_name: str
    definitions: list[SymbolDef] = field(default_factory=list)
    direct_references: list[tuple[str, int, str]] = field(default_factory=list)  # file, line, ctx
    importing_modules: list[str] = field(default_factory=list)
    downstream_files: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def find_symbol_blast_radius(symbol_name: str, root_path: str | Path) -> str:
    root = Path(root_path).resolve()
    report = _analyze(symbol_name, root)
    return _format_report(report, root)


def _analyze(symbol_name: str, root: Path) -> BlastRadiusReport:
    walker = GitIgnoreWalker(root)
    py_files = walker.iter_files(suffixes=frozenset({".py"}))
    report = BlastRadiusReport(symbol_name=symbol_name)

    all_results: list[ParseResult] = []
    name_to_defs: dict[str, list[SymbolDef]] = {}

    for path in py_files:
        pr = parse_python_file(root, path)
        all_results.append(pr)
        if pr.error:
            continue
        for d in pr.definitions:
            name_to_defs.setdefault(d.name, []).append(d)
            if d.qualname.endswith(f".{symbol_name}") or d.name == symbol_name:
                report.definitions.append(d)

    # Import edges mentioning symbol
    for pr in all_results:
        if pr.error:
            continue
        rel = pr.path.relative_to(root).as_posix()
        for imp in pr.imports:
            if symbol_name in imp.target.split(".") or imp.target.endswith(f".{symbol_name}"):
                report.importing_modules.append(pr.module_id)
        for use in pr.uses:
            if use.name == symbol_name or use.name.endswith(f".{symbol_name}"):
                report.direct_references.append((rel, use.lineno, use.context))
                report.downstream_files.append(rel)

    if not report.definitions and symbol_name in name_to_defs:
        report.definitions = name_to_defs[symbol_name]
        report.notes.append("Matched by short name across modules.")

    report.importing_modules = sorted(set(report.importing_modules))
    report.downstream_files = sorted(set(report.downstream_files))
    return report


def _format_report(report: BlastRadiusReport, root: Path) -> str:
    lines = [
        f"# Blast radius: `{report.symbol_name}`",
        f"- Root: `{root}`",
        "",
        "## Definitions",
    ]
    if not report.definitions:
        lines.append("- _No definition found (may still have references)._")
    else:
        for d in report.definitions:
            rel = d.path.relative_to(root).as_posix()
            lines.append(f"- `{d.qualname}` ({d.kind}) at `{rel}:{d.lineno}`")

    lines.extend(["", "## Modules that import this symbol"])
    if report.importing_modules:
        for m in report.importing_modules:
            lines.append(f"- `{m}`")
    else:
        lines.append("- _None detected via static import analysis._")

    lines.extend(["", "## Direct references (file:line)"])
    if report.direct_references:
        for rel, lineno, ctx in report.direct_references[:80]:
            lines.append(f"- `{rel}:{lineno}` ({ctx})")
        if len(report.direct_references) > 80:
            lines.append(f"- … +{len(report.direct_references) - 80} more")
    else:
        lines.append("- _None detected._")

    lines.extend(["", "## Affected files (unique)"])
    for f in report.downstream_files[:50]:
        lines.append(f"- `{f}`")
    if len(report.downstream_files) > 50:
        lines.append(f"- … +{len(report.downstream_files) - 50} more")

    if report.notes:
        lines.extend(["", "## Notes"])
        for n in report.notes:
            lines.append(f"- {n}")

    return "\n".join(lines)