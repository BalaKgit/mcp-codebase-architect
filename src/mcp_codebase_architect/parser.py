"""Python AST parsing for imports, symbols, and public interfaces."""

from __future__ import annotations

import ast
import textwrap
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ImportEdge:
    source_module: str
    target: str
    kind: str  # import | from


@dataclass
class SymbolDef:
    name: str
    qualname: str
    kind: str  # function | class | method
    path: Path
    lineno: int
    parent_class: str | None = None


@dataclass
class SymbolUse:
    name: str
    path: Path
    lineno: int
    context: str  # call | load | import


@dataclass
class ParseResult:
    module_id: str
    path: Path
    imports: list[ImportEdge] = field(default_factory=list)
    definitions: list[SymbolDef] = field(default_factory=list)
    uses: list[SymbolUse] = field(default_factory=list)
    error: str | None = None


def module_id_for_path(root: Path, file_path: Path) -> str:
    rel = file_path.relative_to(root).as_posix()
    if rel.endswith("__init__.py"):
        pkg = rel[: -len("/__init__.py")]
        return pkg.replace("/", ".") or "."
    if rel.endswith(".py"):
        return rel[:-3].replace("/", ".")
    return rel.replace("/", ".")


def parse_python_file(root: Path, path: Path) -> ParseResult:
    mod_id = module_id_for_path(root, path)
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        return ParseResult(module_id=mod_id, path=path, error=str(exc))
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return ParseResult(module_id=mod_id, path=path, error=str(exc))

    imports: list[ImportEdge] = []
    definitions: list[SymbolDef] = []
    uses: list[SymbolUse] = []

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.class_stack: list[str] = []

        def visit_Import(self, node: ast.Import) -> None:
            for alias in node.names:
                target = alias.asname or alias.name.split(".")[0]
                imports.append(
                    ImportEdge(source_module=mod_id, target=alias.name, kind="import")
                )
                uses.append(
                    SymbolUse(name=target, path=path, lineno=node.lineno, context="import")
                )
            self.generic_visit(node)

        def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
            module = node.module or ""
            for alias in node.names:
                if alias.name == "*":
                    imports.append(
                        ImportEdge(source_module=mod_id, target=f"{module}.*", kind="from")
                    )
                    continue
                local = alias.asname or alias.name
                full = f"{module}.{alias.name}" if module else alias.name
                imports.append(ImportEdge(source_module=mod_id, target=full, kind="from"))
                uses.append(
                    SymbolUse(name=local, path=path, lineno=node.lineno, context="import")
                )
            self.generic_visit(node)

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            parent = ".".join(self.class_stack) if self.class_stack else None
            qual = f"{mod_id}.{node.name}"
            if parent:
                qual = f"{mod_id}.{parent}.{node.name}"
            definitions.append(
                SymbolDef(
                    name=node.name,
                    qualname=qual,
                    kind="class",
                    path=path,
                    lineno=node.lineno,
                    parent_class=parent,
                )
            )
            self.class_stack.append(node.name)
            self.generic_visit(node)
            self.class_stack.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self._record_function(node)

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self._record_function(node)

        def _record_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            parent = ".".join(self.class_stack) if self.class_stack else None
            kind = "method" if parent else "function"
            qual = f"{mod_id}.{node.name}"
            if parent:
                qual = f"{mod_id}.{parent}.{node.name}"
            if not node.name.startswith("_") or node.name == "__init__":
                definitions.append(
                    SymbolDef(
                        name=node.name,
                        qualname=qual,
                        kind=kind,
                        path=path,
                        lineno=node.lineno,
                        parent_class=parent,
                    )
                )
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            name = _expr_name(node.func)
            if name:
                uses.append(
                    SymbolUse(name=name, path=path, lineno=node.lineno, context="call")
                )
            self.generic_visit(node)

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Load):
                uses.append(
                    SymbolUse(name=node.id, path=path, lineno=node.lineno, context="load")
                )
            self.generic_visit(node)

        def visit_Attribute(self, node: ast.Attribute) -> None:
            if isinstance(node.ctx, ast.Load):
                name = _expr_name(node)
                if name:
                    uses.append(
                        SymbolUse(name=name, path=path, lineno=node.lineno, context="load")
                    )
            self.generic_visit(node)

    Visitor().visit(tree)
    return ParseResult(
        module_id=mod_id, path=path, imports=imports, definitions=definitions, uses=uses
    )


def _expr_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _expr_name(node.value)
        if base:
            return f"{base}.{node.attr}"
        return node.attr
    return None


def extract_public_interfaces_from_source(source: str, file_label: str = "<module>") -> str:
    """Return signatures, docstrings, and class hierarchies without bodies."""
    try:
        tree = ast.parse(source, filename=file_label)
    except SyntaxError as exc:
        return f"# parse error: {exc}\n"

    lines: list[str] = []

    class InterfaceVisitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.indent = 0

        def _pad(self) -> str:
            return "    " * self.indent

        def visit_Module(self, node: ast.Module) -> None:
            doc = ast.get_docstring(node)
            if doc:
                lines.append(f'"""{doc.strip()}"""\n')
            for child in node.body:
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                    self._emit_function(child, is_method=False)
                elif isinstance(child, ast.ClassDef):
                    self.visit_ClassDef(child)

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            if node.name.startswith("_") and node.name != "__init__":
                return
            bases = [_unparse_or_name(b) for b in node.bases]
            hdr = f"{self._pad()}class {node.name}"
            if bases:
                hdr += f"({', '.join(bases)})"
            hdr += ":"
            lines.append(hdr)
            doc = ast.get_docstring(node)
            if doc:
                lines.append(f'{self._pad()}    """{doc.strip()}"""')
            self.indent += 1
            for child in node.body:
                if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                    if child.name.startswith("_") and child.name not in ("__init__",):
                        continue
                    self._emit_function(child, is_method=True)
                elif isinstance(child, ast.ClassDef):
                    self.visit_ClassDef(child)
            self.indent -= 1
            lines.append("")

        def _emit_function(
            self, node: ast.FunctionDef | ast.AsyncFunctionDef, *, is_method: bool
        ) -> None:
            prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            args = _format_arguments(node.args)
            ret = _unparse_or_name(node.returns) if node.returns else None
            sig = f"{self._pad()}{prefix}def {node.name}({args})"
            if ret:
                sig += f" -> {ret}"
            sig += ": ..."
            lines.append(sig)
            doc = ast.get_docstring(node)
            if doc:
                wrapped = textwrap.indent(doc.strip(), f"{self._pad()}    ")
                lines.append(f'{self._pad()}    """\n{wrapped}\n{self._pad()}    """')

    InterfaceVisitor().visit(tree)
    return "\n".join(lines).strip() + "\n"


def extract_public_interfaces(file_path: Path) -> str:
    try:
        source = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return f"# read error: {exc}\n"
    return extract_public_interfaces_from_source(source, str(file_path))


def _unparse_or_name(node: ast.expr) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        if isinstance(node, ast.Name):
            return node.id
        return "..."


def _format_arguments(args: ast.arguments) -> str:
    try:
        return ast.unparse(args).strip()
    except Exception:
        parts: list[str] = []
        for a in args.posonlyargs + args.args:
            parts.append(a.arg)
        if args.vararg:
            parts.append(f"*{args.vararg.arg}")
        for a in args.kwonlyargs:
            parts.append(a.arg)
        if args.kwarg:
            parts.append(f"**{args.kwarg.arg}")
        return ", ".join(parts)